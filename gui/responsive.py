# -*- coding: utf-8 -*-
"""gui.responsive: Pure zero-Tk 3-tier responsive breakpoint and scaling calculator."""

from dataclasses import dataclass
from typing import Literal, Optional, Tuple

BreakpointTier = Literal["compact", "studio", "wide"]

COMPACT_STACK_MAX_WIDTH: int = 659
COMPACT_MAX_WIDTH: int = 759
STUDIO_MAX_WIDTH: int = 1199
MIN_WIDE_GAUGE_SIZE: int = 220
MAX_GAUGE_SIZE: int = 2000


@dataclass(frozen=True)
class ResponsiveMetrics:
    """Immutable responsive layout and scaling metrics for a window snapshot."""

    width: int
    height: int
    tier: BreakpointTier
    dpi_scale: float
    zoom_factor: float
    font_scale: float
    pad_scale: float
    gauge_size: int
    pill_height: int
    slider_height: int
    sparkline_height: int
    grid_cols: int
    is_studio_view: bool


def resolve_breakpoint_tier(width: int) -> BreakpointTier:
    """Resolve BreakpointTier ('compact', 'studio', or 'wide') from window width."""
    w = int(width)
    if w <= COMPACT_MAX_WIDTH:
        return "compact"
    if w <= STUDIO_MAX_WIDTH:
        return "studio"
    return "wide"


def compute_grid_columns(tier: BreakpointTier, width: int = 780) -> int:
    """Return grid column count (1, 2, or 3) honoring the 660px compact stack split."""
    w = int(width)
    if w <= COMPACT_STACK_MAX_WIDTH:
        return 1
    if w >= 1200 or (tier == "wide" and w >= 1200):
        return 3
    return 2


def compute_scaled_font_size(
    base_pt: int,
    scale: float,
    min_pt: int = 7,
    max_pt: int = 44,
) -> int:
    """Scale an integer font point size and clamp inside [min_pt, max_pt]."""
    scaled = round(int(base_pt) * float(scale))
    return max(int(min_pt), min(int(max_pt), int(scaled)))


def _compute_studio_regime(w: int, h: int) -> Tuple[int, float, float]:
    """Return (gauge_size, base_font_scale, pad_scale) for 660..1199px regimes."""
    if w < 960 or h < 580:
        return 268, 1.00, 1.00
    gauge = min(300, max(268, round(268 + (w - 960) * 32 / 239)))
    return gauge, 1.04, 1.05


def _compute_wide_regime(w: int, h: int = 800) -> Tuple[int, float, float]:
    """Return (gauge_size, base_font_scale, pad_scale) for >= 1200px wide regime."""
    col_w = ((int(w) - 18) * 5) // 11 - 12
    col_h = max(140, int(h) - 224)
    gauge = max(MIN_WIDE_GAUGE_SIZE, min(MAX_GAUGE_SIZE, round(min(col_w, col_h) * 0.84)))
    span = min(int(w), 1920) - 1200
    font_s = max(1.08, min(1.22, 1.08 + span * 0.14 / 720))
    return gauge, font_s, 1.15


def _resolve_base_regime(
    w: int,
    h: int,
) -> Tuple[bool, int, int, int, int, float, float]:
    """Return (is_studio, gauge, pill_h, slider_h, spark_h, font_s, pad_s)."""
    if w <= COMPACT_STACK_MAX_WIDTH:
        gauge = max(168, min(224, int(min(w * 0.34, h * 0.42))))
        return False, gauge, 36, 20, 26, 0.90, 0.85
    if w <= STUDIO_MAX_WIDTH:
        gauge, font_s, pad_s = _compute_studio_regime(w, h)
        return True, gauge, 40, 24, 30, font_s, pad_s
    gauge, font_s, pad_s = _compute_wide_regime(w, h)
    return True, gauge, 44, 28, 40, font_s, pad_s


def compute_responsive_metrics(
    width: int,
    height: int,
    dpi_scale: float = 1.0,
) -> ResponsiveMetrics:
    """Compute deterministic 3-tier responsive metrics with 720x500/780x520 anchor parity."""
    w = max(1, int(width))
    h = max(1, int(height))
    dpi = max(1.0, float(dpi_scale))
    tier = resolve_breakpoint_tier(w)
    grid_cols = compute_grid_columns(tier, w)
    is_studio, gauge, pill_h, slider_h, spark_h, base_font_s, pad_s = _resolve_base_regime(w, h)
    dpi_boost = 1.0 + (dpi - 1.0) * 0.25 if dpi != 1.0 else 1.0
    raw_zoom = base_font_s * dpi_boost
    font_scale = round(max(0.88, min(1.25, raw_zoom)), 3)
    zoom_factor = round(raw_zoom, 3)
    return ResponsiveMetrics(
        width=w,
        height=h,
        tier=tier,
        dpi_scale=round(dpi, 3),
        zoom_factor=zoom_factor,
        font_scale=font_scale,
        pad_scale=pad_s,
        gauge_size=gauge,
        pill_height=pill_h,
        slider_height=slider_h,
        sparkline_height=spark_h,
        grid_cols=grid_cols,
        is_studio_view=is_studio,
    )


