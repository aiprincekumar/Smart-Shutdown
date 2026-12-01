# -*- coding: utf-8 -*-
"""
core.history.migration: Schema detection, lossless atomic v1 -> v2 SQLite migration,
pre-migration sqlite3.backup snapshots, and log_import selective re-backfill helper.
Zero tkinter dependencies; Rule 28 modularity compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import logging
from pathlib import Path
import sqlite3
from typing import Any, Optional

from core.history.models import prepare_table_row_from_record
from core.history.schema import (
    CATEGORY_TABLE_MAP,
    HISTORY_SCHEMA_SQL,
    HISTORY_TABLES_SQL,
    HISTORY_VIEW_AND_TRIGGERS_STATEMENTS,
    SCHEMA_VERSION,
    UPSERT_META_SQL,
)


def detect_history_object_type(conn: sqlite3.Connection) -> Optional[str]:
    """Return 'table', 'view', or None for `history_events` in sqlite_master."""
    row = conn.execute(
        "SELECT type FROM sqlite_master WHERE name = 'history_events' AND type IN ('table', 'view');"
    ).fetchone()
    return str(row[0]) if row else None


def create_pre_migration_backup(
    db_path: Optional[Path],
    logger: Optional[logging.Logger] = None,
) -> Optional[Path]:
    """Create `<db_path>.v1.bak` via sqlite3.backup if absent before v1 -> v2 upgrade."""
    if db_path is None or str(db_path) == ":memory:":
        return None
    src_path = Path(db_path)
    if not src_path.exists():
        return None
    bak_path = Path(f"{src_path}.v1.bak")
    if bak_path.exists():
        return bak_path
    src = sqlite3.connect(str(src_path), timeout=5.0)
    dst = sqlite3.connect(str(bak_path), timeout=5.0)
    try:
        src.backup(dst)
        dst.commit()
    finally:
        dst.close()
        src.close()
    if logger is not None:
        logger.info(f"[HISTORY] Pre-migration v1 backup written to {bak_path}")
    return bak_path


def _assert_quick_check(conn: sqlite3.Connection, label: str) -> None:
    """Assert SQLite PRAGMA quick_check(1) returns 'ok'."""
    qc = conn.execute("PRAGMA quick_check(1);").fetchone()
    if not qc or str(qc[0]).lower() != "ok":
        raise sqlite3.DatabaseError(f"{label} quick_check failed: {qc[0] if qc else 'empty'}")


def _copy_v1_rows(conn: sqlite3.Connection) -> int:
    """Stream all legacy v1 rows into the 5 category tables preserving original ids."""
    cols = [r[1] for r in conn.execute("PRAGMA table_info(history_events);").fetchall()]
    rows = conn.execute("SELECT * FROM history_events ORDER BY id ASC;").fetchall()
    max_id = 0
    for raw in rows:
        raw_dict = dict(zip(cols, raw))
        orig_id = raw_dict.get("id")
        ev_id = int(orig_id) if orig_id is not None else (max_id + 1)
        max_id = max(max_id, ev_id)
        _tbl, sql, full_tuple, _norm = prepare_table_row_from_record(raw_dict, event_id=ev_id)
        conn.execute(sql, full_tuple)
    return max_id


def _max_id_across_tables(conn: sqlite3.Connection) -> int:
    """Read current maximum id across all 5 category tables and history_meta."""
    row = conn.execute(
        "SELECT COALESCE(MAX(m), 0) FROM ("
        "SELECT COALESCE(MAX(id), 0) AS m FROM power_events "
        "UNION ALL SELECT COALESCE(MAX(id), 0) AS m FROM blocker_events "
        "UNION ALL SELECT COALESCE(MAX(id), 0) AS m FROM session_events "
        "UNION ALL SELECT COALESCE(MAX(id), 0) AS m FROM snooze_events "
        "UNION ALL SELECT COALESCE(MAX(id), 0) AS m FROM dry_run_events "
        "UNION ALL SELECT CAST(value AS INTEGER) AS m FROM history_meta WHERE key = 'last_event_id'"
        ");"
    ).fetchone()
    return int(row[0]) if row and row[0] is not None else 0


def _migrate_v1_to_v2(
    conn: sqlite3.Connection,
    db_path: Optional[Path],
    logger: Optional[logging.Logger],
) -> str:
    """Atomically upgrade monolithic v1 `history_events` table into v2 5-table schema."""
    _assert_quick_check(conn, "pre_v2")
    create_pre_migration_backup(db_path, logger=logger)
    conn.executescript(HISTORY_TABLES_SQL)
    conn.execute("BEGIN IMMEDIATE;")
    try:
        src_count = int(conn.execute("SELECT COUNT(*) FROM history_events;").fetchone()[0])
        max_id = _copy_v1_rows(conn)
        dst_count = sum(int(conn.execute(f"SELECT COUNT(*) FROM {tbl};").fetchone()[0]) for tbl in CATEGORY_TABLE_MAP.values())
        if dst_count < src_count:
            raise sqlite3.DatabaseError(f"v1->v2 migration count mismatch: dst={dst_count} < src={src_count}")
        for idx_name in ("idx_history_ts", "idx_history_cat_ts", "idx_history_code"):
            conn.execute(f"DROP INDEX IF EXISTS {idx_name};")
        conn.execute("DROP TABLE history_events;")
        for stmt in HISTORY_VIEW_AND_TRIGGERS_STATEMENTS:
            conn.execute(stmt)
        meta_max = max(max_id, _max_id_across_tables(conn))
        conn.executemany(UPSERT_META_SQL, [("schema_version", SCHEMA_VERSION), ("migrated_v1_to_v2", "1"), ("last_event_id", str(meta_max))])
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    if db_path is not None and str(db_path) != ":memory:":
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
    _assert_quick_check(conn, "post_v2")
    return "migrated_v1_to_v2"


def ensure_history_schema(
    conn: sqlite3.Connection,
    db_path: Optional[Path] = None,
    logger: Optional[logging.Logger] = None,
) -> str:
    """Ensure SQLite connection is initialized or migrated to v2 multi-table schema."""
    obj_type = detect_history_object_type(conn)
    if obj_type == "table":
        return _migrate_v1_to_v2(conn, db_path=db_path, logger=logger)
    conn.executescript(HISTORY_SCHEMA_SQL)
    max_id = _max_id_across_tables(conn)
    conn.executemany(UPSERT_META_SQL, [("schema_version", SCHEMA_VERSION), ("last_event_id", str(max_id))])
    conn.commit()
    return "verified_v2" if obj_type == "view" else "created_v2"


_POWER_DEDUP_CODES = frozenset({
    "shutdown_executed",
    "force_shutdown",
    "power_hibernate",
    "power_sleep",
    "power_lock",
    "power_action_failed",
})


def _resolve_rebackfill_target(log_path: Optional[Path]) -> Optional[Path]:
    """Resolve log file path for re-backfill while guarding test runs."""
    from core.app_closer import is_running_under_test
    from core.config import DEFAULT_LOG_FILE

    if log_path is None:
        if is_running_under_test():
            return None
        target = Path(DEFAULT_LOG_FILE)
    else:
        target = Path(log_path)
    return target if target.exists() else None


def _snapshot_live_rows(conn: sqlite3.Connection) -> list:
    """Snapshot surviving non-log_import rows as (epoch, display, event_code) tuples."""
    rows = conn.execute(
        "SELECT timestamp_epoch, timestamp_display, event_code FROM history_events "
        "WHERE COALESCE(source, '') != 'log_import';"
    ).fetchall()
    return [(float(r[0]), str(r[1] or "").strip(), str(r[2] or "").strip().lower()) for r in rows]


def _matches_live_row(ev: Any, live_rows: list) -> bool:
    """Return True if parsed log event overlaps or is masked by an existing live row."""
    from core.history.models import format_epoch_local

    code = str(getattr(ev, "event_code", "") or "").strip().lower()
    epoch = float(getattr(ev, "timestamp_epoch", 0.0) or 0.0)
    _, disp = format_epoch_local(epoch)
    is_power = code in _POWER_DEDUP_CODES
    for live_ep, live_disp, live_code in live_rows:
        dt = abs(epoch - live_ep)
        if live_code == code and (dt <= 5.0 or (disp and live_disp == disp)):
            return True
        if is_power and live_code in _POWER_DEDUP_CODES and dt <= 10.0:
            return True
    return False


def rebackfill_log_imports(store: Any, log_path: Optional[Path] = None) -> int:
    """Replace only `source='log_import'` rows while filtering duplicates against live rows."""
    from core.history.log_importer import parse_legacy_log_lines
    from core.history.queries import insert_events_batch_rows

    target = _resolve_rebackfill_target(log_path)
    if target is None:
        return 0
    with target.open("r", encoding="utf-8-sig", errors="replace") as handle:
        parsed_events = parse_legacy_log_lines(handle)

    with store._lock:
        if store._conn is None:
            return 0
        live_rows = _snapshot_live_rows(store._conn)
        filtered = [ev for ev in parsed_events if not _matches_live_row(ev, live_rows)]
        max_id = _max_id_across_tables(store._conn)
        try:
            for tbl in CATEGORY_TABLE_MAP.values():
                store._conn.execute(f"DELETE FROM {tbl} WHERE source = 'log_import';")
            store._conn.executemany(UPSERT_META_SQL, [("log_imported_v1", "0"), ("last_event_id", str(max_id))])
            inserted = insert_events_batch_rows(store._conn, filtered, meta_updates={"log_imported_v1": "1"})
            store._conn.commit()
        except Exception:
            store._conn.rollback()
            raise
        store.checkpoint_wal()
        return int(inserted)


__all__ = [
    "detect_history_object_type",
    "create_pre_migration_backup",
    "ensure_history_schema",
    "rebackfill_log_imports",
]
