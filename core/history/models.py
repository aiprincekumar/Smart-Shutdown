# -*- coding: utf-8 -*-
"""
core.history.models: Domain data models, SQLite schema constants, row serialization,
record normalization, and A3 KPI computation.
Zero tkinter dependencies; Rule 28 modularity compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from dataclasses import dataclass, field
from datetime import datetime
import json
import time
from typing import Any, Dict, Optional, Sequence, Tuple
import uuid

HISTORY_CATEGORIES: Tuple[str, ...] = ("power", "blockers", "snoozes", "dry_run", "sessions")

BLOCKER_TITLES: Dict[str, str] = {
    "process_tree_busy": "AI Process Tree Busy",
    "hardware_busy": "Hardware Activity Inhibitor",
    "cpu_busy": "CPU Threshold Inhibitor",
    "network_busy": "Network Threshold Inhibitor",
    "audio_active": "Audio Stream Inhibitor Active",
    "waiting_user_input": "Waiting for User Input",
}

_EXCLUDED_SHUTDOWN_TOKENS = ("hibernate", "sleep", "lock", "abort", "cancel", "fail", "dry", "simul", "demo")

HISTORY_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS history_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_uid TEXT UNIQUE NOT NULL,
    timestamp_epoch REAL NOT NULL,
    timestamp_iso TEXT NOT NULL,
    timestamp_display TEXT NOT NULL,
    category TEXT NOT NULL,
    event_code TEXT NOT NULL,
    title TEXT NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    mode TEXT NOT NULL DEFAULT '',
    target_action TEXT NOT NULL DEFAULT '',
    is_dry_run INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT '',
    pid INTEGER NOT NULL DEFAULT 0,
    metadata_json TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_history_ts ON history_events(timestamp_epoch DESC);
CREATE INDEX IF NOT EXISTS idx_history_cat_ts ON history_events(category, timestamp_epoch DESC);
CREATE INDEX IF NOT EXISTS idx_history_code ON history_events(event_code);
CREATE TABLE IF NOT EXISTS history_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""

INSERT_EVENT_SQL = (
    "INSERT OR IGNORE INTO history_events ("
    "event_uid, timestamp_epoch, timestamp_iso, timestamp_display, category, "
    "event_code, title, reason, mode, target_action, is_dry_run, status, "
    "source, pid, metadata_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);"
)
UPSERT_META_SQL = (
    "INSERT INTO history_meta (key, value) VALUES (?, ?) "
    "ON CONFLICT(key) DO UPDATE SET value = excluded.value;"
)


@dataclass
class HistoryEventInput:
    """Normalized input payload for persisting a history event."""

    category: str
    event_code: str
    title: str
    reason: str = ""
    mode: str = ""
    target_action: str = ""
    is_dry_run: bool = False
    status: str = ""
    source: str = "coordinator"
    pid: int = 0
    timestamp_epoch: Optional[float] = None
    event_uid: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


def format_epoch_local(epoch: Optional[float] = None) -> Tuple[str, str]:
    """Return local (timestamp_iso, timestamp_display) strings for an epoch value."""
    ts = time.time() if epoch is None else float(epoch)
    dt = datetime.fromtimestamp(ts)
    return dt.isoformat(timespec="seconds"), dt.strftime("%Y-%m-%d %H:%M:%S")


def normalize_category(raw: str) -> str:
    """Map raw event/category string to one of HISTORY_CATEGORIES."""
    low = str(raw or "").strip().lower()
    if low in HISTORY_CATEGORIES:
        return low
    if any(tok in low for tok in ("dry", "simul", "demo")):
        return "dry_run"
    if any(tok in low for tok in ("block", "inhibit")):
        return "blockers"
    if any(tok in low for tok in ("snooz", "paus", "timer_reset")) and "resum" not in low:
        return "snoozes"
    if any(tok in low for tok in ("power", "shutdown", "reboot", "restart", "hibernate", "sleep", "lock")):
        return "power"
    return "sessions"


def _parse_metadata_json(raw_val: Any) -> Tuple[str, Dict[str, Any]]:
    """Safely normalize metadata dict and compact JSON representation."""
    if isinstance(raw_val, dict):
        return json.dumps(raw_val, ensure_ascii=False, separators=(",", ":")), dict(raw_val)
    if isinstance(raw_val, str) and raw_val.strip():
        try:
            parsed = json.loads(raw_val)
            if isinstance(parsed, dict):
                return raw_val, parsed
        except (ValueError, TypeError):
            pass
    return "{}", {}


def _to_float(val: Any) -> Optional[float]:
    """Convert raw numeric value to float or None safely."""
    if val is None:
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _resolve_epoch(raw: Dict[str, Any]) -> float:
    """Extract numeric epoch timestamp from raw DB row or legacy event dict."""
    for key in ("timestamp_epoch", "_epoch"):
        parsed = _to_float(raw.get(key))
        if parsed is not None:
            return parsed
    return time.time()


def normalize_history_record(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize a SQLite row or legacy add_event dict into unified history schema."""
    epoch = _resolve_epoch(raw)
    iso_default, disp_default = format_epoch_local(epoch)
    raw_disp = str(raw.get("timestamp_display") or raw.get("timestamp") or "").strip()
    ts_display = disp_default if (not raw_disp or raw_disp.lower() == "just now") else raw_disp
    ts_iso = str(raw.get("timestamp_iso") or "").strip() or iso_default
    cat = normalize_category(str(raw.get("category") or raw.get("event_type") or ""))
    meta_raw = raw.get("metadata") if "metadata" in raw else raw.get("metadata_json")
    meta_json, meta_dict = _parse_metadata_json(meta_raw)
    return {
        "id": raw.get("id"),
        "event_uid": str(raw.get("event_uid") or ""),
        "timestamp_epoch": epoch,
        "_epoch": epoch,
        "timestamp_iso": ts_iso,
        "timestamp_display": ts_display,
        "timestamp": ts_display,
        "category": cat,
        "event_type": str(raw.get("event_type") or cat),
        "event_code": str(raw.get("event_code") or "").strip(),
        "title": str(raw.get("title") or ""),
        "reason": str(raw.get("reason") or ""),
        "mode": str(raw.get("mode") or ""),
        "target_action": str(raw.get("target_action") or ""),
        "is_dry_run": bool(raw.get("is_dry_run", False)),
        "status": str(raw.get("status") or ""),
        "source": str(raw.get("source") or ""),
        "pid": int(raw.get("pid") or 0),
        "metadata_json": meta_json,
        "metadata": meta_dict,
    }


