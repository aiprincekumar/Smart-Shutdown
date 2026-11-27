# -*- coding: utf-8 -*-
"""core.thermal_sensors: Non-blocking TTL-cached 5-component thermal sensor probe."""

import math, time
from typing import Any, Dict, Optional, Tuple
import psutil

THERMAL_KEYS: Tuple[str, ...] = ("cpu_temp_c", "gpu_temp_c", "disk_temp_c", "battery_temp_c", "mobo_temp_c")
_LHM_ATTRS: Tuple[Tuple[str, str], ...] = (("cpu_temp_c", "cpu"), ("gpu_temp_c", "gpu"), ("disk_temp_c", "storage"), ("battery_temp_c", "battery"), ("mobo_temp_c", "motherboard"))
_WMI_RULES: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("gpu_temp_c", ("/gpu", "gpu", "nvidia", "radeon", "geforce")),
    ("disk_temp_c", ("/nvme", "/hdd", "/ssd", "/ata", "nvme", "ssd", "hdd", "disk", "drive", "storage")),
    ("battery_temp_c", ("/battery", "battery", "bat0", "bat1")), ("cpu_temp_c", ("intelcpu", "amdcpu", "/cpu")),
    ("mobo_temp_c", ("/lpc", "/mainboard", "/motherboard", "motherboard", "mainboard", "superio", "mobo", "chipset", "pch", "vrm", "system")),
    ("cpu_temp_c", ("cpu", "package", "core", "tctl", "tdie")),
)
_PSUTIL_RULES: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("cpu_temp_c", ("coretemp", "k10temp", "zenpower", "cpu_thermal", "cpu")), ("disk_temp_c", ("nvme", "drivetemp")),
    ("gpu_temp_c", ("amdgpu", "nouveau", "nvidia", "radeon")), ("battery_temp_c", ("bat",)),
    ("mobo_temp_c", ("acpitz", "asus", "dell_smm", "it87", "nct", "thinkpad")),
)

def _empty_thermals() -> Dict[str, Optional[float]]:
    """Return a clean thermal snapshot dict with all 5 keys set to None."""
    return {key: None for key in THERMAL_KEYS}

def _parse_finite(raw: Any) -> Optional[float]:
    """Convert raw numeric value to a finite float, rejecting bool and invalid inputs."""
    if raw is None or isinstance(raw, bool):
        return None
    try:
        val = float(raw)
        return val if math.isfinite(val) else None
    except (TypeError, ValueError):
        return None

def parse_temp_c(raw: Any) -> Optional[float]:
    """Parse plausible Celsius reading, rejecting bool, non-finite, or out-of-range values."""
    val = _parse_finite(raw)
    return round(val, 1) if val is not None and -30.0 < val <= 150.0 else None

def _match_sensor_key(text: str, rules: Tuple[Tuple[str, Tuple[str, ...]], ...]) -> Optional[str]:
    """Classify sensor metadata against ordered keyword matching rules."""
    low = text.strip().lower()
    return next((key for key, tokens in rules if any(tok in low for tok in tokens)), None)

def _safe_attr(obj: Any, attr: str) -> Any:
    """Safely read an attribute or property from an external hardware object."""
    try:
        return getattr(obj, attr, None)
    except Exception:
        return None

def _set_max(out: Dict[str, Optional[float]], key: Optional[str], val: Optional[float]) -> None:
    """Record the highest non-None temperature reading for key."""
    if key is not None and val is not None:
        out[key] = val if out[key] is None else max(out[key], val)

def _extract_lhm_temp(hw_map: Any) -> Optional[float]:
    """Extract highest plausible Temperature reading from a PyLHM hardware dict."""
    vals = []
    for sensors in (hw_map.values() if isinstance(hw_map, dict) else ()):
        tmap = (sensors.get("Temperature") or next((v for k, v in sensors.items() if str(k).lower() == "temperature"), None)) if isinstance(sensors, dict) else None
        if isinstance(tmap, dict):
            vals.extend(v for v in (parse_temp_c(r) for r in tmap.values()) if v is not None)
    return max(vals) if vals else None

def _read_wmi_ohm(wmi_mod: Any, out: Dict[str, Optional[float]]) -> None:
    """Query LibreHardwareMonitor or OpenHardwareMonitor WMI Temperature sensors."""
    for ns in ("root\\LibreHardwareMonitor", "root\\OpenHardwareMonitor"):
        try:
            sensors = wmi_mod.WMI(namespace=ns).Sensor(SensorType="Temperature")
        except Exception:
            continue
        for s in (sensors or ()):
            meta = f"{_safe_attr(s, 'Identifier') or ''} {_safe_attr(s, 'Parent') or ''} {_safe_attr(s, 'Name') or ''}"
            _set_max(out, _match_sensor_key(meta, _WMI_RULES), parse_temp_c(_safe_attr(s, "Value")))
        if any(out[k] is not None for k in THERMAL_KEYS):
            return

