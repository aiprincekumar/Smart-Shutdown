# -*- coding: utf-8 -*-
"""core.thermal_tier_readers: Stateless thermal classification tables and WMI/PyLHM helpers."""

from typing import Any, Dict, Optional, Tuple
from core.windows_thermal_fallback import kelvin_to_celsius, parse_temp_c

THERMAL_KEYS: Tuple[str, ...] = ("cpu_temp_c", "gpu_temp_c", "disk_temp_c", "battery_temp_c", "mobo_temp_c")
_LHM_ATTRS: Tuple[Tuple[str, str], ...] = (
    ("cpu_temp_c", "cpu"), ("gpu_temp_c", "gpu"), ("disk_temp_c", "storage"),
    ("battery_temp_c", "battery"), ("mobo_temp_c", "motherboard"),
)
_IGPU_EXCLUDE_TOKENS: Tuple[str, ...] = (
    "intel-integrated", "amd-integrated", "gpuintel", "uhd", "iris", "adreno", "igpu", "integrated",
)
_SKIP_LHM_GROUPS: Tuple[str, ...] = (
    "voltage", "load", "clock", "fan", "power", "control", "data", "level", "factor", "throughput", "smalldata",
)
_WMI_RULES: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("gpu_temp_c", ("/gpu", "gpu", "nvidia", "radeon", "geforce", "rtx", "gtx", "quadro")),
    ("disk_temp_c", ("/nvme", "/hdd", "/ssd", "/ata", "nvme", "ssd", "hdd", "disk", "drive", "storage")),
    ("battery_temp_c", ("/battery", "battery", "bat0", "bat1")),
    ("cpu_temp_c", ("intelcpu", "amdcpu", "/cpu")),
    ("mobo_temp_c", ("/lpc", "/mainboard", "/motherboard", "motherboard", "mainboard", "superio", "mobo", "chipset", "pch", "vrm", "system")),
    ("cpu_temp_c", ("cpu", "package", "core", "tctl", "tdie")),
)
_PSUTIL_RULES: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("cpu_temp_c", ("coretemp", "k10temp", "zenpower", "cpu_thermal", "cpu")),
    ("disk_temp_c", ("nvme", "drivetemp")),
    ("gpu_temp_c", ("amdgpu", "nouveau", "nvidia", "radeon")),
    ("battery_temp_c", ("bat",)),
    ("mobo_temp_c", ("acpitz", "asus", "dell_smm", "it87", "nct", "thinkpad")),
)


def _empty_thermals() -> Dict[str, Optional[float]]:
    """Return a clean thermal snapshot dict with all 5 keys set to None."""
    return {key: None for key in THERMAL_KEYS}


def _is_igpu_meta(text: str) -> bool:
    """Return True when hardware metadata identifies an integrated GPU node."""
    low = text.strip().lower()
    return any(tok in low for tok in _IGPU_EXCLUDE_TOKENS)


def _match_sensor_key(text: str, rules: Tuple[Tuple[str, Tuple[str, ...]], ...]) -> Optional[str]:
    """Classify sensor metadata against ordered keyword matching rules."""
    low = text.strip().lower()
    key = next((k for k, tokens in rules if any(tok in low for tok in tokens)), None)
    if key == "gpu_temp_c" and _is_igpu_meta(low):
        return None
    return key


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


def _collect_lhm_temps(node: Any, exclude_igpu: bool, depth: int = 0) -> list:
    """Collect bounded Celsius temps recursively across PyLHM hardware and SubHardware dicts."""
    if not isinstance(node, dict) or depth > 4:
        return []
    vals = []
    for key, val in node.items():
        low = str(key).lower()
        if (exclude_igpu and _is_igpu_meta(low)) or not isinstance(val, dict):
            continue
        if low == "temperature":
            vals.extend(v for v in (parse_temp_c(r) for r in val.values()) if v is not None)
        elif low not in _SKIP_LHM_GROUPS:
            vals.extend(_collect_lhm_temps(val, exclude_igpu, depth + 1))
    return vals


def _extract_lhm_temp(hw_map: Any, exclude_igpu: bool = False) -> Optional[float]:
    """Extract highest plausible Temperature reading from PyLHM hardware and SubHardware dicts."""
    vals = _collect_lhm_temps(hw_map, exclude_igpu)
    return max(vals) if vals else None


def _read_wmi_ohm(wmi_mod: Any, out: Dict[str, Optional[float]]) -> bool:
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
            return True
    return False


def read_wmi_acpi(wmi_mod: Any, out: Dict[str, Optional[float]]) -> bool:
    """Fallback to Windows MSAcpi_ThermalZoneTemperature when CPU temp is absent."""
    try:
        zones = wmi_mod.WMI(namespace="root\\WMI").MSAcpi_ThermalZoneTemperature()
    except Exception:
        return False
    for zone in (zones or ()):
        _set_max(out, "cpu_temp_c", kelvin_to_celsius(_safe_attr(zone, "CurrentTemperature"), 10.0))
    return out.get("cpu_temp_c") is not None


__all__ = [
    "THERMAL_KEYS", "_LHM_ATTRS", "_PSUTIL_RULES", "_WMI_RULES",
    "_empty_thermals", "_extract_lhm_temp", "_is_igpu_meta",
    "_match_sensor_key", "_read_wmi_ohm", "_safe_attr", "_set_max", "read_wmi_acpi",
]
