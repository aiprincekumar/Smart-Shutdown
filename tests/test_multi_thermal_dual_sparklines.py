# -*- coding: utf-8 -*-
"""
tests.test_multi_thermal_dual_sparklines: Regression suite for multi-component
thermal sensors, dual-pill specs, dual-trace CanvasSparklines, and 6x2 TelemetryView.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import ast, builtins, math, sys, tkinter as tk, unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from core.config import SettingsConfig
from core.monitoring_registry import MONITORING_KEYS
from core.system_metrics import GpuProbe, collect_system_metrics
from core.telemetry_collector import TelemetryCollector, evaluate_hardware_block, normalize_telemetry_defaults
from core.thermal_sensors import THERMAL_KEYS, ThermalProbe, collect_thermal_metrics, parse_temp_c
from gui.components.sparklines import CanvasSparkline
from gui.components.telemetry_specs import TELEMETRY_CARD_FORMATTERS as _FMTS, format_telemetry_mobo
from gui.components.telemetry_thermal_specs import (
    THERMAL_CARD_KEYS, extract_dual_thermal_sample, format_gpu_usage_pill,
    format_mobo_card, resolve_temp_status, resolve_thermal_trace_colors,
)
from gui.components.telemetry_view import TelemetryView
from gui.theme import STATUS_AMBER as _A, STATUS_CRIMSON as _C, STATUS_EMERALD as _E, STATUS_ORANGE as _O, STATUS_SLATE as _S
from gui.unified_app import UnifiedSentinelApp

ROOT_DIR = Path(__file__).resolve().parent.parent
_CTRL = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith)
_HOT = {
    "state": "AI_EVALUATION", "cpu_percent": 99.0, "cpu_threshold": 15.0, "cpu_temp_c": 91.0,
    "disk_percent": 96.0, "disk_used_gb": 480.0, "disk_total_gb": 500.0, "disk_temp_c": 86.0,
    "gpu_percent": 95.0, "gpu_temp_c": 89.0, "igpu_percent": 42.0, "igpu_temp_c": 61.0,
    "battery_percent": 12.0, "battery_plugged": False,
    "battery_temp_c": 68.0, "mobo_temp_c": 87.0, "ram_percent": 93.0, "ram_used_gb": 14.9, "ram_total_gb": 16.0,
    "net_rx_kbps": 90.0, "net_tx_kbps": 30.0, "net_total_kb": 120.0, "net_threshold": 50.0,
    "worker_count": 4, "memory_mb": 1024, "is_tree_busy": True, "audio_inhibit_enabled": True, "audio_active": True,
    "subagent_count": 2, "active_sessions_count": 2, "ai_state": "WORKING",
    "idle_sec": 45.0, "inactivity_threshold_sec": 60, "uptime_sec": 90061,
}


def _ast_depth(node: ast.AST, d: int = 0) -> int:
    """Compute maximum control-flow nesting depth inside an AST node."""
    best = d
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        best = max(best, _ast_depth(child, d + 1 if isinstance(child, _CTRL) else d))
    return best


def _enter_app_patches(stack: ExitStack) -> None:
    """Apply strict hermetic patches preventing OS, tray, log, or settings mutations."""
    net = SimpleNamespace(bytes_recv=0, bytes_sent=0)
    sys_m = {
        "ram_percent": 40.0, "ram_used_gb": 6.4, "ram_total_gb": 16.0,
        "disk_percent": 50.0, "disk_used_gb": 250.0, "disk_total_gb": 500.0,
        "gpu_percent": None, "gpu_temp_c": None, "igpu_percent": None, "igpu_temp_c": None, "cpu_temp_c": None,
        "disk_temp_c": None, "battery_temp_c": None, "mobo_temp_c": None,
        "battery_percent": None, "battery_plugged": None, "uptime_sec": 300,
    }
    tree = {"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}
    for tgt, val in (
        ("gui.app_event_bridge.save_settings_config", True), ("gui.app_event_bridge.sync_windows_startup", None),
        ("gui.components.settings_view.is_startup_enabled", False), ("core.audio.is_audio_stream_active", False),
        ("core.process_tree.get_process_tree_telemetry", tree), ("core.process_tree.is_process_tree_busy", False),
        ("psutil.cpu_percent", 2.0), ("psutil.net_io_counters", net), ("core.telemetry_collector.collect_system_metrics", sys_m),
        ("core.input_hook.get_last_input_tick", 1000), ("core.input_hook.get_user_idle_seconds", 0.0), ("core.input_hook.get_idle_seconds", 0.0),
    ):
        stack.enter_context(patch(tgt, return_value=val))
    stack.enter_context(patch("gui.unified_app.create_system_tray_icon", side_effect=lambda *a, **k: None))


def _make_app(w: int = 780, h: int = 520) -> UnifiedSentinelApp:
    """Instantiate offscreen UnifiedSentinelApp with settled geometry."""
    app = UnifiedSentinelApp(
        config=SettingsConfig(audio_inhibit_enabled=True, execution_mode="Simulation", monitoring_features={k: True for k in MONITORING_KEYS}),
        dry_run=True, auto_start=False,
    )
    app.withdraw(); app.attributes("-alpha", 0.0); app.geometry(f"{w}x{h}+-2500+-2500")
    app.update_idletasks(); app.update()
    return app


def _assert_zero_tk_and_self_ast(case: unittest.TestCase) -> None:
    """Verify zero tkinter in thermal backend/specs and Rule 28 AST/BOM budgets on this suite."""
    for rel in ("core/thermal_sensors.py", "gui/components/telemetry_thermal_specs.py"):
        tree = ast.parse((ROOT_DIR / rel).read_text(encoding="utf-8-sig"))
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                case.assertFalse(any("tkinter" in a.name for a in n.names), rel)
            elif isinstance(n, ast.ImportFrom) and n.module:
                case.assertNotIn("tkinter", n.module, rel)
    self_raw = (ROOT_DIR / "tests/test_multi_thermal_dual_sparklines.py").read_bytes()
    case.assertTrue(self_raw.startswith(b"\xef\xbb\xbf")); case.assertLess(len(self_raw), 24576)
    self_src = self_raw.decode("utf-8-sig"); case.assertLess(len(self_src.splitlines()), 400)
    for n in ast.walk(ast.parse(self_src)):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            case.assertLessEqual((n.end_lineno or n.lineno) - n.lineno + 1, 50, n.name)
            case.assertLessEqual(_ast_depth(n), 4, n.name)
            case.assertLessEqual(len(n.args.args) + len(n.args.posonlyargs), 4, n.name)


def _assert_header_fit(case: unittest.TestCase, tv: TelemetryView, cw: int) -> None:
    """Assert zero horizontal overflow and zero pill/title overlap on all 12 cards."""
    for spec_key, (card, _, pill) in tv.telemetry_cards.items():
        case.assertLessEqual(card.winfo_reqwidth(), cw, spec_key)
        hdr = card.winfo_children()[0]
        title_lbl = hdr.winfo_children()[0]
        case.assertLess(title_lbl.winfo_x() + title_lbl.winfo_width(), pill.winfo_x(), spec_key)
        case.assertLessEqual(pill.winfo_x() + pill.winfo_width(), hdr.winfo_width(), spec_key)
        if spec_key in THERMAL_CARD_KEYS:
            tp = tv.telemetry_temp_pills[spec_key]
            case.assertLessEqual(title_lbl.winfo_x() + title_lbl.winfo_width(), tp.winfo_x(), spec_key)
            case.assertLessEqual(tp.winfo_x() + tp.winfo_width(), pill.winfo_x(), spec_key)


class TestThermalSensorsCascade(unittest.TestCase):
    """Unit tests for core.thermal_sensors cascade, TTL cache, bounds, and GpuProbe merge."""

    def test_parse_temp_bounds_and_invalid_types(self) -> None:
        for bad in (None, True, False, "bad", float("nan"), float("inf"), float("-inf"), -30.0, 150.1):
            self.assertIsNone(parse_temp_c(bad), repr(bad))
        for raw, exp in ((-29.9, -29.9), (0, 0.0), ("64.36", 64.4), (150.0, 150.0)):
            self.assertEqual(parse_temp_c(raw), exp)

    def test_pylhm_cascade_no_is_battery_flag_and_controller_fallback(self) -> None:
        calls = []

        class _FakeComputer:
            def __init__(self, **kw) -> None:
                calls.append(kw)
                self.load_sucess = True
                self.cpu = {"c0": {"Temperature": {"Package": 61.24}}}
                self.gpu = {"g0": {"temperature": {"Core": 67.8}}}
                self.storage = {"s0": {"Temperature": {"Temp": 42.1}}}
                self.battery = {"b0": {"Temperature": {"Pack": 33.4}}}
                self.motherboard = {}
                self.controller = {"n0": {"Temperature": {"Chipset": 46.7}}}

        fake_mod = SimpleNamespace(Computer=_FakeComputer)
        probe = ThermalProbe(cache_ttl_sec=3.0, negative_ttl_sec=60.0)
        with patch.dict(sys.modules, {"PyLibreHardwareMonitor": fake_mod}):
            res = probe.probe()
        self.assertNotIn("IsBatteryEnabled", calls[0])
        self.assertEqual(res, {"cpu_temp_c": 61.2, "gpu_temp_c": 67.8, "disk_temp_c": 42.1, "battery_temp_c": 33.4, "mobo_temp_c": 46.7})

        class _BadLoad:
            load_sucess = False

        probe2 = ThermalProbe()
        probe2._wmi_unavailable = True
        with patch.dict(sys.modules, {"PyLibreHardwareMonitor": SimpleNamespace(Computer=lambda **_kw: _BadLoad())}), patch(
            "core.thermal_sensors.read_windows_thermal_fallback", return_value=False
        ), patch("core.thermal_sensors.read_windows_storage_temp_c", return_value=None), patch(
            "core.thermal_sensors.read_windows_board_temp_c", return_value=None
        ), patch("core.thermal_sensors.read_windows_battery_temp_c", return_value=None), patch(
            "core.thermal_sensors.psutil.sensors_temperatures", return_value={}, create=True
        ):
            self.assertEqual(probe2.probe(), {k: None for k in THERMAL_KEYS})

    def test_wmi_ohm_acpi_psutil_cascade_and_error_caching(self) -> None:
        ohm_sensors = [
            SimpleNamespace(Identifier="/nvme/0/temperature/0", Parent="/nvme/0", Name="Temperature", Value=43.5),
            SimpleNamespace(Identifier="/lpc/nct/temperature/0", Parent="/lpc/nct", Name="CPUTIN", Value=48.2),
            SimpleNamespace(Identifier="/battery/0/temperature/0", Parent="/battery/0", Name="Pack", Value=31.0),
        ]

        def _fake_wmi_factory(namespace: str = ""):
            if namespace == "root\\LibreHardwareMonitor":
                raise RuntimeError("lhm wmi offline")
            if namespace == "root\\OpenHardwareMonitor":
                return SimpleNamespace(Sensor=lambda SensorType="": ohm_sensors)
            return SimpleNamespace(MSAcpi_ThermalZoneTemperature=lambda: [SimpleNamespace(CurrentTemperature=3331.5)])

        probe = ThermalProbe()
        probe._lhm_unavailable = True
        with patch.dict(sys.modules, {"wmi": SimpleNamespace(WMI=_fake_wmi_factory)}), patch(
            "core.thermal_sensors.psutil.sensors_temperatures",
            return_value={"coretemp": [SimpleNamespace(current=55.0)], "amdgpu": [SimpleNamespace(current=66.0)]},
            create=True,
        ):
            res = probe.probe()
        self.assertEqual(res, {"cpu_temp_c": 60.0, "gpu_temp_c": 66.0, "disk_temp_c": 43.5, "battery_temp_c": 31.0, "mobo_temp_c": 48.2})

        real_import = builtins.__import__

        def _deny(name, *args, **kwargs):
            if name in ("PyLibreHardwareMonitor", "wmi"):
                raise ImportError(name)
            return real_import(name, *args, **kwargs)

        err_probe = ThermalProbe()
        with patch("builtins.__import__", side_effect=_deny), patch(
            "core.thermal_sensors.read_windows_thermal_fallback", return_value=False
        ), patch("core.thermal_sensors.read_windows_storage_temp_c", return_value=None), patch(
            "core.thermal_sensors.read_windows_board_temp_c", return_value=None
        ), patch("core.thermal_sensors.read_windows_battery_temp_c", return_value=None), patch(
            "core.thermal_sensors.psutil.sensors_temperatures", side_effect=PermissionError("denied"), create=True
        ):
            self.assertEqual(err_probe.probe(), {k: None for k in THERMAL_KEYS})
        self.assertTrue(err_probe._lhm_unavailable and err_probe._wmi_unavailable)

    def test_ttl_cache_and_negative_ttl(self) -> None:
        clock = [100.0]
        probe = ThermalProbe(cache_ttl_sec=3.0, negative_ttl_sec=60.0)
        probe._lhm_unavailable = True
        probe._wmi_unavailable = True
        with patch("core.thermal_sensors.time.monotonic", side_effect=lambda: clock[0]), patch(
            "core.thermal_sensors.read_windows_thermal_fallback", return_value=False
        ), patch(
            "core.thermal_sensors.psutil.sensors_temperatures",
            side_effect=[{"coretemp": [SimpleNamespace(current=52.0)]}, {"coretemp": [SimpleNamespace(current=71.0)]}],
            create=True,
        ) as ps_mock:
            self.assertEqual(probe.probe()["cpu_temp_c"], 52.0)
            clock[0] = 102.0
            self.assertEqual(probe.probe()["cpu_temp_c"], 52.0)
            self.assertEqual(ps_mock.call_count, 1)
            clock[0] = 104.0
            self.assertEqual(probe.probe()["cpu_temp_c"], 71.0)

        neg = ThermalProbe(cache_ttl_sec=3.0, negative_ttl_sec=60.0)
        neg._lhm_unavailable = True
        neg._wmi_unavailable = True
        with patch("core.thermal_sensors.time.monotonic", side_effect=lambda: clock[0]), patch(
            "core.thermal_sensors.read_windows_thermal_fallback", return_value=False
        ), patch("core.thermal_sensors.read_windows_storage_temp_c", return_value=None), patch(
            "core.thermal_sensors.read_windows_board_temp_c", return_value=None
        ), patch("core.thermal_sensors.read_windows_battery_temp_c", return_value=None), patch(
            "core.thermal_sensors.psutil.sensors_temperatures", return_value={}, create=True
        ) as neg_mock:
            self.assertIsNone(neg.probe()["cpu_temp_c"])
            clock[0] = 130.0
            neg.probe()
            self.assertEqual(neg_mock.call_count, 1)
            clock[0] = 165.0
            neg.probe()
            self.assertEqual(neg_mock.call_count, 2)

    def test_gpu_priority_collector_and_non_blocking(self) -> None:

        g_hi = SimpleNamespace(probe=lambda: {"gpu_percent": 40.0, "gpu_temp_c": 68.0})
        g_no = SimpleNamespace(probe=lambda: {"gpu_percent": 40.0, "gpu_temp_c": None})
        t_stub = SimpleNamespace(probe=lambda: {"cpu_temp_c": 58.0, "gpu_temp_c": 64.0, "disk_temp_c": 41.0, "battery_temp_c": 32.0, "mobo_temp_c": 45.0})
        with patch("core.system_metrics.sample_ram_metrics", return_value={"ram_percent": 50.0, "ram_used_gb": 8.0, "ram_total_gb": 16.0}), patch(
            "core.system_metrics.sample_disk_metrics", return_value={"disk_percent": 50.0, "disk_used_gb": 250.0, "disk_total_gb": 500.0}
        ), patch("core.system_metrics.sample_battery_metrics", return_value={"battery_percent": None, "battery_plugged": None}), patch(
            "core.system_metrics.sample_uptime_seconds", return_value=120
        ):
            self.assertEqual(collect_system_metrics(g_hi, t_stub)["gpu_temp_c"], 68.0)
            self.assertEqual(collect_system_metrics(g_no, t_stub)["gpu_temp_c"], 64.0)

        with patch("psutil.cpu_percent", return_value=2.0), patch("psutil.net_io_counters", return_value=SimpleNamespace(bytes_recv=0, bytes_sent=0)), patch(
            "core.process_tree.get_process_tree_telemetry", return_value={"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}
        ), patch("core.audio.is_audio_stream_active", return_value=False), patch(
            "core.telemetry_collector.collect_system_metrics", return_value={"cpu_temp_c": 51.0, "gpu_temp_c": 60.0, "disk_temp_c": 40.0, "battery_temp_c": 30.0, "mobo_temp_c": 44.0}
        ):
            snap = TelemetryCollector().sample(SettingsConfig(audio_inhibit_enabled=False, monitoring_features={k: True for k in MONITORING_KEYS}))
            self.assertEqual(snap["mobo_temp_c"], 44.0)
        norm = normalize_telemetry_defaults({}, SettingsConfig(audio_inhibit_enabled=False))
        for k in THERMAL_KEYS:
            self.assertIn(k, norm); self.assertIsNone(norm[k])
        self.assertIsNone(evaluate_hardware_block({**_HOT, "cpu_percent": 1.0, "net_total_kb": 1.0, "audio_active": False}, SettingsConfig()))
        self.assertIn("cpu_temp_c", collect_thermal_metrics(t_stub))


class TestDualThermalSpecsAndFormatting(unittest.TestCase):
    """Unit tests for thermal status pills, trace colors, mobo, GPU decoupling, and dual samples."""

    def test_thresholds_trace_colors_and_zero_tk_ast(self) -> None:
        for val, exp in ((None, ("🌡 --°C", _S)), (True, ("🌡 --°C", _S)), (math.nan, ("🌡 --°C", _S)), (42.4, ("🌡 42°C", _E)), (64.9, ("🌡 65°C", _E)), (65.0, ("🌡 65°C", _A)), (84.9, ("🌡 85°C", _A)), (85.0, ("🌡 85°C", _C))):
            self.assertEqual(resolve_temp_status(val), exp, repr(val))
        for val, exp in ((None, (_S, "#1a202c")), (math.inf, (_S, "#1a202c")), (64.9, (_O, "#2e190d")), (84.9, (_O, "#2e190d")), (85.0, (_C, "#2e1216"))):
            self.assertEqual(resolve_thermal_trace_colors(val), exp, repr(val))
        _assert_zero_tk_and_self_ast(self)

    def test_mobo_gpu_decoupling_and_dual_sample_clamping(self) -> None:
        self.assertEqual(format_mobo_card({"mobo_temp_c": None}), ("Board Temp: Unavailable", "N/A", _S, "🌡 --°C", _S, 0.0))
        self.assertEqual(format_mobo_card({"mobo_temp_c": 88.2}), ("Board Temp: 88.2°C", "LIVE", _E, "🌡 88°C", _C, 0.882))
        m_fmt = format_telemetry_mobo({"mobo_temp_c": 44.6})
        self.assertEqual((m_fmt.metric_text, m_fmt.pill_text, m_fmt.temp_pill_text, m_fmt.temp_pill_color), ("Board Temp: 44.6°C", "LIVE", "🌡 45°C", _E))
        g0 = _FMTS["gpu"]({"gpu_percent": None, "gpu_temp_c": 90.0})
        g1 = _FMTS["gpu"]({"gpu_percent": 92.0, "gpu_temp_c": 45.0})
        self.assertEqual((g0.pill_text, g0.pill_color, g0.temp_pill_text, g0.temp_pill_color), ("N/A", _S, "🌡 90°C", _C))
        self.assertEqual((g1.pill_text, g1.pill_color, g1.temp_pill_text, g1.temp_pill_color), ("CRIT", _C, "🌡 45°C", _E))
        self.assertEqual(format_gpu_usage_pill({"gpu_percent": 75.0}), ("WARN", _A))
        self.assertEqual(extract_dual_thermal_sample("cpu", {"cpu_percent": 140.0, "cpu_temp_c": -12.0}), ((100.0, 0.0), 100.0))
        self.assertEqual(extract_dual_thermal_sample("disk", {"disk_percent": None, "disk_temp_c": float("nan")}), ((0.0, 0.0), 100.0))
        self.assertEqual(extract_dual_thermal_sample("mobo", {"mobo_temp_c": 120.0}), ((0.0, 100.0), 100.0))
        self.assertEqual(extract_dual_thermal_sample("unknown", {}), ((0.0, 0.0), 100.0))


class TestDualCanvasSparklinesAndDualPillsUI(unittest.TestCase):
    """Offscreen Tk verification for CanvasSparkline Z-order, dual pills, forwarding, and 720x500 fit."""

    def test_canvas_polygon_before_line_zorder_and_trace2_colors(self) -> None:
        root = tk.Tk(); root.withdraw(); root.attributes("-alpha", 0.0)
        try:
            sp = CanvasSparkline(root, width=180, height=30, line_color=_E, fill_color="#0d2e26", line_color2=_O, fill_color2="#2e190d")
            sp.pack(); root.update_idletasks()
            sp.push_dual_values(85.0, 40.0, max_val=100.0)
            sp.push_dual_values(88.0, 42.0, max_val=100.0)
            ids = sp.find_all()
            polys = [i for i in ids if sp.type(i) == "polygon"]
            lines = [i for i in ids if sp.type(i) == "line"]
            self.assertEqual((len(polys), len(lines)), (2, 2))
            self.assertLess(max(polys), min(lines))
            sp.set_trace2_colors(_C, "#2e1216", redraw=True)
            self.assertEqual((sp.line_color2, sp.fill_color2), (_C, "#2e1216"))
            lines2 = [i for i in sp.find_all() if sp.type(i) == "line"]
            self.assertEqual(sp.itemcget(lines2[0], "fill"), _C)
        finally:
            root.destroy()

    def test_temp_pills_push_false_recolor_and_sync_forwarding(self) -> None:
        with ExitStack() as stack:
            _enter_app_patches(stack); app = _make_app(780, 520); stack.callback(app.destroy)
            app.switch_tab("telemetry"); tv = app.telemetry_view
            self.assertEqual(set(tv.telemetry_temp_pills.keys()), set(THERMAL_CARD_KEYS))
            for k in ("net", "ai", "audio", "tree", "inactivity", "ram", "uptime"):
                self.assertFalse(hasattr(tv, f"temp_pill_{k}"), k)
            app._handle_telemetry_data_event({**_HOT, "cpu_temp_c": 50.0, "gpu_temp_c": 52.0})
            buf_snap = {k: (tuple(tv.telemetry_sparklines[k].buffer), tuple(tv.telemetry_sparklines[k].buffer2)) for k in THERMAL_CARD_KEYS}
            self.assertEqual(tv.spark_cpu.line_color2, _O)
            tv.update_telemetry({"cpu_temp_c": 92.0, "gpu_temp_c": None}, push_sparklines=False)
            self.assertEqual((tv.temp_pill_cpu.cget("text").strip(), tv.spark_cpu.line_color2), ("🌡 92°C", _C))
            self.assertEqual((tv.temp_pill_gpu.cget("text").strip(), tv.spark_gpu.line_color2), ("🌡 --°C", _S))
            for k in THERMAL_CARD_KEYS:
                self.assertEqual((tuple(tv.telemetry_sparklines[k].buffer), tuple(tv.telemetry_sparklines[k].buffer2)), buf_snap[k], k)
            for key in ("cpu_temp_c", "gpu_temp_c", "igpu_temp_c", "disk_temp_c", "battery_temp_c", "mobo_temp_c"):
                self.assertIn(key, app._TV_SYNC_KEYS)
            self.assertEqual(tv.temp_pill_igpu.cget("text").strip(), "🌡 61°C")
            app._last_telemetry_snapshot.update({"cpu_temp_c": 88.0, "mobo_temp_c": 72.0})
            app._handle_tick_event({"state": "AI_EVALUATION", "remaining": 200, "idle_sec": 30})
            self.assertEqual((tv.temp_pill_cpu.cget("text").strip(), tv.temp_pill_mobo.cget("text").strip()), ("🌡 88°C", "🌡 72°C"))
            self.assertEqual(tuple(tv.spark_cpu.buffer2), buf_snap["cpu"][1])

    def test_780x520_and_720x500_studio_and_compact_no_pill_overlap(self) -> None:
        with ExitStack() as stack:
            _enter_app_patches(stack); app = _make_app(780, 520); stack.callback(app.destroy)
            app.switch_tab("telemetry"); tv = app.telemetry_view
            app._handle_telemetry_data_event(_HOT); app.update_idletasks(); app.update()
            _assert_header_fit(self, tv, tv.telemetry_canvas.winfo_width())
            app.geometry("720x500+-2500+-2500"); app.update_idletasks(); app.update()
            _assert_header_fit(self, tv, tv.telemetry_canvas.winfo_width())
            tv.set_compact_view(); app.update_idletasks(); app.update()
            _assert_header_fit(self, tv, tv.telemetry_canvas.winfo_width())


if __name__ == "__main__":
    unittest.main()
