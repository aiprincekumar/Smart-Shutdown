# -*- coding: utf-8 -*-
"""core.igpu_win32_dxgi: In-process Windows DXGI, WDDM D3DKMT, and PDH GPU Engine bindings."""

import ctypes, math, os, re
from ctypes import wintypes
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple
from core.windows_thermal_fallback import _PDH_FMT_DOUBLE, _PDH_MORE_DATA, _PdhFmtCounterValue, get_pdh_dll, parse_temp_c

_GPU_ENGINE_PATH = r"\GPU Engine(*)\Utilization Percentage"
_PHYS_ENG_RE = re.compile(r"_phys_(\d+)_eng_(\d+)", re.IGNORECASE)
_ENGTYPE_RE = re.compile(r"engtype_([^_]*)", re.IGNORECASE)
_LUID_RE = re.compile(r"luid_0x([0-9a-f]+)_0x([0-9a-f]+)", re.IGNORECASE)
_PDH_NO_DATA, _PDH_CALC_NEG = 0x800007D5, 0xC0000BBA


def _st(name: str, fields: List[Tuple[str, Any]]) -> Any:
    """Create a ctypes.Structure subclass cleanly for Win32 ABI structs."""
    return type(name, (ctypes.Structure,), {"_fields_": fields})


_LUID = _st("_LUID", [("LowPart", wintypes.DWORD), ("HighPart", wintypes.LONG)])
_GUID = _st("_GUID", [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD), ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)])
_DXGI_ADAPTER_DESC1 = _st("_DXGI_ADAPTER_DESC1", [("Description", wintypes.WCHAR * 128), ("VendorId", wintypes.UINT), ("DeviceId", wintypes.UINT), ("SubSysId", wintypes.UINT), ("Revision", wintypes.UINT), ("DedicatedVideoMemory", ctypes.c_size_t), ("DedicatedSystemMemory", ctypes.c_size_t), ("SharedSystemMemory", ctypes.c_size_t), ("AdapterLuid", _LUID), ("Flags", wintypes.UINT)])
_D3DKMT_OPENADAPTERFROMLUID = _st("_D3DKMT_OPENADAPTERFROMLUID", [("AdapterLuid", _LUID), ("hAdapter", wintypes.UINT)])
_D3DKMT_QUERYADAPTERINFO = _st("_D3DKMT_QUERYADAPTERINFO", [("hAdapter", wintypes.UINT), ("Type", wintypes.UINT), ("pPrivateDriverData", ctypes.c_void_p), ("PrivateDriverDataSize", wintypes.UINT)])
_D3DKMT_CLOSEADAPTER = _st("_D3DKMT_CLOSEADAPTER", [("hAdapter", wintypes.UINT)])
_D3DKMT_ADAPTERTYPE = _st("_D3DKMT_ADAPTERTYPE", [("Value", wintypes.UINT)])
_D3DKMT_ADAPTER_PERFDATA = _st("_D3DKMT_ADAPTER_PERFDATA", [("PhysicalAdapterIndex", wintypes.UINT), ("MemoryFrequency", ctypes.c_uint64), ("MaxMemoryFrequency", ctypes.c_uint64), ("MaxMemoryFrequencyOC", ctypes.c_uint64), ("MemoryBandwidth", ctypes.c_uint64), ("PCIEBandwidth", ctypes.c_uint64), ("FanRPM", wintypes.UINT), ("Power", wintypes.UINT), ("Temperature", wintypes.UINT), ("PowerStateOverride", ctypes.c_ubyte)])
_PDH_FMT_COUNTERVALUE_ITEM_W = _st("_PDH_FMT_COUNTERVALUE_ITEM_W", [("szName", wintypes.LPWSTR), ("FmtValue", _PdhFmtCounterValue)])
_IID_IDXGIFACTORY1 = _GUID(0x770AAE78, 0xF26F, 0x4DBA, (ctypes.c_ubyte * 8)(0xA8, 0x29, 0x25, 0x3C, 0x83, 0xD1, 0xB3, 0x87))
_GDI32_SIGS = (("D3DKMTOpenAdapterFromLuid", (ctypes.POINTER(_D3DKMT_OPENADAPTERFROMLUID),), ctypes.c_long), ("D3DKMTQueryAdapterInfo", (ctypes.POINTER(_D3DKMT_QUERYADAPTERINFO),), ctypes.c_long), ("D3DKMTCloseAdapter", (ctypes.POINTER(_D3DKMT_CLOSEADAPTER),), ctypes.c_long))
_DXGI_SIGS = (("CreateDXGIFactory1", (ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p)), ctypes.c_long),)