def _read_wmi_acpi(wmi_mod: Any, out: Dict[str, Optional[float]]) -> None:
    """Fallback to Windows MSAcpi_ThermalZoneTemperature when CPU temp is absent."""
    try:
        zones = wmi_mod.WMI(namespace="root\\WMI").MSAcpi_ThermalZoneTemperature()
    except Exception:
        return
    for zone in (zones or ()):
        raw = _parse_finite(_safe_attr(zone, "CurrentTemperature"))
        c = (raw / 10.0) - 273.15 if raw is not None else None
        if c is not None and 0.0 < c < 130.0:
            _set_max(out, "cpu_temp_c", round(c, 1))

class ThermalProbe:
    """TTL-cached non-blocking multi-component hardware temperature probe."""

    def __init__(self, cache_ttl_sec: float = 3.0, negative_ttl_sec: float = 60.0) -> None:
        self._cache_ttl_sec, self._negative_ttl_sec = float(cache_ttl_sec), float(negative_ttl_sec)
        self._cached, self._next_probe_ts = _empty_thermals(), None
        self._lhm_unavailable, self._wmi_unavailable, self._lhm_computer = False, False, None

    def _query_pylhm(self) -> Optional[Dict[str, Optional[float]]]:
        """Try reading component temperatures via optional PyLibreHardwareMonitor."""
        if self._lhm_unavailable:
            return None
        if self._lhm_computer is None:
            try:
                from PyLibreHardwareMonitor import Computer  # type: ignore
            except (ImportError, AttributeError):
                self._lhm_unavailable = True
                return None
            try:
                comp = Computer(IsCpuEnabled=True, IsGpuEnabled=True, IsMotherboardEnabled=True, IsControllerEnabled=True, IsStorageEnabled=True)
            except Exception:
                return None
            if not getattr(comp, "load_sucess", getattr(comp, "load_success", True)):
                return None
            self._lhm_computer = comp
        out = {key: _extract_lhm_temp(_safe_attr(self._lhm_computer, attr)) for key, attr in _LHM_ATTRS}
        if out["mobo_temp_c"] is None:
            out["mobo_temp_c"] = _extract_lhm_temp(_safe_attr(self._lhm_computer, "controller"))
        return out

    def _query_wmi(self) -> Optional[Dict[str, Optional[float]]]:
        """Try reading thermal sensors via optional WMI Libre/OpenHardwareMonitor or ACPI."""
        if self._wmi_unavailable:
            return None
        try:
            import wmi  # type: ignore
        except (ImportError, AttributeError):
            self._wmi_unavailable = True
            return None
        out = _empty_thermals()
        _read_wmi_ohm(wmi, out)
        if out["cpu_temp_c"] is None:
            _read_wmi_acpi(wmi, out)
        return out

    def _query_psutil(self) -> Optional[Dict[str, Optional[float]]]:
        """Query cross-platform psutil.sensors_temperatures() when supported."""
        try:
            groups = psutil.sensors_temperatures() if hasattr(psutil, "sensors_temperatures") else None
        except Exception:
            return None
        if not isinstance(groups, dict) or not groups:
            return None
        out = _empty_thermals()
        for group_name, entries in groups.items():
            key = _match_sensor_key(str(group_name), _PSUTIL_RULES)
            for entry in (entries or ()):
                _set_max(out, key, parse_temp_c(_safe_attr(entry, "current")))
        return out

    def probe(self) -> Dict[str, Optional[float]]:
        """Return TTL-cached 5-component thermal readings across fallback tiers."""
        now = time.monotonic()
        if self._next_probe_ts is not None and now < self._next_probe_ts:
            return dict(self._cached)
        merged = _empty_thermals()
        for query_fn in (self._query_pylhm, self._query_wmi, self._query_psutil):
            if all(merged[k] is not None for k in THERMAL_KEYS):
                break
            src = query_fn() or {}
            for k in THERMAL_KEYS:
                merged[k] = src.get(k) if merged[k] is None else merged[k]
        has_any = any(merged[k] is not None for k in THERMAL_KEYS)
        self._cached = merged if has_any else _empty_thermals()
        self._next_probe_ts = now + (self._cache_ttl_sec if has_any else self._negative_ttl_sec)
        return dict(self._cached)

def collect_thermal_metrics(probe: Optional[ThermalProbe] = None) -> Dict[str, Optional[float]]:
    """Collect 5-component thermal metrics via the provided or a temporary ThermalProbe."""
    return (probe or ThermalProbe()).probe()

__all__ = ["THERMAL_KEYS", "ThermalProbe", "collect_thermal_metrics", "parse_temp_c"]
