# -*- coding: utf-8 -*-
"""Regression tests for backend audit fixes in core modules."""

import ctypes
import json
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from core import app_closer, input_hook, process_tree
from core.analyzer import AntigravitySessionAnalyzer
from core.config import SettingsConfig
from core.settings_store import migrate_v2_defaults_if_needed
from core.coordinator import SentinelCoordinator
from core.coordinator_monitoring import _run_loop_iteration
from core.feature_registry import get_active_feature_config, set_active_feature_config
from core.history.log_importer import _handle_launcher_or_mode, _handle_power_lines
from core.history.log_parsers import LogImportState
from core.models import LifecycleState
from core.monitoring_registry import DEFAULT_MONITORING_FEATURES, OPTIONAL_MONITOR_KEYS, REQUIRED_MONITOR_KEYS
from core.transcript_sentinel import TranscriptSentinel
from core.waiting_gate import is_interactive_prompt_pending


class _TrackingRLock:
    """Wrapper around threading.RLock that records enter/exit depth."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.acquire_count = 0
        self.depth = 0

    def __enter__(self):
        self._lock.acquire()
        self.acquire_count += 1
        self.depth += 1
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.depth -= 1
        self._lock.release()


class TestAuditCoreFixes(unittest.TestCase):
    def test_process_tree_handles_none_name(self) -> None:
        procs = [
            SimpleNamespace(info={"pid": 101, "name": None}),
            SimpleNamespace(info={"pid": 202, "name": "Antigravity.exe"}),
        ]
        with patch("core.process_tree.psutil.process_iter", return_value=procs):
            self.assertEqual(process_tree.find_antigravity_root_pids(), [202])

    def test_app_closer_handles_none_name(self) -> None:
        procs = [
            SimpleNamespace(info={"pid": 101, "name": None}),
            SimpleNamespace(info={"pid": 202, "name": "Antigravity.exe"}),
        ]
        with patch("core.app_closer.psutil.process_iter", return_value=procs), patch(
            "core.app_closer.get_safeguarded_pids", return_value=set()
        ):
            self.assertTrue(
                app_closer.close_antigravity_cleanly(
                    dry_run=True, force_test_allow=True, enabled=True
                )
            )

    def test_input_hook_sets_get_tick_count64_restype(self) -> None:
        fake_kernel32 = MagicMock()
        fake_kernel32.GetTickCount64.return_value = 0x1_0000_0001
        with patch("core.input_hook._get_kernel32", return_value=fake_kernel32):
            uptime = input_hook.get_system_uptime_ms()
        self.assertEqual(uptime, 0x1_0000_0001)
        self.assertIs(fake_kernel32.GetTickCount64.restype, ctypes.c_uint64)

    def test_analyzer_uses_effective_idle_when_idle_buffer_non_positive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            transcript = Path(tmp) / "transcript.jsonl"
            analyzer = AntigravitySessionAnalyzer(brain_dir=Path(tmp))
            for step_type in ("PLANNER_RESPONSE", "CUSTOM_UNKNOWN"):
                payload = {"type": step_type, "status": "DONE", "step_index": 1, "tool_calls": []}
                transcript.write_text(json.dumps(payload) + "\n", encoding="utf-8")
                now = time.time()
                os.utime(transcript, (now - 5, now - 5))
                for buf in (0, -5):
                    res = analyzer.analyze_transcript(transcript, idle_buffer=buf)
                    self.assertEqual(res["status"], "SETTLING")

    def test_coordinator_state_mutators_acquire_state_lock_without_deadlock(self) -> None:
        coord = SentinelCoordinator(config=SettingsConfig(), dry_run=True)
        tracker = _TrackingRLock()
        coord._state_lock = tracker  # type: ignore[assignment]

        with patch("core.coordinator.shutdown_dispatcher.abort_shutdown"), patch(
            "core.coordinator.shutdown_dispatcher.execute_shutdown", return_value=True
        ), patch.object(coord, "_close_apps_for_shutdown"), patch.object(coord, "_schedule_demo_reset"):
            methods = [
                lambda: coord.set_target_mode("SIMULATION"),
                lambda: coord.toggle_bypass_inhibitors(),
                lambda: coord.start_countdown(15),
                lambda: coord.reset_to_idle(reason="test"),
                lambda: coord.cancel_and_reset(),
                lambda: coord.update_config(SettingsConfig()),
                lambda: coord.force_shutdown_now(),
            ]
            for fn in methods:
                before = tracker.acquire_count
                fn()
                self.assertGreater(tracker.acquire_count, before)
                self.assertEqual(tracker.depth, 0)

    def test_coordinator_releases_lock_only_after_live_dispatch_succeeds(self) -> None:
        events = []

        def _fake_exec(**_kwargs):
            events.append("dispatch")
            return False

        def _fake_release(**_kwargs):
            events.append("release")

        with patch("core.coordinator.release_single_instance_lock", side_effect=_fake_release), patch(
            "core.coordinator.shutdown_dispatcher.execute_shutdown", side_effect=_fake_exec
        ):
            coord = SentinelCoordinator(config=SettingsConfig(execution_mode="Live"), dry_run=False)
            coord._execute_power_sequence("test_fail", force=False)
            self.assertEqual(events, ["dispatch"])

        events.clear()
        with patch("core.coordinator.release_single_instance_lock", side_effect=_fake_release), patch(
            "core.coordinator.shutdown_dispatcher.execute_shutdown",
            side_effect=lambda **_kw: events.append("dispatch") or True,
        ):
            coord = SentinelCoordinator(config=SettingsConfig(execution_mode="Live"), dry_run=False)
            coord._execute_power_sequence("test_ok", force=False)
            self.assertEqual(events, ["dispatch", "release"])

        events.clear()
        with patch("core.coordinator.release_single_instance_lock", side_effect=_fake_release), patch(
            "core.coordinator.shutdown_dispatcher.execute_shutdown",
            side_effect=lambda **_kw: events.append("dispatch") or True,
        ), patch.object(SentinelCoordinator, "_schedule_demo_reset"):
            coord = SentinelCoordinator(config=SettingsConfig(execution_mode="Simulation"), dry_run=True)
            coord._execute_power_sequence("test_dry", force=False)
            self.assertEqual(events, ["dispatch"])

    def test_c01_feature_gate_blocks_before_closing_apps_and_syncs_active_config(self) -> None:
        cfg = SettingsConfig(execution_mode="Live", target_action="Shutdown", features_enabled={"shutdown": False})
        coord = SentinelCoordinator(config=cfg, dry_run=False)
        with patch.object(coord, "_close_apps_for_shutdown") as m_close, patch(
            "core.coordinator.shutdown_dispatcher.execute_shutdown"
        ) as m_exec:
            coord._handle_grace_closing(10)
            coord.force_shutdown_now()
            self.assertFalse(coord._dispatch_power_action())
        m_close.assert_not_called()
        m_exec.assert_not_called()

        new_cfg = SettingsConfig(features_enabled={"sleep": False})
        try:
            coord.update_config(new_cfg)
            self.assertIs(get_active_feature_config(), new_cfg)
        finally:
            set_active_feature_config(None)

    def test_c02_resume_does_not_promote_idle_and_hw_telemetry_uses_lock(self) -> None:
        coord = SentinelCoordinator(config=SettingsConfig(), dry_run=True)
        coord.state = LifecycleState.IDLE_MONITORING
        coord.is_paused = True
        coord.resume_countdown()
        self.assertEqual(coord.state, LifecycleState.IDLE_MONITORING)

        tracker = _TrackingRLock()
        coord._state_lock = tracker  # type: ignore[assignment]
        with patch.object(coord._telemetry_collector, "sample", return_value={"cpu_percent": 12.0}), patch.object(
            coord, "_step_background_state"
        ), patch.object(coord, "_poll_ai_state"):
            _run_loop_iteration(coord)
        self.assertGreater(tracker.acquire_count, 0)
        self.assertEqual(tracker.depth, 0)
        self.assertEqual(coord._last_hw_telemetry.get("cpu_percent"), 12.0)

    def test_h02_live_failed_or_non_terminating_resets_from_shutdown_executed(self) -> None:
        with patch("core.coordinator.release_single_instance_lock"), patch(
            "core.coordinator.shutdown_dispatcher.execute_shutdown", return_value=False
        ):
            coord = SentinelCoordinator(config=SettingsConfig(execution_mode="Live"), dry_run=False)
            coord.state = LifecycleState.SHUTDOWN_EXECUTED
            coord._execute_power_sequence("fail_live", force=False)
            self.assertEqual(coord.state, LifecycleState.IDLE_MONITORING)

        for action in ("Sleep", "Hibernate", "Lock Screen"):
            with patch("core.coordinator.release_single_instance_lock"), patch(
                "core.coordinator.shutdown_dispatcher.execute_shutdown", return_value=True
            ):
                coord = SentinelCoordinator(
                    config=SettingsConfig(execution_mode="Live", target_action=action), dry_run=False
                )
                coord.state = LifecycleState.SHUTDOWN_EXECUTED
                coord._execute_power_sequence("non_term_live", force=False)
                self.assertEqual(coord.state, LifecycleState.IDLE_MONITORING)

    def test_h03_tick_rollover_and_zero_baseline_handled(self) -> None:
        coord = SentinelCoordinator(config=SettingsConfig(), dry_run=True)
        coord.state = LifecycleState.COUNTDOWN_ACTIVE
        coord.baseline_input_tick = 0xFFFFFFF0
        self.assertTrue(coord.check_physical_interrupt(current_tick=0x00000010))

        coord.state = LifecycleState.COUNTDOWN_ACTIVE
        coord.baseline_input_tick = 0
        with patch("core.coordinator.input_hook.get_last_input_tick", return_value=1500):
            self.assertTrue(coord._state_payload()["has_user_input"])
        self.assertTrue(coord.check_physical_interrupt(current_tick=1500))

    def test_h04_null_tool_calls_conv_id_and_large_jsonl_line(self) -> None:
        self.assertFalse(is_interactive_prompt_pending({"tool_calls": None}))
        with tempfile.TemporaryDirectory() as tmp:
            conv_uuid = "11111111-2222-3333-4444-555555555555"
            transcript = Path(tmp) / conv_uuid / ".system_generated" / "logs" / "transcript.jsonl"
            transcript.parent.mkdir(parents=True, exist_ok=True)
            big_text = "x" * 45000
            line = json.dumps({"type": "PLANNER_RESPONSE", "status": "DONE", "step_index": 2, "tool_calls": None, "text": big_text})
            transcript.write_text('{"type":"USER_INPUT","status":"DONE","step_index":1}\n' + line + "\n", encoding="utf-8")

            analyzer = AntigravitySessionAnalyzer(brain_dir=Path(tmp))
            a_res = analyzer.analyze_transcript(transcript, idle_buffer=30)
            self.assertIn(a_res["status"], ("SETTLING", "COMPLETED"))

            sentinel = TranscriptSentinel(brain_dir=Path(tmp))
            s_res = sentinel.evaluate_session(transcript, idle_buffer=30)
            self.assertEqual(s_res["conversation_id"], conv_uuid)
            self.assertIn(s_res["status"], ("SETTLING", "COMPLETED"))

    def test_h07_log_importer_simulation_countdown_zero_not_live(self) -> None:
        st = LogImportState()
        ts_ctx = ("2026-12-06 00:10:00", 1796515800.0)
        _handle_launcher_or_mode(st, ts_ctx, "[COORDINATOR] Mode -> Simulation (dry_run=True)")
        _handle_power_lines(st, ts_ctx, "[COORDINATOR] Countdown 00:00! Dispatching power action.")
        power_evs = [e for e in st.events if e.event_code != "mode_changed"]
        self.assertEqual(len(power_evs), 1)
        self.assertTrue(power_evs[0].is_dry_run)
        self.assertNotEqual(power_evs[0].event_code, "shutdown_executed")

    def test_v201_default_settings_contract(self) -> None:
        for cfg in (SettingsConfig(), SettingsConfig.from_dict({})):
            self.assertFalse(cfg.show_native_titlebar)
            self.assertEqual(cfg.startup_hud_style, "circle_mini")
            self.assertTrue(cfg.timer_only_mini_transparent)
            self.assertFalse(cfg.timer_only_fullscreen_transparent)
            for k in REQUIRED_MONITOR_KEYS:
                self.assertTrue(cfg.monitoring_features[k], k)
                self.assertTrue(DEFAULT_MONITORING_FEATURES[k], k)
            for k in OPTIONAL_MONITOR_KEYS:
                self.assertFalse(cfg.monitoring_features[k], k)
                self.assertFalse(DEFAULT_MONITORING_FEATURES[k], k)

    def test_v202_monitoring_ui_defaults_and_user_settings_migration(self) -> None:
        import logging
        import tkinter as tk
        from gui.components.settings_view import SettingsView

        root = tk.Tk()
        root.withdraw()
        try:
            view = SettingsView(root, config=SettingsConfig())
            for k in REQUIRED_MONITOR_KEYS:
                self.assertTrue(view.var_monitoring[k].get(), k)
            for k in OPTIONAL_MONITOR_KEYS:
                self.assertFalse(view.var_monitoring[k].get(), k)
            view.destroy()
        finally:
            root.destroy()

        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "smart_shutdown_settings.json"
            stale = {
                "show_native_titlebar": True,
                "startup_hud_style": "compact",
                "timer_only_mini_transparent": False,
                "timer_only_fullscreen_transparent": True,
                "monitoring_features": {k: True for k in (*REQUIRED_MONITOR_KEYS, *OPTIONAL_MONITOR_KEYS)},
            }
            migrated = migrate_v2_defaults_if_needed(
                p, stale, DEFAULT_MONITORING_FEATURES, logging.getLogger("SmartShutdown"), check_test_guard=False
            )
            self.assertFalse(migrated["show_native_titlebar"])
            self.assertEqual(migrated["startup_hud_style"], "circle_mini")
            self.assertTrue(migrated["timer_only_mini_transparent"])
            self.assertFalse(migrated["timer_only_fullscreen_transparent"])
            for k in OPTIONAL_MONITOR_KEYS:
                self.assertFalse(migrated["monitoring_features"][k], k)


if __name__ == "__main__":
    unittest.main()
