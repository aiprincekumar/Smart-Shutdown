# -*- coding: utf-8 -*-
"""
gui.components.telemetry_sparklines: Pure zero-Tk sparkline specifications,
Fluent Dark fill mappings, trigger guards, and normalized sample extractors.
Department 05 Frontend & Desktop Engineering / Rule 28 Modularity Compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from dataclasses import dataclass
from functools import partial
from typing import Any, Callable, Dict, Optional, Tuple

from gui.components.health_system_cards import pick_metric, to_float, to_nonneg_int, to_opt_float
from gui.components.monitoring_visibility import are_thermals_enabled
from gui.components.telemetry_thermal_specs import (
    THERMAL_CARD_KEYS, extract_dual_thermal_sample, pct_clamp, pick_any_metric, resolve_thermal_trace_colors,
)
from gui.theme import (
    ACCENT_CYAN, ACCENT_PURPLE, STATUS_AMBER, STATUS_CRIMSON, STATUS_EMERALD,
    STATUS_ORANGE, STATUS_SLATE,
)


@dataclass(frozen=True)
class SparklineSpec:
    """Immutable sparkline configuration, trigger keys, and Fluent Dark palette."""

    key: str
    triggers: Tuple[str, ...]
    line_color: str
    fill_color: str
    is_dual: bool = False
    line_color2: str = "#6366F1"
    fill_color2: str = "#1e1b4b"


SPARKLINE_FILL_MAP: Dict[str, str] = {
    STATUS_EMERALD: "#0d2e26", ACCENT_CYAN: "#082a36", ACCENT_PURPLE: "#1e1633",
    STATUS_AMBER: "#2e220d", STATUS_CRIMSON: "#2e1216", STATUS_SLATE: "#1a202c",
    STATUS_ORANGE: "#2e190d",
}

def _thermal_spec(key: str, triggers: Tuple[str, ...], color: str, fill: str) -> SparklineSpec:
    """Construct a dual-trace thermal SparklineSpec with default orange Trace 2."""
    return SparklineSpec(key, triggers, color, fill, True, STATUS_ORANGE, "#2e190d")


SPARKLINE_SPECS: Dict[str, SparklineSpec] = {
    "cpu": _thermal_spec("cpu", ("cpu_percent", "cpu_pct", "cpu_temp_c"), STATUS_EMERALD, "#0d2e26"),
    "net": SparklineSpec(
        "net", ("net_rx_kbps", "download_kb", "net_download_kb", "net_tx_kbps", "upload_kb", "net_upload_kb"),
        ACCENT_CYAN, "#082a36", is_dual=True, line_color2="#6366F1", fill_color2="#1e1b4b",
    ),
    "ai": SparklineSpec("ai", ("ai_state", "subagent_count", "workers", "active_count", "active_sessions_count"), ACCENT_PURPLE, "#1e1633"),
    "audio": SparklineSpec("audio", ("audio_active", "audio_inhibit_enabled"), STATUS_EMERALD, "#0d2e26"),
    "tree": SparklineSpec("tree", ("is_tree_busy", "worker_count", "active_pids", "memory_mb"), STATUS_EMERALD, "#0d2e26"),
    "inactivity": SparklineSpec("inactivity", ("idle_sec", "user_inactivity_sec"), STATUS_AMBER, "#2e220d"),
    "ram": SparklineSpec("ram", ("ram_percent",), ACCENT_PURPLE, "#1e1633"),
    "disk": _thermal_spec("disk", ("disk_percent", "disk_temp_c"), ACCENT_CYAN, "#082a36"),
    "gpu": _thermal_spec("gpu", ("gpu_percent", "gpu_temp_c"), STATUS_AMBER, "#2e220d"),
    "igpu": _thermal_spec("igpu", ("igpu_percent", "igpu_temp_c"), ACCENT_CYAN, "#082a36"),
    "battery": _thermal_spec("battery", ("battery_percent", "battery_plugged", "battery_temp_c"), STATUS_EMERALD, "#0d2e26"),
    "mobo": _thermal_spec("mobo", ("mobo_temp_c",), STATUS_EMERALD, "#0d2e26"),
    "uptime": SparklineSpec("uptime", ("uptime_sec",), STATUS_EMERALD, "#0d2e26"),
}


def resolve_sparkline_colors(pill_color: str, spec: SparklineSpec) -> Tuple[str, str]:
    """Resolve matching Fluent Dark stroke and fill colors from a semantic pill color."""
    fill = SPARKLINE_FILL_MAP.get(pill_color)
    return (pill_color, fill) if fill is not None else (spec.line_color, spec.fill_color)


def _sample_net(merged: Dict[str, Any]) -> Tuple[Tuple[float, ...], float]:
    """Return dual (RX, TX) KB/s sample and dynamic ceiling >= 100.0."""
    rx_kb = max(0.0, to_float(pick_any_metric(merged, ("net_rx_kbps", "download_kb", "net_download_kb")), 0.0))
    tx_kb = max(0.0, to_float(pick_any_metric(merged, ("net_tx_kbps", "upload_kb", "net_upload_kb")), 0.0))
    return (rx_kb, tx_kb), max(100.0, rx_kb, tx_kb)


def _sample_ai(merged: Dict[str, Any]) -> Tuple[Tuple[float, ...], float]:
    """Return 0/50/100 activity level for Antigravity Task (READY/WAITING/WORKING)."""
    ai_st = str(merged.get("ai_state", "READY") or "READY").upper()
    workers = to_nonneg_int(pick_metric(merged, "subagent_count", "workers"), 0)
    if "WAITING" in ai_st or "INPUT" in ai_st:
        return (50.0,), 100.0
    if workers > 0 or "WORK" in ai_st or "BUSY" in ai_st:
        return (100.0,), 100.0
    return (0.0,), 100.0


def _sample_audio(merged: Dict[str, Any]) -> Tuple[Tuple[float, ...], float]:
    """Return binary 0/100 sample for active audio inhibition stream."""
    active = bool(merged.get("audio_inhibit_enabled", True)) and bool(merged.get("audio_active", False))
    return ((100.0 if active else 0.0),), 100.0


def _sample_tree(merged: Dict[str, Any]) -> Tuple[Tuple[float, ...], float]:
    """Return binary 0/100 sample for Process Tree state, decoupled from AI workers."""
    raw_w = merged.get("worker_count")
    if raw_w is None and isinstance(merged.get("active_pids"), (list, tuple, set)):
        raw_w = len(merged["active_pids"])
    busy = bool(merged.get("is_tree_busy", False)) or (to_nonneg_int(raw_w, 0) > 0)
    return ((100.0 if busy else 0.0),), 100.0


def _sample_inactivity(merged: Dict[str, Any]) -> Tuple[Tuple[float, ...], float]:
    """Return clamped percentage of inactivity elapsed toward threshold."""
    idle_sec = max(0.0, to_float(pick_metric(merged, "idle_sec", "user_inactivity_sec"), 0.0))
    thresh = max(1.0, to_float(pick_metric(merged, "idle_threshold", "inactivity_threshold_sec"), 60.0))
    return (pct_clamp((idle_sec / thresh) * 100.0),), 100.0


def _sample_pct_field(merged: Dict[str, Any], field: str) -> Tuple[Tuple[float, ...], float]:
    """Return clamped [0.0, 100.0] percentage sample for a named metric key."""
    return (pct_clamp(to_opt_float(merged.get(field))),), 100.0


def _sample_uptime(merged: Dict[str, Any]) -> Tuple[Tuple[float, ...], float]:
    """Return binary 0/100 heartbeat sample when system uptime is positive."""
    return ((100.0 if to_nonneg_int(merged.get("uptime_sec"), 0) > 0 else 0.0),), 100.0


_SAMPLE_EXTRACTORS: Dict[str, Callable[[Dict[str, Any]], Tuple[Tuple[float, ...], float]]] = {
    "cpu": partial(extract_dual_thermal_sample, "cpu"), "net": _sample_net,
    "ai": _sample_ai, "audio": _sample_audio, "tree": _sample_tree, "inactivity": _sample_inactivity,
    "ram": partial(_sample_pct_field, field="ram_percent"),
    "disk": partial(extract_dual_thermal_sample, "disk"), "gpu": partial(extract_dual_thermal_sample, "gpu"),
    "igpu": partial(extract_dual_thermal_sample, "igpu"),
    "battery": partial(extract_dual_thermal_sample, "battery"), "mobo": partial(extract_dual_thermal_sample, "mobo"),
    "uptime": _sample_uptime,
}


def extract_sparkline_sample(
    key: str, merged: Dict[str, Any], raw: Dict[str, Any],
) -> Optional[Tuple[Tuple[float, ...], float]]:
    """Extract normalized sparkline sample if raw contains at least one trigger for key."""
    spec = SPARKLINE_SPECS.get(key)
    if spec is None or not raw or not any(k in raw for k in spec.triggers):
        return None
    extractor = _SAMPLE_EXTRACTORS.get(key)
    sample = None if extractor is None else extractor(merged)
    if sample is not None and key in THERMAL_CARD_KEYS and not are_thermals_enabled(merged):
        return (sample[0][0],), sample[1]
    return sample


__all__ = [
    "SparklineSpec", "SPARKLINE_SPECS", "SPARKLINE_FILL_MAP",
    "resolve_sparkline_colors", "resolve_thermal_trace_colors", "extract_sparkline_sample",
]
