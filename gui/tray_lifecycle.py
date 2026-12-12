# -*- coding: utf-8 -*-
"""gui.tray_lifecycle: Window close routing, system tray docking, Mini HUD toggle, and teardown."""

import sys
from typing import Any, Optional

from core.app_closer import is_running_under_test
from core.config import STARTUP_HUD_STYLES, STARTUP_LAUNCH_MODES, load_settings_config
from core.monitoring_registry import is_monitor_enabled
from core.system_tray import create_win32_fallback_icon, notify_tray_icon, stop_tray_icon
from core.win32_tray import Win32TrayIcon
from core.win32_window import prepare_hwnd_for_tray_hide, resolve_top_level_hwnd
from gui.history_bridge import record_mini_hud_history, record_tray_dock_history, record_window_restore_history
from gui.timer_only_bridge import destroy_timer_only_window, hide_fullscreen_timer_only
from gui.tray_dock_transition import execute_tray_dock_transition
from gui.window_reveal_staging import coerce_valid_size, parse_geometry_size, reveal_staged_window


def _safe_ignore(fn: Any, *args: Any, **kwargs: Any) -> Any:
    try: return fn(*args, **kwargs)
    except Exception: return None


def _minimize_taskbar_fallback(app: Any) -> None:
    """Reveal window on taskbar and minimize via frameless-safe delegate when available."""
    _safe_ignore(app.deiconify)
    if hasattr(app, "apply_titlebar_mode"):
        _safe_ignore(app.apply_titlebar_mode)
    min_fn = getattr(app, "minimize_to_taskbar", None)
    _safe_ignore(min_fn if callable(min_fn) else app.iconify)


def is_tray_active(app: Any) -> bool:
    """Return True only when app.tray_icon exists and is actively running."""
    icon = getattr(app, "tray_icon", None)
    return False if icon is None else bool(getattr(icon, "is_running", True))


def _resolve_silent_startup(app: Any, cfg: Any = None) -> bool:
    """Resolve effective silent_startup boolean from app attribute or config."""
    app_silent = getattr(app, "silent_startup", None)
    if isinstance(app_silent, bool):
        return app_silent
    cfg_obj = cfg if cfg is not None else getattr(app, "config", None)
    return bool(getattr(cfg_obj, "silent_startup", False))


def _notify_tray_dock(app: Any, silent: bool, message: str) -> None:
    """Display tray balloon notification when not silent and outside test mode."""
    if (not silent) and (not is_running_under_test()):
        notify_tray_icon(
            getattr(app, "tray_icon", None),
            message,
            "Smart Shutdown",
        )


def _handle_inactive_tray_fallback(app: Any) -> None:
    """Log tray unavailability, minimize to taskbar, and record history."""
    msg = "System tray unavailable; minimizing to taskbar instead."
    if getattr(app, "logger", None) is not None:
        _safe_ignore(app.logger.warning, msg)
    if getattr(app, "terminal", None) is not None:
        _safe_ignore(app.terminal.append_log, msg, "warn")
    _minimize_taskbar_fallback(app)
    record_tray_dock_history(app, False)


def _prepare_app_window_for_tray_hide(app: Any) -> None:
    """Strip frameless WS_EX_APPWINDOW and hand off foreground before withdraw()."""
    if sys.platform != "win32" or is_running_under_test():
        return
    winfo_id_fn = getattr(app, "winfo_id", None)
    if not callable(winfo_id_fn):
        return
    raw_id = _safe_ignore(winfo_id_fn)
    if not raw_id:
        return
    hwnd = _safe_ignore(resolve_top_level_hwnd, int(raw_id))
    if hwnd and int(hwnd) > 0:
        _safe_ignore(prepare_hwnd_for_tray_hide, int(hwnd))
        app._frameless_styles_applied = False


def dock_app_to_tray(app: Any, silent: Optional[bool] = None) -> None:
    """Dock app to system tray (notifying unless silent), or minimize to taskbar if inactive."""
    hud = getattr(app, "mini_hud", None)
    if hud is not None and _safe_ignore(hud.winfo_exists): _safe_ignore(hud.withdraw)
    hide_fullscreen_timer_only(app)
    if not is_tray_active(app):
        _handle_inactive_tray_fallback(app); return
    is_silent = silent if isinstance(silent, bool) else _resolve_silent_startup(app)
    _prepare_app_window_for_tray_hide(app)
    execute_tray_dock_transition(app, is_silent, "Smart Shutdown is minimized to the system tray.", "Smart Shutdown docked in system tray.")


def _is_widget_visible(widget: Any) -> bool:
    """Return True when a Tk widget exists and is not withdrawn."""
    if widget is None:
        return False
    exists_fn = getattr(widget, "winfo_exists", None)
    if callable(exists_fn) and not _safe_ignore(exists_fn):
        return False
    vis_fn = getattr(widget, "is_visible", None)
    if callable(vis_fn):
        return bool(_safe_ignore(vis_fn))
    wm_fn = getattr(widget, "wm_state", None)
    return (not callable(wm_fn)) or (_safe_ignore(wm_fn) != "withdrawn")


