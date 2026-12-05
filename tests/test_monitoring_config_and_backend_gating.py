# -*- coding: utf-8 -*-
"""
tests.test_monitoring_config_and_backend_gating: Phase 1 QA verification suite for
monitoring_registry, SettingsConfig schema & DEC-03, SettingsWindow/SettingsDeck
preservation, zero-execution spy mocks, and SentinelCoordinator zero-inhibition gating.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import ExitStack
from types import SimpleNamespace
import tkinter as tk
import unittest
from unittest.mock import patch

import core
from core import (
    DEFAULT_MONITORING_FEATURES as CORE_DEFAULT_FEATURES,
    MONITORING_FEATURE_SPECS as CORE_SPECS,
    is_monitor_enabled as core_is_monitor_enabled,
    resolve_enabled_monitors as core_resolve_enabled_monitors,
)
from core.config import SettingsConfig
from core.coordinator import AntiGravityAIState, LifecycleState, SentinelCoordinator
from core.coordinator_helpers import evaluate_waiting_gates
from core.monitoring_registry import (
    DEFAULT_MONITORING_FEATURES,
    MONITORING_FEATURE_SPECS,
    MONITORING_KEYS,
    OPTIONAL_MONITOR_KEYS,
    REQUIRED_MONITOR_KEYS,
    THERMAL_CONSUMER_KEYS,
    normalize_monitoring_features,
    should_poll_thermals,
)
from core.system_metrics import (
    collect_system_metrics,
    sample_battery_metrics,
    sample_disk_metrics,
    sample_ram_metrics,
    sample_uptime_seconds,
)
from core.telemetry_collector import TelemetryCollector, evaluate_hardware_block
from core.thermal_sensors import collect_thermal_metrics
import core.waiting_gate as waiting_gate
from gui.components.settings_deck import SettingsDeck
from gui.settings_window import SettingsWindow


def _enter_probe_spies(stack: ExitStack) -> dict:
    """Attach hermetic spy mocks on every hardware, OS, audio, tree, and thermal probe."""
    net_obj = SimpleNamespace(bytes_recv=1024, bytes_sent=512)
    vm_obj = SimpleNamespace(percent=55.0, used=8 * 1024 ** 3, total=16 * 1024 ** 3)
    du_obj = SimpleNamespace(percent=40.0, used=100 * 1024 ** 3, total=250 * 1024 ** 3)
    bat_obj = SimpleNamespace(percent=82.0, power_plugged=True)
    therm_vals = {f"{k}_temp_c": 45.0 + i for i, k in enumerate(THERMAL_CONSUMER_KEYS)}
    patches = {
        "cpu": patch("core.telemetry_collector.psutil.cpu_percent", return_value=24.5),
        "net": patch("core.telemetry_collector.psutil.net_io_counters", return_value=net_obj),
        "audio": patch("core.audio.is_audio_stream_active", return_value=True),
        "tree": patch(
            "core.process_tree.get_process_tree_telemetry",
            return_value={"active_pids": [101], "worker_count": 1, "memory_mb": 128, "is_tree_busy": True},
        ),
        "ram_fn": patch("core.system_metrics.sample_ram_metrics", wraps=sample_ram_metrics),
        "vm": patch("core.system_metrics.psutil.virtual_memory", return_value=vm_obj),
        "disk_fn": patch("core.system_metrics.sample_disk_metrics", wraps=sample_disk_metrics),
        "du": patch("core.system_metrics.psutil.disk_usage", return_value=du_obj),
        "gpu": patch("core.system_metrics.GpuProbe.probe", return_value={"gpu_percent": 33.0, "gpu_temp_c": 58.0}),
        "igpu": patch("core.system_metrics.IGpuProbe.probe", return_value={"igpu_percent": 22.0, "igpu_temp_c": 51.0}),
        "bat_fn": patch("core.system_metrics.sample_battery_metrics", wraps=sample_battery_metrics),
        "bat": patch("core.system_metrics.psutil.sensors_battery", return_value=bat_obj),
        "uptime_fn": patch("core.system_metrics.sample_uptime_seconds", wraps=sample_uptime_seconds),
        "boot": patch("core.system_metrics.psutil.boot_time", return_value=1000.0),
        "therm_fn": patch("core.system_metrics.collect_thermal_metrics", wraps=collect_thermal_metrics),
        "therm": patch("core.thermal_sensors.ThermalProbe.probe", return_value=therm_vals),
    }
    return {name: stack.enter_context(cm) for name, cm in patches.items()}


def _reset_spies(spies: dict) -> None:
    """Reset call counts on all spy mocks (e.g. after TelemetryCollector.__init__)."""
    for mock_obj in spies.values():
        mock_obj.reset_mock()


def _make_coord(stack: ExitStack, cfg: SettingsConfig) -> tuple:
    """Create a hermetic SentinelCoordinator with mocked OS input hook, tree, AI, and store."""
    mocks = {
        "tick": stack.enter_context(patch("core.coordinator.input_hook.get_last_input_tick", return_value=100)),
        "idle": stack.enter_context(patch("core.coordinator.input_hook.is_user_idle", return_value=True)),
        "tree_busy": stack.enter_context(patch("core.coordinator.process_tree.is_process_tree_busy", return_value=True)),
        "sentinel": stack.enter_context(patch("core.coordinator.TranscriptSentinel")),
        "store": stack.enter_context(patch("core.coordinator.get_runtime_history_store", return_value=None)),
    }
    mocks["sentinel"].return_value.evaluate_all.return_value = {
        "all_completed": False, "active_count": 2, "subagent_count": 1, "waiting_count": 0, "sessions": [],
    }
    coord = SentinelCoordinator(config=cfg, dry_run=True)
    return coord, mocks


class TestMonitoringRegistryAndConfig(unittest.TestCase):
    """Battery 1: 14-feature registry, normalization, config schema, DEC-03, and UI config preservation."""

    def test_registry_13_specs_and_core_exports(self) -> None:
        self.assertEqual(len(MONITORING_FEATURE_SPECS), 14)
        self.assertEqual(len(MONITORING_KEYS), 14)
        self.assertEqual(REQUIRED_MONITOR_KEYS, ("inactivity", "ai", "tree", "cpu", "net", "audio"))
        self.assertEqual(OPTIONAL_MONITOR_KEYS, ("ram", "disk", "gpu", "igpu", "battery", "mobo", "uptime", "thermals"))
        self.assertEqual(THERMAL_CONSUMER_KEYS, ("cpu", "disk", "gpu", "igpu", "battery", "mobo"))
        self.assertEqual(len(DEFAULT_MONITORING_FEATURES), 14)
        self.assertTrue(all(DEFAULT_MONITORING_FEATURES[k] for k in REQUIRED_MONITOR_KEYS))
        self.assertFalse(any(DEFAULT_MONITORING_FEATURES[k] for k in OPTIONAL_MONITOR_KEYS))

        by_key = {spec.key: spec for spec in MONITORING_FEATURE_SPECS}
        self.assertTrue(by_key["inactivity"].locked)
        for key in MONITORING_KEYS:
            if key != "inactivity":
                self.assertFalse(by_key[key].locked)
        self.assertTrue(by_key["igpu"].in_dashboard and by_key["igpu"].in_telemetry)
        self.assertFalse(by_key["mobo"].in_dashboard)
        self.assertTrue(by_key["mobo"].in_telemetry)
        self.assertFalse(by_key["thermals"].in_dashboard)
        self.assertFalse(by_key["thermals"].in_telemetry)

        self.assertIs(CORE_SPECS, MONITORING_FEATURE_SPECS)
        self.assertEqual(CORE_DEFAULT_FEATURES, DEFAULT_MONITORING_FEATURES)
        self.assertTrue(core_is_monitor_enabled(None, "inactivity"))
        self.assertEqual(len(core_resolve_enabled_monitors(None)), 14)
        self.assertIn("MONITORING_FEATURE_SPECS", core.__all__)

    def test_normalize_and_settings_config_persistence(self) -> None:
        norm = normalize_monitoring_features({"inactivity": False, "gpu": False, "thermals": 0})
        self.assertTrue(norm["inactivity"])
        self.assertFalse(norm["gpu"])
        self.assertFalse(norm["thermals"])
        self.assertFalse(norm["ram"])
        self.assertTrue(norm["cpu"])
        self.assertEqual(len(norm), 14)

        raw = {"monitoring_features": {"inactivity": False, "ram": False, "mobo": False}}
        cfg = SettingsConfig.from_dict(raw)
        self.assertTrue(cfg.monitoring_features["inactivity"])
        self.assertFalse(cfg.monitoring_features["ram"])
        self.assertFalse(cfg.monitoring_features["mobo"])
        self.assertTrue(cfg.monitoring_features["cpu"])

        dumped = cfg.to_dict()
        rehydrated = SettingsConfig.from_dict(dumped)
        self.assertEqual(rehydrated.monitoring_features, cfg.monitoring_features)

        cfg.monitoring_features["inactivity"] = False
        cfg.clamp()
        self.assertTrue(cfg.monitoring_features["inactivity"])

    def test_dec03_audio_compatibility(self) -> None:
        cfg_dis = SettingsConfig(
            audio_inhibit_enabled=True,
            monitoring_features={**DEFAULT_MONITORING_FEATURES, "audio": False},
        )
        cfg_dis.clamp()
        self.assertFalse(cfg_dis.monitoring_features["audio"])
        self.assertFalse(cfg_dis.audio_inhibit_enabled)

        cfg_from = SettingsConfig.from_dict({"audio_inhibit_enabled": True, "monitoring_features": {"audio": False}})
        self.assertFalse(cfg_from.monitoring_features["audio"])
        self.assertFalse(cfg_from.audio_inhibit_enabled)

        cfg_legacy = SettingsConfig(audio_inhibit_enabled=False)
        cfg_legacy.clamp()
        self.assertFalse(cfg_legacy.audio_inhibit_enabled)
        self.assertTrue(cfg_legacy.monitoring_features["audio"])

        cfg_legacy_dict = SettingsConfig.from_dict({"audio_inhibit_enabled": False})
        self.assertFalse(cfg_legacy_dict.audio_inhibit_enabled)
        self.assertTrue(cfg_legacy_dict.monitoring_features["audio"])

    def test_settings_window_and_deck_preserve_monitoring_features(self) -> None:
        custom = {**DEFAULT_MONITORING_FEATURES, "gpu": False, "thermals": False, "net": False}
        cfg = SettingsConfig(monitoring_features=custom)
        sw = SettingsWindow(config=cfg)
        try:
            sw.withdraw()
            got_sw = sw.get_config()
            self.assertFalse(got_sw.monitoring_features["gpu"])
            self.assertFalse(got_sw.monitoring_features["thermals"])
            self.assertFalse(got_sw.monitoring_features["net"])
            self.assertTrue(got_sw.monitoring_features["inactivity"])
        finally:
            sw.destroy()

        root = tk.Tk()
        try:
            root.withdraw()
            deck = SettingsDeck(root, config=cfg)
            got_deck = deck.get_config()
            self.assertEqual(got_deck.monitoring_features, got_sw.monitoring_features)
        finally:
            root.destroy()


class TestZeroExecutionSpyGating(unittest.TestCase):
    """Battery 2: Strict zero-call spy verification across TelemetryCollector & system_metrics."""

    def test_collector_sample_zero_calls_for_disabled_monitors(self) -> None:
        with ExitStack() as stack:
            spies = _enter_probe_spies(stack)
            collector = TelemetryCollector()
            all_off = {k: False for k in MONITORING_KEYS if k != "inactivity"}
            cfg = SettingsConfig(monitoring_features=all_off)
            _reset_spies(spies)

            snap = collector.sample(cfg)
            for name in ("cpu", "net", "audio", "tree", "ram_fn", "vm", "disk_fn", "du",
                         "gpu", "igpu", "bat_fn", "bat", "uptime_fn", "boot", "therm_fn", "therm"):
                spies[name].assert_not_called()

            self.assertIsNone(collector._prev_net)
            self.assertEqual(snap["cpu_percent"], 0.0)
            self.assertEqual(snap["net_total_kb"], 0.0)
            self.assertFalse(snap["audio_active"])
            self.assertFalse(snap["audio_inhibit_enabled"])
            self.assertEqual(snap["worker_count"], 0)
            self.assertFalse(snap["is_tree_busy"])
            self.assertEqual(snap["ram_percent"], 0.0)
            self.assertEqual(snap["disk_percent"], 0.0)
            self.assertIsNone(snap["gpu_percent"])
            self.assertIsNone(snap["igpu_percent"])
            self.assertIsNone(snap["battery_percent"])
            self.assertEqual(snap["uptime_sec"], 0)
            self.assertTrue(all(snap[f"{k}_temp_c"] is None for k in THERMAL_CONSUMER_KEYS))

    def test_collector_skips_system_metrics_when_optional_and_thermals_off(self) -> None:
        with ExitStack() as stack:
            _enter_probe_spies(stack)
            collector = TelemetryCollector()
            with patch("core.telemetry_collector.collect_system_metrics") as sys_spy:
                feats = {**DEFAULT_MONITORING_FEATURES, "ram": False, "disk": False, "gpu": False,
                         "igpu": False, "battery": False, "mobo": False, "uptime": False, "thermals": False}
                snap = collector.sample(SettingsConfig(monitoring_features=feats))
                sys_spy.assert_not_called()
                self.assertEqual(snap["cpu_percent"], 24.5)
                self.assertTrue(snap["audio_active"])

    def test_collect_system_metrics_zero_calls_per_monitor_and_temp_stripping(self) -> None:
        with ExitStack() as stack:
            spies = _enter_probe_spies(stack)
            cases = [
                ("ram", ("ram_fn", "vm")),
                ("disk", ("disk_fn", "du")),
                ("gpu", ("gpu",)),
                ("igpu", ("igpu",)),
                ("battery", ("bat_fn", "bat")),
                ("uptime", ("uptime_fn", "boot")),
                ("thermals", ("therm_fn", "therm")),
            ]
            all_on = {k: True for k in MONITORING_KEYS}
            for disabled_key, mock_names in cases:
                with self.subTest(disabled=disabled_key):
                    _reset_spies(spies)
                    feats = {**all_on, disabled_key: False}
                    res = collect_system_metrics(enabled_features=feats)
                    for name in mock_names:
                        spies[name].assert_not_called()
                    if disabled_key == "thermals":
                        self.assertTrue(all(res[f"{k}_temp_c"] is None for k in THERMAL_CONSUMER_KEYS))

            _reset_spies(spies)
            partial = {**all_on, "disk": False, "gpu": False, "igpu": False, "battery": False, "mobo": False}
            res = collect_system_metrics(enabled_features=partial)
            spies["therm"].assert_called_once()
            self.assertIsNotNone(res["cpu_temp_c"])
            for hidden_owner in ("disk", "gpu", "igpu", "battery", "mobo"):
                self.assertIsNone(res[f"{hidden_owner}_temp_c"])

    def test_should_poll_thermals_and_all_consumers_disabled_zero_calls(self) -> None:
        self.assertFalse(should_poll_thermals({"thermals": False, "cpu": True, "gpu": True}))
        no_consumers = {**DEFAULT_MONITORING_FEATURES, "thermals": True,
                        "cpu": False, "disk": False, "gpu": False, "igpu": False, "battery": False, "mobo": False}
        self.assertFalse(should_poll_thermals(no_consumers))
        self.assertTrue(should_poll_thermals({**no_consumers, "igpu": True}))
        self.assertTrue(should_poll_thermals({**no_consumers, "mobo": True}))

        with ExitStack() as stack:
            spies = _enter_probe_spies(stack)
            _reset_spies(spies)
            res = collect_system_metrics(enabled_features=no_consumers)
            spies["therm_fn"].assert_not_called()
            spies["therm"].assert_not_called()
            self.assertTrue(all(res[f"{k}_temp_c"] is None for k in THERMAL_CONSUMER_KEYS))
            igpu_only = {**no_consumers, "igpu": True}
            res_igpu = collect_system_metrics(enabled_features=igpu_only)
            spies["therm"].assert_not_called()
            self.assertEqual(res_igpu["igpu_temp_c"], 51.0)


class TestZeroInhibitionAndCoordinatorGating(unittest.TestCase):
    """Battery 3: Zero-inhibition guarantees and SentinelCoordinator gating & scrubbing."""

    def test_evaluate_hardware_block_zero_inhibition(self) -> None:
        hot_hw = {"cpu_percent": 99.0, "net_total_kb": 9500.0, "audio_active": True}
        cfg_all_off = SettingsConfig(monitoring_features={**DEFAULT_MONITORING_FEATURES, "cpu": False, "net": False, "audio": False})
        self.assertIsNone(evaluate_hardware_block(hot_hw, cfg_all_off))

        cfg_audio_only = SettingsConfig(
            audio_inhibit_enabled=True,
            monitoring_features={**DEFAULT_MONITORING_FEATURES, "cpu": False, "net": False, "audio": True},
        )
        self.assertEqual(evaluate_hardware_block(hot_hw, cfg_audio_only), "audio_active")

        cfg_legacy_audio_off = SettingsConfig(
            audio_inhibit_enabled=False,
            monitoring_features={**DEFAULT_MONITORING_FEATURES, "cpu": False, "net": False},
        )
        self.assertIsNone(evaluate_hardware_block(hot_hw, cfg_legacy_audio_off))

        cfg_cpu_only = SettingsConfig(monitoring_features={**DEFAULT_MONITORING_FEATURES, "net": False, "audio": False})
        self.assertEqual(evaluate_hardware_block(hot_hw, cfg_cpu_only), "hardware_busy")

        cfg_net_only = SettingsConfig(monitoring_features={**DEFAULT_MONITORING_FEATURES, "cpu": False, "audio": False})
        self.assertEqual(evaluate_hardware_block(hot_hw, cfg_net_only), "hardware_busy")

    def test_coordinator_ai_and_waiting_gate_zero_calls(self) -> None:
        cfg = SettingsConfig(monitoring_features={**DEFAULT_MONITORING_FEATURES, "ai": False, "tree": False})
        with ExitStack() as stack:
            coord, mocks = _make_coord(stack, cfg)
            eval_res = coord.step_ai_evaluation()
            self.assertEqual(eval_res["status"], "READY_COUNTDOWN")
            self.assertEqual(coord.state, LifecycleState.COUNTDOWN_ACTIVE)
            self.assertEqual(coord.ai_state, AntiGravityAIState.READY.value)
            mocks["sentinel"].assert_not_called()
            mocks["sentinel"].return_value.evaluate_all.assert_not_called()

            coord._poll_ai_state()
            mocks["sentinel"].assert_not_called()

            with patch.object(waiting_gate, "evaluate_waiting_state") as gate_spy:
                res = evaluate_waiting_gates(coord, {"sessions": [{"status": "WAITING_USER"}]}, waiting_gate)
                self.assertIsNone(res)
                gate_spy.assert_not_called()

            blocker = coord._evaluate_system_blockers({"active_count": 4, "sessions": []})
            self.assertIsNone(blocker)
            mocks["tree_busy"].assert_not_called()

    def test_coordinator_process_tree_and_blocker_gating(self) -> None:
        cfg_tree_off = SettingsConfig(monitoring_features={**DEFAULT_MONITORING_FEATURES, "tree": False, "ai": False})
        with ExitStack() as stack:
            coord, mocks = _make_coord(stack, cfg_tree_off)
            coord._last_hw_telemetry = {"cpu_percent": 95.0, "net_total_kb": 5000.0, "audio_active": True}
            coord.config.monitoring_features.update({"cpu": False, "net": False, "audio": False})
            coord.config.clamp()
            self.assertIsNone(coord._evaluate_system_blockers({"active_count": 3, "sessions": []}))
            mocks["tree_busy"].assert_not_called()

        cfg_tree_on = SettingsConfig(monitoring_features={**DEFAULT_MONITORING_FEATURES, "tree": True})
        with ExitStack() as stack:
            coord_on, mocks_on = _make_coord(stack, cfg_tree_on)
            res = coord_on._evaluate_system_blockers({"active_count": 0, "sessions": []})
            mocks_on["tree_busy"].assert_called_once()
            self.assertEqual(res["status"], "AI_BUSY_PROCESS")

    def test_coordinator_update_config_scrubs_stale_telemetry_and_ai(self) -> None:
        with ExitStack() as stack:
            coord, _ = _make_coord(stack, SettingsConfig())
            coord._last_active_count, coord._last_subagent_count = 3, 2
            coord._last_summary, coord.ai_state = "Working", AntiGravityAIState.WORKING.value
            coord._last_hw_telemetry = {
                "cpu_percent": 88.0, "net_rx_kbps": 120.0, "net_tx_kbps": 80.0, "net_total_kb": 200.0,
                "audio_active": True, "audio_inhibit_enabled": True,
                "worker_count": 4, "memory_mb": 512, "is_tree_busy": True, "active_pids": [1, 2],
                "ram_percent": 75.0, "disk_percent": 65.0, "gpu_percent": 50.0, "igpu_percent": 30.0,
                "battery_percent": 40.0, "battery_plugged": False, "uptime_sec": 3600,
                "cpu_temp_c": 70.0, "disk_temp_c": 45.0, "gpu_temp_c": 65.0, "igpu_temp_c": 49.0,
                "battery_temp_c": 35.0, "mobo_temp_c": 42.0,
            }
            off_all = {k: False for k in MONITORING_KEYS if k != "inactivity"}
            coord.update_config(SettingsConfig(monitoring_features=off_all))

            self.assertEqual((coord._last_active_count, coord._last_subagent_count, coord._last_summary), (0, 0, ""))
            self.assertEqual(coord.ai_state, AntiGravityAIState.READY.value)
            hw = coord._last_hw_telemetry
            self.assertEqual((hw["cpu_percent"], hw["net_total_kb"], hw["worker_count"], hw["uptime_sec"]), (0.0, 0.0, 0, 0))
            self.assertFalse(hw["audio_active"])
            self.assertFalse(hw["is_tree_busy"])
            self.assertEqual(hw["active_pids"], [])
            self.assertIsNone(hw["gpu_percent"])
            self.assertIsNone(hw["igpu_percent"])
            self.assertIsNone(hw["battery_percent"])
            self.assertTrue(all(hw[f"{k}_temp_c"] is None for k in THERMAL_CONSUMER_KEYS))


if __name__ == "__main__":
    unittest.main()
