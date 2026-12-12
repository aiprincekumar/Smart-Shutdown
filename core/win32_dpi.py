# -*- coding: utf-8 -*-
"""core.win32_dpi: Pure zero-Tk 64-bit Win32 DPI awareness and query helpers."""

import ctypes
from ctypes import wintypes
import sys
from typing import Any, Optional

from core.app_closer import is_running_under_test

_DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = ctypes.c_void_p(-4)
_PROCESS_PER_MONITOR_DPI_AWARE = 2
_E_ACCESSDENIED_HRESULT = 0x80070005
_DPI_INITIALIZED = False


def _try_per_monitor_v2(user32: Any) -> bool:
    """Attempt Win10 1703+ SetProcessDpiAwarenessContext(-4)."""
    if user32 is None or not hasattr(user32, "SetProcessDpiAwarenessContext"):
        return False
    fn = user32.SetProcessDpiAwarenessContext
    fn.argtypes = [ctypes.c_void_p]
    fn.restype = wintypes.BOOL
    return bool(fn(_DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2))


def _try_per_monitor_shcore(shcore: Any) -> bool:
    """Attempt Win8.1+ shcore.SetProcessDpiAwareness(2)."""
    if shcore is None or not hasattr(shcore, "SetProcessDpiAwareness"):
        return False
    fn = shcore.SetProcessDpiAwareness
    fn.argtypes = [ctypes.c_int]
    fn.restype = ctypes.c_long
    hr = int(fn(_PROCESS_PER_MONITOR_DPI_AWARE))
    return (hr & 0xFFFFFFFF) in (0, _E_ACCESSDENIED_HRESULT)


def _try_system_dpi(user32: Any) -> bool:
    """Attempt legacy SetProcessDPIAware()."""
    if user32 is None or not hasattr(user32, "SetProcessDPIAware"):
        return False
    fn = user32.SetProcessDPIAware
    fn.argtypes = []
    fn.restype = wintypes.BOOL
    return bool(fn())


def enable_dpi_awareness(force: bool = False) -> str:
    """Enable Per-Monitor V2 DPI awareness with Win8.1/Vista/test guards."""
    global _DPI_INITIALIZED
    if not force and is_running_under_test():
        return "test_skipped"
    if sys.platform != "win32":
        return "non_win32"
    if _DPI_INITIALIZED and not force:
        return "already_initialized"
    try:
        windll: Optional[Any] = getattr(ctypes, "windll", None)
        user32 = getattr(windll, "user32", None) if windll is not None else None
        shcore = getattr(windll, "shcore", None) if windll is not None else None
        if _try_per_monitor_v2(user32):
            _DPI_INITIALIZED = True
            return "per_monitor_v2"
        if _try_per_monitor_shcore(shcore):
            _DPI_INITIALIZED = True
            return "per_monitor"
        if _try_system_dpi(user32):
            _DPI_INITIALIZED = True
            return "system"
    except Exception:
        return "unavailable"
    return "unavailable"


def get_window_dpi(hwnd: int) -> int:
    """Query Win32 DPI for hwnd (fallback GetDpiForSystem, default 96)."""
    if sys.platform != "win32":
        return 96
    try:
        hwnd_val = int(hwnd)
    except Exception:
        hwnd_val = 0
    try:
        windll = getattr(ctypes, "windll", None)
        user32 = getattr(windll, "user32", None) if windll is not None else None
        if user32 is None:
            return 96
        if hwnd_val > 0 and hasattr(user32, "GetDpiForWindow"):
            fn = user32.GetDpiForWindow
            fn.argtypes = [wintypes.HWND]
            fn.restype = wintypes.UINT
            dpi = int(fn(wintypes.HWND(hwnd_val)) or 0)
            if dpi > 0:
                return dpi
        if hasattr(user32, "GetDpiForSystem"):
            fn_sys = user32.GetDpiForSystem
            fn_sys.argtypes = []
            fn_sys.restype = wintypes.UINT
            dpi = int(fn_sys() or 0)
            if dpi > 0:
                return dpi
    except Exception:
        return 96
    return 96


def get_dpi_scale_factor(hwnd: int = 0) -> float:
    """Return DPI scale factor (>= 1.0), returning 1.0 under automated tests."""
    if is_running_under_test():
        return 1.0
    return round(max(1.0, get_window_dpi(hwnd) / 96.0), 3)


def is_dpi_awareness_active() -> bool:
    """Return True when live Win32 DPI awareness was initialized outside tests."""
    return bool((not is_running_under_test()) and sys.platform == "win32" and _DPI_INITIALIZED)


__all__ = [
    "enable_dpi_awareness",
    "get_window_dpi",
    "get_dpi_scale_factor",
    "is_dpi_awareness_active",
]
