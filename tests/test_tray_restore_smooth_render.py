# -*- coding: utf-8 -*-
"""tests.test_tray_restore_smooth_render: Phase 1 TDD tests for Win32 redraw freeze, staged reveal, and chrome transition."""

import ctypes
from ctypes import wintypes
from types import SimpleNamespace
import tkinter as tk
import unittest
from unittest.mock import MagicMock, patch

import core.win32_window as win32_window
import gui.window_chrome_bridge as window_chrome_bridge
from gui.window_reveal_staging import (
    begin_alpha_staging,
    end_alpha_staging,
    parse_geometry_size,
    preapply_titlebar_override,
    reveal_staged_window,
)
from tests.helpers.smooth_render_fakes import (
    make_freeze_hwnd_recorder,
    make_freeze_recorder,
    make_mapped_tk_spy,
    make_redraw_user32,
    make_reveal_tk_spy,
    win32_redraw_patches,
)
from tests.helpers.win32_tray_fakes import make_dock_mock_app


class TestWin32RedrawFreezePrimitives(unittest.TestCase):
    """Battery 1: Verify WM_SETREDRAW, RedrawWindow, and freeze_window_redraw contracts."""

    def test_configure_binds_redraw_window_without_dpi_apis(self) -> None:
        fake_u32 = MagicMock()
        with (
            patch.object(win32_window, "_USER32_CONFIGURED", False),
            patch.object(win32_window, "_USER32_CONFIGURED_REF", None),
        ):
            win32_window._configure_user32_window_apis(fake_u32)
        self.assertEqual(
            fake_u32.RedrawWindow.argtypes,
            [wintypes.HWND, ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT],
        )
        self.assertEqual(fake_u32.RedrawWindow.restype, wintypes.BOOL)
        self.assertNotIn("SetProcessDpiAwarenessContext", fake_u32.method_calls)
        self.assertNotIn("GetDpiForWindow", fake_u32.method_calls)
        for sym in ("set_window_redraw", "redraw_window_now", "freeze_window_redraw"):
            self.assertIn(sym, win32_window.__all__)

    def test_set_window_redraw_and_redraw_window_now_guards(self) -> None:
        fake_u32 = make_redraw_user32()
        with win32_redraw_patches(fake_u32):
            self.assertTrue(win32_window.set_window_redraw(505, False))
            self.assertTrue(win32_window.set_window_redraw(505, True))
            self.assertTrue(win32_window.redraw_window_now(505))
            self.assertFalse(win32_window.set_window_redraw(0, False))
            self.assertFalse(win32_window.redraw_window_now(-1))

        sm_calls = fake_u32.SendMessageW.call_args_list
        self.assertEqual((sm_calls[0].args[0].value, sm_calls[0].args[1], sm_calls[0].args[2], sm_calls[0].args[3]), (505, 0x000B, 0, 0))
        self.assertEqual((sm_calls[1].args[0].value, sm_calls[1].args[1], sm_calls[1].args[2], sm_calls[1].args[3]), (505, 0x000B, 1, 0))
        rw_args = fake_u32.RedrawWindow.call_args.args
        self.assertEqual((rw_args[0].value, rw_args[1], rw_args[2], rw_args[3]), (505, None, None, 0x0585))

        with patch.object(win32_window.sys, "platform", "linux"):
            self.assertFalse(win32_window.set_window_redraw(505, False))
            self.assertFalse(win32_window.redraw_window_now(505))

    def test_freeze_window_redraw_always_thaws_and_repaints_on_exception(self) -> None:
        events: list[tuple[str, object]] = []
        fake_u32 = make_redraw_user32(events)
        with win32_redraw_patches(fake_u32):
            with self.assertRaises(RuntimeError):
                with win32_window.freeze_window_redraw(777):
                    events.append(("body", None))
                    raise RuntimeError("boom")
            self.assertEqual(
                events,
                [
                    ("msg", (777, 0x000B, 0)),
                    ("body", None),
                    ("msg", (777, 0x000B, 1)),
                    ("swp", (777, 0x0037)),
                    ("redraw", (777, 0x0585)),
                ],
            )
            events.clear()
            with win32_window.freeze_window_redraw(0):
                events.append(("noop", None))
            self.assertEqual(events, [("noop", None)])

    def test_freeze_window_redraw_preserves_real_tk_geometry_across_resize(self) -> None:
        for ovr in (False, True):
            root = tk.Tk()
            root.attributes("-alpha", 0.0)
            root.overrideredirect(ovr)
            root.geometry("640x480+-2500+-2500")
            root.update()
            try:
                hwnd = win32_window.resolve_top_level_hwnd(root.winfo_id())
                with win32_window.freeze_window_redraw(hwnd):
                    root.geometry("920x620+-2500+-2500")
                    root.update_idletasks()
                self.assertTrue(root.geometry().startswith("920x620+"))
                self.assertEqual((root.winfo_width(), root.winfo_height()), (920, 620))
            finally:
                root.destroy()