def extract_luid_token(high_part: int, low_part: int) -> str:
    """Format an AdapterLuid (HighPart, LowPart) into canonical PDH LUID token."""
    return f"luid_0x{int(high_part) & 0xFFFFFFFF:08x}_0x{int(low_part) & 0xFFFFFFFF:08x}"

def _norm_luid_token(token: str) -> str:
    """Normalize a LUID token string into lowercase zero-padded canonical form."""
    m = _LUID_RE.search(str(token).lower())
    return f"luid_0x{int(m.group(1), 16):08x}_0x{int(m.group(2), 16):08x}" if m else str(token).lower()

def _vtbl_call(obj_ptr: Any, idx: int, restype: Any, spec: Tuple[Tuple[Any, ...], Tuple[Any, ...]]) -> Any:
    """Invoke a COM vtable slot on an in-process Windows interface pointer."""
    vtbl = ctypes.cast(obj_ptr.value, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    argtypes, args = spec
    return ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)(vtbl[idx])(obj_ptr, *args)

def _get_win_dll(name: str, flag: str, sigs: Sequence[Tuple[str, Sequence[Any], Any]]) -> Any:
    """Return configured ctypes.windll.<name> handle on Windows, or None if unavailable."""
    if os.name != "nt": return None
    windll = getattr(ctypes, "windll", None)
    dll = getattr(windll, name, None) if windll is not None else None
    if dll is not None and not getattr(dll, flag, False):
        for fn_name, argtypes, restype in sigs:
            fn = getattr(dll, fn_name); fn.argtypes, fn.restype = list(argtypes), restype
        setattr(dll, flag, True)
    return dll

def _query_d3dkmt_by_luid(gdi32: Any, luid: Any) -> Dict[str, Any]:
    """Query WDDM KMTQAITYPE_ADAPTERTYPE (15) and ADAPTERPERFDATA (62) safely."""
    out: Dict[str, Any] = {"hybrid_integrated": None, "hybrid_discrete": None, "detachable": None, "software_device": None, "indirect_display": None, "render_supported": None, "temp_deci": 0}
    oa = _D3DKMT_OPENADAPTERFROMLUID(AdapterLuid=luid)
    if gdi32 is None or gdi32.D3DKMTOpenAdapterFromLuid(ctypes.byref(oa)) != 0 or not oa.hAdapter: return out
    try:
        at, perf = _D3DKMT_ADAPTERTYPE(), _D3DKMT_ADAPTER_PERFDATA()
        if gdi32.D3DKMTQueryAdapterInfo(ctypes.byref(_D3DKMT_QUERYADAPTERINFO(oa.hAdapter, 15, ctypes.addressof(at), ctypes.sizeof(at)))) == 0:
            v = int(at.Value)
            out.update({"render_supported": bool(v & 0x1), "software_device": bool((v >> 2) & 0x1), "hybrid_discrete": bool((v >> 4) & 0x1), "hybrid_integrated": bool((v >> 5) & 0x1), "indirect_display": bool((v >> 6) & 0x1), "detachable": bool((v >> 10) & 0x1)})
        if gdi32.D3DKMTQueryAdapterInfo(ctypes.byref(_D3DKMT_QUERYADAPTERINFO(oa.hAdapter, 62, ctypes.addressof(perf), ctypes.sizeof(perf)))) == 0:
            out["temp_deci"] = int(perf.Temperature)
    finally:
        gdi32.D3DKMTCloseAdapter(ctypes.byref(_D3DKMT_CLOSEADAPTER(oa.hAdapter)))
    return out

