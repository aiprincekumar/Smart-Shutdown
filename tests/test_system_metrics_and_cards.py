# -*- coding: utf-8 -*-
"""
tests.test_system_metrics_and_cards: Unit tests for core.system_metrics,
TelemetryCollector system fields, evaluate_hardware_block non-blocking,
and pure system card formatters/tooltip/merges in gui.components.health_summary.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import builtins
import os
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from core.config import SettingsConfig
from core.monitoring_registry import MONITORING_KEYS
from core.system_metrics import (
    GpuProbe,
    collect_system_metrics,
    resolve_primary_disk_path,
    sample_battery_metrics,
    sample_disk_metrics,
    sample_ram_metrics,
    sample_uptime_seconds,
)
from core.telemetry_collector import (
    TelemetryCollector,
    evaluate_hardware_block,
    normalize_telemetry_defaults,
)
from gui.components.health_summary import (
    format_battery_card,
    format_disk_card,
    format_gpu_card,
    format_health_tooltip,
    format_ram_card,
    format_uptime_card,
    merge_health_telemetry,
)
from gui.theme import STATUS_AMBER, STATUS_CRIMSON, STATUS_EMERALD, STATUS_SLATE


class TestSystemMetricsCollection(unittest.TestCase):
    """Unit tests for core.system_metrics samplers, TTL caching, and fallbacks."""

    def test_ram_and_disk_metrics_and_drive_resolution(self) -> None:
        gb = 1024 ** 3
        vm = SimpleNamespace(percent=62.34, used=10 * gb, total=16 * gb)
        with patch("core.system_metrics.psutil.virtual_memory", return_value=vm):
            self.assertEqual(sample_ram_metrics(), {"ram_percent": 62.3, "ram_used_gb": 10.0, "ram_total_gb": 16.0})
        with patch("core.system_metrics.psutil.virtual_memory", side_effect=RuntimeError("boom")):
            self.assertEqual(sample_ram_metrics(), {"ram_percent": 0.0, "ram_used_gb": 0.0, "ram_total_gb": 0.0})

        with patch("core.system_metrics.os.name", "nt"), patch.dict(os.environ, {"SystemDrive": "D:"}, clear=False):
            self.assertEqual(resolve_primary_disk_path(), "D:\\")
        with patch("core.system_metrics.os.name", "posix"):
            self.assertEqual(resolve_primary_disk_path(), "/")

        du = SimpleNamespace(percent=71.88, used=180 * gb, total=250 * gb)
        with patch("core.system_metrics.resolve_primary_disk_path", return_value="C:\\"), patch(
            "core.system_metrics.psutil.disk_usage", return_value=du
        ) as du_mock:
            self.assertEqual(sample_disk_metrics(), {"disk_percent": 71.9, "disk_used_gb": 180.0, "disk_total_gb": 250.0})
            du_mock.assert_called_once_with("C:\\")
        with patch("core.system_metrics.psutil.disk_usage", side_effect=OSError("offline")):
            self.assertEqual(sample_disk_metrics(), {"disk_percent": 0.0, "disk_used_gb": 0.0, "disk_total_gb": 0.0})

    def test_gpu_probe_gputil_and_live_ttl_cache(self) -> None:
        fake_gputil = SimpleNamespace(getGPUs=lambda: [SimpleNamespace(load=0.425, temperature=63.2)])
        clock = [100.0]
        probe = GpuProbe(cache_ttl_sec=3.0, negative_ttl_sec=60.0)
        with patch.dict(sys.modules, {"GPUtil": fake_gputil}), patch(
            "core.system_metrics.time.monotonic", side_effect=lambda: clock[0]
        ):
            self.assertEqual(probe.probe(), {"gpu_percent": 42.5, "gpu_temp_c": 63.2})
            fake_gputil.getGPUs = lambda: [SimpleNamespace(load=0.9, temperature=80.0)]
            clock[0] = 102.0
            self.assertEqual(probe.probe(), {"gpu_percent": 42.5, "gpu_temp_c": 63.2})
            clock[0] = 104.0
            self.assertEqual(probe.probe(), {"gpu_percent": 90.0, "gpu_temp_c": 80.0})

    def test_gpu_probe_nvidia_smi_and_negative_ttl(self) -> None:
        clock = [10.0]
        probe = GpuProbe(cache_ttl_sec=3.0, negative_ttl_sec=60.0)
        probe._gputil_unavailable = True
        ok_proc = SimpleNamespace(returncode=0, stdout="78, 65\n")
        with patch("core.system_metrics.shutil.which", return_value="C:\\nvidia-smi.exe"), patch(
            "core.system_metrics.subprocess.run", return_value=ok_proc
        ) as run_mock, patch("core.system_metrics.time.monotonic", side_effect=lambda: clock[0]):
            self.assertEqual(probe.probe(), {"gpu_percent": 78.0, "gpu_temp_c": 65.0})
            _, kw = run_mock.call_args
            self.assertFalse(kw["shell"])
            self.assertEqual(kw["timeout"], 0.5)
            self.assertEqual(kw["creationflags"], getattr(subprocess, "CREATE_NO_WINDOW", 0))

        na_probe = GpuProbe(cache_ttl_sec=3.0, negative_ttl_sec=60.0)
        na_probe._gputil_unavailable = True
        na_proc = SimpleNamespace(returncode=0, stdout="N/A, [Not Supported]\n")
        with patch("core.system_metrics.shutil.which", return_value="C:\\nvidia-smi.exe"), patch(
            "core.system_metrics.subprocess.run", return_value=na_proc
        ) as run_mock, patch("core.system_metrics.time.monotonic", side_effect=lambda: clock[0]):
            self.assertEqual(na_probe.probe(), {"gpu_percent": None, "gpu_temp_c": None})
            clock[0] = 30.0
            self.assertEqual(na_probe.probe(), {"gpu_percent": None, "gpu_temp_c": None})
            self.assertEqual(run_mock.call_count, 1)
            clock[0] = 75.0
            self.assertEqual(na_probe.probe(), {"gpu_percent": None, "gpu_temp_c": None})
            self.assertEqual(run_mock.call_count, 2)

    def test_gpu_probe_failures_and_import_error(self) -> None:
        probe = GpuProbe()
        real_import = builtins.__import__

        def _deny_gputil(name, *args, **kwargs):
            if name == "GPUtil":
                raise ImportError("missing GPUtil")
            return real_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=_deny_gputil), patch(
            "core.system_metrics.shutil.which", return_value=None
        ):
            self.assertEqual(probe.probe(), {"gpu_percent": None, "gpu_temp_c": None})
            self.assertTrue(probe._gputil_unavailable)

        timeout_probe = GpuProbe()
        timeout_probe._gputil_unavailable = True
        with patch("core.system_metrics.shutil.which", return_value="C:\\nvidia-smi.exe"), patch(
            "core.system_metrics.subprocess.run", side_effect=subprocess.TimeoutExpired("nvidia-smi", 0.5)
        ):
            self.assertEqual(timeout_probe.probe(), {"gpu_percent": None, "gpu_temp_c": None})

        err_probe = GpuProbe()
        err_probe._gputil_unavailable = True
        with patch("core.system_metrics.shutil.which", return_value="C:\\nvidia-smi.exe"), patch(
            "core.system_metrics.subprocess.run", return_value=SimpleNamespace(returncode=1, stdout="")
        ):
            self.assertEqual(err_probe.probe(), {"gpu_percent": None, "gpu_temp_c": None})

    def test_battery_uptime_collector_and_non_blocking_gate(self) -> None:
        with patch("core.system_metrics.psutil.sensors_battery", return_value=SimpleNamespace(percent=84.6, power_plugged=True)):
            self.assertEqual(sample_battery_metrics(), {"battery_percent": 84.6, "battery_plugged": True})
        with patch("core.system_metrics.psutil.sensors_battery", return_value=SimpleNamespace(percent=22.0, power_plugged=False)):
            self.assertEqual(sample_battery_metrics(), {"battery_percent": 22.0, "battery_plugged": False})
        with patch("core.system_metrics.psutil.sensors_battery", return_value=None):
            self.assertEqual(sample_battery_metrics(), {"battery_percent": None, "battery_plugged": None})
        with patch("core.system_metrics.psutil.sensors_battery", side_effect=RuntimeError("no batt")):
            self.assertEqual(sample_battery_metrics(), {"battery_percent": None, "battery_plugged": None})

        with patch("core.system_metrics.psutil.boot_time", return_value=1000.0), patch(
            "core.system_metrics.time.time", return_value=4665.9
        ):
            self.assertEqual(sample_uptime_seconds(), 3665)
        with patch("core.system_metrics.psutil.boot_time", side_effect=RuntimeError("bad boot")):
            self.assertEqual(sample_uptime_seconds(), 0)

        stub_probe = SimpleNamespace(probe=lambda: {"gpu_percent": 31.0, "gpu_temp_c": 55.0})
        with patch("core.system_metrics.sample_ram_metrics", return_value={"ram_percent": 50.0, "ram_used_gb": 8.0, "ram_total_gb": 16.0}), patch(
            "core.system_metrics.sample_disk_metrics", return_value={"disk_percent": 60.0, "disk_used_gb": 300.0, "disk_total_gb": 500.0}
        ), patch("core.system_metrics.sample_battery_metrics", return_value={"battery_percent": None, "battery_plugged": None}), patch(
            "core.system_metrics.sample_uptime_seconds", return_value=7200
        ):
            combined = collect_system_metrics(stub_probe)
            self.assertEqual(combined["gpu_percent"], 31.0)
            self.assertEqual(combined["uptime_sec"], 7200)

        norm = normalize_telemetry_defaults({}, SettingsConfig(audio_inhibit_enabled=False))
        for key in ("ram_percent", "disk_percent", "gpu_percent", "gpu_temp_c", "battery_percent", "battery_plugged", "uptime_sec"):
            self.assertIn(key, norm)

        hw = {
            "cpu_percent": 4.0, "net_total_kb": 1.0, "audio_active": False,
            "ram_percent": 99.0, "disk_percent": 99.0, "gpu_percent": 99.0, "gpu_temp_c": 95.0,
            "battery_percent": 5.0, "battery_plugged": False, "uptime_sec": 999999,
        }
        self.assertIsNone(evaluate_hardware_block(hw, SettingsConfig(cpu_threshold_pct=15.0, network_threshold_kb=50.0)))

    def test_telemetry_collector_sample_includes_system_metrics(self) -> None:
        net_obj = SimpleNamespace(bytes_recv=0, bytes_sent=0)
        with patch("psutil.cpu_percent", return_value=3.0), patch("psutil.net_io_counters", return_value=net_obj), patch(
            "core.process_tree.get_process_tree_telemetry",
            return_value={"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False},
        ), patch("core.audio.is_audio_stream_active", return_value=False), patch(
            "core.telemetry_collector.collect_system_metrics",
            return_value={
                "ram_percent": 40.0, "ram_used_gb": 6.4, "ram_total_gb": 16.0,
                "disk_percent": 50.0, "disk_used_gb": 250.0, "disk_total_gb": 500.0,
                "gpu_percent": 12.0, "gpu_temp_c": 48.0, "battery_percent": None, "battery_plugged": None, "uptime_sec": 600,
            },
        ):
            snap = TelemetryCollector().sample(SettingsConfig(audio_inhibit_enabled=False, monitoring_features={k: True for k in MONITORING_KEYS}))
            self.assertEqual(snap["ram_percent"], 40.0)
            self.assertEqual(snap["disk_total_gb"], 500.0)
            self.assertEqual(snap["gpu_temp_c"], 48.0)
            self.assertIsNone(snap["battery_percent"])
            self.assertEqual(snap["uptime_sec"], 600)


class TestSystemCardFormattersAndTooltip(unittest.TestCase):
    """Unit tests for pure system card formatters, merge resets, and tooltip text."""

    def test_ram_and_disk_card_thresholds_and_chip_length(self) -> None:
        ram_cases = [
            ({"ram_percent": None, "ram_total_gb": 0}, "0.0/0.0 GB (0%)", STATUS_SLATE, 0.0),
            ({"ram_percent": 60.0, "ram_used_gb": 9.6, "ram_total_gb": 16.0}, "9.6/16.0 GB (60%)", STATUS_EMERALD, 0.6),
            ({"ram_percent": 75.0, "ram_used_gb": 12.0, "ram_total_gb": 16.0}, "12.0/16.0 GB (75%)", STATUS_AMBER, 0.75),
            ({"ram_percent": 90.0, "ram_used_gb": 14.4, "ram_total_gb": 16.0}, "14.4/16.0 GB (90%)", STATUS_CRIMSON, 0.9),
        ]
        for payload, exp_txt, exp_col, exp_fill in ram_cases:
            txt, col, fill = format_ram_card(payload)
            self.assertEqual((txt, col, round(fill, 2)), (exp_txt, exp_col, exp_fill))
            self.assertLessEqual(len(txt), 22)

        disk_cases = [
            ({"disk_percent": None, "disk_total_gb": 0}, "0/0 GB (0%)", STATUS_SLATE, 0.0),
            ({"disk_percent": 50.0, "disk_used_gb": 250.0, "disk_total_gb": 500.0}, "250/500 GB (50%)", STATUS_EMERALD, 0.5),
            ({"disk_percent": 80.0, "disk_used_gb": 400.0, "disk_total_gb": 500.0}, "400/500 GB (80%)", STATUS_AMBER, 0.8),
            ({"disk_percent": 92.0, "disk_used_gb": 460.0, "disk_total_gb": 500.0}, "460/500 GB (92%)", STATUS_CRIMSON, 0.92),
        ]
        for payload, exp_txt, exp_col, exp_fill in disk_cases:
            txt, col, fill = format_disk_card(payload)
            self.assertEqual((txt, col, round(fill, 2)), (exp_txt, exp_col, exp_fill))
            self.assertLessEqual(len(txt), 22)

    def test_gpu_battery_and_uptime_card_formatters(self) -> None:
        gpu_cases = [
            ({"gpu_percent": None, "gpu_temp_c": None}, "Unavailable", STATUS_SLATE, 0.0),
            ({"gpu_percent": 40.0, "gpu_temp_c": 62.0}, "40% · 62°C", STATUS_EMERALD, 0.4),
            ({"gpu_percent": 75.0, "gpu_temp_c": None}, "75%", STATUS_AMBER, 0.75),
            ({"gpu_percent": None, "gpu_temp_c": 88.0}, "88°C", STATUS_CRIMSON, 0.88),
        ]
        for payload, exp_txt, exp_col, exp_fill in gpu_cases:
            txt, col, fill = format_gpu_card(payload)
            self.assertEqual((txt, col, round(fill, 2)), (exp_txt, exp_col, exp_fill))
            self.assertLessEqual(len(txt), 22)

        batt_cases = [
            ({"battery_percent": None, "battery_plugged": None}, "AC (No Battery)", STATUS_SLATE, 0.0),
            ({"battery_percent": 100.0, "battery_plugged": True}, "100% (AC)", STATUS_EMERALD, 1.0),
            ({"battery_percent": 65.0, "battery_plugged": True}, "65% (Charging)", STATUS_EMERALD, 0.65),
            ({"battery_percent": 50.0, "battery_plugged": False}, "50% (Battery)", STATUS_EMERALD, 0.5),
            ({"battery_percent": 20.0, "battery_plugged": False}, "20% (Battery)", STATUS_AMBER, 0.2),
            ({"battery_percent": 10.0, "battery_plugged": False}, "10% (Battery)", STATUS_CRIMSON, 0.1),
        ]
        for payload, exp_txt, exp_col, exp_fill in batt_cases:
            txt, col, fill = format_battery_card(payload)
            self.assertEqual((txt, col, round(fill, 2)), (exp_txt, exp_col, exp_fill))
            self.assertLessEqual(len(txt), 22)

        uptime_cases = [
            ({"uptime_sec": 0}, "0m 00s", STATUS_SLATE, False),
            ({"uptime_sec": 125}, "2m 05s", STATUS_EMERALD, True),
            ({"uptime_sec": 7320}, "2h 02m", STATUS_EMERALD, True),
            ({"uptime_sec": 90061}, "1d 01h 01m", STATUS_EMERALD, True),
        ]
        for payload, exp_txt, exp_col, exp_active in uptime_cases:
            txt, col, active = format_uptime_card(payload)
            self.assertEqual((txt, col, active), (exp_txt, exp_col, exp_active))
            self.assertLessEqual(len(txt), 22)

    def test_merge_health_telemetry_resets_and_tooltip(self) -> None:
        store = {}
        merge_health_telemetry(
            store,
            {
                "ram_percent": 55.0, "ram_used_gb": 8.8, "ram_total_gb": 16.0,
                "disk_percent": 60.0, "disk_used_gb": 300.0, "disk_total_gb": 500.0,
                "battery_percent": 80.0, "battery_plugged": True, "uptime_sec": 3600,
                "audio_inhibit_enabled": True, "audio_active": False, "worker_count": 1, "memory_mb": 128,
            },
        )
        merge_health_telemetry(store, {"cpu_percent": 9.5})
        self.assertEqual(store["ram_percent"], 55.0)
        self.assertEqual(store["uptime_sec"], 3600)

        tip = format_health_tooltip(store)
        self.assertIn("Audio: Silent", tip)
        self.assertIn("Tree: Busy 1W (128 MB)", tip)
        self.assertIn("RAM: 8.8/16.0 GB (55%)", tip)
        self.assertIn("Disk: 300/500 GB (60%)", tip)
        self.assertIn("Uptime: 1h 00m", tip)
        self.assertEqual(format_health_tooltip({}), "")

        merge_health_telemetry(store, {"ram_percent": None, "disk_percent": None, "battery_percent": None, "uptime_sec": None})
        self.assertEqual(store["ram_total_gb"], 0.0)
        self.assertEqual(store["disk_total_gb"], 0.0)
        self.assertIsNone(store["battery_plugged"])
        self.assertEqual(store["uptime_sec"], 0)


if __name__ == "__main__":
    unittest.main()
