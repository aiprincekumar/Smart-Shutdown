# -*- coding: utf-8 -*-
"""
core.history.log_parsers: Telemetry JSON ingestion, shared startup/abort/power helpers,
and deduplication state for Smart Shutdown history backfill.
Zero tkinter dependencies; Rule 28 modularity compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from dataclasses import dataclass
import hashlib
import json
import re
from typing import Any, Dict, List, Optional, Tuple

from core.history.events import (
    BlockerCooldownTracker,
    build_pause_event,
    build_power_event,
    build_session_event,
)
from core.history.models import HistoryEventInput

_CMD_ACTION_MAP = {
    "shutdown.exe /h": "Hibernate",
    "shutdown.exe /s": "Shutdown",
    "setsuspendstate": "Sleep",
    "lockworkstation": "Lock Screen",
}

_TELEMETRY_PAUSE_MAP: Dict[str, Tuple[str, str, str]] = {
    "AUTO_PAUSED_BUSY_TASK": ("auto_pause", "AI Auto-Pause", "pause"),
    "AUTO_RESUMED_TASKS_COMPLETE": ("auto_resume", "AI Auto-Resume (Tasks Complete)", "resume"),
    "USER_PAUSED": ("countdown_paused", "Countdown Paused", "pause"),
    "USER_RESUMED": ("countdown_resumed", "Countdown Resumed", "resume"),
    "TIMER_RESET_BY_USER": ("timer_reset", "Countdown Timer Reset", "reset"),
}


@dataclass(frozen=True)
class PowerSpec:
    """Normalized power dispatch specification for paired text/telemetry records."""

    action: str
    dry_run: bool
    reason: str
    meta: Dict[str, Any]


class LogImportState:
    """Mutable deduplication and burst-collapse state across smart_shutdown.log lines."""

    def __init__(self) -> None:
        self.blocker_tracker = BlockerCooldownTracker(cooldown_sec=300.0)
        self.last_power_ts: Optional[float] = None
        self.last_dry_ts: Optional[float] = None
        self.last_startup_ts: Optional[float] = None
        self.last_abort_ts: Optional[float] = None
        self.last_physical_ts: Optional[float] = None
        self.last_check_ts: Optional[float] = None
        self.last_fc_ts: Optional[float] = None
        self.last_fc_diag_ts: Optional[float] = None
        self.last_fc_live_ts: Optional[float] = None
        self.last_wm_close_ts: Optional[float] = None
        self.last_ag_term_ts: Optional[float] = None
        self.last_pause_ts: Optional[float] = None
        self.last_resume_ts: Optional[float] = None
        self.last_reset_ts: Optional[float] = None
        self.last_power_ev: Optional[HistoryEventInput] = None
        self.last_dry_ev: Optional[HistoryEventInput] = None
        self.last_startup_ev: Optional[HistoryEventInput] = None
        self.last_abort_ev: Optional[HistoryEventInput] = None
        self.last_fc_ev: Optional[HistoryEventInput] = None
        self.last_ag_ev: Optional[HistoryEventInput] = None
        self.last_ag_dry: bool = False
        self.current_mode: str = ""
        self.current_mode_dry: bool = False
        self.prev_mode: str = ""
        self.last_code_ts: Dict[str, float] = {}
        self.uid_counts: Dict[str, int] = {}
        self.events: List[HistoryEventInput] = []

    def next_uid(self, ts_str: str, code: str, key: str) -> str:
        """Build deterministic unique event_uid for an imported log record."""
        base = f"{ts_str}|{code}|{key}"
        occ = self.uid_counts.get(base, 0)
        self.uid_counts[base] = occ + 1
        digest = hashlib.sha256(f"{base}|{occ}".encode("utf-8")).hexdigest()[:20]
        return f"logv1_{digest}"

    def add(self, ev: HistoryEventInput, ts_ctx: Tuple[str, float], key: str) -> None:
        """Attach epoch, deterministic UID, and log_import source before appending."""
        ts_str, epoch = ts_ctx
        ev.timestamp_epoch = epoch
        ev.source = "log_import"
        ev.pid = 0
        ev.event_uid = self.next_uid(ts_str, ev.event_code, key)
        self.events.append(ev)


def within_window(prev: Optional[float], curr: float, window_sec: float = 2.0) -> bool:
    """Return True when curr timestamp is within `window_sec` of prev."""
    return prev is not None and abs(curr - prev) <= window_sec


def detect_cmd_action(msg_low: str) -> str:
    """Map `[SHUTDOWN_DISPATCH] Executing:` or dry-run line to normalized OS action."""
    for token, action in _CMD_ACTION_MAP.items():
        if token in msg_low:
            return action
    for word, action in (("hibernate", "Hibernate"), ("sleep", "Sleep"), ("lock", "Lock Screen")):
        if word in msg_low:
            return action
    return "Shutdown"


def parse_telemetry_json(msg: str) -> Optional[Dict[str, Any]]:
    """Extract JSON payload from a `[TELEMETRY] {...}` log message safely."""
    idx = msg.find("{")
    if idx < 0:
        return None
    try:
        obj = json.loads(msg[idx:])
        return obj if isinstance(obj, dict) else None
    except (ValueError, TypeError):
        return None


def _merge_power_pair(prev_ev: HistoryEventInput, spec: PowerSpec, mode: str) -> None:
    """Enrich an already-recorded paired power event with telemetry metadata or action."""
    if spec.meta:
        prev_ev.metadata.update(spec.meta)
    if spec.action != "Shutdown" and prev_ev.target_action == "Shutdown":
        upd = build_power_event(spec.action, dry_run=spec.dry_run, mode=mode)
        prev_ev.event_code, prev_ev.title, prev_ev.target_action = upd.event_code, upd.title, upd.target_action
    if spec.dry_run:
        prev_ev.metadata.setdefault("simulated_action", prev_ev.target_action)
        prev_ev.metadata.setdefault("original_category", "power")


def record_power_event(st: LogImportState, ts_ctx: Tuple[str, float], spec: PowerSpec) -> None:
    """Record or enrich a live or dry-run power event within its 2s dedup window."""
    _ts_str, epoch = ts_ctx
    prev_ts = st.last_dry_ts if spec.dry_run else st.last_power_ts
    prev_ev = st.last_dry_ev if spec.dry_run else st.last_power_ev
    if within_window(prev_ts, epoch) and prev_ev is not None:
        _merge_power_pair(prev_ev, spec, st.current_mode)
        return
    meta = dict(spec.meta)
    if spec.dry_run:
        meta.setdefault("simulated_action", spec.action)
        meta.setdefault("original_category", "power")
    ev = build_power_event(spec.action, dry_run=spec.dry_run, mode=st.current_mode, reason=spec.reason, metadata=meta)
    st.add(ev, ts_ctx, "dry_run" if spec.dry_run else spec.action)
    if spec.dry_run:
        st.last_dry_ts, st.last_dry_ev = epoch, ev
    else:
        st.last_power_ts, st.last_power_ev = epoch, ev


def record_startup_event(
    st: LogImportState, ts_ctx: Tuple[str, float], enabled: bool, info: Tuple[str, Dict[str, Any]]
) -> None:
    """Record or enrich Windows Auto-Startup toggle across paired text and telemetry."""
    reason, payload = info
    _ts_str, epoch = ts_ctx
    meta = {**payload, "startup_enabled": 1 if enabled else 0}
    if within_window(st.last_startup_ts, epoch):
        if st.last_startup_ev is not None and payload:
            st.last_startup_ev.metadata = {**st.last_startup_ev.metadata, **meta}
        elif st.last_startup_ev is not None and reason:
            st.last_startup_ev.reason = reason
        return
    st.last_startup_ts = epoch
    label = "Enabled" if enabled else "Disabled"
    ev = build_session_event("startup_toggled", f"Windows Auto-Startup {label}", reason=reason or label, mode=st.current_mode, metadata=meta)
    st.add(ev, ts_ctx, label)
    st.last_startup_ev = ev


def record_abort_event(
    st: LogImportState, ts_ctx: Tuple[str, float], dry_run: bool, info: Tuple[str, Dict[str, Any]]
) -> None:
    """Emit user_abort unless suppressed within 3.0s of a physical input interrupt."""
    reason, payload = info
    _ts_str, epoch = ts_ctx
    if within_window(st.last_physical_ts, epoch, window_sec=3.0):
        return
    if within_window(st.last_abort_ts, epoch):
        if payload and st.last_abort_ev is not None:
            st.last_abort_ev.metadata = {**st.last_abort_ev.metadata, **payload}
        return
    st.last_abort_ts = epoch
    st.blocker_tracker.clear()
    meta = {**payload, "original_category": "sessions"} if dry_run else dict(payload)
    title = "Dry-Run Shutdown Aborted" if dry_run else "Shutdown Aborted"
    cat = "dry_run" if dry_run else "sessions"
    ev = build_session_event("user_abort", title, reason=reason, mode=st.current_mode, category=cat, is_dry_run=dry_run, target_action="Abort Shutdown", metadata=meta)
    st.add(ev, ts_ctx, "abort_dry" if dry_run else "abort")
    st.last_abort_ev = ev


def _extract_proc_count(payload: Dict[str, Any], primary_key: str) -> Optional[int]:
    """Extract process count from primary_key, count, or processes list."""
    if payload.get(primary_key) is not None:
        return int(payload[primary_key])
    if payload.get("count") is not None:
        return int(payload["count"])
    procs = payload.get("processes")
    return len(procs) if isinstance(procs, list) else None


def _handle_tel_power(st: LogImportState, ts_ctx: Tuple[str, float], ev_name: str, payload: Dict[str, Any]) -> bool:
    """Handle live and simulated shutdown dispatch telemetry events."""
    if ev_name in ("SHUTDOWN_DISPATCH_EXECUTED", "SHUTDOWN_TRIGGERED"):
        record_power_event(st, ts_ctx, PowerSpec(str(payload.get("action") or "Shutdown"), False, "Telemetry dispatch", dict(payload)))
        return True
    if ev_name in ("SHUTDOWN_DISPATCH_SIMULATED", "SHUTDOWN_SIMULATED"):
        record_power_event(st, ts_ctx, PowerSpec(str(payload.get("action") or "Shutdown"), True, "Telemetry dry run", dict(payload)))
        return True
    return False


def _record_fc_sim_tel(st: LogImportState, ts_ctx: Tuple[str, float], payload: Dict[str, Any]) -> None:
    """Record or enrich FORCE_CLOSE_APPS_SIMULATED without emitting dry_run_power."""
    _ts_str, epoch = ts_ctx
    raw_cnt = _extract_proc_count(payload, "simulated_count")
    prev = st.last_fc_ev
    if within_window(st.last_fc_ts, epoch):
        if prev is not None and prev.event_code == "force_close_apps_simulated":
            cnt = raw_cnt if raw_cnt is not None else int(prev.metadata.get("simulated_count", 0))
            prev.metadata = {**prev.metadata, **payload, "simulated_count": cnt, "simulated_action": "Force Close Apps", "original_category": "power"}
        return
    cnt = int(raw_cnt or 0)
    meta = {**payload, "simulated_count": cnt, "simulated_action": "Force Close Apps", "original_category": "power"}
    ev = build_session_event("force_close_apps_simulated", "Dry-Run Force-Close Simulated", reason=f"Processes: {cnt}", mode=st.current_mode, category="dry_run", is_dry_run=True, target_action="Force Close Apps", metadata=meta)
    st.add(ev, ts_ctx, "fc_sim")
    st.last_fc_ts, st.last_fc_ev = epoch, ev


def _record_fc_exec_tel(st: LogImportState, ts_ctx: Tuple[str, float], payload: Dict[str, Any]) -> None:
    """Record FORCE_CLOSE_APPS_EXECUTED into power_events with 2s dedup."""
    _ts_str, epoch = ts_ctx
    if within_window(st.last_fc_ts, epoch):
        return
    cnt = int(_extract_proc_count(payload, "apps_closed_count") or 0)
    meta = {**payload, "apps_closed_count": cnt, "is_forced": 1, "action_type": "Force Close Apps"}
    ev = build_session_event("force_close_apps_executed", "Force-Close Apps Executed", reason=f"Terminated: {cnt}", mode=st.current_mode, category="power", target_action="Force Close Apps", metadata=meta)
    st.add(ev, ts_ctx, "fc_exec")
    st.last_fc_ts, st.last_fc_ev = epoch, ev


def _handle_tel_apps(st: LogImportState, ts_ctx: Tuple[str, float], ev_name: str, payload: Dict[str, Any]) -> bool:
    """Handle WM_CLOSE_DISPATCHED and FORCE_CLOSE_APPS_* telemetry events."""
    _ts_str, epoch = ts_ctx
    if ev_name == "WM_CLOSE_DISPATCHED":
        if not within_window(st.last_wm_close_ts, epoch):
            wins = payload.get("windows")
            cnt = int(payload.get("count", len(wins) if isinstance(wins, list) else 0))
            meta = {**payload, "apps_closed_count": cnt, "action_type": "Grace WM_CLOSE"}
            st.last_wm_close_ts = epoch
            st.add(build_session_event("wm_close_dispatched", "Grace WM_CLOSE Dispatched", reason=f"Count: {cnt}", mode=st.current_mode, category="power", target_action="Grace WM_CLOSE", metadata=meta), ts_ctx, "wm_close")
        return True
    if ev_name == "FORCE_CLOSE_APPS_SIMULATED":
        _record_fc_sim_tel(st, ts_ctx, payload)
        return True
    if ev_name == "FORCE_CLOSE_APPS_EXECUTED":
        _record_fc_exec_tel(st, ts_ctx, payload)
        return True
    return False


def _handle_tel_pause(st: LogImportState, ts_ctx: Tuple[str, float], ev_name: str, payload: Dict[str, Any]) -> bool:
    """Handle auto/user pause, resume, and timer reset telemetry events."""
    spec = _TELEMETRY_PAUSE_MAP.get(ev_name)
    if spec is None:
        return False
    code, title, kind = spec
    _ts_str, epoch = ts_ctx
    if within_window(st.last_code_ts.get(code), epoch):
        return True
    st.last_code_ts[code] = epoch
    setattr(st, f"last_{kind}_ts", epoch)
    rem = payload.get("remaining_seconds", payload.get("remaining_sec"))
    fallback = f"Remaining: {rem if rem is not None else 0}s"
    reason = str(payload.get("reason") or "AI busy") if code == "auto_pause" else fallback
    st.add(build_pause_event(code, title, reason=reason, mode=st.current_mode, remaining_sec=rem, trigger_kind=code, metadata=dict(payload)), ts_ctx, code)
    return True


def _handle_tel_startup_or_abort(st: LogImportState, ts_ctx: Tuple[str, float], ev_name: str, payload: Dict[str, Any]) -> bool:
    """Handle STARTUP_* and SHUTDOWN_ABORT_* telemetry events with pairing and physical guard."""
    if ev_name in ("STARTUP_ENABLED", "STARTUP_DISABLED"):
        enabled = ev_name == "STARTUP_ENABLED"
        record_startup_event(st, ts_ctx, enabled, ("Enabled" if enabled else "Disabled", payload))
        return True
    if ev_name in ("SHUTDOWN_ABORT_EXECUTED", "SHUTDOWN_ABORT_SIMULATED"):
        is_dry = ev_name == "SHUTDOWN_ABORT_SIMULATED"
        cmd = payload.get("command")
        default_r = "Dry-run abort simulated" if is_dry else "shutdown.exe /a"
        reason = " ".join(str(x) for x in cmd) if isinstance(cmd, list) else str(cmd or default_r)
        record_abort_event(st, ts_ctx, is_dry, (reason, payload))
        return True
    return False


def handle_telemetry_line(st: LogImportState, ts_ctx: Tuple[str, float], msg: str) -> bool:
    """Handle structured `[TELEMETRY]` JSON events with full payload metadata preservation."""
    if not msg.startswith("[TELEMETRY]"):
        return False
    rec = parse_telemetry_json(msg)
    if not rec:
        return True
    ev_name = str(rec.get("event") or "").upper()
    raw_payload = rec.get("payload")
    payload = raw_payload if isinstance(raw_payload, dict) else {}
    for handler in (_handle_tel_power, _handle_tel_apps, _handle_tel_pause, _handle_tel_startup_or_abort):
        if handler(st, ts_ctx, ev_name, payload):
            return True
    if ev_name:
        is_dry = bool(payload.get("dry_run", False))
        code = ev_name.lower()
        st.add(build_session_event(code, ev_name.replace("_", " ").title(), reason=msg.strip(), mode=st.current_mode, is_dry_run=is_dry, metadata=dict(payload)), ts_ctx, code)
    return True


__all__ = [
    "PowerSpec", "LogImportState", "within_window", "detect_cmd_action",
    "parse_telemetry_json", "record_power_event", "record_startup_event",
    "record_abort_event", "handle_telemetry_line",
]