def _is_mini_timer_only_visible(app: Any) -> bool:
    """Return True when TimerOnlyWindow is alive, visible, and in 'mini' mode."""
    to_win = getattr(app, "timer_only_win", None)
    return bool(to_win is not None and getattr(to_win, "mode", None) == "mini" and _is_widget_visible(to_win))


def _open_compact_mini_hud(app: Any) -> None:
    """Open compact FloatingMiniOverlay using _show_compact_mini_hud with mock fallback."""
    show_fn = getattr(app, "_show_compact_mini_hud", None)
    if callable(show_fn):
        show_fn()
    else:
        app._toggle_mini_hud()


def _reset_compact_hud_button(app: Any) -> None:
    """Reset main window detach HUD button label and tooltip after compact HUD closes."""
    btn_hud = getattr(app, "btn_hud", None)
    if btn_hud is not None:
        _safe_ignore(btn_hud.config, text="🪟 Detach Mini HUD")
    tb_hud = getattr(getattr(app, "title_bar", None), "btn_hud", None)
    if tb_hud is not None:
        tb_hud.tooltip = "Detach Floating Mini HUD"


def resolve_hud_style(app: Any, cfg: Any = None) -> str:
    """Return normalized Mini HUD style ('compact' or 'circle_mini') from app or config."""
    app_style = getattr(app, "startup_hud_style", None)
    cfg_obj = cfg if cfg is not None else getattr(app, "config", None)
    raw = app_style if isinstance(app_style, str) and app_style else getattr(cfg_obj, "startup_hud_style", "circle_mini")
    style = str(raw or "circle_mini")
    return style if style in STARTUP_HUD_STYLES else "circle_mini"


def _toggle_circle_mini_from_tray(app: Any) -> None:
    """Toggle TimerOnlyWindow('mini') from tray and record Mini HUD history."""
    was_visible = _is_mini_timer_only_visible(app)
    toggle_fn = getattr(app, "toggle_timer_only_mini", None)
    if callable(toggle_fn):
        toggle_fn()
        visible = _is_mini_timer_only_visible(app) if getattr(app, "timer_only_win", None) is not None else (not was_visible)
    elif was_visible:
        to_win = getattr(app, "timer_only_win", None)
        hide_fn = getattr(to_win, "hide_window", None) or getattr(to_win, "withdraw", None)
        if callable(hide_fn):
            _safe_ignore(hide_fn)
        visible = False
    else:
        app.show_timer_only("mini")
        visible = True
    record_mini_hud_history(app, visible)


def toggle_mini_hud_visibility(app: Any) -> None:
    """Show, restore, or hide the active Mini HUD style from tray menu."""
    hud = getattr(app, "mini_hud", None)
    hud_alive = bool(hud and _safe_ignore(hud.winfo_exists))
    if resolve_hud_style(app) == "circle_mini" and not _is_widget_visible(hud):
        _toggle_circle_mini_from_tray(app)
        return
    if not hud_alive:
        app._toggle_mini_hud(); record_mini_hud_history(app, True); return
    if hud.wm_state() != "withdrawn":
        hud.withdraw(); app.terminal.append_log("Floating Mini-HUD hidden.", "info")
        record_mini_hud_history(app, False); return
    ctx = app._merged_context()
    hud.restore_hud(idle_sec=ctx.get("idle_sec"), idle_threshold=ctx.get("idle_threshold", ctx.get("inactivity_threshold_sec")))
    if hasattr(hud, "set_ai_visible"): hud.set_ai_visible(is_monitor_enabled(getattr(app, "config", None), "ai"))
    record_mini_hud_history(app, True)


def apply_hud_style_change(app: Any, style: str, live_switch: bool = True) -> str:
    """Persist runtime HUD style selection and live-swap any currently visible Mini HUD."""
    target = style if style in STARTUP_HUD_STYLES else "circle_mini"
    app.startup_hud_style = target
    cfg = getattr(app, "config", None)
    if cfg is not None:
        cfg.startup_hud_style = target
    saved = getattr(app, "_last_saved_config_dict", None)
    if isinstance(saved, dict):
        saved["startup_hud_style"] = target
    coord = getattr(app, "coordinator", None)
    if cfg is not None and hasattr(coord, "update_config"):
        _safe_ignore(coord.update_config, cfg)
    if live_switch:
        _live_swap_mini_hud_style(app, target)
    return target


def _live_swap_mini_hud_style(app: Any, target: str) -> None:
    """Live-swap a currently visible Mini HUD between compact bar and mini dial."""
    hud = getattr(app, "mini_hud", None)
    if target == "circle_mini" and _is_widget_visible(hud):
        _safe_ignore(hud.destroy)
        app.mini_hud = None
        _reset_compact_hud_button(app)
        show_fn = getattr(app, "show_timer_only", None)
        if callable(show_fn):
            show_fn("mini")
        return
    if target == "compact" and _is_mini_timer_only_visible(app):
        to_win = getattr(app, "timer_only_win", None)
        if to_win is not None:
            _safe_ignore(to_win.hide_window)
        _open_compact_mini_hud(app)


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


