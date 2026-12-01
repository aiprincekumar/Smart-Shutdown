# -*- coding: utf-8 -*-
"""
core.data_migration: Lossless migration of legacy DB and settings into DATA_DIR.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import suppress
import logging, os, sqlite3, time
from pathlib import Path
from typing import Any, Dict, Optional

from core.app_closer import is_running_under_test
from core.history.migration import ensure_history_schema
from core.paths import DATA_DIR, WORKSPACE_DIR
from core.settings_store import get_backup_path, load_settings_dict, save_json_dict_atomic

_DB_NAME = "smart_shutdown_history.db"
_SETTINGS_NAMES = ("smart_shutdown_settings.json", "sentinel_settings.json")


def _unlink_db_files(db_path: Path, include_main: bool = True) -> None:
    """Remove SQLite sidecars and optionally the main DB file."""
    sidecars = (Path(f"{db_path}-wal"), Path(f"{db_path}-shm"))
    for p in ((db_path, *sidecars) if include_main else sidecars):
        with suppress(OSError):
            p.unlink(missing_ok=True)


def _quarantine_corrupt_db(db_path: Path, logger: logging.Logger, exc: Exception) -> Path:
    """Move corrupt DB to `<name>.corrupt.<ts>` and remove sidecars."""
    ts, idx = int(time.time()), 1
    bak = Path(f"{db_path}.corrupt.{ts}")
    while bak.exists():
        bak = Path(f"{db_path}.corrupt.{ts}_{idx}")
        idx += 1
    if db_path.exists():
        os.replace(str(db_path), str(bak))
    _unlink_db_files(db_path, include_main=False)
    logger.warning(f"[MIGRATION] Corrupt DB quarantined -> {bak}: {exc}")
    return bak


def _table_exists(conn: sqlite3.Connection, name: str) -> bool:
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name=?;", (name,)).fetchone())


def _row_count(conn: sqlite3.Connection) -> int:
    if not _table_exists(conn, "history_events"):
        return 0
    return int(conn.execute("SELECT COUNT(*) FROM history_events;").fetchone()[0])


def _assert_ok(conn: sqlite3.Connection, label: str) -> None:
    qc = conn.execute("PRAGMA quick_check(1);").fetchone()
    if not qc or str(qc[0]).lower() != "ok":
        raise sqlite3.DatabaseError(f"{label} quick_check failed: {qc[0] if qc else 'empty'}")


def _verify_target(conn: sqlite3.Connection, min_rows: int) -> int:
    """Mark migration sentinel, checkpoint WAL, and assert integrity & count."""
    conn.execute("CREATE TABLE IF NOT EXISTS history_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);")
    conn.execute("INSERT INTO history_meta (key, value) VALUES ('migrated_from_root_v1', '1') ON CONFLICT(key) DO UPDATE SET value = excluded.value;")
    conn.commit()
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
    _assert_ok(conn, "target")
    count = _row_count(conn)
    if count < min_rows:
        raise sqlite3.DatabaseError(f"target rows {count} < {min_rows}")
    return count


def _backup_to_target(src: sqlite3.Connection, dst_db: Path, src_count: int) -> int:
    """Copy source DB atomically via sqlite3.backup into dst_db."""
    tmp_db = dst_db.with_name(f".{dst_db.stem}_mig_{int(time.time())}.tmp")
    tmp = None
    try:
        tmp = sqlite3.connect(str(tmp_db), timeout=5.0)
        src.backup(tmp)
        tmp.execute("PRAGMA journal_mode=WAL;")
        ensure_history_schema(tmp)
        rows = _verify_target(tmp, src_count)
        tmp.close(); tmp = None
        os.replace(str(tmp_db), str(dst_db))
        return rows
    finally:
        if tmp is not None:
            with suppress(Exception): tmp.close()
        _unlink_db_files(tmp_db, include_main=True)


def _merge_target(src: sqlite3.Connection, dst_db: Path, src_count: int) -> int:
    """Merge legacy rows into existing dst_db idempotently by event_uid."""
    dst = sqlite3.connect(str(dst_db), timeout=5.0)
    try:
        dst.execute("PRAGMA busy_timeout=5000;"); dst.execute("PRAGMA journal_mode=WAL;")
        _assert_ok(dst, "target")
        ensure_history_schema(dst, db_path=dst_db)
        pre = _row_count(dst)
        d_cols = [r[1] for r in dst.execute("PRAGMA table_info(history_events);").fetchall() if r[1] != "id"]
        s_cols = {r[1] for r in src.execute("PRAGMA table_info(history_events);").fetchall()}
        shared = [c for c in d_cols if c in s_cols]
        if shared:
            cs, qs = ", ".join(shared), ", ".join("?" for _ in shared)
            rows = src.execute(f"SELECT {cs} FROM history_events;").fetchall()
            dst.executemany(f"INSERT OR IGNORE INTO history_events ({cs}) VALUES ({qs});", [tuple(r) for r in rows])
        if _table_exists(src, "history_meta"):
            meta = src.execute("SELECT key, value FROM history_meta;").fetchall()
            dst.executemany("INSERT OR IGNORE INTO history_meta (key, value) VALUES (?, ?);", [tuple(r) for r in meta])
        return _verify_target(dst, max(pre, src_count))
    finally:
        with suppress(Exception): dst.close()


def _migrate_db(src: Path, dst: Path, logger: logging.Logger) -> Dict[str, Any]:
    """Migrate or merge root SQLite history DB into dst."""
    src_db, dst_db = src / _DB_NAME, dst / _DB_NAME
    if not src_db.exists():
        return {"db_status": "absent", "rows": 0}
    s_conn = None
    try:
        s_conn = sqlite3.connect(str(src_db), timeout=5.0)
        s_conn.execute("PRAGMA busy_timeout=5000;"); s_conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
        _assert_ok(s_conn, "source")
        src_count = _row_count(s_conn)
    except sqlite3.DatabaseError as exc:
        if s_conn is not None:
            with suppress(Exception): s_conn.close()
        return {"db_status": "quarantined", "quarantine_path": str(_quarantine_corrupt_db(src_db, logger, exc)), "rows": 0}
    try:
        fn, st = (_backup_to_target, "migrated") if not dst_db.exists() else (_merge_target, "merged")
        rows = fn(s_conn, dst_db, src_count)
    finally:
        with suppress(Exception): s_conn.close()
    _unlink_db_files(src_db, include_main=True)
    logger.info(f"[MIGRATION] DB {st} -> {dst_db} ({rows} rows).")
    return {"db_status": st, "rows": rows}


def _migrate_settings(src: Path, dst: Path, filename: str, logger: logging.Logger) -> Optional[str]:
    """Migrate JSON settings (+ .bak) without clobbering valid target settings."""
    s_json, d_json = src / filename, dst / filename
    s_bak = get_backup_path(s_json)
    if not s_json.exists() and not s_bak.exists():
        return None
    if d_json.exists() and load_settings_dict(d_json, logger=logger) is not None:
        with suppress(OSError):
            s_json.unlink(missing_ok=True); s_bak.unlink(missing_ok=True)
        return f"preserved:{filename}"
    data = load_settings_dict(s_json, logger=logger)
    if data is None or not save_json_dict_atomic(d_json, data, logger=logger):
        return None
    with suppress(OSError):
        s_json.unlink(missing_ok=True); s_bak.unlink(missing_ok=True)
    return filename


def migrate_legacy_root_data(
    src_dir: Optional[Path] = None,
    dst_dir: Optional[Path] = None,
    logger: Optional[logging.Logger] = None,
) -> Dict[str, Any]:
    """Migrate legacy root history DB and settings JSON into DATA_DIR."""
    if src_dir is None and dst_dir is None and is_running_under_test():
        return {"skipped": "test_mode", "db_status": "skipped", "settings_migrated": []}
    src = Path(src_dir) if src_dir is not None else WORKSPACE_DIR
    dst = Path(dst_dir) if dst_dir is not None else DATA_DIR
    if src.resolve() == dst.resolve():
        return {"skipped": "same_dir", "db_status": "skipped", "settings_migrated": []}
    log = logger or logging.getLogger("SmartShutdown")
    if (src / _DB_NAME).exists() or any((src / n).exists() or get_backup_path(src / n).exists() for n in _SETTINGS_NAMES):
        dst.mkdir(parents=True, exist_ok=True)
    db_res = _migrate_db(src, dst, log)
    migrated = [out for n in _SETTINGS_NAMES if (out := _migrate_settings(src, dst, n, log))]
    return {**db_res, "settings_migrated": migrated}
