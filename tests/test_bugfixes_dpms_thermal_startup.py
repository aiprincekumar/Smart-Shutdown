# -*- coding: utf-8 -*-
"""Regression tests for DPMS settle delay, ThermalProbe disk gating, and Nuitka startup resolution."""

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from core import monitor_power, startup, thermal_sensors
from core.coordinator_monitoring import collect_enabled_system_metrics


class TestMonitorPowerSettleDelay(unittest.TestCase):
    def test_settle_delay_before_send_message(self) -> None:
        calls = []
        fake_user32 = MagicMock()
        fake_user32.SendMessageW.side_effect = lambda *args: calls.append(("send", args)) or 1
        with (
            patch.object(monitor_power, "MONITOR_DPMS_ENABLED", True),
            patch.object(monitor_power.time, "sleep", side_effect=lambda s: calls.append(("sleep", s))),
            patch.object(monitor_power.ctypes, "windll", create=True) as mock_windll,
            patch.object(monitor_power, "_dispatch_win32gui_dpms"),
        ):
            mock_windll.user32 = fake_user32
            ok = monitor_power.toggle_monitor_power_off()
        self.assertTrue(ok)
        self.assertEqual(calls[0], ("sleep", 0.6))
        self.assertEqual(calls[1][0], "send")
        self.assertEqual(
            calls[1][1],
            (monitor_power.HWND_BROADCAST, monitor_power.WM_SYSCOMMAND, monitor_power.SC_MONITORPOWER, monitor_power.MONITOR_OFF),
        )


class TestThermalProbeSubGating(unittest.TestCase):
    def test_disk_false_skips_storage_probe(self) -> None:
        probe = thermal_sensors.ThermalProbe(cache_ttl_sec=0.0, negative_ttl_sec=0.0)
        with patch.object(probe, "_query_pylhm", return_value=None), \
             patch.object(probe, "_query_wmi", return_value=None), \
             patch.object(probe, "_query_pdh", return_value={"cpu_temp_c": 45.0}), \
             patch.object(probe, "_query_psutil", return_value=None), \
             patch.object(thermal_sensors, "read_windows_storage_temp_c") as mock_disk, \
             patch.object(thermal_sensors, "read_windows_board_temp_c", return_value=38.0) as mock_board, \
             patch.object(thermal_sensors, "read_windows_battery_temp_c", return_value=32.0) as mock_batt:
            res = probe.probe(enabled_thermals={"cpu": True, "disk": False, "gpu": True, "battery": True, "mobo": True})
        mock_disk.assert_not_called()
        mock_board.assert_called_once()
        mock_batt.assert_called_once()
        self.assertIsNone(res["disk_temp_c"])
        self.assertEqual(res["cpu_temp_c"], 45.0)
        self.assertEqual(res["mobo_temp_c"], 38.0)
        self.assertEqual(res["battery_temp_c"], 32.0)

    def test_coordinator_passes_enabled_thermals(self) -> None:
        probe = thermal_sensors.ThermalProbe(cache_ttl_sec=0.0, negative_ttl_sec=0.0)
        samplers = {
            "ram": lambda: {"ram_percent": 10.0, "ram_used_gb": 1.0, "ram_total_gb": 10.0},
            "disk": lambda: {"disk_percent": 0.0, "disk_used_gb": 0.0, "disk_total_gb": 0.0},
            "battery": lambda: {"battery_percent": 90, "battery_plugged": True},
            "uptime": lambda: 100,
            "gpu_cls": lambda: MagicMock(probe=lambda include_thermal=True: {"gpu_percent": 0.0, "gpu_temp_c": None}),
            "igpu_cls": lambda: MagicMock(probe=lambda include_thermal=True: {"igpu_percent": 0.0, "igpu_temp_c": None}),
            "thermal": thermal_sensors.collect_thermal_metrics,
        }
        with patch.object(probe, "_query_pylhm", return_value=None), \
             patch.object(probe, "_query_wmi", return_value=None), \
             patch.object(probe, "_query_pdh", return_value={"cpu_temp_c": 50.0}), \
             patch.object(probe, "_query_psutil", return_value=None), \
             patch.object(thermal_sensors, "read_windows_storage_temp_c") as mock_disk, \
             patch.object(thermal_sensors, "read_windows_board_temp_c", return_value=None), \
             patch.object(thermal_sensors, "read_windows_battery_temp_c", return_value=None):
            out = collect_enabled_system_metrics(None, probe, {"thermals": True, "disk": False, "cpu": True}, samplers)
        mock_disk.assert_not_called()
        self.assertIsNone(out["disk_temp_c"])
        self.assertEqual(out["cpu_temp_c"], 50.0)


class TestStartupNuitkaResolution(unittest.TestCase):
    def test_nuitka_smartshutdown_exe_resolution(self) -> None:
        fake_exe = r"C:\Program Files\SmartShutdown\SmartShutdown.exe"
        with patch.object(startup, "is_compiled_runtime", return_value=False), \
             patch.object(sys, "executable", fake_exe):
            self.assertTrue(startup._is_compiled())
            self.assertEqual(startup.resolve_python_executable(), fake_exe)


if __name__ == "__main__":
    unittest.main()
