# -*- coding: utf-8 -*-
"""core.igpu_probe: Universal vendor-agnostic CPU-integrated GPU (iGPU) telemetry probe."""

import json, os, subprocess, time
from typing import Any, Dict, List, Optional, Sequence
import psutil
from core.igpu_win32_dxgi import PdhGpuEngineSampler, aggregate_gpu_engine_samples, discover_dxgi_adapters, extract_luid_token, query_d3dkmt_temp_c
from core.thermal_tier_readers import _safe_attr
from core.windows_board_battery_thermals import read_lhm_clr_igpu_temp
from core.windows_thermal_fallback import can_init_pylhm_computer, parse_temp_c, refresh_lhm_computer, sanitize_pylhm_atexit, wmi_com_scope

_SOFTWARE_TOKENS = ("microsoft basic render", "remote display", "indirect display", "virtual", "basic display", "vmware", "vbox")
_DISCRETE_TOKENS = ("nvidia", "geforce", "quadro", "rtx", "gtx", "tesla", "radeon rx", "radeon pro", "arc a", "arc b", "arc pro")
_INTEGRATED_TAGS = ("integrated", "igpu", "apu", "uhd graphics", "iris", "adreno", "mali")
_BLOCKED_THERMAL_TOKENS = ("nvidia", "geforce", "rtx", "gtx", "quadro", "tesla", "radeon rx", "radeon pro", "arc a", "arc b", "arc pro", "package", "tctl", "tdie", "core #", "cpu package", "cpu core", "intelcpu", "amdcpu", "/cpu")
_IGPU_THERMAL_TOKENS = ("intel-integrated", "amd-integrated", "igpu", "uhd graphics", "iris", "adreno", "gt core", "gpu soc", "gfx", "mali", "integrated")
_CIM_CMD = ["powershell", "-NoProfile", "-Command", "Get-CimInstance -ClassName Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine | Select-Object Name,UtilizationPercentage | ConvertTo-Json -Compress"]

def _is_software_adapter(info: Dict[str, Any], pnp_id: str, text: str) -> bool:
    """Return True if adapter descriptor represents a software, virtual, or non-render device."""
    if (int(info.get("flags", 0) or 0) & 0x3) != 0 or pnp_id.startswith("ROOT\\"):
        return True
    if any(info.get(k) is val for k, val in (("software_device", True), ("indirect_display", True), ("render_supported", False))):
        return True
    return any(tok in text for tok in _SOFTWARE_TOKENS)

def _is_discrete_adapter(info: Dict[str, Any], text: str) -> bool:
    """Return True if adapter descriptor indicates a discrete add-in GPU."""
    if info.get("hybrid_discrete") is True or info.get("detachable") is True or info.get("vendor_id") == 0x10DE:
        return True
    return any(tok in text for tok in _DISCRETE_TOKENS) and not any(tag in text for tag in _INTEGRATED_TAGS)

def _has_uma_profile(info: Dict[str, Any], pnp_id: str) -> bool:
    """Return True when adapter properties match an integrated/UMA hardware profile."""
    if info.get("hybrid_integrated") is True or pnp_id.startswith("ACPI\\") or any(tag in pnp_id for tag in ("QCOM", "ARM")):
        return True
    ded_mb, shr_mb = info.get("dedicated_mb"), info.get("shared_mb")
    if ded_mb is not None and shr_mb is not None:
        return float(ded_mb) <= 2048.0 and float(shr_mb) >= max(1e-6, float(ded_mb))
    return float(ded_mb) <= 2048.0 if ded_mb is not None else True

def classify_integrated_adapter(info: Dict[str, Any]) -> bool:
    """Vendor-agnostically classify whether a display adapter is CPU-integrated."""
    pnp_id = str(info.get("pnp_id") or "").upper()
    text = f"{info.get('name') or info.get('description') or ''} {info.get('compat') or ''}".lower()
    if _is_software_adapter(info, pnp_id, text) or _is_discrete_adapter(info, text):
        return False
    return _has_uma_profile(info, pnp_id)

