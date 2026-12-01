# -*- coding: utf-8 -*-
"""
core.history.models: Domain data models, schema re-exports, row serialization,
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

from core.history.schema import (
    ALL_CATEGORY_EXTRA_COLS, CATEGORY_EXTRA_COLS, CATEGORY_TABLE_MAP,
    HISTORY_SCHEMA_SQL, INSERT_EVENT_SQL, POWER_EVENT_CODES, SCHEMA_VERSION,
    UPSERT_META_SQL, build_table_insert_sql, extract_category_fields, resolve_target_table,
)

HISTORY_CATEGORIES: Tuple[str, ...] = ("power", "blockers", "snoozes", "dry_run", "sessions")
BLOCKER_TITLES: Dict[str, str] = {
    "process_tree_busy": "AI Process Tree Busy",
    "ai_busy_transcript": "AI Transcript Busy",
    "transcripts_active": "AI Transcript Busy",
    "hardware_busy": "Hardware Activity Inhibitor",
    "cpu_busy": "CPU Threshold Inhibitor",
    "network_busy": "Network Threshold Inhibitor",
    "audio_active": "Audio Stream Inhibitor Active",
    "waiting_user_input": "Waiting for User Input",
}
_EXCLUDED_SHUTDOWN_TOKENS = ("hibernate", "sleep", "lock", "abort", "cancel", "fail", "dry", "simul", "demo")
_POWER_TOKENS = (
    "power", "shutdown", "reboot", "restart", "hibernate", "sleep", "lock",
    "wm_close", "antigravity_terminated", "force_close_apps", "monitor_power",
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
    if "instance_lock" in low or "stale_instance" in low:
        return "sessions"
    if any(tok in low for tok in ("block", "inhibit")):
        return "blockers"
    if (any(tok in low for tok in ("snooz", "paus", "timer_reset")) or low == "countdown_armed") and "resum" not in low:
        return "snoozes"
    if any(tok in low for tok in _POWER_TOKENS):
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


def _resolve_epoch(raw: Dict[str, Any]) -> float:
    """Extract numeric epoch timestamp from raw DB row or legacy event dict."""
    for key in ("timestamp_epoch", "_epoch"):
        val = raw.get(key)
        if val is not None:
            try:
                return float(val)
            except (TypeError, ValueError):
                pass
    return time.time()


def _resolve_cat_and_dry(raw: Dict[str, Any], meta_dict: Dict[str, Any]) -> Tuple[str, bool, str]:
    """Resolve canonical (category, is_dry_run, original_category)."""
    code = str(raw.get("event_code") or "").strip().lower()
    raw_cat = normalize_category(str(raw.get("category") or raw.get("event_type") or code))
    is_dry = bool(raw.get("is_dry_run", False)) or raw_cat == "dry_run" or code in ("dry_run_power", "force_close_apps_simulated")
    orig_cat = str(raw.get("original_category") or meta_dict.get("original_category") or "").strip().lower()
    if is_dry:
        if not orig_cat and raw_cat != "dry_run":
            orig_cat = raw_cat
        if not orig_cat and (code == "dry_run_power" or code in POWER_EVENT_CODES or raw.get("target_action")):
            orig_cat = "power"
        return "dry_run", True, orig_cat
    return ("power", False, orig_cat) if code in POWER_EVENT_CODES else (raw_cat, False, orig_cat)


def normalize_history_record(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize a SQLite row or legacy add_event dict into unified history schema."""
    epoch = _resolve_epoch(raw)
    iso_def, disp_def = format_epoch_local(epoch)
    raw_disp = str(raw.get("timestamp_display") or raw.get("timestamp") or "").strip()
    ts_display = disp_def if (not raw_disp or raw_disp.lower() == "just now") else raw_disp
    meta_json, meta_dict = _parse_metadata_json(raw.get("metadata") if "metadata" in raw else raw.get("metadata_json"))
    cat, is_dry, orig_cat = _resolve_cat_and_dry(raw, meta_dict)
    rec: Dict[str, Any] = {
        "id": raw.get("id"), "event_uid": str(raw.get("event_uid") or ""),
        "timestamp_epoch": epoch, "_epoch": epoch,
        "timestamp_iso": str(raw.get("timestamp_iso") or "").strip() or iso_def,
        "timestamp_display": ts_display, "timestamp": ts_display,
        "category": cat, "event_type": str(raw.get("event_type") or cat),
        "event_code": str(raw.get("event_code") or "").strip(),
        "title": str(raw.get("title") or ""), "reason": str(raw.get("reason") or ""),
        "mode": str(raw.get("mode") or ""), "target_action": str(raw.get("target_action") or ""),
        "is_dry_run": is_dry, "status": str(raw.get("status") or ""),
        "source": str(raw.get("source") or ""), "pid": int(raw.get("pid") or 0),
        "metadata_json": meta_json, "metadata": meta_dict,
    }
    for col in ALL_CATEGORY_EXTRA_COLS:
        if col in raw and raw[col] is not None:
            rec[col] = raw[col]
    if is_dry and orig_cat and "original_category" not in rec:
        rec["original_category"] = orig_cat
    rec.update(extract_category_fields(rec))
    return rec


