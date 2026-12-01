# -*- coding: utf-8 -*-
"""
core.history.queries: Multi-table SQLite query, global monotonic ID allocation,
batch insertion, in-place failure rollback, and active session update helpers.
Zero tkinter dependencies; Rule 28 modularity compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import json
import os
from pathlib import Path
import sqlite3
import time
from typing import Any, Dict, List, Optional, Sequence
import uuid

from core.history.events import build_session_event
from core.history.models import HistoryEventInput, normalize_category, normalize_history_record, prepare_table_row
from core.history.schema import CATEGORY_TABLE_MAP, UPSERT_META_SQL

_MAX_ID_QUERY = (
    "SELECT 1 + COALESCE((SELECT MAX(m) FROM ("
    "SELECT MAX(id) AS m FROM power_events UNION ALL SELECT MAX(id) AS m FROM blocker_events "
    "UNION ALL SELECT MAX(id) AS m FROM session_events UNION ALL SELECT MAX(id) AS m FROM snooze_events "
    "UNION ALL SELECT MAX(id) AS m FROM dry_run_events "
    "UNION ALL SELECT CAST(value AS INTEGER) AS m FROM history_meta WHERE key = 'last_event_id'"
    ")), 0);"
)


def quarantine_corrupt_db(db_path: Path, logger: Any, exc: Exception) -> None:
    """Move corrupt DB to `<name>.corrupt.<ts>` and unlink stale WAL/SHM sidecars."""
    ts, idx = int(time.time()), 1
    backup = Path(f"{db_path}.corrupt.{ts}")
    while backup.exists():
        backup = Path(f"{db_path}.corrupt.{ts}_{idx}")
        idx += 1
    if db_path.exists():
        os.replace(str(db_path), str(backup))
    for suffix in ("-wal", "-shm"):
        Path(f"{db_path}{suffix}").unlink(missing_ok=True)
    logger.warning(f"[HISTORY] Corrupt DB archived to {backup}: {exc}")


def next_global_event_id(conn: sqlite3.Connection) -> int:
    """Compute strictly monotonic next global event id across all 5 tables."""
    row = conn.execute(_MAX_ID_QUERY).fetchone()
    return int(row[0]) if row and row[0] is not None else 1


def find_event_by_uid(conn: sqlite3.Connection, event_uid: str) -> Optional[Dict[str, Any]]:
    """Locate an existing normalized event by event_uid across all category tables."""
    for tbl in CATEGORY_TABLE_MAP.values():
        row = conn.execute(f"SELECT * FROM {tbl} WHERE event_uid = ?;", (event_uid,)).fetchone()
        if row is not None:
            return normalize_history_record(dict(row))
    return None


def insert_event_row(conn: sqlite3.Connection, ev_input: HistoryEventInput) -> Dict[str, Any]:
    """Insert one event into its target category table with global monotonic id."""
    if ev_input.event_uid:
        existing = find_event_by_uid(conn, ev_input.event_uid)
        if existing is not None:
            return existing
    next_id = next_global_event_id(conn)
    _tbl, sql, row_tuple, record = prepare_table_row(ev_input, event_id=next_id)
    cur = conn.execute(sql, row_tuple)
    if cur.rowcount and cur.lastrowid:
        record["id"] = int(cur.lastrowid)
        conn.execute(UPSERT_META_SQL, ("last_event_id", str(record["id"])))
    else:
        existing = find_event_by_uid(conn, record["event_uid"])
        if existing is not None:
            record = existing
    return record


def insert_events_batch_rows(conn: sqlite3.Connection, records: Sequence[HistoryEventInput], meta_updates: Optional[Dict[str, str]] = None) -> int:
    """Insert a sequence of events atomically across physical tables."""
    before = count_all_events(conn)
    next_id = next_global_event_id(conn)
    start_id = next_id
    existing = {str(r[0]) for r in conn.execute("SELECT event_uid FROM history_events;").fetchall()} if records else set()
    for ev in records:
        _tbl, sql, row_tuple, rec = prepare_table_row(ev, event_id=next_id)
        if rec["event_uid"] in existing:
            continue
        cur = conn.execute(sql, row_tuple)
        if cur.rowcount:
            existing.add(rec["event_uid"])
            next_id += 1
    updates = dict(meta_updates or {})
    if next_id > start_id:
        updates["last_event_id"] = str(next_id - 1)
    if updates:
        conn.executemany(UPSERT_META_SQL, [(k, str(v)) for k, v in updates.items()])
    return max(0, count_all_events(conn) - before)


def fetch_category_counts(conn: sqlite3.Connection) -> Dict[str, int]:
    """Return exact row count per canonical category across physical tables."""
    return {cat: int(conn.execute(f"SELECT COUNT(*) FROM {tbl};").fetchone()[0]) for cat, tbl in CATEGORY_TABLE_MAP.items()}


def count_all_events(conn: sqlite3.Connection) -> int:
    """Return total persisted event count across all 5 category tables."""
    return sum(fetch_category_counts(conn).values())


def fetch_events(conn: sqlite3.Connection, category: Optional[str] = None, limit: Optional[int] = None, offset: int = 0, **opts: Any) -> List[Dict[str, Any]]:
    """Query one or all physical category tables returning full typed fields."""
    newest_first = bool(opts.get("newest_first", True))
    order = "DESC" if newest_first else "ASC"
    off = max(0, int(offset))
    lim = max(0, int(limit)) if limit is not None else None
    if category is not None and str(category).strip().lower() not in ("", "all"):
        tbl = CATEGORY_TABLE_MAP[normalize_category(str(category))]
        sql = f"SELECT * FROM {tbl} ORDER BY timestamp_epoch {order}, id {order}" + (" LIMIT ? OFFSET ?" if lim is not None else "")
        rows = conn.execute(sql + ";", (lim, off) if lim is not None else ()).fetchall()
        res = [normalize_history_record(dict(r)) for r in rows]
        return res[off:] if (lim is None and off > 0) else res
    cap = (off + lim) if lim is not None else None
    items: List[Dict[str, Any]] = []
    for tbl in CATEGORY_TABLE_MAP.values():
        q = f"SELECT * FROM {tbl} ORDER BY timestamp_epoch {order}, id {order}" + (" LIMIT ?;" if cap is not None else ";")
        rows = conn.execute(q, (cap,) if cap is not None else ()).fetchall()
        items.extend(normalize_history_record(dict(r)) for r in rows)
    items.sort(key=lambda r: (float(r["timestamp_epoch"]), int(r["id"] or 0)), reverse=newest_first)
    return items[off : off + lim] if lim is not None else items[off:]


def update_power_failed_row(conn: sqlite3.Connection, event_uid: str, reason: str) -> Optional[Dict[str, Any]]:
    """Flip pre-logged power_events row in-place to power_action_failed."""
    row = conn.execute("SELECT * FROM power_events WHERE event_uid = ?;", (event_uid,)).fetchone()
    if row is None:
        return None
    row_dict = dict(row)
    try:
        meta = json.loads(row_dict.get("metadata_json") or "{}")
        meta = meta if isinstance(meta, dict) else {}
    except (ValueError, TypeError):
        meta = {}
    reason_str = str(reason or "OS power dispatch failed").strip()
    meta["previous_event_code"] = str(row_dict.get("event_code") or "")
    meta["failure_reason"] = reason_str
    action = str(row_dict.get("target_action") or "Shutdown")
    conn.execute(
        "UPDATE power_events SET event_code='power_action_failed', status='failed', title=?, reason=?, metadata_json=? WHERE event_uid=?;",
        (f"{action} Dispatch Failed", reason_str, json.dumps(meta, ensure_ascii=False, separators=(",", ":")), event_uid),
    )
    conn.executemany(UPSERT_META_SQL, [("active_session_clean_exit", "0"), ("last_power_action", "")])
    updated = conn.execute("SELECT * FROM power_events WHERE event_uid = ?;", (event_uid,)).fetchone()
    return normalize_history_record(dict(updated)) if updated is not None else None


def update_active_session_row(conn: sqlite3.Connection, sid: str, mode: str, details: str = "") -> None:
    """Sync active_session_mode in meta and update matching session_start row in-place."""
    mode_str = str(mode or "").strip()
    conn.execute(UPSERT_META_SQL, ("active_session_mode", mode_str))
    if not sid:
        return
    row = conn.execute("SELECT id, reason FROM session_events WHERE event_code='session_start' AND session_id=? ORDER BY id DESC LIMIT 1;", (sid,)).fetchone()
    if row is not None:
        curr_reason = str(row["reason"] or "")
        new_reason = str(details).strip() if details else (f"Mode: {mode_str}" if curr_reason.startswith("Mode:") else curr_reason)
        conn.execute("UPDATE session_events SET mode=?, reason=? WHERE id=?;", (mode_str, new_reason, row["id"]))


def prepare_session_start(mode: str, details: str, curr_boot: float) -> tuple:
    """Build session metadata dict and session_start HistoryEventInput."""
    sid, started_ep = uuid.uuid4().hex[:12], time.time()
    meta = {
        "active_session_id": sid, "active_session_pid": str(os.getpid()),
        "active_session_mode": str(mode or "LIVE"), "active_session_started_epoch": f"{started_ep:.3f}",
        "active_session_clean_exit": "0", "last_power_action": "",
    }
    if curr_boot > 0:
        meta["last_boot_time"] = f"{curr_boot:.3f}"
    start_ev = build_session_event(
        "session_start", "Smart Shutdown Session Started",
        reason=details or f"Mode: {mode}", mode=mode,
        metadata={"session_id": sid, "started_epoch": started_ep},
    )
    return meta, start_ev


def build_session_end_event(conn: sqlite3.Connection, reason: str) -> HistoryEventInput:
    """Read active session metadata and construct enriched session_end event."""
    rows = {r["key"]: str(r["value"]) for r in conn.execute("SELECT key, value FROM history_meta WHERE key IN ('active_session_id','active_session_mode','active_session_started_epoch');").fetchall()}
    sid, active_mode = rows.get("active_session_id", ""), rows.get("active_session_mode", "")
    meta: Dict[str, Any] = {"session_id": sid}
    try:
        started = float(rows["active_session_started_epoch"]) if "active_session_started_epoch" in rows else None
    except (TypeError, ValueError):
        started = None
    if started is not None:
        meta["duration_sec"] = round(max(0.0, time.time() - started), 3)
        meta["started_epoch"] = started
    return build_session_event("session_end", "Smart Shutdown Session Ended", reason=reason, mode=active_mode, metadata=meta)


def delete_all_events(conn: sqlite3.Connection) -> None:
    """Delete all rows across the 5 category tables."""
    for tbl in CATEGORY_TABLE_MAP.values():
        conn.execute(f"DELETE FROM {tbl};")


__all__ = [
    "quarantine_corrupt_db", "next_global_event_id", "find_event_by_uid",
    "insert_event_row", "insert_events_batch_rows", "fetch_category_counts",
    "count_all_events", "fetch_events", "update_power_failed_row",
    "update_active_session_row", "prepare_session_start", "build_session_end_event",
    "delete_all_events",
]