def _read_dxgi_adapter(adap: ctypes.c_void_p, gdi32: Any) -> Optional[Dict[str, Any]]:
    """Read IDXGIAdapter1 descriptor and WDDM D3DKMT capabilities for one adapter."""
    desc = _DXGI_ADAPTER_DESC1()
    if _vtbl_call(adap, 10, ctypes.c_long, ((ctypes.POINTER(_DXGI_ADAPTER_DESC1),), (ctypes.byref(desc),))) != 0: return None
    kmt = _query_d3dkmt_by_luid(gdi32, desc.AdapterLuid)
    return {"name": str(desc.Description).strip(), "vendor_id": int(desc.VendorId), "device_id": int(desc.DeviceId), "dedicated_mb": round(int(desc.DedicatedVideoMemory) / (1024 * 1024), 1), "shared_mb": round(int(desc.SharedSystemMemory) / (1024 * 1024), 1), "flags": int(desc.Flags), "luid": extract_luid_token(desc.AdapterLuid.HighPart, desc.AdapterLuid.LowPart), "luid_high": int(desc.AdapterLuid.HighPart), "luid_low": int(desc.AdapterLuid.LowPart), **kmt, "source": "dxgi"}

def discover_dxgi_adapters() -> List[Dict[str, Any]]:
    """Enumerate display adapters via dxgi.dll + D3DKMT without admin rights."""
    dxgi, factory = _get_win_dll("dxgi", "_ss_igpu_cfg", _DXGI_SIGS), ctypes.c_void_p()
    if dxgi is None or dxgi.CreateDXGIFactory1(ctypes.byref(_IID_IDXGIFACTORY1), ctypes.byref(factory)) != 0 or not factory.value: return []
    adapters, gdi32 = [], _get_win_dll("gdi32", "_ss_igpu_cfg", _GDI32_SIGS)
    try:
        for idx in range(16):
            adap = ctypes.c_void_p()
            if _vtbl_call(factory, 12, ctypes.c_long, ((wintypes.UINT, ctypes.POINTER(ctypes.c_void_p)), (idx, ctypes.byref(adap)))) != 0: break
            try:
                info = _read_dxgi_adapter(adap, gdi32)
                if info is not None: adapters.append(info)
            finally: _vtbl_call(adap, 2, wintypes.ULONG, ((), ()))
    finally: _vtbl_call(factory, 2, wintypes.ULONG, ((), ()))
    return adapters

def query_d3dkmt_temp_c(adapters: Sequence[Dict[str, Any]]) -> Optional[float]:
    """Read dedicated WDDM D3DKMT temperature (0.1C units) when > 0 for iGPU LUIDs."""
    gdi32 = _get_win_dll("gdi32", "_ss_igpu_cfg", _GDI32_SIGS)
    if gdi32 is None: return None
    vals: List[float] = []
    for adap in adapters:
        if "luid_high" not in adap or "luid_low" not in adap: continue
        deci = int(_query_d3dkmt_by_luid(gdi32, _LUID(LowPart=int(adap["luid_low"]), HighPart=int(adap["luid_high"]))).get("temp_deci", 0) or 0)
        val = parse_temp_c(deci / 10.0) if deci > 0 else None
        if val is not None: vals.append(val)
    return max(vals) if vals else None