def prepare_row_payload(ev: HistoryEventInput) -> Tuple[Tuple[Any, ...], Dict[str, Any]]:
    """Serialize a HistoryEventInput into 15-col VIEW row tuple and normalized dict."""
    rec = normalize_history_record({
        "event_uid": ev.event_uid or f"ev_{uuid.uuid4().hex[:16]}",
        "timestamp_epoch": ev.timestamp_epoch, "category": ev.category,
        "event_code": ev.event_code, "title": ev.title, "reason": ev.reason,
        "mode": ev.mode, "target_action": ev.target_action, "is_dry_run": bool(ev.is_dry_run),
        "status": ev.status, "source": ev.source, "pid": int(ev.pid or 0),
        "metadata": dict(ev.metadata or {}),
    })
    row = (
        rec["event_uid"], rec["timestamp_epoch"], rec["timestamp_iso"], rec["timestamp_display"],
        rec["category"], rec["event_code"], rec["title"], rec["reason"], rec["mode"],
        rec["target_action"], 1 if rec["is_dry_run"] else 0, rec["status"],
        rec["source"], rec["pid"], rec["metadata_json"],
    )
    return row, rec


def prepare_table_row_from_record(rec: Dict[str, Any], event_id: Optional[int] = None) -> Tuple[str, str, Tuple[Any, ...], Dict[str, Any]]:
    """Build (table_name, insert_sql, full_tuple, normalized_dict) from raw or normalized dict."""
    norm = normalize_history_record(rec)
    if event_id is not None:
        norm["id"] = int(event_id)
    tbl = resolve_target_table(norm)
    extra = extract_category_fields(norm)
    norm.update(extra)
    base_vals = (
        norm["id"], norm["event_uid"], norm["timestamp_epoch"], norm["timestamp_iso"],
        norm["timestamp_display"], norm["category"], norm["event_code"], norm["title"],
        norm["reason"], norm["mode"], norm["target_action"], 1 if norm["is_dry_run"] else 0,
        norm["status"], norm["source"], norm["pid"], norm["metadata_json"],
    )
    return tbl, build_table_insert_sql(tbl), base_vals + tuple(extra[c] for c in CATEGORY_EXTRA_COLS[tbl]), norm


def prepare_table_row(ev: HistoryEventInput, event_id: Optional[int] = None) -> Tuple[str, str, Tuple[Any, ...], Dict[str, Any]]:
    """Serialize HistoryEventInput into target category table SQL and full parameter tuple."""
    _, norm = prepare_row_payload(ev)
    return prepare_table_row_from_record(norm, event_id=event_id)


def _is_clean_shutdown_event(ev: Dict[str, Any], ctx: Tuple[str, str, str, str, bool]) -> bool:
    """Return True if normalized fields satisfy A3 Shutdown-only Clean Shutdowns rule."""
    code, cat, title, etype, eff_dry = ctx
    status, action = str(ev.get("status") or "").strip().lower(), str(ev.get("target_action") or "").strip().lower()
    if eff_dry or status == "failed":
        return False
    if code:
        return code in ("shutdown_executed", "force_shutdown") and action in ("", "shutdown")
    reason = str(ev.get("reason") or "").strip().lower()
    has_tok = "shutdown" in title or "clean" in title or "shutdown" in etype or "clean" in etype
    return cat == "power" and has_tok and not any(t in title or t in reason or t in action for t in _EXCLUDED_SHUTDOWN_TOKENS)


def compute_history_kpis(events: Sequence[Dict[str, Any]]) -> Dict[str, int]:
    """Compute exact A3 KPIs (reboots, pauses, shutdowns) over normalized or legacy events."""
    reboots, pauses, shutdowns = 0, 0, 0
    for ev in events:
        code = str(ev.get("event_code") or "").strip().lower()
        cat = normalize_category(str(ev.get("category") or ev.get("event_type") or ""))
        etype = str(ev.get("event_type") or cat).strip().lower()
        title = str(ev.get("title") or "").strip().lower()
        eff_dry = bool(ev.get("is_dry_run", False)) or cat == "dry_run" or code == "dry_run_power"
        if (code == "system_reboot") if code else ((not eff_dry) and any(w in title or w in etype for w in ("reboot", "restart"))):
            reboots += 1
        is_p = (code in ("countdown_paused", "user_snooze")) if code else (any(w in title or w in etype for w in ("pause", "snooze")) and not any(t in title or t in etype for t in ("auto", "resume")))
        if is_p:
            pauses += 1
        if _is_clean_shutdown_event(ev, (code, cat, title, etype, eff_dry)):
            shutdowns += 1
    return {"reboots": reboots, "pauses": pauses, "shutdowns": shutdowns}


__all__ = [
    "SCHEMA_VERSION", "HISTORY_CATEGORIES", "BLOCKER_TITLES", "CATEGORY_TABLE_MAP",
    "HISTORY_SCHEMA_SQL", "INSERT_EVENT_SQL", "UPSERT_META_SQL", "HistoryEventInput",
    "format_epoch_local", "normalize_category", "normalize_history_record",
    "prepare_row_payload", "prepare_table_row", "prepare_table_row_from_record",
    "compute_history_kpis",
]
