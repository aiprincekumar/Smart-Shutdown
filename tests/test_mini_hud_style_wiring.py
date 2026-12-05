# -*- coding: utf-8 -*-
"""tests.test_mini_hud_style_wiring: 4-battery verification of Mini HUD style wiring."""

from contextlib import ExitStack
import importlib.util
import os
from pathlib import Path
import sys
import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

os.environ.setdefault("ANTIGRAVITY_TEST_MODE", "1")

from core.config import STARTUP_HUD_STYLES, SettingsConfig
from core.coordinator import SentinelCoordinator
from core.history import HistoryStore
from gui.app_event_bridge import apply_save_settings
from gui.components import settings_startup_grid
from gui.components.mini_overlay import FloatingMiniOverlay
from gui.components.settings_deck import SettingsDeck
from gui.components.settings_view import SettingsView
from gui.components.timer_only_window import TimerOnlyWindow
from gui.settings_window import SettingsWindow
from gui.tray_lifecycle import apply_startup_launch_mode, toggle_mini_hud_visibility
from gui.unified_app import UnifiedSentinelApp
import smart_shutdown

ROOT_DIR = Path(__file__).resolve().parent.parent


def _enter_settings_patches(stack: ExitStack, under_test: bool = True) -> dict:
    """Isolate OS startup calls and settings persistence for hermetic SettingsView tests."""
    mocks = {}
    for target, val in (
        ("gui.components.settings_view.is_startup_enabled", False),
        ("core.startup.is_startup_enabled", False),
        ("gui.components.settings_startup_grid.enable_startup", True),
        ("gui.components.settings_startup_grid.disable_startup", True),
        ("gui.components.settings_startup_grid.save_settings_config", True),
        ("gui.components.settings_startup_grid.is_running_under_test", under_test),
    ):
        mocks[target.rsplit(".", 1)[-1]] = stack.enter_context(patch(target, return_value=val))
    return mocks