def _parse_wmi_video_ctrl(ctrl: Any) -> Dict[str, Any]:
    """Normalize one Win32_VideoController WMI row into adapter metadata dict."""
    ram = _safe_attr(ctrl, "AdapterRAM")
    is_num = isinstance(ram, (int, float)) and not isinstance(ram, bool) and ram > 0
    ded_mb = round(max(0, int(ram)) / (1024 * 1024), 1) if is_num else None
    return {"name": str(_safe_attr(ctrl, "Name") or "").strip(), "compat": str(_safe_attr(ctrl, "AdapterCompatibility") or "").strip(), "pnp_id": str(_safe_attr(ctrl, "PNPDeviceID") or "").strip(), "dedicated_mb": ded_mb, "shared_mb": None, "flags": 0, "luid": None, "source": "wmi"}

def _discover_wmi_adapters() -> List[Dict[str, Any]]:
    """Fallback adapter discovery via WMI Win32_VideoController when DXGI returns none."""
    if os.name != "nt": return []
    try: import wmi  # type: ignore
    except (ImportError, AttributeError): return []
    with wmi_com_scope():
        try: controllers = wmi.WMI().Win32_VideoController()
        except Exception: return []
        return [_parse_wmi_video_ctrl(ctrl) for ctrl in (controllers or ())]

def _matches_igpu_thermal(meta: str, igpu_names: Sequence[str]) -> bool:
    """Return True only for dedicated integrated-GPU thermal metadata, never CPU/dGPU."""
    low = meta.strip().lower()
    if not low or any(tok in low for tok in _BLOCKED_THERMAL_TOKENS):
        return False
    return any(tok in low for tok in _IGPU_THERMAL_TOKENS) or any(name in low for name in igpu_names if name)

def _collect_igpu_dict_temps(sensors: Dict[str, Any], vals: List[float], depth: int = 0) -> None:
    """Collect non-CPU temperature values from a PyLHM iGPU sensor dict and nested SubHardware."""
    if not isinstance(sensors, dict) or depth > 3:
        return
    for key, val in sensors.items():
        if str(key).lower() == "temperature" and isinstance(val, dict):
            vals.extend(t for s_name, raw in val.items() if not any(tok in str(s_name).lower() for tok in _BLOCKED_THERMAL_TOKENS) for t in (parse_temp_c(raw),) if t is not None)
        elif isinstance(val, dict) and str(key).lower() in ("subhardware", "sub_hardware") or (depth > 0 and isinstance(val, dict)):
            _collect_igpu_dict_temps(val, vals, depth + 1)


def _extract_pylhm_igpu_temp(comp: Any, igpu_names: Sequence[str]) -> Optional[float]:
    """Read dedicated integrated GPU temperature from a PyLibreHardwareMonitor instance."""
    gpu_map = _safe_attr(comp, "gpu")
    if not isinstance(gpu_map, dict):
        return None
    vals: List[float] = []
    for hw_name, sensors in gpu_map.items():
        if isinstance(sensors, dict) and _matches_igpu_thermal(str(hw_name), igpu_names):
            _collect_igpu_dict_temps(sensors, vals)
    return max(vals) if vals else None

def _sensor_igpu_temp(sensor: Any, igpu_names: Sequence[str]) -> Optional[float]:
    """Extract bounded Celsius temp from one WMI OHM/LHM sensor iff it belongs to an iGPU."""
    meta = f"{_safe_attr(sensor, 'Identifier') or ''} {_safe_attr(sensor, 'Parent') or ''} {_safe_attr(sensor, 'Name') or ''}"
    return parse_temp_c(_safe_attr(sensor, "Value")) if _matches_igpu_thermal(meta, igpu_names) else None

