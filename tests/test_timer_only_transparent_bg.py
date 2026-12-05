# -*- coding: utf-8 -*-
"""Comprehensive 4-battery tests for TimerOnlyWindow Transparent Background Mode."""

from contextlib import ExitStack
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import tkinter as tk
import unittest
from unittest.mock import patch

os.environ.setdefault("ANTIGRAVITY_TEST_MODE", "1")

from core.config import SettingsConfig, load_settings_config, save_settings_config
from gui.app_event_bridge import apply_save_settings
from gui.components.circular_gauge import CircularCountdownGauge
from gui.components.dashboard_view import DashboardView
from gui.components.mini_overlay import FloatingMiniOverlay
from gui.components.settings_deck import SettingsDeck
from gui.components.settings_view import SettingsView
from gui.components.timer_only_window import MINI_BORDER_COLOR, MINI_HUD_SIZE, TimerOnlyWindow
from gui.settings_window import SettingsWindow
from gui.theme import ACCENT_CYAN, BG_BASE, BG_SURFACE, TRANSPARENT_KEY_COLOR
from tests.test_timer_only_window import _make_app


def _make_root() -> tk.Tk:
    root = tk.Tk()
    root.withdraw()
    root.geometry("720x500")
    return root


def _enter_settings_patches(stack: ExitStack) -> None:
    for tgt, val in (
        ("gui.components.settings_view.is_startup_enabled", False),
        ("core.startup.is_startup_enabled", False),
        ("gui.components.settings_startup_grid.enable_startup", True),
        ("gui.components.settings_startup_grid.disable_startup", True),
        ("gui.components.settings_startup_grid.save_settings_config", True),
        ("gui.components.settings_startup_grid.is_running_under_test", True),
    ):
        stack.enter_context(patch(tgt, return_value=val))


class TestBattery1ConfigAndWrappers(unittest.TestCase):
    """Battery 1: SettingsConfig defaults, clamp, atomic round-trip, and wrapper preservation."""

    def test_defaults_clamp_atomic_roundtrip_and_legacy_hydration(self) -> None:
        fresh = SettingsConfig()
        self.assertFalse(fresh.timer_only_fullscreen_transparent)
        self.assertTrue(fresh.timer_only_mini_transparent)

        dirty_cfg = SettingsConfig(timer_only_fullscreen_transparent=1, timer_only_mini_transparent=0)
        dirty_cfg.clamp()
        self.assertIs(dirty_cfg.timer_only_fullscreen_transparent, True)
        self.assertIs(dirty_cfg.timer_only_mini_transparent, False)

        legacy = SettingsConfig.from_dict({"master_shutdown_timer_min": 20})
        self.assertFalse(legacy.timer_only_fullscreen_transparent)
        self.assertTrue(legacy.timer_only_mini_transparent)

        with TemporaryDirectory() as tmp_dir:
            sfile = Path(tmp_dir) / "smart_shutdown_settings.json"
            cfg = SettingsConfig(timer_only_fullscreen_transparent=True, timer_only_mini_transparent=True)
            with (
                patch("core.config.DEFAULT_SETTINGS_FILE", sfile),
                patch("core.paths.DEFAULT_SETTINGS_FILE", sfile),
            ):
                self.assertTrue(save_settings_config(cfg))
                loaded = load_settings_config()
            self.assertTrue(loaded.timer_only_fullscreen_transparent)
            self.assertTrue(loaded.timer_only_mini_transparent)

    def test_settings_deck_and_window_preserve_transparency_pairs(self) -> None:
        root = _make_root()
        try:
            with ExitStack() as stack:
                _enter_settings_patches(stack)
                for fs_t, mini_t in ((True, False), (False, True)):
                    with self.subTest(fs=fs_t, mini=mini_t):
                        cfg = SettingsConfig(
                            timer_only_fullscreen_transparent=fs_t,
                            timer_only_mini_transparent=mini_t,
                        )
                        deck = SettingsDeck(root, config=cfg)
                        deck_out = deck.get_config()
                        self.assertIs(deck_out.timer_only_fullscreen_transparent, fs_t)
                        self.assertIs(deck_out.timer_only_mini_transparent, mini_t)
                        deck.destroy()

                        win = SettingsWindow(config=cfg)
                        win.withdraw()
                        win_out = win.get_config()
                        self.assertIs(win_out.timer_only_fullscreen_transparent, fs_t)
                        self.assertIs(win_out.timer_only_mini_transparent, mini_t)
                        win.destroy()
        finally:
            root.destroy()


