# -*- coding: utf-8 -*-
"""Unmocked live subprocess Tk + Win32 smoke tests for frameless titlebar click/drag."""

import os
from pathlib import Path
import subprocess
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent

_LIVE_PREAMBLE = """
import logging, time, tkinter as tk
from unittest.mock import patch
from core.app_closer import is_running_under_test
from core.config import SettingsConfig
from core.coordinator import SentinelCoordinator
from core.history import HistoryStore
from core.win32_window import begin_native_drag, get_cursor_pos, get_window_rect, move_hwnd_pos, resolve_top_level_hwnd
from gui.unified_app import UnifiedSentinelApp
from gui.window_chrome_bridge import _on_titlebar_drag_end, _on_titlebar_drag_motion, _on_titlebar_drag_start

assert not is_running_under_test(), "Child smoke process must run with is_running_under_test() == False"

def _make_live_app(launch_mode="window", tray_icon=None):
    log = logging.getLogger("LiveTitlebarSmoke")
    log.handlers = [logging.NullHandler()]
    log.propagate = False
    store = HistoryStore(db_path=":memory:", logger=log)
    cfg = SettingsConfig(show_native_titlebar=False, minimize_to_tray=True, silent_startup=True)
    coord = SentinelCoordinator(config=cfg, dry_run=True, history_store=store, logger=log)
    with patch("gui.unified_app.create_system_tray_icon", return_value=tray_icon):
        app = UnifiedSentinelApp(
            coordinator=coord, config=cfg, dry_run=True, auto_start=False,
            startup_launch_mode=launch_mode, logger=log,
        )
    return app

def _attach_tick_counter(app):
    ticks = [0]
    orig = app._process_events
    def _counted():
        ticks[0] += 1
        orig()
    app._process_events = _counted
    app.after(20, app._process_events)
    return ticks

def _click_widget(app, w):
    w.update_idletasks()
    cx, cy = max(2, min(w.winfo_width() - 3, 6)), max(2, min(w.winfo_height() - 3, 6))
    rx, ry = w.winfo_rootx() + cx, w.winfo_rooty() + cy
    w.event_generate("<ButtonPress-1>", x=cx, y=cy, rootx=rx, rooty=ry)
    app.update()
    time.sleep(0.03)
    w.update_idletasks()
    w.event_generate("<ButtonRelease-1>", x=cx, y=cy, rootx=rx, rooty=ry)
    app.update()

def _drag_widget(app, w, dx, dy):
    w.update_idletasks()
    cx, cy = max(2, min(w.winfo_width() - 3, 6)), max(2, min(w.winfo_height() - 3, 6))
    rx, ry = w.winfo_rootx() + cx, w.winfo_rooty() + cy
    w.event_generate("<ButtonPress-1>", x=cx, y=cy, rootx=rx, rooty=ry)
    app.update()
    w.event_generate("<B1-Motion>", x=cx + dx, y=cy + dy, rootx=rx + dx, rooty=ry + dy)
    app.update()
    w.event_generate("<ButtonRelease-1>", x=cx + dx, y=cy + dy, rootx=rx + dx, rooty=ry + dy)
    app.update()
"""

_COLD_START_CLICKS_BODY = """
app = _make_live_app("window", tray_icon=None)
try:
    app.attributes("-alpha", 0.0)
    app.geometry("780x520+140+120")
    app.update()
    ticks = _attach_tick_counter(app)
    tb = app.title_bar
    x0, y0, w0, h0 = app.winfo_x(), app.winfo_y(), app.winfo_width(), app.winfo_height()
    for w in (tb, tb.left_cluster, tb.right_cluster, tb.lbl_branding, tb.pill_ai, tb.pill_sentinel):
        _click_widget(app, w)
        assert app.winfo_exists() == 1
        assert app.wm_state() == "normal"
        assert (app.winfo_x(), app.winfo_y(), app.winfo_width(), app.winfo_height()) == (x0, y0, w0, h0)
    assert ticks[0] > 0
finally:
    app._shutdown_and_exit()
"""

_DRAG_AND_BUTTONS_BODY = """
app = _make_live_app("window", tray_icon=None)
try:
    app.attributes("-alpha", 0.0)
    app.geometry("780x520+140+120")
    app.update()
    ticks = _attach_tick_counter(app)
    tb = app.title_bar
    hwnd = resolve_top_level_hwnd(app.winfo_id())
    assert hwnd > 0
    for w, dx, dy in ((tb.left_cluster, 42, 26), (tb.right_cluster, -18, 14)):
        bx, by = app.winfo_x(), app.winfo_y()
        _drag_widget(app, w, dx, dy)
        assert get_window_rect(hwnd)[:2] == (bx + dx, by + dy)
        assert (app.winfo_x(), app.winfo_y()) == (bx + dx, by + dy)

    bx, by = app.winfo_x(), app.winfo_y()
    assert move_hwnd_pos(hwnd, bx + 25, by + 15) is True
    app.update()
    assert get_window_rect(hwnd)[:2] == (bx + 25, by + 15)

    ev0 = tk.Event()
    ev0.widget, ev0.x_root, ev0.y_root, ev0.time, ev0.send_event = tb.left_cluster, bx + 40, by + 20, 0, False
    ev1 = tk.Event()
    ev1.widget, ev1.x_root, ev1.y_root, ev1.time, ev1.send_event = tb.left_cluster, bx + 55, by + 30, 0, False
    _on_titlebar_drag_start(app, ev0)
    assert app._drag_state["hwnd"] == hwnd
    assert app._drag_state["use_win32_coords"] is (get_cursor_pos() is not None)
    _on_titlebar_drag_motion(app, ev1)
    app.update()
    _on_titlebar_drag_end(app, ev1)
    assert get_window_rect(hwnd)[:2] == (bx + 40, by + 25)

    prev_mode = tb.current_mode
    tb.btn_mode.invoke()
    assert tb.current_mode != prev_mode
    tb.btn_max.invoke()
    app.update()
    assert app._is_maximized is True
    tb.btn_max.invoke()
    app.update()
    assert app._is_maximized is False
    tb.btn_min.invoke()
    app.update()
    assert app.wm_state() == "iconic"
    assert ticks[0] > 0
finally:
    app._shutdown_and_exit()
"""