def _query_cim_utilization(luid_tokens: Sequence[str]) -> Optional[float]:
    """Fallback PowerShell CIM GPU Engine utilization query (CREATE_NO_WINDOW, shell=False)."""
    if os.name != "nt" or not luid_tokens:
        return None
    try:
        proc = subprocess.run(_CIM_CMD, capture_output=True, text=True, timeout=0.8, shell=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if proc.returncode != 0 or not proc.stdout.strip(): return None
        rows = json.loads(proc.stdout)
    except Exception:
        return None
    items = [rows] if isinstance(rows, dict) else (rows if isinstance(rows, list) else [])
    return aggregate_gpu_engine_samples(((r.get("Name", ""), r.get("UtilizationPercentage")) for r in items if isinstance(r, dict)), luid_tokens)

class IGpuProbe:
    """Non-blocking TTL-cached vendor-agnostic CPU-integrated GPU utilization and temp probe."""

    def __init__(self, cache_ttl_sec: float = 3.0, negative_ttl_sec: float = 60.0) -> None:
        self._cache_ttl_sec, self._negative_ttl_sec = float(cache_ttl_sec), float(negative_ttl_sec)
        self._cached: Dict[str, Optional[float]] = {"igpu_percent": None, "igpu_temp_c": None}
        self._next_probe_ts: Optional[float] = None
        self._cached_with_thermal = False
        self._pdh = PdhGpuEngineSampler()
        self._lhm_unavailable, self._wmi_unavailable, self._lhm_computer = False, False, None
        self._tier_cooldowns: Dict[str, float] = {}

    def close(self) -> None:
        """Close underlying PDH query and optional hardware resources cleanly."""
        self._pdh.close()
        close_fn = getattr(self._lhm_computer, "close", None)
        if callable(close_fn):
            try: close_fn()
            except Exception: pass

    def __del__(self) -> None:
        try: self.close()
        except Exception: pass

    def _discover_integrated(self) -> tuple:
        """Return (integrated_adapters, resolved_luid_tokens, integrated_names)."""
        dxgi_all = discover_dxgi_adapters()
        igpus = [a for a in dxgi_all if classify_integrated_adapter(a)]
        if not igpus and not dxgi_all:
            igpus = [a for a in _discover_wmi_adapters() if classify_integrated_adapter(a)]
        return igpus, [str(a["luid"]) for a in igpus if a.get("luid")], [str(a.get("name") or "").strip().lower() for a in igpus if a.get("name")]

    def _init_lhm_igpu(self) -> Any:
        """Lazily initialize PyLHM Computer with IsCpuEnabled+IsGpuEnabled and mock fallback."""
        try: from PyLibreHardwareMonitor import Computer  # type: ignore
        except (ImportError, AttributeError): self._lhm_unavailable = True; return None
        if not can_init_pylhm_computer(Computer): return None
        try: comp = Computer(IsCpuEnabled=True, IsGpuEnabled=True)
        except TypeError: comp = Computer(IsGpuEnabled=True)
        sanitize_pylhm_atexit(comp)
        if not getattr(comp, "load_sucess", getattr(comp, "load_success", True)): return None
        gpu_mon = getattr(comp, "_gpu_monitor", None)
        if gpu_mon is not None and hasattr(gpu_mon, "IsCpuEnabled") and not getattr(gpu_mon, "IsCpuEnabled", False):
            try: gpu_mon.IsCpuEnabled = True
            except Exception: pass
        self._lhm_computer = comp
        return comp

    def _query_lhm_temp(self, igpu_names: Sequence[str], now: float) -> Optional[float]:
        """Try reading integrated GPU temp via PyLibreHardwareMonitor with cooldown."""
        if self._lhm_unavailable or now < self._tier_cooldowns.get("lhm", 0.0):
            return None
        if self._lhm_computer is None:
            try: self._init_lhm_igpu()
            except Exception: pass
        if self._lhm_computer is not None:
            refresh_lhm_computer(self._lhm_computer)
            val = _extract_pylhm_igpu_temp(self._lhm_computer, igpu_names)
            if val is None: val = read_lhm_clr_igpu_temp(self._lhm_computer, igpu_names, _matches_igpu_thermal)
            if val is not None: return val
        self._tier_cooldowns["lhm"] = now + self._negative_ttl_sec
        return None

    def _query_lhm_wmi_psutil_temp(self, igpu_names: Sequence[str], now: float) -> Optional[float]:
        """Try PyLibreHardwareMonitor, WMI OHM/LHM, and Linux psutil for dedicated iGPU temp."""
        val = self._query_lhm_temp(igpu_names, now)
        if val is not None: return val
        if not self._wmi_unavailable and now >= self._tier_cooldowns.get("wmi_temp", 0.0):
            val = self._query_wmi_igpu_temp(igpu_names)
            if val is not None: return val
            self._tier_cooldowns["wmi_temp"] = now + self._negative_ttl_sec
        return self._query_psutil_igpu_temp(igpu_names)

    def _query_wmi_igpu_temp(self, igpu_names: Sequence[str]) -> Optional[float]:
        """Query WMI LibreHardwareMonitor / OpenHardwareMonitor for iGPU temperature only."""
        try: import wmi  # type: ignore
        except (ImportError, AttributeError): self._wmi_unavailable = True; return None
        vals: List[float] = []
        with wmi_com_scope():
            for ns in ("root\\LibreHardwareMonitor", "root\\OpenHardwareMonitor"):
                try: sensors = wmi.WMI(namespace=ns).Sensor(SensorType="Temperature")
                except Exception: continue
                vals.extend(v for v in (_sensor_igpu_temp(s, igpu_names) for s in (sensors or ())) if v is not None)
        return max(vals) if vals else None

    def _query_psutil_igpu_temp(self, igpu_names: Sequence[str]) -> Optional[float]:
        """Query Linux psutil.sensors_temperatures() for i915/xe or integrated amdgpu."""
        try: groups = psutil.sensors_temperatures() if hasattr(psutil, "sensors_temperatures") else None
        except Exception: return None
        if not isinstance(groups, dict): return None
        targets = ("i915", "xe", "amdgpu") if any("amd" in n or "radeon" in n for n in igpu_names) else ("i915", "xe")
        vals = [parse_temp_c(_safe_attr(e, "current")) for g, entries in groups.items() if str(g).lower() in targets for e in (entries or ())]
        clean = [v for v in vals if v is not None]
        return max(clean) if clean else None

    def _query_igpu_temp_c(self, adapters: Sequence[Dict[str, Any]], igpu_names: Sequence[str], now: float) -> Optional[float]:
        """Return standalone iGPU temperature or None; never duplicate CPU temperature."""
        val = query_d3dkmt_temp_c(adapters)
        return val if val is not None else self._query_lhm_wmi_psutil_temp(igpu_names, now)

    def _sample_utilization(self, luids: Sequence[str], now: float) -> tuple:
        """Sample PDH GPU Engine utilization and fall back to CIM when PDH fails."""
        pct, pdh_ok = self._pdh.sample(luids) if luids else (None, False)
        cold_primed = pdh_ok and pct is None
        if pct is None and not cold_primed and luids and now >= self._tier_cooldowns.get("cim", 0.0):
            pct = _query_cim_utilization(luids)
            if pct is None: self._tier_cooldowns["cim"] = now + self._negative_ttl_sec
        return pct, cold_primed

    def _compute_ttl(self, pct: Optional[float], temp_c: Optional[float], cold_primed: bool) -> float:
        """Select positive, cold-prime, or negative cache TTL seconds."""
        if cold_primed: return min(0.5, self._cache_ttl_sec)
        return self._cache_ttl_sec if (pct is not None or temp_c is not None) else self._negative_ttl_sec

    def probe(self, include_thermal: bool = True) -> Dict[str, Optional[float]]:
        """Return cached or freshly sampled {"igpu_percent", "igpu_temp_c"}."""
        now = time.monotonic()
        if self._next_probe_ts is not None and now < self._next_probe_ts and (not include_thermal or self._cached_with_thermal):
            return dict(self._cached) if include_thermal else {**self._cached, "igpu_temp_c": None}
        igpus, luids, names = self._discover_integrated()
        if not igpus:
            self._cached, self._cached_with_thermal, self._next_probe_ts = {"igpu_percent": None, "igpu_temp_c": None}, bool(include_thermal), now + self._negative_ttl_sec
            return dict(self._cached)
        pct, cold_primed = self._sample_utilization(luids, now)
        temp_c = self._query_igpu_temp_c(igpus, names, now) if include_thermal else None
        self._cached, self._cached_with_thermal = {"igpu_percent": pct, "igpu_temp_c": temp_c}, bool(include_thermal)
        self._next_probe_ts = now + self._compute_ttl(pct, temp_c, cold_primed)
        return dict(self._cached)


def collect_igpu_metrics(probe: Optional[IGpuProbe] = None, include_thermal: bool = True) -> Dict[str, Optional[float]]:
    """Collect integrated GPU metrics using provided IGpuProbe or a safely closed temporary one."""
    if probe is not None:
        return probe.probe(include_thermal=include_thermal)
    temp = IGpuProbe()
    try: return temp.probe(include_thermal=include_thermal)
    finally: temp.close()


__all__ = ["IGpuProbe", "aggregate_gpu_engine_samples", "classify_integrated_adapter", "collect_igpu_metrics", "discover_dxgi_adapters", "extract_luid_token"]
