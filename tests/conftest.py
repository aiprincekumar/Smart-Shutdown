# -*- coding: utf-8 -*-
"""Pytest configuration preventing Windows Tcl handle collisions under FDCapture."""

import ctypes
import gc
import os
import sys
from typing import Any

import pytest


def pytest_configure(config: Any) -> None:
    """Switch Windows fd capture to sys capture before Tk interpreters start.

    Pytest's FDCapture cycles OS handles for fds 1 and 2 via os.dup2 around
    every test phase, closing prior TemporaryFile handles while tcl86t.dll
    retains them in its thread-local stdio WinFile list. When Windows recycles
    a closed handle ID for CreateFileW on Tcl/Tk library scripts, Tk init fails
    with TclError. Using sys capture avoids fd dup2 churn cleanly.
    """
    if sys.platform != "win32":
        return
    capman = config.pluginmanager.get_plugin("capturemanager")
    if capman is None or getattr(capman, "_method", None) != "fd":
        return
    global_cap = getattr(capman, "_global_capturing", None)
    was_started = bool(global_cap is not None and global_cap.is_started())
    capman.stop_global_capturing()
    capman._method = "sys"
    if hasattr(config.option, "capture"):
        config.option.capture = "sys"
    capman.start_global_capturing()
    if not was_started:
        capman.suspend_global_capture()


def pytest_runtest_teardown(item: Any, nextitem: Any) -> None:
    """Collect cyclic Tkinter widget references on the main thread after each test."""
    del item, nextitem
    gc.collect()


@pytest.fixture(autouse=True)
def _guard_real_dpms_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    """Block unmocked SC_MONITORPOWER (0xF170) Win32 calls during routine pytest runs."""
    if sys.platform != "win32" or os.environ.get("SMART_SHUTDOWN_LIVE_DPMS") == "1":
        return
    user32 = getattr(ctypes, "windll", None)
    user32 = getattr(user32, "user32", None) if user32 is not None else None
    if user32 is not None:
        for fn_name in ("SendMessageTimeoutW", "SendMessageW"):
            orig = getattr(user32, fn_name, None)
            if orig is None or hasattr(orig, "assert_called"):
                continue

            def _guarded(*args: Any, _orig: Any = orig, **kwargs: Any) -> int:
                if len(args) >= 3 and args[1] == 0x0112 and args[2] == 0xF170:
                    return 1
                return _orig(*args, **kwargs)

            monkeypatch.setattr(user32, fn_name, _guarded, raising=False)
    win32gui = sys.modules.get("win32gui")
    if win32gui is not None:
        for fn_name in ("SendMessageTimeout", "SendMessage"):
            orig = getattr(win32gui, fn_name, None)
            if orig is None or hasattr(orig, "assert_called"):
                continue

            def _guarded_w32(*args: Any, _orig: Any = orig, **kwargs: Any) -> int:
                if len(args) >= 3 and args[1] == 0x0112 and args[2] == 0xF170:
                    return 1
                return _orig(*args, **kwargs)

            monkeypatch.setattr(win32gui, fn_name, _guarded_w32, raising=False)
