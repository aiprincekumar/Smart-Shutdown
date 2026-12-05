# -*- coding: utf-8 -*-
"""
core.system_tray: Windows 11 notification area / system tray integration.
Provides background docking, pystray + native Win32 fallback, and context menu.
Department 05 Frontend and Desktop / Department 06 Backend and Systems Engineering.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import logging
import threading
import time
from typing import Any, Callable, Optional

try:
    import tkinter as tk
    _TK_ERRORS = (tk.TclError, RuntimeError)
except Exception:
    tk = None  # type: ignore
    _TK_ERRORS = (RuntimeError,)

logger_instance = logging.getLogger("SmartShutdown")

try:
    from PIL import Image, ImageDraw
    PIL_AVAILABLE = True
except ImportError:
    Image = None  # type: ignore
    ImageDraw = None  # type: ignore
    PIL_AVAILABLE = False

try:
    import pystray
    from pystray import MenuItem as item, Menu as menu
    PYSTRAY_AVAILABLE = True
except ImportError:
    pystray = None  # type: ignore
    item = None  # type: ignore
    menu = None  # type: ignore
    PYSTRAY_AVAILABLE = False

try:
    from core.app_closer import is_running_under_test
except ImportError:
    def is_running_under_test() -> bool:
        return False

try:
    from core.history import get_runtime_history_store
except ImportError:
    def get_runtime_history_store(*_args: Any, **_kwargs: Any) -> Optional[Any]:
        return None

try:
    from core.monitor_power import toggle_monitor_power_off
except ImportError:
    def toggle_monitor_power_off(**_opts: Any) -> bool:
        return False

try:
    from core.feature_registry import gate_feature_action
except ImportError:
    def gate_feature_action(*_args: Any, **_kwargs: Any) -> bool:
        return True

try:
    from core.win32_tray import TrayMenuItem, create_win32_tray_icon
except ImportError:
    TrayMenuItem = None  # type: ignore

    def create_win32_tray_icon(*_args: Any, **_kwargs: Any) -> Optional[Any]:
        return None


def _create_default_tray_image(width: int = 64, height: int = 64) -> Optional[Any]:
    """Generate a custom cyan/emerald shield icon for the Windows notification tray."""
    if not PIL_AVAILABLE or Image is None or ImageDraw is None:
        return None
    try:
        img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        pts = [
            (width // 2, 4), (width - 6, 14), (width - 12, height - 16),
            (width // 2, height - 4), (12, height - 16), (6, 14),
        ]
        draw.polygon(pts, fill="#06B6D4", outline="#38BDF8")
        inner = [
            (width // 2, 14), (width - 14, 22), (width - 18, height - 22),
            (width // 2, height - 12), (18, height - 22), (14, 22),
        ]
        draw.polygon(inner, fill="#0F172A", outline="#06B6D4")
        return img
    except Exception as exc:
        logger_instance.warning(f"[SYSTEM_TRAY] Failed to create tray image: {exc}")
        return None


def _invoke_app_method(
    app: Any,
    method_name: str,
    args: tuple,
    pre_hook: Optional[Callable[[], None]] = None,
) -> None:
    """Invoke a callable attribute on app while guarding against Tk teardown errors."""
    if app is None or getattr(app, "_cleanup_done", False) or not getattr(app, "_is_running", True):
        return
    if hasattr(app, "winfo_exists"):
        try:
            if not app.winfo_exists():
                return
        except _TK_ERRORS as exc:
            logger_instance.debug(f"[SYSTEM_TRAY] Skipping {method_name} after Tk teardown: {exc}")
            return
    fn = getattr(app, method_name, None)
    if not callable(fn):
        return
    try:
        if pre_hook is not None:
            pre_hook()
        fn(*args)
    except _TK_ERRORS as exc:
        logger_instance.debug(f"[SYSTEM_TRAY] Skipping {method_name} after Tk teardown: {exc}")
    except Exception as exc:
        logger_instance.error(f"[SYSTEM_TRAY] Error invoking {method_name}: {exc}")


def _safe_dispatch(
    app: Any,
    method_name: str,
    *args: Any,
    pre_hook: Optional[Callable[[], None]] = None,
) -> None:
    """Dispatch a callback safely onto Tkinter's main event loop if alive."""
    if app is None or getattr(app, "_cleanup_done", False) or not getattr(app, "_is_running", True):
        return
    after_fn = getattr(app, "after", None)
    if callable(after_fn):
        try:
            if threading.current_thread() is threading.main_thread():
                if hasattr(app, "winfo_exists") and not app.winfo_exists():
                    return
            after_fn(0, lambda: _invoke_app_method(app, method_name, args, pre_hook=pre_hook))
            return
        except _TK_ERRORS as exc:
            logger_instance.debug(f"[SYSTEM_TRAY] Tk loop unavailable for {method_name}: {exc}")
            return
        except Exception as exc:
            logger_instance.debug(f"[SYSTEM_TRAY] Failed to schedule {method_name} on Tk loop: {exc}")
            return
    _invoke_app_method(app, method_name, args, pre_hook=pre_hook)


