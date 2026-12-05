# -*- coding: utf-8 -*-
"""
tests.test_audit_gui_fixes: Regression tests for confirmed GUI bug fixes.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import sys
from types import SimpleNamespace
import tkinter as tk
import unittest
from unittest.mock import MagicMock, patch

from core.config import SettingsConfig
from core.coordinator import LifecycleState, SentinelCoordinator
from gui.components.modern_checkbox import ModernCheckbox
from gui.countdown_overlay import CountdownOverlay
from gui.dashboard_action_bridge import (
    _exec_timer_reset,
    _set_coordinator_paused,
)


def _make_offscreen_root() -> tk.Tk:
    root = tk.Tk()
    root.withdraw()
    return root


class TestAuditGuiFixes(unittest.TestCase):
    """Targeted regression tests for GUI audit fixes."""

    def test_dashboard_bridge_timer_reset_calls_coordinator_reset_to_idle(self) -> None:
        cfg = SettingsConfig()
        coord = SentinelCoordinator(config=cfg, target_mode="SIMULATION")
        coord.start_countdown(seconds=42)
        self.assertEqual(coord.state, LifecycleState.COUNTDOWN_ACTIVE)

        app = SimpleNamespace(
            config=cfg,
            coordinator=coord,
            total_countdown_seconds=42,
            terminal=SimpleNamespace(append_log=MagicMock()),
            update_countdown_display=MagicMock(),
            _rem=lambda: coord.remaining_countdown_seconds,
            _merged_context=lambda: {"idle_sec": 0, "idle_threshold": 60},
        )
        _exec_timer_reset(app)

        self.assertEqual(coord.state, LifecycleState.IDLE_MONITORING)
        self.assertFalse(coord.is_paused)
        app.update_countdown_display.assert_called_once()
        app.terminal.append_log.assert_called_with("Countdown timer reset to full duration.", "info")

    def test_dashboard_bridge_set_coordinator_paused_uses_pause_and_resume_api(self) -> None:
        cfg = SettingsConfig()
        coord = SentinelCoordinator(config=cfg, target_mode="SIMULATION")
        coord.start_countdown(seconds=60)
        app = SimpleNamespace(coordinator=coord)

        _set_coordinator_paused(app, True)
        self.assertTrue(coord.is_paused)

        _set_coordinator_paused(app, False)
        self.assertFalse(coord.is_paused)

        # Ensure a bare object with only is_paused (no lock/methods) is NOT mutated directly
        bare_coord = SimpleNamespace(is_paused=False)
        _set_coordinator_paused(SimpleNamespace(coordinator=bare_coord), True)
        self.assertFalse(bare_coord.is_paused)

    def test_modern_checkbox_removes_trace_on_destroy_and_guards_draw(self) -> None:
        root = _make_offscreen_root()
        try:
            var = tk.BooleanVar(root, value=False)
            cb = ModernCheckbox(root, variable=var)
            cb.pack()
            root.update_idletasks()

            self.assertIsNotNone(cb._trace_id)
            self.assertTrue(var.trace_info())

            cb.destroy()
            root.update_idletasks()

            self.assertIsNone(cb._trace_id)
            self.assertEqual(var.trace_info(), [])
            # Must not raise tk.TclError after widget destruction
            var.set(True)
            cb._on_var_changed()
            cb._draw()
        finally:
            root.destroy()

    def test_countdown_overlay_physical_input_reset_is_reentrancy_safe(self) -> None:
        root = _make_offscreen_root()
        try:
            calls = []
            overlay_ref = []

            def _on_reset() -> None:
                calls.append("reset")
                # Re-entrant call while callback is executing must be ignored
                overlay_ref[0].trigger_physical_input_reset(999)

            with patch("gui.countdown_overlay.make_hwnd_topmost"):
                overlay = CountdownOverlay(
                    parent=root,
                    countdown_seconds=15,
                    auto_start=False,
                    on_reset=_on_reset,
                )
            overlay.withdraw()
            overlay_ref.append(overlay)

            overlay.trigger_physical_input_reset(123)
            self.assertTrue(overlay.is_cancelled)
            self.assertEqual(calls, ["reset"])

            # Subsequent calls after close/destroy must also be safe no-ops
            overlay.trigger_physical_input_reset(456)
            overlay._timer_tick()
            overlay._poll_physical_input()
            self.assertEqual(calls, ["reset"])
        finally:
            root.destroy()

    def test_telemetry_cards_handles_none_idle_values_safely(self) -> None:
        was_loaded = "gui.components.telemetry_cards" in sys.modules
        from gui.components.telemetry_cards import TelemetryCardsDeck

        root = _make_offscreen_root()
        try:
            cards = TelemetryCardsDeck(root)
            cards.pack()
            root.update_idletasks()

            cards.update_telemetry({"idle_sec": None, "idle_threshold": None})
            self.assertEqual(cards.lbl_l1_val.cget("text"), "0s / 60s")
            self.assertEqual(cards.pill_l1.cget("text"), " ACTIVE ")
        finally:
            root.destroy()
            if not was_loaded:
                sys.modules.pop("gui.components.telemetry_cards", None)

    def test_keep_awake_and_pause_stay_synchronized(self) -> None:
        from gui.app_event_bridge import handle_pause_toggle_action
        from gui.dashboard_action_bridge import (
            _resolve_keep_awake_button_state,
            sync_dashboard_action_button,
        )

        cfg = SettingsConfig()
        cfg.dashboard_custom_button_action = "keep_awake"
        coord = SentinelCoordinator(config=cfg, target_mode="SIMULATION")
        coord.pause_countdown()
        app = SimpleNamespace(
            config=cfg,
            coordinator=coord,
            total_countdown_seconds=60,
            dashboard_view=SimpleNamespace(set_custom_action=MagicMock(), set_pause_state=MagicMock()),
            mini_hud=None,
            terminal=SimpleNamespace(append_log=MagicMock()),
            _keep_awake_active=True,
            _hud_disarmed=False,
            _last_telemetry_snapshot={},
            _coord_state_name=lambda: coord.state.name,
            _update_state_display=MagicMock(),
            update_countdown_display=MagicMock(),
        )

        with patch("gui.dashboard_action_bridge.set_keep_awake_execution_state") as mock_wake:
            handle_pause_toggle_action(app)
            self.assertFalse(coord.is_paused)
            self.assertFalse(app._keep_awake_active)
            mock_wake.assert_called_with(False)

        # Switching away from keep_awake while active must unpause coordinator too
        coord.pause_countdown()
        app._keep_awake_active = True
        with patch("gui.dashboard_action_bridge.set_keep_awake_execution_state") as mock_wake2:
            active = _resolve_keep_awake_button_state(app, "timer_only", cfg)
            self.assertFalse(active)
            self.assertFalse(app._keep_awake_active)
            self.assertFalse(coord.is_paused)
            mock_wake2.assert_called_with(False)
            app.dashboard_view.set_pause_state.assert_called_with(False)
            sync_dashboard_action_button(app, cfg)

    def test_win32_window_64bit_argtypes_and_topmost_wm_frame(self) -> None:
        import ctypes
        from ctypes import wintypes
        import core.win32_window as ww

        fake_u32 = SimpleNamespace(
            SetWindowPos=MagicMock(return_value=1),
            GetWindowLongPtrW=MagicMock(),
            SetWindowLongPtrW=MagicMock(),
        )
        ww._USER32_CONFIGURED = False
        with patch.object(ww.ctypes, "windll", SimpleNamespace(user32=fake_u32)):
            self.assertTrue(ww.make_hwnd_topmost(0x1_0000_0042))
            self.assertEqual(fake_u32.SetWindowPos.argtypes[0], wintypes.HWND)
            self.assertEqual(fake_u32.SetWindowPos.argtypes[1], wintypes.HWND)
            self.assertEqual(fake_u32.SetWindowPos.restype, wintypes.BOOL)
            self.assertEqual(fake_u32.GetWindowLongPtrW.restype, ctypes.c_ssize_t)
            self.assertEqual(fake_u32.SetWindowLongPtrW.restype, ctypes.c_ssize_t)
            self.assertFalse(ww.make_hwnd_topmost(0))
        ww._USER32_CONFIGURED = False

        root = _make_offscreen_root()
        try:
            with patch("gui.countdown_overlay.make_hwnd_topmost") as mock_top:
                overlay = CountdownOverlay(parent=root, countdown_seconds=10, auto_start=False)
                overlay.withdraw()
                expected_hwnd = int(overlay.wm_frame(), 16)
                mock_top.assert_called_with(expected_hwnd)
                overlay.close()
        finally:
            root.destroy()

    def test_system_tray_cross_thread_dispatch_and_win32_stop_safety(self) -> None:
        import threading
        from core import system_tray
        from core.win32_tray import Win32TrayIcon

        called_on_bg = []
        winfo_called_on_bg = []

        class _FakeApp:
            _is_running = True
            _cleanup_done = False

            def winfo_exists(self) -> bool:
                winfo_called_on_bg.append(threading.current_thread().name)
                return True

            def after(self, _ms: int, _cb: object) -> None:
                raise RuntimeError("main thread is not in main loop")

            def _on_toggle_monitor_clicked(self) -> None:
                called_on_bg.append(threading.current_thread().name)

        fake_app = _FakeApp()
        t = threading.Thread(
            target=lambda: system_tray._dispatch_toggle_monitor(fake_app),
            name="TrayBgTest",
        )
        with patch("core.system_tray.gate_feature_action", return_value=True):
            t.start()
            t.join(timeout=2.0)

        self.assertEqual(winfo_called_on_bg, [])
        self.assertEqual(called_on_bg, [])
        self.assertFalse(hasattr(fake_app, "_dpms_source"))

        # Win32TrayIcon.stop must not call _cleanup_res if worker thread is still alive
        icon = Win32TrayIcon("Test", "Tip", [])
        icon._started = True
        icon._hwnd = 123
        icon._thread = SimpleNamespace(is_alive=lambda: True, join=lambda timeout=None: None)
        with (
            patch("core.win32_tray._get_win32_libs", return_value=(MagicMock(), MagicMock(), MagicMock())),
            patch.object(icon, "_cleanup_res") as mock_cleanup,
        ):
            icon.stop()
            mock_cleanup.assert_not_called()

    def test_startup_and_minimize_tray_notifications_default_on_and_wait_pystray_ready(self) -> None:
        import threading
        import time
        from core import system_tray

        self.assertFalse(SettingsConfig().silent_startup)

        class _DelayedPystrayIcon:
            def __init__(self) -> None:
                self._hwnd, self.visible, self.notified = None, False, []

            def run_detached(self) -> None:
                def _bg() -> None:
                    time.sleep(0.06)
                    self._hwnd, self.visible = 98765, True

                threading.Thread(target=_bg, daemon=True).start()

            def notify(self, message: str, title: str = "") -> None:
                self.notified.append((self._hwnd, self.visible, message, title))

        icon = _DelayedPystrayIcon()
        self.assertTrue(system_tray.start_tray_icon(icon))
        self.assertEqual((icon._hwnd, icon.visible), (98765, True))
        with patch("core.system_tray.is_running_under_test", return_value=False):
            self.assertTrue(system_tray.notify_tray_icon(icon, "Minimized", "Smart Shutdown"))
        self.assertEqual(icon.notified, [(98765, True, "Minimized", "Smart Shutdown")])

    def test_apply_save_settings_syncs_silent_startup_for_minimize_to_tray(self) -> None:
        from core.models import TargetMode
        from gui.app_event_bridge import apply_save_settings
        from gui.tray_lifecycle import dock_app_to_tray

        notified = []
        icon = SimpleNamespace(is_running=True, notify=lambda msg, title="": notified.append((msg, title)) or True)
        app = SimpleNamespace(
            config=SettingsConfig(execution_mode="Simulation", silent_startup=True),
            silent_startup=True, dry_run=True, tray_icon=icon, mini_hud=None,
            coordinator=SimpleNamespace(target_mode=TargetMode.SIMULATION, remaining_countdown_seconds=60, effective_user_inactivity_threshold=lambda: 60, update_config=MagicMock()),
            dashboard_view=SimpleNamespace(update_health=MagicMock(), apply_monitoring_visibility=MagicMock()),
            telemetry_view=SimpleNamespace(update_telemetry=MagicMock(), apply_monitoring_visibility=MagicMock()),
            title_bar=SimpleNamespace(set_close_tooltip=MagicMock(), set_ai_visible=MagicMock()),
            terminal=SimpleNamespace(append_log=MagicMock()), logger=MagicMock(),
            startup_hud_style="compact", total_countdown_seconds=60, _last_telemetry_snapshot={},
            _last_saved_config_dict={}, _merged_context=lambda extra=None: {"remaining": 60},
            _coord_state_name=lambda: "IDLE_MONITORING", _update_title_bar_ai=MagicMock(),
            _update_state_display=MagicMock(), update_countdown_display=MagicMock(), withdraw=MagicMock(), history_store=None,
        )
        new_cfg = SettingsConfig(execution_mode="Simulation", silent_startup=False)
        with patch("gui.app_event_bridge.sync_monitoring_surfaces"), patch("gui.dashboard_action_bridge.sync_dashboard_action_button"), patch("gui.timer_only_bridge.sync_timer_only_transparency"), patch("gui.app_event_bridge.record_saved_settings_history"):
            apply_save_settings(app, new_cfg)
        self.assertFalse(app.silent_startup)
        with patch("gui.tray_lifecycle.is_running_under_test", return_value=False), patch("core.system_tray.is_running_under_test", return_value=False), patch("gui.tray_lifecycle.record_tray_dock_history"):
            dock_app_to_tray(app)
        self.assertEqual(len(notified), 1)

    def test_default_custom_titlebar_and_dial_mini_hud_style(self) -> None:
        from core.monitoring_registry import DEFAULT_MONITORING_FEATURES, OPTIONAL_MONITOR_KEYS, REQUIRED_MONITOR_KEYS
        from gui.components.settings_startup_grid import _normalize_hud_style
        from gui.tray_lifecycle import resolve_hud_style
        import json
        from pathlib import Path

        cfg = SettingsConfig()
        self.assertFalse(cfg.show_native_titlebar)
        self.assertEqual(cfg.startup_hud_style, "circle_mini")
        self.assertEqual(resolve_hud_style(SimpleNamespace(config=cfg)), "circle_mini")
        self.assertFalse(cfg.timer_only_fullscreen_transparent)
        self.assertTrue(cfg.timer_only_mini_transparent)
        for k in REQUIRED_MONITOR_KEYS:
            self.assertTrue(DEFAULT_MONITORING_FEATURES[k] and cfg.monitoring_features[k], k)
        for k in OPTIONAL_MONITOR_KEYS:
            self.assertFalse(DEFAULT_MONITORING_FEATURES[k] or cfg.monitoring_features[k], k)
        self.assertEqual((_normalize_hud_style(None), _normalize_hud_style("")), ("circle_mini", "circle_mini"))

        settings_json = Path(__file__).resolve().parent.parent / "data" / "smart_shutdown_settings.json"
        if settings_json.exists():
            raw = json.loads(settings_json.read_text(encoding="utf-8-sig"))
            self.assertFalse(raw["show_native_titlebar"])
            self.assertEqual(raw["startup_hud_style"], "circle_mini")
            self.assertFalse(raw["timer_only_fullscreen_transparent"])
            self.assertTrue(raw["timer_only_mini_transparent"])
            for k in REQUIRED_MONITOR_KEYS:
                self.assertTrue(raw["monitoring_features"][k], k)
            for k in OPTIONAL_MONITOR_KEYS:
                self.assertFalse(raw["monitoring_features"][k], k)

    def test_default_settings_ui_deck_and_window(self) -> None:
        from gui.components.settings_deck import SettingsDeck
        from gui.settings_window import SettingsWindow

        root = _make_offscreen_root()
        try:
            deck = SettingsDeck(root)
            d_cfg = deck.get_config()
            self.assertFalse(d_cfg.show_native_titlebar)
            self.assertEqual(d_cfg.startup_hud_style, "circle_mini")
            self.assertTrue(d_cfg.timer_only_mini_transparent)
            deck.destroy()

            win = SettingsWindow()
            win.withdraw()
            w_cfg = win.get_config()
            self.assertFalse(w_cfg.show_native_titlebar)
            self.assertEqual(w_cfg.startup_hud_style, "circle_mini")
            self.assertTrue(w_cfg.timer_only_mini_transparent)
            win.destroy()
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