def ensure_pdh_array_dll() -> Any:
    """Return shared pdh.dll handle with PdhGetFormattedCounterArrayW configured."""
    pdh = get_pdh_dll()
    if pdh is not None and not getattr(pdh, "_ss_arr_cfg", False):
        pdh.PdhGetFormattedCounterArrayW.argtypes = [ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
        pdh.PdhGetFormattedCounterArrayW.restype = wintypes.DWORD
        pdh._ss_arr_cfg = True
    return pdh

def _bucket_key(name: str, luid_set: set) -> Optional[str]:
    """Extract aggregation key (luid+phys+eng or luid+engtype) when instance matches luid_set."""
    low = name.lower()
    lm = _LUID_RE.search(low)
    if not lm: return None
    luid = f"luid_0x{int(lm.group(1), 16):08x}_0x{int(lm.group(2), 16):08x}"
    if luid not in luid_set: return None
    pm, em = _PHYS_ENG_RE.search(low), _ENGTYPE_RE.search(low)
    return f"{luid}_{pm.group(1)}_{pm.group(2)}" if pm else (f"{luid}_eng_{em.group(1)}" if em else luid)

def aggregate_gpu_engine_samples(samples: Iterable[Tuple[str, Any]], luid_tokens: Sequence[str]) -> Optional[float]:
    """Sum utilization across PIDs per GPU engine bucket for matching LUIDs and clamp [0, 100]."""
    luid_set = {_norm_luid_token(t) for t in luid_tokens if t}
    if not luid_set: return None
    buckets: Dict[str, float] = {}
    for inst_name, raw_val in samples:
        key = _bucket_key(str(inst_name), luid_set)
        if key is None or isinstance(raw_val, bool): continue
        try: val = float(raw_val)
        except (TypeError, ValueError): continue
        if math.isfinite(val) and val >= 0.0: buckets[key] = buckets.get(key, 0.0) + val
    return round(min(100.0, max(0.0, max(buckets.values()))), 1) if buckets else None

class PdhGpuEngineSampler:
    """Persistent non-blocking PDH GPU Engine utilization sampler (zero sleep)."""

    def __init__(self, pdh_dll: Any = None) -> None:
        self._pdh_override, self._hq, self._hc, self._primed = pdh_dll, None, None, False

    def close(self) -> None:
        """Release any open PDH query handle cleanly."""
        pdh = self._pdh_override if self._pdh_override is not None else ensure_pdh_array_dll()
        if pdh is not None and self._hq is not None:
            try: pdh.PdhCloseQuery(self._hq)
            except Exception: pass
        self._hq = self._hc = None; self._primed = False

    def __del__(self) -> None:
        try: self.close()
        except Exception: pass

    def _open(self, pdh: Any) -> bool:
        """Open persistent wildcard query for GPU Engine utilization."""
        hq, hc = ctypes.c_void_p(), ctypes.c_void_p()
        if pdh.PdhOpenQueryW(None, 0, ctypes.byref(hq)) != 0 or not hq.value: return False
        if pdh.PdhAddEnglishCounterW(hq, _GPU_ENGINE_PATH, 0, ctypes.byref(hc)) != 0 or not hc.value:
            pdh.PdhCloseQuery(hq); return False
        self._hq, self._hc, self._primed = hq, hc, False
        return True

    def _read_array(self, pdh: Any, luid_tokens: Sequence[str]) -> Tuple[Optional[float], bool]:
        """Read formatted PDH GPU Engine counter array after priming."""
        buf_sz, cnt = wintypes.DWORD(0), wintypes.DWORD(0)
        rc = pdh.PdhGetFormattedCounterArrayW(self._hc, _PDH_FMT_DOUBLE, ctypes.byref(buf_sz), ctypes.byref(cnt), None)
        if rc in (_PDH_NO_DATA, _PDH_CALC_NEG): return None, True
        if rc != _PDH_MORE_DATA or buf_sz.value <= 0: self.close(); return None, False
        raw = (ctypes.c_byte * buf_sz.value)()
        if pdh.PdhGetFormattedCounterArrayW(self._hc, _PDH_FMT_DOUBLE, ctypes.byref(buf_sz), ctypes.byref(cnt), ctypes.byref(raw)) != 0: return None, True
        items = ctypes.cast(ctypes.byref(raw), ctypes.POINTER(_PDH_FMT_COUNTERVALUE_ITEM_W))
        pct = aggregate_gpu_engine_samples(((items[i].szName or "", items[i].FmtValue.u.doubleValue) for i in range(cnt.value) if items[i].FmtValue.CStatus in (0, 1)), luid_tokens)
        return pct, (pct is not None)

    def sample(self, luid_tokens: Sequence[str]) -> Tuple[Optional[float], bool]:
        """Collect one PDH snapshot; primes on first call without blocking and returns (pct, ok)."""
        pdh = self._pdh_override if self._pdh_override is not None else ensure_pdh_array_dll()
        if pdh is None or (self._hq is None and not self._open(pdh)): return None, False
        if pdh.PdhCollectQueryData(self._hq) != 0: self.close(); return None, False
        if not self._primed: self._primed = True; return None, True
        return self._read_array(pdh, luid_tokens)

__all__ = ["PdhGpuEngineSampler", "aggregate_gpu_engine_samples", "discover_dxgi_adapters", "ensure_pdh_array_dll", "extract_luid_token", "query_d3dkmt_temp_c"]