def _safe_dispatch_gated(app: Any, feature_key: str, method_name: str, *args: Any) -> None:
    """Gate a tray action via feature_registry before dispatching to the app."""
    cfg = getattr(app, "config", None)
    if not gate_feature_action(feature_key, config=cfg, logger=logger_instance, context="system_tray"):
        return
    _safe_dispatch(app, method_name, *args)


def _dispatch_toggle_monitor(app_reference: Any) -> None:
    """Route monitor toggle through app handler when available, else direct DPMS helper."""
    cfg = getattr(app_reference, "config", None)
    if not gate_feature_action("toggle_monitor", config=cfg, logger=logger_instance, context="system_tray"):
        return
    if hasattr(app_reference, "_on_toggle_monitor_clicked"):
        _safe_dispatch(
            app_reference,
            "_on_toggle_monitor_clicked",
            pre_hook=lambda: setattr(app_reference, "_dpms_source", "tray"),
        )
    else:
        store = get_runtime_history_store() if not is_running_under_test() else None
        ok = toggle_monitor_power_off(history_store=store, source="tray")
        if not ok:
            logger_instance.info("[SYSTEM_TRAY] Monitor toggle skipped or unavailable (DPMS disabled or failed).")


def _dispatch_toggle_mini_hud(app_reference: Any) -> None:
    """Toggle Mini HUD visibility if supported, else fall back to restore_mini_hud."""
    method = "toggle_mini_hud" if hasattr(app_reference, "toggle_mini_hud") else "restore_mini_hud"
    _safe_dispatch(app_reference, method)


def _build_tray_menu_entries(app_reference: Any) -> list[Any]:
    """Return canonical tray menu entries shared by pystray and Win32TrayIcon."""
    if TrayMenuItem is None:
        return []
    return [
        TrayMenuItem(1001, "Show Cockpit", lambda: _safe_dispatch(app_reference, "restore_master_window"), is_default=True),
        TrayMenuItem(1002, "🪟 Show / Hide Mini HUD", lambda: _dispatch_toggle_mini_hud(app_reference)),
        TrayMenuItem(1007, "⏱️ Show/Hide Timer Only", lambda: _safe_dispatch_gated(app_reference, "timer_only", "toggle_timer_only_fullscreen")),
        TrayMenuItem(1008, "⏱️ Show/Hide Mini Timer HUD Only", lambda: _safe_dispatch_gated(app_reference, "timer_only", "toggle_timer_only_mini")),
        TrayMenuItem(1003, "⏸️ Pause / Resume", lambda: _safe_dispatch(app_reference, "_on_pause_clicked")),
        TrayMenuItem(1004, "💤 +15m Snooze", lambda: _safe_dispatch_gated(app_reference, "snooze", "_on_snooze_clicked", 900)),
        TrayMenuItem(1005, "🖥️ Toggle Monitor", lambda: _dispatch_toggle_monitor(app_reference)),
        TrayMenuItem(1006, "✕ Exit Smart Shutdown", lambda: _safe_dispatch(app_reference, "_shutdown_and_exit")),
    ]


