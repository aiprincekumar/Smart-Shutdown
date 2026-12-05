# -*- coding: utf-8 -*-
"""
tests.test_dashboard_dynamic_action: Unit and offscreen Tk regression tests for
Dashboard Dynamic Action Button, action registry, persistence, and Settings Interface sub-tab.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import tkinter as tk
import unittest
from unittest.mock import MagicMock, patch

from core.config import SettingsConfig, load_settings_config, save_settings_config
from core.dashboard_actions import (
    DASHBOARD_ACTION_BY_KEY,
    DASHBOARD_ACTION_SPECS,
    DEFAULT_DASHBOARD_ACTION,
    get_dashboard_action_spec,
    normalize_dashboard_action,
)
from gui.components.dashboard_view import DashboardView
from gui.components.settings_deck import SettingsDeck
from gui.components.settings_view import SettingsView
from gui.dashboard_action_bridge import (
    execute_custom_dashboard_action,
    sync_dashboard_action_button,
)
from gui.settings_window import SettingsWindow

EXPECTED_KEYS = (
    "toggle_monitor",
    "timer_reset",
    "lock_screen",
    "sleep",
    "hibernate",
    "keep_awake",
    "snooze",
    "timer_only",
)


def _make_offscreen_root() -> tk.Tk:
    root = tk.Tk()
    root.withdraw()
    root.geometry("720x500")
    return root


def _enter_settings_patches(stack: ExitStack) -> None:
    for target, val in (
        ("gui.components.settings_config_binder.is_startup_enabled", False),
        ("core.startup.is_startup_enabled", False),
        ("gui.components.settings_startup_grid.enable_startup", True),
        ("gui.components.settings_startup_grid.disable_startup", True),
        ("gui.components.settings_startup_grid.save_settings_config", True),
        ("gui.components.settings_startup_grid.is_running_under_test", True),
    ):
        stack.enter_context(patch(target, return_value=val))


def _make_mock_app(action_key: str) -> SimpleNamespace:
    cfg = SettingsConfig()
    cfg.dashboard_custom_button_action = action_key
    coord = SimpleNamespace(
        is_paused=False,
        set_paused=MagicMock(),
        reset_countdown=MagicMock(),
    )
    dash = SimpleNamespace(set_custom_action=MagicMock())
    terminal = SimpleNamespace(append_log=MagicMock())
    return SimpleNamespace(
        config=cfg,
        coordinator=coord,
        dashboard_view=dash,
        dashboard=dash,
        terminal=terminal,
        history_store=None,
        _keep_awake_active=False,
        _on_toggle_monitor=MagicMock(),
        _on_snooze=MagicMock(),
        show_timer_only=MagicMock(),
        update_countdown_display=MagicMock(),
    )


class TestDashboardDynamicAction(unittest.TestCase):
    """Unit and offscreen Tk regression tests for Dashboard Dynamic Action Button."""

    def test_dashboard_action_specs_contains_all_eight_keys(self) -> None:
        self.assertEqual(DEFAULT_DASHBOARD_ACTION, "timer_only")
        keys = tuple(spec.key for spec in DASHBOARD_ACTION_SPECS)
        self.assertEqual(len(keys), 8)
        self.assertEqual(keys, EXPECTED_KEYS)
        self.assertEqual(keys[-2:], ("snooze", "timer_only"))
        self.assertEqual(set(DASHBOARD_ACTION_BY_KEY.keys()), set(EXPECTED_KEYS))
        for spec in DASHBOARD_ACTION_SPECS:
            self.assertTrue(spec.label)
            self.assertTrue(spec.button_text)
            self.assertTrue(spec.tooltip)
            self.assertTrue(spec.style_token)

    def test_normalize_dashboard_action_clamps_invalid_and_normalizes_valid(self) -> None:
        cases = (
            (None, DEFAULT_DASHBOARD_ACTION),
            ("", DEFAULT_DASHBOARD_ACTION),
            ("   ", DEFAULT_DASHBOARD_ACTION),
            ("invalid_action", DEFAULT_DASHBOARD_ACTION),
            (123, DEFAULT_DASHBOARD_ACTION),
            ("SLEEP", "sleep"),
            ("  keep_awake  ", "keep_awake"),
            ("timer_reset", "timer_reset"),
        )
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(normalize_dashboard_action(raw), expected)
                spec = get_dashboard_action_spec(str(raw) if raw is not None else "")
                self.assertEqual(spec.key, expected)

    def test_settings_config_round_trip_persists_custom_action(self) -> None:
        with TemporaryDirectory() as tmp_dir:
            settings_file = Path(tmp_dir) / "smart_shutdown_settings.json"
            cfg = SettingsConfig()
            cfg.dashboard_custom_button_action = "keep_awake"
            with (
                patch("core.config.DEFAULT_SETTINGS_FILE", settings_file),
                patch("core.paths.DEFAULT_SETTINGS_FILE", settings_file),
            ):
                self.assertTrue(save_settings_config(cfg))
                loaded = load_settings_config()
            self.assertEqual(loaded.dashboard_custom_button_action, "keep_awake")

            cfg.dashboard_custom_button_action = "nonexistent_action"
            cfg.clamp()
            self.assertEqual(cfg.dashboard_custom_button_action, "timer_only")

    def test_settings_view_interface_subtab_renders_cards_and_resets(self) -> None:
        root = _make_offscreen_root()
        try:
            with ExitStack() as stack:
                _enter_settings_patches(stack)
                cfg = SettingsConfig()
                cfg.dashboard_custom_button_action = "snooze"
                view = SettingsView(root, config=cfg)
                view.pack(fill=tk.BOTH, expand=True)

                self.assertIn(("interface", "🎨 Interface"), SettingsView.SUBTABS)
                view.set_subtab("interface")
                root.update_idletasks()

                self.assertEqual(view.active_subtab, "interface")
                self.assertEqual(view.get_config().dashboard_custom_button_action, "snooze")

                pills = getattr(view, "_iface_action_pills", {})
                self.assertEqual(set(pills.keys()), set(EXPECTED_KEYS))
                self.assertLessEqual(view.winfo_reqwidth(), 720)

                pills["hibernate"].event_generate("<Button-1>")
                root.update_idletasks()
                self.assertEqual(view.get_config().dashboard_custom_button_action, "hibernate")

                view._on_reset_clicked()
                self.assertEqual(view.get_config().dashboard_custom_button_action, "timer_only")
        finally:
            root.destroy()

    def test_settings_window_get_config_preserves_custom_action(self) -> None:
        root = _make_offscreen_root()
        try:
            with ExitStack() as stack:
                _enter_settings_patches(stack)
                cfg = SettingsConfig()
                cfg.dashboard_custom_button_action = "lock_screen"
                win = SettingsWindow(config=cfg)
                win.withdraw()
                root.update_idletasks()

                preserved = win.get_config()
                self.assertEqual(preserved.dashboard_custom_button_action, "lock_screen")
                win.destroy()
        finally:
            root.destroy()

    def test_settings_deck_and_window_default_to_timer_only_and_preserve_toggle_monitor(self) -> None:
        root = _make_offscreen_root()
        try:
            deck_default = SettingsDeck(root)
            self.assertEqual(
                deck_default.get_config().dashboard_custom_button_action,
                DEFAULT_DASHBOARD_ACTION,
            )
            deck_default.destroy()

            deck_explicit = SettingsDeck(
                root, config=SettingsConfig(dashboard_custom_button_action="toggle_monitor")
            )
            self.assertEqual(
                deck_explicit.get_config().dashboard_custom_button_action,
                "toggle_monitor",
            )
            deck_explicit.destroy()

            win_default = SettingsWindow()
            win_default.withdraw()
            self.assertEqual(
                win_default.get_config().dashboard_custom_button_action,
                DEFAULT_DASHBOARD_ACTION,
            )
            win_default.destroy()

            win_explicit = SettingsWindow(
                config=SettingsConfig(dashboard_custom_button_action="toggle_monitor")
            )
            win_explicit.withdraw()
            self.assertEqual(
                win_explicit.get_config().dashboard_custom_button_action,
                "toggle_monitor",
            )
            win_explicit.destroy()
        finally:
            root.destroy()

    def test_dashboard_view_set_custom_action_updates_text_and_preserves_alias(self) -> None:
        root = _make_offscreen_root()
        try:
            dash = DashboardView(root)
            dash.pack(fill=tk.BOTH, expand=True)
            root.update_idletasks()

            self.assertIs(dash.btn_monitor, dash.btn_custom_action)

            spec = get_dashboard_action_spec("keep_awake")
            dash.set_custom_action(spec, active=False)
            self.assertEqual(dash.btn_custom_action.cget("text"), spec.button_text)

            dash.set_custom_action(spec, active=True)
            self.assertEqual(dash.btn_custom_action.cget("text"), f"{spec.button_text} (ON)")
        finally:
            root.destroy()

    def test_execute_custom_dashboard_action_keep_awake_toggles_and_pauses(self) -> None:
        app = _make_mock_app("keep_awake")
        self.assertTrue(app.config.features_enabled["keep_awake"])
        with patch("gui.dashboard_action_bridge.set_keep_awake_execution_state") as mock_wake:
            execute_custom_dashboard_action(app)
            self.assertTrue(app._keep_awake_active)
            mock_wake.assert_called_once_with(True)
            app.coordinator.set_paused.assert_called_once_with(True)
            app.dashboard_view.set_custom_action.assert_called()

            execute_custom_dashboard_action(app)
            self.assertFalse(app._keep_awake_active)
            mock_wake.assert_called_with(False)
            app.coordinator.set_paused.assert_called_with(False)

    def test_execute_custom_dashboard_action_timer_reset_and_snooze_and_toggle(self) -> None:
        app_reset = _make_mock_app("timer_reset")
        execute_custom_dashboard_action(app_reset)
        app_reset.coordinator.reset_countdown.assert_called_once()
        app_reset.update_countdown_display.assert_called_once()

        app_snooze = _make_mock_app("snooze")
        with patch("gui.app_event_bridge.handle_snooze_action") as mock_snooze:
            execute_custom_dashboard_action(app_snooze)
            mock_snooze.assert_called_once_with(app_snooze, 900)

        app_toggle = _make_mock_app("toggle_monitor")
        with (
            patch("core.monitor_power.MONITOR_DPMS_ENABLED", True),
            patch("gui.dashboard_action_bridge.toggle_monitor_power_off", return_value=True) as mock_dpms,
        ):
            execute_custom_dashboard_action(app_toggle)
            mock_dpms.assert_called_once()

    def test_execute_custom_dashboard_action_timer_only_and_unknown_fallback(self) -> None:
        app_timer = _make_mock_app("timer_only")
        execute_custom_dashboard_action(app_timer)
        app_timer.show_timer_only.assert_called_once_with(mode="fullscreen")
        app_timer.terminal.append_log.assert_called_with("Timer Only window opened.", "info")

        app_unknown = _make_mock_app("unknown_invalid_action")
        execute_custom_dashboard_action(app_unknown)
        app_unknown.show_timer_only.assert_called_once_with(mode="fullscreen")
        app_unknown.terminal.append_log.assert_called_with("Timer Only window opened.", "info")

    def test_execute_custom_dashboard_action_power_and_lock_are_mocked(self) -> None:
        for action_key in ("sleep", "hibernate"):
            app = _make_mock_app(action_key)
            with patch("gui.dashboard_action_bridge.execute_shutdown") as mock_exec:
                execute_custom_dashboard_action(app)
                mock_exec.assert_called_once()

        app_lock = _make_mock_app("lock_screen")
        with patch("gui.dashboard_action_bridge._is_test_or_dry_run", return_value=True) as mock_dry:
            execute_custom_dashboard_action(app_lock)
            mock_dry.assert_called()

    def test_sync_dashboard_action_button_handles_missing_view_gracefully(self) -> None:
        app = _make_mock_app("sleep")
        app.dashboard_view = None
        sync_dashboard_action_button(app)


if __name__ == "__main__":
    unittest.main()
