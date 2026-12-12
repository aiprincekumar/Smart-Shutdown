# -*- coding: utf-8 -*-
"""
gui.components.gauge_geometry: Pure zero-Tk geometry, colors, and typography
calculations for CircularCountdownGauge.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from dataclasses import dataclass
import math
from typing import Optional, Tuple

from gui.theme import (
    ACCENT_CYAN, FONT_BADGE, FONT_CLOCK, HALO_AMBER, HALO_CRIMSON,
    HALO_CYAN, STATUS_AMBER, STATUS_CRIMSON, STATUS_EMERALD,
)

MAX_GAUGE_SIZE: int = 2000


@dataclass(frozen=True)
class GaugeGeometry:
    """Scaled geometry and typography parameters for CircularCountdownGauge."""

    size: int
    center: float
    outer_bbox: Tuple[int, int, int, int]
    outer_radius: float
    outer_width: int
    outer_cap_r: float
    halo_width: int
    inner_bbox: Tuple[int, int, int, int]
    inner_radius: float
    inner_width: int
    inner_cap_r: float
    clock_font: Tuple[str, int, str]
    sub_font: Tuple[str, int, str]
    label_pady: int


def _compute_ring_metrics(canvas_size: int) -> Tuple[float, int, int, int, int, int]:
    """Compute (center, outer_pad, outer_width, halo_width, inner_pad, inner_width)."""
    scale = canvas_size / 240.0
    center = canvas_size / 2.0
    outer_pad = round(16 * scale)
    outer_width = max(2, round(10 * scale))
    halo_width = max(4, round(16 * scale))
    inner_width = max(3, round(4.4 * scale))
    if canvas_size < 200:
        inner_pad = max(outer_pad + 7, round(28 * scale) + 1)
    else:
        if canvas_size > 420:
            outer_pad = max(outer_pad, (halo_width // 2) + 2)
        inner_pad = max(outer_pad + 12, round(28 * scale) + (1 if canvas_size > 240 else 0))
    return center, outer_pad, outer_width, halo_width, inner_pad, inner_width


def _compute_gauge_fonts(
    canvas_size: int, f_scale: float, clear_rad: float,
) -> Tuple[Tuple[str, int, str], Tuple[str, int, str], int]:
    """Compute (clock_font, sub_font, label_pady) keeping <= 420 parity and safe caps."""
    scale = canvas_size / 240.0
    if canvas_size < 200:
        clock_sz = max(14, round(FONT_CLOCK[1] * scale * f_scale))
        sub_sz = max(6, round(FONT_BADGE[1] * scale * f_scale))
        label_pady = 1
    else:
        clock_sz = max(12, round(FONT_CLOCK[1] * scale * f_scale))
        sub_sz = max(8, round(FONT_BADGE[1] * scale * f_scale))
        if canvas_size > 420:
            clock_sz = min(clock_sz, max(12, round(clear_rad * 0.50)))
            sub_sz = min(sub_sz, max(8, round(clear_rad * 0.125)))
        label_pady = max(1, round(1.5 * scale))
    return (
        (FONT_CLOCK[0], clock_sz, FONT_CLOCK[2]),
        (FONT_BADGE[0], sub_sz, FONT_BADGE[2]),
        label_pady,
    )


def build_gauge_geometry(size: int, font_scale: float = 1.0) -> GaugeGeometry:
    """Compute proportional gauge ring geometry and fonts from target canvas size."""
    canvas_size = max(120, min(MAX_GAUGE_SIZE, int(size)))
    f_scale = float(font_scale)
    center, outer_pad, outer_width, halo_width, inner_pad, inner_width = _compute_ring_metrics(canvas_size)
    clear_rad = max(24.0, (center - inner_pad) - (inner_width / 2.0))
    clock_font, sub_font, label_pady = _compute_gauge_fonts(canvas_size, f_scale, clear_rad)
    return GaugeGeometry(
        size=canvas_size, center=center,
        outer_bbox=(outer_pad, outer_pad, canvas_size - outer_pad, canvas_size - outer_pad),
        outer_radius=center - outer_pad, outer_width=outer_width, outer_cap_r=outer_width / 2.0,
        halo_width=halo_width,
        inner_bbox=(inner_pad, inner_pad, canvas_size - inner_pad, canvas_size - inner_pad),
        inner_radius=center - inner_pad, inner_width=inner_width, inner_cap_r=inner_width / 2.0,
        clock_font=clock_font, sub_font=sub_font, label_pady=label_pady,
    )


def fit_center_font_sizes(
    geom: GaugeGeometry, req_w: float, req_h: float,
) -> Optional[Tuple[int, int]]:
    """Down-scale (clock_sz, sub_sz) only if centered box exceeds clear inner circle chord."""
    clear_r = max(24.0, geom.inner_radius - (geom.inner_width / 2.0) - 6.0)
    diag_r = math.hypot(max(0.0, float(req_w)) / 2.0, max(0.0, float(req_h)) / 2.0)
    if diag_r <= clear_r or diag_r <= 0.0:
        return None
    ratio = (clear_r / diag_r) * 0.96
    return (
        max(10, int(geom.clock_font[1] * ratio)),
        max(6, int(geom.sub_font[1] * ratio)),
    )


def compute_cap_ovals(
    center: float, radius: float, cap_r: float, extent: float
) -> Tuple[Tuple[float, float, float, float], Tuple[float, float, float, float]]:
    """Compute start (12 o'clock) and dynamic end cap oval bounding boxes."""
    start_box = (center - cap_r, center - radius - cap_r, center + cap_r, center - radius + cap_r)
    rad = math.radians(90 - extent)
    ex, ey = center + radius * math.cos(rad), center - radius * math.sin(rad)
    return start_box, (ex - cap_r, ey - cap_r, ex + cap_r, ey + cap_r)


def compute_backing_disc_bbox(geom: GaugeGeometry) -> Tuple[int, int, int, int]:
    """Return bounding box covering the outer gauge track and glow halo."""
    pad = max(1, geom.outer_bbox[0] - (geom.halo_width // 2) - 1)
    return (pad, pad, geom.size - pad, geom.size - pad)


def resolve_outer_colors(remaining_sec: int, pct: float, is_paused: bool) -> Tuple[str, str]:
    """Resolve primary arc and outer glow halo colors from countdown state."""
    if remaining_sec <= 30:
        return STATUS_CRIMSON, HALO_CRIMSON
    if remaining_sec <= 60 or is_paused:
        return STATUS_AMBER, HALO_AMBER
    return (STATUS_EMERALD, "#083328") if pct < 0.4 else (ACCENT_CYAN, HALO_CYAN)


def resolve_inner_color(idle_ratio: float) -> str:
    """Resolve inner inactivity arc color from idle progress ratio."""
    if idle_ratio > 0.85:
        return "#F59E0B"
    return "#8B5CF6" if idle_ratio >= 0.50 else "#10B981"


_build_gauge_geometry = build_gauge_geometry
_compute_cap_ovals = compute_cap_ovals

__all__ = [
    "MAX_GAUGE_SIZE", "GaugeGeometry", "build_gauge_geometry", "_build_gauge_geometry",
    "compute_cap_ovals", "_compute_cap_ovals", "compute_backing_disc_bbox",
    "fit_center_font_sizes", "resolve_outer_colors", "resolve_inner_color",
]
