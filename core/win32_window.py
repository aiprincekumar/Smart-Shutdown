# -*- coding: utf-8 -*-
"""
core.win32_window: 64-bit safe Win32 window Z-order, frameless styles, work-area, and move utilities.
Department 06 Backend & Systems Engineering / Department 02 Architecture Compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import ctypes
from ctypes import wintypes
import sys
from typing import Any, Optional, Tuple

_USER32_CONFIGURED = False
_USER32_CONFIGURED_REF: Optional[object] = None
_GA_ROOT = 2
_GWL_STYLE = -16
_GWL_EXSTYLE = -20
_WS_MINIMIZEBOX = 0x00020000
_WS_SYSMENU = 0x00080000
_WS_CAPTION = 0x00C00000
_WS_EX_APPWINDOW = 0x00040000
_WS_EX_TOOLWINDOW = 0x00000080
_SPI_GETWORKAREA = 0x0030
_SW_MINIMIZE = 6
_SWP_NOSIZE = 0x0001
_SWP_NOMOVE = 0x0002
_SWP_NOZORDER = 0x0004
_SWP_NOACTIVATE = 0x0010
_SWP_FRAMECHANGED = 0x0020
_SWP_SHOWWINDOW = 0x0040
_SWP_MOVE_ONLY = _SWP_NOSIZE | _SWP_NOZORDER | _SWP_NOACTIVATE
_SWP_FRAMECHANGED_FLAGS = _SWP_NOSIZE | _SWP_NOMOVE | _SWP_NOZORDER | _SWP_NOACTIVATE | _SWP_FRAMECHANGED
_WM_NCLBUTTONDOWN = 0x00A1
_HTCAPTION = 2
_VK_LBUTTON = 0x01
_VK_RBUTTON = 0x02
_SM_SWAPBUTTON = 23


def _configure_user32_window_apis(user32: object) -> None:
    """Configure 64-bit safe argtypes/restype on user32 window APIs."""
    global _USER32_CONFIGURED, _USER32_CONFIGURED_REF
    if _USER32_CONFIGURED and _USER32_CONFIGURED_REF is user32:
        return
    lp, h, ui, ci, bl, lg = ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, ctypes.c_int, wintypes.BOOL, wintypes.LONG
    specs = (
        ("SetWindowPos", [h, h, ci, ci, ci, ci, ctypes.c_uint], bl),
        ("GetParent", [h], h),
        ("GetAncestor", [h, ui], h),
        ("GetWindowLongPtrW", [h, ci], lp),
        ("SetWindowLongPtrW", [h, ci, lp], lp),
        ("GetWindowLongW", [h, ci], lg),
        ("SetWindowLongW", [h, ci, lg], lg),
        ("ShowWindow", [h, ci], bl),
        ("SystemParametersInfoW", [ui, ui, wintypes.LPVOID, ui], bl),
        ("GetCursorPos", [ctypes.POINTER(wintypes.POINT)], bl),
        ("GetWindowRect", [h, ctypes.POINTER(wintypes.RECT)], bl),
        ("ReleaseCapture", [], bl),
        ("SendMessageW", [h, ui, wintypes.WPARAM, wintypes.LPARAM], lp),
        ("PostMessageW", [h, ui, wintypes.WPARAM, wintypes.LPARAM], bl),
        ("GetAsyncKeyState", [ci], ctypes.c_short),
        ("GetKeyState", [ci], ctypes.c_short),
        ("GetSystemMetrics", [ci], ci),
    )
    for name, argtypes, restype in specs:
        if hasattr(user32, name):
            fn = getattr(user32, name)
            fn.argtypes, fn.restype = argtypes, restype
    _USER32_CONFIGURED = True
    _USER32_CONFIGURED_REF = user32


def _get_configured_user32() -> Optional[Any]:
    """Return configured ctypes.windll.user32 on Windows, else None."""
    if sys.platform != "win32":
        return None
    windll = getattr(ctypes, "windll", None)
    user32 = getattr(windll, "user32", None) if windll is not None else None
    if user32 is not None:
        _configure_user32_window_apis(user32)
    return user32


def _parse_hwnd(hwnd: Any) -> int:
    """Validate and coerce an HWND-like value into a positive integer, else 0."""
    try:
        val = int(hwnd)
        return val if val > 0 else 0
    except Exception:
        return 0


def _get_window_long(user32: Any, hwnd: int, index: int) -> int:
    """Read 64-bit window long via GetWindowLongPtrW with 32-bit GetWindowLongW fallback."""
    if hasattr(user32, "GetWindowLongPtrW"):
        return int(user32.GetWindowLongPtrW(wintypes.HWND(hwnd), index))
    return int(user32.GetWindowLongW(wintypes.HWND(hwnd), index))


def _set_window_long(user32: Any, hwnd: int, index: int, value: int) -> None:
    """Write 64-bit window long via SetWindowLongPtrW with 32-bit SetWindowLongW fallback."""
    if hasattr(user32, "SetWindowLongPtrW"):
        user32.SetWindowLongPtrW(wintypes.HWND(hwnd), index, int(value))
        return
    user32.SetWindowLongW(wintypes.HWND(hwnd), index, ctypes.c_int32(int(value)).value)


def make_hwnd_topmost(hwnd: int) -> bool:
    """Set HWND_TOPMOST flag on window handle to stay above exclusive fullscreen video."""
    hwnd_val = _parse_hwnd(hwnd)
    if not hwnd_val:
        return False
    try:
        user32 = _get_configured_user32()
        if user32 is None:
            return False
        flags = _SWP_NOMOVE | _SWP_NOSIZE | _SWP_SHOWWINDOW
        res = user32.SetWindowPos(wintypes.HWND(hwnd_val), wintypes.HWND(-1), 0, 0, 0, 0, flags)
        return bool(res)
    except Exception:
        return False


def resolve_top_level_hwnd(widget_id: int) -> int:
    """Resolve top-level Win32 HWND for a Tk widget id via GA_ROOT or GetParent."""
    wid = _parse_hwnd(widget_id)
    if not wid:
        return 0
    try:
        user32 = _get_configured_user32()
        if user32 is None:
            return 0
        if hasattr(user32, "GetAncestor"):
            root = int(user32.GetAncestor(wintypes.HWND(wid), _GA_ROOT) or 0)
            if root > 0:
                return root
        if hasattr(user32, "GetParent"):
            return int(user32.GetParent(wintypes.HWND(wid)) or wid)
        return wid
    except Exception:
        return 0


def apply_frameless_window_styles(hwnd: int) -> bool:
    """Ensure frameless window shows in taskbar (WS_EX_APPWINDOW) and supports minimize."""
    hwnd_val = _parse_hwnd(hwnd)
    if not hwnd_val:
        return False
    try:
        user32 = _get_configured_user32()
        if user32 is None:
            return False
        ex_style = _get_window_long(user32, hwnd_val, _GWL_EXSTYLE)
        _set_window_long(user32, hwnd_val, _GWL_EXSTYLE, (ex_style & ~_WS_EX_TOOLWINDOW) | _WS_EX_APPWINDOW)
        style = _get_window_long(user32, hwnd_val, _GWL_STYLE)
        _set_window_long(user32, hwnd_val, _GWL_STYLE, (style & ~_WS_CAPTION) | _WS_MINIMIZEBOX | _WS_SYSMENU)
        if hasattr(user32, "SetWindowPos"):
            user32.SetWindowPos(wintypes.HWND(hwnd_val), wintypes.HWND(0), 0, 0, 0, 0, _SWP_FRAMECHANGED_FLAGS)
        return True
    except Exception:
        return False


def get_primary_work_area() -> Optional[Tuple[int, int, int, int]]:
    """Return (left, top, right, bottom) of primary monitor work area via SPI_GETWORKAREA."""
    try:
        user32 = _get_configured_user32()
        if user32 is None or not hasattr(user32, "SystemParametersInfoW"):
            return None
        rect = wintypes.RECT()
        if not user32.SystemParametersInfoW(_SPI_GETWORKAREA, 0, ctypes.byref(rect), 0):
            return None
        return (int(rect.left), int(rect.top), int(rect.right), int(rect.bottom))
    except Exception:
        return None


def show_window_minimized(hwnd: int) -> bool:
    """Minimize a Win32 HWND cleanly to the Windows taskbar via ShowWindow(SW_MINIMIZE)."""
    hwnd_val = _parse_hwnd(hwnd)
    if not hwnd_val:
        return False
    try:
        user32 = _get_configured_user32()
        if user32 is None or not hasattr(user32, "ShowWindow"):
            return False
        user32.ShowWindow(wintypes.HWND(hwnd_val), _SW_MINIMIZE)
        return True
    except Exception:
        return False


def get_cursor_pos() -> Optional[Tuple[int, int]]:
    """Return current Win32 screen cursor position (x, y), or None if unavailable."""
    try:
        user32 = _get_configured_user32()
        if user32 is None:
            return None
        pt = wintypes.POINT()
        if not user32.GetCursorPos(ctypes.byref(pt)):
            return None
        return (int(pt.x), int(pt.y))
    except Exception:
        return None


def get_window_rect(hwnd: int) -> Optional[Tuple[int, int, int, int]]:
    """Return Win32 window rectangle (left, top, right, bottom), or None on failure."""
    hwnd_val = _parse_hwnd(hwnd)
    if not hwnd_val:
        return None
    try:
        user32 = _get_configured_user32()
        if user32 is None:
            return None
        rect = wintypes.RECT()
        if not user32.GetWindowRect(wintypes.HWND(hwnd_val), ctypes.byref(rect)):
            return None
        return (int(rect.left), int(rect.top), int(rect.right), int(rect.bottom))
    except Exception:
        return None


def move_hwnd_pos(hwnd: int, x: int, y: int) -> bool:
    """Move a Win32 HWND to (x, y) without resizing, z-order change, or activation."""
    hwnd_val = _parse_hwnd(hwnd)
    if not hwnd_val:
        return False
    try:
        user32 = _get_configured_user32()
        if user32 is None:
            return False
        res = user32.SetWindowPos(
            wintypes.HWND(hwnd_val),
            wintypes.HWND(0),
            int(x),
            int(y),
            0,
            0,
            _SWP_MOVE_ONLY,
        )
        return bool(res)
    except Exception:
        return False


def is_primary_mouse_down() -> bool:
    """Return True when the physical primary mouse button is currently pressed."""
    try:
        user32 = _get_configured_user32()
        if user32 is None:
            return False
        swapped = hasattr(user32, "GetSystemMetrics") and bool(user32.GetSystemMetrics(_SM_SWAPBUTTON))
        vk = _VK_RBUTTON if swapped else _VK_LBUTTON
        if hasattr(user32, "GetAsyncKeyState"):
            return bool(int(user32.GetAsyncKeyState(vk)) & 0x8000)
        if hasattr(user32, "GetKeyState"):
            return bool(int(user32.GetKeyState(_VK_LBUTTON)) & 0x8000)
        return True
    except Exception:
        return False


def begin_native_drag(hwnd: int, x_root: int = 0, y_root: int = 0) -> bool:
    """Post non-blocking WM_NCLBUTTONDOWN/HTCAPTION; never block Tk with SendMessageW."""
    hwnd_val = _parse_hwnd(hwnd)
    if not hwnd_val:
        return False
    try:
        user32 = _get_configured_user32()
        if user32 is None or not (hasattr(user32, "ReleaseCapture") and hasattr(user32, "PostMessageW")):
            return False
        pos = get_cursor_pos()
        px, py = pos if pos is not None else (int(x_root), int(y_root))
        packed = ctypes.c_int32(((py & 0xFFFF) << 16) | (px & 0xFFFF)).value
        user32.ReleaseCapture()
        # PostMessageW avoids synchronous SendMessageW GIL-released modal loops that crash Tk timers.
        return bool(
            user32.PostMessageW(
                wintypes.HWND(hwnd_val),
                _WM_NCLBUTTONDOWN,
                wintypes.WPARAM(_HTCAPTION),
                wintypes.LPARAM(packed),
            )
        )
    except Exception:
        return False


__all__ = [
    "make_hwnd_topmost",
    "resolve_top_level_hwnd",
    "apply_frameless_window_styles",
    "get_primary_work_area",
    "show_window_minimized",
    "get_cursor_pos",
    "get_window_rect",
    "move_hwnd_pos",
    "is_primary_mouse_down",
    "begin_native_drag",
]
