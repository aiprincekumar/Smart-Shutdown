# -*- coding: utf-8 -*-
"""
gui.components.monitoring_visibility: Pure zero-Tk visibility, grid reflow,
thermal suppression, and tooltip filtering helpers for Live Monitoring UI.
Department 05 Frontend & Desktop Engineering / Rule 28 Modularity Compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from core.monitoring_registry import resolve_enabled_monitors


def resolve_view_enabled_map(raw: Any) -> Dict[str, bool]:
    """Normalize a raw config, snapshot, or dict into a 14-key monitor visibility map."""
    return resolve_enabled_monitors(raw)


def is_flag_on(data_or_map: Any, key: str) -> bool:
    """Safely check whether monitor key is enabled, defaulting True if absent."""
    if data_or_map is None:
        return True
    if isinstance(data_or_map, Mapping):
        nested = data_or_map.get("monitoring_features")
        source = nested if isinstance(nested, Mapping) else data_or_map
        val = source.get(key)
        return True if val is None else bool(val)
    nested_attr = getattr(data_or_map, "monitoring_features", None)
    if isinstance(nested_attr, Mapping):
        val = nested_attr.get(key)
        return True if val is None else bool(val)
    return True


def are_thermals_enabled(data_or_map: Any) -> bool:
    """Return True unless thermal sensors are explicitly disabled in monitoring_features."""
    return is_flag_on(data_or_map, "thermals")


def has_payload_metrics(data: Any) -> bool:
    """Return True when telemetry dict contains runtime fields beyond monitoring_features."""
    if not isinstance(data, Mapping) or not data:
        return False
    return not (set(data.keys()) <= {"monitoring_features"})


def compute_telemetry_grid_plan(
    visible_keys: Sequence[Any],
    is_studio: bool,
    cols: Optional[int] = None,
) -> List[Tuple[str, int, int, int]]:
    """Compute (key, row, col, columnspan) layout tuples for visible telemetry cards."""
    keys = [item if isinstance(item, str) else getattr(item, "key", str(item)) for item in visible_keys]
    if not keys:
        return []
    n_cols = (2 if is_studio else 1) if cols is None else max(1, int(cols))
    if not is_studio or n_cols <= 1:
        return [(key, idx, 0, 1) for idx, key in enumerate(keys)]
    last_idx = len(keys) - 1
    rem = len(keys) % n_cols
    tail_span = (1 + n_cols - rem) if rem > 0 else 1
    return [
        (key, idx // n_cols, idx % n_cols, tail_span if idx == last_idx else 1)
        for idx, key in enumerate(keys)
    ]


def format_telemetry_deck_title(visible_count: int, total_count: int = 13) -> str:
    """Format Telemetry Deck header text for full vs filtered monitor counts."""
    if visible_count == total_count:
        return f"📊 Real-Time Telemetry Deck ({total_count} Metrics)"
    return f"📊 Real-Time Telemetry Deck ({visible_count}/{total_count} Active)"


def filter_tooltip_segments(
    data_or_map: Any,
    segments: Sequence[Tuple[Optional[str], str]],
) -> str:
    """Join tooltip segments whose associated monitor flag is enabled."""
    return " | ".join(
        text for key, text in segments
        if text and (key is None or is_flag_on(data_or_map, key))
    )


__all__ = [
    "resolve_view_enabled_map",
    "is_flag_on",
    "are_thermals_enabled",
    "has_payload_metrics",
    "compute_telemetry_grid_plan",
    "format_telemetry_deck_title",
    "filter_tooltip_segments",
]
