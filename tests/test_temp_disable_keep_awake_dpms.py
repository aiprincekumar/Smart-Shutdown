# -*- coding: utf-8 -*-
"""
tests.test_temp_disable_keep_awake_dpms: Dedicated regression suite verifying Keep-Awake
and DPMS default-on behavior, feature-gate safety, and reversible False kill-switches.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import ExitStack
import os
import sys
import tkinter as tk
from types import SimpleNamespace
from typing import Tuple
import unittest
from unittest.mock import MagicMock, call, patch

os.environ.setdefault("ANTIGRAVITY_TEST_MODE", "1")

from core import dashboard_actions, monitor_power, system_tray
from core.config import SettingsConfig
from core.coordinator import SentinelCoordinator
from core.coordinator_monitoring import run_coordinator_background_loop
from core.history import HistoryStore
from core.models import TargetMode
from gui import dashboard_action_bridge
from gui.components.dashboard_view import DashboardView

_AWAKE_FLAGS = (
    dashboard_actions.ES_CONTINUOUS
    | dashboard_actions.ES_SYSTEM_REQUIRED
    | dashboard_actions.ES_DISPLAY_REQUIRED
)


def _make_bridge_app(action_key: str, history_store=None) -> SimpleNamespace:
    """Create a minimal mock app namespace matching dashboard_action_bridge contracts."""
    cfg = SettingsConfig()
    cfg.dashboard_custom_button_action = action_key
    coord = SimpleNamespace(
        target_mode=TargetMode.SIMULATION,
        is_paused=False,
        set_paused=MagicMock(),
        reset_countdown=MagicMock(),
    )
    return SimpleNamespace(
        config=cfg,
        coordinator=coord,
        dashboard_view=SimpleNamespace(set_custom_action=MagicMock()),
        terminal=SimpleNamespace(append_log=MagicMock()),
        history_store=history_store,
        _keep_awake_active=False,
        _dpms_source="gui",
        show_timer_only=MagicMock(),
        update_countdown_display=MagicMock(),
    )


def _enter_keep_awake_win32_patches(stack: ExitStack) -> MagicMock:
    """Force non-test win32 guard path with mocked kernel32.SetThreadExecutionState."""
    stack.enter_context(patch.object(sys, "platform", "win32"))
    stack.enter_context(patch.object(dashboard_actions, "_is_running_under_test", return_value=False))
    mock_windll = stack.enter_context(patch.object(dashboard_actions.ctypes, "windll", create=True))
    mock_windll.kernel32.SetThreadExecutionState.return_value = 1
    return mock_windll


def _enter_dpms_patches(stack: ExitStack, send_ret: int = 1) -> Tuple[MagicMock, MagicMock, MagicMock]:
    """Patch DPMS sleep, ctypes.windll.user32.SendMessageW, and win32gui fallback."""
    m_sleep = stack.enter_context(patch.object(monitor_power.time, "sleep"))
    m_windll = stack.enter_context(patch.object(monitor_power.ctypes, "windll", create=True))
    m_windll.user32.SendMessageW.return_value = send_ret
    m_w32gui = stack.enter_context(patch.object(monitor_power, "_dispatch_win32gui_dpms"))
    return m_sleep, m_windll, m_w32gui


class TestKeepAwakeDefaultAndReversible(unittest.TestCase):
    """Verify KEEP_AWAKE_ENABLED default enablement, clear-gate behavior, bridge UI, and kill-switch."""

    def test_keep_awake_enabled_by_default_and_calls_win32_api(self) -> None:
        self.assertIs(dashboard_actions.KEEP_AWAKE_ENABLED, True)
        cfg = SettingsConfig()
        self.assertIs(cfg.features_enabled["keep_awake"], True)
        with ExitStack() as stack:
            mock_windll = _enter_keep_awake_win32_patches(stack)
            res_on = dashboard_actions.set_keep_awake_execution_state(True, config=cfg)
            res_off = dashboard_actions.set_keep_awake_execution_state(False, config=cfg)
        self.assertIs(res_on, True)
        self.assertIs(res_off, True)
        self.assertEqual(
            mock_windll.kernel32.SetThreadExecutionState.call_args_list,
            [call(_AWAKE_FLAGS), call(dashboard_actions.ES_CONTINUOUS)],
        )

    def test_keep_awake_feature_gate_blocks_enable_but_allows_clear_es_continuous(self) -> None:
        disabled_cfg = SettingsConfig()
        disabled_cfg.features_enabled["keep_awake"] = False
        with ExitStack() as stack:
            mock_windll = _enter_keep_awake_win32_patches(stack)
            self.assertIs(dashboard_actions.set_keep_awake_execution_state(True, config=disabled_cfg), False)
            mock_windll.kernel32.SetThreadExecutionState.assert_not_called()
            self.assertIs(dashboard_actions.set_keep_awake_execution_state(False, config=disabled_cfg), True)
            mock_windll.kernel32.SetThreadExecutionState.assert_called_once_with(dashboard_actions.ES_CONTINUOUS)

    def test_keep_awake_reversible_disablement_when_flag_patched_false(self) -> None:
        with ExitStack() as stack:
            stack.enter_context(patch.object(dashboard_actions, "KEEP_AWAKE_ENABLED", False))
            mock_windll = _enter_keep_awake_win32_patches(stack)
            with self.assertLogs("SmartShutdown", level="INFO") as logs:
                res_on = dashboard_actions.set_keep_awake_execution_state(True)
                res_off = dashboard_actions.set_keep_awake_execution_state(False)
        self.assertIs(res_on, False)
        self.assertIs(res_off, False)
        mock_windll.kernel32.SetThreadExecutionState.assert_not_called()
        self.assertIn("[KEEP_AWAKE]", "\n".join(logs.output))
        self.assertIn("temporarily disabled for testing", "\n".join(logs.output))

    def test_coordinator_loops_call_keep_awake_by_default_and_skip_when_patched_false(self) -> None:
        store = HistoryStore(db_path=None)
        try:
            coord = SentinelCoordinator(config=SettingsConfig(execution_mode="Simulation"), dry_run=True, history_store=store)
            with ExitStack() as stack:
                mock_windll = _enter_keep_awake_win32_patches(stack)
                stack.enter_context(patch.object(coord._telemetry_collector, "sample", return_value={}))
                stack.enter_context(patch.object(coord, "_poll_ai_state", return_value=None))
                stack.enter_context(patch.object(coord, "step_user_inactivity_check", return_value=False))
                stack.enter_context(patch.object(coord, "_interruptible_sleep", side_effect=lambda *_a: coord._stop_event.set()))
                wrap_wake = stack.enter_context(
                    patch("core.coordinator.set_keep_awake_execution_state", wraps=dashboard_actions.set_keep_awake_execution_state)
                )
                coord._background_run_loop(0.01)
                self.assertEqual(wrap_wake.call_args_list, [call(True), call(False)])
                coord._stop_event.clear()
                run_coordinator_background_loop(coord, 0.01, dashboard_actions.set_keep_awake_execution_state)
                self.assertEqual(
                    mock_windll.kernel32.SetThreadExecutionState.call_args_list,
                    [call(_AWAKE_FLAGS), call(dashboard_actions.ES_CONTINUOUS)] * 2,
                )
                mock_windll.kernel32.SetThreadExecutionState.reset_mock()
                coord._stop_event.clear()
                stack.enter_context(patch.object(dashboard_actions, "KEEP_AWAKE_ENABLED", False))
                run_coordinator_background_loop(coord, 0.01, dashboard_actions.set_keep_awake_execution_state)
                mock_windll.kernel32.SetThreadExecutionState.assert_not_called()
        finally:
            store.close()

    def test_bridge_exec_keep_awake_active_by_default_and_reversible(self) -> None:
        app = _make_bridge_app("keep_awake")
        with ExitStack() as stack:
            mock_windll = _enter_keep_awake_win32_patches(stack)
            dashboard_action_bridge._exec_keep_awake(app)
            self.assertIs(app._keep_awake_active, True)
            app.coordinator.set_paused.assert_called_once_with(True)
            self.assertIs(app.dashboard_view.set_custom_action.call_args.kwargs["active"], True)
            mock_windll.kernel32.SetThreadExecutionState.assert_called_once_with(_AWAKE_FLAGS)

            dashboard_action_bridge.execute_custom_dashboard_action(app)
            self.assertIs(app._keep_awake_active, False)
            app.coordinator.set_paused.assert_called_with(False)
            self.assertIs(app.dashboard_view.set_custom_action.call_args.kwargs["active"], False)
            self.assertEqual(
                mock_windll.kernel32.SetThreadExecutionState.call_args_list,
                [call(_AWAKE_FLAGS), call(dashboard_actions.ES_CONTINUOUS)],
            )

            mock_windll.kernel32.SetThreadExecutionState.reset_mock()
            app.coordinator.set_paused.reset_mock()
            app._keep_awake_active = True
            stack.enter_context(patch.object(dashboard_actions, "KEEP_AWAKE_ENABLED", False))
            dashboard_action_bridge._exec_keep_awake(app)
            self.assertIs(app._keep_awake_active, False)
            app.coordinator.set_paused.assert_not_called()
            app.terminal.append_log.assert_called_with("Keep Awake is temporarily disabled for testing.", "warn")
            mock_windll.kernel32.SetThreadExecutionState.assert_not_called()

    def test_sync_and_exec_release_active_keep_awake_when_feature_disabled(self) -> None:
        app = _make_bridge_app("keep_awake")
        app.config.features_enabled["keep_awake"] = False
        app._keep_awake_active = True
        with ExitStack() as stack:
            mock_windll = _enter_keep_awake_win32_patches(stack)
            dashboard_action_bridge.sync_dashboard_action_button(app)
            self.assertIs(app._keep_awake_active, False)
            self.assertIs(app.dashboard_view.set_custom_action.call_args.kwargs["active"], False)
            mock_windll.kernel32.SetThreadExecutionState.assert_called_once_with(dashboard_actions.ES_CONTINUOUS)

            mock_windll.kernel32.SetThreadExecutionState.reset_mock()
            app._keep_awake_active = True
            dashboard_action_bridge._exec_keep_awake(app)
            self.assertIs(app._keep_awake_active, False)
            self.assertIs(app.dashboard_view.set_custom_action.call_args.kwargs["active"], False)
            mock_windll.kernel32.SetThreadExecutionState.assert_called_once_with(dashboard_actions.ES_CONTINUOUS)

    def test_sync_switching_away_from_keep_awake_releases_state_respecting_flag(self) -> None:
        app = _make_bridge_app("keep_awake")
        app.config.dashboard_custom_button_action = "timer_only"
        app._keep_awake_active = True
        with ExitStack() as stack:
            mock_windll = _enter_keep_awake_win32_patches(stack)
            mock_set_wake = stack.enter_context(
                patch("gui.dashboard_action_bridge.set_keep_awake_execution_state", wraps=dashboard_actions.set_keep_awake_execution_state)
            )
            dashboard_action_bridge.sync_dashboard_action_button(app)
            self.assertIs(app._keep_awake_active, False)
            self.assertEqual(app.dashboard_view.set_custom_action.call_args.args[0].key, "timer_only")
            mock_set_wake.assert_called_once_with(False)
            mock_windll.kernel32.SetThreadExecutionState.assert_called_once_with(dashboard_actions.ES_CONTINUOUS)

            mock_windll.kernel32.SetThreadExecutionState.reset_mock()
            mock_set_wake.reset_mock()
            app._keep_awake_active = True
            stack.enter_context(patch.object(dashboard_actions, "KEEP_AWAKE_ENABLED", False))
            dashboard_action_bridge.sync_dashboard_action_button(app)
            self.assertIs(app._keep_awake_active, False)
            mock_set_wake.assert_not_called()
            mock_windll.kernel32.SetThreadExecutionState.assert_not_called()


class TestDpmsDefaultEnabledAndReversible(unittest.TestCase):
    """Verify MONITOR_DPMS_ENABLED default-on behavior, feature gating, caller safety, and reversibility."""

    def test_dpms_enabled_by_default_dispatches_and_records_history(self) -> None:
        self.assertIs(monitor_power.MONITOR_DPMS_ENABLED, True)
        cfg = SettingsConfig()
        self.assertIs(cfg.features_enabled["toggle_monitor"], True)
        store = HistoryStore(db_path=None)
        try:
            with ExitStack() as stack:
                m_sleep, m_windll, m_w32gui = _enter_dpms_patches(stack)
                with self.assertLogs("SmartShutdown", level="INFO") as logs:
                    ok = monitor_power.toggle_monitor_power_off(history_store=store, source="dpms", config=cfg)
            self.assertIs(ok, True)
            m_sleep.assert_called_once_with(monitor_power.DEFAULT_SETTLE_DELAY_SEC)
            m_windll.user32.SendMessageW.assert_called_once_with(
                monitor_power.HWND_BROADCAST,
                monitor_power.WM_SYSCOMMAND,
                monitor_power.SC_MONITORPOWER,
                monitor_power.MONITOR_OFF,
            )
            m_w32gui.assert_not_called()
            self.assertIn("[DPMS]", "\n".join(logs.output))
            events = store.get_events()
            self.assertEqual(len(events), 1)
            self.assertEqual((events[0]["event_code"], events[0]["status"]), ("monitor_power_off", "dispatched"))
        finally:
            store.close()

    def test_dpms_feature_gate_and_reversible_when_flag_patched_false(self) -> None:
        disabled_cfg = SettingsConfig()
        disabled_cfg.features_enabled["toggle_monitor"] = False
        store = HistoryStore(db_path=None)
        try:
            with ExitStack() as stack:
                m_sleep, m_windll, m_w32gui = _enter_dpms_patches(stack)
                with self.assertLogs("SmartShutdown", level="WARNING") as gate_logs:
                    ok_gate = monitor_power.toggle_monitor_power_off(history_store=store, source="dpms", config=disabled_cfg)
                self.assertIs(ok_gate, False)
                self.assertIn("[FEATURE_GATE]", "\n".join(gate_logs.output))

                stack.enter_context(patch.object(monitor_power, "MONITOR_DPMS_ENABLED", False))
                with self.assertLogs("SmartShutdown", level="INFO") as flag_logs:
                    ok_flag = monitor_power.toggle_monitor_power_off(history_store=store, source="dpms")
                self.assertIs(ok_flag, False)
                self.assertIn("[DPMS]", "\n".join(flag_logs.output))
            m_sleep.assert_not_called()
            m_windll.user32.SendMessageW.assert_not_called()
            m_w32gui.assert_not_called()
            self.assertEqual(store.get_events(), [])
        finally:
            store.close()

    def test_bridge_exec_toggle_monitor_enabled_by_default_and_reversible(self) -> None:
        store = HistoryStore(db_path=None)
        try:
            app = _make_bridge_app("toggle_monitor", history_store=store)
            app._dpms_source = "tray"
            with ExitStack() as stack:
                m_sleep, m_windll, m_w32gui = _enter_dpms_patches(stack)
                dashboard_action_bridge._exec_toggle_monitor(app)
            m_sleep.assert_called_once_with(monitor_power.DEFAULT_SETTLE_DELAY_SEC)
            m_windll.user32.SendMessageW.assert_called_once()
            m_w32gui.assert_not_called()
            self.assertEqual(app._dpms_source, "gui")
            app.terminal.append_log.assert_called_once_with("Displays powered off.", "info")
            events = store.get_events()
            self.assertEqual(len(events), 1)
            self.assertEqual((events[0]["event_code"], events[0]["source"]), ("monitor_power_off", "tray"))

            app._dpms_source = "tray"
            app.terminal.append_log.reset_mock()
            app.config.features_enabled["toggle_monitor"] = False
            with ExitStack() as stack:
                m_sleep, m_windll, m_w32gui = _enter_dpms_patches(stack)
                dashboard_action_bridge._exec_toggle_monitor(app)
            m_sleep.assert_not_called()
            m_windll.user32.SendMessageW.assert_not_called()
            app.terminal.append_log.assert_called_once_with(
                "Toggle Monitor (DPMS) is disabled in Settings > Features.", "warn"
            )
            self.assertEqual(len(store.get_events()), 1)
            app.config.features_enabled["toggle_monitor"] = True

            app._dpms_source = "tray"
            app.terminal.append_log.reset_mock()
            with ExitStack() as stack:
                stack.enter_context(patch.object(monitor_power, "MONITOR_DPMS_ENABLED", False))
                m_sleep, m_windll, m_w32gui = _enter_dpms_patches(stack)
                dashboard_action_bridge._exec_toggle_monitor(app)
            m_sleep.assert_not_called()
            m_windll.user32.SendMessageW.assert_not_called()
            m_w32gui.assert_not_called()
            self.assertEqual(app._dpms_source, "gui")
            app.terminal.append_log.assert_called_once_with(
                "Monitor power-off (DPMS) is temporarily disabled for testing.", "warn"
            )
            self.assertEqual(len(store.get_events()), 1)
        finally:
            store.close()

    def test_system_tray_dispatch_toggle_monitor_enabled_and_reversible(self) -> None:
        app_stub = _make_bridge_app("toggle_monitor")
        app_stub._on_toggle_monitor_clicked = lambda: dashboard_action_bridge._exec_toggle_monitor(app_stub)
        with ExitStack() as stack:
            m_sleep, m_windll, m_w32gui = _enter_dpms_patches(stack)
            system_tray._dispatch_toggle_monitor(app_stub)
            self.assertEqual(app_stub._dpms_source, "gui")
            app_stub.terminal.append_log.assert_called_once_with("Displays powered off.", "info")
            m_sleep.assert_called_once_with(monitor_power.DEFAULT_SETTLE_DELAY_SEC)
            m_windll.user32.SendMessageW.assert_called_once()

            m_sleep.reset_mock(); m_windll.user32.SendMessageW.reset_mock()
            system_tray._dispatch_toggle_monitor(SimpleNamespace())
            m_sleep.assert_called_once_with(monitor_power.DEFAULT_SETTLE_DELAY_SEC)
            m_windll.user32.SendMessageW.assert_called_once()
            m_w32gui.assert_not_called()

            m_sleep.reset_mock(); m_windll.user32.SendMessageW.reset_mock()
            app_stub.terminal.append_log.reset_mock()
            app_stub.config.features_enabled["toggle_monitor"] = False
            system_tray._dispatch_toggle_monitor(app_stub)
            m_sleep.assert_not_called()
            m_windll.user32.SendMessageW.assert_not_called()
            app_stub.config.features_enabled["toggle_monitor"] = True

            stack.enter_context(patch.object(monitor_power, "MONITOR_DPMS_ENABLED", False))
            system_tray._dispatch_toggle_monitor(app_stub)
            self.assertEqual(app_stub._dpms_source, "gui")
            app_stub.terminal.append_log.assert_called_once_with(
                "Monitor power-off (DPMS) is temporarily disabled for testing.", "warn"
            )
            with self.assertLogs("SmartShutdown", level="INFO") as logs:
                system_tray._dispatch_toggle_monitor(SimpleNamespace())
            m_sleep.assert_not_called()
            m_windll.user32.SendMessageW.assert_not_called()
            m_w32gui.assert_not_called()
            self.assertIn("[SYSTEM_TRAY]", "\n".join(logs.output))

    def test_dashboard_view_handle_toggle_monitor_fallback_enabled_and_reversible(self) -> None:
        root = tk.Tk()
        root.withdraw()
        root.attributes("-alpha", 0.0)
        try:
            dash = DashboardView(root)
            self.assertIsNone(dash.on_custom_action)
            self.assertIsNone(dash.on_toggle_monitor)
            with ExitStack() as stack:
                m_sleep, m_windll, m_w32gui = _enter_dpms_patches(stack)
                with self.assertLogs("SmartShutdown", level="INFO") as logs:
                    dash._handle_toggle_monitor()
            m_sleep.assert_called_once_with(monitor_power.DEFAULT_SETTLE_DELAY_SEC)
            m_windll.user32.SendMessageW.assert_called_once_with(
                monitor_power.HWND_BROADCAST,
                monitor_power.WM_SYSCOMMAND,
                monitor_power.SC_MONITORPOWER,
                monitor_power.MONITOR_OFF,
            )
            m_w32gui.assert_not_called()
            self.assertIn("[DPMS]", "\n".join(logs.output))

            with ExitStack() as stack:
                stack.enter_context(patch.object(monitor_power, "MONITOR_DPMS_ENABLED", False))
                m_sleep, m_windll, m_w32gui = _enter_dpms_patches(stack)
                with self.assertLogs("SmartShutdown", level="INFO") as logs:
                    dash._handle_toggle_monitor()
            m_sleep.assert_not_called()
            m_windll.user32.SendMessageW.assert_not_called()
            m_w32gui.assert_not_called()
            self.assertIn("[DPMS]", "\n".join(logs.output))
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
