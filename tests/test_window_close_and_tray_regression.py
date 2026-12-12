# -*- coding: utf-8 -*-
"""
tests.test_window_close_and_tray_regression: Regression suite for native Win32 tray,
system_tray fallback, close-to-tray routing, CloseConfirmDialog, and idempotent cleanup.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import ExitStack
import ctypes
import os
import threading
import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

os.environ.setdefault("ANTIGRAVITY_TEST_MODE", "1")

from core import system_tray, win32_tray
from core.config import SettingsConfig
from core.coordinator import SentinelCoordinator
from core.history import HistoryStore
from gui.app_event_bridge import apply_save_settings, cleanup_app_runtime, dock_app_to_tray
from gui.settings_window import SettingsWindow
from gui.tray_lifecycle import init_app_tray_icon
from gui.unified_app import UnifiedSentinelApp


def _enter_app_patches(stack: ExitStack, tray_icon=None, start_ok: bool = True) -> dict:
    """Apply hermetic GUI patches isolating OS tray, startup, hardware, and disk I/O."""
    net = SimpleNamespace(bytes_recv=0, bytes_sent=0)
    sys_m = {
        "ram_percent": 30.0, "ram_used_gb": 4.0, "ram_total_gb": 16.0, "disk_percent": 40.0,
        "disk_used_gb": 100.0, "disk_total_gb": 250.0, "gpu_percent": None, "gpu_temp_c": None,
        "igpu_percent": None, "igpu_temp_c": None, "battery_percent": None, "battery_plugged": None, "uptime_sec": 120,
    }
    tree = {"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}
    mocks = {}
    for k, tgt, val in (
        ("save_cfg", "gui.app_event_bridge.save_settings_config", True),
        ("sync_win", "gui.app_event_bridge.sync_windows_startup", None),
        ("startup_ro", "gui.components.settings_view.is_startup_enabled", False),
        ("audio", "core.audio.is_audio_stream_active", False),
        ("tree", "core.process_tree.get_process_tree_telemetry", tree),
        ("tree_busy", "core.process_tree.is_process_tree_busy", False),
        ("cpu", "psutil.cpu_percent", 2.0), ("net", "psutil.net_io_counters", net),
        ("sys_m", "core.telemetry_collector.collect_system_metrics", sys_m),
        ("tick", "core.input_hook.get_last_input_tick", 1000),
        ("idle_u", "core.input_hook.get_user_idle_seconds", 0.0),
        ("idle_g", "core.input_hook.get_idle_seconds", 0.0),
        ("tray_create", "gui.unified_app.create_system_tray_icon", tray_icon),
        ("tray_start", "gui.unified_app.start_tray_icon", start_ok),
    ):
        mocks[k] = stack.enter_context(patch(tgt, return_value=val))
    return mocks


def _make_mock_win32_libs(nim_add_ok: bool = True, popup_cmd: int = 0):
    """Build mocked user32, shell32, kernel32 DLL objects for Win32TrayIcon tests."""
    quit_ev = threading.Event()
    user32, shell32, kernel32 = MagicMock(), MagicMock(), MagicMock()
    kernel32.GetModuleHandleW.return_value = 111
    user32.RegisterWindowMessageW.return_value = 0xC123
    user32.RegisterClassExW.return_value = 42
    user32.CreateWindowExW.return_value = 1001
    user32.LoadImageW.return_value = 2002
    user32.LoadIconW.return_value = 3003
    user32.CreatePopupMenu.return_value = 4004
    user32.TrackPopupMenu.return_value = popup_cmd
    user32.DefWindowProcW.return_value = 0
    shell32.Shell_NotifyIconW.return_value = 1 if nim_add_ok else 0

    def _get_msg(*_a):
        quit_ev.wait(timeout=1.5)
        return 0

    def _post_msg(_hwnd, msg, *_a):
        if msg in (win32_tray.WM_CLOSE, win32_tray.WM_DESTROY):
            quit_ev.set()
        return 1

    user32.GetMessageW.side_effect = _get_msg
    user32.PostMessageW.side_effect = _post_msg
    return user32, shell32, kernel32, quit_ev


class TestWin32TrayIcon(unittest.TestCase):
    """Verify native Win32 Shell_NotifyIconW tray lifecycle, events, menu, and cleanup."""

    def test_run_detached_adds_icon_and_stop_cleans_up(self) -> None:
        u32, sh32, k32, _ = _make_mock_win32_libs(nim_add_ok=True)
        items = [win32_tray.TrayMenuItem(1001, "Show Cockpit", lambda: None, is_default=True)]
        with patch.object(win32_tray, "_get_win32_libs", return_value=(u32, sh32, k32)):
            icon = win32_tray.Win32TrayIcon("SmartShutdown", "Smart Shutdown", items)
            self.assertTrue(icon.run_detached())
            self.assertTrue(icon.is_running)
            cw_args = u32.CreateWindowExW.call_args.args
            self.assertEqual(getattr(cw_args[8], "value", cw_args[8]), ctypes.c_void_p(win32_tray.HWND_MESSAGE).value)
            self.assertEqual(sh32.Shell_NotifyIconW.call_args_list[0].args[0], win32_tray.NIM_ADD)
            self.assertTrue(icon.stop())
            self.assertFalse(icon.is_running)
            self.assertTrue(any(c.args[0] == win32_tray.NIM_DELETE for c in sh32.Shell_NotifyIconW.call_args_list))
            u32.DestroyWindow.assert_called()
            u32.DestroyIcon.assert_called_with(2002)

    def test_left_click_dblclick_right_click_and_taskbar_created(self) -> None:
        u32, sh32, k32, _ = _make_mock_win32_libs(nim_add_ok=True, popup_cmd=1004)
        events = []
        items = [
            win32_tray.TrayMenuItem(1001, "Show Cockpit", lambda: events.append("default"), is_default=True),
            win32_tray.TrayMenuItem(1004, "Snooze", lambda: events.append("snooze")),
        ]
        with patch.object(win32_tray, "_get_win32_libs", return_value=(u32, sh32, k32)):
            icon = win32_tray.Win32TrayIcon("SmartShutdown", "Smart Shutdown", items, on_activate=lambda: events.append("activate"))
            icon._hwnd = 1001
            icon._tb_msg = 0xC123
            icon._nid = win32_tray.NOTIFYICONDATAW(cbSize=ctypes.sizeof(win32_tray.NOTIFYICONDATAW), hWnd=1001, uID=1)

            icon._window_proc(1001, win32_tray.WM_TRAYICON, 0, win32_tray.WM_LBUTTONUP)
            icon._window_proc(1001, win32_tray.WM_TRAYICON, 0, win32_tray.WM_LBUTTONDBLCLK)
            icon._window_proc(1001, win32_tray.WM_TRAYICON, 0, win32_tray.WM_RBUTTONUP)
            icon._window_proc(1001, win32_tray.WM_TRAYICON, 0, win32_tray.WM_CONTEXTMENU)
            icon._window_proc(1001, win32_tray.WM_COMMAND, 1004, 0)
            icon._window_proc(1001, 0xC123, 0, 0)

        self.assertEqual(events, ["activate", "snooze", "snooze", "snooze"])
        u32.SetForegroundWindow.assert_called_with(1001)
        self.assertEqual(u32.TrackPopupMenu.call_count, 2)
        u32.DestroyMenu.assert_called_with(4004)
        self.assertEqual(sh32.Shell_NotifyIconW.call_args.args[0], win32_tray.NIM_ADD)

    def test_stop_cleanup_lock_serializes_concurrent_cleanup(self) -> None:
        u32, sh32, k32, _ = _make_mock_win32_libs(nim_add_ok=True)
        items = [win32_tray.TrayMenuItem(1001, "Show Cockpit", lambda: None, is_default=True)]
        with patch.object(win32_tray, "_get_win32_libs", return_value=(u32, sh32, k32)):
            icon = win32_tray.Win32TrayIcon("SmartShutdown", "Smart Shutdown", items)
            self.assertTrue(hasattr(icon, "_cleanup_lock"))
            self.assertTrue(icon.run_detached())
            t1 = threading.Thread(target=icon.stop)
            t2 = threading.Thread(target=icon._cleanup_res, args=(u32, sh32))
            t1.start(); t2.start(); t1.join(timeout=2.0); t2.join(timeout=2.0)
            self.assertFalse(icon.is_running)
            self.assertEqual(u32.DestroyWindow.call_count, 1)

    def test_idi_application_fallback_when_ico_missing(self) -> None:
        u32, sh32, k32, _ = _make_mock_win32_libs(nim_add_ok=True)
        items = [win32_tray.TrayMenuItem(1001, "Show Cockpit", lambda: None, is_default=True)]
        with patch.object(win32_tray, "_get_win32_libs", return_value=(u32, sh32, k32)):
            icon = win32_tray.Win32TrayIcon("SmartShutdown", "Smart Shutdown", items)
            icon.icon_path = None
            hicon = icon._load_hicon(u32)
            self.assertEqual(hicon, 3003)
            self.assertFalse(icon._owns_hicon)
            u32.LoadIconW.assert_called_once()

    def test_run_detached_returns_false_on_nim_add_failure_and_non_windows(self) -> None:
        u32, sh32, k32, _ = _make_mock_win32_libs(nim_add_ok=False)
        items = [win32_tray.TrayMenuItem(1001, "Show Cockpit", lambda: None, is_default=True)]
        with patch.object(win32_tray, "_get_win32_libs", return_value=(u32, sh32, k32)):
            icon = win32_tray.Win32TrayIcon("SmartShutdown", "Smart Shutdown", items)
            self.assertFalse(icon.run_detached())
            self.assertFalse(icon.is_running)
            u32.DestroyWindow.assert_called_with(1001)
            u32.DestroyIcon.assert_called_with(2002)

        with patch.object(win32_tray.sys, "platform", "linux"):
            self.assertIsNone(win32_tray.create_win32_tray_icon(SimpleNamespace(), items))


class TestSystemTrayFallback(unittest.TestCase):
    """Verify core/system_tray.py Win32 fallback, start_tray_icon bool handling, and dispatch."""

    def test_create_system_tray_icon_falls_back_to_win32(self) -> None:
        sentinel = object()
        with patch.object(system_tray, "PYSTRAY_AVAILABLE", False), patch.object(system_tray, "create_win32_tray_icon", return_value=sentinel) as w32_mock:
            self.assertIs(system_tray.create_system_tray_icon(SimpleNamespace()), sentinel)
            w32_mock.assert_called_once()

        captured_items = []

        def _fake_item(*a, **kw):
            captured_items.append((a, kw))
            return (a, kw)

        fake_pystray = SimpleNamespace(Icon=MagicMock(side_effect=RuntimeError("boom")))
        with patch.object(system_tray, "PYSTRAY_AVAILABLE", True), patch.object(system_tray, "pystray", fake_pystray), patch.object(system_tray, "menu", lambda *a: a), patch.object(system_tray, "item", _fake_item), patch.object(system_tray, "_create_default_tray_image", return_value=object()), patch.object(system_tray, "create_win32_tray_icon", return_value=sentinel) as w32_mock:
            self.assertIs(system_tray.create_system_tray_icon(SimpleNamespace()), sentinel)
            w32_mock.assert_called_once()
        self.assertTrue(captured_items[0][1].get("default"))
        self.assertFalse(any(kw.get("default") for _, kw in captured_items[1:]))
        for args, _kw in captured_items:
            cb = args[1]
            self.assertLessEqual(cb.__code__.co_argcount, 2)
            self.assertEqual(cb.__code__.co_kwonlyargcount, 0)
            self.assertIsNone(cb(None, None))

    def test_create_system_tray_icon_real_pystray_constructs_icon_without_arity_error(self) -> None:
        app = SimpleNamespace(_is_running=False)
        icon = system_tray.create_system_tray_icon(app)
        if system_tray.PYSTRAY_AVAILABLE and system_tray.PIL_AVAILABLE:
            self.assertIsInstance(icon, system_tray.pystray.Icon)
            self.assertNotIsInstance(icon, win32_tray.Win32TrayIcon)
        elif win32_tray.sys.platform == "win32":
            self.assertIsInstance(icon, win32_tray.Win32TrayIcon)

    def test_init_app_tray_icon_falls_back_to_win32_when_pystray_start_fails(self) -> None:
        pystray_icon = SimpleNamespace(stop=MagicMock())
        win32_icon = win32_tray.Win32TrayIcon("SmartShutdown", "Smart Shutdown", [])
        app = SimpleNamespace(logger=MagicMock())

        def _start(icon):
            return icon is win32_icon

        with patch("gui.tray_lifecycle.create_win32_fallback_icon", return_value=win32_icon) as fb_mock:
            res = init_app_tray_icon(app, lambda _a: pystray_icon, _start)
        self.assertIs(res, win32_icon)
        pystray_icon.stop.assert_called_once()
        fb_mock.assert_called_once_with(app)

    def test_start_tray_icon_bool_false_and_safe_dispatch(self) -> None:
        icon = SimpleNamespace(run_detached=MagicMock(return_value=False), run=MagicMock())
        self.assertFalse(system_tray.start_tray_icon(icon))
        icon.run.assert_not_called()

        called = []
        app = SimpleNamespace(_is_running=True, winfo_exists=lambda: True, after=lambda _ms, fn: fn(), restore_master_window=lambda: called.append("ok"))
        system_tray._safe_dispatch(app, "restore_master_window")
        self.assertEqual(called, ["ok"])
        app._is_running = False
        system_tray._safe_dispatch(app, "restore_master_window")
        self.assertEqual(called, ["ok"])

    def test_tray_menu_entries_include_timer_only_1007_1008_and_dispatch(self) -> None:
        calls = []
        app = SimpleNamespace(
            _is_running=True, winfo_exists=lambda: True, after=lambda _ms, fn: fn(),
            toggle_timer_only_fullscreen=lambda: calls.append("fullscreen"),
            toggle_timer_only_mini=lambda: calls.append("mini"),
        )
        entries = system_tray._build_tray_menu_entries(app)
        expected = [
            (1001, "Show Cockpit"), (1002, "🪟 Show / Hide Mini HUD"),
            (1007, "⏱️ Show/Hide Timer Only"), (1008, "⏱️ Show/Hide Mini Timer HUD Only"),
            (1003, "⏸️ Pause / Resume"), (1004, "💤 +15m Snooze"),
            (1005, "🖥️ Toggle Monitor"), (1006, "✕ Exit Smart Shutdown"),
        ]
        self.assertEqual([(e.item_id, e.label) for e in entries], expected)
        u32, sh32, k32, _ = _make_mock_win32_libs(nim_add_ok=True)
        with patch.object(win32_tray, "_get_win32_libs", return_value=(u32, sh32, k32)):
            icon = win32_tray.Win32TrayIcon("SmartShutdown", "Smart Shutdown", entries)
            icon._window_proc(1001, win32_tray.WM_COMMAND, 1007, 0)
            icon._window_proc(1001, win32_tray.WM_COMMAND, 1008, 0)
        self.assertEqual(calls, ["fullscreen", "mini"])
        captured, fake_pystray = [], SimpleNamespace(Icon=MagicMock(return_value=SimpleNamespace(kind="pystray")))
        with patch.object(system_tray, "PYSTRAY_AVAILABLE", True), patch.object(system_tray, "pystray", fake_pystray), patch.object(system_tray, "menu", lambda *a: a), patch.object(system_tray, "item", lambda *a, **kw: captured.append((a, kw)) or (a, kw)), patch.object(system_tray, "_create_default_tray_image", return_value=object()):
            system_tray.create_system_tray_icon(app)
        self.assertEqual([a[0] for a, _ in captured], [lbl for _, lbl in expected])
        for idx in (2, 3):
            cb = captured[idx][0][1]
            self.assertLessEqual(cb.__code__.co_argcount, 2)
            cb(None, None)
        self.assertEqual(calls, ["fullscreen", "mini", "fullscreen", "mini"])


class TestWindowCloseAndTrayRouting(unittest.TestCase):
    """Verify UnifiedSentinelApp close/minimize/exit/restore routing and zero-Mini-HUD guarantees."""

    def test_init_nullifies_tray_icon_when_start_fails(self) -> None:
        store = HistoryStore(db_path=None)
        with ExitStack() as stack:
            _enter_app_patches(stack, tray_icon=MagicMock(), start_ok=False)
            coord = SentinelCoordinator(config=SettingsConfig(execution_mode="Simulation"), dry_run=True, history_store=store)
            app = UnifiedSentinelApp(coordinator=coord, config=coord.config, dry_run=True, auto_start=False)
            try:
                self.assertIsNone(app.tray_icon)
            finally:
                app.destroy(); store.close()

    def test_close_minimize_to_tray_true_active_vs_unavailable_never_opens_mini_hud(self) -> None:
        store = HistoryStore(db_path=None)
        fake_tray = SimpleNamespace(is_running=True, stop=MagicMock(return_value=True))
        with ExitStack() as stack:
            _enter_app_patches(stack, tray_icon=fake_tray, start_ok=True)
            cfg = SettingsConfig(execution_mode="Simulation", minimize_to_tray=True)
            coord = SentinelCoordinator(config=cfg, dry_run=True, history_store=store)
            app = UnifiedSentinelApp(coordinator=coord, config=cfg, dry_run=True, auto_start=False)
            try:
                app.attributes("-alpha", 0.0)
                self.assertEqual(app.title_bar.btn_close.tooltip, "Close to System Tray")
                with patch.object(app, "_toggle_mini_hud", wraps=app._toggle_mini_hud) as hud_spy, patch("gui.unified_app.CloseConfirmDialog") as dlg_mock:
                    app.title_bar.btn_close.invoke()
                    hud_spy.assert_not_called(); dlg_mock.assert_not_called()
                    self.assertEqual(app.wm_state(), "withdrawn")
                    self.assertIsNone(app.mini_hud)

                with patch.object(app.terminal, "append_log", wraps=app.terminal.append_log) as log_spy:
                    app.restore_master_window()
                    log_spy.assert_any_call("Master cockpit restored from System Tray.", "info")
                self.assertEqual(app.wm_state(), "normal")
                app.tray_icon = None
                with patch.object(app, "_toggle_mini_hud", wraps=app._toggle_mini_hud) as hud_spy:
                    app._on_window_close_request()
                    hud_spy.assert_not_called()
                    self.assertIsNone(app.mini_hud)
                    self.assertEqual(app.wm_state(), "iconic")
                evs = [e for e in store.get_events(newest_first=False) if e["event_code"] == "tray_docked"]
                self.assertEqual([(e["metadata"]["tray_available"], e["reason"]) for e in evs], [
                    (True, "Docked to Windows system tray"),
                    (False, "Tray unavailable; minimized to taskbar"),
                ])
            finally:
                app.destroy(); store.close()

    def test_close_minimize_to_tray_false_exits_immediately_without_modal_or_hud(self) -> None:
        store = HistoryStore(db_path=None)
        fake_tray = SimpleNamespace(is_running=True, stop=MagicMock(return_value=True))
        with ExitStack() as stack:
            _enter_app_patches(stack, tray_icon=fake_tray, start_ok=True)
            cfg = SettingsConfig(execution_mode="Simulation", minimize_to_tray=False)
            coord = SentinelCoordinator(config=cfg, dry_run=True, history_store=store)
            app = UnifiedSentinelApp(coordinator=coord, config=cfg, dry_run=True, auto_start=False)
            app.attributes("-alpha", 0.0)
            self.assertEqual(app.title_bar.btn_close.tooltip, "Close & Exit Smart Shutdown")

            with patch("gui.unified_app.CloseConfirmDialog") as dlg_mock, patch.object(
                app, "_toggle_mini_hud", wraps=app._toggle_mini_hud
            ) as hud_spy, patch.object(store, "end_session", wraps=store.end_session) as end_spy:
                app.title_bar.btn_close.invoke()
                dlg_mock.assert_not_called(); hud_spy.assert_not_called()
                self.assertIsNone(app._close_dialog); self.assertIsNone(app.mini_hud)
                cleanup_app_runtime(app)
                self.assertEqual(fake_tray.stop.call_count, 1)
                self.assertEqual(end_spy.call_count, 1)
            store.close()

    def test_title_bar_tooltip_sync_and_settings_window_close_routing(self) -> None:
        store = HistoryStore(db_path=None)
        with ExitStack() as stack:
            _enter_app_patches(stack, tray_icon=None, start_ok=False)
            cfg = SettingsConfig(execution_mode="Simulation", minimize_to_tray=True)
            coord = SentinelCoordinator(config=cfg, dry_run=True, history_store=store)
            app = UnifiedSentinelApp(coordinator=coord, config=cfg, dry_run=True, auto_start=False)
            try:
                self.assertEqual(app.title_bar.btn_close.tooltip, "Close to System Tray")
                apply_save_settings(app, SettingsConfig(execution_mode="Simulation", minimize_to_tray=False))
                self.assertEqual(app.title_bar.btn_close.tooltip, "Close & Exit Smart Shutdown")
                app.title_bar.set_close_tooltip(True)
                self.assertEqual(app.title_bar.btn_close.tooltip, "Close to System Tray")
            finally:
                app.destroy(); store.close()

        sw_min = SettingsWindow(config=SettingsConfig(minimize_to_tray=True))
        try:
            with patch.object(sw_min, "minimize_to_background") as min_m, patch.object(sw_min, "exit_application") as exit_m:
                sw_min._on_close_requested()
                min_m.assert_called_once(); exit_m.assert_not_called()
        finally:
            sw_min.destroy()

        sw_exit = SettingsWindow(config=SettingsConfig(minimize_to_tray=False))
        try:
            with patch.object(sw_exit, "minimize_to_background") as min_m, patch.object(sw_exit, "exit_application") as exit_m:
                sw_exit._on_close_requested()
                exit_m.assert_called_once(); min_m.assert_not_called()
        finally:
            sw_exit.destroy()

    def test_cleanup_app_runtime_destroys_open_timer_only_window(self) -> None:
        store = HistoryStore(db_path=None)
        with ExitStack() as stack:
            _enter_app_patches(stack, tray_icon=None, start_ok=False)
            cfg = SettingsConfig(execution_mode="Simulation")
            coord = SentinelCoordinator(config=cfg, dry_run=True, history_store=store)
            app = UnifiedSentinelApp(coordinator=coord, config=cfg, dry_run=True, auto_start=False)
            try:
                app.attributes("-alpha", 0.0); app.show_timer_only("fullscreen")
                to_win = app.timer_only_win
                self.assertIsNotNone(to_win); to_win.attributes("-alpha", 0.0)
                self.assertTrue(bool(to_win.winfo_exists()))
                cleanup_app_runtime(app)
                self.assertIsNone(app.timer_only_win); self.assertFalse(bool(to_win.winfo_exists()))
            finally:
                app.destroy(); store.close()


if __name__ == "__main__":
    unittest.main()
