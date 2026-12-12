# -*- coding: utf-8 -*-
"""
gui.components.slider_geometry: Pure zero-runtime-Tk specs, formatting,
and track/thumb/marker geometry helpers for ModernSlider.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional, Tuple, Union

from gui.theme import (
    BG_SUBSURFACE, BG_SURFACE, BORDER_CARD, BORDER_MUTED,
    SLIDER_DEFAULT_MARKER, SLIDER_DEFAULT_MARKER_DISABLED, SLIDER_DEFAULT_MARKER_HOVER,
    SLIDER_FILL_ACTIVE, SLIDER_FILL_DISABLED, SLIDER_THUMB_BG, SLIDER_THUMB_BORDER,
    SLIDER_THUMB_DISABLED, SLIDER_THUMB_HOVER, SLIDER_TRACK_BG,
    SLIDER_TRACK_BORDER, SLIDER_TRACK_DISABLED, TEXT_MUTED, TEXT_PRIMARY,
)


def format_slider_value(val: Any, unit: str = "", is_double: bool = False) -> str:
    """Format a numeric slider value with its unit suffix consistently."""
    try:
        numeric = float(val)
    except (TypeError, ValueError):
        numeric = 0.0
    return f"{numeric:.1f}{unit}" if is_double else f"{int(round(numeric))}{unit}"


@dataclass(frozen=True)
class SliderSpec:
    """Numeric range, step, resolution, and callback specification for ModernSlider."""

    variable: Any
    from_: float
    to_: float
    unit: str = ""
    step: float = 1.0
    page_step: Optional[float] = None
    resolution: float = 1.0
    is_double: bool = False
    on_change: Optional[Callable[[float], None]] = None
    default_value: Optional[float] = None


@dataclass(frozen=True)
class SliderStyle:
    """Visual layout and initial state options for ModernSlider."""

    bg: str = BG_SURFACE
    show_range_labels: bool = True
    compact: bool = False
    state: str = "normal"


def resolve_slider_args(spec: Union[SliderSpec, Any], style: Optional[SliderStyle], kwargs: Dict[str, Any]) -> Tuple[SliderSpec, SliderStyle]:
    """Normalize either (SliderSpec, SliderStyle) or keyword args into typed configs."""
    if isinstance(spec, SliderSpec):
        return spec, style or SliderStyle()
    if "from_" not in kwargs or "to_" not in kwargs:
        raise TypeError("ModernSlider requires SliderSpec or 'from_' and 'to_' keyword arguments")
    raw_default = kwargs.pop("default_value", None)
    resolved_spec = SliderSpec(
        variable=spec, from_=float(kwargs.pop("from_")), to_=float(kwargs.pop("to_")),
        unit=str(kwargs.pop("unit", "")), step=float(kwargs.pop("step", 1.0)),
        page_step=kwargs.pop("page_step", None), resolution=float(kwargs.pop("resolution", 1.0)),
        is_double=bool(kwargs.pop("is_double", False)), on_change=kwargs.pop("on_change", None),
        default_value=None if raw_default is None else float(raw_default),
    )
    resolved_style = style or SliderStyle(
        bg=str(kwargs.pop("bg", BG_SURFACE)), show_range_labels=bool(kwargs.pop("show_range_labels", True)),
        compact=bool(kwargs.pop("compact", False)), state=str(kwargs.pop("state", "normal")),
    )
    return resolved_spec, resolved_style


def dispatch_state_configure(super_cfg: Callable[..., Any], on_state: Callable[[str], None], cnf: Any, kw: Dict[str, Any]) -> Any:
    """Shared configure() wrapper that routes 'state' changes to on_state."""
    merged = dict(cnf) if isinstance(cnf, dict) else {}
    merged.update(kw)
    if not merged and cnf is None:
        return super_cfg()
    if "state" in merged:
        target = str(merged.pop("state"))
        res = super_cfg(**merged) if merged else None
        on_state(target)
        return res
    return super_cfg(cnf, **kw)


def compute_track_bounds(width: int, height: int, pad_x: float = 9.0) -> Tuple[float, float, float]:
    """Return horizontal track endpoints and vertical center coordinate."""
    return pad_x, max(pad_x + 10.0, float(width) - pad_x), float(height) / 2.0


def value_to_x(val: float, from_: float, to_: float, x_left: float, x_right: float) -> float:
    """Map numeric slider value onto horizontal canvas coordinate."""
    span = to_ - from_
    return x_left if span <= 0 else x_left + max(0.0, min(1.0, (val - from_) / span)) * (x_right - x_left)


def x_to_value(x: float, from_: float, to_: float, x_left: float, x_right: float) -> float:
    """Map horizontal canvas coordinate onto raw numeric slider value."""
    if x_right <= x_left:
        return from_
    return from_ + max(0.0, min(1.0, (float(x) - x_left) / (x_right - x_left))) * (to_ - from_)


def snap_slider_value(raw: float, from_: float, to_: float, resolution: float = 1.0, is_double: bool = False) -> Union[int, float]:
    """Clamp and quantize a raw slider value to its configured resolution."""
    clamped = max(from_, min(to_, float(raw)))
    res = resolution if resolution > 0 else 1.0
    bounded = max(from_, min(to_, from_ + round((clamped - from_) / res) * res))
    return round(bounded, 4) if is_double else int(round(bounded))


def is_default_marker_hit(x: float, y: float, mx: Optional[float], cy: float) -> bool:
    """Return True when pointer coordinates fall within the 7x11px default-marker hitbox."""
    return mx is not None and abs(float(x) - mx) <= 7.0 and abs(float(y) - cy) <= 11.0


def resolve_thumb_palette(enabled: bool, hovered: bool, dragging: bool, height: int = 24) -> Tuple[str, str, int, int]:
    """Resolve thumb fill, outline, radius, and border width from state and height."""
    active = enabled and (hovered or dragging)
    base_r = 5 if height <= 20 else (7 if height >= 28 else 6)
    fill = SLIDER_THUMB_BG if enabled else SLIDER_THUMB_DISABLED
    outline = (SLIDER_THUMB_HOVER if active else SLIDER_THUMB_BORDER) if enabled else SLIDER_FILL_DISABLED
    return fill, outline, (base_r + 1) if active else base_r, 2 if enabled else 1


def resolve_marker_color(enabled: bool, marker_hovered: bool) -> str:
    """Resolve default-value tick marker color for current interactive state."""
    if not enabled:
        return SLIDER_DEFAULT_MARKER_DISABLED
    return SLIDER_DEFAULT_MARKER_HOVER if marker_hovered else SLIDER_DEFAULT_MARKER


def resolve_track_style(enabled: bool, compact: bool, height: int) -> Tuple[int, str, str, str]:
    """Return (thickness, track_border, track_bg, fill_color) for slider canvas."""
    thk = 5 if (compact or height <= 20) else (7 if height >= 28 else 6)
    if enabled:
        return thk, SLIDER_TRACK_BORDER, SLIDER_TRACK_BG, SLIDER_FILL_ACTIVE
    return thk, BORDER_MUTED, SLIDER_TRACK_DISABLED, SLIDER_FILL_DISABLED


def resolve_button_state_palette(norm: str) -> Tuple[str, str, str, str]:
    """Return (fg, bg, border, cursor) tokens for nudge buttons in normal/disabled state."""
    if norm == "normal":
        return TEXT_PRIMARY, BG_SUBSURFACE, BORDER_CARD, "hand2"
    return TEXT_MUTED, SLIDER_TRACK_DISABLED, BORDER_MUTED, "arrow"


__all__ = [
    "SliderSpec", "SliderStyle", "format_slider_value", "resolve_slider_args",
    "dispatch_state_configure", "compute_track_bounds", "value_to_x", "x_to_value",
    "snap_slider_value", "is_default_marker_hit", "resolve_thumb_palette",
    "resolve_marker_color", "resolve_track_style", "resolve_button_state_palette",
]