def scale_logical_px(px: int, dpi_scale: float) -> int:
    """Scale a logical DIP dimension into physical pixels using dpi_scale."""
    dpi = max(1.0, float(dpi_scale))
    if dpi <= 1.001:
        return int(px)
    return max(1, round(int(px) * dpi))


def compute_dpi_window_bounds(
    dpi_scale: float = 1.0,
    work_area: Optional[Tuple[int, int, int, int]] = None,
    base_size: Tuple[int, int] = (780, 520),
    min_size: Tuple[int, int] = (580, 480),
) -> Tuple[int, int, int, int]:
    """Compute DPI-scaled (open_w, open_h, min_w, min_h) clamped inside work_area."""
    dpi = max(1.0, float(dpi_scale))
    open_w = scale_logical_px(int(base_size[0]), dpi)
    open_h = scale_logical_px(int(base_size[1]), dpi)
    min_w = scale_logical_px(int(min_size[0]), dpi)
    min_h = scale_logical_px(int(min_size[1]), dpi)
    if work_area is not None and len(work_area) == 4:
        left, top, right, bottom = (int(v) for v in work_area)
        if right > left and bottom > top:
            open_w = min(open_w, max(320, (right - left) - 16))
            open_h = min(open_h, max(240, (bottom - top) - 16))
    min_w = min(min_w, open_w)
    min_h = min(min_h, open_h)
    return (open_w, open_h, min_w, min_h)


def resolve_gauge_font_scale(
    font_scale: float,
    dpi_scale: float,
    dpi_aware: bool = False,
) -> float:
    """Factor out dpi_scale when Win32 DPI awareness scales Tk point fonts natively."""
    fs = float(font_scale)
    dpi = float(dpi_scale)
    if dpi_aware and dpi > 1.0:
        return round(max(0.25, fs / dpi), 3)
    return fs


def compute_dpi_compensated_metrics(
    phys_w: int,
    phys_h: int,
    dpi_scale: float = 1.0,
    dpi_aware: bool = False,
) -> ResponsiveMetrics:
    """Evaluate breakpoints in logical DIPs, scale pixels by DPI, and avoid font double-scaling."""
    w = max(1, int(phys_w))
    h = max(1, int(phys_h))
    dpi = max(1.0, float(dpi_scale))
    if (not dpi_aware) and dpi <= 1.001:
        return compute_responsive_metrics(w, h, dpi)
    logical_w = w if dpi <= 1.001 else max(1, round(w / dpi))
    logical_h = h if dpi <= 1.001 else max(1, round(h / dpi))
    tier = resolve_breakpoint_tier(logical_w)
    grid_cols = compute_grid_columns(tier, logical_w)
    is_studio, base_gauge, base_pill_h, base_slider_h, base_spark_h, base_font_s, pad_s = _resolve_base_regime(
        logical_w, logical_h
    )
    gauge = min(MAX_GAUGE_SIZE, scale_logical_px(base_gauge, dpi))
    pill_h = scale_logical_px(base_pill_h, dpi)
    slider_h = min(36, scale_logical_px(base_slider_h, dpi))
    spark_h = min(64, scale_logical_px(base_spark_h, dpi))
    dpi_boost = 1.0 if dpi_aware or dpi <= 1.001 else (1.0 + (dpi - 1.0) * 0.25)
    raw_zoom = base_font_s * dpi_boost
    return ResponsiveMetrics(
        width=w,
        height=h,
        tier=tier,
        dpi_scale=round(dpi, 3),
        zoom_factor=round(raw_zoom, 3),
        font_scale=round(max(0.88, min(1.25, raw_zoom)), 3),
        pad_scale=pad_s,
        gauge_size=gauge,
        pill_height=pill_h,
        slider_height=slider_h,
        sparkline_height=spark_h,
        grid_cols=grid_cols,
        is_studio_view=is_studio,
    )


def estimate_left_col_gauge_limit(metrics: ResponsiveMetrics, grid_rows: int = 2) -> int:
    """Estimate maximum physical gauge px fitting inside left_col above action pills."""
    w = max(1, int(metrics.width))
    h = max(1, int(metrics.height))
    if not metrics.is_studio_view:
        return max(140, w - 26)
    w0, w_tot = (5, 11) if metrics.tier == "wide" else (1, 2)
    col_w = ((w - 18) * w0) // w_tot - 12
    avail_w = col_w - 16
    dpi = max(1.0, float(metrics.dpi_scale))
    chrome_h = round((114 if metrics.tier == "wide" else 96) * dpi)
    rows = max(1, int(grid_rows))
    grid_h = (int(metrics.pill_height) + 6) * rows + 8
    avail_h = (h - chrome_h) - grid_h - 14
    return max(140, min(avail_w, avail_h))


__all__ = [
    "BreakpointTier",
    "COMPACT_STACK_MAX_WIDTH",
    "COMPACT_MAX_WIDTH",
    "STUDIO_MAX_WIDTH",
    "MIN_WIDE_GAUGE_SIZE",
    "MAX_GAUGE_SIZE",
    "ResponsiveMetrics",
    "resolve_breakpoint_tier",
    "compute_grid_columns",
    "compute_scaled_font_size",
    "compute_responsive_metrics",
    "scale_logical_px",
    "compute_dpi_window_bounds",
    "resolve_gauge_font_scale",
    "compute_dpi_compensated_metrics",
    "estimate_left_col_gauge_limit",
]
