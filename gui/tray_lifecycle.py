# -*- coding: utf-8 -*-
"""gui.tray_lifecycle: Window close routing, system tray docking, Mini HUD toggle, and teardown."""

from typing import Any, Optional

from core.monitoring_registry import is_monitor_enabled
from core.system_tray import create_win32_fallback_icon, stop_tray_icon
from core.win32_tray import Win32TrayIcon
from gui.history_bridge import record_mini_hud_history, record_tray_dock_history, record_window_restore_history
from gui.timer_only_bridge import destroy_timer_only_window, hide_fullscreen_timer_only


def _safe_ignore(fn: Any, *args: Any) -> Any:
    try: return fn(*args)
    except Exception: return None


def is_tray_active(app: Any) -> bool:
    """Return True only when app.tray_icon exists and is actively running."""
    icon = getattr(app, "tray_icon", None)
    return False if icon is None else bool(getattr(icon, "is_running", True))


def dock_app_to_tray(app: Any) -> None:
    """Dock app to system tray, or minimize to taskbar if tray is unavailable."""
    hud = getattr(app, "mini_hud", None)
    if hud is not None and _safe_ignore(hud.winfo_exists): _safe_ignore(hud.withdraw)
    if not is_tray_active(app):
        msg = "System tray unavailable; minimizing to taskbar instead."
        if getattr(app, "logger", None) is not None: _safe_ignore(app.logger.warning, msg)
        if getattr(app, "terminal", None) is not None: _safe_ignore(app.terminal.append_log, msg, "warn")
        _safe_ignore(app.deiconify); _safe_ignore(app.iconify)
        record_tray_dock_history(app, False); return
    _safe_ignore(app.withdraw)
    if getattr(app, "terminal", None) is not None: _safe_ignore(app.terminal.append_log, "Smart Shutdown docked in system tray.", "info")
    record_tray_dock_history(app, True)


def toggle_mini_hud_visibility(app: Any) -> None:
    """Show, restore, or hide the floating Mini HUD from tray menu."""
    hud = getattr(app, "mini_hud", None)
    if not (hud and _safe_ignore(hud.winfo_exists)):
        app._toggle_mini_hud(); record_mini_hud_history(app, True); return
    if hud.wm_state() != "withdrawn":
        hud.withdraw(); app.terminal.append_log("Floating Mini-HUD hidden.", "info")
        record_mini_hud_history(app, False); return
    ctx = app._merged_context()
    hud.restore_hud(idle_sec=ctx.get("idle_sec"), idle_threshold=ctx.get("idle_threshold", ctx.get("inactivity_threshold_sec")))
    if hasattr(hud, "set_ai_visible"): hud.set_ai_visible(is_monitor_enabled(getattr(app, "config", None), "ai"))
    record_mini_hud_history(app, True)


def init_app_tray_icon(app: Any, create_fn: Any, start_fn: Any) -> Optional[Any]:
    """Create and start tray icon, falling back to native Win32 if pystray start fails."""
    icon = create_fn(app)
    if icon is None:
        return None
    if start_fn(icon):
        return icon
    if not isinstance(icon, Win32TrayIcon):
        stop_tray_icon(icon)
        fb_icon = create_win32_fallback_icon(app)
        if fb_icon is not None and start_fn(fb_icon):
            return fb_icon
    if getattr(app, "logger", None) is not None:
        _safe_ignore(app.logger.warning, "[SYSTEM_TRAY] Tray icon failed to start; disabling tray docking.")
    return None


def handle_window_close_request(app: Any, dialog_cls: Any = None) -> None:
    """Route close button / WM_DELETE_WINDOW directly to tray or immediate clean exit."""
    del dialog_cls
    if getattr(getattr(app, "config", None), "minimize_to_tray", False):
        app.dock_to_tray()
        return
    shutdown_fn = getattr(app, "_shutdown_and_exit", None)
    if callable(shutdown_fn):
        shutdown_fn()
    else:
        shutdown_and_exit_app(app)


def minimize_app_to_background(app: Any) -> None:
    """Minimize app to tray (or taskbar fallback) without ever spawning Mini HUD."""
    app.dock_to_tray()


def restore_master_window_from_tray(app: Any) -> None:
    """Restore main cockpit window from tray or Mini HUD and close Mini HUD."""
    hide_fullscreen_timer_only(app)
    app.deiconify(); app.state("normal"); app.lift(); app.focus_force()
    hud = getattr(app, "mini_hud", None)
    had_hud = bool(hud is not None and _safe_ignore(hud.winfo_exists))
    if had_hud:
        _safe_ignore(hud.destroy); app.mini_hud = None
    app.btn_hud.config(text="🪟 Detach Mini HUD"); app.title_bar.btn_hud.tooltip = "Detach Floating Mini HUD"
    msg = "Master cockpit restored from Mini HUD." if had_hud else "Master cockpit restored from System Tray."
    if getattr(app, "terminal", None) is not None:
        _safe_ignore(app.terminal.append_log, msg, "info")
    record_window_restore_history(app)


def cleanup_app_runtime(app: Any) -> None:
    """Idempotently cancel timers, detach logger, stop tray, Mini HUD, and coordinator."""
    if getattr(app, "_cleanup_done", False): return
    app._cleanup_done = True; app._is_running = False
    for attr, fn in (("_event_after_id", app.after_cancel), ("tray_icon", stop_tray_icon)):
        obj = getattr(app, attr, None)
        if obj is not None: setattr(app, attr, None); _safe_ignore(fn, obj)
    handler = getattr(app, "_log_handler", None)
    if handler is not None and getattr(app, "logger", None) is not None:
        app._log_handler = None; _safe_ignore(app.logger.removeHandler, handler)
    hud = getattr(app, "mini_hud", None)
    if hud is not None and _safe_ignore(hud.winfo_exists):
        _safe_ignore(hud.destroy); app.mini_hud = None
    destroy_timer_only_window(app)
    store = getattr(app, "history_store", None) or getattr(getattr(app, "coordinator", None), "history_store", None)
    if store is not None: _safe_ignore(store.end_session, "Application closed")
    if getattr(app, "coordinator", None) is not None: _safe_ignore(app.coordinator.stop_background_loop, 1.0)


def shutdown_and_exit_app(app: Any) -> None:
    """Close confirmation dialog if open, run idempotent cleanup, and exit Tk cleanly."""
    dlg = getattr(app, "_close_dialog", None)
    if dlg is not None and _safe_ignore(dlg.winfo_exists): _safe_ignore(dlg.destroy)
    app._close_dialog = None
    cleanup_app_runtime(app)
    if _safe_ignore(app.winfo_exists):
        _safe_ignore(app.quit); _safe_ignore(app.destroy)


__all__ = [
    "is_tray_active", "dock_app_to_tray", "toggle_mini_hud_visibility", "init_app_tray_icon",
    "handle_window_close_request", "minimize_app_to_background", "restore_master_window_from_tray",
    "cleanup_app_runtime", "shutdown_and_exit_app",
]
