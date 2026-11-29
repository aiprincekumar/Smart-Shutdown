# -*- coding: utf-8 -*-
"""core.windows_storage_thermals: Non-admin NVMe IOCTL 51 and Admin SATA WMI storage thermals."""

import ctypes, os
from ctypes import wintypes
from typing import Any, List, Optional, Tuple
from core.windows_thermal_fallback import is_windows_admin, parse_temp_c, wmi_com_scope

_FILE_SHARE_RW, _OPEN_EXISTING, _IOCTL_STORAGE_QUERY_PROPERTY = 0x00000003, 3, 0x002D1400
_STORAGE_DEV_TEMP_PID, _PROPERTY_STD_QUERY, _MAX_TEMP_INFOS = 51, 0, 8
_INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
_SMART_TEMP_IDS: Tuple[int, ...] = (0xC2, 0xBE)


def _st(name: str, fields: List[Tuple[str, Any]]) -> Any:
    """Create a ctypes.Structure subclass cleanly for Win32 ABI structs."""
    return type(name, (ctypes.Structure,), {"_fields_": fields})


_STORAGE_PROPERTY_QUERY = _st("_STORAGE_PROPERTY_QUERY", [
    ("PropertyId", wintypes.DWORD), ("QueryType", wintypes.DWORD), ("AdditionalParameters", ctypes.c_ubyte * 1),
])
_STORAGE_TEMPERATURE_INFO = _st("_STORAGE_TEMPERATURE_INFO", [
    ("Index", wintypes.WORD), ("Temperature", ctypes.c_short), ("OverThreshold", ctypes.c_short),
    ("UnderThreshold", ctypes.c_short), ("OverThresholdChangable", ctypes.c_ubyte),
    ("UnderThresholdChangable", ctypes.c_ubyte), ("EventGenerated", ctypes.c_ubyte),
    ("Reserved0", ctypes.c_ubyte), ("Reserved1", wintypes.DWORD),
])
_STORAGE_TEMPERATURE_DATA_DESCRIPTOR = _st("_STORAGE_TEMPERATURE_DATA_DESCRIPTOR", [
    ("Version", wintypes.DWORD), ("Size", wintypes.DWORD), ("CriticalTemperature", ctypes.c_short),
    ("WarningTemperature", ctypes.c_short), ("InfoCount", wintypes.WORD),
    ("Reserved0", ctypes.c_ubyte * 2), ("Reserved1", wintypes.DWORD * 2),
    ("TemperatureInfo", _STORAGE_TEMPERATURE_INFO * _MAX_TEMP_INFOS),
])


def get_kernel32(kernel32_dll: Any = None) -> Any:
    """Return kernel32 handle with 64-bit safe CreateFileW, DeviceIoControl, and CloseHandle."""
    if kernel32_dll is not None:
        return kernel32_dll
    if os.name != "nt":
        return None
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    wtype = getattr(ctypes, "WinDLL", None)
    if isinstance(wtype, type) and isinstance(k32, wtype) and not getattr(k32, "_ss_k32_cfg", False):
        k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        k32.CreateFileW.restype = wintypes.HANDLE
        k32.DeviceIoControl.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
        k32.DeviceIoControl.restype = wintypes.BOOL
        k32.CloseHandle.argtypes, k32.CloseHandle.restype = [wintypes.HANDLE], wintypes.BOOL
        k32._ss_k32_cfg = True
    return k32


def open_win32_device(k32: Any, device_path: str, access: int = 0) -> Any:
    """Open a Win32 device path safely and reject NULL or INVALID_HANDLE_VALUE."""
    try:
        handle = k32.CreateFileW(device_path, access, _FILE_SHARE_RW, None, _OPEN_EXISTING, 0, None)
    except Exception:
        return None
    return None if handle in (None, 0, -1, _INVALID_HANDLE_VALUE) else handle


def _close_handle_safe(k32: Any, handle: Any) -> None:
    """Close an open Win32 HANDLE ignoring handle-cleanup exceptions."""
    try:
        k32.CloseHandle(handle)
    except Exception:
        pass


