# -*- coding: utf-8 -*-
"""
gui.components.health_system_cards: Pure specs and formatters for system cards
(RAM, Disk, GPU, iGPU, Battery, Uptime). Zero tkinter imports. Rule 28 Compliant.
"""

from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional, Tuple

from gui.theme import STATUS_AMBER, STATUS_CRIMSON, STATUS_EMERALD, STATUS_SLATE


@dataclass(frozen=True)
class HealthCardSpec:
    """Immutable specification for one Dashboard floating health card."""
    key: str
    label: str
    default_chip: str
    default_color: str
    is_switch: bool = False


SYSTEM_HEALTH_CARD_SPECS: Tuple[HealthCardSpec, ...] = (
    HealthCardSpec("ram", "RAM Usage", "0.0/0.0 GB (0%)", STATUS_SLATE, False),
    HealthCardSpec("disk", "Disk Usage", "0/0 GB (0%)", STATUS_SLATE, False),
    HealthCardSpec("gpu", "GPU & Temp", "Unavailable", STATUS_SLATE, False),
    HealthCardSpec("igpu", "iGPU & Temp", "Unavailable", STATUS_SLATE, False),
    HealthCardSpec("battery", "Battery / Power", "AC (No Battery)", STATUS_SLATE, False),
    HealthCardSpec("uptime", "System Uptime", "0m 00s", STATUS_SLATE, True),
)

_SYSTEM_DEFAULTS: Dict[str, Any] = {
    "ram_percent": None, "ram_used_gb": 0.0, "ram_total_gb": 0.0, "disk_percent": None, "disk_used_gb": 0.0,
    "disk_total_gb": 0.0, "gpu_percent": None, "gpu_temp_c": None, "igpu_percent": None, "igpu_temp_c": None,
    "battery_percent": None, "battery_plugged": None, "uptime_sec": 0,
}


def to_opt_float(val: Any) -> Optional[float]:
    """Safely convert numeric input to float, returning None when absent/invalid."""
    if val is None or isinstance(val, bool):
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def to_float(val: Any, default: float = 0.0) -> float:
    """Safely convert numeric input to float."""
    parsed = to_opt_float(val)
    return default if parsed is None else parsed


def to_nonneg_int(val: Any, default: int = 0) -> int:
    """Safely convert numeric input to a non-negative integer."""
    parsed = to_opt_float(val)
    return max(0, default) if parsed is None else max(0, int(parsed))


def pick_metric(data: Dict[str, Any], primary: str, fallback: str) -> Any:
    """Return primary key value when present and non-None, else fallback key value."""
    val = data.get(primary)
    return data.get(fallback) if val is None else val


def usage_color(pct: float, warn: float, crit: float) -> str:
    """Return semantic status color for usage percentage thresholds."""
    return STATUS_CRIMSON if pct >= crit else (STATUS_AMBER if pct >= warn else STATUS_EMERALD)


def _clamp_pct(val: float) -> float:
    """Clamp percentage value to the [0.0, 100.0] interval."""
    return max(0.0, min(100.0, val))


def _format_capacity(data: Dict[str, Any], prefix: str, dec: int, thresh: Tuple[float, float]) -> Tuple[str, str, float]:
    """Shared formatter for GB capacity cards (RAM and Disk)."""
    pct = to_opt_float(data.get(f"{prefix}_percent"))
    used = max(0.0, to_float(data.get(f"{prefix}_used_gb"), 0.0))
    total = max(0.0, to_float(data.get(f"{prefix}_total_gb"), 0.0))
    if pct is None and total <= 0.0:
        return ("0.0/0.0 GB (0%)" if dec == 1 else "0/0 GB (0%)"), STATUS_SLATE, 0.0
    p = _clamp_pct(pct or 0.0)
    return f"{used:.{dec}f}/{total:.{dec}f} GB ({p:.0f}%)", usage_color(p, thresh[0], thresh[1]), p / 100.0


def format_ram_card(data: Dict[str, Any]) -> Tuple[str, str, float]:
    """Format RAM Usage chip text, status color, and normalized fill ratio."""
    return _format_capacity(data, "ram", 1, (75.0, 90.0))


def format_disk_card(data: Dict[str, Any]) -> Tuple[str, str, float]:
    """Format Disk Usage chip text, status color, and normalized fill ratio."""
    return _format_capacity(data, "disk", 0, (80.0, 92.0))


