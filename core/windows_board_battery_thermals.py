# -*- coding: utf-8 -*-
"""core.windows_board_battery_thermals: Battery IOCTL, distinct ACPI board zones, and LHM SubHardware."""

import ctypes, os, re
from ctypes import wintypes
from typing import Any, Dict, List, Optional, Sequence
from core.thermal_tier_readers import _WMI_RULES, _match_sensor_key, _safe_attr, _set_max
from core.windows_storage_thermals import _close_handle_safe, _st, get_kernel32, open_win32_device
from core.windows_thermal_fallback import (
    _PDH_ZONE_QUERIES, _read_pdh_query_max, expand_pdh_paths, get_pdh_dll, kelvin_to_celsius, parse_temp_c,
)

_DIGCF_PRESENT_IFACE, _GENERIC_RW, _GENERIC_READ = 0x00000012, 0xC0000000, 0x80000000
_IOCTL_BATTERY_QUERY_TAG, _IOCTL_BATTERY_QUERY_INFORMATION = 0x00294040, 0x00294044
# BatteryTemperature enum value = 2 per Windows SDK batclass.h (0=Info, 1=Granularity, 2=Temperature).
_BATTERY_TEMPERATURE_LEVEL = 2
_INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
_PDH_INST_RE = re.compile(r"\(([^()]+)\)")
_BOARD_ZONE_TOKENS = ("pch", "vrm", "mobo", "motherboard", "mainboard", "chipset", "ambient", "chassis", "board", "sys")
_CPU_ZONE_BLOCKED = ("cpu", "pkg", "package", "core", "tctl", "tdie")

_GUID = _st("_GUID", [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD), ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)])
_GUID_DEVCLASS_BATTERY = _GUID(0x72631E54, 0x78A4, 0x11D0, (ctypes.c_ubyte * 8)(0xBC, 0xF7, 0x00, 0xAA, 0x00, 0xB7, 0xB3, 0x2A))
_SP_DEVICE_INTERFACE_DATA = _st("_SP_DEVICE_INTERFACE_DATA", [("cbSize", wintypes.DWORD), ("InterfaceClassGuid", _GUID), ("Flags", wintypes.DWORD), ("Reserved", ctypes.c_void_p)])
_BATTERY_QUERY_INFORMATION = _st("_BATTERY_QUERY_INFORMATION", [("BatteryTag", wintypes.ULONG), ("InformationLevel", wintypes.ULONG), ("AtRate", wintypes.LONG)])


def _get_setupapi(setupapi_dll: Any = None) -> Any:
    """Return setupapi.dll handle configured with 64-bit safe SetupDi signatures."""
    if setupapi_dll is not None: return setupapi_dll
    if os.name != "nt": return None
    sapi = ctypes.WinDLL("setupapi", use_last_error=True)
    wtype = getattr(ctypes, "WinDLL", None)
    if isinstance(wtype, type) and isinstance(sapi, wtype) and not getattr(sapi, "_ss_sapi_cfg", False):
        sapi.SetupDiGetClassDevsW.argtypes, sapi.SetupDiGetClassDevsW.restype = [ctypes.POINTER(_GUID), wintypes.LPCWSTR, wintypes.HWND, wintypes.DWORD], wintypes.HANDLE
        sapi.SetupDiEnumDeviceInterfaces.argtypes, sapi.SetupDiEnumDeviceInterfaces.restype = [wintypes.HANDLE, ctypes.c_void_p, ctypes.POINTER(_GUID), wintypes.DWORD, ctypes.POINTER(_SP_DEVICE_INTERFACE_DATA)], wintypes.BOOL
        sapi.SetupDiGetDeviceInterfaceDetailW.argtypes, sapi.SetupDiGetDeviceInterfaceDetailW.restype = [wintypes.HANDLE, ctypes.POINTER(_SP_DEVICE_INTERFACE_DATA), ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p], wintypes.BOOL
        sapi.SetupDiDestroyDeviceInfoList.argtypes, sapi.SetupDiDestroyDeviceInfoList.restype = [wintypes.HANDLE], wintypes.BOOL
        sapi._ss_sapi_cfg = True
    return sapi

