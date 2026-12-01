# -*- coding: utf-8 -*-
"""
gui.components.history_presenter: Pure zero-Tk presentation, filtering,
pagination, CSV export, and visual badge resolution for Tab 4 HistoryView.
Department 04/05 Compliant (Zero tkinter imports, Rule 28 < 240 lines).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import csv
from datetime import datetime
import io
import json
from pathlib import Path
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

from core.history.models import HistoryEventInput, compute_history_kpis, format_epoch_local, normalize_category, normalize_history_record
from core.history.schema import ALL_CATEGORY_EXTRA_COLS
from gui.theme import ACCENT_CYAN, ACCENT_PURPLE, STATUS_AMBER, STATUS_CRIMSON, STATUS_EMERALD

PAGE_SIZE: int = 50
_CSV_CORE_COLS: Tuple[str, ...] = (
    "id", "event_uid", "timestamp_epoch", "timestamp_iso", "timestamp", "category", "event_code",
    "event_type", "title", "reason", "mode", "target_action", "status", "is_dry_run", "source", "pid", "metadata_json",
)
CSV_COLUMNS: Tuple[str, ...] = _CSV_CORE_COLS + ALL_CATEGORY_EXTRA_COLS
DATE_FILTER_OPTIONS: Tuple[str, ...] = ("All Dates", "Today", "Past 7 Days", "Past 30 Days")
SUBTAB_DEFS: Tuple[Tuple[str, str], ...] = (
    ("all", "📋 All"),
    ("power", "⚡ Power"),
    ("blockers", "🛑 Blockers"),
    ("snoozes", "💤 Snoozes"),
    ("dry_run", "🧪 Dry-Run"),
    ("sessions", "🖥️ Sessions"),
)

_CATEGORY_ICONS: Dict[str, str] = {
    "power": "⚡",
    "blockers": "🛑",
    "snoozes": "💤",
    "dry_run": "🧪",
    "sessions": "🖥️",
}

_SEARCH_FIELDS: Tuple[str, ...] = (
    "title", "reason", "category", "event_type", "event_code", "mode", "target_action", "status",
)


def resolve_event_epoch(ev: Dict[str, Any]) -> Optional[float]:
    """Extract numeric Unix epoch from record or parse formatted timestamp string."""
    for key in ("timestamp_epoch", "_epoch"):
        val = ev.get(key)
        if val is not None:
            try:
                return float(val)
            except (TypeError, ValueError):
                pass
    raw_ts = str(ev.get("timestamp_display") or ev.get("timestamp") or "").strip()
    if raw_ts and raw_ts.lower() != "just now":
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.strptime(raw_ts[:19], fmt).timestamp()
            except ValueError:
                pass
    return None


def format_display_timestamp(ev: Dict[str, Any]) -> str:
    """Return local YYYY-MM-DD HH:MM:SS display timestamp, never 'Just now'."""
    raw_disp = str(ev.get("timestamp_display") or ev.get("timestamp") or "").strip()
    if raw_disp and raw_disp.lower() != "just now":
        return raw_disp
    epoch = resolve_event_epoch(ev)
    return format_epoch_local(epoch)[1]


def matches_date_filter(ev: Dict[str, Any], date_filter: str, now_epoch: Optional[float] = None) -> bool:
    """Evaluate local-midnight Today and rolling 7/30-day date filters against event epoch."""
    if not date_filter or date_filter == "All Dates":
        return True
    epoch = resolve_event_epoch(ev)
    if epoch is None:
        return False
    now = time.time() if now_epoch is None else float(now_epoch)
    if date_filter == "Today":
        midnight = datetime.fromtimestamp(now).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
        return epoch >= midnight
    if date_filter == "Past 7 Days":
        return epoch >= (now - 7.0 * 86400.0)
    if date_filter == "Past 30 Days":
        return epoch >= (now - 30.0 * 86400.0)
    return True


def _effective_category(ev: Dict[str, Any]) -> str:
    """Resolve canonical subtab category accounting for dry-run flags."""
    if bool(ev.get("is_dry_run", False)):
        return "dry_run"
    raw = str(ev.get("category") or ev.get("event_type") or "").strip()
    return normalize_category(raw)


def matches_history_filter(ev: Dict[str, Any], subtab: str, query: str, date_filter: str) -> bool:
    """Return True if event matches active subtab, search query, and date filter."""
    tab = str(subtab or "all").strip().lower()
    if tab != "all" and _effective_category(ev) != tab:
        return False
    q = str(query or "").strip().lower()
    if q:
        haystack = [str(ev.get(k) or "").lower() for k in _SEARCH_FIELDS]
        haystack.append(format_display_timestamp(ev).lower())
        if not any(q in field for field in haystack):
            return False
    return matches_date_filter(ev, date_filter)


def slice_history_page(matching: Sequence[Dict[str, Any]], visible_limit: int) -> Tuple[List[Dict[str, Any]], int]:
    """Return newest-first page slice capped at visible_limit and remaining count."""
    limit = max(1, int(visible_limit))
    ordered = sorted(matching, key=lambda item: resolve_event_epoch(item) or 0.0, reverse=True)
    page = ordered[:limit]
    return page, max(0, len(ordered) - len(page))


def _csv_row_values(ev: Dict[str, Any]) -> List[Any]:
    """Build one CSV row aligned with CSV_COLUMNS without dropping metadata or extra fields."""
    cat = _effective_category(ev)
    ep = resolve_event_epoch(ev)
    ts_iso = ev.get("timestamp_iso") or (format_epoch_local(ep)[0] if ep is not None else "")
    meta_j = ev.get("metadata_json")
    if meta_j is None and isinstance(ev.get("metadata"), dict):
        meta_j = json.dumps(ev["metadata"], ensure_ascii=False, separators=(",", ":"))
    core_vals = {
        "timestamp": format_display_timestamp(ev), "timestamp_iso": ts_iso,
        "category": cat, "event_type": ev.get("event_type", cat),
        "is_dry_run": 1 if ev.get("is_dry_run") else 0, "metadata_json": meta_j or "",
    }
    return ["" if (v := core_vals[c] if c in core_vals else ev.get(c)) is None else v for c in CSV_COLUMNS]


def build_history_csv(events: Sequence[Dict[str, Any]]) -> str:
    """Serialize history events into clean UTF-8 CSV text with all core and category columns."""
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(list(CSV_COLUMNS))
    for ev in events:
        writer.writerow(_csv_row_values(ev))
    return output.getvalue()


def write_history_csv_file(file_path: str, csv_text: str) -> None:
    """Write CSV payload to disk encoded as UTF-8 with BOM for Excel compatibility."""
    clean_text = csv_text.lstrip("\ufeff")
    Path(file_path).write_bytes(b"\xef\xbb\xbf" + clean_text.encode("utf-8"))


def _resolve_mode_prefix(ev: Dict[str, Any], cat: str) -> str:
    """Extract concise mode prefix token for semantic card badges."""
    mode = str(ev.get("mode") or "").strip().upper()
    if bool(ev.get("is_dry_run")) or cat == "dry_run":
        return "DEMO" if "DEMO" in mode else "DRY-RUN"
    if "DEMO" in mode:
        return "DEMO"
    if "LIVE" in mode:
        return "LIVE"
    return mode[:8] if mode else ""


_CATEGORY_TAG_COLORS: Dict[str, Tuple[str, str]] = {
    "blockers": ("Blocker", STATUS_AMBER),
    "snoozes": ("Pause", ACCENT_CYAN),
    "dry_run": ("Dry-Run", STATUS_AMBER),
    "sessions": ("Session", ACCENT_PURPLE),
}


def resolve_card_visuals(ev: Dict[str, Any]) -> Tuple[str, str, str]:
    """Resolve (icon, badge_label, badge_color) for a history timeline card."""
    cat = _effective_category(ev)
    code = str(ev.get("event_code") or "").strip().lower()
    status = str(ev.get("status") or "").strip().lower()
    action = str(ev.get("target_action") or "").strip()
    prefix = _resolve_mode_prefix(ev, cat)

    icon = "🔄" if code == "system_reboot" else ("⚠️" if code == "unexpected_exit" else _CATEGORY_ICONS.get(cat, "📋"))
    if status == "failed" or code == "unexpected_exit":
        tag, color = ("Failed" if status == "failed" else "Crash"), STATUS_CRIMSON
    elif cat == "power":
        tag, color = ("Reboot", STATUS_AMBER) if code == "system_reboot" else (action or "Power", STATUS_EMERALD)
    else:
        tag, color = _CATEGORY_TAG_COLORS.get(cat, ("Session", ACCENT_PURPLE))

    badge = f"{prefix} · {tag}" if prefix else tag
    return icon, badge, color


def build_history_input(payload: Dict[str, Any]) -> Tuple[Dict[str, Any], HistoryEventInput]:
    """Normalize legacy add_event payload into (normalized_dict, HistoryEventInput)."""
    norm = normalize_history_record(payload)
    ev_in = HistoryEventInput(
        category=norm["category"], event_code=norm["event_code"], title=norm["title"],
        reason=norm["reason"], mode=norm["mode"], target_action=norm["target_action"],
        is_dry_run=norm["is_dry_run"], status=norm["status"], source=norm["source"] or "gui",
        pid=norm["pid"], timestamp_epoch=norm["timestamp_epoch"], event_uid=norm["event_uid"],
        metadata=dict(norm["metadata"]),
    )
    return norm, ev_in


def upsert_event_record(events_list: List[Dict[str, Any]], event_ids_set: set, rec: Dict[str, Any]) -> bool:
    """Insert new event or update existing record in-place when code/status/title/reason changed."""
    uid = str(rec.get("event_uid") or "")
    if uid and uid in event_ids_set:
        for idx, old in enumerate(events_list):
            if old.get("event_uid") == uid:
                if any(old.get(k) != rec.get(k) for k in ("event_code", "status", "title", "reason")):
                    events_list[idx] = rec
                    return True
                return False
        return False
    if uid:
        event_ids_set.add(uid)
    events_list.insert(0, rec)
    return True


__all__ = [
    "PAGE_SIZE", "CSV_COLUMNS", "DATE_FILTER_OPTIONS", "SUBTAB_DEFS", "compute_history_kpis",
    "build_history_input", "upsert_event_record", "resolve_event_epoch", "format_display_timestamp",
    "matches_date_filter", "matches_history_filter", "slice_history_page", "build_history_csv",
    "write_history_csv_file", "resolve_card_visuals",
]
