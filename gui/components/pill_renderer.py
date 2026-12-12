# -*- coding: utf-8 -*-
"""
gui.components.pill_renderer: Pillow 3x supersampled anti-aliased pill surface renderer.
Extracted for Rule 28 modularity and responsive PillButton height transitions.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from dataclasses import dataclass
import functools
from typing import Any, Optional, Tuple
from PIL import Image, ImageColor, ImageDraw, ImageTk


@dataclass(frozen=True)
class _PillStyle:
    """Immutable rendering style configuration for a PillButton state."""

    bg_color: str
    border_color: str
    is_hover: bool = False
    is_pressed: bool = False


PillStyle = _PillStyle


def _apply_crescent_rim(
    base: Image.Image, geom: Tuple[int, int, int, int, int], color: Tuple[int, int, int, int], shift_y: int
) -> Image.Image:
    """Composite an anti-aliased top or bottom inner bevel crescent onto base."""
    ix0, iy0, ix1, iy1, ir = geom
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.rounded_rectangle([ix0, iy0, ix1, iy1], radius=ir, fill=color)
    draw.rounded_rectangle([ix0, iy0 + shift_y, ix1, iy1 + shift_y], radius=ir, fill=(0, 0, 0, 0))
    return Image.alpha_composite(base, layer)


def _render_pill_surface(
    size: Tuple[int, int], parent_bg: str, box: Tuple[int, int, int, int], render_cfg: Tuple[int, int, _PillStyle]
) -> Image.Image:
    """Render outer shadow, bordered pill face, and 3D inner bevels on RGBA surface."""
    r, scale, style = render_cfg
    x0, y0, x1, y1 = box
    img = Image.new("RGBA", size, (*ImageColor.getrgb(parent_bg), 255))
    if not style.is_pressed:
        shd = Image.new("RGBA", size, (0, 0, 0, 0))
        alpha = 170 if style.is_hover else 150
        ImageDraw.Draw(shd).rounded_rectangle([x0, y0 + scale, x1, y1 + scale], radius=r, fill=(0, 0, 0, alpha))
        img = Image.alpha_composite(img, shd)
    face = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(face).rounded_rectangle(
        [x0, y0, x1, y1], radius=r, fill=style.bg_color, outline=style.border_color, width=scale
    )
    img = Image.alpha_composite(img, face)
    geom = (x0 + scale, y0 + scale, x1 - scale, y1 - scale, max(2, r - scale))
    if style.is_pressed:
        return _apply_crescent_rim(img, geom, (0, 0, 0, 105), scale + 1)
    top_a, bot_a = (62, 75) if style.is_hover else (42, 65)
    img = _apply_crescent_rim(img, geom, (255, 255, 255, top_a), scale)
    return _apply_crescent_rim(img, geom, (0, 0, 0, bot_a), -scale)


@functools.lru_cache(maxsize=96)
def _render_pill_rgb_cached(
    w: int, h: int, parent_bg: str, corner_radius: int, style: _PillStyle
) -> Optional[Image.Image]:
    """Render and cache root-independent 3x supersampled RGB pill surface."""
    try:
        cw, ch = max(20, int(w)), max(20, int(h))
        scale = 3
        sw, sh = cw * scale, ch * scale
        r = min(int(corner_radius), max(2, (ch - 2) // 2)) * scale
        pad = 1
        y_off = scale if style.is_pressed else 0
        box = (pad, pad + y_off, sw - 1 - pad, sh - 1 - pad - (0 if style.is_pressed else scale))
        img = _render_pill_surface((sw, sh), parent_bg, box, (r, scale, style))
        return img.convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
    except Exception:
        return None


def render_pill_photo(
    master: Any,
    size: Tuple[int, int],
    parent_bg: str,
    corner_radius: int,
    style: _PillStyle,
) -> Optional[ImageTk.PhotoImage]:
    """Generate tactile 3D anti-aliased rounded pill ImageTk.PhotoImage using cached RGB surfaces."""
    try:
        w, h = max(20, int(size[0])), max(20, int(size[1]))
        img = _render_pill_rgb_cached(w, h, str(parent_bg), int(corner_radius), style)
        if img is None:
            return None
        return ImageTk.PhotoImage(img, master=master)
    except Exception:
        return None


__all__ = ["PillStyle", "_PillStyle", "render_pill_photo"]
