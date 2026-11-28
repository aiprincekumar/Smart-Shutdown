# -*- coding: utf-8 -*-
"""Pytest configuration preventing Windows Tcl handle collisions under FDCapture."""

import gc
import sys
from typing import Any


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