def prepare_row_payload(ev: HistoryEventInput) -> Tuple[Tuple[Any, ...], Dict[str, Any]]:
    """Serialize a HistoryEventInput into SQLite row tuple and normalized dict."""
    rec = normalize_history_record({
        "event_uid": ev.event_uid or f"ev_{uuid.uuid4().hex[:16]}",
        "timestamp_epoch": ev.timestamp_epoch,
        "category": ev.category,
        "event_code": ev.event_code,
        "title": ev.title,
        "reason": ev.reason,
        "mode": ev.mode,
        "target_action": ev.target_action,
        "is_dry_run": bool(ev.is_dry_run),
        "status": ev.status,
        "source": ev.source,
        "pid": int(ev.pid or 0),
        "metadata": dict(ev.metadata or {}),
    })
    row = (
        rec["event_uid"], rec["timestamp_epoch"], rec["timestamp_iso"], rec["timestamp_display"],
        rec["category"], rec["event_code"], rec["title"], rec["reason"], rec["mode"],
        rec["target_action"], 1 if rec["is_dry_run"] else 0, rec["status"],
        rec["source"], rec["pid"], rec["metadata_json"],
    )
    return row, rec


def _is_reboot_event(code: str, title: str, etype: str, eff_dry: bool) -> bool:
    """Return True if normalized fields satisfy A3 Total Reboots rule."""
    if code:
        return code == "system_reboot"
    return (not eff_dry) and ("reboot" in title or "restart" in title or "reboot" in etype or "restart" in etype)


def _is_pause_event(code: str, title: str, etype: str) -> bool:
    """Return True if normalized fields satisfy A3 User Pauses rule."""
    if code:
        return code in ("countdown_paused", "user_snooze")
    has_tok = "pause" in title or "snooze" in title or "pause" in etype or "snooze" in etype
    excluded = any(t in title or t in etype for t in ("auto", "resume"))
    return has_tok and not excluded


def _is_clean_shutdown_event(ev: Dict[str, Any], ctx: Tuple[str, str, str, str, bool]) -> bool:
    """Return True if normalized fields satisfy A3 Shutdown-only Clean Shutdowns rule."""
    code, cat, title, etype, eff_dry = ctx
    status = str(ev.get("status") or "").strip().lower()
    action = str(ev.get("target_action") or "").strip().lower()
    if eff_dry or status == "failed":
        return False
    if code:
        return code in ("shutdown_executed", "force_shutdown") and action in ("", "shutdown")
    reason = str(ev.get("reason") or "").strip().lower()
    has_tok = "shutdown" in title or "clean" in title or "shutdown" in etype or "clean" in etype
    blocked = any(tok in title or tok in reason or tok in action for tok in _EXCLUDED_SHUTDOWN_TOKENS)
    return cat == "power" and has_tok and not blocked


def compute_history_kpis(events: Sequence[Dict[str, Any]]) -> Dict[str, int]:
    """Compute exact A3 KPIs (reboots, pauses, shutdowns) over normalized or legacy events."""
    reboots, pauses, shutdowns = 0, 0, 0
    for ev in events:
        code = str(ev.get("event_code") or "").strip().lower()
        cat = normalize_category(str(ev.get("category") or ev.get("event_type") or ""))
        etype = str(ev.get("event_type") or cat).strip().lower()
        title = str(ev.get("title") or "").strip().lower()
        eff_dry = bool(ev.get("is_dry_run", False)) or cat == "dry_run" or code == "dry_run_power"
        if _is_reboot_event(code, title, etype, eff_dry):
            reboots += 1
        if _is_pause_event(code, title, etype):
            pauses += 1
        if _is_clean_shutdown_event(ev, (code, cat, title, etype, eff_dry)):
            shutdowns += 1
    return {"reboots": reboots, "pauses": pauses, "shutdowns": shutdowns}


__all__ = [
    "HISTORY_CATEGORIES", "BLOCKER_TITLES", "HISTORY_SCHEMA_SQL",
    "INSERT_EVENT_SQL", "UPSERT_META_SQL", "HistoryEventInput",
    "format_epoch_local", "normalize_category", "normalize_history_record",
    "prepare_row_payload", "compute_history_kpis",
]
