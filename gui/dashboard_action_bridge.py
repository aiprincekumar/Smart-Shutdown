# -*- coding: utf-8 -*-
"""
gui.dashboard_action_bridge: Dynamic Dashboard 3rd-button sync & dispatch bridge.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import ctypes
import sys
from typing import Any, Callable, Dict, Optional

from core.app_closer import is_running_under_test
from core.dashboard_actions import (
    DEFAULT_DASHBOARD_ACTION,
    get_dashboard_action_spec,
    normalize_dashboard_action,
    set_keep_awake_execution_state,
)
from core.monitor_power import toggle_monitor_power_off
from core.shutdown_dispatcher import execute_shutdown
from gui.history_bridge import append_app_history_record


def _is_test_or_dry_run(app: Any) -> bool:
    """Return True when running in Simulation/Demo dry_run or automated test mode."""
    if is_running_under_test() or bool(getattr(app, "dry_run", False)):
        return True
    coord = getattr(app, "coordinator", None)
    return bool(getattr(coord, "dry_run", False))


def sync_dashboard_action_button(app: Any, cfg: Optional[Any] = None) -> None:
    """Sync the Dashboard custom action button icon, label, style, and active state."""
    view = getattr(app, "dashboard_view", None)
    if view is None or not hasattr(view, "set_custom_action"):
        return
    target_cfg = cfg if cfg is not None else getattr(app, "config", None)
    raw_key = getattr(target_cfg, "dashboard_custom_button_action", DEFAULT_DASHBOARD_ACTION)
    spec = get_dashboard_action_spec(normalize_dashboard_action(raw_key))
    if spec.key != "keep_awake" and getattr(app, "_keep_awake_active", False):
        app._keep_awake_active = False
        set_keep_awake_execution_state(False)
    active = bool(getattr(app, "_keep_awake_active", False)) if spec.key == "keep_awake" else False
    view.set_custom_action(spec, active=active)


def _exec_toggle_monitor(app: Any) -> None:
    src = getattr(app, "_dpms_source", "gui")
    app._dpms_source = "gui"
    mode_v = getattr(getattr(app.coordinator, "target_mode", None), "value", "")
    ok = toggle_monitor_power_off(
        history_store=app.history_store,
        source=src,
        mode=mode_v,
        emit_fn=lambda _t, r: append_app_history_record(app, r),
    )
    app.terminal.append_log(
        "Displays powered off." if ok else "Failed to toggle monitor power.",
        "info" if ok else "warn",
    )


def _exec_timer_reset(app: Any) -> None:
    coord = getattr(app, "coordinator", None)
    if coord is not None and hasattr(coord, "reset_countdown"):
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
    execute_shutdown(dry_run=_is_test_or_dry_run(app), target_action="Sleep", logger=getattr(app, "logger", None))
    app.terminal.append_log("Sleep action dispatched.", "info")


def _exec_hibernate(app: Any) -> None:
    execute_shutdown(dry_run=_is_test_or_dry_run(app), target_action="Hibernate", logger=getattr(app, "logger", None))
    app.terminal.append_log("Hibernate action dispatched.", "info")


def _exec_keep_awake(app: Any) -> None:
    new_state = not bool(getattr(app, "_keep_awake_active", False))
    app._keep_awake_active = new_state
    set_keep_awake_execution_state(new_state)
    coord = getattr(app, "coordinator", None)
    if coord is not None:
        if hasattr(coord, "set_paused"):
            coord.set_paused(new_state)
        elif hasattr(coord, "is_paused"):
            coord.is_paused = new_state
    sync_dashboard_action_button(app)
    status = "ENABLED (countdown paused)" if new_state else "DISABLED (countdown resumed)"
    app.terminal.append_log(f"Keep Awake {status}.", "info")


def _exec_snooze(app: Any) -> None:
    from gui.app_event_bridge import handle_snooze_action
    handle_snooze_action(app, 900)


def _exec_timer_only(app: Any) -> None:
    """Open the dedicated Timer Only window."""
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
