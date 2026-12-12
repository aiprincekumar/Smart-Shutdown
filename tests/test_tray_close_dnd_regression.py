# -*- coding: utf-8 -*-
"""
tests.test_tray_close_dnd_regression: Hermetic Win32/Tk regression tests for
close-to-tray Focus Assist safety, Z-order handoff, and fullscreen TimerOnly hide.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import ExitStack
import ctypes
from ctypes import wintypes
import os
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

os.environ.setdefault("ANTIGRAVITY_TEST_MODE", "1")

from core.config import SettingsConfig
from core.coordinator import SentinelCoordinator
from core.history import HistoryStore
import core.win32_window as win32_window
from gui.tray_lifecycle import apply_startup_tray_dock, dock_app_to_tray, restore_master_window_from_tray
from gui.unified_app import UnifiedSentinelApp
from gui.window_chrome_bridge import toggle_maximize_restore

_GWL_STYLE, _GWL_EXSTYLE = -16, -20
_WS_CAPTION, _WS_EX_APPWINDOW, _WS_EX_TOOLWINDOW = 0x00C00000, 0x00040000, 0x00000080
_SWP_SYNC_FLAGS = 0x0001 | 0x0002 | 0x0010 | 0x0020
_SWP_NOZORDER = 0x0004


def _h(val) -> int:
    """Unwrap ctypes HWND/HMONITOR/c_void_p or int into Python int."""
    raw = getattr(val, "value", val)
    return int(raw) if raw is not None else 0


def _rect_cb(specs: dict[int, dict]):
    """Build GetWindowRect mock callback."""
    def _fn(hwnd, ptr):
        l, t, r, b = specs.get(_h(hwnd), {}).get("rect", (0, 0, 0, 0))
        ptr._obj.left, ptr._obj.top, ptr._obj.right, ptr._obj.bottom = l, t, r, b
        return 1 if _h(hwnd) in specs else 0
    return _fn


def _mon_cb(specs: dict[int, dict]):
    """Build GetMonitorInfoW mock callback."""
    def _fn(hmon, ptr):
        l, t, r, b = specs.get(_h(hmon), {}).get("mon_rect", (0, 0, 1920, 1080))
        ptr._obj.rcMonitor.left, ptr._obj.rcMonitor.top, ptr._obj.rcMonitor.right, ptr._obj.rcMonitor.bottom = l, t, r, b
        return 1
    return _fn


def _cls_cb(specs: dict[int, dict]):
    """Build GetClassNameW mock callback."""
    def _fn(hwnd, buf, _n):
        c = specs.get(_h(hwnd), {}).get("cls", ""); buf.value = c
        return len(c)
    return _fn


def _make_fake_win32(z_order: list[int], specs: dict[int, dict], fg_hwnd: int = 0, tray_hwnd: int = 9000):
    """Build deterministic fake user32 + dwmapi Win32 libraries for Z-order tests."""
    nxt = {z_order[i]: (z_order[i + 1] if i + 1 < len(z_order) else 0) for i in range(len(z_order))}
    set_calls: list[tuple[int, int, int]] = []
    u32 = SimpleNamespace(
        GetForegroundWindow=MagicMock(return_value=fg_hwnd),
        SetForegroundWindow=MagicMock(return_value=1),
        GetTopWindow=MagicMock(return_value=z_order[0] if z_order else 0),
        GetWindow=MagicMock(side_effect=lambda h, cmd: nxt.get(_h(h), 0) if cmd == 2 else 0),
        IsWindowVisible=MagicMock(side_effect=lambda h: int(specs.get(_h(h), {}).get("visible", True))),
        IsIconic=MagicMock(side_effect=lambda h: int(specs.get(_h(h), {}).get("iconic", False))),
        GetClassNameW=MagicMock(side_effect=_cls_cb(specs)),
        FindWindowW=MagicMock(side_effect=lambda c, _t: tray_hwnd if c == "Shell_TrayWnd" else 0),
        GetWindowRect=MagicMock(side_effect=_rect_cb(specs)),
        MonitorFromWindow=MagicMock(side_effect=lambda h, _f: _h(h) if _h(h) in specs else 1),
        GetMonitorInfoW=MagicMock(side_effect=_mon_cb(specs)),
        GetWindowLongPtrW=MagicMock(side_effect=lambda h, i: specs.get(_h(h), {}).get("style", 0x960A0008) if i == _GWL_STYLE else specs.get(_h(h), {}).get("ex_style", 0)),
        SetWindowLongPtrW=MagicMock(side_effect=lambda h, i, v: set_calls.append((_h(h), int(i), int(v))) or 0),
        SetWindowPos=MagicMock(return_value=1),
        ShowWindow=MagicMock(return_value=1),
    )
    dwm = SimpleNamespace(DwmGetWindowAttribute=MagicMock(side_effect=lambda h, a, p, _c: (setattr(p._obj, "value", int(bool(specs.get(_h(h), {}).get("cloaked")))), 0)[1] if int(a) == 14 else 1))
    return u32, dwm, set_calls


def _enter_app_patches(stack: ExitStack, tray_icon=None) -> dict:
    """Apply hermetic GUI patches isolating OS tray, telemetry, and disk config."""
    net = SimpleNamespace(bytes_recv=0, bytes_sent=0)
    sys_m = {"ram_percent": 30.0, "ram_used_gb": 4.0, "ram_total_gb": 16.0, "disk_percent": 40.0, "disk_used_gb": 100.0, "disk_total_gb": 250.0, "gpu_percent": None, "gpu_temp_c": None, "igpu_percent": None, "igpu_temp_c": None, "battery_percent": None, "battery_plugged": None, "uptime_sec": 120}
    tree = {"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}
    return {k: stack.enter_context(patch(tgt, return_value=val)) for k, tgt, val in (
        ("save_cfg", "gui.app_event_bridge.save_settings_config", True), ("sync_win", "gui.app_event_bridge.sync_windows_startup", None),
        ("startup_ro", "gui.components.settings_view.is_startup_enabled", False), ("audio", "core.audio.is_audio_stream_active", False),
        ("tree", "core.process_tree.get_process_tree_telemetry", tree), ("tree_busy", "core.process_tree.is_process_tree_busy", False),
        ("cpu", "psutil.cpu_percent", 2.0), ("net", "psutil.net_io_counters", net), ("sys_m", "core.telemetry_collector.collect_system_metrics", sys_m),
        ("tick", "core.input_hook.get_last_input_tick", 1000), ("idle_u", "core.input_hook.get_user_idle_seconds", 0.0),
        ("idle_g", "core.input_hook.get_idle_seconds", 0.0), ("tray_create", "gui.unified_app.create_system_tray_icon", tray_icon),
        ("tray_start", "gui.unified_app.start_tray_icon", tray_icon is not None),
    )}


def _make_app(stack: ExitStack, cfg: SettingsConfig | None = None, tray_icon=None):
    """Build an isolated UnifiedSentinelApp with an in-memory HistoryStore."""
    _enter_app_patches(stack, tray_icon=tray_icon)
    store = HistoryStore(db_path=None)
    config = cfg or SettingsConfig(execution_mode="Simulation", minimize_to_tray=True)
    coord = SentinelCoordinator(config=config, dry_run=True, history_store=store)
    app = UnifiedSentinelApp(coordinator=coord, config=config, dry_run=True, auto_start=False)
    app.attributes("-alpha", 0.0)
    return app, store


class TestWin32TrayHideHandoff(unittest.TestCase):
    """Verify 64-bit Win32 API bindings, safe Z-order handoff, and async hide flags."""

    def test_find_safe_handoff_skips_non_eligible_and_respects_fullscreen(self) -> None:
        specs = {
            10: {"cls": "TkTopLevel", "rect": (100, 100, 880, 620)},
            20: {"cls": "HiddenWin", "visible": False, "rect": (0, 0, 600, 400)},
            30: {"cls": "Notepad", "iconic": True, "rect": (0, 0, 600, 400)},
            40: {"cls": "ApplicationFrameWindow", "cloaked": True, "rect": (0, 0, 1200, 800)},
            50: {"cls": "ZeroArea", "rect": (50, 50, 50, 100)},
            60: {"cls": "ToolOnly", "ex_style": _WS_EX_TOOLWINDOW, "rect": (10, 10, 200, 200)},
            70: {"cls": "Progman", "rect": (0, 0, 1920, 1080)},
            80: {"cls": "WorkerW", "rect": (0, 0, 1920, 1080)},
            90: {"cls": "Shell_TrayWnd", "rect": (0, 1040, 1920, 1080)},
            100: {"cls": "Chrome_WidgetWin_1", "rect": (80, 60, 1300, 900)},
        }
        u32, dwm, _ = _make_fake_win32([10, 20, 30, 40, 50, 60, 70, 80, 90, 100], specs)
        win32_window._USER32_CONFIGURED = False
        self.addCleanup(setattr, win32_window, "_USER32_CONFIGURED", False)
        with (
            patch.object(win32_window.sys, "platform", "win32"),
            patch.object(win32_window.ctypes, "windll", SimpleNamespace(user32=u32, dwmapi=dwm)),
        ):
            self.assertEqual(win32_window.find_safe_foreground_handoff_hwnd(excluded_hwnds=(10,)), 100)
            self.assertEqual((u32.GetForegroundWindow.argtypes, u32.SetForegroundWindow.argtypes), ([], [wintypes.HWND]))
            self.assertEqual((u32.GetTopWindow.restype, u32.GetWindow.argtypes), (wintypes.HWND, [wintypes.HWND, wintypes.UINT]))
            self.assertEqual((u32.IsWindowVisible.restype, u32.IsIconic.restype), (wintypes.BOOL, wintypes.BOOL))
            self.assertEqual((u32.GetClassNameW.restype, u32.FindWindowW.restype), (ctypes.c_int, wintypes.HWND))
            self.assertEqual((u32.MonitorFromWindow.restype, u32.GetMonitorInfoW.restype), (wintypes.HMONITOR, wintypes.BOOL))
            specs[95] = {"cls": "FullscreenGame", "rect": (0, 0, 1920, 1080)}
            u32_fs, dwm_fs, _ = _make_fake_win32([10, 95, 100], specs)
            win32_window._USER32_CONFIGURED = False
            with patch.object(win32_window.ctypes, "windll", SimpleNamespace(user32=u32_fs, dwmapi=dwm_fs)):
                self.assertEqual(win32_window.find_safe_foreground_handoff_hwnd((10,)), 0)
            u32_desk, dwm_desk, _ = _make_fake_win32([10, 70, 80], specs, tray_hwnd=9000)
            win32_window._USER32_CONFIGURED = False
            with patch.object(win32_window.ctypes, "windll", SimpleNamespace(user32=u32_desk, dwmapi=dwm_desk)):
                self.assertEqual(win32_window.find_safe_foreground_handoff_hwnd((10,)), 0)

    def test_prepare_hwnd_for_tray_hide_handoff_style_and_topmost_flags(self) -> None:
        specs = {
            10: {"cls": "TkTopLevel", "style": 0x960A0008, "ex_style": _WS_EX_APPWINDOW, "rect": (10, 10, 800, 540)},
            20: {"cls": "TkNative", "style": 0x16CF0000 | _WS_CAPTION, "ex_style": _WS_EX_APPWINDOW, "rect": (10, 10, 800, 540)},
            30: {"cls": "TimerFS", "style": 0x96000008, "ex_style": 0x88, "rect": (0, 0, 1920, 1080)},
            100: {"cls": "CabinetWClass", "rect": (40, 40, 900, 700)},
        }
        u32, dwm, set_calls = _make_fake_win32([10, 20, 30, 100], specs, fg_hwnd=10)
        win32_window._USER32_CONFIGURED = False
        try:
            with patch.object(win32_window.sys, "platform", "win32"), patch.object(win32_window.ctypes, "windll", SimpleNamespace(user32=u32, dwmapi=dwm)):
                self.assertTrue(win32_window.prepare_hwnd_for_tray_hide(10, excluded_hwnds=(20, 30)))
                self.assertEqual(u32.SetForegroundWindow.call_count, 1)
                self.assertEqual(u32.SetForegroundWindow.call_args.args[0].value, 100)
                self.assertEqual(set_calls, [(10, _GWL_EXSTYLE, 0)])
                swp_args = u32.SetWindowPos.call_args.args
                self.assertEqual((swp_args[0].value, swp_args[6]), (10, _SWP_SYNC_FLAGS | _SWP_NOZORDER))
                u32.ShowWindow.assert_not_called()

                set_calls.clear(); u32.SetForegroundWindow.reset_mock(); u32.SetWindowPos.reset_mock()
                u32.GetForegroundWindow.return_value = 999
                self.assertTrue(win32_window.prepare_hwnd_for_tray_hide(20))
                u32.SetForegroundWindow.assert_not_called()
                self.assertEqual(set_calls, [])
                u32.SetWindowPos.assert_not_called()

                self.assertTrue(win32_window.prepare_hwnd_for_tray_hide(30, clear_topmost=True))
                fs_args = u32.SetWindowPos.call_args.args
                self.assertEqual((fs_args[0].value, fs_args[1].value, fs_args[6]), (30, wintypes.HWND(-2).value, _SWP_SYNC_FLAGS))
                u32.ShowWindow.assert_not_called()
        finally:
            win32_window._USER32_CONFIGURED = False


class TestTrayCloseDndRegression(unittest.TestCase):
    """Verify normal, maximized, fullscreen TimerOnly, startup, restore, and fallback paths."""

    def _assert_close_to_tray_case(self, tray, show_native: bool, maximize_win: bool) -> None:
        cfg = SettingsConfig(execution_mode="Simulation", minimize_to_tray=True, show_native_titlebar=show_native, silent_startup=False)
        with ExitStack() as stack:
            app, store = _make_app(stack, cfg=cfg, tray_icon=tray)
            try:
                if maximize_win:
                    with patch("gui.window_chrome_bridge.get_windows_work_area", return_value=(0, 0, 1280, 720)):
                        toggle_maximize_restore(app)
                events: list[str] = []
                orig_withdraw = app.withdraw
                with (
                    patch.object(app, "withdraw", side_effect=lambda: (events.append("withdraw"), orig_withdraw())[1]),
                    patch("gui.tray_lifecycle.notify_tray_icon") as notify_spy,
                ):
                    app.title_bar.btn_close.invoke()
                    self.assertEqual(events, ["withdraw"])
                    self.assertEqual(app.wm_state(), "withdrawn")
                    self.assertIsNone(app.mini_hud)
                    notify_spy.assert_not_called()
                app.update()
            finally:
                app._shutdown_and_exit(); store.close()

    def test_normal_and_maximized_close_to_tray_prepares_before_withdraw(self) -> None:
        tray = SimpleNamespace(is_running=True, notify=MagicMock(return_value=True), stop=MagicMock())
        for show_native, maximize_win in ((False, False), (True, False), (False, True)):
            with self.subTest(native=show_native, maximized=maximize_win):
                self._assert_close_to_tray_case(tray, show_native, maximize_win)

    def test_notify_guard_outside_test_mode_and_silent_dock(self) -> None:
        tray = SimpleNamespace(is_running=True, notify=MagicMock(return_value=True), stop=MagicMock())
        with ExitStack() as stack:
            app, store = _make_app(stack, tray_icon=tray)
            try:
                with (
                    patch("gui.tray_lifecycle.is_running_under_test", return_value=False),
                    patch("gui.tray_lifecycle.notify_tray_icon") as notify_spy,
                ):
                    app.show_timer_only("mini"); app.timer_only_win.attributes("-alpha", 0.0)
                    dock_app_to_tray(app, silent=False)
                    notify_spy.assert_called_once()
                    self.assertEqual(app.wm_state(), "withdrawn")
                    app.restore_master_window(); notify_spy.reset_mock()
                    dock_app_to_tray(app, silent=True); notify_spy.assert_not_called()
                    app.update()
            finally:
                app._shutdown_and_exit(); store.close()

    def test_fullscreen_timer_only_hide_and_mini_preservation_on_dock(self) -> None:
        tray = SimpleNamespace(is_running=True, notify=MagicMock(return_value=True), stop=MagicMock())
        with ExitStack() as stack:
            app, store = _make_app(stack, tray_icon=tray)
            try:
                app.show_timer_only("fullscreen")
                to_win = app.timer_only_win
                to_win.attributes("-alpha", 0.0)
                self.assertTrue(to_win.is_visible())
                app.title_bar.btn_close.invoke()
                self.assertFalse(to_win.is_visible())
                self.assertEqual(app.wm_state(), "withdrawn")

                to_win.show_mode("mini")
                to_win.attributes("-alpha", 0.0)
                app.restore_master_window()
                self.assertTrue(to_win.is_visible())
                app.title_bar.btn_close.invoke()
                self.assertTrue(to_win.is_visible())

                to_win.show_mode("fullscreen")
                calls: list[str] = []
                orig_to_withdraw = to_win.withdraw
                with (
                    patch("gui.components.timer_only.window.sys.platform", "win32"),
                    patch("gui.components.timer_only.window.is_running_under_test", return_value=False),
                    patch("gui.components.timer_only.window.resolve_top_level_hwnd", return_value=555),
                    patch(
                        "gui.components.timer_only.window.prepare_hwnd_for_tray_hide",
                        side_effect=lambda h, **kw: calls.append(f"prep:{h}:{kw.get('clear_topmost')}") or True,
                    ),
                    patch.object(to_win, "withdraw", side_effect=lambda: (calls.append("withdraw"), orig_to_withdraw())[1]),
                ):
                    to_win.hide_window()
                    self.assertEqual(calls, ["prep:555:True", "withdraw"])
                    self.assertFalse(bool(to_win.attributes("-topmost")))

                with patch("gui.components.timer_only.window.make_hwnd_topmost") as top_spy:
                    to_win.show_mode("fullscreen")
                    self.assertTrue(bool(to_win.attributes("-topmost")))
                    top_spy.assert_called()
            finally:
                app._shutdown_and_exit(); store.close()

    def test_startup_dock_restore_cycle_and_fallbacks(self) -> None:
        tray = SimpleNamespace(is_running=True, notify=MagicMock(return_value=True), stop=MagicMock())
        with ExitStack() as stack:
            cfg = SettingsConfig(execution_mode="Simulation", minimize_to_tray=True, show_native_titlebar=False)
            app, store = _make_app(stack, cfg=cfg, tray_icon=tray)
            try:
                self.assertTrue(apply_startup_tray_dock(app, silent=True))
                restore_master_window_from_tray(app)
                with patch("gui.window_chrome_bridge.get_windows_work_area", return_value=(0, 0, 1280, 720)):
                    toggle_maximize_restore(app)
                app.update()
                saved_geom = app.geometry()
                self.assertTrue(saved_geom.startswith("1280x720+"))
                dock_app_to_tray(app, silent=True)
                self.assertEqual(app.wm_state(), "withdrawn")
                with patch("gui.window_chrome_bridge._apply_frameless_win32_styles") as style_spy:
                    restore_master_window_from_tray(app)
                    self.assertEqual(app.wm_state(), "normal")
                    self.assertTrue(app._is_maximized)
                    self.assertEqual(app.geometry(), saved_geom)
                    self.assertTrue(bool(app.overrideredirect()))
                    style_spy.assert_not_called()

                app.tray_icon = None
                app.show_timer_only("fullscreen")
                app.timer_only_win.attributes("-alpha", 0.0)
                with patch.object(app, "withdraw") as wd_spy:
                    dock_app_to_tray(app, silent=True)
                    wd_spy.assert_not_called()
                    self.assertEqual(app.wm_state(), "iconic")
                    self.assertFalse(app.timer_only_win.is_visible())
            finally:
                app._shutdown_and_exit(); store.close()

    def test_minimize_to_tray_false_exits_without_tray_dock(self) -> None:
        tray = SimpleNamespace(is_running=True, notify=MagicMock(return_value=True), stop=MagicMock())
        with ExitStack() as stack:
            cfg_exit = SettingsConfig(execution_mode="Simulation", minimize_to_tray=False)
            app_exit, store_exit = _make_app(stack, cfg=cfg_exit, tray_icon=tray)
            try:
                with patch("gui.tray_lifecycle.dock_app_to_tray") as dock_spy, patch.object(app_exit, "_shutdown_and_exit") as exit_spy:
                    app_exit._on_window_close_request()
                    dock_spy.assert_not_called()
                    exit_spy.assert_called_once()
            finally:
                app_exit._shutdown_and_exit(); store_exit.close()


if __name__ == "__main__":
    unittest.main()