class TestWindowRevealStaging(unittest.TestCase):
    """Verify alpha staging, geometry parsing, preapply override, and reveal sequence."""

    def test_parse_geometry_size_and_alpha_staging_safety(self) -> None:
        self.assertEqual(parse_geometry_size("780x520+100+80"), (780, 520))
        self.assertEqual(parse_geometry_size(" 1280x720 "), (1280, 720))
        for bad in ("1x1+0+0", "bad", "", None, MagicMock()):
            self.assertIsNone(parse_geometry_size(bad))

        mock_visible = MagicMock()
        mock_visible.attributes.return_value = 1.0
        saved = begin_alpha_staging(mock_visible)
        self.assertEqual(saved, 1.0)
        mock_visible.attributes.assert_any_call("-alpha", 0.0)
        end_alpha_staging(mock_visible, saved)
        mock_visible.attributes.assert_any_call("-alpha", 1.0)

        for cloaked in (0.0, -0.2):
            mock_cloaked = MagicMock()
            mock_cloaked.attributes.return_value = cloaked
            res = begin_alpha_staging(mock_cloaked)
            self.assertEqual(res, cloaked)
            mock_cloaked.attributes.assert_called_once_with("-alpha")
            end_alpha_staging(mock_cloaked, res)
            mock_cloaked.attributes.assert_called_once_with("-alpha")

        mock_raw = MagicMock()
        self.assertIsNone(begin_alpha_staging(mock_raw))
        mock_bool = MagicMock()
        mock_bool.attributes.return_value = True
        self.assertIsNone(begin_alpha_staging(mock_bool))

    def test_preapply_titlebar_override_never_applies_win32_styles(self) -> None:
        mock_app = MagicMock()
        mock_app.config = SimpleNamespace(show_native_titlebar=False)
        with patch("gui.window_chrome_bridge._apply_frameless_win32_styles") as style_spy:
            preapply_titlebar_override(mock_app)
            mock_app.overrideredirect.assert_called_once_with(True)
            style_spy.assert_not_called()

        root = tk.Tk()
        root.withdraw()
        try:
            root.config = SimpleNamespace(show_native_titlebar=False)
            with patch.object(root, "overrideredirect", wraps=root.overrideredirect) as ovr_spy:
                preapply_titlebar_override(root)
                preapply_titlebar_override(root)
                ovr_spy.assert_any_call(True)
                self.assertEqual([c for c in ovr_spy.call_args_list if c.args], [((True,),)])
        finally:
            root.destroy()

    def test_reveal_staged_window_withdrawn_flush_and_alpha_order(self) -> None:
        app, events, _, state = make_dock_mock_app(withdrawn=True, overrideredirect=False)
        app.flush_responsive_layout = lambda target_size=None: events.append(("flush", target_size))
        reveal_staged_window(app, target_size=(975, 650))
        self.assertEqual(state["wm"], "normal")
        self.assertEqual(state["alpha"], 1.0)
        ordered = [
            events.index(("flush", (975, 650))),
            events.index(("update_idletasks",)),
            events.index(("alpha", 0.0)),
            events.index(("deiconify",)),
            events.index(("state", "normal")),
            events.index(("apply_titlebar_mode",)),
            events.index(("alpha", 1.0)),
            events.index(("lift",)),
            events.index(("focus_force",)),
        ]
        self.assertEqual(ordered, sorted(ordered))

    def test_reveal_staged_window_dual_win32_redraw_and_zero_arg_fallback(self) -> None:
        tk_mock, tk_events = make_reveal_tk_spy()
        with (
            patch("gui.window_reveal_staging.sys.platform", "win32"),
            patch("gui.window_reveal_staging.resolve_top_level_hwnd", return_value=888),
            patch("gui.window_reveal_staging.redraw_window_now", side_effect=lambda h: tk_events.append(("redraw", h)) or True),
        ):
            reveal_staged_window(tk_mock)
        self.assertEqual(tk_mock.flush_responsive_layout.call_count, 2)
        self.assertEqual(
            tk_events,
            [
                ("flush_fallback", None), ("update_idletasks", None), ("alpha", 0.0),
                ("deiconify", None), ("state", "normal"), ("apply_titlebar_mode", None),
                ("update_idletasks", None), ("redraw", 888), ("alpha", 1.0),
                ("redraw", 888), ("lift", None), ("focus_force", None),
            ],
        )

    def test_reveal_staged_window_preserves_zero_alpha_on_real_tk(self) -> None:
        root = tk.Tk()
        root.withdraw()
        try:
            root.attributes("-alpha", 0.0)
            root.geometry("640x480+-2500+-2500")
            root.update_idletasks()
            root.apply_titlebar_mode = MagicMock()
            root.flush_responsive_layout = MagicMock()
            reveal_staged_window(root)
            self.assertEqual(root.wm_state(), "normal")
            self.assertEqual(float(root.attributes("-alpha")), 0.0)
            root.flush_responsive_layout.assert_called_once_with(target_size=(640, 480))
            root.apply_titlebar_mode.assert_called_once_with()

            root2 = tk.Tk()
            root2.withdraw()
            try:
                root2.attributes("-alpha", 0.0)
                root2._startup_size = (700, 500)
                root2.apply_titlebar_mode = MagicMock()
                root2.flush_responsive_layout = MagicMock()
                reveal_staged_window(root2)
                self.assertEqual(float(root2.attributes("-alpha")), 0.0)
                root2.flush_responsive_layout.assert_called_once_with(target_size=(700, 500))
            finally:
                root2.destroy()
        finally:
            root.destroy()


