# -*- coding: utf-8 -*-
"""
gui.dashboard_action_bridge: Dynamic Dashboard 3rd-button sync & dispatch bridge.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import ctypes
import sys
from typing import Any, Callable, Dict, Optional

import core.dashboard_actions as _dashboard_actions
import core.monitor_power as _monitor_power
from core.app_closer import is_running_under_test
from core.dashboard_actions import (
    DEFAULT_DASHBOARD_ACTION,
    get_dashboard_action_spec,
    normalize_dashboard_action,
    set_keep_awake_execution_state,
)
from core.feature_registry import gate_feature_action, is_feature_enabled
from core.monitor_power import toggle_monitor_power_off
from core.shutdown_dispatcher import execute_shutdown
from gui.history_bridge import append_app_history_record


def _is_test_or_dry_run(app: Any) -> bool:
    """Return True when running in Simulation/Demo dry_run or automated test mode."""
    if is_running_under_test() or bool(getattr(app, "dry_run", False)):
        return True
    coord = getattr(app, "coordinator", None)
    return bool(getattr(coord, "dry_run", False))


def _append_terminal_log(app: Any, message: str, level: str = "info") -> None:
    """Append a message to app.terminal when attached."""
    term = getattr(app, "terminal", None)
    if term is not None and hasattr(term, "append_log"):
        term.append_log(message, level)


def _set_coordinator_paused(app: Any, paused: bool) -> None:
    """Pause or resume app.coordinator when present."""
    coord = getattr(app, "coordinator", None)
    if coord is None:
        return
    if paused and hasattr(coord, "pause_countdown"):
        coord.pause_countdown()
    elif not paused and hasattr(coord, "resume_countdown"):
        coord.resume_countdown()
    elif hasattr(coord, "set_paused"):
        coord.set_paused(paused)


def _log_feature_blocked(app: Any, label: str) -> None:
    """Append a warning to app.terminal when a dashboard action is disabled in settings."""
    _append_terminal_log(app, f"{label} is disabled in Settings > Features.", "warn")


def _gate_bridge_action(app: Any, feature_key: str, label: str) -> bool:
    """Gate a dashboard action via feature_registry and notify terminal on block."""
    if gate_feature_action(
        feature_key,
        config=getattr(app, "config", None),
        logger=getattr(app, "logger", None),
        context="dashboard_action_bridge",
    ):
        return True
    _log_feature_blocked(app, label)
    return False


def _resolve_keep_awake_button_state(app: Any, spec_key: str, target_cfg: Optional[Any]) -> bool:
    """Clear active Keep Awake state when switched/disabled and return effective active state."""
    keep_awake_allowed = _dashboard_actions.KEEP_AWAKE_ENABLED and is_feature_enabled(
        "keep_awake", config=target_cfg
    )
    if not getattr(app, "_keep_awake_active", False):
        return False
    if spec_key != "keep_awake" or not keep_awake_allowed:
        app._keep_awake_active = False
        if _dashboard_actions.KEEP_AWAKE_ENABLED:
            set_keep_awake_execution_state(False)
        _set_coordinator_paused(app, False)
        _sync_pause_surfaces(app, False)
        return False
    return True


def clear_keep_awake_on_resume(app: Any) -> None:
    """Clear active Keep Awake state when countdown is manually resumed."""
    if not getattr(app, "_keep_awake_active", False):
        return
    app._keep_awake_active = False
    if _dashboard_actions.KEEP_AWAKE_ENABLED:
        set_keep_awake_execution_state(False)
    sync_dashboard_action_button(app)


def _sync_pause_surfaces(app: Any, is_paused: bool) -> None:
    """Sync dashboard pause button and mini HUD pause state when attached."""
    view = getattr(app, "dashboard_view", None)
    if view is not None and hasattr(view, "set_pause_state"):
        view.set_pause_state(is_paused)
    mini_hud = getattr(app, "mini_hud", None)
    if mini_hud is not None and hasattr(mini_hud, "winfo_exists") and mini_hud.winfo_exists():
        mini_hud.is_paused = is_paused
        if hasattr(mini_hud, "btn_pause"):
            mini_hud.btn_pause.config(text="▶" if is_paused else "⏸")


def sync_dashboard_action_button(app: Any, cfg: Optional[Any] = None) -> None:
    """Sync the Dashboard custom action button icon, label, style, and active state."""
    view = getattr(app, "dashboard_view", None)
    if view is None or not hasattr(view, "set_custom_action"):
        return
    target_cfg = cfg if cfg is not None else getattr(app, "config", None)
    raw_key = getattr(target_cfg, "dashboard_custom_button_action", DEFAULT_DASHBOARD_ACTION)
    spec = get_dashboard_action_spec(normalize_dashboard_action(raw_key))
    active = _resolve_keep_awake_button_state(app, spec.key, target_cfg)
    view.set_custom_action(spec, active=active)


def _exec_toggle_monitor(app: Any) -> None:
    src = getattr(app, "_dpms_source", "gui")
    app._dpms_source = "gui"
    if _monitor_power.MONITOR_DPMS_ENABLED and not _gate_bridge_action(app, "toggle_monitor", "Toggle Monitor (DPMS)"):
        return
    mode_v = getattr(getattr(app.coordinator, "target_mode", None), "value", "")
    ok = toggle_monitor_power_off(
        history_store=app.history_store,
        source=src,
        mode=mode_v,
        config=getattr(app, "config", None),
        emit_fn=lambda _t, r: append_app_history_record(app, r),
    )
    if ok:
        msg, level = "Displays powered off.", "info"
    elif not _monitor_power.MONITOR_DPMS_ENABLED:
        msg, level = "Monitor power-off (DPMS) is temporarily disabled for testing.", "warn"
    else:
        msg, level = "Failed to toggle monitor power.", "warn"
    _append_terminal_log(app, msg, level)


def _exec_timer_reset(app: Any) -> None:
    if not _gate_bridge_action(app, "timer_reset", "Timer Reset"):
        return
    coord = getattr(app, "coordinator", None)
    if coord is not None:
        if hasattr(coord, "reset_to_idle"):
            coord.reset_to_idle(reason="timer_reset")
        elif hasattr(coord, "cancel_and_reset"):
            coord.cancel_and_reset()
        elif hasattr(coord, "reset_countdown"):
            coord.reset_countdown()
    rem = app._rem() if hasattr(app, "_rem") else int(getattr(app, "total_countdown_seconds", 900))
    app.total_countdown_seconds = rem
    ctx = app._merged_context() if hasattr(app, "_merged_context") else {}
    app.update_countdown_display(
        rem,
        rem,
        is_paused=bool(getattr(coord, "is_paused", False)),
        idle_sec=ctx.get("idle_sec"),
        idle_threshold=ctx.get("idle_threshold"),
    )
    app.terminal.append_log("Countdown timer reset to full duration.", "info")


def _exec_lock_screen(app: Any) -> None:
    if not _gate_bridge_action(app, "lock_screen", "Lock Screen"):
        return
    if _is_test_or_dry_run(app):
        app.terminal.append_log("[Simulation] Lock Screen action triggered.", "info")
        return
    if sys.platform != "win32":
        app.terminal.append_log("Lock Screen is only supported on Windows.", "warn")
        return
    try:
        ctypes.windll.user32.LockWorkStation()
        app.terminal.append_log("Workstation locked.", "info")
    except Exception as exc:
        app.terminal.append_log(f"Failed to lock workstation: {exc}", "warn")


def _exec_sleep(app: Any) -> None:
    if not _gate_bridge_action(app, "sleep", "Sleep"):
        return
    execute_shutdown(
        dry_run=_is_test_or_dry_run(app),
        target_action="Sleep",
        logger=getattr(app, "logger", None),
        config=getattr(app, "config", None),
    )
    app.terminal.append_log("Sleep action dispatched.", "info")


def _exec_hibernate(app: Any) -> None:
    if not _gate_bridge_action(app, "hibernate", "Hibernate"):
        return
    execute_shutdown(
        dry_run=_is_test_or_dry_run(app),
        target_action="Hibernate",
        logger=getattr(app, "logger", None),
        config=getattr(app, "config", None),
    )
    app.terminal.append_log("Hibernate action dispatched.", "info")


def _exec_keep_awake(app: Any) -> None:
    if not _dashboard_actions.KEEP_AWAKE_ENABLED:
        set_keep_awake_execution_state(False)
        app._keep_awake_active = False
        sync_dashboard_action_button(app)
        _append_terminal_log(app, "Keep Awake is temporarily disabled for testing.", "warn")
        return
    if not _gate_bridge_action(app, "keep_awake", "Keep Awake"):
        if getattr(app, "_keep_awake_active", False):
            app._keep_awake_active = False
            set_keep_awake_execution_state(False)
            _set_coordinator_paused(app, False)
            _sync_pause_surfaces(app, False)
        sync_dashboard_action_button(app)
        return
    new_state = not bool(getattr(app, "_keep_awake_active", False))
    app._keep_awake_active = new_state
    set_keep_awake_execution_state(new_state)
    _set_coordinator_paused(app, new_state)
    _sync_pause_surfaces(app, new_state)
    sync_dashboard_action_button(app)
    status = "ENABLED (countdown paused)" if new_state else "DISABLED (countdown resumed)"
    _append_terminal_log(app, f"Keep Awake {status}.", "info")


def _exec_snooze(app: Any) -> None:
    if not _gate_bridge_action(app, "snooze", "Snooze"):
        return
    from gui.app_event_bridge import handle_snooze_action
    handle_snooze_action(app, 900)


def _exec_timer_only(app: Any) -> None:
    """Open the dedicated Timer Only window."""
    if not _gate_bridge_action(app, "timer_only", "Timer Only Window"):
        return
    if hasattr(app, "show_timer_only"):
        app.show_timer_only(mode="fullscreen")
    if hasattr(app, "terminal"):
        app.terminal.append_log("Timer Only window opened.", "info")


_ACTION_HANDLERS: Dict[str, Callable[[Any], None]] = {
    "toggle_monitor": _exec_toggle_monitor,
    "timer_reset": _exec_timer_reset,
    "lock_screen": _exec_lock_screen,
    "sleep": _exec_sleep,
    "hibernate": _exec_hibernate,
    "keep_awake": _exec_keep_awake,
    "snooze": _exec_snooze,
    "timer_only": _exec_timer_only,
}


def execute_custom_dashboard_action(app: Any) -> None:
    """Dispatch the configured Dashboard 3rd button action."""
    raw_key = getattr(getattr(app, "config", None), "dashboard_custom_button_action", DEFAULT_DASHBOARD_ACTION)
    key = normalize_dashboard_action(raw_key)
    handler = _ACTION_HANDLERS.get(key, _ACTION_HANDLERS.get(DEFAULT_DASHBOARD_ACTION, _exec_timer_only))
    handler(app)
