# -*- coding: utf-8 -*-
"""
core.feature_registry: Single Source of Truth for non-monitoring Smart Shutdown features & actions.
Zero-Tkinter domain specification, normalization helpers, active-config fallback, and central gate.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import logging
import threading
from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Tuple

_DEFAULT_LOGGER = logging.getLogger("SmartShutdown")
_ACTIVE_CONFIG_LOCK = threading.RLock()
_ACTIVE_FEATURE_CONFIG: Optional[Any] = None


@dataclass(frozen=True)
class FeatureSpec:
    """Immutable metadata contract for a toggleable Smart Shutdown feature or action."""

    key: str
    label: str
    icon: str
    category: str
    description: str
    default_enabled: bool
    keywords: Tuple[str, ...] = ()


FEATURE_SPECS: Tuple[FeatureSpec, ...] = (
    FeatureSpec(
        key="shutdown",
        label="Shutdown",
        icon="⏻",
        category="power",
        description="Allow Smart Shutdown to execute Windows system shutdown.",
        default_enabled=True,
        keywords=("shutdown", "power", "off", "halt"),
    ),
    FeatureSpec(
        key="sleep",
        label="Sleep",
        icon="💤",
        category="power",
        description="Allow Smart Shutdown to put the PC into low-power Sleep mode.",
        default_enabled=True,
        keywords=("sleep", "suspend", "standby", "power"),
    ),
    FeatureSpec(
        key="hibernate",
        label="Hibernate",
        icon="🧊",
        category="power",
        description="Allow Smart Shutdown to hibernate the PC to disk.",
        default_enabled=True,
        keywords=("hibernate", "suspend", "disk", "power"),
    ),
    FeatureSpec(
        key="lock_screen",
        label="Lock Screen",
        icon="🔒",
        category="power",
        description="Allow Smart Shutdown to lock the Windows workstation.",
        default_enabled=True,
        keywords=("lock", "screen", "workstation", "security"),
    ),
    FeatureSpec(
        key="toggle_monitor",
        label="Toggle Monitor (DPMS)",
        icon="🖥",
        category="display",
        description="Allow Smart Shutdown to turn off connected displays via DPMS.",
        default_enabled=True,
        keywords=("monitor", "dpms", "display", "screen", "off", "toggle"),
    ),
    FeatureSpec(
        key="keep_awake",
        label="Keep Awake",
        icon="☕",
        category="display",
        description="Allow Smart Shutdown to call SetThreadExecutionState to prevent sleep.",
        default_enabled=True,
        keywords=("keep", "awake", "caffeine", "execution", "state", "sleep"),
    ),
    FeatureSpec(
        key="timer_reset",
        label="Timer Reset",
        icon="🔄",
        category="timer",
        description="Allow resetting active inactivity and countdown timers.",
        default_enabled=True,
        keywords=("timer", "reset", "restart", "countdown"),
    ),
    FeatureSpec(
        key="snooze",
        label="Snooze",
        icon="⏰",
        category="timer",
        description="Allow snoozing automated shutdown enforcement.",
        default_enabled=True,
        keywords=("snooze", "delay", "defer", "postpone"),
    ),
    FeatureSpec(
        key="timer_only",
        label="Timer Only Window",
        icon="⏱",
        category="window",
        description="Allow opening and toggling the dedicated Timer Only window.",
        default_enabled=True,
        keywords=("timer", "only", "window", "hud", "fullscreen"),
    ),
)

FEATURE_BY_KEY: Dict[str, FeatureSpec] = {spec.key: spec for spec in FEATURE_SPECS}
FEATURE_KEYS: Tuple[str, ...] = tuple(spec.key for spec in FEATURE_SPECS)
DEFAULT_FEATURES_ENABLED: Dict[str, bool] = {spec.key: spec.default_enabled for spec in FEATURE_SPECS}


def set_active_feature_config(config: Optional[Any]) -> None:
    """Register the active SettingsConfig (or None) as the module-level fallback."""
    global _ACTIVE_FEATURE_CONFIG
    with _ACTIVE_CONFIG_LOCK:
        _ACTIVE_FEATURE_CONFIG = config


def get_active_feature_config() -> Optional[Any]:
    """Return the currently registered active feature configuration, if any."""
    with _ACTIVE_CONFIG_LOCK:
        return _ACTIVE_FEATURE_CONFIG


def normalize_features_enabled(raw: Optional[Mapping[str, Any]] = None) -> Dict[str, bool]:
    """Normalize a feature-enablement mapping across all canonical feature keys."""
    source = raw if isinstance(raw, Mapping) else {}
    return {
        spec.key: (spec.default_enabled if source.get(spec.key) is None else bool(source.get(spec.key)))
        for spec in FEATURE_SPECS
    }


def _resolve_feature_map(config: Optional[Any]) -> Optional[Dict[str, bool]]:
    """Extract normalized feature flags from an explicit or active config/mapping."""
    target = config if config is not None else get_active_feature_config()
    if target is None:
        return None
    if isinstance(target, Mapping):
        nested = target.get("features_enabled")
        return normalize_features_enabled(nested if isinstance(nested, Mapping) else target)
    return normalize_features_enabled(getattr(target, "features_enabled", None))


def is_feature_enabled(feature_key: str, config: Optional[Any] = None) -> bool:
    """Return True if feature_key is enabled in config, active config, or defaults."""
    resolved = _resolve_feature_map(config)
    fallback = DEFAULT_FEATURES_ENABLED.get(feature_key, True)
    if resolved is None:
        return bool(fallback)
    return bool(resolved.get(feature_key, fallback))


def gate_feature_action(
    feature_key: str,
    config: Optional[Any] = None,
    logger: Optional[logging.Logger] = None,
    context: str = "",
) -> bool:
    """Return True when feature_key is enabled; otherwise log [FEATURE_GATE] and return False."""
    if is_feature_enabled(feature_key, config=config):
        return True
    log = logger or _DEFAULT_LOGGER
    ctx_suffix = f" ({context})" if context else ""
    log.warning(f"[FEATURE_GATE] Blocked '{feature_key}'{ctx_suffix}: feature is disabled in settings.")
    return False


__all__ = [
    "FeatureSpec",
    "FEATURE_SPECS",
    "FEATURE_BY_KEY",
    "FEATURE_KEYS",
    "DEFAULT_FEATURES_ENABLED",
    "set_active_feature_config",
    "get_active_feature_config",
    "normalize_features_enabled",
    "is_feature_enabled",
    "gate_feature_action",
]
