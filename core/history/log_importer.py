# -*- coding: utf-8 -*-
"""
core.history.log_importer: One-time idempotent backfill of logs/smart_shutdown.log.
Handles power/session/blocker/AG-burst/DPMS/CLI lines and atomic batch insertion.
Zero tkinter dependencies; Rule 28 modularity compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from datetime import datetime
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple

from core.app_closer import is_running_under_test
from core.config import DEFAULT_LOG_FILE
from core.history.events import build_blocker_event, build_pause_event, build_session_event
from core.history.log_parsers import (
    LogImportState,
    PowerSpec,
    detect_cmd_action,
    handle_telemetry_line,
    parse_telemetry_json,
    record_abort_event,
    record_power_event,
    record_startup_event,
    within_window,
)
from core.history.models import HistoryEventInput

_LOG_LINE_RE = re.compile(r"^\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\] \[(\w+)\]\s+(.*)$")
_MIN_DATE = "2026-11-25"
_INHIBITED_RE = re.compile(r"\[COORDINATOR\] Inhibited by ([^.]+)")
_MODE_RE = re.compile(r"\[COORDINATOR\] Mode -> (.+)$")
_AG_TERM_RE = re.compile(r"\[(TERMINATE ANTIGRAVITY|SIMULATED ANTIGRAVITY CLOSE)\]\s*(?:PID\s*(\d+))?(?:\s*\(([^)]+)\))?", re.I)
_GRACE_RE = re.compile(r"grace window\s*\((\d+)s\s*<=\s*(\d+)s\)", re.I)
_ARMED_RE = re.compile(r"(?:armed countdown|countdown started):\s*(\d+)s", re.I)
_FC_COUNT_RE = re.compile(r"(\d+)\s+process", re.I)
_DRY_TOKENS = ("[safe", "simulation", "dry_run=true", "dry-run", "simulated")
_CLI_TOKENS = ("[force_close_test]", "[force_close_live]", "[check_once]", "[mode_5_start]")

_LogImportState = LogImportState
_within_window = within_window
_detect_cmd_action = detect_cmd_action
_parse_telemetry_json = parse_telemetry_json


def _record_fc_sim_text(st: LogImportState, ts_ctx: Tuple[str, float], msg: str) -> None:
    """Record simulated T-10s force-close trigger line paired with telemetry."""
    _ts_str, epoch = ts_ctx
    if within_window(st.last_fc_ts, epoch):
        return
    m = _FC_COUNT_RE.search(msg)
    cnt = int(m.group(1)) if m else 0
    meta = {"dry_run": True, "simulated_count": cnt, "simulated_action": "Force Close Apps", "original_category": "power"}
    ev = build_session_event("force_close_apps_simulated", "Dry-Run Force-Close Simulated", reason=msg.strip(), mode=st.current_mode, category="dry_run", is_dry_run=True, target_action="Force Close Apps", metadata=meta)
    st.add(ev, ts_ctx, "fc_sim")
    st.last_fc_ts, st.last_fc_ev = epoch, ev


def _handle_power_lines(st: LogImportState, ts_ctx: Tuple[str, float], msg: str) -> bool:
    """Handle paired coordinator/dispatch/dry-run power lines with 2s deduplication."""
    low = msg.lower()
    if "[safe test / dry run] t-10s trigger" in low:
        _record_fc_sim_text(st, ts_ctx, msg)
        return True
    if "[coordinator] countdown 00:00! dispatching power action" in low:
        is_dry = st.current_mode_dry or ("simulation" in st.current_mode.lower()) or ("demo (10s)" in st.current_mode.lower())
        record_power_event(st, ts_ctx, PowerSpec("Shutdown", is_dry, msg.strip(), {}))
        return True
    if "[shutdown_dispatch] executing:" in low:
        record_power_event(st, ts_ctx, PowerSpec(detect_cmd_action(low), False, msg.strip(), {}))
        return True
    if "[safe test / dry run] simulating shutdown" in low or "[test_shutdown_skip]" in low:
        record_power_event(st, ts_ctx, PowerSpec("Shutdown", True, msg.strip(), {}))
        return True
    if "[safe dry run]" in low and "abort" not in low:
        record_power_event(st, ts_ctx, PowerSpec(detect_cmd_action(low), True, msg.strip(), {}))
        return True
    return False


def _append_ag_burst_pid(ev: HistoryEventInput, pid_val: int, proc_name: str, is_dry: bool) -> None:
    """Append a PID entry to an active antigravity_terminated burst summary event."""
    pids = ev.metadata.setdefault("pids", [])
    procs = ev.metadata.setdefault("processes", [])
    if pid_val:
        pids.append(pid_val)
    procs.append({"pid": pid_val, "name": proc_name})
    cnt = len(pids) or len(procs)
    ev.metadata["count"] = cnt
    ev.metadata["apps_closed_count"] = cnt
    if is_dry:
        ev.metadata["simulated_count"] = cnt
    verb = "Simulated closing" if is_dry else "Terminated"
    ev.reason = f"{verb} {cnt} Antigravity process(es) (PIDs: {', '.join(str(p) for p in pids)})"


def _build_ag_burst_event(mode: str, reason: str, is_dry: bool) -> HistoryEventInput:
    """Build initial antigravity_terminated HistoryEventInput for a burst."""
    meta: Dict[str, Any] = {"pids": [], "processes": [], "count": 0, "apps_closed_count": 0, "action_type": "Terminate Antigravity"}
    if is_dry:
        meta.update({"simulated_count": 0, "simulated_action": "Terminate Antigravity", "original_category": "power"})
    title = "Dry-Run Antigravity Close Simulated" if is_dry else "Antigravity Processes Terminated"
    cat = "dry_run" if is_dry else "power"
    return build_session_event("antigravity_terminated", title, reason=reason, mode=mode, category=cat, is_dry_run=is_dry, target_action="Terminate Antigravity", metadata=meta)


def _handle_ag_termination(st: LogImportState, ts_ctx: Tuple[str, float], msg: str) -> bool:
    """Collapse `[TERMINATE ANTIGRAVITY]` / `[SIMULATED ANTIGRAVITY CLOSE]` bursts within 2.0s."""
    m = _AG_TERM_RE.search(msg)
    if not m:
        return False
    tag, pid_str, proc_name = m.group(1), m.group(2), (m.group(3) or "Antigravity.exe").strip()
    is_dry = "SIMULATED" in tag.upper()
    pid_val = int(pid_str) if pid_str else 0
    _ts_str, epoch = ts_ctx
    if within_window(st.last_ag_term_ts, epoch) and st.last_ag_ev is not None and st.last_ag_dry == is_dry:
        st.last_ag_term_ts = epoch
        _append_ag_burst_pid(st.last_ag_ev, pid_val, proc_name, is_dry)
        return True
    ev = _build_ag_burst_event(st.current_mode, msg.strip(), is_dry)
    _append_ag_burst_pid(ev, pid_val, proc_name, is_dry)
    st.add(ev, ts_ctx, "ag_sim" if is_dry else "ag_term")
    st.last_ag_term_ts, st.last_ag_ev, st.last_ag_dry = epoch, ev, is_dry
    return True


def _handle_dpms_line(st: LogImportState, ts_ctx: Tuple[str, float], msg: str) -> bool:
    """Import `[DPMS]` monitor power-off dispatch and failure lines."""
    low = msg.lower()
    if "[dpms] monitor power off command dispatched" in low:
        method = "win32gui" if "win32gui" in low else ("ctypes" if "ctypes" in low else "")
        meta = {"action_type": "Monitor DPMS Off", **({"method": method} if method else {})}
        st.add(build_session_event("monitor_power_off", "Monitor Power Off Dispatched", reason=msg.strip(), mode=st.current_mode, category="power", status="dispatched", target_action="Monitor DPMS Off", metadata=meta), ts_ctx, "dpms_ok")
        return True
    if "[dpms] failed to toggle monitor power off" in low:
        st.add(build_session_event("monitor_power_off", "Monitor Power Off Failed", reason=msg.strip(), mode=st.current_mode, category="power", status="failed", target_action="Monitor DPMS Off", metadata={"action_type": "Monitor DPMS Off"}), ts_ctx, "dpms_fail")
        return True
    return False


def _handle_grace_window(st: LogImportState, ts_ctx: Tuple[str, float], msg: str) -> None:
    """Import `[COORDINATOR] Grace window` into power or dry_run category."""
    low = msg.lower()
    is_dry = st.current_mode_dry or any(t in low for t in _DRY_TOKENS)
    m_gr = _GRACE_RE.search(low)
    meta: Dict[str, Any] = {"remaining_sec": int(m_gr.group(1)), "grace_sec": int(m_gr.group(2))} if m_gr else {}
    if is_dry:
        meta.update({"original_category": "power", "simulated_action": "Pre-Shutdown Grace"})
    title = "Dry-Run Grace Window" if is_dry else "Pre-Shutdown Grace Window"
    cat = "dry_run" if is_dry else "power"
    st.add(build_session_event("pre_shutdown_grace", title, reason=msg.strip(), mode=st.current_mode, category=cat, is_dry_run=is_dry, target_action="Grace Window", metadata=meta), ts_ctx, "grace")


def _handle_grace_and_arm(st: LogImportState, ts_ctx: Tuple[str, float], msg: str) -> bool:
    """Import countdown arming (clearing blockers) and pre-shutdown grace window entries."""
    low = msg.lower()
    if "[coordinator] armed countdown:" in low or "[coordinator] countdown started:" in low:
        st.blocker_tracker.clear()
        m_rem = _ARMED_RE.search(low)
        rem = int(m_rem.group(1)) if m_rem else None
        st.add(build_pause_event("countdown_armed", "Countdown Armed", reason=msg.strip(), mode=st.current_mode, remaining_sec=rem, trigger_kind="countdown_armed"), ts_ctx, "armed")
        return True
    if "[coordinator] grace window" in low:
        _handle_grace_window(st, ts_ctx, msg)
        return True
    return False


def _emit_cli_diagnostic(st: LogImportState, ts_ctx: Tuple[str, float], msg: str) -> None:
    """Emit deduplicated CLI diagnostic history events."""
    _ts_str, epoch = ts_ctx
    low = msg.lower()
    if "[force_close_test]" in low:
        if not within_window(st.last_fc_diag_ts, epoch):
            st.last_fc_diag_ts = epoch
            st.add(build_session_event("cli_diagnostic", "Force-Close Diagnostic Test", reason=msg.strip(), is_dry_run=True), ts_ctx, "fc_test")
        return
    if "[force_close_live]" in low:
        if not within_window(st.last_fc_live_ts, epoch):
            st.last_fc_live_ts = epoch
            st.add(build_session_event("cli_diagnostic", "Force-Close Live Execution", reason=msg.strip()), ts_ctx, "fc_live")
        return
    if not within_window(st.last_check_ts, epoch, window_sec=5.0):
        st.last_check_ts = epoch
        st.add(build_session_event("cli_diagnostic", "CLI Session Check-Once", reason=msg.strip()), ts_ctx, "check_once")


def _handle_launcher_or_mode(st: LogImportState, ts_ctx: Tuple[str, float], msg: str) -> bool:
    """Parse launcher initialization, test GUI, and coordinator mode transitions."""
    low = msg.lower()
    if "[launcher] initializing" in low or "[test_gui]" in low:
        st.blocker_tracker.clear()
        is_test_gui = "[test_gui]" in low
        st.current_mode_dry = is_test_gui
        code = "session_end" if (is_test_gui and "closed" in low) else "session_start"
        title = "Legacy CountdownWindow Test GUI" if is_test_gui else "Smart Shutdown Session Started"
        st.add(build_session_event(code, title, reason=msg.strip()), ts_ctx, title)
        return True
    if "[coordinator] mode ->" in low:
        m_mode = _MODE_RE.search(msg)
        raw_mode = m_mode.group(1).strip() if m_mode else "Unknown"
        clean_mode = re.sub(r"\s*\(dry_run=[^)]+\)\s*$", "", raw_mode, flags=re.I).strip() or raw_mode
        prev, st.current_mode = st.current_mode, clean_mode
        st.prev_mode, st.current_mode_dry = prev, ("dry_run=true" in low)
        st.add(build_session_event("mode_changed", f"Mode Changed to {clean_mode}", reason=msg.strip(), mode=clean_mode, metadata={"prev_mode": prev, "new_mode": clean_mode, "dry_run": st.current_mode_dry}), ts_ctx, clean_mode)
        return True
    return False


def _handle_session_or_cli_line(st: LogImportState, ts_ctx: Tuple[str, float], msg: str) -> None:
    """Parse startup, physical interrupt, abort, and CLI diagnostic entries."""
    _ts_str, epoch = ts_ctx
    low = msg.lower()
    if _handle_launcher_or_mode(st, ts_ctx, msg):
        return
    if "[startup] windows auto-startup successfully" in low:
        record_startup_event(st, ts_ctx, ("enabled" in low), (msg.strip(), {}))
        return
    if "[coordinator] physical input detected" in low:
        st.last_physical_ts = epoch
        st.blocker_tracker.clear()
        st.add(build_session_event("physical_interrupt", "Physical Input Interrupt", reason=msg.strip(), mode=st.current_mode), ts_ctx, "physical")
        return
    is_dry_abort = "[safe dry run]" in low and "abort" in low
    if "[shutdown_dispatch] aborting pending shutdown" in low or is_dry_abort:
        record_abort_event(st, ts_ctx, is_dry_abort, (msg.strip(), {}))
        return
    if any(tok in low for tok in _CLI_TOKENS):
        _emit_cli_diagnostic(st, ts_ctx, msg)


def _handle_blocker_and_session_lines(st: LogImportState, ts_ctx: Tuple[str, float], msg: str) -> None:
    """Handle inhibitors (300s collapse), grace/arming, AG bursts, DPMS, sessions, and CLI runs."""
    _ts_str, epoch = ts_ctx
    if _handle_grace_and_arm(st, ts_ctx, msg):
        return
    m_inh = _INHIBITED_RE.search(msg)
    if m_inh:
        key = m_inh.group(1).strip().lower()
        if st.blocker_tracker.should_record(key, now=epoch):
            st.add(build_blocker_event(key, details=msg.strip(), mode=st.current_mode), ts_ctx, key)
        return
    if "[coordinator] waiting user prompt:" in msg.lower():
        if st.blocker_tracker.should_record("waiting_user_input", now=epoch):
            st.add(build_blocker_event("waiting_user_input", details=msg.strip(), mode=st.current_mode), ts_ctx, "waiting")
        return
    if _handle_ag_termination(st, ts_ctx, msg) or _handle_dpms_line(st, ts_ctx, msg):
        return
    _handle_session_or_cli_line(st, ts_ctx, msg)


def parse_legacy_log_lines(lines: Any) -> List[HistoryEventInput]:
    """Parse smart_shutdown.log lines (`>= 2026-11-25`) into deduplicated HistoryEventInput items."""
    st = LogImportState()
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
        if _handle_power_lines(st, ts_ctx, msg) or handle_telemetry_line(st, ts_ctx, msg):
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
