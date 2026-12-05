# -*- coding: utf-8 -*-
"""
tests.test_windows_thermal_fallback: Unit & integration tests for non-admin Windows
PDH thermal fallback, COM apartment worker-thread scope, per-tier cooldowns, and
TelemetryView live dual-pill / Trace-2 integration.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import ast, atexit, builtins, ctypes, gc, sys, threading, unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from core.config import SettingsConfig
from core.monitoring_registry import DEFAULT_MONITORING_FEATURES
try:
    from core.igpu_probe import IGpuProbe
except ImportError:
    IGpuProbe = None  # type: ignore[misc,assignment]
from core.telemetry_collector import TelemetryCollector
from core.thermal_sensors import THERMAL_KEYS, ThermalProbe
from core.windows_thermal_fallback import (
    _PDH_MORE_DATA, can_init_pylhm_computer, is_windows_admin, kelvin_to_celsius, parse_finite_float, parse_temp_c,
    read_pdh_thermal_zone_c, read_windows_thermal_fallback, refresh_lhm_computer, sanitize_pylhm_atexit, wmi_com_scope,
)
from gui.unified_app import UnifiedSentinelApp

ROOT_DIR = Path(__file__).resolve().parent.parent
_CTRL = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith)


def _ast_depth(node: ast.AST, d: int = 0) -> int:
    """Compute maximum control-flow nesting depth inside a function AST node."""
    best = d
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        best = max(best, _ast_depth(child, d + 1 if isinstance(child, _CTRL) else d))
    return best


def _cyclomatic(node: ast.AST) -> int:
    """Compute approximate cyclomatic complexity of a function AST node."""
    score = 1
    for child in ast.walk(node):
        if isinstance(child, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith, ast.ExceptHandler, ast.IfExp)):
            score += 1
        elif isinstance(child, ast.BoolOp):
            score += max(0, len(child.values) - 1)
    return score


class _FakePdh:
    """Deterministic in-memory mock of Win32 pdh.dll for hermetic PDH tests."""

    def __init__(self, zone_values: dict, collect_rc: int = 0, open_rc: int = 0) -> None:
        self.zone_values, self.collect_rc, self.open_rc = zone_values, collect_rc, open_rc
        self.closed_queries, self._next_hq, self._next_hc, self._queries, self._counters = [], 10, 100, {}, {}

    def PdhOpenQueryW(self, _ds, _ud, phq) -> int:
        if self.open_rc != 0:
            return self.open_rc
        hq = self._next_hq
        self._next_hq += 1
        self._queries[hq] = []
        phq._obj.value = hq
        return 0

    def PdhExpandWildCardPathW(self, *args) -> int:
        wpath, buf, plen = args[1], args[2], args[3]
        paths = list(self.zone_values.get(wpath, {}).keys())
        if not paths:
            return 0xC0000BB8
        payload = "\x00".join(paths) + "\x00\x00"
        if not buf:
            plen._obj.value = len(payload)
            return _PDH_MORE_DATA
        buf[:len(payload)] = payload
        plen._obj.value = len(payload)
        return 0

    def PdhAddEnglishCounterW(self, *args) -> int:
        hq, path, phc = args[0], args[1], args[3]
        hc = self._next_hc
        self._next_hc += 1
        self._queries[hq.value].append(hc)
        self._counters[hc] = path
        phc._obj.value = hc
        return 0

    def PdhCollectQueryData(self, _hq) -> int:
        return self.collect_rc

    def PdhGetFormattedCounterValue(self, *args) -> int:
        hc, pval = args[0], args[3]
        path = self._counters[hc.value]
        for mapping in self.zone_values.values():
            if path in mapping:
                cstatus, dval = mapping[path]
                pval_obj = pval._obj
                pval_obj.CStatus = cstatus
                pval_obj.u.doubleValue = dval
                return 0
        return 0x800007D5

    def PdhCloseQuery(self, hq) -> int:
        self.closed_queries.append(hq.value)
        return 0


class TestRule28AndRequirements(unittest.TestCase):
    """Rule 28 AST/BOM/size budgets and aligned requirements.txt checks."""

    def _assert_module_ast(self, rel: str, tree: ast.AST) -> None:
        """Validate Rule 28 function budgets and zero tkinter in core modules."""
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                fl = (node.end_lineno or node.lineno) - node.lineno + 1
                self.assertLessEqual(fl, 50, f"{rel}:{node.name}")
                self.assertLessEqual(_ast_depth(node), 4, f"{rel}:{node.name}")
                self.assertLessEqual(_cyclomatic(node), 10, f"{rel}:{node.name}")
                self.assertLessEqual(len(node.args.args) + len(node.args.posonlyargs), 4, f"{rel}:{node.name}")
            elif rel.startswith("core/") and isinstance(node, ast.Import):
                self.assertFalse(any("tkinter" in a.name for a in node.names), rel)
            elif rel.startswith("core/") and isinstance(node, ast.ImportFrom) and node.module:
                self.assertNotIn("tkinter", node.module, rel)

    def test_rule28_bom_ast_and_requirements_alignment(self) -> None:
        budgets = (
            ("core/windows_thermal_fallback.py", 150, 8192),
            ("core/thermal_sensors.py", 175, 12288),
            ("core/thermal_tier_readers.py", 140, 8192),
            ("core/system_metrics.py", 175, 16384),
            ("tests/test_windows_thermal_fallback.py", 380, 24576),
        )
        for rel, max_l, max_b in budgets:
            raw = (ROOT_DIR / rel).read_bytes()
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"), rel)
            self.assertFalse(raw.startswith(b"\xef\xbb\xbf\xef\xbb\xbf"), rel)
            self.assertLess(len(raw), max_b, rel)
            src = raw.decode("utf-8-sig")
            self.assertLess(len(src.splitlines()), max_l, rel)
            self._assert_module_ast(rel, ast.parse(src))
        req_raw = (ROOT_DIR / "requirements.txt").read_bytes()
        self.assertFalse(req_raw.startswith(b"\xef\xbb\xbf"))
        req_lines = [ln.strip() for ln in req_raw.decode("utf-8").splitlines() if ln.strip() and not ln.strip().startswith("#")]
        for dep in ("pywin32>=306", "PyLibreHardwareMonitor>=0.2.0", "wmi>=1.5.1"):
            self.assertIn(dep, req_lines)


class TestWindowsThermalFallbackAndComScope(unittest.TestCase):
    """Unit tests for COM worker-thread scope, parsers, and Windows PDH fallback."""

    def test_parsers_and_refresh_lhm_hook(self) -> None:
        self.assertIsNone(parse_finite_float(True))
        self.assertIsNone(parse_temp_c(150.5))
        self.assertEqual(kelvin_to_celsius(3030.0, 10.0), 29.9)
        self.assertIsNone(kelvin_to_celsius(2731.5, 10.0))
        self.assertIsNone(kelvin_to_celsius(3000.0, 0.0))
        called = []
        refresh_lhm_computer(SimpleNamespace(update=lambda: called.append("u")))
        refresh_lhm_computer(SimpleNamespace(refresh=lambda: called.append("r")))
        refresh_lhm_computer(SimpleNamespace())
        self.assertEqual(called, ["u", "r"])

    def test_wmi_com_scope_lifecycle_and_thread_safety(self) -> None:
        events = []
        fake_com = SimpleNamespace(CoInitialize=lambda: events.append("init"), CoUninitialize=lambda: events.append("uninit"))
        with patch.dict(sys.modules, {"pythoncom": fake_com}), \
             patch("core.windows_thermal_fallback.gc.collect", side_effect=lambda: events.append("gc")):
            with wmi_com_scope():
                events.append("body")
            with self.assertRaises(RuntimeError), wmi_com_scope():
                raise RuntimeError("boom")
        self.assertEqual(events, ["init", "body", "gc", "uninit", "init", "gc", "uninit"])

        events.clear()
        changed_com = SimpleNamespace(
            CoInitialize=lambda: (_ for _ in ()).throw(OSError("RPC_E_CHANGED_MODE")),
            CoUninitialize=lambda: events.append("uninit"),
        )
        with patch.dict(sys.modules, {"pythoncom": changed_com}), wmi_com_scope():
            events.append("body")
        self.assertEqual(events, ["body"])

        real_import = builtins.__import__
        with patch("builtins.__import__", side_effect=lambda n, *a, **k: (_ for _ in ()).throw(ImportError(n)) if n == "pythoncom" else real_import(n, *a, **k)), wmi_com_scope():
            events.append("no_com")
        self.assertEqual(events[-1], "no_com")

    def test_pdh_high_precision_fallback_and_cleanup(self) -> None:
        hp = r"\Thermal Zone Information(*)\High Precision Temperature"
        tp = r"\Thermal Zone Information(*)\Temperature"
        pdh_hp = _FakePdh({hp: {"tz0": (0, 3010.0), "tz1": (0, 3030.0), "bad": (0, 0.0)}})
        self.assertEqual(read_pdh_thermal_zone_c(pdh_hp), 29.9)
        self.assertEqual(len(pdh_hp.closed_queries), 1)

        pdh_std = _FakePdh({hp: {"hp_tz0": (1, 0.0)}, tp: {"tp_tz0": (0, 305.0)}})
        self.assertEqual(read_pdh_thermal_zone_c(pdh_std), 31.9)
        self.assertEqual(len(pdh_std.closed_queries), 2)

        pdh_fail = _FakePdh({hp: {"tz0": (0, 3010.0)}}, collect_rc=1)
        self.assertIsNone(read_pdh_thermal_zone_c(pdh_fail))
        self.assertEqual(len(pdh_fail.closed_queries), 1)

        pdh_no_open = _FakePdh({}, open_rc=1)
        self.assertIsNone(read_pdh_thermal_zone_c(pdh_no_open))

        out = {"cpu_temp_c": None}
        with patch("core.windows_thermal_fallback.os.name", "nt"), patch("core.windows_thermal_fallback.read_pdh_thermal_zone_c", return_value=33.4):
            self.assertTrue(read_windows_thermal_fallback(out))
        self.assertEqual(out["cpu_temp_c"], 33.4)
        with patch("core.windows_thermal_fallback.os.name", "posix"):
            self.assertFalse(read_windows_thermal_fallback({"cpu_temp_c": None}))

    def test_pylhm_non_admin_guard_and_atexit_sanitizer(self) -> None:
        real_lhm_cls = type("Computer", (), {})
        real_lhm_cls.__module__ = "PyLibreHardwareMonitor.computer"
        mock_cls = type("FakeComputer", (), {})
        with patch("core.windows_thermal_fallback.os.name", "nt"), patch("core.windows_thermal_fallback.is_windows_admin", return_value=False):
            self.assertFalse(can_init_pylhm_computer(real_lhm_cls))
            self.assertTrue(can_init_pylhm_computer(mock_cls))
        with patch("core.windows_thermal_fallback.os.name", "nt"), patch("core.windows_thermal_fallback.is_windows_admin", return_value=True):
            self.assertTrue(can_init_pylhm_computer(real_lhm_cls))
        with patch("core.windows_thermal_fallback.os.name", "posix"):
            self.assertTrue(can_init_pylhm_computer(real_lhm_cls))
            self.assertFalse(is_windows_admin())

        mon_cpu = SimpleNamespace(Close=lambda: None)
        mon_gpu = SimpleNamespace(Close=lambda: None)
        with patch("core.windows_thermal_fallback.atexit.unregister", wraps=atexit.unregister) as unreg_spy:
            atexit.register(mon_cpu.Close)
            atexit.register(mon_gpu.Close)
            sanitize_pylhm_atexit(SimpleNamespace(_cpu_monitor=mon_cpu, _gpu_monitor=mon_gpu))
            unreg_spy.assert_any_call(mon_cpu.Close)
            unreg_spy.assert_any_call(mon_gpu.Close)

        init_calls = []
        guarded_cls = type("Computer", (), {"__init__": lambda self, **_k: init_calls.append(1)})
        guarded_cls.__module__ = "PyLibreHardwareMonitor.computer"
        tp = ThermalProbe(cache_ttl_sec=0.0, negative_ttl_sec=60.0)
        with patch("core.windows_thermal_fallback.os.name", "nt"), \
             patch("core.windows_thermal_fallback.is_windows_admin", return_value=False), \
             patch.dict(sys.modules, {"PyLibreHardwareMonitor": SimpleNamespace(Computer=guarded_cls)}):
            self.assertIsNone(tp._query_pylhm())
            if IGpuProbe is not None:
                igpu = IGpuProbe(cache_ttl_sec=0.0, negative_ttl_sec=60.0)
                self.assertIsNone(igpu._query_lhm_temp(["intel(r) uhd graphics"], 100.0))
                self.assertFalse(igpu._lhm_unavailable)
        self.assertEqual(init_calls, [])
        self.assertFalse(tp._lhm_unavailable)


class TestCooldownAndTelemetryViewIntegration(unittest.TestCase):
    """Tests for per-tier negative cooldowns, worker-thread COM scope, and TelemetryView live update."""

    def test_per_tier_cooldown_prevents_3s_retry_storm(self) -> None:
        clock = [100.0]
        lhm_inits, lhm_reads, wmi_calls = [], [], []

        class _NullComputer:
            def __init__(self, **_kw) -> None:
                lhm_inits.append(clock[0])
                self.load_sucess = True
                self.gpu = self.storage = self.battery = self.motherboard = self.controller = {}

            @property
            def cpu(self):
                lhm_reads.append(clock[0])
                return {"i5": {"Temperature": {"Package": None}}}

        def _deny_wmi(namespace: str = ""):
            wmi_calls.append(namespace)
            raise PermissionError("access denied")

        def _fake_pdh_fill(out):
            out["cpu_temp_c"] = 31.2
            return True

        probe = ThermalProbe(cache_ttl_sec=3.0, negative_ttl_sec=60.0)
        with patch("core.thermal_sensors.time.monotonic", side_effect=lambda: clock[0]), \
             patch.dict(sys.modules, {"PyLibreHardwareMonitor": SimpleNamespace(Computer=_NullComputer), "wmi": SimpleNamespace(WMI=_deny_wmi)}), \
             patch("core.thermal_sensors.read_windows_thermal_fallback", side_effect=_fake_pdh_fill) as pdh_mock, \
             patch("core.thermal_sensors.psutil.sensors_temperatures", return_value={}, create=True):
            self.assertEqual(probe.probe()["cpu_temp_c"], 31.2)
            self.assertEqual((len(lhm_inits), len(lhm_reads), len(wmi_calls), pdh_mock.call_count), (1, 1, 3, 1))
            clock[0] = 104.0
            self.assertEqual(probe.probe()["cpu_temp_c"], 31.2)
            self.assertEqual((len(lhm_inits), len(lhm_reads), len(wmi_calls), pdh_mock.call_count), (1, 1, 3, 2))
            clock[0] = 165.0
            self.assertEqual(probe.probe()["cpu_temp_c"], 31.2)
            self.assertEqual((len(lhm_inits), len(lhm_reads), len(wmi_calls), pdh_mock.call_count), (1, 2, 6, 3))

    def test_worker_thread_com_scope_and_telemetry_view_live_pill(self) -> None:
        com_threads = []
        fake_com = SimpleNamespace(
            CoInitialize=lambda: com_threads.append(("init", threading.get_ident())),
            CoUninitialize=lambda: com_threads.append(("uninit", threading.get_ident())),
        )
        probe = ThermalProbe(cache_ttl_sec=0.0, negative_ttl_sec=60.0)
        probe._lhm_unavailable = True
        results = {}

        def _worker() -> None:
            with patch.dict(sys.modules, {"pythoncom": fake_com, "wmi": SimpleNamespace(WMI=lambda namespace="": (_ for _ in ()).throw(RuntimeError("no ohm")))}), \
                 patch("core.thermal_sensors.read_windows_thermal_fallback", side_effect=lambda out: out.__setitem__("cpu_temp_c", 29.9) or True), \
                 patch("core.thermal_sensors.psutil.sensors_temperatures", return_value={}, create=True):
                results["tid"] = threading.get_ident()
                results["therm"] = probe.probe()

        gc.collect()
        t = threading.Thread(target=_worker)
        t.start()
        t.join()
        self.assertEqual(results["therm"]["cpu_temp_c"], 29.9)
        self.assertEqual(com_threads, [("init", results["tid"]), ("uninit", results["tid"])])

        fake_store = MagicMock()
        fake_store.get_events.return_value = []
        fake_store.query_events.return_value = []
        with ExitStack() as stack:
            stack.enter_context(patch("gui.unified_app.create_system_tray_icon", return_value=None))
            stack.enter_context(patch("gui.unified_app.get_runtime_history_store", return_value=fake_store))
            stack.enter_context(patch("core.coordinator.get_runtime_history_store", return_value=fake_store))
            stack.enter_context(patch("core.audio.is_audio_stream_active", return_value=False))
            stack.enter_context(patch("core.process_tree.get_process_tree_telemetry", return_value={"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}))
            stack.enter_context(patch("core.system_metrics.GpuProbe.probe", return_value={"gpu_percent": None, "gpu_temp_c": None}))
            stack.enter_context(patch("core.thermal_sensors.ThermalProbe.probe", return_value={"cpu_temp_c": 29.9, **{k: None for k in THERMAL_KEYS if k != "cpu_temp_c"}}))
            thermals_on = {**DEFAULT_MONITORING_FEATURES, "thermals": True}
            snap = TelemetryCollector().sample(SettingsConfig(audio_inhibit_enabled=False, monitoring_features=thermals_on))
            app = UnifiedSentinelApp(config=SettingsConfig(execution_mode="Simulation", monitoring_features=thermals_on), dry_run=True, auto_start=False)
            stack.callback(app.destroy)
            app.withdraw()
            app.attributes("-alpha", 0.0)
            app.geometry("780x520+-2500+-2500")
            app.switch_tab("telemetry")
            app._handle_telemetry_data_event(snap)
            app.update_idletasks()
            self.assertEqual(app.telemetry_view.temp_pill_cpu.cget("text").strip(), "🌡 30°C")
            self.assertTrue(app.telemetry_view.spark_cpu.is_dual)
            self.assertEqual(app.telemetry_view.spark_cpu.buffer2[-1], 29.9)

    def test_pdh_runs_when_pylhm_and_wmi_missing_and_skips_if_cpu_present(self) -> None:
        real_import = builtins.__import__

        def _deny(name, *args, **kwargs):
            if name in ("PyLibreHardwareMonitor", "wmi"):
                raise ImportError(name)
            return real_import(name, *args, **kwargs)

        hp = r"\Thermal Zone Information(*)\High Precision Temperature"
        fake_pdh = _FakePdh({hp: {"tz0": (0, 3030.0)}})
        probe = ThermalProbe(cache_ttl_sec=0.0, negative_ttl_sec=60.0)
        with patch("builtins.__import__", side_effect=_deny), \
             patch("core.windows_thermal_fallback.get_pdh_dll", return_value=fake_pdh), \
             patch("core.windows_thermal_fallback.os.name", "nt"), \
             patch("core.thermal_sensors.psutil.sensors_temperatures", return_value={}, create=True):
            self.assertEqual(probe.probe()["cpu_temp_c"], 29.9)
            self.assertTrue(probe._lhm_unavailable and probe._wmi_unavailable)
            self.assertEqual(probe.probe()["cpu_temp_c"], 29.9)

        p_wmi = ThermalProbe(cache_ttl_sec=0.0, negative_ttl_sec=60.0)
        p_wmi._lhm_unavailable = True
        wmi_mod = SimpleNamespace(WMI=lambda namespace="": SimpleNamespace(
            Sensor=lambda SensorType="": [SimpleNamespace(Identifier="/cpu/0", Parent="/cpu", Name="Pkg", Value=58.0)],
            MSAcpi_ThermalZoneTemperature=lambda: [],
        ))
        with patch.dict(sys.modules, {"wmi": wmi_mod}), \
             patch("core.thermal_sensors.read_windows_thermal_fallback") as pdh_spy, \
             patch("core.thermal_sensors.psutil.sensors_temperatures", return_value={}, create=True):
            self.assertEqual(p_wmi.probe()["cpu_temp_c"], 58.0)
            pdh_spy.assert_not_called()


if __name__ == "__main__":
    unittest.main()