def _gpu_status_color(pct: Optional[float], temp: Optional[float]) -> str:
    """Resolve GPU/iGPU semantic status color from load percentage and temperature."""
    if (pct is not None and pct >= 90.0) or (temp is not None and temp >= 88.0): return STATUS_CRIMSON
    if (pct is not None and pct >= 75.0) or (temp is not None and temp >= 78.0): return STATUS_AMBER
    return STATUS_EMERALD


def _format_accel_card(data: Dict[str, Any], prefix: str) -> Tuple[str, str, float]:
    """Format GPU or iGPU chip text, status color, and normalized fill ratio."""
    pct, temp = to_opt_float(data.get(f"{prefix}_percent")), to_opt_float(data.get(f"{prefix}_temp_c"))
    if pct is None and temp is None:
        return "Unavailable", STATUS_SLATE, 0.0
    p = _clamp_pct(pct) if pct is not None else None
    text = f"{p:.0f}% · {temp:.0f}°C" if (p is not None and temp is not None) else (f"{p:.0f}%" if p is not None else f"{temp:.0f}°C")
    fill = (p / 100.0) if p is not None else (_clamp_pct(temp or 0.0) / 100.0)
    return text, _gpu_status_color(p, temp), fill


def format_gpu_card(data: Dict[str, Any]) -> Tuple[str, str, float]:
    return _format_accel_card(data, "gpu")


def format_igpu_card(data: Dict[str, Any]) -> Tuple[str, str, float]:
    return _format_accel_card(data, "igpu")


def format_battery_card(data: Dict[str, Any]) -> Tuple[str, str, float]:
    """Format Battery / Power chip text, status color, and normalized fill ratio."""
    pct = to_opt_float(data.get("battery_percent"))
    if pct is None: return "AC (No Battery)", STATUS_SLATE, 0.0
    p = _clamp_pct(pct)
    if data.get("battery_plugged") is True:
        return (f"{p:.0f}% (AC)" if p >= 99.5 else f"{p:.0f}% (Charging)"), STATUS_EMERALD, p / 100.0
    color = STATUS_CRIMSON if p < 15.0 else (STATUS_AMBER if p < 30.0 else STATUS_EMERALD)
    return f"{p:.0f}% (Battery)", color, p / 100.0


def format_uptime_card(data: Dict[str, Any]) -> Tuple[str, str, bool]:
    """Format System Uptime chip text, status color, and active switch flag."""
    sec = to_nonneg_int(data.get("uptime_sec"), 0)
    if sec <= 0: return "0m 00s", STATUS_SLATE, False
    days, rem = divmod(sec, 86400)
    hrs, rem = divmod(rem, 3600)
    mins, secs = divmod(rem, 60)
    if days > 0: return f"{days}d {hrs:02d}h {mins:02d}m", STATUS_EMERALD, True
    return (f"{hrs}h {mins:02d}m" if hrs > 0 else f"{mins}m {secs:02d}s"), STATUS_EMERALD, True


def _reset_capacity_if_none(store: Dict[str, Any], incoming: Dict[str, Any], prefix: str) -> None:
    """Reset capacity used/total defaults when percent is explicitly cleared to None."""
    if f"{prefix}_percent" not in incoming or incoming[f"{prefix}_percent"] is not None: return
    for suffix in ("used_gb", "total_gb"):
        if f"{prefix}_{suffix}" not in incoming: store[f"{prefix}_{suffix}"] = 0.0


def sync_system_metric_defaults(store: Dict[str, Any], incoming: Dict[str, Any]) -> None:
    """Ensure system metric keys exist in store and handle explicit None resets."""
    for key, default in _SYSTEM_DEFAULTS.items():
        store.setdefault(key, default)
    _reset_capacity_if_none(store, incoming, "ram")
    _reset_capacity_if_none(store, incoming, "disk")
    if "battery_percent" in incoming and incoming["battery_percent"] is None and "battery_plugged" not in incoming:
        store["battery_plugged"] = None
    if "uptime_sec" in incoming and incoming["uptime_sec"] is None:
        store["uptime_sec"] = 0


SYSTEM_CARD_FORMATTERS: Dict[str, Callable[[Dict[str, Any]], Tuple[Any, ...]]] = {
    "ram": format_ram_card, "disk": format_disk_card, "gpu": format_gpu_card,
    "igpu": format_igpu_card, "battery": format_battery_card, "uptime": format_uptime_card,
}
