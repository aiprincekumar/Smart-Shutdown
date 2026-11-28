# -*- coding: utf-8 -*-
"""core.windows_thermal_fallback: Non-admin Windows PDH thermal fallback and COM helpers."""

import atexit, ctypes, gc, math, os
from contextlib import contextmanager
from ctypes import wintypes
from typing import Any, Dict, Iterator, List, Optional, Tuple

_PDH_MORE_DATA, _PDH_FMT_DOUBLE = 0x800007D2, 0x00000200
_PDH_ZONE_QUERIES: Tuple[Tuple[str, float], ...] = ((r"\Thermal Zone Information(*)\High Precision Temperature", 10.0), (r"\Thermal Zone Information(*)\Temperature", 1.0))
_VP, _DW, _LW, _SZ = ctypes.c_void_p, wintypes.DWORD, wintypes.LPCWSTR, ctypes.c_size_t
_PdhFmtValueUnion = type("_PdhFmtValueUnion", (ctypes.Union,), {"_fields_": [("longValue", ctypes.c_long), ("doubleValue", ctypes.c_double), ("largeValue", ctypes.c_longlong), ("AnsiStringValue", ctypes.c_char_p), ("WideStringValue", ctypes.c_wchar_p)]})
_PdhFmtCounterValue = type("_PdhFmtCounterValue", (ctypes.Structure,), {"_fields_": [("CStatus", _DW), ("u", _PdhFmtValueUnion)]})
_PDH_SIGS: Tuple[Tuple[str, List[Any]], ...] = (
    ("PdhOpenQueryW", [_LW, _SZ, ctypes.POINTER(_VP)]),
    ("PdhExpandWildCardPathW", [_LW, _LW, wintypes.LPWSTR, ctypes.POINTER(_DW), _DW]),
    ("PdhAddEnglishCounterW", [_VP, _LW, _SZ, ctypes.POINTER(_VP)]),
    ("PdhCollectQueryData", [_VP]),
    ("PdhGetFormattedCounterValue", [_VP, _DW, ctypes.POINTER(_DW), ctypes.POINTER(_PdhFmtCounterValue)]),
    ("PdhCloseQuery", [_VP]),
)

def parse_finite_float(raw: Any) -> Optional[float]:
    """Convert raw numeric value to a finite float, rejecting bool and invalid inputs."""
    if raw is None or isinstance(raw, bool): return None
    try: val = float(raw); return val if math.isfinite(val) else None
    except (TypeError, ValueError): return None

def parse_temp_c(raw: Any) -> Optional[float]:
    """Parse plausible Celsius reading, rejecting bool, non-finite, or out-of-range values."""
    val = parse_finite_float(raw)
    return round(val, 1) if val is not None and -30.0 < val <= 150.0 else None

def kelvin_to_celsius(raw: Any, divisor: float = 1.0) -> Optional[float]:
    """Convert Kelvin (or tenths of Kelvin when divisor=10.0) into bounded Celsius."""
    val = parse_finite_float(raw)
    c = ((val / divisor) - 273.15) if (val is not None and divisor > 0.0) else None
    return parse_temp_c(c) if c is not None and 0.0 < c < 130.0 else None

def is_windows_admin() -> bool:
    """Return True when the Windows process holds Administrator privileges."""
    if os.name != "nt": return False
    try: return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception: return False

def can_init_pylhm_computer(comp_cls: Any) -> bool:
    """Permit PyLHM Computer instantiation only when mocked, non-Windows, or Admin."""
    if os.name != "nt": return True
    mod = getattr(comp_cls, "__module__", "") or ""
    return True if not mod.startswith("PyLibreHardwareMonitor") else is_windows_admin()

def sanitize_pylhm_atexit(comp: Any) -> None:
    """Unregister PyLHM monitor.Close atexit hooks to prevent ZLibNative exit crashes."""
    if comp is None: return
    for attr in dir(comp):
        if not (attr.endswith("_monitor") or attr == "Close"): continue
        target = getattr(comp, attr, None)
        fn = target if attr == "Close" else getattr(target, "Close", None)
        if callable(fn):
            try: atexit.unregister(fn)
            except Exception: pass

def refresh_lhm_computer(comp: Any) -> None:
    """Invoke optional update or refresh method on a PyLHM Computer instance."""
    for name in ("update", "refresh"):
        fn = getattr(comp, name, None)
        if callable(fn):
            try: fn()
            except Exception: pass
            return

