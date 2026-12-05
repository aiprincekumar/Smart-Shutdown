# -*- coding: utf-8 -*-
"""
tests.test_igpu_probe_and_cards: Universal iGPU classification, PDH/CIM,
zero CPU-temp fabrication, anti-bleeding, formatters, Tk layout & Rule 28.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import ast, ctypes, json, subprocess, sys, tkinter as tk, unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from core.config import SettingsConfig
from core.igpu_probe import IGpuProbe, classify_integrated_adapter, collect_igpu_metrics
from core.igpu_win32_dxgi import PdhGpuEngineSampler, aggregate_gpu_engine_samples, extract_luid_token, query_d3dkmt_temp_c
from core.monitoring_registry import MONITORING_FEATURE_SPECS, MONITORING_KEYS
from core.system_metrics import collect_system_metrics
from core.telemetry_collector import TelemetryCollector, evaluate_hardware_block
from core.thermal_sensors import ThermalProbe
from core.thermal_tier_readers import _WMI_RULES, _match_sensor_key
from core.windows_thermal_fallback import _PDH_MORE_DATA
from gui.app_event_bridge import apply_save_settings
from gui.components.health_summary import HEALTH_CARD_SPECS, format_health_tooltip
from gui.components.health_system_cards import SYSTEM_HEALTH_CARD_SPECS, format_gpu_card, format_igpu_card
from gui.components.telemetry_sparklines import SPARKLINE_SPECS, extract_sparkline_sample
from gui.components.telemetry_specs import TELEMETRY_CARD_FORMATTERS as _FMTS, TELEMETRY_CARD_SPECS
from gui.components.telemetry_thermal_specs import extract_dual_thermal_sample, format_igpu_usage_pill
from gui.theme import STATUS_AMBER as _A, STATUS_CRIMSON as _C, STATUS_EMERALD as _E, STATUS_SLATE as _S
from gui.unified_app import UnifiedSentinelApp

ROOT_DIR = Path(__file__).resolve().parent.parent
_CTRL = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith)
_P = "core.igpu_probe."
_ig = lambda p=None, t=None: {"igpu_percent": p, "igpu_temp_c": t}


class _FakeGpuPdh:
    """In-memory mock of Win32 pdh.dll for PdhGpuEngineSampler tests."""

    def __init__(self, entries: tuple, collect_rc: int = 0) -> None:
        self.entries, self.collect_rc, self.closed, self._keep = entries, collect_rc, 0, []

    def PdhOpenQueryW(self, *args) -> int:
        args[2]._obj.value = 11
        return 0

    def PdhAddEnglishCounterW(self, *args) -> int:
        args[3]._obj.value = 22
        return 0

    def PdhCollectQueryData(self, _hq) -> int:
        return self.collect_rc

    def PdhGetFormattedCounterArrayW(self, *args) -> int:
        from core.igpu_win32_dxgi import _PDH_FMT_COUNTERVALUE_ITEM_W
        pbuf_sz, pcnt, pbuf = args[2], args[3], args[4]
        arr_t = _PDH_FMT_COUNTERVALUE_ITEM_W * len(self.entries)
        pcnt._obj.value = len(self.entries)
        if pbuf is None:
            pbuf_sz._obj.value = ctypes.sizeof(arr_t)
            return _PDH_MORE_DATA
        arr = arr_t()
        for idx, (name, st, val) in enumerate(self.entries):
            arr[idx].szName, arr[idx].FmtValue.CStatus, arr[idx].FmtValue.u.doubleValue = name, st, val
        self._keep.append(arr)
        ctypes.memmove(ctypes.byref(pbuf._obj), ctypes.byref(arr), ctypes.sizeof(arr))
        return 0

    def PdhCloseQuery(self, _hq) -> int:
        self.closed += 1
        return 0


def _ast_depth(node: ast.AST, d: int = 0) -> int:
    """Compute maximum control-flow nesting depth inside an AST node."""
    best = d
    for ch in ast.iter_child_nodes(node):
        if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        best = max(best, _ast_depth(ch, d + 1 if isinstance(ch, _CTRL) else d))
    return best


def _enter_app_patches(stack: ExitStack) -> dict:
    """Apply strict hermetic patches preventing OS, tray, startup, or daemon mutations."""
    net = SimpleNamespace(bytes_recv=0, bytes_sent=0)
    sys_m = {
        "ram_percent": 40.0, "ram_used_gb": 6.4, "ram_total_gb": 16.0, "disk_percent": 50.0,
        "disk_used_gb": 250.0, "disk_total_gb": 500.0, "uptime_sec": 300, "battery_percent": None,
        "battery_plugged": None, "gpu_percent": None, "gpu_temp_c": None, **_ig(),
        **{k: None for k in ("cpu_temp_c", "disk_temp_c", "battery_temp_c", "mobo_temp_c")},
    }
    tree = {"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}
    targets = (
        ("tray", "gui.unified_app.create_system_tray_icon", None), ("store", "core.coordinator.get_runtime_history_store", None),
        ("save_cfg", "gui.app_event_bridge.save_settings_config", True), ("sync_win", "gui.app_event_bridge.sync_windows_startup", None),
        ("startup_ro", "gui.components.settings_view.is_startup_enabled", False), ("audio", "core.audio.is_audio_stream_active", False),
        ("tree", "core.process_tree.get_process_tree_telemetry", tree), ("tree_busy", "core.process_tree.is_process_tree_busy", False),
        ("cpu", "core.telemetry_collector.psutil.cpu_percent", 2.0), ("net", "core.telemetry_collector.psutil.net_io_counters", net),
        ("sys", "core.telemetry_collector.collect_system_metrics", sys_m), ("tick", "core.input_hook.get_last_input_tick", 1000),
        ("idle_u", "core.input_hook.get_user_idle_seconds", 0.0), ("idle_g", "core.input_hook.get_idle_seconds", 0.0),
    )
    return {k: stack.enter_context(patch(t, return_value=v)) for k, t, v in targets}


def _make_app(w: int = 780, h: int = 520) -> UnifiedSentinelApp:
    """Instantiate an offscreen UnifiedSentinelApp settled at w x h."""
    app = UnifiedSentinelApp(
        config=SettingsConfig(execution_mode="Simulation", monitoring_features={k: True for k in MONITORING_KEYS}),
        dry_run=True,
        auto_start=False,
    )
    app.withdraw(); app.attributes("-alpha", 0.0); app.geometry(f"{w}x{h}+-2500+-2500")
    app.update_idletasks(); app.update()
    return app


def _assert_igpu_header_fit(case: unittest.TestCase, tv, key: str = "igpu") -> None:
    """Assert zero overlap and zero horizontal clipping on igpu header and pills."""
    card, _, pill = tv.telemetry_cards[key]
    tp, hdr = tv.telemetry_temp_pills[key], card.winfo_children()[0]
    title = hdr.winfo_children()[0]
    case.assertLessEqual(card.winfo_reqwidth(), tv.telemetry_canvas.winfo_width())
    case.assertLess(title.winfo_x() + title.winfo_width(), tp.winfo_x())
    case.assertLessEqual(tp.winfo_x() + tp.winfo_width(), pill.winfo_x())
    case.assertLessEqual(pill.winfo_x() + pill.winfo_width(), hdr.winfo_width())


class TestIGpuClassificationAndProbe(unittest.TestCase):
    """Batteries 1 & 2: Cross-vendor classification, PDH/CIM, TTL cache, and anti-bleeding."""

    def test_universal_vendor_classification_and_luid_tokens(self) -> None:
        self.assertEqual(extract_luid_token(0, 0x1A2B), "luid_0x00000000_0x00001a2b")
        self.assertEqual(extract_luid_token(-1, 0x10), "luid_0xffffffff_0x00000010")
        igpus = (
            {"name": "Intel(R) UHD Graphics 770", "vendor_id": 0x8086, "dedicated_mb": 128.0, "shared_mb": 8192.0, "flags": 0},
            {"name": "AMD Radeon(TM) Graphics", "vendor_id": 0x1002, "dedicated_mb": 512.0, "shared_mb": 7936.0, "flags": 0},
            {"name": "Qualcomm(R) Adreno(TM) X1-85 GPU", "vendor_id": 0x5143, "dedicated_mb": 0.0, "shared_mb": 16384.0, "pnp_id": "ACPI\\QCOM0D0A\\0"},
            {"name": "ARM Mali-G715", "vendor_id": 0x13B5, "dedicated_mb": 0.0, "shared_mb": 4096.0, "pnp_id": "ACPI\\ARMH0001"},
            {"name": "Generic WDDM UMA", "vendor_id": 0x9999, "dedicated_mb": 256.0, "shared_mb": 4096.0, "flags": 0},
        )
        for d in igpus:
            self.assertTrue(classify_integrated_adapter(d), d["name"])
        dgpu = {"name": "NVIDIA GeForce RTX 4080", "vendor_id": 0x10DE, "dedicated_mb": 16384.0, "shared_mb": 8192.0, "luid": "luid_0x00000000_0x00011111"}
        igpu = {**igpus[2], "luid": "luid_0x00000000_0x00022222"}
        for bad in (
            dgpu, {"name": "AMD Radeon RX 7800 XT", "vendor_id": 0x1002, "dedicated_mb": 16384.0, "shared_mb": 8192.0},
            {"name": "Microsoft Basic Render Driver", "vendor_id": 0x1414, "flags": 0x2},
            {"name": "Remote Display", "flags": 0x1}, {"name": "Virtual Adapter", "software_device": True, "pnp_id": "ROOT\\DISPLAY\\0000"},
        ):
            self.assertFalse(classify_integrated_adapter(bad), bad["name"])

        probe = IGpuProbe()
        with patch(f"{_P}discover_dxgi_adapters", return_value=[dgpu, igpu]):
            adaps, luids, names = probe._discover_integrated()
        self.assertEqual((len(adaps), luids, names), (1, ["luid_0x00000000_0x00022222"], ["qualcomm(r) adreno(tm) x1-85 gpu"]))
        with patch(f"{_P}discover_dxgi_adapters", return_value=[dgpu]):
            self.assertEqual(probe.probe(), _ig())

    def test_pdh_aggregation_and_sampler(self) -> None:
        l1, l2 = "luid_0x00000000_0x00001234", "luid_0x00000000_0x00009999"
        samples = ((f"pid_1_{l1}_phys_0_eng_0", 12.4), ("pid_2_luid_0x0_0x1234_phys_0_eng_0", 15.2), (f"pid_3_{l2}_phys_0_eng_0", 98.0), ("bad", "nan"))
        self.assertEqual(aggregate_gpu_engine_samples(samples, [l1]), 27.6)
        fake = _FakeGpuPdh(((f"pid_1_{l1}_phys_0_eng_0", 0, 18.2), (f"pid_2_{l1}_phys_0_eng_0", 0, 6.4), (f"pid_3_{l1}_phys_0_eng_1", 1, 99.0)))
        sampler = PdhGpuEngineSampler(pdh_dll=fake)
        self.assertEqual((sampler.sample([l1]), sampler.sample([l1])), ((None, True), (99.0, True)))
        sampler.close()
        self.assertEqual(fake.closed, 1)

    def test_cim_fallback_and_ttl_cache(self) -> None:
        l1, l2, clock = "luid_0x00000000_0x00001234", "luid_0x00000000_0x00009999", [100.0]
        igpu = [{"name": "AMD Radeon(TM) Graphics", "vendor_id": 0x1002, "dedicated_mb": 512.0, "shared_mb": 8192.0, "luid": l1}]
        rows = json.dumps([{"Name": f"pid_5_{l1}_phys_0_eng_0", "UtilizationPercentage": 31.5}, {"Name": f"pid_6_{l2}_phys_0_eng_0", "UtilizationPercentage": 90.0}])
        p = IGpuProbe(cache_ttl_sec=3.0, negative_ttl_sec=60.0)
        p._pdh = SimpleNamespace(sample=lambda _l: (None, False), close=lambda: None)
        with patch(f"{_P}time.monotonic", side_effect=lambda: clock[0]), patch(f"{_P}os.name", "nt"), \
             patch(f"{_P}discover_dxgi_adapters", return_value=igpu), patch(f"{_P}query_d3dkmt_temp_c", return_value=52.0) as t_m, \
             patch(f"{_P}subprocess.run", return_value=SimpleNamespace(returncode=0, stdout=rows)) as c_m:
            self.assertEqual(p.probe(include_thermal=False), _ig(31.5))
            t_m.assert_not_called()
            _, kw = c_m.call_args
            self.assertFalse(kw["shell"]); self.assertLessEqual(kw["timeout"], 0.8)
            self.assertEqual(kw["creationflags"], getattr(subprocess, "CREATE_NO_WINDOW", 0))
            clock[0] = 101.0; self.assertEqual(p.probe(include_thermal=True), _ig(31.5, 52.0))
            clock[0] = 103.0; self.assertEqual(p.probe(include_thermal=True), _ig(31.5, 52.0))
            self.assertEqual(c_m.call_count, 2)
            clock[0] = 105.0; self.assertEqual(p.probe(include_thermal=False), _ig(31.5))
            self.assertEqual(t_m.call_count, 1)

        cold = IGpuProbe(cache_ttl_sec=3.0, negative_ttl_sec=60.0)
        cold._pdh = SimpleNamespace(sample=lambda _l: (None, True), close=lambda: None)
        with patch(f"{_P}time.monotonic", side_effect=lambda: clock[0]), \
             patch(f"{_P}discover_dxgi_adapters", side_effect=[igpu, []]) as d_m, \
             patch(f"{_P}_discover_wmi_adapters", return_value=[]) as w_m:
            cold.probe(include_thermal=False)
            for ts in (105.3, 105.7, 135.0):
                clock[0] = ts; cold.probe(include_thermal=False)
            self.assertEqual((d_m.call_count, w_m.call_count), (2, 1))

    def test_dedicated_thermal_zero_cpu_leak_and_antibleeding(self) -> None:
        adap = {"luid_high": 0, "luid_low": 1, "luid": "luid_0x00000000_0x00000001", "name": "Intel(R) UHD Graphics 770", "vendor_id": 0x8086, "dedicated_mb": 128.0, "shared_mb": 8192.0}
        with patch("core.igpu_win32_dxgi._get_win_dll", return_value=object()), patch("core.igpu_win32_dxgi._query_d3dkmt_by_luid", side_effect=[{"temp_deci": 545}, {"temp_deci": 0}]):
            self.assertEqual((query_d3dkmt_temp_c([adap]), query_d3dkmt_temp_c([adap])), (54.5, None))

        cpu_lhm = SimpleNamespace(Computer=lambda **_kw: SimpleNamespace(load_sucess=True, gpu={"Intel(R) Core(TM) i7": {"Temperature": {"CPU Package": 78.0}}}))
        cpu_wmi = [SimpleNamespace(Identifier="/intelcpu/0/temperature/0", Parent="/intelcpu/0", Name="CPU Package", Value=78.0)]
        igpu = IGpuProbe(cache_ttl_sec=0.0, negative_ttl_sec=0.0)
        igpu._pdh = SimpleNamespace(sample=lambda _l: (25.0, True), close=lambda: None)
        with patch(f"{_P}discover_dxgi_adapters", return_value=[adap]), patch(f"{_P}query_d3dkmt_temp_c", return_value=None), \
             patch.dict(sys.modules, {"PyLibreHardwareMonitor": cpu_lhm, "wmi": SimpleNamespace(WMI=lambda **_kw: SimpleNamespace(Sensor=lambda **_k: cpu_wmi))}), \
             patch(f"{_P}psutil.sensors_temperatures", return_value={"coretemp": [SimpleNamespace(current=78.0)]}, create=True):
            self.assertEqual(igpu.probe(include_thermal=True), _ig(25.0, None))

        t_stub = SimpleNamespace(probe=lambda: {"cpu_temp_c": 78.0, "gpu_temp_c": None, "disk_temp_c": 41.0, "battery_temp_c": None, "mobo_temp_c": 44.0})
        sys_res = collect_system_metrics(SimpleNamespace(probe=lambda: {"gpu_percent": None, "gpu_temp_c": None}), t_stub, igpu_probe=SimpleNamespace(probe=lambda include_thermal=True: _ig(25.0)))
        self.assertEqual((sys_res["cpu_temp_c"], sys_res["igpu_percent"], sys_res["igpu_temp_c"]), (78.0, 25.0, None))
        with patch("core.telemetry_collector.collect_system_metrics", return_value=sys_res), patch("core.telemetry_collector.psutil.cpu_percent", return_value=5.0), \
             patch("core.telemetry_collector.psutil.net_io_counters", return_value=SimpleNamespace(bytes_recv=0, bytes_sent=0)), \
             patch("core.process_tree.get_process_tree_telemetry", return_value={"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}), \
             patch("core.audio.is_audio_stream_active", return_value=False):
            snap = TelemetryCollector().sample(SettingsConfig(monitoring_features={k: True for k in MONITORING_KEYS}))
        self.assertEqual((snap["cpu_temp_c"], snap["igpu_percent"], snap["igpu_temp_c"]), (78.0, 25.0, None))

        for bad in ("/gpu-intel-uhd/0/temperature/0", "Intel UHD Graphics", "Intel Iris Xe", "Qualcomm Adreno", "AMD-Integrated iGPU"):
            self.assertIsNone(_match_sensor_key(bad, _WMI_RULES), bad)
        tp = ThermalProbe(cache_ttl_sec=0.0, negative_ttl_sec=0.0); tp._wmi_unavailable = True
        uhd_lhm = SimpleNamespace(Computer=lambda **_kw: SimpleNamespace(load_sucess=True, cpu={}, storage={}, battery={}, motherboard={}, controller={}, gpu={"Intel(R) UHD Graphics": {"Temperature": {"GPU": 56.0}}}))
        with patch.dict(sys.modules, {"PyLibreHardwareMonitor": uhd_lhm}), patch("core.thermal_sensors.psutil.sensors_temperatures", return_value={}, create=True):
            self.assertIsNone(tp.probe()["gpu_temp_c"])
        tp2 = ThermalProbe(cache_ttl_sec=0.0, negative_ttl_sec=0.0); tp2._lhm_unavailable = True
        wmi_uhd = [SimpleNamespace(Identifier="/gpu-intel-uhd/0/temperature/0", Parent="/gpu-intel-uhd/0", Name="GPU Core", Value=56.0)]
        with patch.dict(sys.modules, {"wmi": SimpleNamespace(WMI=lambda **_kw: SimpleNamespace(Sensor=lambda **_k: wmi_uhd))}), patch("core.thermal_sensors.psutil.sensors_temperatures", return_value={}, create=True):
            self.assertIsNone(tp2.probe()["gpu_temp_c"])


class TestIGpuFormattersLabelsAndTkLayout(unittest.TestCase):
    """Batteries 3, 4 & 5: Pure formatters, labels, offscreen Tk dual surfaces, and Rule 28."""

    def test_formatters_explicit_labels_and_dual_sparklines(self) -> None:
        eq = self.assertEqual
        eq(format_igpu_card(_ig()), ("Unavailable", _S, 0.0))
        eq(format_igpu_card(_ig(24.0)), ("24%", _E, 0.24))
        eq(format_igpu_card(_ig(75.0)), ("75%", _A, 0.75))
        eq(format_igpu_card(_ig(24.0, 57.0)), ("24% · 57°C", _E, 0.24))
        eq((format_igpu_usage_pill(_ig()), format_igpu_usage_pill(_ig(91.0))), (("N/A", _S), ("CRIT", _C)))

        f0, f1 = _FMTS["igpu"](_ig(24.0)), _FMTS["igpu"](_ig(24.0, 57.0))
        f2 = _FMTS["igpu"]({**_ig(24.0, 57.0), "monitoring_features": {"thermals": False}})
        eq((f0.metric_text, f0.pill_text, f0.temp_pill_text, f0.temp_pill_color), ("24%", "OK", "🌡 --°C", _S))
        eq((f1.metric_text, f1.pill_text, f1.temp_pill_text, f1.temp_pill_color), ("24% · 57°C", "OK", "🌡 57°C", _E))
        eq((f2.metric_text, f2.temp_pill_text, f2.sub_text), ("24%", None, "iGPU Utilization"))

        eq(extract_dual_thermal_sample("igpu", _ig(120.0, 57.0)), ((100.0, 57.0), 100.0))
        eq(extract_sparkline_sample("igpu", _ig(24.0, 57.0), _ig(24.0)), ((24.0, 57.0), 100.0))
        eq(extract_sparkline_sample("igpu", {**_ig(24.0, 57.0), "monitoring_features": {"thermals": False}}, _ig(24.0)), ((24.0,), 100.0))
        self.assertIsNone(extract_sparkline_sample("igpu", _ig(24.0), {"gpu_percent": 10.0}))

        reg = {s.key: s for s in MONITORING_FEATURE_SPECS}
        dash, tele = {s.key: s for s in HEALTH_CARD_SPECS}, {s.key: s for s in TELEMETRY_CARD_SPECS}
        eq((reg["gpu"].label, reg["igpu"].label, dash["gpu"].label, dash["igpu"].label), ("GPU & Temp", "iGPU & Temp", "GPU & Temp", "iGPU & Temp"))
        eq(tuple(s.key for s in SYSTEM_HEALTH_CARD_SPECS), ("ram", "disk", "gpu", "igpu", "battery", "uptime"))
        eq((tele["gpu"].title, tele["igpu"].title, tele["igpu"].sub_text), ("🎮 GPU & Temp", "🧩 iGPU & Temp", "Integrated iGPU & Core Temp"))
        eq(collect_igpu_metrics(SimpleNamespace(probe=lambda include_thermal=True: _ig(11.0)), include_thermal=False)["igpu_percent"], 11.0)
        eq(format_gpu_card(_ig(80.0, 70.0)), ("Unavailable", _S, 0.0))
        self.assertIn("iGPU: 24%", format_health_tooltip(_ig(24.0)))
        self.assertIsNone(evaluate_hardware_block({"cpu_percent": 1.0, "net_total_kb": 1.0, "audio_active": False, **_ig(99.0, 95.0)}, SettingsConfig()))
        self.assertIn("igpu", SPARKLINE_SPECS)

    def test_offscreen_tk_dual_cards_780_and_720_gating_and_settings(self) -> None:
        with ExitStack() as stack:
            _enter_app_patches(stack)
            app = _make_app(780, 520); stack.callback(app.destroy)
            dv, tv, ev = app.dashboard_view, app.telemetry_view, app._handle_telemetry_data_event
            self.assertIsNot(dv._health_frames["gpu"], dv._health_frames["igpu"])
            self.assertIsNot(tv.card_gpu, tv.card_igpu)
            ev({"gpu_percent": None, "gpu_temp_c": None, **_ig(24.0, 57.0)})
            app.switch_tab("telemetry"); app.update_idletasks(); app.update()
            self.assertEqual((dv.chip_gpu.cget("text"), dv.chip_igpu.cget("text")), ("Unavailable", "24% · 57°C"))
            self.assertEqual((tv.lbl_gpu_metrics.cget("text"), tv.lbl_igpu_metrics.cget("text")), ("Unavailable", "24% · 57°C"))
            self.assertEqual((int(tv.card_gpu.grid_info()["row"]), int(tv.card_gpu.grid_info()["column"])), (4, 0))
            self.assertEqual((int(tv.card_igpu.grid_info()["row"]), int(tv.card_igpu.grid_info()["column"])), (4, 1))
            self.assertEqual((int(tv.card_uptime.grid_info()["row"]), int(tv.card_uptime.grid_info()["columnspan"])), (6, 2))
            ev(_ig(99.0, 89.0)); app.update_idletasks(); _assert_igpu_header_fit(self, tv)

            app.geometry("720x500+-2500+-2500"); app.update_idletasks(); app.update(); _assert_igpu_header_fit(self, tv)
            tv.set_studio_view(True); app.update_idletasks(); app.update(); _assert_igpu_header_fit(self, tv)

            apply_save_settings(app, SettingsConfig(monitoring_features={**app.config.monitoring_features, "thermals": False})); app.update_idletasks()
            self.assertEqual((dv.chip_igpu.cget("text"), tv.lbl_igpu_metrics.cget("text"), tv.temp_pill_igpu.winfo_manager(), tv.spark_igpu.is_dual), ("99%", "99%", "", False))
            ev(_ig(41.0)); self.assertEqual((dv.chip_igpu.cget("text"), tv.lbl_igpu_metrics.cget("text")), ("41%", "41%"))
            ev(_ig(43.0, 65.0)); self.assertEqual((tv.lbl_igpu_metrics.cget("text"), tv.temp_pill_igpu.winfo_manager(), tv.spark_igpu.is_dual), ("43%", "", False))

            apply_save_settings(app, SettingsConfig(monitoring_features={**app.config.monitoring_features, "igpu": False})); app.update_idletasks()
            self.assertEqual((dv._health_frames["igpu"].winfo_manager(), tv.card_igpu.winfo_manager()), ("", ""))
            self.assertEqual(tv.lbl_header.cget("text"), "📊 Real-Time Telemetry Deck (12/13 Active)")
            self.assertEqual((int(tv.card_uptime.grid_info()["row"]), int(tv.card_uptime.grid_info()["column"]), int(tv.card_uptime.grid_info()["columnspan"])), (5, 1, 1))

            app.switch_tab("settings"); app.settings_view.set_subtab("monitoring"); app.update_idletasks()
            opt = next(s for s in app.settings_view._monitoring_sections if s[0] == "optional")
            self.assertEqual((opt[3].cget("text"), len(opt[4]), opt[4][3][1].key), ("(8/8)", 8, "igpu"))
            self.assertEqual((int(opt[4][3][0].grid_info()["row"]), int(opt[4][3][0].grid_info()["column"])), (1, 1))
            self.assertEqual((int(opt[4][7][0].grid_info()["row"]), int(opt[4][7][0].grid_info()["column"])), (3, 1))

    def test_rule28_bom_ast_and_zero_tk_compliance(self) -> None:
        targets = (
            ("core/igpu_probe.py", 260, 16384, True), ("core/igpu_win32_dxgi.py", 220, 16384, True),
            ("core/thermal_tier_readers.py", 140, 8192, True), ("gui/components/health_system_cards.py", 175, 12288, True),
            ("gui/components/telemetry_specs.py", 220, 12288, True), ("gui/components/telemetry_thermal_specs.py", 180, 12288, True),
            ("gui/components/telemetry_sparklines.py", 160, 8192, True), ("tests/test_igpu_probe_and_cards.py", 360, 24576, False),
        )
        for rel, max_l, max_b, no_tk in targets:
            raw = (ROOT_DIR / rel).read_bytes()
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf") and not raw.startswith(b"\xef\xbb\xbf\xef\xbb\xbf"), rel)
            self.assertLess(len(raw), max_b, rel)
            src = raw.decode("utf-8-sig")
            self.assertLess(len(src.splitlines()), max_l, rel)
            tree = ast.parse(src)
            for n in ast.walk(tree):
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    self.assertLessEqual((n.end_lineno or n.lineno) - n.lineno + 1, 50, f"{rel}:{n.name}")
                    self.assertLessEqual(_ast_depth(n), 4, f"{rel}:{n.name}")
                    self.assertLessEqual(len(n.args.posonlyargs) + len(n.args.args) + len(n.args.kwonlyargs), 4, f"{rel}:{n.name}")
                elif no_tk and ((isinstance(n, ast.Import) and any("tkinter" in a.name for a in n.names)) or (isinstance(n, ast.ImportFrom) and n.module and "tkinter" in n.module)):
                    self.fail(f"Forbidden tkinter import in {rel}")


if __name__ == "__main__":
    unittest.main()