def _parse_storage_temp_descriptor(desc: _STORAGE_TEMPERATURE_DATA_DESCRIPTOR) -> Optional[float]:
    """Extract maximum plausible Celsius temperature from STORAGE_TEMPERATURE_DATA_DESCRIPTOR."""
    count = min(int(getattr(desc, "InfoCount", 0) or 0), _MAX_TEMP_INFOS)
    vals: List[float] = []
    for idx in range(count):
        info = desc.TemperatureInfo[idx]
        raw_t = getattr(info, "Temperature", None)
        if raw_t == 0 and getattr(info, "OverThreshold", 0) == 0 and getattr(info, "UnderThreshold", 0) == 0:
            continue
        val = parse_temp_c(raw_t)
        if val is not None:
            vals.append(val)
    return max(vals) if vals else None


def read_nvme_storage_temp_c(drive_idx: int, kernel32_dll: Any = None) -> Optional[float]:
    """Query StorageDeviceTemperatureProperty (51) on PhysicalDriveN without admin rights."""
    k32 = get_kernel32(kernel32_dll)
    if k32 is None:
        return None
    handle = open_win32_device(k32, f"\\\\.\\PhysicalDrive{int(drive_idx)}", 0)
    if handle is None:
        return None
    try:
        query, desc, ret = _STORAGE_PROPERTY_QUERY(_STORAGE_DEV_TEMP_PID, _PROPERTY_STD_QUERY), _STORAGE_TEMPERATURE_DATA_DESCRIPTOR(), wintypes.DWORD(0)
        ok = k32.DeviceIoControl(handle, _IOCTL_STORAGE_QUERY_PROPERTY, ctypes.byref(query), ctypes.sizeof(query), ctypes.byref(desc), ctypes.sizeof(desc), ctypes.byref(ret), None)
        return _parse_storage_temp_descriptor(desc) if ok else None
    except Exception:
        return None
    finally:
        _close_handle_safe(k32, handle)


def _parse_smart_vendor_temp(vendor_bytes: Any) -> Optional[float]:
    """Parse ATA SMART VendorSpecific table (attributes 0xC2 / 0xBE) into Celsius."""
    if not vendor_bytes:
        return None
    try:
        vs = bytes(vendor_bytes)
    except Exception:
        return None
    vals: List[float] = []
    for off in range(2, min(len(vs) - 11, 362), 12):
        if vs[off] not in _SMART_TEMP_IDS:
            continue
        raw_c = int(vs[off + 5])
        val = parse_temp_c(raw_c) if raw_c > 0 else None
        if val is not None:
            vals.append(val)
    return max(vals) if vals else None


def _query_wmi_sata_temps(wmi_mod: Any) -> List[float]:
    """Query Admin-only Windows Storage Reliability Counter and ATA SMART temperature rows."""
    vals: List[float] = []
    try:
        for row in (wmi_mod.WMI(namespace="root\\Microsoft\\Windows\\Storage").MSFT_StorageReliabilityCounter() or ()):
            raw = getattr(row, "Temperature", None)
            val = parse_temp_c(raw) if raw not in (None, 0) else None
            if val is not None: vals.append(val)
    except Exception: pass
    try:
        for row in (wmi_mod.WMI(namespace="root\\WMI").MSStorageDriver_ATAPISmartData() or ()):
            val = _parse_smart_vendor_temp(getattr(row, "VendorSpecific", None))
            if val is not None: vals.append(val)
    except Exception: pass
    return vals


def read_wmi_storage_temp_c() -> Optional[float]:
    """Read Admin-gated SATA/Storage WMI temperatures inside a COM apartment scope."""
    if os.name != "nt" or not is_windows_admin():
        return None
    try: import wmi  # type: ignore
    except (ImportError, AttributeError): return None
    with wmi_com_scope():
        vals = _query_wmi_sata_temps(wmi)
    return max(vals) if vals else None


def read_windows_storage_temp_c(max_drives: int = 16, kernel32_dll: Any = None) -> Optional[float]:
    """Return max plausible Windows storage temperature across NVMe IOCTL 51 and Admin SATA."""
    vals = [t for idx in range(max(0, int(max_drives))) for t in (read_nvme_storage_temp_c(idx, kernel32_dll=kernel32_dll),) if t is not None]
    sata = read_wmi_storage_temp_c()
    if sata is not None:
        vals.append(sata)
    return max(vals) if vals else None


__all__ = ["get_kernel32", "open_win32_device", "read_nvme_storage_temp_c", "read_windows_storage_temp_c", "read_wmi_storage_temp_c"]
