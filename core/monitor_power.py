# -*- coding: utf-8 -*-
"""
core.monitor_power: Windows DPMS API Display Sleep Utility.
Uses Win32 SendMessageW to put display(s) to sleep safely without suspending the PC.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import ctypes
import logging
from typing import Any

logger = logging.getLogger("SmartShutdown")

HWND_BROADCAST = 0xFFFF
WM_SYSCOMMAND = 0x0112
SC_MONITORPOWER = 0xF170
MONITOR_OFF = 2


def _dispatch_win32gui_dpms() -> bool:
    """Put all connected monitors to sleep using win32gui fallback."""
    import win32gui
    try:
        import win32con
    except ImportError:
        win32con = None
    win32gui.SendMessage(
        getattr(win32con, "HWND_BROADCAST", HWND_BROADCAST),
        getattr(win32con, "WM_SYSCOMMAND", WM_SYSCOMMAND),
        getattr(win32con, "SC_MONITORPOWER", SC_MONITORPOWER),
        MONITOR_OFF,
    )
    logger.info("[DPMS] Monitor power off command dispatched successfully via win32gui fallback.")
    return True


def toggle_monitor_power_off(**opts: Any) -> bool:
    """Put all connected monitors to sleep via Windows DPMS API."""
    ok, method = False, "error"
    try:
        ctypes.windll.user32.SendMessageW(HWND_BROADCAST, WM_SYSCOMMAND, SC_MONITORPOWER, MONITOR_OFF)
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
