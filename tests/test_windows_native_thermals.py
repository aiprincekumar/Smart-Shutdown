# -*- coding: utf-8 -*-
"""
tests.test_windows_native_thermals: Unit & regression tests for 64-bit HANDLE safety,
NVMe/SATA storage thermals, Battery IOCTL, ACPI/Board separation, PyLHM SubHardware,
IGpuProbe unified CPU+GPU flags, Non-Fabrication, and Rule 28 AST/BOM parity.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import ast, ctypes, os, sys, unittest
from ctypes import wintypes
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from core.igpu_probe import IGpuProbe
from core.thermal_sensors import THERMAL_KEYS, ThermalProbe
from core.windows_board_battery_thermals import (
    _BATTERY_TEMPERATURE_LEVEL, _IOCTL_BATTERY_QUERY_INFORMATION, _IOCTL_BATTERY_QUERY_TAG,
    is_verified_board_zone, read_windows_battery_temp_c, read_windows_board_temp_c,
)
from core.windows_storage_thermals import (
    _IOCTL_STORAGE_QUERY_PROPERTY, _STORAGE_DEV_TEMP_PID,
    get_kernel32, open_win32_device, read_nvme_storage_temp_c, read_windows_storage_temp_c, read_wmi_storage_temp_c,
)
from core.windows_thermal_fallback import _PDH_MORE_DATA, kelvin_to_celsius

ROOT_DIR = Path(__file__).resolve().parent.parent
_CTRL = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith)
_INVALID_HANDLE = ctypes.c_void_p(-1).value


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


class _FakeBoardPdh:
    """Hermetic mock of Win32 pdh.dll for ACPI/Board zone classification tests."""

    def __init__(self, zone_values: dict) -> None:
        self.zone_values, self._next_hq, self._next_hc, self._counters = zone_values, 10, 100, {}

    def PdhOpenQueryW(self, _ds, _ud, phq) -> int:
        phq._obj.value = self._next_hq
        self._next_hq += 1
        return 0

    def PdhExpandWildCardPathW(self, *args) -> int:
        paths = list(self.zone_values.get(args[1], {}).keys())
        if not paths:
            return 0xC0000BB8
        payload = "\x00".join(paths) + "\x00\x00"
        args[3]._obj.value = len(payload)
        if not args[2]:
            return _PDH_MORE_DATA
        args[2][:len(payload)] = payload
        return 0

    def PdhAddEnglishCounterW(self, *args) -> int:
        hc = self._next_hc
        self._next_hc += 1
        self._counters[hc] = args[1]
        args[3]._obj.value = hc
        return 0

    def PdhCollectQueryData(self, _hq) -> int:
        return 0

    def PdhGetFormattedCounterValue(self, *args) -> int:
        path = self._counters[args[0].value]
        for mapping in self.zone_values.values():
            if path in mapping:
                cstatus, dval = mapping[path]
                args[3]._obj.CStatus, args[3]._obj.u.doubleValue = cstatus, dval
                return 0
        return 0x800007D5

    def PdhCloseQuery(self, _hq) -> int:
        return 0


def _make_nvme_k32(entries: list, handle: int = 0x00000123456789AB, raise_io: bool = False) -> MagicMock:
    """Build a mock kernel32 DLL serving STORAGE_TEMPERATURE_DATA_DESCRIPTOR."""
    k32 = MagicMock()
    k32.CreateFileW.return_value = handle
    seen_pids = []
    k32._seen_pids = seen_pids

    def _ioctl(*args) -> int:
        code, in_p, out_p = args[1], args[2], args[4]
        if raise_io:
            raise OSError("DeviceIoControl failed")
        if code != _IOCTL_STORAGE_QUERY_PROPERTY:
            return 0
        seen_pids.append(in_p._obj.PropertyId)
        desc = out_p._obj
        desc.InfoCount = len(entries)
        for idx, (temp, over_t, under_t) in enumerate(entries):
            desc.TemperatureInfo[idx].Temperature = temp
            desc.TemperatureInfo[idx].OverThreshold = over_t
            desc.TemperatureInfo[idx].UnderThreshold = under_t
        return 1

    k32.DeviceIoControl.side_effect = _ioctl
    return k32


def _make_battery_mocks(dev_path: str, raw_tenths_k: int) -> tuple:
    """Build (setupapi_mock, k32_mock, seen_levels) for BatteryTemperature IOCTL tests."""
    sapi, k32, seen_levels = MagicMock(), MagicMock(), []
    sapi.SetupDiGetClassDevsW.return_value = 0x1000 if dev_path else _INVALID_HANDLE
    sapi.SetupDiEnumDeviceInterfaces.side_effect = lambda *args: 1 if (dev_path and args[3] == 0) else 0

    def _detail(*args) -> int:
        buf, req = args[2], args[4]
        raw = (dev_path + "\x00").encode("utf-16-le")
        if buf is None:
            req._obj.value = 4 + len(raw)
            return 0
        ctypes.memmove(ctypes.addressof(buf._obj) + 4, raw, len(raw))
        return 1

    def _ioctl(*args) -> int:
        code, in_p, out_p = args[1], args[2], args[4]
        if code == _IOCTL_BATTERY_QUERY_TAG:
            out_p._obj.value = 1
            return 1
        if code == _IOCTL_BATTERY_QUERY_INFORMATION:
            seen_levels.append(int(in_p._obj.InformationLevel))
            out_p._obj.value = raw_tenths_k
            return 1
        return 0

    sapi.SetupDiGetDeviceInterfaceDetailW.side_effect = _detail
    k32.CreateFileW.return_value = 0x2000
    k32.DeviceIoControl.side_effect = _ioctl
    return sapi, k32, seen_levels


class TestHandleAndStorageThermals(unittest.TestCase):
    """64-bit HANDLE safety, NVMe IOCTL 51, Admin SATA WMI, and slot cooldown tests."""

    def test_64bit_handle_restype_invalid_skip_and_close_in_finally(self) -> None:
        if os.name == "nt":
            k32_real = get_kernel32()
            self.assertIsNotNone(k32_real)
            self.assertIn(k32_real.CreateFileW.restype, (wintypes.HANDLE, ctypes.c_void_p))

        k32_bad = _make_nvme_k32([(40, 80, 0)], handle=_INVALID_HANDLE)
        self.assertIsNone(open_win32_device(k32_bad, r"\\.\PhysicalDrive0"))
        self.assertIsNone(read_nvme_storage_temp_c(0, kernel32_dll=k32_bad))
        k32_bad.DeviceIoControl.assert_not_called()
        k32_bad.CloseHandle.assert_not_called()

        handle64 = 0x00000123456789AB
        k32_err = _make_nvme_k32([], handle=handle64, raise_io=True)
        self.assertIsNone(read_nvme_storage_temp_c(0, kernel32_dll=k32_err))
        k32_err.CloseHandle.assert_called_once_with(handle64)

    def test_nvme_ioctl51_multi_sensor_zero_sentinel_and_non_windows(self) -> None:
        k32 = _make_nvme_k32([(34, 82, 0), (41, 82, 0), (0, 0, 0), (300, 82, 0)])
        with patch("core.windows_storage_thermals.read_wmi_storage_temp_c", return_value=None):
            self.assertEqual(read_windows_storage_temp_c(max_drives=1, kernel32_dll=k32), 41.0)
        self.assertEqual(k32._seen_pids, [_STORAGE_DEV_TEMP_PID])

        k32_bad_vals = _make_nvme_k32([(0, 0, 0), (300, 85, 0), (-35, 85, 0)])
        self.assertIsNone(read_nvme_storage_temp_c(0, kernel32_dll=k32_bad_vals))

        with patch("core.windows_storage_thermals.os.name", "posix"), patch("ctypes.WinDLL", side_effect=AssertionError("WinDLL called")) as _:
            self.assertIsNone(get_kernel32())
            self.assertIsNone(read_windows_storage_temp_c(max_drives=2))

    def test_sata_wmi_admin_gate_smart_parsing_and_slot_cooldowns(self) -> None:
        with patch("core.windows_storage_thermals.os.name", "nt"), patch("core.windows_storage_thermals.is_windows_admin", return_value=False):
            self.assertIsNone(read_wmi_storage_temp_c())

        smart_buf = bytearray(362)
        smart_buf[2], smart_buf[7] = 0xC2, 39
        smart_buf[14], smart_buf[19] = 0xBE, 43
        rel_rows = [SimpleNamespace(Temperature=0), SimpleNamespace(Temperature=37)]
        smart_rows = [SimpleNamespace(VendorSpecific=bytes(smart_buf))]

        def _fake_wmi(namespace: str = ""):
            if namespace.endswith("\\Storage"):
                return SimpleNamespace(MSFT_StorageReliabilityCounter=lambda: rel_rows)
            return SimpleNamespace(MSStorageDriver_ATAPISmartData=lambda: smart_rows)

        with patch("core.windows_storage_thermals.os.name", "nt"), patch("core.windows_storage_thermals.is_windows_admin", return_value=True), patch.dict(
            sys.modules, {"wmi": SimpleNamespace(WMI=_fake_wmi)}
        ):
            self.assertEqual(read_wmi_storage_temp_c(), 43.0)
            k32_none = _make_nvme_k32([], handle=_INVALID_HANDLE)
            self.assertEqual(read_windows_storage_temp_c(max_drives=1, kernel32_dll=k32_none), 43.0)

        clock, probe = [100.0], ThermalProbe(cache_ttl_sec=3.0, negative_ttl_sec=60.0)
        probe._lhm_unavailable = True
        probe._wmi_unavailable = True
        with patch("core.thermal_sensors.time.monotonic", side_effect=lambda: clock[0]), patch(
            "core.thermal_sensors.read_windows_thermal_fallback", side_effect=lambda out: out.__setitem__("cpu_temp_c", 31.0) or True
        ), patch("core.thermal_sensors.read_windows_storage_temp_c", side_effect=[None, 44.0]) as disk_m, patch(
            "core.thermal_sensors.read_windows_board_temp_c", return_value=None
        ) as board_m, patch("core.thermal_sensors.read_windows_battery_temp_c", return_value=None) as batt_m, patch(
            "core.thermal_sensors.psutil.sensors_temperatures", return_value={}, create=True
        ):
            self.assertIsNone(probe.probe()["disk_temp_c"])
            clock[0] = 105.0
            self.assertIsNone(probe.probe()["disk_temp_c"])
            self.assertEqual((disk_m.call_count, board_m.call_count, batt_m.call_count), (1, 1, 1))
            clock[0] = 165.0
            self.assertEqual(probe.probe()["disk_temp_c"], 44.0)
            self.assertEqual((disk_m.call_count, board_m.call_count, batt_m.call_count), (2, 2, 2))


def _assert_one_rule28_file(case: unittest.TestCase, spec: tuple) -> None:
    """Validate BOM, size/line caps, AST thresholds, and zero-tkinter for one file."""
    rel, max_l, max_b, no_tk = spec
    raw = (ROOT_DIR / rel).read_bytes()
    case.assertTrue(raw.startswith(b"\xef\xbb\xbf") and not raw.startswith(b"\xef\xbb\xbf\xef\xbb\xbf"), rel)
    case.assertLess(len(raw), max_b, rel)
    src = raw.decode("utf-8-sig")
    case.assertLess(len(src.splitlines()), max_l, rel)
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            case.assertLessEqual((node.end_lineno or node.lineno) - node.lineno + 1, 50, f"{rel}:{node.name}")
            case.assertLessEqual(_ast_depth(node), 4, f"{rel}:{node.name}")
            case.assertLessEqual(_cyclomatic(node), 10, f"{rel}:{node.name}")
            case.assertLessEqual(len(node.args.posonlyargs) + len(node.args.args) + len(node.args.kwonlyargs), 4, f"{rel}:{node.name}")
        elif no_tk and _is_tk_import(node):
            case.fail(f"Forbidden tkinter import in {rel}")


def _is_tk_import(node: ast.AST) -> bool:
    """Return True if an AST import node references tkinter."""
    if isinstance(node, ast.Import):
        return any("tkinter" in a.name for a in node.names)
    return isinstance(node, ast.ImportFrom) and bool(node.module) and ("tkinter" in str(node.module))


class TestBatteryBoardPyLhmAndRule28(unittest.TestCase):
    """Battery IOCTL, ACPI/Board non-fabrication, PyLHM SubHardware, iGPU, and Rule 28."""

    def test_battery_ioctl_zero_device_valid_kelvin_and_sentinels(self) -> None:
        self.assertEqual(_BATTERY_TEMPERATURE_LEVEL, 2)
        sapi0, k32_0, _ = _make_battery_mocks("", 0)
        self.assertIsNone(read_windows_battery_temp_c(setupapi_dll=sapi0, kernel32_dll=k32_0))

        sapi, k32, levels = _make_battery_mocks(r"\\?\acpi#pnp0c0a#1", 3052)
        self.assertEqual(read_windows_battery_temp_c(setupapi_dll=sapi, kernel32_dll=k32), kelvin_to_celsius(3052, 10.0))
        self.assertEqual(levels, [2])
        k32.CloseHandle.assert_called_once_with(0x2000)
        sapi.SetupDiDestroyDeviceInfoList.assert_called_once_with(0x1000)

        for sentinel in (0, 0xFFFFFFFF):
            sapi_s, k32_s, _ = _make_battery_mocks(r"\\?\acpi#pnp0c0a#1", sentinel)
            self.assertIsNone(read_windows_battery_temp_c(setupapi_dll=sapi_s, kernel32_dll=k32_s))

    def test_board_acpi_non_fabrication_vs_explicit_board_zone(self) -> None:
        for z in ("TZ00", "TZ01", "Thermal Zone 0", r"\_TZ.TZ00", "CPU Package", "PCH CPU"):
            self.assertFalse(is_verified_board_zone(z), z)
        for z in ("PCH", "VRM", "System Board", "Motherboard Ambient"):
            self.assertTrue(is_verified_board_zone(z), z)

        hp = r"\Thermal Zone Information(*)\High Precision Temperature"
        pdh_cpu_only = _FakeBoardPdh({hp: {
            r"\Thermal Zone Information(\_TZ.TZ00)\High Precision Temperature": (0, 3030.0),
            r"\Thermal Zone Information(TZ01)\High Precision Temperature": (0, 3100.0),
            r"\Thermal Zone Information(Thermal Zone 0)\High Precision Temperature": (0, 3110.0),
        }})
        self.assertIsNone(read_windows_board_temp_c(pdh_dll=pdh_cpu_only))

        pdh_mixed = _FakeBoardPdh({hp: {
            r"\Thermal Zone Information(TZ00)\High Precision Temperature": (0, 3500.0),
            r"\Thermal Zone Information(System Board PCH)\High Precision Temperature": (0, 3152.0),
        }})
        self.assertEqual(read_windows_board_temp_c(pdh_dll=pdh_mixed), kelvin_to_celsius(3152.0, 10.0))

    def test_pylhm_subhardware_dict_clr_and_is_battery_enabled(self) -> None:
        class _DictComp:
            def __init__(self, **_kw) -> None:
                self.load_sucess = True
                self.cpu, self.gpu, self.storage, self.battery, self.controller = {}, {}, {}, {}, {}
                self.motherboard = {"LPC": {"SubHardware": {"NCT6798D": {"Temperature": {"System": 44.3}}}}}

        p1 = ThermalProbe()
        with patch.dict(sys.modules, {"PyLibreHardwareMonitor": SimpleNamespace(Computer=_DictComp)}):
            res1 = p1._query_pylhm()
        self.assertEqual(res1["mobo_temp_c"], 44.3)
        self.assertIsNone(res1["cpu_temp_c"])

        updated = []
        sub_node = SimpleNamespace(
            HardwareType="SuperIO", Identifier="/lpc/nct6798d", Name="NCT6798D",
            Update=lambda: updated.append(True), SubHardware=[],
            Sensors=[SimpleNamespace(SensorType="Temperature", Name="Motherboard", Value=45.6)],
        )
        mb_mon = SimpleNamespace(IsBatteryEnabled=False, Hardware=[SimpleNamespace(HardwareType="Motherboard", Identifier="/mb", Name="H110", Sensors=[], SubHardware=[sub_node])])

        class _ClrComp:
            def __init__(self, **_kw) -> None:
                self.load_sucess = True
                self.cpu = self.gpu = self.storage = self.battery = self.motherboard = self.controller = {}
                self._motherboard_monitor = mb_mon

        p2 = ThermalProbe()
        with patch.dict(sys.modules, {"PyLibreHardwareMonitor": SimpleNamespace(Computer=_ClrComp)}):
            res2 = p2._query_pylhm()
        self.assertTrue(mb_mon.IsBatteryEnabled)
        self.assertEqual((len(updated), res2["mobo_temp_c"], res2["cpu_temp_c"]), (1, 45.6, None))

    def test_igpu_init_lhm_fallback_and_non_fabrication(self) -> None:
        seen_kw = []

        class _UnifiedGpuComp:
            def __init__(self, IsCpuEnabled=False, IsGpuEnabled=False) -> None:
                seen_kw.append((IsCpuEnabled, IsGpuEnabled))
                self.load_sucess = True
                self._gpu_monitor = SimpleNamespace(IsCpuEnabled=False, Hardware=[])
                self.gpu = {"Intel(R) UHD Graphics 630": {"SubHardware": {"GT": {"Temperature": {"GPU Core": 54.0}}}}}

        g1 = IGpuProbe()
        with patch.dict(sys.modules, {"PyLibreHardwareMonitor": SimpleNamespace(Computer=_UnifiedGpuComp)}):
            self.assertEqual(g1._query_lhm_temp(["intel(r) uhd graphics 630"], 100.0), 54.0)
        self.assertEqual(seen_kw, [(True, True)])
        self.assertTrue(g1._lhm_computer._gpu_monitor.IsCpuEnabled)

        class _LegacyGpuComp:
            def __init__(self, IsGpuEnabled=False) -> None:
                seen_kw.append(("legacy", IsGpuEnabled))
                self.load_sucess = True
                self.gpu = {"Intel(R) UHD Graphics 630": {"Temperature": {"GPU Core": 51.5}}}

        g2 = IGpuProbe()
        with patch.dict(sys.modules, {"PyLibreHardwareMonitor": SimpleNamespace(Computer=_LegacyGpuComp)}):
            self.assertEqual(g2._query_lhm_temp(["intel(r) uhd graphics 630"], 100.0), 51.5)
        self.assertIn(("legacy", True), seen_kw)

        class _CpuOnlyLeakComp:
            def __init__(self, **_kw) -> None:
                self.load_sucess = True
                self.cpu = {"Intel Core i5-8500": {"Temperature": {"CPU Package": 63.0}}}
                self.gpu = {"Intel(R) UHD Graphics 630": {"Temperature": {"CPU Package": 63.0}}}
                self.storage = self.battery = self.motherboard = self.controller = {}
                self._gpu_monitor = SimpleNamespace(Hardware=[SimpleNamespace(
                    HardwareType="Cpu", Identifier="/intelcpu/0", Name="CPU", SubHardware=[],
                    Sensors=[SimpleNamespace(SensorType="Temperature", Name="CPU Package", Value=63.0)],
                )])

        p3, g3 = ThermalProbe(), IGpuProbe()
        with patch.dict(sys.modules, {"PyLibreHardwareMonitor": SimpleNamespace(Computer=_CpuOnlyLeakComp)}):
            t_res = p3._query_pylhm()
            ig_temp = g3._query_lhm_temp(["intel(r) uhd graphics 630"], 100.0)
        self.assertEqual(t_res["cpu_temp_c"], 63.0)
        self.assertEqual((t_res["gpu_temp_c"], t_res["disk_temp_c"], t_res["mobo_temp_c"], t_res["battery_temp_c"], ig_temp), (None, None, None, None, None))

    def test_rule28_ast_bom_line_caps_and_zero_tkinter(self) -> None:
        targets = (
            ("core/windows_storage_thermals.py", 200, 16384, True),
            ("core/windows_board_battery_thermals.py", 200, 16384, True),
            ("core/thermal_sensors.py", 175, 16384, True),
            ("core/thermal_tier_readers.py", 140, 8192, True),
            ("core/igpu_probe.py", 260, 16384, True),
            ("tests/test_windows_native_thermals.py", 400, 24576, False),
            ("tests/test_multi_thermal_dual_sparklines.py", 400, 24576, False),
        )
        for spec in targets:
            _assert_one_rule28_file(self, spec)


if __name__ == "__main__":
    unittest.main()