class TestBattery2ThemeAndGaugeBackingDisc(unittest.TestCase):
    """Battery 2: Chroma-key token isolation and CircularCountdownGauge backing disc lifecycle."""

    def test_chroma_token_and_backing_disc_stacking_and_survival(self) -> None:
        self.assertEqual(TRANSPARENT_KEY_COLOR, "#010203")
        self.assertNotEqual(TRANSPARENT_KEY_COLOR, BG_BASE)

        root = _make_root()
        try:
            gauge = CircularCountdownGauge(root, size=268)
            self.assertEqual(gauge.cget("bg"), BG_BASE)
            self.assertEqual(gauge.canvas.cget("bg"), BG_BASE)
            self.assertEqual(len(gauge.canvas.find_withtag("backing_disc")), 0)

            gauge.set_transparent_background(True, disc_outline=ACCENT_CYAN)
            self.assertEqual(gauge.cget("bg"), TRANSPARENT_KEY_COLOR)
            self.assertEqual(gauge.canvas.cget("bg"), TRANSPARENT_KEY_COLOR)
            disc_ids = gauge.canvas.find_withtag("backing_disc")
            track_ids = gauge.canvas.find_withtag("track_outer")
            self.assertEqual(len(disc_ids), 1)
            self.assertEqual(gauge.canvas.itemcget(disc_ids[0], "fill"), BG_BASE)
            self.assertEqual(gauge.canvas.itemcget(disc_ids[0], "outline"), ACCENT_CYAN)
            all_items = gauge.canvas.find_all()
            self.assertLess(all_items.index(disc_ids[0]), all_items.index(track_ids[0]))
            for w in (gauge.center_frame, gauge.lbl_clock, gauge.lbl_subtitle, gauge.lbl_inactivity):
                self.assertEqual(w.cget("bg"), BG_BASE)

            gauge.update_countdown(300, 900, False, idle_sec=12.0, idle_threshold=60.0)
            self.assertEqual(len(gauge.canvas.find_withtag("backing_disc")), 1)

            gauge.set_transparent_background(False)
            self.assertEqual(len(gauge.canvas.find_withtag("backing_disc")), 0)
            self.assertEqual(gauge.cget("bg"), BG_BASE)
            self.assertEqual(gauge.canvas.cget("bg"), BG_BASE)
            gauge.destroy()
        finally:
            root.destroy()


class TestBattery3TimerOnlyWindowTransparency(unittest.TestCase):
    """Battery 3: Full-Screen pill toggle, Mini HUD menu, drag preservation, and leak cleanup."""

    def test_fullscreen_pill_toggle_and_independent_per_mode_state(self) -> None:
        root = _make_root()
        win = TimerOnlyWindow(root, mode="fullscreen")
        try:
            win.attributes("-alpha", 0.0)
            win.update()
            self.assertFalse(win.is_transparent)
            self.assertEqual(win._btn_transparent.cget("text"), "◐ Transparent BG")

            win._btn_transparent.invoke()
            win.update()
            self.assertTrue(win.is_transparent)
            self.assertEqual(win._btn_transparent.cget("text"), "◼ Solid BG")
            self.assertEqual(win._container.cget("bg"), TRANSPARENT_KEY_COLOR)
            if sys.platform == "win32":
                self.assertEqual(win.attributes("-transparentcolor"), TRANSPARENT_KEY_COLOR)
            hint = [w for w in win._container.winfo_children() if isinstance(w, tk.Label)][0]
            self.assertEqual(hint.cget("bg"), BG_SURFACE)
            self.assertEqual(win.gauge.lbl_clock.cget("text"), "15:00")
            self.assertEqual(win.gauge.lbl_inactivity.cget("text"), "USER IDLE")

            win.set_mode("mini")
            win.update()
            self.assertFalse(win.is_transparent)
            self.assertTrue(win.get_mode_transparency("fullscreen"))
            self.assertFalse(win.get_mode_transparency("mini"))
            if sys.platform == "win32":
                self.assertEqual(win.attributes("-transparentcolor"), "")
        finally:
            win.destroy()
            root.destroy()

    def test_mini_hud_context_menu_preserves_coords_rim_and_cleans_menu(self) -> None:
        root = _make_root()
        win = TimerOnlyWindow(root, mode="mini")
        try:
            win.attributes("-alpha", 0.0)
            win.geometry(f"{MINI_HUD_SIZE}x{MINI_HUD_SIZE}+210+140")
            win.update()
            menu = win._mini_context_menu
            self.assertIsNotNone(menu)
            self.assertEqual(int(win.cget("highlightthickness")), 1)

            menu.invoke(menu.index("Transparent Background"))
            win.update()
            self.assertTrue(win.is_transparent)
            self.assertEqual((win.winfo_x(), win.winfo_y()), (210, 140))
            self.assertEqual(win.winfo_width(), MINI_HUD_SIZE)
            self.assertEqual(win.winfo_height(), MINI_HUD_SIZE)
            self.assertEqual(int(win.cget("highlightthickness")), 0)
            disc_ids = win.gauge.canvas.find_withtag("backing_disc")
            self.assertEqual(len(disc_ids), 1)
            self.assertEqual(win.gauge.canvas.itemcget(disc_ids[0], "outline"), MINI_BORDER_COLOR)

            with (
                patch("gui.components.timer_only.mini_hud_view.is_running_under_test", return_value=False),
                patch.object(menu, "tk_popup") as popup_mock,
                patch.object(menu, "grab_release") as grab_mock,
            ):
                win.gauge.lbl_clock.event_generate("<Button-3>", rootx=240, rooty=180)
                popup_mock.assert_called_once_with(240, 180)
                grab_mock.assert_called_once()

            menu.invoke(menu.index("Full-Screen Timer"))
            win.update()
            self.assertEqual(win.mode, "fullscreen")
            self.assertIsNone(win._mini_context_menu)
            self.assertFalse(bool(menu.winfo_exists()))
            self.assertTrue(win.get_mode_transparency("mini"))
            self.assertFalse(win.get_mode_transparency("fullscreen"))
        finally:
            win.destroy()
            root.destroy()


