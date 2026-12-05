# -*- coding: utf-8 -*-
"""gui.window_chrome_bridge: Work-area maximize/restore, frameless titlebar mode, taskbar minimize, and drag."""

import ctypes, sys
from typing import Any, Optional, Tuple

_GWL_STYLE = -16
_GWL_EXSTYLE = -20
_WS_MINIMIZEBOX = 0x00020000
_WS_SYSMENU = 0x00080000
_WS_CAPTION = 0x00C00000
_WS_EX_APPWINDOW = 0x00040000
_WS_EX_TOOLWINDOW = 0x00000080
_SWP_NOACTIVATE = 0x0010
_SWP_FRAMECHANGED_FLAGS = 0x0027 | _SWP_NOACTIVATE
_SW_MINIMIZE = 6


def _is_override_redirect(app: Any) -> bool:
    """Return True when the window currently has Tk override-redirect enabled."""
    try:
        return bool(app.overrideredirect())
    except Exception:
        return False


def _resolve_window_hwnd(app: Any) -> int:
    """Resolve top-level Win32 HWND for a Tk window (wrapper parent when present)."""
    if sys.platform != "win32":
        return 0
    try:
        app.update_idletasks()
        wid = int(app.winfo_id())
        return int(ctypes.windll.user32.GetParent(wid) or wid)
    except Exception:
        return 0


def _apply_frameless_win32_styles(hwnd: int) -> None:
    """Ensure frameless window shows in taskbar (WS_EX_APPWINDOW) and supports minimize."""
    if sys.platform != "win32" or not hwnd:
        return
    try:
        user32 = ctypes.windll.user32
        ex_style = user32.GetWindowLongW(hwnd, _GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, _GWL_EXSTYLE, (ex_style & ~_WS_EX_TOOLWINDOW) | _WS_EX_APPWINDOW)
        style = user32.GetWindowLongW(hwnd, _GWL_STYLE)
        user32.SetWindowLongW(hwnd, _GWL_STYLE, (style & ~_WS_CAPTION) | _WS_MINIMIZEBOX | _WS_SYSMENU)
        user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, _SWP_FRAMECHANGED_FLAGS)
    except Exception:
        pass


def get_windows_work_area(app: Any) -> Tuple[int, int, int, int]:
    """Return (left, top, right, bottom) of the primary monitor work area via SPI_GETWORKAREA."""
    if sys.platform == "win32":
        try:
            from ctypes import wintypes
            rect = wintypes.RECT()
            if ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):
                return (int(rect.left), int(rect.top), int(rect.right), int(rect.bottom))
        except Exception:
            pass
    return (0, 0, int(app.winfo_screenwidth()), int(app.winfo_screenheight()))


def toggle_maximize_restore(app: Any) -> None:
    """Toggle between work-area maximized size and saved normal geometry."""
    if not getattr(app, "_is_maximized", False):
        app._restore_geometry = app.geometry()
        left, top, right, bottom = get_windows_work_area(app)
        w, h = max(100, right - left), max(100, bottom - top)
        app.geometry(f"{w}x{h}+{left}+{top}")
        app._is_maximized = True
    else:
        app._is_maximized = False
        if getattr(app, "_restore_geometry", None):
            app.geometry(app._restore_geometry)
        else:
            app._center_window()
    tb = getattr(app, "title_bar", None)
    if tb is not None and hasattr(tb, "set_maximized"):
        tb.set_maximized(app._is_maximized)


def _minimize_frameless_fallback(app: Any) -> None:
    """Fallback for non-Windows override-redirect windows where iconify() raises TclError."""
    def _restore_override(_event: Any = None) -> None:
        try:
            if _event is not None and getattr(_event, "widget", app) is not app:
                return
            if not getattr(app, "_frameless_restore_pending", False):
                return
            if app.wm_state() != "normal":
                return
            app._frameless_restore_pending = False
            app.overrideredirect(True)
        except Exception:
            pass

    app._frameless_restore_pending = True
    if not getattr(app, "_frameless_map_bound", False):
        app.bind("<Map>", _restore_override, add="+")
        app._frameless_map_bound = True
    app.overrideredirect(False)
    app.iconify()


def minimize_to_taskbar(app: Any) -> None:
    """Minimize app cleanly to taskbar in both native and frameless (overrideredirect) modes."""
    if not _is_override_redirect(app):
        app.update_idletasks()
        app.iconify()
        app.update_idletasks()
        return
    hwnd = _resolve_window_hwnd(app)
    if hwnd:
        _apply_frameless_win32_styles(hwnd)
        ctypes.windll.user32.ShowWindow(hwnd, _SW_MINIMIZE)
        app.update_idletasks()
        return
    _minimize_frameless_fallback(app)


def _on_titlebar_drag_start(app: Any, event: Any) -> None:
    app._drag_offset = (int(event.x_root) - app.winfo_x(), int(event.y_root) - app.winfo_y())


def _on_titlebar_drag_motion(app: Any, event: Any) -> None:
    if getattr(app, "_is_maximized", False) or not _is_override_redirect(app):
        return
    dx, dy = getattr(app, "_drag_offset", (0, 0))
    app.geometry(f"+{int(event.x_root) - dx}+{int(event.y_root) - dy}")


def bind_titlebar_drag(app: Any) -> None:
    """Bind custom mouse-drag handlers once to the custom header for frameless mode."""
    tb = getattr(app, "title_bar", None)
    if tb is None:
        return
    targets = [tb]
    for attr in ("lbl_branding", "pill_ai", "pill_sentinel"):
        w = getattr(tb, attr, None)
        if w is not None:
            targets.append(w)
    for w in targets:
        if getattr(w, "_titlebar_drag_bound", False):
            continue
        w.bind("<ButtonPress-1>", lambda e, a=app: _on_titlebar_drag_start(a, e), add="+")
        w.bind("<B1-Motion>", lambda e, a=app: _on_titlebar_drag_motion(a, e), add="+")
        w._titlebar_drag_bound = True


def apply_titlebar_mode(app: Any, show_native: Optional[bool] = None) -> None:
    """Apply native Windows title bar ON/OFF with WS_EX_APPWINDOW taskbar support."""
    native = bool(getattr(app.config, "show_native_titlebar", False)) if show_native is None else bool(show_native)
    app.overrideredirect(not native)
    app.update_idletasks()
    if native:
        return
    bind_titlebar_drag(app)
    _apply_frameless_win32_styles(_resolve_window_hwnd(app))
