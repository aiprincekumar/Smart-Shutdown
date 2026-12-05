# -*- coding: utf-8 -*-
"""
core.win32_window: Win32 window Z-order and topmost management utilities.
Department 06 Backend & Systems Engineering / Department 02 Architecture Compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import ctypes
from ctypes import wintypes

_USER32_CONFIGURED = False


def _configure_user32_window_apis(user32: object) -> None:
    """Configure 64-bit safe argtypes/restype on user32 window APIs."""
    global _USER32_CONFIGURED
    if _USER32_CONFIGURED:
        return
    long_ptr = ctypes.c_ssize_t
    if hasattr(user32, "SetWindowPos"):
        user32.SetWindowPos.argtypes = [
            wintypes.HWND,
            wintypes.HWND,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_uint,
        ]
        user32.SetWindowPos.restype = wintypes.BOOL
    if hasattr(user32, "GetWindowLongPtrW"):
        user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.GetWindowLongPtrW.restype = long_ptr
    if hasattr(user32, "SetWindowLongPtrW"):
        user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, long_ptr]
        user32.SetWindowLongPtrW.restype = long_ptr
    _USER32_CONFIGURED = True


def make_hwnd_topmost(hwnd: int) -> bool:
    """Set HWND_TOPMOST flag on window handle to stay above exclusive fullscreen video."""
    try:
        hwnd_val = int(hwnd)
        if hwnd_val <= 0:
            return False
        user32 = ctypes.windll.user32
        _configure_user32_window_apis(user32)
        hwnd_topmost = wintypes.HWND(-1)
        swp_nomove = 0x0002
        swp_nosize = 0x0001
        swp_showwindow = 0x0040
        flags = swp_nomove | swp_nosize | swp_showwindow
        res = user32.SetWindowPos(wintypes.HWND(hwnd_val), hwnd_topmost, 0, 0, 0, 0, flags)
        return bool(res)
    except Exception:
        return False


__all__ = ["make_hwnd_topmost"]