def _iter_battery_paths(setupapi: Any) -> List[str]:
    """Enumerate Windows battery interface device paths via SetupDiGetClassDevsW."""
    hdev = setupapi.SetupDiGetClassDevsW(ctypes.byref(_GUID_DEVCLASS_BATTERY), None, None, _DIGCF_PRESENT_IFACE)
    if hdev in (None, 0, -1, _INVALID_HANDLE_VALUE): return []
    paths, cb_detail = [], (8 if ctypes.sizeof(ctypes.c_void_p) == 8 else 6)
    try:
        for idx in range(8):
            iface = _SP_DEVICE_INTERFACE_DATA(cbSize=ctypes.sizeof(_SP_DEVICE_INTERFACE_DATA))
            if not setupapi.SetupDiEnumDeviceInterfaces(hdev, None, ctypes.byref(_GUID_DEVCLASS_BATTERY), idx, ctypes.byref(iface)): break
            req = wintypes.DWORD(0)
            setupapi.SetupDiGetDeviceInterfaceDetailW(hdev, ctypes.byref(iface), None, 0, ctypes.byref(req), None)
            if req.value <= 4: continue
            buf = (ctypes.c_ubyte * req.value)()
            ctypes.cast(buf, ctypes.POINTER(wintypes.DWORD)).contents.value = cb_detail
            if not setupapi.SetupDiGetDeviceInterfaceDetailW(hdev, ctypes.byref(iface), ctypes.byref(buf), req.value, None, None): continue
            path = ctypes.wstring_at(ctypes.addressof(buf) + 4)
            if path: paths.append(path)
    finally:
        try: setupapi.SetupDiDestroyDeviceInfoList(hdev)
        except Exception: pass
    return paths

def _read_one_battery_temp_c(k32: Any, device_path: str) -> Optional[float]:
    """Query IOCTL_BATTERY_QUERY_TAG and BatteryTemperature (tenths of Kelvin) on one battery."""
    handle = open_win32_device(k32, device_path, _GENERIC_RW) or open_win32_device(k32, device_path, _GENERIC_READ)
    if handle is None: return None
    try:
        wait_ms, tag, ret = wintypes.DWORD(0), wintypes.ULONG(0), wintypes.DWORD(0)
        ok = k32.DeviceIoControl(handle, _IOCTL_BATTERY_QUERY_TAG, ctypes.byref(wait_ms), ctypes.sizeof(wait_ms), ctypes.byref(tag), ctypes.sizeof(tag), ctypes.byref(ret), None)
        if not ok or tag.value == 0: return None
        query, raw_k = _BATTERY_QUERY_INFORMATION(tag.value, _BATTERY_TEMPERATURE_LEVEL, 0), wintypes.ULONG(0)
        ok2 = k32.DeviceIoControl(handle, _IOCTL_BATTERY_QUERY_INFORMATION, ctypes.byref(query), ctypes.sizeof(query), ctypes.byref(raw_k), ctypes.sizeof(raw_k), ctypes.byref(ret), None)
        return None if (not ok2 or raw_k.value in (0, 0xFFFFFFFF)) else kelvin_to_celsius(raw_k.value, 10.0)
    except Exception: return None
    finally: _close_handle_safe(k32, handle)

def read_windows_battery_temp_c(setupapi_dll: Any = None, kernel32_dll: Any = None) -> Optional[float]:
    """Return max plausible Windows battery temperature via IOCTL_BATTERY_QUERY_INFORMATION."""
    setupapi, k32 = _get_setupapi(setupapi_dll), get_kernel32(kernel32_dll)
    if setupapi is None or k32 is None: return None
    vals = [t for p in _iter_battery_paths(setupapi) for t in (_read_one_battery_temp_c(k32, p),) if t is not None]
    return max(vals) if vals else None

def _extract_zone_instance(pdh_path: str) -> str:
    """Extract the thermal zone instance name inside parentheses of a PDH counter path."""
    m = _PDH_INST_RE.search(str(pdh_path or ""))
    return m.group(1) if m else str(pdh_path or "")

def is_verified_board_zone(zone_name: str) -> bool:
    """Return True only when zone_name explicitly denotes a non-CPU board/chipset/ambient zone."""
    low = str(zone_name or "").strip().lower()
    if not low or any(tok in low for tok in _CPU_ZONE_BLOCKED): return False
    return any(tok in low for tok in _BOARD_ZONE_TOKENS)