def _resolve_restore_size(app: Any) -> Optional[tuple[int, int]]:
    """Resolve tray restore (w, h), honoring maximized work-area if stale."""
    g = parse_geometry_size(_safe_ignore(app.geometry))
    s = coerce_valid_size(getattr(app, "_startup_size", None))
    if getattr(app, "_is_maximized", False) is True and g in (None, s):
        a = _safe_ignore(getattr(app, "_get_windows_work_area", None) or (lambda: None))
        if isinstance(a, (tuple, list)) and len(a) == 4:
            w, h = max(100, int(a[2]) - int(a[0])), max(100, int(a[3]) - int(a[1]))
            _safe_ignore(app.geometry, f"{w}x{h}+{int(a[0])}+{int(a[1])}")
            return (w, h)
    c = getattr(getattr(app, "responsive_controller", None), "_last_size", None)
    return g or coerce_valid_size(c) or s


def restore_master_window_from_tray(app: Any) -> None:
    """Restore main cockpit window from tray or Mini HUD and close Mini HUD."""
    hide_fullscreen_timer_only(app)
    reveal_staged_window(app, target_size=_resolve_restore_size(app))
    hud = getattr(app, "mini_hud", None)
    had = bool(hud and _safe_ignore(hud.winfo_exists))
    if had:
        _safe_ignore(hud.destroy); app.mini_hud = None
    _reset_compact_hud_button(app)
    term = getattr(app, "terminal", None)
    if term is not None:
        _safe_ignore(term.append_log, f"Master cockpit restored from {'Mini HUD' if had else 'System Tray'}.", "info")
    record_window_restore_history(app)


def cleanup_app_runtime(app: Any) -> None:
    """Idempotently cancel timers, detach logger, stop tray, Mini HUD, and coordinator."""
    if getattr(app, "_cleanup_done", False): return
    app._cleanup_done = True; app._is_running = False
    ctrl = getattr(app, "responsive_controller", None)
    if ctrl is not None: _safe_ignore(ctrl.cancel)
    for attr, fn in (("_event_after_id", app.after_cancel), ("_configure_after_id", app.after_cancel), ("tray_icon", stop_tray_icon)):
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


def resolve_app_launch_mode(
    config: Any,
    start_in_mini_hud: Optional[bool],
    startup_launch_mode: Optional[str],
) -> str:
    """Resolve initial GUI launch mode from explicit overrides or SettingsConfig."""
    if startup_launch_mode is not None:
        raw = str(startup_launch_mode or "tray")
        return raw if raw in STARTUP_LAUNCH_MODES else "tray"
    if start_in_mini_hud is not None:
        return "mini_hud" if start_in_mini_hud else "window"
    cfg = config if config is not None else load_settings_config()
    raw = str(getattr(cfg, "startup_launch_mode", "tray") or "tray")
    return raw if raw in STARTUP_LAUNCH_MODES else "tray"


def apply_startup_tray_dock(app: Any, silent: bool = False) -> bool:
    """Dock app in system tray at startup (notifying unless silent), falling back to taskbar if inactive."""
    if not is_tray_active(app):
        _handle_inactive_tray_fallback(app); return False
    wm_fn = getattr(app, "wm_state", None)
    if not callable(wm_fn) or _safe_ignore(wm_fn) != "withdrawn":
        _prepare_app_window_for_tray_hide(app)
    msg = "Smart Shutdown started silently in system tray." if silent else "Smart Shutdown started in system tray."
    execute_tray_dock_transition(app, bool(silent), "Smart Shutdown is monitoring in the system tray.", msg)
    return True


def apply_startup_launch_mode(app: Any) -> None:
    """Apply initial tray, Mini HUD, or full cockpit launch presentation."""
    mode = str(getattr(app, "startup_launch_mode", "window") or "window")
    cfg = getattr(app, "config", None)
    if mode == "tray":
        apply_startup_tray_dock(app, silent=_resolve_silent_startup(app, cfg))
        return
    if mode != "mini_hud":
        return
    style = resolve_hud_style(app, cfg)
    if style == "circle_mini":
        app.show_timer_only("mini")
    else:
        _open_compact_mini_hud(app)
        if getattr(app, "terminal", None) is not None:
            _safe_ignore(app.terminal.append_log, "Started directly in Mini-HUD mode.", "info")


__all__ = [
    "is_tray_active", "dock_app_to_tray", "toggle_mini_hud_visibility", "init_app_tray_icon",
    "handle_window_close_request", "minimize_app_to_background", "restore_master_window_from_tray",
    "cleanup_app_runtime", "shutdown_and_exit_app",
    "resolve_app_launch_mode", "apply_startup_tray_dock", "apply_startup_launch_mode",
    "resolve_hud_style", "apply_hud_style_change",
]
