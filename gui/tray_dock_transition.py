# -*- coding: utf-8 -*-
"""
gui.tray_dock_transition: Clean direct tray-dock withdraw, history recording, and notification.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import sys
from typing import Any

from gui.history_bridge import record_tray_dock_history

_DEFAULT_RECORD_HISTORY = record_tray_dock_history


def _safe_ignore(fn: Any, *args: Any, **kwargs: Any) -> Any:
    try:
        return fn(*args, **kwargs)
    except Exception:
        return None


def _tl_attr(name: str, fallback: Any) -> Any:
    tl = sys.modules.get("gui.tray_lifecycle")
    return getattr(tl, name, fallback) if tl is not None else fallback


def _log_and_record(app: Any, log_text: str) -> None:
    term = getattr(app, "terminal", None)
    if term is not None and hasattr(term, "append_log"):
        _safe_ignore(term.append_log, log_text, "info")
    rec_fn = record_tray_dock_history if record_tray_dock_history is not _DEFAULT_RECORD_HISTORY else _tl_attr("record_tray_dock_history", record_tray_dock_history)
    _safe_ignore(rec_fn, app, True)


def _notify_dock(app: Any, silent: bool, message: str) -> None:
    notify_fn = _tl_attr("_notify_tray_dock", None)
    if callable(notify_fn):
        notify_fn(app, silent, message)


def execute_tray_dock_transition(app: Any, silent: bool, message: str, log_text: str) -> bool:
    """Withdraw main window cleanly to system tray and fire optional balloon notification."""
    _safe_ignore(app.withdraw)
    _log_and_record(app, log_text)
    _notify_dock(app, silent, message)
    return True


__all__ = ["execute_tray_dock_transition"]
