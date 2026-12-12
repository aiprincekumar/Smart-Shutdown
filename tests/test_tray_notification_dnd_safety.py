# -*- coding: utf-8 -*-
"""tests.test_tray_notification_dnd_safety: Decoupled tray dock, startup style deferral, and Focus Assist isolation."""

from contextlib import ExitStack
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

os.environ.setdefault("ANTIGRAVITY_TEST_MODE", "1")

from core.config import SettingsConfig
from core.coordinator import SentinelCoordinator
from core.history import HistoryStore
import core.win32_tray_hide as win32_tray_hide
import core.win32_window as win32_window
import gui.timer_only_bridge as timer_only_bridge
from gui.tray_lifecycle import apply_startup_tray_dock, dock_app_to_tray, restore_master_window_from_tray
from gui.unified_app import UnifiedSentinelApp
from tests.helpers.win32_tray_fakes import (
    enter_dock_transition_patches, enter_hermetic_app_patches, make_dock_mock_app,
    make_fake_dwmapi, make_fake_user32,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
_WS_EX_TOOLWINDOW = 0x80
_SWP_SYNC_FLAGS, _SWP_ASYNC = 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0020, 0x4000


class TestTrayNotificationDndSafety(unittest.TestCase):
    """Verify Focus Assist decoupling, direct withdraw dock, and deferred startup frameless styles."""

    def test_handoff_never_returns_shell_windows_and_sync_swp(self) -> None:
        specs = {
            10: {"cls": "TkTopLevel", "rect": (100, 100, 880, 620)},
            20: {"cls": "Notepad", "iconic": True, "rect": (0, 0, 600, 400)},
            30: {"cls": "ApplicationFrameWindow", "cloaked": True, "rect": (0, 0, 1200, 800)},
            40: {"cls": "ToolOnly", "ex_style": _WS_EX_TOOLWINDOW, "rect": (10, 10, 200, 200)},
            50: {"cls": "Progman", "rect": (0, 0, 1920, 1080)},
            60: {"cls": "WorkerW", "rect": (0, 0, 1920, 1080)},
            70: {"cls": "Shell_TrayWnd", "rect": (0, 1040, 1920, 1080)},
            80: {"cls": "Shell_SecondaryTrayWnd", "rect": (1920, 1040, 3840, 1080)},
        }
        u32, _, swp = make_fake_user32([10, 20, 30, 40, 50, 60, 70, 80], specs, fg_hwnd=10)
        dwm = make_fake_dwmapi(specs)
        with patch.object(win32_tray_hide.sys, "platform", "win32"), patch.object(win32_tray_hide.ctypes, "windll", SimpleNamespace(dwmapi=dwm)):
            self.assertEqual(win32_tray_hide.find_safe_foreground_handoff_with_user32(u32, (10,)), 0)
            self.assertTrue(win32_tray_hide.prepare_hwnd_for_tray_hide_with_user32(u32, 10, (10,), clear_topmost=True))
            u32.SetForegroundWindow.assert_not_called()
            self.assertEqual(len(swp), 1)
            self.assertEqual(swp[0][6] & _SWP_ASYNC, 0)
        u32_nw = SimpleNamespace(FindWindowW=MagicMock(return_value=9000))
        self.assertEqual(win32_tray_hide.find_safe_foreground_handoff_with_user32(u32_nw, (10,)), 0)
        u32_nw.FindWindowW.assert_not_called()

    def test_focus_assist_and_stealth_coupling_removed_from_tray_paths(self) -> None:
        self.assertFalse((ROOT_DIR / "core" / "win32_dnd_state.py").exists())
        self.assertFalse(hasattr(win32_tray_hide, "set_window_tool_stealth_with_user32"))
        self.assertFalse(hasattr(win32_window, "set_window_tool_stealth"))
        self.assertFalse(hasattr(win32_window, "is_notification_state_ready"))
        for rel in ("gui/tray_dock_transition.py", "gui/tray_lifecycle.py", "core/win32_tray_hide.py"):
            src = (ROOT_DIR / rel).read_text(encoding="utf-8-sig")
            for forbidden in ("win32_dnd_state", "wait_for_notification_safe_state", "set_window_tool_stealth", "SWP_ASYNCWINDOWPOS"):
                self.assertNotIn(forbidden, src, f"{forbidden} still present in {rel}")

    def test_dock_withdraws_directly_without_alpha_stealth_or_650ms_deferral(self) -> None:
        app, events, scheduled, state = make_dock_mock_app(withdrawn=False, overrideredirect=True)
        with ExitStack() as stack:
            spies = enter_dock_transition_patches(stack, events)
            dock_app_to_tray(app, silent=False)
            self.assertEqual(state["wm"], "withdrawn")
            self.assertEqual(scheduled, {})
            self.assertEqual(events, [("withdraw",), ("notify",)])
            spies["notify"].assert_called_once()

    def test_fullscreen_timer_only_hides_while_mini_stays_visible_on_dock(self) -> None:
        app, events, _, _ = make_dock_mock_app(withdrawn=False)
        fs_win = SimpleNamespace(is_visible=lambda: True, mode="fullscreen", hide_window=MagicMock())
        app.timer_only_win = fs_win
        self.assertTrue(timer_only_bridge.hide_fullscreen_timer_only(app))
        fs_win.hide_window.assert_called_once()

        mini_win = SimpleNamespace(is_visible=lambda: True, mode="mini", hide_window=MagicMock())
        app.deiconify(); app.timer_only_win = mini_win
        with ExitStack() as stack:
            enter_dock_transition_patches(stack, events)
            dock_app_to_tray(app, silent=False)
            mini_win.hide_window.assert_not_called()
            self.assertTrue(mini_win.is_visible())

    def test_silent_dock_and_startup_tray_defer_frameless_styles_until_restore(self) -> None:
        app_sil, events_sil, _, state_sil = make_dock_mock_app(withdrawn=False)
        with ExitStack() as stack:
            spies = enter_dock_transition_patches(stack, events_sil)
            dock_app_to_tray(app_sil, silent=True)
            self.assertEqual((state_sil["wm"], events_sil), ("withdrawn", [("withdraw",)]))
            spies["notify"].assert_not_called()

        app_st, events_st, _, state_st = make_dock_mock_app(withdrawn=False)
        with ExitStack() as stack:
            spies_st = enter_dock_transition_patches(stack, events_st)
            self.assertTrue(apply_startup_tray_dock(app_st, silent=True))
            self.assertEqual((state_st["wm"], events_st), ("withdrawn", [("withdraw",)]))
            spies_st["notify"].assert_not_called()

        with ExitStack() as stack:
            tray = SimpleNamespace(is_running=True, notify=MagicMock(return_value=True), stop=MagicMock())
            enter_hermetic_app_patches(stack, tray_icon=tray)
            stack.enter_context(patch("gui.tray_lifecycle.is_running_under_test", return_value=False))
            stack.enter_context(patch("core.system_tray.is_running_under_test", return_value=False))
            notify_live = stack.enter_context(patch("gui.tray_lifecycle.notify_tray_icon", return_value=True))
            style_spy = stack.enter_context(patch("gui.window_chrome_bridge._apply_frameless_win32_styles"))
            store = HistoryStore(db_path=None)
            cfg = SettingsConfig(execution_mode="Simulation", startup_launch_mode="tray", silent_startup=False)
            app_real = UnifiedSentinelApp(coordinator=SentinelCoordinator(config=cfg, dry_run=True, history_store=store), config=cfg, dry_run=True, auto_start=False, startup_launch_mode="tray")
            try:
                self.assertEqual(app_real.wm_state(), "withdrawn")
                style_spy.assert_not_called()
                notify_live.assert_called_once()
                restore_master_window_from_tray(app_real)
                self.assertEqual(app_real.wm_state(), "normal")
                style_spy.assert_called_once()
            finally:
                app_real.destroy(); store.close()

    def test_dock_and_startup_dock_prepare_hwnd_before_withdraw_and_restore_reapplies(self) -> None:
        app, events, _, _ = make_dock_mock_app(withdrawn=False, overrideredirect=True)
        with ExitStack() as stack:
            enter_dock_transition_patches(stack, events)
            stack.enter_context(patch("gui.tray_lifecycle.sys.platform", "win32"))
            stack.enter_context(patch("gui.tray_lifecycle.resolve_top_level_hwnd", return_value=777))
            prep_spy = stack.enter_context(
                patch(
                    "gui.tray_lifecycle.prepare_hwnd_for_tray_hide",
                    side_effect=lambda h: events.append(("prepare", h)) or True,
                )
            )
            dock_app_to_tray(app, silent=True)
            self.assertEqual(events, [("prepare", 777), ("withdraw",)])
            prep_spy.assert_called_once_with(777)

            events.clear(); prep_spy.reset_mock()
            restore_master_window_from_tray(app)
            self.assertIn(("apply_titlebar_mode",), events)

            events.clear()
            self.assertTrue(apply_startup_tray_dock(app, silent=True))
            self.assertEqual(events, [("prepare", 777), ("withdraw",)])

            events.clear(); prep_spy.reset_mock()
            self.assertTrue(apply_startup_tray_dock(app, silent=True))
            self.assertEqual(events, [("withdraw",)])
            prep_spy.assert_not_called()


if __name__ == "__main__":
    unittest.main()