def _enter_app_patches(stack: ExitStack) -> None:
    """Isolate hardware telemetry, OS tray, and persistence for UnifiedSentinelApp."""
    _enter_settings_patches(stack, under_test=True)
    net = SimpleNamespace(bytes_recv=0, bytes_sent=0)
    sys_m = {
        "ram_percent": 30.0, "ram_used_gb": 4.0, "ram_total_gb": 16.0, "disk_percent": 40.0,
        "disk_used_gb": 100.0, "disk_total_gb": 250.0, "gpu_percent": None, "gpu_temp_c": None,
        "igpu_percent": None, "igpu_temp_c": None, "battery_percent": None, "battery_plugged": None, "uptime_sec": 120,
    }
    tree = {"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}
    for target, val in (
        ("gui.app_event_bridge.save_settings_config", True),
        ("gui.app_event_bridge.sync_windows_startup", None),
        ("core.audio.is_audio_stream_active", False),
        ("core.process_tree.get_process_tree_telemetry", tree),
        ("core.process_tree.is_process_tree_busy", False),
        ("psutil.cpu_percent", 2.0), ("psutil.net_io_counters", net),
        ("core.telemetry_collector.collect_system_metrics", sys_m),
        ("core.input_hook.get_last_input_tick", 1000),
        ("core.input_hook.get_user_idle_seconds", 0.0),
        ("core.input_hook.get_idle_seconds", 0.0),
        ("gui.unified_app.create_system_tray_icon", None),
        ("gui.unified_app.start_tray_icon", False),
    ):
        stack.enter_context(patch(target, return_value=val))


def _make_offscreen_settings(cfg: SettingsConfig | None = None, on_hud_style_change=None) -> tuple:
    """Create a withdrawn/alpha-0.0 Tk root and packed SettingsView."""
    root = tk.Tk()
    root.attributes("-alpha", 0.0)
    root.geometry("780x520+-2500+-2500")
    view = SettingsView(root, config=cfg or SettingsConfig(), on_hud_style_change=on_hud_style_change)
    view.pack(fill="both", expand=True)
    root.update_idletasks()
    root.update()
    return root, view


def _load_script_07():
    """Load scripts/07_toggle_windows_boot_startup.py dynamically for CLI parsing checks."""
    spec = importlib.util.spec_from_file_location("test_s07_hud_mod", ROOT_DIR / "scripts" / "07_toggle_windows_boot_startup.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestBattery1ConfigAndCliValidation(unittest.TestCase):
    """Battery 1: STARTUP_HUD_STYLES tuple, legacy clamping, and CLI --hud-style choices."""

    def test_startup_hud_styles_and_legacy_clamping(self) -> None:
        self.assertEqual(STARTUP_HUD_STYLES, ("compact", "circle_mini"))
        clamped_dict = SettingsConfig.from_dict({"startup_hud_style": "circle_fullscreen"})
        self.assertEqual(clamped_dict.startup_hud_style, "circle_mini")
        clamped_ctor = SettingsConfig(startup_hud_style="circle_fullscreen")
        self.assertEqual(clamped_ctor.startup_hud_style, "circle_mini")
        valid_mini = SettingsConfig.from_dict({"startup_hud_style": "circle_mini"})
        self.assertEqual(valid_mini.startup_hud_style, "circle_mini")

    def test_smart_shutdown_and_script_07_cli_choices(self) -> None:
        for style in ("compact", "circle_mini"):
            with self.subTest(cli="smart_shutdown", style=style):
                self.assertEqual(smart_shutdown.parse_arguments(["--hud-style", style]).hud_style, style)
        with self.assertRaises(SystemExit):
            smart_shutdown.parse_arguments(["--hud-style", "circle_fullscreen"])

        s07 = _load_script_07()
        for style in ("compact", "circle_mini"):
            with self.subTest(cli="script_07", style=style), patch.object(sys, "argv", ["07.py", "--hud-style", style]):
                self.assertEqual(s07.parse_args().hud_style, style)
        with self.assertRaises(SystemExit), patch.object(sys, "argv", ["07.py", "--hud-style", "circle_fullscreen"]):
            s07.parse_args()


class TestBattery2UiOptionsAndCommandWiring(unittest.TestCase):
    """Battery 2: Strictly 2 UI options, always-normal state, and click command wiring."""

    def test_startup_hud_style_options_always_normal_and_no_legacy(self) -> None:
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            root, view = _make_offscreen_settings()
            self.addCleanup(root.destroy)
            radios = view._startup_hud_style_widgets["radios"]
            self.assertEqual(list(radios.keys()), ["compact", "circle_mini"])
            self.assertNotIn("circle_fullscreen", radios)
            labels = {k: str(b.cget("text")) for k, b in radios.items()}
            self.assertEqual(labels, {"compact": "Compact", "circle_mini": "Mini Dial"})
            self.assertNotIn("Full Circle", labels.values())
            for mode in ("tray", "mini_hud", "window"):
                with self.subTest(launch_mode=mode):
                    view.var_startup_launch_mode.set(mode)
                    root.update_idletasks()
                    self.assertTrue(all(str(b.cget("state")) == "normal" for b in radios.values()))

    def test_radio_commands_invoke_handler_sync_badges_and_callback(self) -> None:
        events = []
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            handler_spy = stack.enter_context(
                patch("gui.components.settings_startup_grid.handle_hud_style_change", wraps=settings_startup_grid.handle_hud_style_change)
            )
            root, view = _make_offscreen_settings(on_hud_style_change=events.append)
            try:
                radios = view._startup_hud_style_widgets["radios"]
                for key, btn in radios.items():
                    self.assertTrue(bool(str(btn.cget("command"))), f"Empty command on {key} radio")

                radios["circle_mini"].invoke()
                root.update_idletasks()
                self.assertEqual(handler_spy.call_count, 1)
                self.assertEqual(view.var_startup_hud_style.get(), "circle_mini")
                self.assertIn("Mini Dial", str(view._startup_badges["launch"].cget("text")))
                self.assertEqual(view.config.startup_hud_style, "circle_mini")
                self.assertIn("Mini Dial", str(view.lbl_status.cget("text")))
                self.assertEqual(events, ["circle_mini"])

                radios["compact"].invoke()
                root.update_idletasks()
                self.assertEqual(handler_spy.call_count, 2)
                self.assertEqual(view.var_startup_hud_style.get(), "compact")
                self.assertIn("Compact", str(view._startup_badges["launch"].cget("text")))
                self.assertEqual(view.config.startup_hud_style, "compact")
                self.assertIn("Compact", str(view.lbl_status.cget("text")))
                self.assertEqual(events, ["circle_mini", "compact"])
            finally:
                root.destroy()


class TestBattery3PersistenceAndSettingsParity(unittest.TestCase):
    """Battery 3: Click persistence, startup shortcut update, and View/Deck/Window/App parity."""

    def test_click_persists_config_and_updates_enabled_startup_shortcut(self) -> None:
        with ExitStack() as stack:
            mocks = _enter_settings_patches(stack, under_test=False)
            root, view = _make_offscreen_settings(SettingsConfig(start_with_windows=True, startup_hud_style="compact"))
            try:
                view.var_startup.set(True)
                mocks["save_settings_config"].reset_mock()
                mocks["enable_startup"].reset_mock()

                view._startup_hud_style_widgets["radios"]["circle_mini"].invoke()
                root.update_idletasks()

                self.assertEqual(mocks["save_settings_config"].call_count, 1)
                saved_cfg = mocks["save_settings_config"].call_args.args[0]
                self.assertEqual(saved_cfg.startup_hud_style, "circle_mini")
                self.assertEqual(mocks["enable_startup"].call_count, 1)
                opts = mocks["enable_startup"].call_args.args[0]
                self.assertEqual(opts.hud_style, "circle_mini")
            finally:
                root.destroy()

    def test_round_trip_across_settings_surfaces_and_apply_save_settings(self) -> None:
        with ExitStack() as stack:
            _enter_settings_patches(stack, under_test=True)
            cfg = SettingsConfig(startup_launch_mode="mini_hud", startup_hud_style="circle_mini")
            root, view = _make_offscreen_settings(cfg)
            try:
                self.assertEqual(view.get_config().startup_hud_style, "circle_mini")
                deck = SettingsDeck(root, config=cfg)
                self.assertEqual(deck.get_config().startup_hud_style, "circle_mini")
                deck.destroy()
                win = SettingsWindow(config=cfg)
                win.withdraw()
                self.assertEqual(win.get_config().startup_hud_style, "circle_mini")
                win.destroy()
            finally:
                root.destroy()

        store = HistoryStore(db_path=None)
        with ExitStack() as stack:
            _enter_app_patches(stack)
            save_spy = stack.enter_context(patch("gui.app_event_bridge.save_settings_config", return_value=True))
            sync_spy = stack.enter_context(patch("gui.app_event_bridge.sync_windows_startup", return_value=None))
            stack.enter_context(patch("gui.app_event_bridge.is_running_under_test", return_value=False))
            cfg0 = SettingsConfig(execution_mode="Simulation", startup_launch_mode="window", startup_hud_style="compact")
            app = UnifiedSentinelApp(
                coordinator=SentinelCoordinator(config=cfg0, dry_run=True, history_store=store),
                config=cfg0, dry_run=True, auto_start=False, startup_launch_mode="window",
            )
            try:
                new_cfg = app.settings_view.get_config()
                new_cfg.startup_hud_style = "circle_mini"
                apply_save_settings(app, new_cfg)
                self.assertEqual(app.config.startup_hud_style, "circle_mini")
                self.assertEqual(app.startup_hud_style, "circle_mini")
                self.assertEqual(app.coordinator.config.startup_hud_style, "circle_mini")
                self.assertEqual(app._last_saved_config_dict["startup_hud_style"], "circle_mini")
                save_spy.assert_called_once()
                sync_spy.assert_called_once()
            finally:
                app.destroy()
                store.close()


class TestBattery4LiveSwapAndDispatch(unittest.TestCase):
    """Battery 4: UnifiedSentinelApp live style swap, tray toggle, and startup dispatch."""

    def test_live_swap_between_compact_overlay_and_mini_dial(self) -> None:
        store = HistoryStore(db_path=None)
        with ExitStack() as stack:
            _enter_app_patches(stack)
            cfg = SettingsConfig(execution_mode="Simulation", startup_launch_mode="window", startup_hud_style="compact")
            app = UnifiedSentinelApp(
                coordinator=SentinelCoordinator(config=cfg, dry_run=True, history_store=store),
                config=cfg, dry_run=True, auto_start=False, startup_launch_mode="window",
            )
            try:
                app._toggle_mini_hud()
                app.update_idletasks()
                self.assertIsInstance(app.mini_hud, FloatingMiniOverlay)
                self.assertIsNone(app.timer_only_win)

                radios = app.settings_view._startup_hud_style_widgets["radios"]
                radios["circle_mini"].invoke()
                app.update_idletasks()
                self.assertIsNone(app.mini_hud)
                self.assertIsInstance(app.timer_only_win, TimerOnlyWindow)
                self.assertEqual(app.timer_only_win.mode, "mini")
                self.assertTrue(app.timer_only_win.is_visible())

                radios["compact"].invoke()
                app.update_idletasks()
                self.assertFalse(app.timer_only_win.is_visible())
                self.assertIsInstance(app.mini_hud, FloatingMiniOverlay)
                self.assertNotEqual(app.mini_hud.wm_state(), "withdrawn")
            finally:
                app.destroy()
                store.close()

    def test_toggle_visibility_and_apply_startup_launch_mode_honor_hud_style(self) -> None:
        for style in ("compact", "circle_mini"):
            store = HistoryStore(db_path=None)
            with self.subTest(path="toggle_mini_hud_visibility", style=style), ExitStack() as stack:
                _enter_app_patches(stack)
                cfg = SettingsConfig(execution_mode="Simulation", startup_launch_mode="window", startup_hud_style=style)
                app = UnifiedSentinelApp(
                    coordinator=SentinelCoordinator(config=cfg, dry_run=True, history_store=store),
                    config=cfg, dry_run=True, auto_start=False, startup_launch_mode="window",
                )
                try:
                    toggle_mini_hud_visibility(app)
                    app.update_idletasks()
                    if style == "compact":
                        self.assertIsInstance(app.mini_hud, FloatingMiniOverlay)
                        self.assertIsNone(app.timer_only_win)
                    else:
                        self.assertIsNone(app.mini_hud)
                        self.assertIsInstance(app.timer_only_win, TimerOnlyWindow)
                        self.assertEqual(app.timer_only_win.mode, "mini")
                        self.assertTrue(app.timer_only_win.is_visible())
                finally:
                    app.destroy()
                    store.close()

        for style in ("compact", "circle_mini"):
            store = HistoryStore(db_path=None)
            with self.subTest(path="apply_startup_launch_mode", style=style), ExitStack() as stack:
                _enter_app_patches(stack)
                cfg = SettingsConfig(execution_mode="Simulation", startup_launch_mode="mini_hud", startup_hud_style=style)
                app = UnifiedSentinelApp(
                    coordinator=SentinelCoordinator(config=cfg, dry_run=True, history_store=store),
                    config=cfg, dry_run=True, auto_start=False, startup_launch_mode="window",
                )
                try:
                    app.startup_launch_mode = "mini_hud"
                    apply_startup_launch_mode(app)
                    app.update_idletasks()
                    if style == "compact":
                        self.assertIsInstance(app.mini_hud, FloatingMiniOverlay)
                        self.assertIsNone(app.timer_only_win)
                    else:
                        self.assertIsNone(app.mini_hud)
                        self.assertIsInstance(app.timer_only_win, TimerOnlyWindow)
                        self.assertEqual(app.timer_only_win.mode, "mini")
                        self.assertTrue(app.timer_only_win.is_visible())
                finally:
                    app.destroy()
                    store.close()


if __name__ == "__main__":
    unittest.main()
