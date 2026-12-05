# -*- coding: utf-8 -*-
"""
core.monitoring_registry: Single Source of Truth for the 14 Smart Shutdown monitors.
Zero-Tkinter domain specification and normalization helpers.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Tuple


@dataclass(frozen=True)
class MonitorFeatureSpec:
    """Immutable metadata contract for a single live monitoring feature."""

    key: str
    label: str
    group: str
    badge: str
    description: str
    keywords: str
    locked: bool
    in_dashboard: bool
    in_telemetry: bool


MONITORING_FEATURE_SPECS: Tuple[MonitorFeatureSpec, ...] = (
    MonitorFeatureSpec("inactivity", "User Inactivity", "required", "🔒 Core Trigger",
        "Tracks physical keyboard and mouse idle time to start checks and abort countdowns.",
        "user inactivity idle keyboard mouse input hook trigger lock", True, True, True),
    MonitorFeatureSpec("ai", "Antigravity Task", "required", "⚠️ Safety Inhibitor",
        "Monitors active Antigravity agent transcripts and waiting-on-user gates.",
        "antigravity ai task transcript sentinel waiting gate agent", False, True, True),
    MonitorFeatureSpec("tree", "Process Tree", "required", "⚠️ Safety Inhibitor",
        "Inspects busy descendant worker processes spawned by Antigravity.",
        "process tree child worker build test git terminal pid", False, True, True),
    MonitorFeatureSpec("cpu", "CPU Activity", "required", "⚠️ Safety Inhibitor",
        "Polls aggregate CPU load and inhibits shutdown above the CPU threshold.",
        "cpu processor utilization load temperature thermal inhibitor", False, True, True),
    MonitorFeatureSpec("net", "Network Transfer", "required", "⚠️ Safety Inhibitor",
        "Measures live network throughput and inhibits shutdown during active transfers.",
        "network net transfer upload download rx tx bandwidth inhibitor", False, True, True),
    MonitorFeatureSpec("audio", "Audio Stream", "required", "⚠️ Safety Inhibitor",
        "Polls Windows WASAPI audio endpoints and inhibits shutdown during active playback.",
        "audio stream wasapi sound media playback microphone inhibitor", False, True, True),
    MonitorFeatureSpec("ram", "RAM Usage", "optional", "Optional",
        "Displays system memory utilization across Dashboard and Telemetry.",
        "ram memory virtual swap usage optional", False, True, True),
    MonitorFeatureSpec("disk", "Disk Usage", "optional", "Optional",
        "Displays system drive capacity and disk temperature when thermals are enabled.",
        "disk drive storage ssd nvme space thermal optional", False, True, True),
    MonitorFeatureSpec("gpu", "GPU & Temp", "optional", "Optional",
        "Queries GPU utilization, VRAM, and temperature via GPUtil or nvidia-smi.",
        "gpu graphics vram nvidia smi temperature thermal optional", False, True, True),
    MonitorFeatureSpec("igpu", "iGPU & Temp", "optional", "Optional",
        "Monitors any CPU-integrated iGPU utilization and dedicated iGPU temp (Intel/AMD/ARM/other).",
        "igpu integrated gpu graphics apu cpu intel iris uhd amd radeon adreno arm thermal optional", False, True, True),
    MonitorFeatureSpec("battery", "Battery / Power", "optional", "Optional",
        "Reports AC power state, battery charge level, and battery temperature.",
        "battery power ac adapter charge laptop thermal optional", False, True, True),
    MonitorFeatureSpec("mobo", "Motherboard", "optional", "Optional",
        "Displays motherboard thermal sensor readings on the Telemetry Deck.",
        "mobo motherboard chipset board temperature thermal optional", False, False, True),
    MonitorFeatureSpec("uptime", "System Uptime", "optional", "Optional",
        "Displays elapsed time since the last Windows boot.",
        "uptime boot time session duration optional", False, True, True),
    MonitorFeatureSpec("thermals", "Thermal Sensors", "optional", "Optional",
        "Controls hardware temperature probing (PyLHM/WMI/ACPI), temp pills, and Trace-2.",
        "thermals thermal sensors temperature wmi pylhm acpi temp pill sparkline", False, False, False),
)

MONITORING_KEYS: Tuple[str, ...] = tuple(spec.key for spec in MONITORING_FEATURE_SPECS)
REQUIRED_MONITOR_KEYS: Tuple[str, ...] = tuple(s.key for s in MONITORING_FEATURE_SPECS if s.group == "required")
OPTIONAL_MONITOR_KEYS: Tuple[str, ...] = tuple(s.key for s in MONITORING_FEATURE_SPECS if s.group == "optional")
THERMAL_CONSUMER_KEYS: Tuple[str, ...] = ("cpu", "disk", "gpu", "igpu", "battery", "mobo")
DEFAULT_MONITORING_FEATURES: Dict[str, bool] = {
    spec.key: (spec.group == "required") for spec in MONITORING_FEATURE_SPECS
}


def normalize_monitoring_features(
    raw: Optional[Mapping[str, Any]] = None,
    enforce_locked: bool = True,
) -> Dict[str, bool]:
    """Normalize a monitoring feature mapping across all 14 canonical keys."""
    source = raw if isinstance(raw, Mapping) else {}
    normalized: Dict[str, bool] = {}
    for spec in MONITORING_FEATURE_SPECS:
        raw_val = source.get(spec.key)
        default_val = spec.group == "required"
        normalized[spec.key] = (
            True
            if (enforce_locked and spec.locked)
            else (default_val if raw_val is None else bool(raw_val))
        )
    return normalized


def resolve_enabled_monitors(cfg_or_map: Any) -> Dict[str, bool]:
    """Extract and normalize the 14-key monitoring map from a config, snapshot, or dict."""
    if cfg_or_map is None:
        return normalize_monitoring_features(None)
    if isinstance(cfg_or_map, Mapping):
        nested = cfg_or_map.get("monitoring_features")
        return normalize_monitoring_features(nested if isinstance(nested, Mapping) else cfg_or_map)
    return normalize_monitoring_features(getattr(cfg_or_map, "monitoring_features", None))


def is_monitor_enabled(cfg_or_map: Any, key: str) -> bool:
    """Return True if the specified canonical monitor key is currently enabled."""
    return bool(resolve_enabled_monitors(cfg_or_map).get(key, False))


def should_poll_thermals(cfg_or_map: Any) -> bool:
    """Return True iff thermals is enabled and at least one thermal-bearing card is active."""
    enabled = resolve_enabled_monitors(cfg_or_map)
    if not enabled.get("thermals", True):
        return False
    return any(enabled.get(key, True) for key in THERMAL_CONSUMER_KEYS)


__all__ = [
    "MonitorFeatureSpec",
    "MONITORING_FEATURE_SPECS",
    "MONITORING_KEYS",
    "REQUIRED_MONITOR_KEYS",
    "OPTIONAL_MONITOR_KEYS",
    "THERMAL_CONSUMER_KEYS",
    "DEFAULT_MONITORING_FEATURES",
    "normalize_monitoring_features",
    "resolve_enabled_monitors",
    "is_monitor_enabled",
    "should_poll_thermals",
]
