# -*- coding: utf-8 -*-
"""
core.history.schema: Multi-table SQLite v2 DDL, history_events VIEW, INSTEAD OF
triggers, category column mapping, and category field extraction helpers.
Zero tkinter dependencies; Rule 28 modularity compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from typing import Any, Dict, Tuple

SCHEMA_VERSION = "2"

BASE_COLUMNS: Tuple[str, ...] = (
    "id", "event_uid", "timestamp_epoch", "timestamp_iso", "timestamp_display",
    "category", "event_code", "title", "reason", "mode", "target_action",
    "is_dry_run", "status", "source", "pid", "metadata_json",
)
BASE_INSERT_COLS: Tuple[str, ...] = BASE_COLUMNS[1:]

CATEGORY_TABLE_MAP: Dict[str, str] = {
    "power": "power_events",
    "blockers": "blocker_events",
    "sessions": "session_events",
    "snoozes": "snooze_events",
    "dry_run": "dry_run_events",
}

CATEGORY_EXTRA_COLS: Dict[str, Tuple[str, ...]] = {
    "power_events": ("action_type", "is_forced", "apps_closed_count", "command_str", "boot_time_epoch"),
    "blocker_events": ("blocker_key", "tripped_resource", "metric_value", "threshold_value", "cooldown_sec"),
    "session_events": ("session_id", "duration_sec", "prev_mode", "new_mode", "config_changed_keys", "startup_enabled"),
    "snooze_events": ("snooze_delta_sec", "remaining_sec", "trigger_kind"),
    "dry_run_events": ("simulated_action", "simulated_count", "original_category"),
}
ALL_CATEGORY_EXTRA_COLS: Tuple[str, ...] = tuple(c for cols in CATEGORY_EXTRA_COLS.values() for c in cols)

POWER_EVENT_CODES = frozenset({
    "shutdown_executed", "force_shutdown", "power_hibernate", "power_sleep",
    "power_lock", "power_action_failed", "system_reboot", "pre_shutdown_grace",
    "wm_close_dispatched", "antigravity_terminated", "force_close_apps_executed", "monitor_power_off",
})
_POWER_ACTION_TYPES = {
    "wm_close_dispatched": "Grace WM_CLOSE",
    "antigravity_terminated": "Terminate Antigravity",
    "force_close_apps_executed": "Force Close Apps",
    "monitor_power_off": "Monitor DPMS Off",
    "system_reboot": "System Reboot",
}
_BLOCKER_RESOURCES = {
    "ai_busy_transcript": "ai_transcript", "transcripts_active": "ai_transcript",
    "process_tree_busy": "process_tree", "audio_active": "audio",
    "waiting_user_input": "waiting_user", "cpu_busy": "cpu_busy",
    "network_busy": "network_busy", "hardware_busy": "hardware", "bypass_toggled": "bypass",
}

_BASE_DDL = (
    "id INTEGER PRIMARY KEY,event_uid TEXT UNIQUE NOT NULL,timestamp_epoch REAL NOT NULL,"
    "timestamp_iso TEXT NOT NULL,timestamp_display TEXT NOT NULL,category TEXT NOT NULL,"
    "event_code TEXT NOT NULL,title TEXT NOT NULL,reason TEXT NOT NULL DEFAULT '',"
    "mode TEXT NOT NULL DEFAULT '',target_action TEXT NOT NULL DEFAULT '',"
    "is_dry_run INTEGER NOT NULL DEFAULT 0,status TEXT NOT NULL DEFAULT '',"
    "source TEXT NOT NULL DEFAULT '',pid INTEGER NOT NULL DEFAULT 0,metadata_json TEXT NOT NULL DEFAULT '{}'"
)
_TABLE_SPECS = (
    ("power_events", "action_type TEXT NOT NULL DEFAULT '',is_forced INTEGER NOT NULL DEFAULT 0,apps_closed_count INTEGER NOT NULL DEFAULT 0,command_str TEXT NOT NULL DEFAULT '',boot_time_epoch REAL", ("idx_power_ts ON power_events(timestamp_epoch DESC)", "idx_power_code ON power_events(event_code)")),
    ("blocker_events", "blocker_key TEXT NOT NULL DEFAULT '',tripped_resource TEXT NOT NULL DEFAULT '',metric_value REAL,threshold_value REAL,cooldown_sec REAL NOT NULL DEFAULT 300.0", ("idx_blocker_ts ON blocker_events(timestamp_epoch DESC)", "idx_blocker_key_ts ON blocker_events(blocker_key, timestamp_epoch DESC)")),
    ("session_events", "session_id TEXT NOT NULL DEFAULT '',duration_sec REAL,prev_mode TEXT NOT NULL DEFAULT '',new_mode TEXT NOT NULL DEFAULT '',config_changed_keys TEXT NOT NULL DEFAULT '',startup_enabled INTEGER", ("idx_session_ts ON session_events(timestamp_epoch DESC)", "idx_session_code_sid ON session_events(event_code, session_id)")),
    ("snooze_events", "snooze_delta_sec INTEGER NOT NULL DEFAULT 0,remaining_sec INTEGER NOT NULL DEFAULT 0,trigger_kind TEXT NOT NULL DEFAULT ''", ("idx_snooze_ts ON snooze_events(timestamp_epoch DESC)", "idx_snooze_code ON snooze_events(event_code)")),
    ("dry_run_events", "simulated_action TEXT NOT NULL DEFAULT '',simulated_count INTEGER NOT NULL DEFAULT 0,original_category TEXT NOT NULL DEFAULT ''", ("idx_dry_run_ts ON dry_run_events(timestamp_epoch DESC)", "idx_dry_run_code ON dry_run_events(event_code)")),
)
HISTORY_TABLES_SQL = "\n".join(
    [f"CREATE TABLE IF NOT EXISTS {t} ({_BASE_DDL},{cols});\n" + "\n".join(f"CREATE INDEX IF NOT EXISTS {idx};" for idx in idxs) for t, cols, idxs in _TABLE_SPECS]
    + ["CREATE TABLE IF NOT EXISTS history_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);", "INSERT OR IGNORE INTO history_meta (key, value) VALUES ('last_event_id', '0');"]
)

_MAX_ID_UNION = " UNION ALL ".join(
    [f"SELECT COALESCE(MAX(id),0) AS m FROM {t}" for t in CATEGORY_TABLE_MAP.values()]
    + ["SELECT CAST(value AS INTEGER) AS m FROM history_meta WHERE key='last_event_id'"]
)
_NEXT_ID_EXPR = f"COALESCE(NEW.id, 1 + COALESCE((SELECT MAX(m) FROM ({_MAX_ID_UNION})), 0))"
_SYNC_LAST_ID_SQL = f"UPDATE history_meta SET value=CAST((SELECT MAX(m) FROM ({_MAX_ID_UNION})) AS TEXT) WHERE key='last_event_id';"


def _build_insert_trigger(trig: str, when_sql: str, tbl: str, cat_ctx: Tuple[str, str, str]) -> str:
    """Build an INSTEAD OF INSERT trigger routing history_events VIEW inserts."""
    cat_v, dry_v, extra_sql = cat_ctx
    cols = ",".join(BASE_COLUMNS + CATEGORY_EXTRA_COLS[tbl])
    return (
        f"CREATE TRIGGER IF NOT EXISTS {trig} INSTEAD OF INSERT ON history_events WHEN {when_sql} BEGIN\n"
        f"INSERT OR IGNORE INTO {tbl} ({cols}) VALUES ({_NEXT_ID_EXPR},NEW.event_uid,NEW.timestamp_epoch,"
        f"NEW.timestamp_iso,NEW.timestamp_display,{cat_v},NEW.event_code,NEW.title,COALESCE(NEW.reason,''),"
        f"COALESCE(NEW.mode,''),COALESCE(NEW.target_action,''),{dry_v},COALESCE(NEW.status,''),"
        f"COALESCE(NEW.source,''),COALESCE(NEW.pid,0),COALESCE(NEW.metadata_json,'{{}}'),{extra_sql});\n"
        f"{_SYNC_LAST_ID_SQL}\nEND;"
    )


_JM = "COALESCE(NEW.metadata_json,'{}')"
_JX = lambda p: f"CASE WHEN json_valid({_JM}) THEN json_extract({_JM},'$.{p}') ELSE NULL END"
_VIEW_SQL = "CREATE VIEW IF NOT EXISTS history_events AS\n" + "\nUNION ALL\n".join(f"SELECT {','.join(BASE_COLUMNS)} FROM {t}" for t in CATEGORY_TABLE_MAP.values()) + ";"
_DEL_TRIGGER_SQL = "CREATE TRIGGER IF NOT EXISTS trg_history_delete INSTEAD OF DELETE ON history_events BEGIN\n" + "\n".join(f"DELETE FROM {t} WHERE event_uid=OLD.event_uid;" for t in CATEGORY_TABLE_MAP.values()) + "\nEND;"

HISTORY_VIEW_AND_TRIGGERS_STATEMENTS: Tuple[str, ...] = (
    _VIEW_SQL,
    _build_insert_trigger("trg_history_insert_dry_run", "COALESCE(NEW.is_dry_run,0)=1 OR LOWER(COALESCE(NEW.category,''))='dry_run'", "dry_run_events", ("'dry_run'", "1", "COALESCE(NEW.target_action,''),0,COALESCE(NEW.category,'')")),
    _build_insert_trigger("trg_history_insert_power", "COALESCE(NEW.is_dry_run,0)=0 AND (LOWER(COALESCE(NEW.category,''))='power' OR LOWER(COALESCE(NEW.event_code,''))='system_reboot')", "power_events", ("'power'", "0", "COALESCE(NEW.target_action,''),CASE WHEN LOWER(COALESCE(NEW.event_code,'')) IN ('force_shutdown','force_close_apps_executed') THEN 1 ELSE 0 END,0,'',NULL")),
    _build_insert_trigger("trg_history_insert_blockers", "COALESCE(NEW.is_dry_run,0)=0 AND LOWER(COALESCE(NEW.category,''))='blockers'", "blocker_events", ("'blockers'", "0", f"COALESCE({_JX('blocker_key')},''),'',NULL,NULL,300.0")),
    _build_insert_trigger("trg_history_insert_snoozes", "COALESCE(NEW.is_dry_run,0)=0 AND LOWER(COALESCE(NEW.category,''))='snoozes'", "snooze_events", ("'snoozes'", "0", "0,0,COALESCE(NEW.event_code,'')")),
    _build_insert_trigger("trg_history_insert_sessions", "COALESCE(NEW.is_dry_run,0)=0 AND LOWER(COALESCE(NEW.category,'')) NOT IN ('power','blockers','snoozes','dry_run') AND LOWER(COALESCE(NEW.event_code,''))!='system_reboot'", "session_events", ("'sessions'", "0", f"COALESCE({_JX('session_id')},''),{_JX('duration_sec')},'','','',NULL")),
    _DEL_TRIGGER_SQL,
)
HISTORY_VIEW_AND_TRIGGERS_SQL = "\n".join(HISTORY_VIEW_AND_TRIGGERS_STATEMENTS)
HISTORY_SCHEMA_SQL = HISTORY_TABLES_SQL + "\n" + HISTORY_VIEW_AND_TRIGGERS_SQL
INSERT_EVENT_SQL = f"INSERT OR IGNORE INTO history_events ({','.join(BASE_INSERT_COLS)}) VALUES ({','.join('?' for _ in BASE_INSERT_COLS)});"
UPSERT_META_SQL = "INSERT INTO history_meta (key,value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value;"


def build_table_insert_sql(table_name: str) -> str:
    """Build parameterized INSERT OR IGNORE SQL for a specific category table."""
    cols = BASE_COLUMNS + CATEGORY_EXTRA_COLS[table_name]
    return f"INSERT OR IGNORE INTO {table_name} ({','.join(cols)}) VALUES ({','.join('?' for _ in cols)});"


def resolve_target_table(rec: Dict[str, Any]) -> str:
    """Resolve physical category table name for a normalized or raw history record."""
    cat = str(rec.get("category") or rec.get("event_type") or "").strip().lower()
    code = str(rec.get("event_code") or "").strip().lower()
    if bool(rec.get("is_dry_run", False)) or cat == "dry_run" or code in ("dry_run_power", "force_close_apps_simulated"):
        return "dry_run_events"
    if cat == "power" or code in POWER_EVENT_CODES:
        return "power_events"
    if cat == "blockers":
        return "blocker_events"
    if cat == "snoozes":
        return "snooze_events"
    return "session_events"


def _pick(rec: Dict[str, Any], meta: Dict[str, Any], *keys: str) -> Any:
    """Return first non-None value across rec then meta for given keys."""
    for src in (rec, meta):
        for k in keys:
            if k in src and src[k] is not None:
                return src[k]
    return None


def _num(val: Any, as_int: bool = False) -> Any:
    """Parse numeric value into int/float or return None."""
    if val is None or val == "":
        return None
    try:
        return int(float(val)) if as_int else float(val)
    except (TypeError, ValueError):
        return None


def _extract_power_fields(rec: Dict[str, Any], meta: Dict[str, Any]) -> Dict[str, Any]:
    """Extract typed columns for power_events."""
    code = str(rec.get("event_code") or "").strip().lower()
    cmd = _pick(rec, meta, "command_str", "command")
    cmd_str = " ".join(str(x) for x in cmd) if isinstance(cmd, (list, tuple)) else str(cmd or "")
    closed = _pick(rec, meta, "apps_closed_count", "closed_count")
    if closed is None:
        closed = next((len(meta[k]) for k in ("pids", "windows", "processes") if isinstance(meta.get(k), list)), 0)
    forced = _pick(rec, meta, "is_forced")
    is_forced = int(bool(forced)) if forced is not None else int(code in ("force_shutdown", "force_close_apps_executed") or "force" in str(rec.get("title") or "").lower())
    return {
        "action_type": str(_pick(rec, meta, "action_type") or _POWER_ACTION_TYPES.get(code) or rec.get("target_action") or ""),
        "is_forced": is_forced, "apps_closed_count": _num(closed, True) or 0,
        "command_str": cmd_str, "boot_time_epoch": _num(_pick(rec, meta, "boot_time_epoch", "curr_boot_time")),
    }


def _extract_blocker_fields(rec: Dict[str, Any], meta: Dict[str, Any]) -> Dict[str, Any]:
    """Extract typed columns for blocker_events."""
    code = str(rec.get("event_code") or "").strip().lower()
    raw_key = _pick(rec, meta, "blocker_key") or ("bypass_toggled" if code == "bypass_toggled" else "")
    if not raw_key and str(rec.get("reason") or "").strip().lower() in _BLOCKER_RESOURCES:
        raw_key = rec["reason"]
    key = str(raw_key).strip().lower()
    metric = _pick(rec, meta, "metric_value")
    if metric is None and key in ("ai_busy_transcript", "transcripts_active"):
        metric = meta.get("active_count")
    cool = _num(_pick(rec, meta, "cooldown_sec"))
    return {
        "blocker_key": key, "tripped_resource": str(_pick(rec, meta, "tripped_resource") or _BLOCKER_RESOURCES.get(key, "")).strip(),
        "metric_value": _num(metric), "threshold_value": _num(_pick(rec, meta, "threshold_value")),
        "cooldown_sec": 300.0 if cool is None else cool,
    }


def _extract_session_fields(rec: Dict[str, Any], meta: Dict[str, Any]) -> Dict[str, Any]:
    """Extract typed columns for session_events."""
    code = str(rec.get("event_code") or "").strip().lower()
    rk = _pick(rec, meta, "config_changed_keys")
    if rk is None and isinstance(meta.get("changed"), dict):
        rk = sorted(str(k) for k in meta["changed"].keys())
    st_raw = _pick(rec, meta, "startup_enabled")
    if st_raw is None and code == "startup_toggled":
        txt = f"{rec.get('title', '')} {rec.get('reason', '')}".lower()
        st_val = 1 if "enabled" in txt else (0 if "disabled" in txt else None)
    else:
        st_val = (1 if bool(st_raw) else 0) if st_raw is not None else None
    return {
        "session_id": str(_pick(rec, meta, "session_id", "prev_session_id") or ""),
        "duration_sec": _num(_pick(rec, meta, "duration_sec")),
        "prev_mode": str(_pick(rec, meta, "prev_mode") or ""),
        "new_mode": str(_pick(rec, meta, "new_mode") or (rec.get("mode") if code == "mode_changed" else "") or ""),
        "config_changed_keys": ",".join(str(x) for x in rk) if isinstance(rk, (list, tuple)) else str(rk or ""),
        "startup_enabled": st_val,
    }


def _extract_snooze_fields(rec: Dict[str, Any], meta: Dict[str, Any]) -> Dict[str, Any]:
    """Extract typed columns for snooze_events."""
    return {
        "snooze_delta_sec": _num(_pick(rec, meta, "snooze_delta_sec", "delta_sec"), True) or 0,
        "remaining_sec": _num(_pick(rec, meta, "remaining_sec", "remaining_seconds"), True) or 0,
        "trigger_kind": str(_pick(rec, meta, "trigger_kind") or rec.get("event_code") or ""),
    }


def _extract_dry_run_fields(rec: Dict[str, Any], meta: Dict[str, Any]) -> Dict[str, Any]:
    """Extract typed columns for dry_run_events."""
    cnt = _pick(rec, meta, "simulated_count", "apps_closed_count")
    if cnt is None and isinstance(meta.get("pids"), list):
        cnt = len(meta["pids"])
    return {
        "simulated_action": str(_pick(rec, meta, "simulated_action") or rec.get("target_action") or meta.get("action") or ""),
        "simulated_count": _num(cnt, True) or 0,
        "original_category": str(_pick(rec, meta, "original_category") or ""),
    }


_EXTRACTORS = {
    "power_events": _extract_power_fields, "blocker_events": _extract_blocker_fields,
    "session_events": _extract_session_fields, "snooze_events": _extract_snooze_fields,
    "dry_run_events": _extract_dry_run_fields,
}


def extract_category_fields(rec: Dict[str, Any]) -> Dict[str, Any]:
    """Extract category-specific SQLite column values from normalized record and metadata."""
    meta = rec.get("metadata") if isinstance(rec.get("metadata"), dict) else {}
    return _EXTRACTORS[resolve_target_table(rec)](rec, meta)


__all__ = [
    "SCHEMA_VERSION", "BASE_COLUMNS", "BASE_INSERT_COLS", "CATEGORY_TABLE_MAP",
    "CATEGORY_EXTRA_COLS", "ALL_CATEGORY_EXTRA_COLS", "POWER_EVENT_CODES",
    "HISTORY_TABLES_SQL", "HISTORY_VIEW_AND_TRIGGERS_STATEMENTS",
    "HISTORY_VIEW_AND_TRIGGERS_SQL", "HISTORY_SCHEMA_SQL", "INSERT_EVENT_SQL",
    "UPSERT_META_SQL", "build_table_insert_sql", "resolve_target_table", "extract_category_fields",
]