class TestChromeBridgeAtomicTransition(unittest.TestCase):
    """Battery 3 (Phase 1): Verify freeze-wrapped maximize/restore and idempotent titlebar apply."""

    def test_toggle_maximize_restore_wraps_mapped_tk_in_freeze_without_after_idle_or_pil_unlock(self) -> None:
        tk_app, trace = make_mapped_tk_spy()
        with (
            patch("gui.window_chrome_bridge.sys.platform", "win32"),
            patch("gui.window_chrome_bridge.get_windows_work_area", return_value=(0, 0, 1280, 720)),
            patch("gui.window_chrome_bridge.resolve_top_level_hwnd", return_value=999),
            patch("gui.window_chrome_bridge.freeze_window_redraw", side_effect=make_freeze_recorder(trace)),
            patch("gui.window_chrome_bridge._unlock_dashboard_pills_on_restore") as unlock_spy,
        ):
            for is_max, geom, sz in ((True, "1280x720+0+0", (1280, 720)), (False, "780x520+10+10", (780, 520))):
                trace.clear()
                window_chrome_bridge.toggle_maximize_restore(tk_app)
                self.assertEqual(
                    trace,
                    [
                        ("freeze_enter", 999), ("geometry", geom), ("set_maximized", is_max),
                        ("ctrl_cancel", None), ("flush", sz), ("update_idletasks", None), ("freeze_exit", 999),
                    ],
                )
            tk_app.after_idle.assert_not_called()
            unlock_spy.assert_not_called()

    def test_toggle_maximize_skips_freeze_when_withdrawn_and_apply_titlebar_mock_safe(self) -> None:
        tk_withdrawn = MagicMock(spec=tk.Tk)
        tk_withdrawn._is_maximized = False
        tk_withdrawn._drag_state = None
        tk_withdrawn.wm_state.return_value = "withdrawn"
        tk_withdrawn.geometry.return_value = "780x520+0+0"
        tk_withdrawn.title_bar = None
        tk_withdrawn.responsive_controller = None
        seen_hwnds: list[int] = []

        with (
            patch("gui.window_chrome_bridge.get_windows_work_area", return_value=(0, 0, 1280, 720)),
            patch("gui.window_chrome_bridge.freeze_window_redraw", side_effect=make_freeze_hwnd_recorder(seen_hwnds)),
        ):
            window_chrome_bridge.toggle_maximize_restore(tk_withdrawn)
        self.assertEqual(seen_hwnds, [0])

        mock_app = MagicMock()
        mock_app.config = SimpleNamespace(show_native_titlebar=False)
        mock_app._drag_state = None
        with (
            patch("gui.window_chrome_bridge.bind_titlebar_drag"),
            patch("gui.window_chrome_bridge._resolve_window_hwnd", return_value=123),
            patch("gui.window_chrome_bridge._apply_frameless_win32_styles") as style_spy,
        ):
            window_chrome_bridge.apply_titlebar_mode(mock_app)
        mock_app.overrideredirect.assert_called_once_with(True)
        mock_app.update_idletasks.assert_called_once_with()
        style_spy.assert_called_once_with(123)


if __name__ == "__main__":
    unittest.main()
