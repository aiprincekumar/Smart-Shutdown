# -*- coding: utf-8 -*-
"""
core.history.store: Thread-safe SQLite WAL multi-table history store with
pre-power wal_checkpoint(TRUNCATE), .corrupt.<ts> recovery, OS reboot/crash
detection, 300s blocker cooldown, and is_running_under_test() isolation.
Zero tkinter dependencies; Rule 28 modularity compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import logging
from pathlib import Path
import sqlite3
import threading
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple
import psutil

from core.app_closer import is_running_under_test
from core.config import DEFAULT_HISTORY_FILE
from core.history.events import (
    BlockerCooldownTracker, build_blocker_event, build_power_event, build_recovery_events,
)
from core.history.migration import ensure_history_schema
from core.history.models import HistoryEventInput, UPSERT_META_SQL, compute_history_kpis
from core.history.queries import (
    build_session_end_event, count_all_events, delete_all_events, fetch_category_counts,
    fetch_events, insert_event_row, insert_events_batch_rows, prepare_session_start,
    quarantine_corrupt_db, update_active_session_row, update_power_failed_row,
)

_RUNTIME_LOCK = threading.Lock()
_RUNTIME_STORE: Optional["HistoryStore"] = None


class HistoryStore:
    """Durable unlimited-retention multi-table SQLite WAL store for Smart Shutdown history."""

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
        return (None, True) if str(db_path) == ":memory:" else (Path(db_path), False)

    def _connect_and_init(self) -> sqlite3.Connection:
        """Open SQLite connection, apply WAL/FULL/timeout pragmas, and ensure v2 schema."""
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
            ensure_history_schema(conn, db_path=self.db_path, logger=self._logger)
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
            quarantine_corrupt_db(self.db_path, self._logger, exc)
            return self._connect_and_init()

    def add_listener(self, callback: Callable[[Dict[str, Any]], None]) -> None:
        """Register callback invoked with normalized record on new or updated events."""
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
        """Persist one event directly into its physical category table inside lock."""
        record = insert_event_row(self._conn, ev_input)
        self._conn.commit()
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
        with self._lock:
            inserted = insert_events_batch_rows(self._conn, records, meta_updates=meta_updates)
            self._conn.commit()
            return inserted

    def record_blocker_onset(self, reason_key: str, details: str = "", mode: str = "", **extra: Any) -> Optional[Dict[str, Any]]:
        """Record blocker onset if 300s cooldown allows; return None when suppressed."""
        if not self._cooldown.should_record(reason_key, now=extra.get("now")):
            return None
        pass_kw = {k: extra[k] for k in ("metadata", "pid", "timestamp_epoch", "event_uid", "status") if k in extra}
        ev = build_blocker_event(reason_key, details=details, mode=mode, source=str(extra.get("source") or "coordinator"), **pass_kw)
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
            status=str(options.get("status") or "dispatched"), source=str(options.get("source") or "coordinator"),
            trigger_code=str(options.get("trigger_code") or ""), metadata=options.get("metadata"),
            timestamp_epoch=options.get("timestamp_epoch"), event_uid=str(options.get("event_uid") or ""),
        )
        checkpoint = options.get("checkpoint", True)
        with self._lock:
            rec = self._record_event_locked(ev, checkpoint=False)
            updates = {"last_power_action": rec["target_action"], "last_power_epoch": f"{rec['timestamp_epoch']:.3f}", "last_power_dry_run": "1" if dry_run else "0"}
            if not dry_run and rec["target_action"] in ("Shutdown", "Hibernate") and rec["status"] != "failed":
                updates["active_session_clean_exit"] = "1"
            self._upsert_meta_locked(updates)
            self._conn.commit()
            if checkpoint:
                self.checkpoint_wal()
        self._notify_listeners(rec)
        return rec

    def mark_power_dispatch_failed(self, event_uid: str, reason: str, checkpoint: bool = True) -> Optional[Dict[str, Any]]:
        """Update a pre-logged power dispatch row in-place to failed and revert clean-exit flag."""
        with self._lock:
            if self._conn is None or not event_uid:
                return None
            rec = update_power_failed_row(self._conn, event_uid, reason)
            self._conn.commit()
            if checkpoint and rec is not None:
                self.checkpoint_wal()
        if rec is not None:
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
            snap = {k: self.get_meta(k) for k in ("last_boot_time", "active_session_clean_exit", "last_power_action", "active_session_pid", "active_session_id")}
            recorded = [self._record_event_locked(ev) for ev in build_recovery_events(snap, curr_boot, mode=mode)]
            meta, start_ev = prepare_session_start(mode, details, curr_boot)
            self._upsert_meta_locked(meta)
            recorded.append(self._record_event_locked(start_ev, checkpoint=True))
        for item in recorded:
            self._notify_listeners(item)
        return recorded

    def sync_active_session_mode(self, mode: str, details: str = "") -> None:
        """Update active_session_mode and matching session_start row once resolved."""
        with self._lock:
            if self._conn is None:
                return
            update_active_session_row(self._conn, self.get_meta("active_session_id") or "", mode, details=details)
            self._conn.commit()

    def end_session(self, reason: str = "Normal exit") -> Optional[Dict[str, Any]]:
        """Record clean session termination with mode/duration and checkpoint WAL."""
        with self._lock:
            if self._session_ended or self._conn is None:
                return None
            self._session_ended = True
            ev = build_session_end_event(self._conn, reason)
            self._upsert_meta_locked({"active_session_clean_exit": "1"})
            rec = self._record_event_locked(ev, checkpoint=True)
        self._notify_listeners(rec)
        return rec

    def get_events(self, limit: Optional[int] = None, offset: int = 0, newest_first: bool = True, **opts: Any) -> List[Dict[str, Any]]:
        """Query persisted history events across one or all physical tables."""
        with self._lock:
            return fetch_events(self._conn, category=opts.get("category"), limit=limit, offset=offset, newest_first=newest_first)

    def get_events_by_category(self, category: str, limit: Optional[int] = None, offset: int = 0, **opts: Any) -> List[Dict[str, Any]]:
        """Query persisted history events for a single category physical table."""
        with self._lock:
            return fetch_events(self._conn, category=category, limit=limit, offset=offset, newest_first=bool(opts.get("newest_first", True)))

    def get_category_counts(self) -> Dict[str, int]:
        """Return exact row counts per canonical history category."""
        with self._lock:
            return fetch_category_counts(self._conn)

    def count_events(self) -> int:
        """Return total count of stored history events across all 5 tables."""
        with self._lock:
            return count_all_events(self._conn)

    def get_kpis(self) -> Dict[str, int]:
        """Compute exact A3 KPIs across all persisted events."""
        return compute_history_kpis(self.get_events())

    def clear(self) -> bool:
        """Delete all history events while preserving `log_imported_v1` sentinel."""
        with self._lock:
            delete_all_events(self._conn)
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