def read_windows_board_temp_c(pdh_dll: Any = None) -> Optional[float]:
    """Read verified non-CPU board/chipset/ambient PDH thermal zone temp; return None if generic."""
    if os.name != "nt" and pdh_dll is None: return None
    pdh = pdh_dll if pdh_dll is not None else get_pdh_dll()
    if pdh is None: return None
    for wildcard_path, divisor in _PDH_ZONE_QUERIES:
        try:
            paths = expand_pdh_paths(pdh, wildcard_path)
            board_paths = [p for p in paths if is_verified_board_zone(_extract_zone_instance(p))]
            temp_c = _read_pdh_query_max(pdh, board_paths, divisor) if board_paths else None
            if temp_c is not None: return temp_c
        except Exception: continue
    return None


def _safe_seq(node: Any, attr: str) -> Any:
    """Read an attribute defaulting None to an empty tuple without BoolOp bloat."""
    val = _safe_attr(node, attr)
    return () if val is None else val


def _safe_low(node: Any, attr: str) -> str:
    """Read an attribute as lowercase stripped string."""
    val = _safe_attr(node, attr)
    return "" if val is None else str(val).lower()


def _clr_meta(node: Any, prefix: str = "") -> str:
    """Build normalized metadata string from a CLR hardware or sensor object."""
    parts = [prefix] if prefix else []
    for attr in ("HardwareType", "Identifier", "Name"):
        val = _safe_attr(node, attr)
        if val is not None: parts.append(str(val))
    return " ".join(parts)


def _walk_clr_node(node: Any, out: Dict[str, Optional[float]], depth: int = 0, parent_meta: str = "") -> None:
    """Traverse CLR IHardware and SubHardware nodes safely without breaking mock doubles."""
    if node is None or depth > 3:
        return
    if depth > 0:
        upd = getattr(node, "Update", None)
        if callable(upd):
            try: upd()
            except Exception: pass
    meta = _clr_meta(node, parent_meta)
    for sensor in _safe_seq(node, "Sensors"):
        if _safe_low(sensor, "SensorType") == "temperature":
            _set_max(out, _match_sensor_key(f"{meta} {_safe_low(sensor, 'Name')}", _WMI_RULES), parse_temp_c(_safe_attr(sensor, "Value")))
    for sub in _safe_seq(node, "SubHardware"):
        _walk_clr_node(sub, out, depth + 1, meta)


def read_lhm_subhardware_thermals(comp: Any, out: Dict[str, Optional[float]]) -> bool:
    """Populate missing thermal slots from CLR SubHardware (SuperIO) on real PyLHM monitors."""
    if comp is None:
        return False
    mb_mon = getattr(comp, "_motherboard_monitor", None)
    if mb_mon is not None and hasattr(mb_mon, "IsBatteryEnabled") and not getattr(mb_mon, "IsBatteryEnabled", False):
        try: mb_mon.IsBatteryEnabled = True
        except Exception: pass
    before = sum(1 for v in out.values() if v is not None)
    for attr in dir(comp):
        if attr.endswith("_monitor"):
            for hw in _safe_seq(getattr(comp, attr, None), "Hardware"):
                _walk_clr_node(hw, out, 0)
    return sum(1 for v in out.values() if v is not None) > before


def _clr_node_temps(node: Any) -> List[float]:
    """Extract plausible Temperature sensor values from one CLR hardware/subhardware node."""
    out: List[float] = []
    for s in _safe_seq(node, "Sensors"):
        if _safe_low(s, "SensorType") != "temperature":
            continue
        val = parse_temp_c(_safe_attr(s, "Value"))
        if val is not None: out.append(val)
    return out


def read_lhm_clr_igpu_temp(comp: Any, igpu_names: Sequence[str], matcher: Any) -> Optional[float]:
    """Read dedicated iGPU temperature from real PyLHM _gpu_monitor CLR Hardware/SubHardware."""
    gpu_mon = getattr(comp, "_gpu_monitor", None)
    if gpu_mon is None:
        return None
    vals: List[float] = []
    for hw in _safe_seq(gpu_mon, "Hardware"):
        hw_type = _safe_low(hw, "HardwareType")
        if "gpu" not in hw_type or "cpu" in hw_type or not matcher(_clr_meta(hw), igpu_names):
            continue
        for node in (hw, *_safe_seq(hw, "SubHardware")):
            vals.extend(_clr_node_temps(node))
    return max(vals) if vals else None


__all__ = ["is_verified_board_zone", "read_lhm_clr_igpu_temp", "read_lhm_subhardware_thermals", "read_windows_battery_temp_c", "read_windows_board_temp_c"]
