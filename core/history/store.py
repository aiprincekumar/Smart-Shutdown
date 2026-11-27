# -*- coding: utf-8 -*-
"""
core.history.store: Thread-safe SQLite WAL lifetime history store with
pre-power wal_checkpoint(TRUNCATE), .corrupt.<ts> recovery, OS reboot/crash
detection, 300s blocker cooldown, and is_running_under_test() isolation.
Zero tkinter dependencies; Rule 28 modularity compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import logging
import os
from pathlib import Path
import sqlite3
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple
import uuid
import psutil

from core.app_closer import is_running_under_test
from core.config import DEFAULT_HISTORY_FILE
from core.history.events import (
    BlockerCooldownTracker,
    build_blocker_event,
    build_power_event,
    build_recovery_event,
    build_session_event,
)
from core.history.models import (
    HISTORY_SCHEMA_SQL,
    INSERT_EVENT_SQL,
    UPSERT_META_SQL,
    HistoryEventInput,
    compute_history_kpis,
    normalize_history_record,
    prepare_row_payload,
)

_RUNTIME_LOCK = threading.Lock()
_RUNTIME_STORE: Optional["HistoryStore"] = None


def _quarantine_corrupt_db(db_path: Path, logger: logging.Logger, exc: Exception) -> None:
    """Move corrupt DB to `<name>.corrupt.<ts>` and unlink stale WAL/SHM sidecars."""
    ts = int(time.time())
    backup = Path(f"{db_path}.corrupt.{ts}")
    idx = 1
    while backup.exists():
        backup = Path(f"{db_path}.corrupt.{ts}_{idx}")
        idx += 1
    if db_path.exists():
        os.replace(str(db_path), str(backup))
    for suffix in ("-wal", "-shm"):
        Path(f"{db_path}{suffix}").unlink(missing_ok=True)
    logger.warning(f"[HISTORY] Corrupt DB archived to {backup}: {exc}")


class HistoryStore:
    """Durable unlimited-retention SQLite WAL store for Smart Shutdown history."""

    def __init__(self, db_path: Optional[Path] = None, logger: Optional[logging.Logger] = None, blocker_cooldown_sec: float = 300.0) -> None:
        self._logger = logger or logging.getLogger("SmartShutdown")
        self._lock = threading.RLock()
        self._listeners: List[Callable[[Dict[str, Any]], None]] = []
        self._cooldown = BlockerCooldownTracker(cooldown_sec=blocker_cooldown_sec)
        self._session_started, self._session_ended = False, False
        self.db_path, self._is_memory = self._resolve_target(db_path)
        self._conn = self._open_with_recovery()

    def _resolve_target(self, db_path: Optional[Path]) -> Tuple[Optional[Path], bool]:
        """Resolve DB path honoring is_running_under_test() :memory: isolation."""
        if db_path is None:
            return (None, True) if is_running_under_test() else (Path(DEFAULT_HISTORY_FILE), False)
        if str(db_path) == ":memory:":
            return None, True
        return Path(db_path), False

    def _connect_and_init(self) -> sqlite3.Connection:
        """Open SQLite connection, apply WAL/FULL/timeout pragmas, and verify schema."""
        target = ":memory:" if self._is_memory or self.db_path is None else str(self.db_path)
        if not self._is_memory and self.db_path is not None:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(target, timeout=5.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            if not self._is_memory:
                conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=FULL;")
            conn.execute("PRAGMA busy_timeout=5000;")
            qc = conn.execute("PRAGMA quick_check(1);").fetchone()
            if not qc or str(qc[0]).lower() != "ok":
                raise sqlite3.DatabaseError(f"quick_check failed: {qc[0] if qc else 'empty'}")
            conn.executescript(HISTORY_SCHEMA_SQL)
            conn.execute("INSERT OR IGNORE INTO history_meta (key, value) VALUES ('schema_version', '1');")
            conn.commit()
            return conn
        except Exception:
            conn.close()
            raise

    def _open_with_recovery(self) -> sqlite3.Connection:
        """Open DB and auto-quarantine corrupt DB files to `.corrupt.<ts>`."""
        try:
            return self._connect_and_init()
        except sqlite3.DatabaseError as exc:
            if self._is_memory or self.db_path is None:
                raise
            _quarantine_corrupt_db(self.db_path, self._logger, exc)
            return self._connect_and_init()

    def add_listener(self, callback: Callable[[Dict[str, Any]], None]) -> None:
        """Register callback invoked with normalized record on new events."""
        with self._lock:
            if callback not in self._listeners:
                self._listeners.append(callback)

    def _notify_listeners(self, record: Dict[str, Any]) -> None:
        """Invoke registered callbacks safely outside DB locks."""
        with self._lock:
            listeners = list(self._listeners)
        for cb in listeners:
            try:
                cb(dict(record))
            except Exception as exc:
                self._logger.debug(f"[HISTORY] Listener error ignored: {exc}")

    def _upsert_meta_locked(self, updates: Dict[str, str]) -> None:
        """Upsert multiple history_meta pairs inside active lock."""
        if updates:
            self._conn.executemany(UPSERT_META_SQL, [(k, str(v)) for k, v in updates.items()])

    def get_meta(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Read string value from `history_meta` table."""
        with self._lock:
            row = self._conn.execute("SELECT value FROM history_meta WHERE key = ?;", (key,)).fetchone()
            return str(row["value"]) if row is not None else default

    def set_meta(self, key: str, value: str) -> None:
        """Upsert one key in `history_meta` table and commit."""
        with self._lock:
            self._conn.execute(UPSERT_META_SQL, (key, str(value)))
            self._conn.commit()

    def checkpoint_wal(self) -> None:
        """Commit pending work and truncate SQLite WAL safely to disk."""
        with self._lock:
            if self._conn is None:
                return
            self._conn.commit()
            if not self._is_memory:
                self._conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")

    def _record_event_locked(self, ev_input: HistoryEventInput, checkpoint: bool = False) -> Dict[str, Any]:
        """Persist one event inside active lock without notifying listeners."""
        row_tuple, record = prepare_row_payload(ev_input)
        cur = self._conn.execute(INSERT_EVENT_SQL, row_tuple)
        self._conn.commit()
        if cur.rowcount and cur.lastrowid:
            record["id"] = int(cur.lastrowid)
        else:
            row = self._conn.execute("SELECT * FROM history_events WHERE event_uid = ?;", (record["event_uid"],)).fetchone()
            if row is not None:
                record = normalize_history_record(dict(row))
        if checkpoint:
            self.checkpoint_wal()
        return record

    def record_event(self, ev_input: HistoryEventInput, checkpoint: bool = False) -> Dict[str, Any]:
        """Persist one history event atomically and optionally checkpoint WAL."""
        with self._lock:
            record = self._record_event_locked(ev_input, checkpoint=checkpoint)
        self._notify_listeners(record)
        return record

    def record_events_batch(self, records: Sequence[HistoryEventInput], meta_updates: Optional[Dict[str, str]] = None) -> int:
        """Insert a batch of events and metadata updates in one atomic transaction."""
        rows = [prepare_row_payload(ev)[0] for ev in records]
        with self._lock:
            before = self.count_events()
            if rows:
                self._conn.executemany(INSERT_EVENT_SQL, rows)
            if meta_updates:
                self._upsert_meta_locked(meta_updates)
            self._conn.commit()
            return max(0, self.count_events() - before)

    def record_blocker_onset(self, reason_key: str, details: str = "", mode: str = "", **extra: Any) -> Optional[Dict[str, Any]]:
        """Record blocker onset if 300s cooldown allows; return None when suppressed."""
        if not self._cooldown.should_record(reason_key, now=extra.get("now")):
            return None
        ev = build_blocker_event(reason_key, details=details, mode=mode, source=str(extra.get("source") or "coordinator"))
        return self.record_event(ev)

    def clear_blocker_latch(self, reason_key: Optional[str] = None) -> None:
        """Reset blocker cooldown latch globally or for one blocker key."""
        self._cooldown.clear(reason_key)

    def record_power_dispatch(self, action: str, dry_run: bool = False, mode: str = "", *pos_rest: Any, **options: Any) -> Dict[str, Any]:
        """Record power dispatch, update metadata, and run wal_checkpoint(TRUNCATE)."""
        reason = str(pos_rest[0]) if pos_rest else str(options.get("reason") or "")
        force = bool(pos_rest[1]) if len(pos_rest) > 1 else bool(options.get("force", False))
        ev = build_power_event(
            action, dry_run=dry_run, mode=mode, reason=reason, force=force,
            status=str(options.get("status") or "dispatched"),
            source=str(options.get("source") or "coordinator"),
            trigger_code=str(options.get("trigger_code") or ""),
        )
        checkpoint = options.get("checkpoint", True)
        with self._lock:
            rec = self._record_event_locked(ev, checkpoint=False)
            updates = {
                "last_power_action": rec["target_action"],
                "last_power_epoch": f"{rec['timestamp_epoch']:.3f}",
                "last_power_dry_run": "1" if dry_run else "0",
            }
            if not dry_run and rec["target_action"] == "Shutdown" and rec["status"] != "failed":
                updates["active_session_clean_exit"] = "1"
            self._upsert_meta_locked(updates)
            self._conn.commit()
            if checkpoint:
                self.checkpoint_wal()
        self._notify_listeners(rec)
        return rec

    def _run_optional_import(self, log_path: Optional[Path]) -> None:
        """Run one-time log backfill if log_path supplied or outside tests."""
        if log_path is None and is_running_under_test():
            return
        try:
            from core.history.log_importer import import_legacy_log_once
            import_legacy_log_once(self, log_path=log_path)
        except Exception as exc:
            self._logger.warning(f"[HISTORY] Legacy log import skipped due to error: {exc}")

    def _safe_boot_time(self) -> float:
        """Read psutil.boot_time() safely with 0.0 fallback."""
        try:
            return float(psutil.boot_time())
        except Exception:
            return 0.0

    def begin_session(self, mode: str = "LIVE", details: str = "", log_path: Optional[Path] = None) -> List[Dict[str, Any]]:
        """Start session lifecycle, run one-time log import, and detect reboot/crash."""
        with self._lock:
            if self._session_started:
                return []
            self._session_started, self._session_ended = True, False
            self._run_optional_import(log_path)
            curr_boot = self._safe_boot_time()
            snap = {k: self.get_meta(k) for k in ("last_boot_time", "active_session_clean_exit", "last_power_action", "active_session_pid")}
            rec_ev = build_recovery_event(snap, curr_boot, mode=mode)
            recorded = [self._record_event_locked(rec_ev)] if rec_ev is not None else []
            meta = {
                "active_session_id": uuid.uuid4().hex[:12],
                "active_session_pid": str(os.getpid()),
                "active_session_started_epoch": f"{time.time():.3f}",
                "active_session_clean_exit": "0",
                "last_power_action": "",
            }
            if curr_boot > 0:
                meta["last_boot_time"] = f"{curr_boot:.3f}"
            self._upsert_meta_locked(meta)
            start_ev = build_session_event("session_start", "Smart Shutdown Session Started", reason=details or f"Mode: {mode}", mode=mode)
            recorded.append(self._record_event_locked(start_ev, checkpoint=True))
        for item in recorded:
            self._notify_listeners(item)
        return recorded

    def end_session(self, reason: str = "Normal exit") -> Optional[Dict[str, Any]]:
        """Record clean session termination idempotently and checkpoint WAL."""
        with self._lock:
            if self._session_ended or self._conn is None:
                return None
            self._session_ended = True
            self._upsert_meta_locked({"active_session_clean_exit": "1"})
            rec = self._record_event_locked(build_session_event("session_end", "Smart Shutdown Session Ended", reason=reason), checkpoint=True)
        self._notify_listeners(rec)
        return rec

    def get_events(self, limit: Optional[int] = None, offset: int = 0, newest_first: bool = True) -> List[Dict[str, Any]]:
        """Query persisted history events with optional pagination."""
        order = "DESC" if newest_first else "ASC"
        sql = f"SELECT * FROM history_events ORDER BY timestamp_epoch {order}, id {order}"
        params: Tuple[Any, ...] = (max(0, int(limit)), max(0, int(offset))) if limit is not None else ()
        if limit is not None:
            sql += " LIMIT ? OFFSET ?"
        with self._lock:
            rows = self._conn.execute(sql + ";", params).fetchall()
        return [normalize_history_record(dict(r)) for r in rows]

    def count_events(self) -> int:
        """Return total count of stored history events."""
        with self._lock:
            row = self._conn.execute("SELECT COUNT(*) AS cnt FROM history_events;").fetchone()
            return int(row["cnt"]) if row else 0

    def get_kpis(self) -> Dict[str, int]:
        """Compute exact A3 KPIs across all persisted events."""
        return compute_history_kpis(self.get_events())

    def clear(self) -> bool:
        """Delete all history events while preserving `log_imported_v1` sentinel."""
        with self._lock:
            self._conn.execute("DELETE FROM history_events;")
            self._upsert_meta_locked({"log_imported_v1": "1"})
            self._cooldown.clear()
            self.checkpoint_wal()
            return True

    def close(self) -> None:
        """Checkpoint WAL and close SQLite connection cleanly."""
        with self._lock:
            if self._conn is None:
                return
            try:
                self.checkpoint_wal()
            except Exception as exc:
                self._logger.debug(f"[HISTORY] Close checkpoint skipped: {exc}")
            self._conn.close()
            self._conn = None


def get_runtime_history_store(logger: Optional[logging.Logger] = None) -> HistoryStore:
    """Return shared WAL HistoryStore in live runtime or `:memory:` under tests."""
    if is_running_under_test():
        return HistoryStore(db_path=None, logger=logger)
    global _RUNTIME_STORE
    with _RUNTIME_LOCK:
        if _RUNTIME_STORE is None or _RUNTIME_STORE._conn is None:
            _RUNTIME_STORE = HistoryStore(db_path=DEFAULT_HISTORY_FILE, logger=logger)
        return _RUNTIME_STORE


__all__ = ["HistoryStore", "get_runtime_history_store"]
