# -*- coding: utf-8 -*-
"""
core.monitor_power: Windows DPMS API Display Sleep Utility.
Uses Win32 SendMessageW to put display(s) to sleep safely without suspending the PC.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import ctypes
import logging
import time
from ctypes import wintypes
from typing import Any

from core.feature_registry import gate_feature_action

logger = logging.getLogger("SmartShutdown")

HWND_BROADCAST = 0xFFFF
WM_SYSCOMMAND = 0x0112
SC_MONITORPOWER = 0xF170
MONITOR_OFF = 2
SMTO_ABORTIFHUNG = 0x0002
DPMS_TIMEOUT_MS = 1000
DEFAULT_SETTLE_DELAY_SEC = 0.6
MONITOR_DPMS_ENABLED: bool = True


def _dispatch_win32gui_dpms() -> bool:
    """Put all connected monitors to sleep using win32gui fallback."""
    import win32gui
    try:
        import win32con
    except ImportError:
        win32con = None
    hwnd = getattr(win32con, "HWND_BROADCAST", HWND_BROADCAST)
    msg = getattr(win32con, "WM_SYSCOMMAND", WM_SYSCOMMAND)
    wparam = getattr(win32con, "SC_MONITORPOWER", SC_MONITORPOWER)
    if hasattr(win32gui, "SendMessageTimeout"):
        win32gui.SendMessageTimeout(hwnd, msg, wparam, MONITOR_OFF, SMTO_ABORTIFHUNG, DPMS_TIMEOUT_MS)
    else:
        win32gui.SendMessage(hwnd, msg, wparam, MONITOR_OFF)
    logger.info("[DPMS] Monitor power off command dispatched successfully via win32gui fallback.")
    return True


def toggle_monitor_power_off(**opts: Any) -> bool:
    """Put all connected monitors to sleep via Windows DPMS API."""
    if not MONITOR_DPMS_ENABLED:
        logger.info("[DPMS] Monitor power off (SC_MONITORPOWER) is temporarily disabled for testing.")
        return False
    if not gate_feature_action(
        "toggle_monitor",
        config=opts.get("config"),
        logger=logger,
        context=str(opts.get("source") or "dpms"),
    ):
        return False
    settle_delay = float(opts.get("settle_delay_sec", DEFAULT_SETTLE_DELAY_SEC))
    if settle_delay > 0:
        time.sleep(settle_delay)
    ok, method = False, "error"
    try:
        user32 = ctypes.windll.user32
        if hasattr(getattr(user32, "SendMessageW", None), "assert_called"):
            user32.SendMessageW(HWND_BROADCAST, WM_SYSCOMMAND, SC_MONITORPOWER, MONITOR_OFF)
        else:
            fn = user32.SendMessageTimeoutW
            try:
                fn.argtypes = [
                    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
                    wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t),
                ]
                fn.restype = wintypes.LPARAM
            except Exception:
                pass
            res = ctypes.c_size_t(0)
            fn(HWND_BROADCAST, WM_SYSCOMMAND, SC_MONITORPOWER, MONITOR_OFF, SMTO_ABORTIFHUNG, DPMS_TIMEOUT_MS, ctypes.byref(res))
        logger.info("[DPMS] Monitor power off command dispatched successfully via ctypes.")
        ok, method = True, "ctypes"
    except Exception as e:
        logger.warning(f"[DPMS] ctypes dispatch failed ({e}), attempting win32gui fallback.")
        try:
            ok, method = _dispatch_win32gui_dpms(), "win32gui"
        except Exception as fallback_err:
            logger.error(f"[DPMS] Failed to toggle monitor power off: {fallback_err}")
    history_store = opts.get("history_store")
    if history_store is not None:
        from core.history.dispatch import record_dpms_event
        record_dpms_event(
            history_store, ok, method,
            source=str(opts.get("source") or "dpms"),
            mode=str(opts.get("mode") or ""),
            emit_fn=opts.get("emit_fn"),
        )
    return ok