def create_win32_fallback_icon(app_reference: Any) -> Optional[Any]:
    """Construct native Win32TrayIcon fallback directly for Windows notification area."""
    entries = _build_tray_menu_entries(app_reference)
    win32_icon = create_win32_tray_icon(
        app_reference, entries, on_activate=lambda: _safe_dispatch(app_reference, "restore_master_window")
    )
    if win32_icon is not None:
        logger_instance.info("[SYSTEM_TRAY] Using native Win32 Shell_NotifyIconW tray backend.")
        return win32_icon
    return None


def _make_pystray_action(cb: Optional[Callable[[], None]]) -> Callable[[Any, Any], None]:
    """Bind a zero-arg tray callback into a 2-arg pystray MenuItem action."""
    return lambda _i, _m: cb() if cb else None


def create_system_tray_icon(app_reference: Any) -> Optional[Any]:
    """Construct a pystray Icon, falling back to native Win32TrayIcon when unavailable."""
    entries = _build_tray_menu_entries(app_reference)
    if PYSTRAY_AVAILABLE and pystray is not None and menu is not None and item is not None:
        img = _create_default_tray_image()
        if img is not None:
            try:
                tray_menu = menu(
                    *(item(e.label, _make_pystray_action(e.callback), default=e.is_default) for e in entries)
                )
                return pystray.Icon(name="SmartShutdown", icon=img, title="Smart Shutdown Cockpit", menu=tray_menu)
            except Exception as exc:
                logger_instance.warning(f"[SYSTEM_TRAY] Failed to initialize pystray.Icon: {exc}")

    win32_icon = create_win32_fallback_icon(app_reference)
    if win32_icon is not None:
        return win32_icon
    logger_instance.info("[SYSTEM_TRAY] System tray backend unavailable on this platform.")
    return None


def _wait_pystray_ready(icon: Any, timeout_sec: float = 1.5) -> None:
    """Wait briefly for pystray's detached thread to create _hwnd and register NIM_ADD."""
    if not (hasattr(icon, "_hwnd") and hasattr(icon, "visible")):
        return
    deadline = time.monotonic() + timeout_sec
    while time.monotonic() < deadline:
        if getattr(icon, "_hwnd", None) and getattr(icon, "visible", False):
            return
        time.sleep(0.02)


def start_tray_icon(icon: Optional[Any]) -> bool:
    """Launch system tray icon via run_detached() or daemon thread, honoring bool False."""
    if icon is None:
        return False
    if hasattr(icon, "run_detached"):
        try:
            res = icon.run_detached()
            if res is False:
                logger_instance.warning("[SYSTEM_TRAY] run_detached returned False; tray icon inactive.")
                return False
            _wait_pystray_ready(icon)
            logger_instance.info("[SYSTEM_TRAY] System tray icon running detached.")
            return True
        except Exception as exc:
            logger_instance.warning(f"[SYSTEM_TRAY] run_detached failed: {exc}; launching daemon thread.")
    if hasattr(icon, "run"):
        try:
            t = threading.Thread(target=icon.run, daemon=True, name="SystemTrayWorkerThread")
            t.start()
            return True
        except Exception as exc:
            logger_instance.warning(f"[SYSTEM_TRAY] Failed to start tray worker thread: {exc}")
    return False


def stop_tray_icon(icon: Optional[Any]) -> bool:
    """Stop and hide the system tray icon."""
    if icon is None:
        return False
    if hasattr(icon, "stop"):
        try:
            icon.stop()
            logger_instance.info("[SYSTEM_TRAY] System tray icon stopped successfully.")
            return True
        except Exception as exc:
            logger_instance.warning(f"[SYSTEM_TRAY] Error stopping system tray icon: {exc}")
    return False


def notify_tray_icon(icon: Optional[Any], message: str, title: str = "Smart Shutdown") -> bool:
    """Send an opt-in tray balloon notification when active and outside test mode."""
    if icon is None or is_running_under_test():
        return False
    notify_fn = getattr(icon, "notify", None)
    if not callable(notify_fn):
        return False
    try:
        _wait_pystray_ready(icon)
        res = notify_fn(message, title=title)
        return True if res is None else bool(res)
    except Exception as exc:
        logger_instance.warning(f"[SYSTEM_TRAY] Failed to send tray notification: {exc}")
        return False
