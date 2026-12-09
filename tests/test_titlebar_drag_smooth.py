# -*- coding: utf-8 -*-
"""Regression tests for full-surface frameless titlebar drag and Win32 coalesced motion."""

import ctypes
from ctypes import wintypes
from types import SimpleNamespace
import tkinter as tk
import unittest
from unittest.mock import MagicMock, patch

from core.config import SettingsConfig
import core.win32_window as win32_window
from gui.unified_app import UnifiedSentinelApp
from gui.window_chrome_bridge import (
    _on_titlebar_drag_end,
    _on_titlebar_drag_motion,
    _on_titlebar_drag_start,
    _should_use_native_drag,
    apply_titlebar_mode,
    toggle_maximize_restore,
)


class TestTitlebarDragSmooth(unittest.TestCase):
    """Verify full-surface titlebar drag bindings, coalescing, Win32 moves, and guards."""

    def _make_frameless_app(self) -> UnifiedSentinelApp:
        with patch("gui.unified_app.create_system_tray_icon", return_value=None):
            app = UnifiedSentinelApp(
                config=SettingsConfig(show_native_titlebar=False),
                dry_run=True,
                auto_start=False,
            )
        app.attributes("-alpha", 0.0)
        app.update_idletasks()
        return app

    @staticmethod
    def _make_tk_event(widget: object, x_root: int, y_root: int, event_time: int = 1) -> tk.Event:
        ev = tk.Event()
        ev.widget = widget
        ev.x_root = x_root
        ev.y_root = y_root
        ev.time = event_time
        ev.send_event = False
        return ev

    def test_full_draggable_titlebar_surface_and_button_exclusion(self) -> None:
        app = self._make_frameless_app()
        try:
            tb = app.title_bar
            draggable = (tb, tb.left_cluster, tb.right_cluster, tb.lbl_branding, tb.pill_ai, tb.pill_sentinel)
            for widget in draggable:
                self.assertTrue(getattr(widget, "_titlebar_drag_bound", False))
                for seq in ("<ButtonPress-1>", "<B1-Motion>", "<ButtonRelease-1>"):
                    self.assertTrue(bool(widget.bind(seq)))
            for btn in (tb.btn_mode, tb.btn_hud, tb.btn_min, tb.btn_max, tb.btn_close):
                self.assertFalse(getattr(btn, "_titlebar_drag_bound", False))
            self.assertEqual(
                tuple(tb.right_cluster.pack_slaves()),
                (tb.btn_hud, tb.btn_min, tb.btn_max, tb.btn_close),
            )
            before_mode = tb.current_mode
            tb.btn_mode.invoke()
            self.assertNotEqual(tb.current_mode, before_mode)
        finally:
            app._shutdown_and_exit()

    def test_drag_via_left_and_right_clusters_moves_window_and_syncs_release(self) -> None:
        app = self._make_frameless_app()
        try:
            app.geometry("920x640+120+100")
            app.update()
            tb = app.title_bar
            w0, h0 = app.winfo_width(), app.winfo_height()
            for cluster, dx, dy, flush_idle in (
                (tb.left_cluster, 35, 22, True),
                (tb.right_cluster, -15, 18, False),
            ):
                x0, y0 = app.winfo_x(), app.winfo_y()
                _on_titlebar_drag_start(app, SimpleNamespace(widget=cluster, x_root=x0 + 40, y_root=y0 + 12))
                _on_titlebar_drag_motion(app, SimpleNamespace(widget=cluster, x_root=x0 + 40 + dx, y_root=y0 + 12 + dy))
                if flush_idle:
                    app.update()
                _on_titlebar_drag_end(app, SimpleNamespace(widget=cluster))
                self.assertFalse(app._drag_state["active"])
                self.assertEqual((app.winfo_x(), app.winfo_y()), (x0 + dx, y0 + dy))
                self.assertEqual((app.winfo_width(), app.winfo_height()), (w0, h0))
        finally:
            app._shutdown_and_exit()

    def test_motion_coalescing_anti_starvation_and_duplicate_skip(self) -> None:
        app = self._make_frameless_app()
        try:
            app.geometry("920x640+120+100")
            app.update()
            x0, y0 = app.winfo_x(), app.winfo_y()
            with patch("gui.window_chrome_bridge.move_hwnd_pos", return_value=True) as mock_move:
                _on_titlebar_drag_start(app, SimpleNamespace(x_root=200, y_root=150))
                for step in range(1, 6):
                    _on_titlebar_drag_motion(app, SimpleNamespace(x_root=200 + step * 10, y_root=150 + step * 5))
                self.assertEqual(mock_move.call_count, 0)
                app.update()
                self.assertEqual(mock_move.call_count, 1)
                self.assertEqual(mock_move.call_args.args[1:], (x0 + 50, y0 + 25))

                _on_titlebar_drag_motion(app, SimpleNamespace(x_root=250, y_root=175))
                self.assertIsNone(app._drag_state["pending_pos"])
                app.update()
                self.assertEqual(mock_move.call_count, 1)

                with patch("gui.window_chrome_bridge.time.perf_counter", side_effect=[10.0, 10.020]):
                    _on_titlebar_drag_motion(app, SimpleNamespace(x_root=260, y_root=180))
                    self.assertEqual(mock_move.call_count, 1)
                    _on_titlebar_drag_motion(app, SimpleNamespace(x_root=270, y_root=185))
                    self.assertEqual(mock_move.call_count, 2)
                    self.assertEqual(mock_move.call_args.args[1:], (x0 + 70, y0 + 35))
                _on_titlebar_drag_end(app)
        finally:
            app._shutdown_and_exit()

    def test_win32_window_helpers_64bit_types_and_safe_guards(self) -> None:
        fake_u32 = SimpleNamespace(
            SetWindowPos=MagicMock(return_value=1),
            GetWindowLongPtrW=MagicMock(),
            SetWindowLongPtrW=MagicMock(),
            GetCursorPos=MagicMock(
                side_effect=lambda ptr: (setattr(ptr._obj, "x", 321), setattr(ptr._obj, "y", 654), 1)[2]
            ),
            GetWindowRect=MagicMock(
                side_effect=lambda _h, ptr: (
                    setattr(ptr._obj, "left", 10),
                    setattr(ptr._obj, "top", 20),
                    setattr(ptr._obj, "right", 930),
                    setattr(ptr._obj, "bottom", 660),
                    1,
                )[4]
            ),
        )
        win32_window._USER32_CONFIGURED = False
        try:
            with (
                patch.object(win32_window.sys, "platform", "win32"),
                patch.object(win32_window.ctypes, "windll", SimpleNamespace(user32=fake_u32)),
            ):
                self.assertTrue(win32_window.move_hwnd_pos(0x1_0000_0042, 120, 80))
                self.assertEqual(fake_u32.SetWindowPos.call_args.args[2:], (120, 80, 0, 0, 0x0015))
                self.assertEqual(fake_u32.GetCursorPos.argtypes, [ctypes.POINTER(wintypes.POINT)])
                self.assertEqual(fake_u32.GetCursorPos.restype, wintypes.BOOL)
                self.assertEqual(fake_u32.GetWindowRect.argtypes, [wintypes.HWND, ctypes.POINTER(wintypes.RECT)])
                self.assertEqual(fake_u32.GetWindowLongPtrW.restype, ctypes.c_ssize_t)
                self.assertEqual(win32_window.get_cursor_pos(), (321, 654))
                self.assertEqual(win32_window.get_window_rect(123), (10, 20, 930, 660))
                self.assertFalse(win32_window.move_hwnd_pos(0, 1, 2))
                self.assertIsNone(win32_window.get_window_rect(0))
                self.assertIsNone(win32_window.get_window_rect("bad"))  # type: ignore[arg-type]
            with patch.object(win32_window.sys, "platform", "linux"):
                self.assertFalse(win32_window.move_hwnd_pos(123, 1, 2))
                self.assertIsNone(win32_window.get_cursor_pos())
                self.assertIsNone(win32_window.get_window_rect(123))
        finally:
            win32_window._USER32_CONFIGURED = False

    def test_drag_win32_live_pointer_vs_mock_fallback_and_guards(self) -> None:
        mock_app = MagicMock()
        mock_app.overrideredirect.return_value = True
        mock_app._is_maximized = False
        mock_app.winfo_x.return_value, mock_app.winfo_y.return_value = 100, 80
        _on_titlebar_drag_start(mock_app, SimpleNamespace(x_root=120, y_root=90))
        _on_titlebar_drag_motion(mock_app, SimpleNamespace(x_root=160, y_root=130))
        mock_app.geometry.assert_called_once_with("+140+120")

        for is_max, override in ((True, True), (False, False)):
            mock_app.geometry.reset_mock()
            mock_app._is_maximized = is_max
            mock_app.overrideredirect.return_value = override
            _on_titlebar_drag_start(mock_app, SimpleNamespace(x_root=120, y_root=90))
            _on_titlebar_drag_motion(mock_app, SimpleNamespace(x_root=160, y_root=130))
            mock_app.geometry.assert_not_called()

        live_app = MagicMock(spec=tk.Tk)
        live_app.overrideredirect.return_value = True
        live_app._is_maximized = False
        live_app.winfo_x.return_value, live_app.winfo_y.return_value = 200, 150
        live_app.after_idle.side_effect = lambda fn: fn() or "idle-1"
        with (
            patch("gui.window_chrome_bridge.sys.platform", "win32"),
            patch("gui.window_chrome_bridge._resolve_drag_hwnd", return_value=444),
            patch("gui.window_chrome_bridge.get_cursor_pos", side_effect=[(500, 400), (555, 445)]),
            patch("gui.window_chrome_bridge.get_window_rect", return_value=(200, 150, 1120, 790)),
            patch("gui.window_chrome_bridge.move_hwnd_pos", return_value=True) as mock_move,
        ):
            _on_titlebar_drag_start(live_app, self._make_tk_event(live_app, 500, 400, 10))
            _on_titlebar_drag_motion(live_app, self._make_tk_event(live_app, 510, 410, 20))
            mock_move.assert_called_once_with(444, 255, 195)

    def test_toggle_maximize_and_apply_titlebar_mode_cancel_pending_drag(self) -> None:
        app = self._make_frameless_app()
        try:
            with (
                patch("gui.window_chrome_bridge.move_hwnd_pos", return_value=True) as mock_move,
                patch("gui.window_chrome_bridge.get_windows_work_area", return_value=(0, 0, 1280, 720)),
            ):
                _on_titlebar_drag_start(app, SimpleNamespace(x_root=200, y_root=150))
                _on_titlebar_drag_motion(app, SimpleNamespace(x_root=240, y_root=190))
                toggle_maximize_restore(app)
                self.assertFalse(app._drag_state["active"])
                self.assertIsNone(app._drag_state["pending_pos"])
                self.assertIsNone(app._drag_state["after_id"])
                app.update()
                mock_move.assert_not_called()

                toggle_maximize_restore(app)
                _on_titlebar_drag_start(app, SimpleNamespace(x_root=200, y_root=150))
                _on_titlebar_drag_motion(app, SimpleNamespace(x_root=240, y_root=190))
                apply_titlebar_mode(app, True)
                self.assertFalse(app._drag_state["active"])
                self.assertIsNone(app._drag_state["pending_pos"])
                self.assertIsNone(app._drag_state["after_id"])
                app.update()
                mock_move.assert_not_called()
        finally:
            app._shutdown_and_exit()

    def test_is_primary_mouse_down_swapbutton_and_fallback(self) -> None:
        win32_window._USER32_CONFIGURED = False
        try:
            u32 = SimpleNamespace(
                GetSystemMetrics=MagicMock(return_value=0),
                GetAsyncKeyState=MagicMock(side_effect=[0x8000, 0x0000]),
            )
            with (
                patch.object(win32_window.sys, "platform", "win32"),
                patch.object(win32_window.ctypes, "windll", SimpleNamespace(user32=u32)),
            ):
                self.assertTrue(win32_window.is_primary_mouse_down())
                self.assertFalse(win32_window.is_primary_mouse_down())
                u32.GetAsyncKeyState.assert_any_call(0x01)
                u32.GetSystemMetrics.return_value = 1
                u32.GetAsyncKeyState.side_effect = [0x8000]
                self.assertTrue(win32_window.is_primary_mouse_down())
                u32.GetAsyncKeyState.assert_called_with(0x02)

            win32_window._USER32_CONFIGURED = False
            u32_key = SimpleNamespace(GetKeyState=MagicMock(side_effect=[0x8000, 0]))
            with (
                patch.object(win32_window.sys, "platform", "win32"),
                patch.object(win32_window.ctypes, "windll", SimpleNamespace(user32=u32_key)),
            ):
                self.assertTrue(win32_window.is_primary_mouse_down())
                self.assertFalse(win32_window.is_primary_mouse_down())
                u32_key.GetKeyState.assert_called_with(0x01)

            with patch.object(win32_window.sys, "platform", "linux"):
                self.assertFalse(win32_window.is_primary_mouse_down())
        finally:
            win32_window._USER32_CONFIGURED = False

    def test_begin_native_drag_release_capture_and_negative_coords(self) -> None:
        win32_window._USER32_CONFIGURED = False
        call_order: list[str] = []
        u32 = SimpleNamespace(
            ReleaseCapture=MagicMock(side_effect=lambda: call_order.append("release") or 1),
            PostMessageW=MagicMock(side_effect=lambda *_a: call_order.append("post") or 1),
            SendMessageW=MagicMock(),
            GetCursorPos=MagicMock(return_value=0),
        )
        expected_packed = ctypes.c_int32(((-40 & 0xFFFF) << 16) | (-150 & 0xFFFF)).value
        try:
            with (
                patch.object(win32_window.sys, "platform", "win32"),
                patch.object(win32_window.ctypes, "windll", SimpleNamespace(user32=u32)),
            ):
                self.assertTrue(win32_window.begin_native_drag(555, -150, -40))
                self.assertEqual(call_order, ["release", "post"])
                u32.SendMessageW.assert_not_called()
                self.assertEqual(
                    u32.PostMessageW.argtypes,
                    [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM],
                )
                self.assertEqual(u32.PostMessageW.restype, wintypes.BOOL)
                self.assertEqual(u32.ReleaseCapture.restype, wintypes.BOOL)
                args = u32.PostMessageW.call_args.args
                self.assertEqual((args[0].value, args[1], args[2].value, args[3].value), (555, 0x00A1, 2, expected_packed))
                self.assertFalse(win32_window.begin_native_drag(0, 10, 20))
                self.assertFalse(win32_window.begin_native_drag(-5, 10, 20))
            with (
                patch.object(win32_window.sys, "platform", "win32"),
                patch.object(win32_window.ctypes, "windll", SimpleNamespace(user32=SimpleNamespace())),
            ):
                self.assertFalse(win32_window.begin_native_drag(555, 10, 20))
            with patch.object(win32_window.sys, "platform", "linux"):
                self.assertFalse(win32_window.begin_native_drag(555, 10, 20))
        finally:
            win32_window._USER32_CONFIGURED = False

    def test_native_drag_live_path_returns_break_and_skips_motion(self) -> None:
        app = self._make_frameless_app()
        try:
            app.geometry("920x640+120+100")
            app.update()
            ev = self._make_tk_event(app.title_bar, 250, 140, 10)
            move_ev = self._make_tk_event(app.title_bar, 290, 180, 20)
            with (
                patch("gui.window_chrome_bridge.sys.platform", "win32"),
                patch.object(win32_window, "begin_native_drag") as mock_native,
                patch("gui.window_chrome_bridge._resolve_drag_hwnd", return_value=777),
                patch("gui.window_chrome_bridge.get_cursor_pos", side_effect=[(250, 140), (290, 180)]),
                patch("gui.window_chrome_bridge.get_window_rect", return_value=(120, 100, 1040, 740)),
                patch("gui.window_chrome_bridge.move_hwnd_pos", return_value=True) as mock_move,
            ):
                self.assertFalse(_should_use_native_drag(app, ev, 777))
                self.assertIsNone(_on_titlebar_drag_start(app, ev))
                mock_native.assert_not_called()
                self.assertTrue(app._drag_state["active"])
                self.assertFalse(app._drag_state["moved"])

                _on_titlebar_drag_motion(app, move_ev)
                app.update()
                mock_move.assert_called_once_with(777, 160, 140)
                _on_titlebar_drag_end(app, move_ev)
                self.assertFalse(app._drag_state["active"])
                self.assertTrue(app._drag_state["moved"])
        finally:
            app._shutdown_and_exit()

    def _assert_win32_window_64bit_apis(self) -> None:
        fake_u32 = SimpleNamespace(
            GetParent=MagicMock(return_value=999),
            GetAncestor=MagicMock(return_value=999),
            GetWindowLongPtrW=MagicMock(side_effect=[0x00000080, 0x00C00000]),
            SetWindowLongPtrW=MagicMock(return_value=0),
            SetWindowPos=MagicMock(return_value=1),
            ShowWindow=MagicMock(return_value=1),
            SystemParametersInfoW=MagicMock(
                side_effect=lambda _a, _b, ptr, _f: (
                    setattr(ptr._obj, "left", 0),
                    setattr(ptr._obj, "top", 0),
                    setattr(ptr._obj, "right", 1920),
                    setattr(ptr._obj, "bottom", 1040),
                    1,
                )[4]
            ),
        )
        win32_window._USER32_CONFIGURED = False
        try:
            with (
                patch.object(win32_window.sys, "platform", "win32"),
                patch.object(win32_window.ctypes, "windll", SimpleNamespace(user32=fake_u32)),
            ):
                self.assertEqual(win32_window.resolve_top_level_hwnd(123), 999)
                self.assertTrue(win32_window.apply_frameless_window_styles(999))
                self.assertEqual(win32_window.get_primary_work_area(), (0, 0, 1920, 1040))
                self.assertTrue(win32_window.show_window_minimized(999))
                self.assertEqual(fake_u32.GetParent.argtypes, [wintypes.HWND])
                self.assertEqual(fake_u32.GetParent.restype, wintypes.HWND)
                self.assertEqual(fake_u32.GetAncestor.argtypes, [wintypes.HWND, wintypes.UINT])
                self.assertEqual(fake_u32.GetAncestor.restype, wintypes.HWND)
                self.assertEqual(fake_u32.GetWindowLongPtrW.argtypes, [wintypes.HWND, ctypes.c_int])
                self.assertEqual(fake_u32.GetWindowLongPtrW.restype, ctypes.c_ssize_t)
                self.assertEqual(fake_u32.SetWindowLongPtrW.argtypes, [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t])
                self.assertEqual(fake_u32.SetWindowLongPtrW.restype, ctypes.c_ssize_t)
                self.assertEqual(fake_u32.ShowWindow.argtypes, [wintypes.HWND, ctypes.c_int])
                self.assertEqual(fake_u32.ShowWindow.restype, wintypes.BOOL)
                self.assertEqual(fake_u32.SystemParametersInfoW.restype, wintypes.BOOL)
        finally:
            win32_window._USER32_CONFIGURED = False

    def test_native_drag_guards_and_coalesced_fallback_arming(self) -> None:
        self._assert_win32_window_64bit_apis()
        app = self._make_frameless_app()
        try:
            app.geometry("920x640+120+100")
            app.update()
            x0, y0, w0, h0 = app.winfo_x(), app.winfo_y(), app.winfo_width(), app.winfo_height()
            ev = self._make_tk_event(app.title_bar, x0 + 40, y0 + 14, 10)
            rel_ev = self._make_tk_event(app.title_bar, x0 + 40, y0 + 14, 20)
            self.assertFalse(_should_use_native_drag(app, ev, 777))
            self.assertIsNone(_on_titlebar_drag_start(app, ev))
            self.assertTrue(app._drag_state["active"])
            app.update()
            _on_titlebar_drag_end(app, rel_ev)
            self.assertFalse(app._drag_state["active"])
            self.assertFalse(app._drag_state["moved"])
            self.assertEqual((app.winfo_x(), app.winfo_y(), app.winfo_width(), app.winfo_height()), (x0, y0, w0, h0))

            app._is_maximized = True
            self.assertIsNone(_on_titlebar_drag_start(app, ev))
            self.assertFalse(app._drag_state["active"])
            app._is_maximized = False
            app.overrideredirect(False)
            self.assertIsNone(_on_titlebar_drag_start(app, ev))
            self.assertFalse(app._drag_state["active"])
        finally:
            app._shutdown_and_exit()


if __name__ == "__main__":
    unittest.main()
