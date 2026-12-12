# -*- coding: utf-8 -*-
"""
gui.components.scrollbar_math: Pure zero-Tk geometry and wheel math for SlimCanvasScrollbar.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from typing import Optional, Tuple


def compute_thumb_geometry(
    height: int, first: float, last: float, min_thumb_px: int = 24
) -> Optional[Tuple[float, float, float, float]]:
    """Return (y0, y1, thumb_h, travel) or None when scrollbar thumb should auto-hide."""
    span = float(last) - float(first)
    if span >= 0.999 or int(height) <= 1:
        return None
    usable_h = max(1.0, float(height) - 4.0)
    thumb_h = max(min(float(min_thumb_px), usable_h), usable_h * span)
    travel = max(0.0, usable_h - thumb_h)
    y0 = 2.0 + (float(first) / max(1e-6, 1.0 - span)) * travel
    return (y0, y0 + thumb_h, thumb_h, travel)


def compute_jump_fraction(
    click_y: float, height: int, first: float, last: float, min_thumb_px: int = 24
) -> float:
    """Compute target scroll fraction when clicking directly on the scrollbar trough."""
    span = float(last) - float(first)
    scroll_space = max(0.0, 1.0 - span)
    geom = compute_thumb_geometry(height, first, last, min_thumb_px)
    if geom is None or scroll_space <= 1e-6:
        return float(first)
    _, _, thumb_h, travel = geom
    target_y = max(0.0, min(travel, float(click_y) - 2.0 - thumb_h / 2.0))
    return max(0.0, min(scroll_space, (target_y / max(1.0, travel)) * scroll_space))


def compute_drag_fraction(
    delta_y: float, travel: float, drag_first: float, span: float
) -> float:
    """Translate vertical pointer drag delta into clamped yview_moveto fraction."""
    scroll_space = max(0.0, 1.0 - float(span))
    if scroll_space <= 1e-6:
        return float(drag_first)
    delta_frac = (float(delta_y) / max(1.0, float(travel))) * scroll_space
    return max(0.0, min(scroll_space, float(drag_first) + delta_frac))


def compute_wheel_step(num: Optional[int], delta: int) -> int:
    """Compute discrete scroll unit step across Windows MouseWheel and X11 Button-4/5."""
    if num in (4, 5):
        return -1 if num == 4 else 1
    if delta == 0:
        return 0
    return -int(delta / 120) if abs(delta) >= 120 else (-1 if delta > 0 else 1)


__all__ = [
    "compute_thumb_geometry",
    "compute_jump_fraction",
    "compute_drag_fraction",
    "compute_wheel_step",
]