class TestBattery4InterfaceLiveSyncAndRegression(unittest.TestCase):
    """Battery 4: Settings Interface section, bidirectional live sync, and non-regression."""

    def test_interface_subtab_card_width_search_and_reset(self) -> None:
        root = _make_root()
        try:
            with ExitStack() as stack:
                _enter_settings_patches(stack)
                cfg = SettingsConfig(timer_only_fullscreen_transparent=True, timer_only_mini_transparent=True)
                view = SettingsView(root, config=cfg)
                view.pack(fill=tk.BOTH, expand=True)
                view.set_subtab("interface")
                root.update_idletasks()

                self.assertEqual(len(getattr(view, "_iface_action_pills", {})), 8)
                tcard = getattr(view, "_iface_transparency_card", None)
                toggles = getattr(view, "_iface_transparency_toggles", {})
                self.assertIsNotNone(tcard)
                self.assertEqual(set(toggles.keys()), {"fullscreen", "mini"})
                self.assertLessEqual(view.winfo_reqwidth(), 720)
                self.assertTrue(view.get_config().timer_only_fullscreen_transparent)
                self.assertTrue(view.get_config().timer_only_mini_transparent)

                view.search_var.set("transparent")
                root.update_idletasks()
                self.assertTrue(bool(tcard.winfo_manager()))

                view._on_reset_clicked()
                out = view.get_config()
                self.assertFalse(out.timer_only_fullscreen_transparent)
                self.assertTrue(out.timer_only_mini_transparent)
        finally:
            root.destroy()

    def test_bidirectional_live_sync_dirty_preservation_and_non_regression(self) -> None:
        with ExitStack() as stack:
            app, store = _make_app(stack)
            try:
                app.show_timer_only("mini")
                to_win = app.timer_only_win
                to_win.attributes("-alpha", 0.0)
                to_win.geometry(f"{MINI_HUD_SIZE}x{MINI_HUD_SIZE}+210+140")
                to_win.update()

                cfg_on = SettingsConfig(
                    execution_mode="Simulation",
                    timer_only_fullscreen_transparent=False,
                    timer_only_mini_transparent=True,
                )
                apply_save_settings(app, cfg_on)
                to_win.update()
                self.assertTrue(to_win.is_transparent)
                self.assertEqual((to_win.winfo_x(), to_win.winfo_y()), (210, 140))

                self.assertFalse(app.settings_view._dirty)
                with (
                    patch("gui.timer_only_bridge.is_running_under_test", return_value=False),
                    patch("gui.timer_only_bridge.save_settings_config", return_value=True) as save_mock,
                ):
                    to_win._mini_context_menu.invoke(to_win._mini_context_menu.index("Transparent Background"))
                    save_mock.assert_called_once()
                self.assertFalse(app.config.timer_only_mini_transparent)
                self.assertFalse(app._last_saved_config_dict["timer_only_mini_transparent"])
                self.assertFalse(app.settings_view.var_timer_only_mini_transparent.get())
                self.assertFalse(app.settings_view._dirty)

                app.settings_view.var_timer.set(22)
                self.assertTrue(app.settings_view._dirty)
                to_win.set_mode("fullscreen")
                to_win._btn_transparent.invoke()
                self.assertTrue(app.config.timer_only_fullscreen_transparent)
                self.assertTrue(app.settings_view.var_timer_only_fs_transparent.get())
                self.assertTrue(app.settings_view._dirty)
                self.assertEqual(app.settings_view.var_timer.get(), 22)
            finally:
                app.destroy()
                store.close()

    def test_dashboard_and_floating_mini_overlay_non_regression(self) -> None:
        with ExitStack() as stack:
            app, store = _make_app(stack)
            try:
                self.assertEqual(app.dashboard_view.gauge_card._geom.size, 268)
                self.assertEqual(app.dashboard_view.gauge_card.cget("bg"), BG_BASE)
                self.assertEqual(len(app.dashboard_view.gauge_card.canvas.find_withtag("backing_disc")), 0)

                mini_ov = FloatingMiniOverlay(app)
                mini_ov.attributes("-alpha", 0.0)
                mini_ov.update_idletasks()
                self.assertTrue(mini_ov.geometry().startswith("220x65+"))
                mini_ov.destroy()
            finally:
                app.destroy()
                store.close()


if __name__ == "__main__":
    unittest.main()
