# -*- coding: utf-8 -*-
"""
core.win32_tray_hide: Pure zero-Tk Win32 foreground handoff and tray-hide helpers.
Department 06 Backend & Systems Engineering / Department 02 Architecture Compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import ctypes
from ctypes import wintypes
import sys
from typing import Any, Iterable

_GWL_STYLE = -16
_GWL_EXSTYLE = -20
_WS_CAPTION = 0x00C00000
_WS_EX_APPWINDOW = 0x00040000
_WS_EX_TOOLWINDOW = 0x00000080
_GW_HWNDNEXT = 2
_DWMWA_CLOAKED = 14
_MONITOR_DEFAULTTONEAREST = 2
_SWP_NOSIZE = 0x0001
_SWP_NOMOVE = 0x0002
_SWP_NOZORDER = 0x0004
_SWP_NOACTIVATE = 0x0010
_SWP_FRAMECHANGED = 0x0020
_SWP_SYNC_FRAME_FLAGS = _SWP_NOSIZE | _SWP_NOMOVE | _SWP_NOZORDER | _SWP_NOACTIVATE | _SWP_FRAMECHANGED
_HWND_NOTOPMOST = -2
_MAX_Z_ORDER_WALK = 4096
_SHELL_WINDOW_CLASSES = frozenset({"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"})


class _MONITORINFO(ctypes.Structure):
    """Win32 MONITORINFO structure passed to GetMonitorInfoW."""

    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


def _coerce_hwnd(hwnd: Any) -> int:
    """Validate and coerce an HWND-like or ctypes HANDLE value into a positive int."""
    try:
        raw = getattr(hwnd, "value", hwnd)
        val = int(raw)
        return val if val > 0 else 0
    except Exception:
        return 0


def _read_window_long(user32: Any, hwnd: int, index: int) -> int:
    """Read 64-bit window long via GetWindowLongPtrW with 32-bit fallback."""
    if hasattr(user32, "GetWindowLongPtrW"):
        return int(user32.GetWindowLongPtrW(wintypes.HWND(hwnd), index))
    if hasattr(user32, "GetWindowLongW"):
        return int(user32.GetWindowLongW(wintypes.HWND(hwnd), index))
    return 0


def _write_window_long(user32: Any, hwnd: int, index: int, value: int) -> None:
    """Write 64-bit window long via SetWindowLongPtrW with 32-bit fallback."""
    if hasattr(user32, "SetWindowLongPtrW"):
        user32.SetWindowLongPtrW(wintypes.HWND(hwnd), index, int(value))
        return
    if hasattr(user32, "SetWindowLongW"):
        user32.SetWindowLongW(wintypes.HWND(hwnd), index, ctypes.c_int32(int(value)).value)


def _read_window_class(user32: Any, hwnd: int) -> str:
    """Return Win32 class name for hwnd, or empty string on failure."""
    if not hasattr(user32, "GetClassNameW"):
        return ""
    buf = ctypes.create_unicode_buffer(256)
    length = int(user32.GetClassNameW(wintypes.HWND(hwnd), buf, 256) or 0)
    return buf.value.strip() if length > 0 else ""


def _is_hwnd_cloaked(hwnd: int) -> bool:
    """Return True if DWM reports hwnd as cloaked (DWMWA_CLOAKED=14)."""
    hwnd_val = _coerce_hwnd(hwnd)
    if not hwnd_val or sys.platform != "win32":
        return False
    try:
        windll = getattr(ctypes, "windll", None)
        dwmapi = getattr(windll, "dwmapi", None) if windll is not None else None
        if dwmapi is None or not hasattr(dwmapi, "DwmGetWindowAttribute"):
            return False
        fn = dwmapi.DwmGetWindowAttribute
        fn.argtypes = [wintypes.HWND, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD]
        fn.restype = ctypes.c_long
        cloaked = wintypes.DWORD(0)
        hr = int(fn(wintypes.HWND(hwnd_val), _DWMWA_CLOAKED, ctypes.byref(cloaked), ctypes.sizeof(cloaked)))
        return hr == 0 and int(cloaked.value) != 0
    except Exception:
        return False


def _has_monitor_query_apis(user32: Any) -> bool:
    """Return True if user32 exposes rect and monitor query functions."""
    return all(hasattr(user32, name) for name in ("GetWindowRect", "MonitorFromWindow", "GetMonitorInfoW"))


def _rect_covers_monitor(rect: wintypes.RECT, rc_mon: wintypes.RECT) -> bool:
    """Return True when non-empty rect covers non-empty monitor bounds."""
    if rect.right <= rect.left or rect.bottom <= rect.top:
        return False
    if rc_mon.right <= rc_mon.left or rc_mon.bottom <= rc_mon.top:
        return False
    return rect.left <= rc_mon.left and rect.top <= rc_mon.top and rect.right >= rc_mon.right and rect.bottom >= rc_mon.bottom


def _is_hwnd_fullscreen_on_monitor(user32: Any, hwnd: int) -> bool:
    """Return True when hwnd covers its nearest monitor rectangle completely."""
    hwnd_val = _coerce_hwnd(hwnd)
    if not hwnd_val or not _has_monitor_query_apis(user32):
        return False
    try:
        rect = wintypes.RECT()
        if not user32.GetWindowRect(wintypes.HWND(hwnd_val), ctypes.byref(rect)):
            return False
        hmon_val = _coerce_hwnd(user32.MonitorFromWindow(wintypes.HWND(hwnd_val), _MONITOR_DEFAULTTONEAREST))
        if not hmon_val:
            return False
        mi = _MONITORINFO(cbSize=ctypes.sizeof(_MONITORINFO))
        if not user32.GetMonitorInfoW(wintypes.HMONITOR(hmon_val), ctypes.byref(mi)):
            return False
        return _rect_covers_monitor(rect, mi.rcMonitor)
    except Exception:
        return False


def _has_nonzero_rect(user32: Any, hwnd: int) -> bool:
    """Return True when hwnd rect is positive-area or GetWindowRect is unavailable."""
    if not hasattr(user32, "GetWindowRect"):
        return True
    rect = wintypes.RECT()
    if not user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(rect)):
        return False
    return rect.right > rect.left and rect.bottom > rect.top


def _is_tool_only_window(user32: Any, hwnd: int) -> bool:
    """Return True when window has WS_EX_TOOLWINDOW without WS_EX_APPWINDOW."""
    ex_style = _read_window_long(user32, hwnd, _GWL_EXSTYLE)
    return bool((ex_style & _WS_EX_TOOLWINDOW) and not (ex_style & _WS_EX_APPWINDOW))


def _is_eligible_handoff_window(user32: Any, hwnd: int, excluded: set[int]) -> bool:
    """Return True if hwnd is a visible, non-cloaked, non-shell user window."""
    if hwnd <= 0 or hwnd in excluded:
        return False
    if hasattr(user32, "IsWindowVisible") and not user32.IsWindowVisible(wintypes.HWND(hwnd)):
        return False
    if hasattr(user32, "IsIconic") and user32.IsIconic(wintypes.HWND(hwnd)):
        return False
    if _is_hwnd_cloaked(hwnd) or not _has_nonzero_rect(user32, hwnd):
        return False
    if _is_tool_only_window(user32, hwnd):
        return False
    return _read_window_class(user32, hwnd) not in _SHELL_WINDOW_CLASSES


def find_safe_foreground_handoff_with_user32(
    user32: Any,
    excluded_hwnds: Iterable[int] = (),
) -> int:
    """Walk Z-order from top to locate a safe non-shell foreground handoff HWND, else 0."""
    if user32 is None:
        return 0
    excluded = {_coerce_hwnd(item) for item in excluded_hwnds if _coerce_hwnd(item) > 0}
    if not (hasattr(user32, "GetTopWindow") and hasattr(user32, "GetWindow")):
        return 0
    curr = _coerce_hwnd(user32.GetTopWindow(wintypes.HWND(0)))
    seen: set[int] = set()
    steps = 0
    while curr > 0 and curr not in seen and steps < _MAX_Z_ORDER_WALK:
        seen.add(curr)
        steps += 1
        if _is_eligible_handoff_window(user32, curr, excluded):
            return 0 if _is_hwnd_fullscreen_on_monitor(user32, curr) else curr
        curr = _coerce_hwnd(user32.GetWindow(wintypes.HWND(curr), _GW_HWNDNEXT))
    return 0


def _handoff_foreground_if_owned(user32: Any, excluded: set[int]) -> None:
    """Transfer foreground focus if currently held by any excluded app window."""
    if not hasattr(user32, "GetForegroundWindow"):
        return
    fg_hwnd = _coerce_hwnd(user32.GetForegroundWindow())
    if fg_hwnd <= 0 or fg_hwnd not in excluded:
        return
    target = find_safe_foreground_handoff_with_user32(user32, excluded_hwnds=tuple(excluded))
    if target > 0 and target not in excluded and hasattr(user32, "SetForegroundWindow"):
        user32.SetForegroundWindow(wintypes.HWND(target))


def _strip_frameless_appwindow_style(user32: Any, hwnd: int) -> bool:
    """Strip WS_EX_APPWINDOW only when WS_CAPTION is absent; return True if modified."""
    style = _read_window_long(user32, hwnd, _GWL_STYLE)
    ex_style = _read_window_long(user32, hwnd, _GWL_EXSTYLE)
    if (ex_style & _WS_EX_APPWINDOW) and not (style & _WS_CAPTION):
        _write_window_long(user32, hwnd, _GWL_EXSTYLE, ex_style & ~_WS_EX_APPWINDOW)
        return True
    return False


def _apply_sync_window_pos(user32: Any, hwnd: int, clear_topmost: bool) -> None:
    """Apply synchronous SetWindowPos frame-change flags (optionally clearing HWND_TOPMOST)."""
    if not hasattr(user32, "SetWindowPos"):
        return
    flags = _SWP_NOSIZE | _SWP_NOMOVE | _SWP_NOACTIVATE | _SWP_FRAMECHANGED
    insert_after = wintypes.HWND(_HWND_NOTOPMOST) if clear_topmost else wintypes.HWND(0)
    if not clear_topmost:
        flags |= _SWP_NOZORDER
    user32.SetWindowPos(wintypes.HWND(hwnd), insert_after, 0, 0, 0, 0, flags)


def prepare_hwnd_for_tray_hide_with_user32(
    user32: Any,
    hwnd: int,
    excluded_hwnds: Iterable[int] = (),
    clear_topmost: bool = False,
) -> bool:
    """Safely hand off foreground and strip frameless WS_EX_APPWINDOW synchronously."""
    hwnd_val = _coerce_hwnd(hwnd)
    if not hwnd_val or user32 is None:
        return False
    try:
        excluded = {_coerce_hwnd(item) for item in excluded_hwnds if _coerce_hwnd(item) > 0}
        excluded.add(hwnd_val)
        _handoff_foreground_if_owned(user32, excluded)
        changed_style = _strip_frameless_appwindow_style(user32, hwnd_val)
        if changed_style or clear_topmost:
            _apply_sync_window_pos(user32, hwnd_val, clear_topmost)
        return True
    except Exception:
        return False


__all__ = [
    "_MONITORINFO",
    "_is_hwnd_cloaked",
    "_is_hwnd_fullscreen_on_monitor",
    "find_safe_foreground_handoff_with_user32",
    "prepare_hwnd_for_tray_hide_with_user32",
]
