# -*- coding: utf-8 -*-
"""
gui.components.telemetry_thermal_specs: Pure zero-Tk thermal status pills,
Motherboard card formatting, dual-trace color resolution, and sample extractors.
Department 05 Frontend & Desktop Engineering / Rule 28 Modularity Compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import math
from typing import Any, Dict, Iterable, Optional, Tuple

from gui.components.health_system_cards import to_opt_float
from gui.theme import STATUS_AMBER, STATUS_CRIMSON, STATUS_EMERALD, STATUS_ORANGE, STATUS_SLATE

THERMAL_CARD_KEYS: Tuple[str, ...] = ("cpu", "gpu", "igpu", "disk", "battery", "mobo")

THERMAL_TEMP_FIELDS: Dict[str, str] = {
    "cpu": "cpu_temp_c",
    "gpu": "gpu_temp_c",
    "igpu": "igpu_temp_c",
    "disk": "disk_temp_c",
    "battery": "battery_temp_c",
    "mobo": "mobo_temp_c",
}

THERMAL_DEFAULTS: Dict[str, Any] = {field: None for field in THERMAL_TEMP_FIELDS.values()}

_DUAL_THERMAL_FIELDS: Dict[str, Tuple[Tuple[str, ...], str]] = {
    "cpu": (("cpu_percent", "cpu_pct"), "cpu_temp_c"),
    "disk": (("disk_percent",), "disk_temp_c"),
    "gpu": (("gpu_percent",), "gpu_temp_c"),
    "igpu": (("igpu_percent",), "igpu_temp_c"),
    "battery": (("battery_percent",), "battery_temp_c"),
    "mobo": (("mobo_load_percent",), "mobo_temp_c"),
}


def finite_opt_float(val: Any) -> Optional[float]:
    """Convert value to a finite float or None when absent/non-finite."""
    parsed = to_opt_float(val)
    if parsed is None or not math.isfinite(parsed):
        return None
    return parsed


def pct_clamp(val: Optional[float]) -> float:
    """Clamp an optional float to [0.0, 100.0], defaulting None to 0.0."""
    return 0.0 if val is None else min(100.0, max(0.0, val))


def pick_any_metric(data: Dict[str, Any], keys: Iterable[str]) -> Any:
    """Return the first non-None value matching any ordered key."""
    for key in keys:
        val = data.get(key)
        if val is not None:
            return val
    return None


def resolve_temp_status(temp_c: Any) -> Tuple[str, str]:
    """Resolve temperature pill text and Fluent Dark status color."""
    val = finite_opt_float(temp_c)
    if val is None:
        return "🌡 --°C", STATUS_SLATE
    if val >= 85.0:
        return f"🌡 {val:.0f}°C", STATUS_CRIMSON
    if val >= 65.0:
        return f"🌡 {val:.0f}°C", STATUS_AMBER
    return f"🌡 {val:.0f}°C", STATUS_EMERALD


def resolve_thermal_trace_colors(temp_c: Any) -> Tuple[str, str]:
    """Resolve Trace 2 stroke and area fill colors from sensor temperature."""
    val = finite_opt_float(temp_c)
    if val is None:
        return STATUS_SLATE, "#1a202c"
    if val >= 85.0:
        return STATUS_CRIMSON, "#2e1216"
    return STATUS_ORANGE, "#2e190d"


def format_gpu_usage_pill(data: Dict[str, Any], field: str = "gpu_percent") -> Tuple[str, str]:
    """Decouple GPU/iGPU primary usage pill (OK/WARN/CRIT/N/A) from temperature."""
    pct = finite_opt_float(data.get(field))
    if pct is None:
        return "N/A", STATUS_SLATE
    clamped = pct_clamp(pct)
    if clamped >= 90.0:
        return "CRIT", STATUS_CRIMSON
    if clamped >= 75.0:
        return "WARN", STATUS_AMBER
    return "OK", STATUS_EMERALD


def format_igpu_usage_pill(data: Dict[str, Any]) -> Tuple[str, str]:
    """Decouple iGPU primary usage pill (OK/WARN/CRIT/N/A) from iGPU temperature."""
    return format_gpu_usage_pill(data, "igpu_percent")


def format_mobo_card(data: Dict[str, Any]) -> Tuple[str, str, str, str, str, float]:
    """Format Motherboard card metric, primary pill, temp pill, and normalized ratio."""
    temp = finite_opt_float(data.get("mobo_temp_c"))
    if temp is None:
        return "Board Temp: Unavailable", "N/A", STATUS_SLATE, "🌡 --°C", STATUS_SLATE, 0.0
    temp_text, temp_color = resolve_temp_status(temp)
    ratio = min(1.0, max(0.0, temp / 100.0))
    return f"Board Temp: {temp:.1f}°C", "LIVE", STATUS_EMERALD, temp_text, temp_color, ratio


def enrich_thermal_sub_text(key: str, data: Dict[str, Any]) -> str:
    """Return consistent dual-trace sub-label legend for thermal telemetry cards."""
    _ = data
    if key == "mobo":
        return "Board Sensor · Temp 0–100°C"
    return "Usage % · Temp 0–100°C"


def extract_dual_thermal_sample(key: str, merged: Dict[str, Any]) -> Tuple[Tuple[float, float], float]:
    """Extract normalized ((usage_pct, temp_c), 100.0) dual sample for a thermal card."""
    spec = _DUAL_THERMAL_FIELDS.get(key)
    if spec is None:
        return (0.0, 0.0), 100.0
    usage_keys, temp_key = spec
    usage_pct = pct_clamp(finite_opt_float(pick_any_metric(merged, usage_keys)))
    temp_c = pct_clamp(finite_opt_float(merged.get(temp_key)))
    return (usage_pct, temp_c), 100.0


__all__ = [
    "THERMAL_CARD_KEYS",
    "THERMAL_TEMP_FIELDS",
    "THERMAL_DEFAULTS",
    "finite_opt_float",
    "pct_clamp",
    "pick_any_metric",
    "resolve_temp_status",
    "resolve_thermal_trace_colors",
    "format_gpu_usage_pill",
    "format_igpu_usage_pill",
    "format_mobo_card",
    "enrich_thermal_sub_text",
    "extract_dual_thermal_sample",
]