_TRAY_RESTORE_BODY = """
class _DummyTray:
    is_running = True
    def run_detached(self): return True
    def stop(self): return None
    def notify(self, *_a, **_kw): return True

app = _make_live_app("tray", tray_icon=_DummyTray())
try:
    app.update_idletasks()
    assert app.wm_state() == "withdrawn"
    app.restore_master_window()
    app.attributes("-alpha", 0.0)
    app.geometry("780x520+130+110")
    app.update()
    ticks = _attach_tick_counter(app)
    assert app.wm_state() == "normal"
    assert bool(app.overrideredirect()) is True
    tb = app.title_bar
    hwnd = resolve_top_level_hwnd(app.winfo_id())
    _click_widget(app, tb)
    bx, by = app.winfo_x(), app.winfo_y()
    _drag_widget(app, tb.left_cluster, 30, 20)
    assert get_window_rect(hwnd)[:2] == (bx + 30, by + 20)
    before_mode = tb.current_mode
    tb.btn_mode.invoke()
    assert tb.current_mode != before_mode
    assert ticks[0] > 0
finally:
    app._shutdown_and_exit()
"""

_DIRECT_NATIVE_SAFETY_BODY = """
root = tk.Tk()
root.overrideredirect(True)
root.attributes("-alpha", 0.0)
root.geometry("300x120+150+150")
root.update()
ticks = [0]
def _tick():
    ticks[0] += 1
    if root.winfo_exists():
        root.after(20, _tick)
root.after(20, _tick)
try:
    hwnd = resolve_top_level_hwnd(root.winfo_id())
    rect = get_window_rect(hwnd)
    assert hwnd > 0 and rect is not None
    assert begin_native_drag(hwnd, rect[0] + 40, rect[1] + 15) is True
    deadline = time.monotonic() + 0.2
    while time.monotonic() < deadline:
        root.update()
        time.sleep(0.01)
    assert ticks[0] > 0
    assert root.winfo_exists() == 1
finally:
    root.destroy()
"""


def _snapshot_tree_mtimes(rel_dir: str) -> dict[str, int]:
    """Capture file mtime_ns snapshot under a repository subdirectory if present."""
    base = REPO_ROOT / rel_dir
    if not base.exists():
        return {}
    return {str(p): p.stat().st_mtime_ns for p in base.rglob("*") if p.is_file()}


def _build_clean_env() -> dict[str, str]:
    """Return environment without pytest/test-mode markers so live production paths execute."""
    env = os.environ.copy()
    env.pop("PYTEST_CURRENT_TEST", None)
    env.pop("ANTIGRAVITY_TEST_MODE", None)
    env["PYTHONUTF8"] = "1"
    return env


class TestTitlebarLiveSmoke(unittest.TestCase):
    """Execute unmocked live-process Tk + Win32 titlebar click and drag smoke checks."""

    def _run_live_child(self, body: str) -> None:
        data_before = _snapshot_tree_mtimes("data")
        logs_before = _snapshot_tree_mtimes("logs")
        proc = subprocess.run(
            [sys.executable, "-X", "faulthandler", "-c", _LIVE_PREAMBLE + body],
            cwd=str(REPO_ROOT),
            env=_build_clean_env(),
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"Live smoke child failed rc={proc.returncode}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        self.assertEqual(_snapshot_tree_mtimes("data"), data_before)
        self.assertEqual(_snapshot_tree_mtimes("logs"), logs_before)

    def test_live_cold_start_titlebar_clicks_across_all_widgets(self) -> None:
        self._run_live_child(_COLD_START_CLICKS_BODY)

    def test_live_win32_drag_movement_buttons_and_timers(self) -> None:
        self._run_live_child(_DRAG_AND_BUTTONS_BODY)

    def test_live_tray_restore_then_titlebar_click_and_drag(self) -> None:
        self._run_live_child(_TRAY_RESTORE_BODY)

    def test_live_direct_begin_native_drag_postmessage_safety_net(self) -> None:
        self._run_live_child(_DIRECT_NATIVE_SAFETY_BODY)


if __name__ == "__main__":
    unittest.main()
