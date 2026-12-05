# -*- coding: utf-8 -*-
"""Tests for Default Windows Title Bar toggle, taskbar minimize/restore, and Maximize/Restore."""

import ctypes
import sys
from types import SimpleNamespace
import tkinter as tk
import unittest
from unittest.mock import MagicMock, patch

from core.config import SettingsConfig
from gui.components.title_bar import TitleBarComponent
from gui.tray_lifecycle import apply_startup_tray_dock, dock_app_to_tray, restore_master_window_from_tray
from gui.unified_app import UnifiedSentinelApp
from gui.window_chrome_bridge import minimize_to_taskbar


class TestTitlebarAndMaximize(unittest.TestCase):
    """Verify title bar mode persistence, live toggling, maximize/restore, and tray restore."""

    def test_settings_config_persists_show_native_titlebar(self) -> None:
        cfg = SettingsConfig(show_native_titlebar=True)
        restored = SettingsConfig.from_dict(cfg.to_dict())
        self.assertTrue(restored.show_native_titlebar)
        self.assertFalse(SettingsConfig().show_native_titlebar)

    def test_title_bar_has_maximize_restore_button(self) -> None:
        root = tk.Tk()
        root.withdraw()
        try:
            called = []
            tb = TitleBarComponent(root, on_maximize_restore=lambda: called.append(True))
            self.assertEqual(tb.btn_max.cget("text"), "☐")
            tb.set_maximized(True)
            self.assertEqual(tb.btn_max.cget("text"), "❐")
            self.assertEqual(tb.btn_max.tooltip, "Restore Window")
            tb.set_maximized(False)
            self.assertEqual(tb.btn_max.cget("text"), "☐")
            self.assertEqual(tb.btn_max.tooltip, "Maximize Window")
            tb.btn_max.invoke()
            self.assertEqual(called, [True])
        finally:
            root.destroy()

    def test_unified_app_maximize_restore_and_titlebar_toggle(self) -> None:
        app = UnifiedSentinelApp(
            config=SettingsConfig(show_native_titlebar=True),
            dry_run=True,
            auto_start=False,
        )
        try:
            app.withdraw()
            with patch.object(app, "_get_windows_work_area", return_value=(0, 0, 1280, 720)):
                app.toggle_maximize_restore()
                self.assertTrue(app._is_maximized)
                self.assertEqual(app.title_bar.btn_max.cget("text"), "❐")
                app.toggle_maximize_restore()
                self.assertFalse(app._is_maximized)
                self.assertEqual(app.title_bar.btn_max.cget("text"), "☐")

            app.apply_titlebar_mode(False)
            self.assertTrue(bool(app.overrideredirect()))
            app.apply_titlebar_mode(True)
            self.assertFalse(bool(app.overrideredirect()))
        finally:
            app._shutdown_and_exit()

    def test_restore_from_tray_preserves_titlebar_mode(self) -> None:
        fake_app = MagicMock()
        fake_app.mini_hud = None
        restore_master_window_from_tray(fake_app)
        fake_app.apply_titlebar_mode.assert_called_once_with()

    def test_title_bar_combines_minimize_buttons_into_single_taskbar_min(self) -> None:
        root = tk.Tk()
        root.withdraw()
        try:
            called = []
            tb = TitleBarComponent(root, on_taskbar_minimize=lambda: called.append(True))
            self.assertFalse(hasattr(tb, "btn_tray"))
            with self.assertRaises(TypeError):
                TitleBarComponent(root, on_tray_minimize=lambda: None)
            self.assertEqual(tb.btn_min.cget("text"), "—")
            self.assertEqual(tb.btn_min.tooltip, "Minimize to Taskbar")
            right_cluster = tb.btn_min.master
            self.assertEqual(
                tuple(right_cluster.pack_slaves()),
                (tb.btn_hud, tb.btn_min, tb.btn_max, tb.btn_close),
            )
            tb.btn_min.invoke()
            self.assertEqual(called, [True])
        finally:
            root.destroy()

    def _assert_frameless_win32_styles(self, app: UnifiedSentinelApp) -> None:
        if sys.platform != "win32":
            return
        hwnd = ctypes.windll.user32.GetParent(app.winfo_id()) or app.winfo_id()
        style = ctypes.windll.user32.GetWindowLongW(hwnd, -16)
        ex_style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
        self.assertTrue(bool(style & 0x00020000))   # WS_MINIMIZEBOX
        self.assertTrue(bool(style & 0x00080000))   # WS_SYSMENU
        self.assertEqual(style & 0x00C00000, 0)      # excludes WS_CAPTION
        self.assertTrue(bool(ex_style & 0x00040000)) # WS_EX_APPWINDOW

    def _minimize_and_restore_cycle(self, app: UnifiedSentinelApp, frameless: bool) -> None:
        app.title_bar.btn_min.invoke()
        app.update()
        self.assertEqual(app.wm_state(), "iconic")
        if frameless and sys.platform == "win32":
            hwnd = ctypes.windll.user32.GetParent(app.winfo_id()) or app.winfo_id()
            self.assertEqual(ctypes.windll.user32.IsIconic(hwnd), 1)
            ctypes.windll.user32.ShowWindow(hwnd, 9)  # SW_RESTORE
        else:
            app.deiconify()
        app.update()
        self.assertEqual(app.wm_state(), "normal")
        self.assertEqual(bool(app.overrideredirect()), frameless)

    def test_btn_min_minimizes_and_restores_in_native_and_frameless_modes(self) -> None:
        with patch("gui.unified_app.create_system_tray_icon", return_value=None):
            app = UnifiedSentinelApp(
                config=SettingsConfig(show_native_titlebar=True),
                dry_run=True,
                auto_start=False,
            )
        try:
            app.attributes("-alpha", 0.0)
            app.update_idletasks()
            self.assertFalse(bool(app.overrideredirect()))
            self._minimize_and_restore_cycle(app, frameless=False)

            app.apply_titlebar_mode(False)
            app.update()
            self.assertTrue(bool(app.overrideredirect()))
            self._assert_frameless_win32_styles(app)
            self._minimize_and_restore_cycle(app, frameless=True)
            self._assert_frameless_win32_styles(app)

            app.apply_titlebar_mode(True)
            app.update()
            self.assertFalse(bool(app.overrideredirect()))
            self._minimize_and_restore_cycle(app, frameless=False)
        finally:
            app._shutdown_and_exit()

    def test_cold_start_frameless_btn_min_minimizes_and_restores(self) -> None:
        with patch("gui.unified_app.create_system_tray_icon", return_value=None):
            app = UnifiedSentinelApp(
                config=SettingsConfig(show_native_titlebar=False),
                dry_run=True,
                auto_start=False,
            )
        try:
            app.update_idletasks()
            self.assertTrue(bool(app.overrideredirect()))
            self._assert_frameless_win32_styles(app)
            app.attributes("-alpha", 0.0)
            app.update_idletasks()
            self._minimize_and_restore_cycle(app, frameless=True)
            self._assert_frameless_win32_styles(app)
        finally:
            app._shutdown_and_exit()

    def test_minimize_frameless_fallback_filters_child_map_and_restores_on_normal(self) -> None:
        bound: list[tuple[str, object]] = []
        fake_app = MagicMock()
        fake_app.overrideredirect.return_value = True
        fake_app.wm_state.return_value = "iconic"
        fake_app._frameless_restore_pending = False
        fake_app._frameless_map_bound = False
        fake_app.bind.side_effect = lambda seq, fn, add=None: bound.append((seq, fn))

        with patch("gui.window_chrome_bridge._resolve_window_hwnd", return_value=0):
            minimize_to_taskbar(fake_app)

        self.assertTrue(fake_app._frameless_restore_pending)
        self.assertTrue(fake_app._frameless_map_bound)
        fake_app.overrideredirect.assert_any_call(False)
        fake_app.iconify.assert_called_once_with()
        self.assertEqual(len(bound), 1)
        self.assertEqual(bound[0][0], "<Map>")
        restore_handler = bound[0][1]

        fake_app.overrideredirect.reset_mock()
        fake_app.wm_state.return_value = "normal"
        restore_handler(SimpleNamespace(widget=object()))
        self.assertTrue(fake_app._frameless_restore_pending)
        fake_app.overrideredirect.assert_not_called()

        fake_app.wm_state.return_value = "iconic"
        restore_handler(SimpleNamespace(widget=fake_app))
        self.assertTrue(fake_app._frameless_restore_pending)
        fake_app.overrideredirect.assert_not_called()

        fake_app.wm_state.return_value = "normal"
        restore_handler(SimpleNamespace(widget=fake_app))
        self.assertFalse(fake_app._frameless_restore_pending)
        fake_app.overrideredirect.assert_called_once_with(True)

    def test_repeated_apply_titlebar_mode_does_not_duplicate_drag_bindings(self) -> None:
        with patch("gui.unified_app.create_system_tray_icon", return_value=None):
            app = UnifiedSentinelApp(
                config=SettingsConfig(show_native_titlebar=False),
                dry_run=True,
                auto_start=False,
            )
        try:
            app.attributes("-alpha", 0.0)
            first_bind = app.title_bar.bind("<ButtonPress-1>")
            app.apply_titlebar_mode(False)
            app.apply_titlebar_mode(False)
            self.assertEqual(app.title_bar.bind("<ButtonPress-1>"), first_bind)
        finally:
            app._shutdown_and_exit()

    def test_dock_app_to_tray_and_startup_tray_fallback_in_frameless_mode(self) -> None:
        with patch("gui.unified_app.create_system_tray_icon", return_value=None):
            app = UnifiedSentinelApp(
                config=SettingsConfig(show_native_titlebar=False, minimize_to_tray=True),
                dry_run=True,
                auto_start=False,
            )
        try:
            app.attributes("-alpha", 0.0)
            app.update_idletasks()
            self.assertIsNone(app.tray_icon)
            self.assertTrue(bool(app.overrideredirect()))
            dock_app_to_tray(app)
            app.update()
            self.assertEqual(app.wm_state(), "iconic")
            self.assertTrue(bool(app.overrideredirect()))

            app.deiconify()
            app.update()
            self.assertFalse(apply_startup_tray_dock(app))
            app.update()
            self.assertEqual(app.wm_state(), "iconic")
            self.assertTrue(bool(app.overrideredirect()))
        finally:
            app._shutdown_and_exit()


if __name__ == "__main__":
    unittest.main()