@contextmanager
def wmi_com_scope() -> Iterator[None]:
    """Initialize and uninitialize a Windows COM apartment safely on worker threads."""
    try: import pythoncom  # type: ignore
    except (ImportError, AttributeError): yield; return
    initialized = False
    try: pythoncom.CoInitialize(); initialized = True
    except Exception: initialized = False
    try: yield
    finally:
        if initialized:
            try: gc.collect()
            except Exception: pass
            try: pythoncom.CoUninitialize()
            except Exception: pass

def get_pdh_dll() -> Any:
    """Return configured ctypes.windll.pdh handle on Windows, or None if unavailable."""
    if os.name != "nt": return None
    windll = getattr(ctypes, "windll", None)
    pdh = getattr(windll, "pdh", None) if windll is not None else None
    wtype = getattr(ctypes, "WinDLL", None)
    if pdh is not None and wtype and isinstance(pdh, wtype) and not getattr(pdh, "_ss_cfg", False):
        for fn_name, argtypes in _PDH_SIGS:
            fn = getattr(pdh, fn_name); fn.argtypes, fn.restype = argtypes, _DW
        pdh._ss_cfg = True
    return pdh

def expand_pdh_paths(pdh: Any, wildcard_path: str) -> List[str]:
    """Expand a PDH wildcard counter path into concrete instance counter paths."""
    buf_len = _DW(0)
    rc = pdh.PdhExpandWildCardPathW(None, wildcard_path, None, ctypes.byref(buf_len), 0)
    if rc not in (0, _PDH_MORE_DATA) or buf_len.value <= 0: return []
    buf = ctypes.create_unicode_buffer(buf_len.value)
    if pdh.PdhExpandWildCardPathW(None, wildcard_path, buf, ctypes.byref(buf_len), 0) != 0: return []
    return [item for item in ctypes.wstring_at(buf, buf_len.value).split("\x00") if item]

def _read_formatted_celsius(pdh: Any, hc: Any, divisor: float) -> Optional[float]:
    """Read and convert one formatted PDH counter value into bounded Celsius."""
    val, ctype = _PdhFmtCounterValue(), _DW()
    rc = pdh.PdhGetFormattedCounterValue(hc, _PDH_FMT_DOUBLE, ctypes.byref(ctype), ctypes.byref(val))
    return kelvin_to_celsius(val.u.doubleValue, divisor) if rc == 0 and val.CStatus in (0, 1) else None

def _read_pdh_query_max(pdh: Any, paths: List[str], divisor: float) -> Optional[float]:
    """Open a transient PDH query for paths, collect once, and return max Celsius."""
    hq = _VP()
    if pdh.PdhOpenQueryW(None, 0, ctypes.byref(hq)) != 0 or not hq.value: return None
    try:
        handles = []
        for path in paths:
            hc = _VP()
            if pdh.PdhAddEnglishCounterW(hq, path, 0, ctypes.byref(hc)) == 0 and hc.value: handles.append(hc)
        if not handles or pdh.PdhCollectQueryData(hq) != 0: return None
        vals = [c for c in (_read_formatted_celsius(pdh, hc, divisor) for hc in handles) if c is not None]
        return max(vals) if vals else None
    finally: pdh.PdhCloseQuery(hq)

def read_pdh_thermal_zone_c(pdh_dll: Any = None) -> Optional[float]:
    """Query non-admin Windows PDH Thermal Zone Information counters in-process."""
    pdh = pdh_dll if pdh_dll is not None else get_pdh_dll()
    if pdh is None: return None
    for wildcard_path, divisor in _PDH_ZONE_QUERIES:
        try:
            paths = expand_pdh_paths(pdh, wildcard_path)
            temp_c = _read_pdh_query_max(pdh, paths, divisor) if paths else None
            if temp_c is not None: return temp_c
        except Exception: continue
    return None

def read_windows_thermal_fallback(out: Dict[str, Optional[float]]) -> bool:
    """Populate missing thermal slots from non-admin Windows fallback sensors."""
    if os.name == "nt" and out.get("cpu_temp_c") is None:
        temp_c = read_pdh_thermal_zone_c()
        if temp_c is not None: out["cpu_temp_c"] = temp_c
    return out.get("cpu_temp_c") is not None

_get_pdh_dll, _expand_pdh_paths = get_pdh_dll, expand_pdh_paths
__all__ = ["can_init_pylhm_computer", "expand_pdh_paths", "get_pdh_dll", "is_windows_admin", "kelvin_to_celsius", "parse_finite_float", "parse_temp_c", "read_pdh_thermal_zone_c", "read_windows_thermal_fallback", "refresh_lhm_computer", "sanitize_pylhm_atexit", "wmi_com_scope"]