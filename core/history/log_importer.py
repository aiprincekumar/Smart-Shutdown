# -*- coding: utf-8 -*-
"""
core.history.log_importer: One-time idempotent backfill of logs/smart_shutdown.log.
Deduplicates paired shutdown/startup/abort lines and collapses 300s inhibitor polling.
Zero tkinter dependencies; Rule 28 modularity compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple

from core.app_closer import is_running_under_test
from core.config import DEFAULT_LOG_FILE
from core.history.events import (
    BlockerCooldownTracker,
    build_blocker_event,
    build_power_event,
    build_session_event,
)
from core.history.models import HistoryEventInput

_LOG_LINE_RE = re.compile(r"^\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\] \[(\w+)\]\s+(.*)$")
_MIN_DATE = "2026-11-25"
_INHIBITED_RE = re.compile(r"\[COORDINATOR\] Inhibited by ([^.]+)")
_MODE_RE = re.compile(r"\[COORDINATOR\] Mode -> (.+)$")
_CMD_ACTION_MAP = {
    "shutdown.exe /h": "Hibernate",
    "shutdown.exe /s": "Shutdown",
    "setsuspendstate": "Sleep",
    "lockworkstation": "Lock Screen",
}


class _LogImportState:
    """Mutable deduplication state across streaming lines of smart_shutdown.log."""

    def __init__(self) -> None:
        self.blocker_tracker = BlockerCooldownTracker(cooldown_sec=300.0)
        self.last_power_ts: Optional[float] = None
        self.last_dry_ts: Optional[float] = None
        self.last_startup_ts: Optional[float] = None
        self.last_abort_ts: Optional[float] = None
        self.last_check_ts: Optional[float] = None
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


def _within_window(prev: Optional[float], curr: float, window_sec: float = 2.0) -> bool:
    """Return True when curr timestamp is within `window_sec` of prev."""
    return prev is not None and abs(curr - prev) <= window_sec


def _detect_cmd_action(msg_low: str) -> str:
    """Map `[SHUTDOWN_DISPATCH] Executing:` or dry-run line to normalized OS action."""
    for token, action in _CMD_ACTION_MAP.items():
        if token in msg_low:
            return action
    for word, action in (("hibernate", "Hibernate"), ("sleep", "Sleep"), ("lock", "Lock Screen")):
        if word in msg_low:
            return action
    return "Shutdown"


def _parse_telemetry_json(msg: str) -> Optional[Dict[str, Any]]:
    """Extract JSON payload from a `[TELEMETRY] {...}` log message safely."""
    idx = msg.find("{")
    if idx < 0:
        return None
    try:
        obj = json.loads(msg[idx:])
        return obj if isinstance(obj, dict) else None
    except (ValueError, TypeError):
        return None


def _handle_power_lines(st: _LogImportState, ts_ctx: Tuple[str, float], msg: str) -> bool:
    """Handle paired coordinator/dispatch/dry-run power lines with 2s deduplication."""
    _ts_str, epoch = ts_ctx
    low = msg.lower()
    if "[coordinator] countdown 00:00! dispatching power action" in low:
        if not _within_window(st.last_power_ts, epoch):
            st.last_power_ts = epoch
            st.add(build_power_event("Shutdown", dry_run=False, reason="Countdown 00:00 dispatch", source="log_import"), ts_ctx, "Shutdown")
        return True
    if "[shutdown_dispatch] executing:" in low:
        action = _detect_cmd_action(low)
        if not _within_window(st.last_power_ts, epoch):
            st.last_power_ts = epoch
            st.add(build_power_event(action, dry_run=False, reason="Log dispatch", source="log_import"), ts_ctx, action)
        return True
    if "[safe test / dry run] simulating shutdown" in low:
        if not _within_window(st.last_dry_ts, epoch):
            st.last_dry_ts = epoch
            st.add(build_power_event("Shutdown", dry_run=True, reason=msg[:120], source="log_import"), ts_ctx, "dry_run")
        return True
    if "[safe dry run]" in low:
        if "abort" not in low and not _within_window(st.last_dry_ts, epoch):
            st.last_dry_ts = epoch
            action = _detect_cmd_action(low)
            st.add(build_power_event(action, dry_run=True, reason=msg[:120], source="log_import"), ts_ctx, "dry_run")
        return True
    return False


def _handle_telemetry_line(st: _LogImportState, ts_ctx: Tuple[str, float], msg: str) -> bool:
    """Handle structured `[TELEMETRY]` JSON events avoiding duplicate pairs."""
    if not msg.startswith("[TELEMETRY]"):
        return False
    rec = _parse_telemetry_json(msg)
    if not rec:
        return True
    _ts_str, epoch = ts_ctx
    ev_name = str(rec.get("event") or "").upper()
    payload = rec.get("payload") if isinstance(rec.get("payload"), dict) else {}
    if ev_name == "SHUTDOWN_DISPATCH_EXECUTED" and not _within_window(st.last_power_ts, epoch):
        action = str(payload.get("action") or "Shutdown")
        st.last_power_ts = epoch
        st.add(build_power_event(action, dry_run=False, reason="Telemetry dispatch"), ts_ctx, action)
        return True
    if ev_name == "SHUTDOWN_DISPATCH_SIMULATED" and not _within_window(st.last_dry_ts, epoch):
        action = str(payload.get("action") or "Shutdown")
        st.last_dry_ts = epoch
        st.add(build_power_event(action, dry_run=True, reason="Telemetry dry run"), ts_ctx, "dry_run")
        return True
    if ev_name in ("STARTUP_ENABLED", "STARTUP_DISABLED") and not _within_window(st.last_startup_ts, epoch):
        st.last_startup_ts = epoch
        label = "Enabled" if ev_name == "STARTUP_ENABLED" else "Disabled"
        st.add(build_session_event("startup_toggled", f"Windows Auto-Startup {label}", reason=label), ts_ctx, label)
        return True
    if ev_name == "SHUTDOWN_ABORT_EXECUTED" and not _within_window(st.last_abort_ts, epoch):
        st.last_abort_ts = epoch
        st.add(build_session_event("user_abort", "Shutdown Aborted", reason="shutdown.exe /a"), ts_ctx, "abort")
    return True


def _handle_blocker_and_session_lines(st: _LogImportState, ts_ctx: Tuple[str, float], msg: str) -> None:
    """Handle inhibitors (300s collapse), launcher starts, mode changes, interrupts, and CLI runs."""
    _ts_str, epoch = ts_ctx
    low = msg.lower()
    if "[coordinator] armed countdown:" in low or "[coordinator] countdown started:" in low:
        st.blocker_tracker.clear()
        return
    m_inh = _INHIBITED_RE.search(msg)
    if m_inh:
        key = m_inh.group(1).strip().lower()
        if st.blocker_tracker.should_record(key, now=epoch):
            st.add(build_blocker_event(key, details=key), ts_ctx, key)
        return
    if "[coordinator] waiting user prompt:" in low:
        if st.blocker_tracker.should_record("waiting_user_input", now=epoch):
            details = msg.split(":", 1)[-1].strip()
            st.add(build_blocker_event("waiting_user_input", details=details), ts_ctx, "waiting")
        return
    _handle_session_or_cli_line(st, ts_ctx, msg)


def _handle_session_or_cli_line(st: _LogImportState, ts_ctx: Tuple[str, float], msg: str) -> None:
    """Parse launcher, startup, mode change, physical interrupt, abort, and CLI diagnostic entries."""
    _ts_str, epoch = ts_ctx
    low = msg.lower()
    if "[launcher] initializing" in low or "[test_gui]" in low:
        st.blocker_tracker.clear()
        title = "Legacy CountdownWindow Test GUI" if "[test_gui]" in low else "Smart Shutdown Session Started"
        st.add(build_session_event("session_start", title, reason=msg[:120]), ts_ctx, title)
        return
    if "[startup] windows auto-startup successfully" in low:
        st.last_startup_ts = epoch
        state = "Enabled" if "enabled" in low else "Disabled"
        st.add(build_session_event("startup_toggled", f"Windows Auto-Startup {state}", reason=msg[:120]), ts_ctx, state)
        return
    if "[coordinator] mode ->" in low:
        m_mode = _MODE_RE.search(msg)
        mode_str = m_mode.group(1).strip() if m_mode else "Unknown"
        st.add(build_session_event("mode_changed", f"Mode Changed to {mode_str}", reason=mode_str, mode=mode_str), ts_ctx, mode_str)
        return
    if "[coordinator] physical input detected" in low:
        st.blocker_tracker.clear()
        st.add(build_session_event("physical_interrupt", "Physical Input Interrupt", reason=msg[:120]), ts_ctx, "physical")
        return
    if "[shutdown_dispatch] aborting pending shutdown" in low:
        st.last_abort_ts = epoch
        st.blocker_tracker.clear()
        st.add(build_session_event("user_abort", "Shutdown Aborted", reason=msg[:120]), ts_ctx, "abort")
        return
    if any(tok in low for tok in ("[force_close_test]", "[force_close_live]", "[check_once]", "[mode_5_start]")):
        _emit_cli_diagnostic(st, ts_ctx, low)


def _emit_cli_diagnostic(st: _LogImportState, ts_ctx: Tuple[str, float], low: str) -> None:
    """Emit deduplicated CLI diagnostic history events."""
    _ts_str, epoch = ts_ctx
    if "[force_close_test]" in low:
        st.add(build_session_event("cli_diagnostic", "Force-Close Diagnostic Test", reason="--force-close-test", is_dry_run=True), ts_ctx, "fc_test")
        return
    if "[force_close_live]" in low:
        st.add(build_session_event("cli_diagnostic", "Force-Close Live Execution", reason="--force-close"), ts_ctx, "fc_live")
        return
    if not _within_window(st.last_check_ts, epoch):
        st.last_check_ts = epoch
        st.add(build_session_event("cli_diagnostic", "CLI Session Check-Once", reason="--check-once"), ts_ctx, "check_once")


def parse_legacy_log_lines(lines: Any) -> List[HistoryEventInput]:
    """Parse smart_shutdown.log lines (`>= 2026-11-25`) into deduplicated HistoryEventInput items."""
    st = _LogImportState()
    for raw in lines:
        m = _LOG_LINE_RE.match(raw.strip())
        if not m:
            continue
        ts_str, _level, msg = m.groups()
        if ts_str[:10] < _MIN_DATE:
            continue
        try:
            epoch = datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S").timestamp()
        except ValueError:
            continue
        ts_ctx = (ts_str, epoch)
        if _handle_power_lines(st, ts_ctx, msg) or _handle_telemetry_line(st, ts_ctx, msg):
            continue
        _handle_blocker_and_session_lines(st, ts_ctx, msg)
    return st.events


def import_legacy_log_once(store: Any, log_path: Optional[Path] = None) -> int:
    """Import historical events from logs/smart_shutdown.log once atomically."""
    if store.get_meta("log_imported_v1") == "1":
        return 0
    if log_path is None:
        if is_running_under_test():
            return 0
        target = Path(DEFAULT_LOG_FILE)
    else:
        target = Path(log_path)
    if not target.exists():
        store.set_meta("log_imported_v1", "1")
        return 0
    with target.open("r", encoding="utf-8-sig", errors="replace") as handle:
        events = parse_legacy_log_lines(handle)
    return store.record_events_batch(events, meta_updates={"log_imported_v1": "1"})


__all__ = ["parse_legacy_log_lines", "import_legacy_log_once"]
