# -*- coding: utf-8 -*-
"""gui.window_reveal_staging: Offscreen withdrawn layout flush, alpha cloaking, and atomic Win32 reveal."""

import math, re, sys, tkinter as tk
from typing import Any, Optional, Tuple
from core.win32_window import redraw_window_now, resolve_top_level_hwnd

_GEOM_RE = re.compile(r"^\s*(\d+)x(\d+)")


def _call(obj: Any, method: str, *args: Any) -> Any:
    fn = getattr(obj, method, None)
    if not callable(fn): return None
    try: return fn(*args)
    except Exception: return None


def coerce_valid_size(val: Any) -> Optional[Tuple[int, int]]:
    """Return (w, h) when val is a 2-tuple of non-bool ints > 1, else None."""
    if not isinstance(val, (tuple, list)) or len(val) != 2: return None
    w, h = val
    ok = isinstance(w, int) and isinstance(h, int) and not (isinstance(w, bool) or isinstance(h, bool))
    return (w, h) if (ok and w > 1 and h > 1) else None


def parse_geometry_size(geom: Any) -> Optional[Tuple[int, int]]:
    """Extract (width, height) from a Tk geometry string when > 1x1, else None."""
    m = _GEOM_RE.match(geom) if isinstance(geom, str) else None
    return (int(m[1]), int(m[2])) if (m and int(m[1]) > 1 and int(m[2]) > 1) else None


def _parse_alpha(raw: Any) -> Optional[float]:
    if isinstance(raw, bool) or not isinstance(raw, (int, float, str)): return None
    try:
        v = float(raw.strip() if isinstance(raw, str) else raw)
        return v if math.isfinite(v) else None
    except ValueError: return None


def begin_alpha_staging(app: Any) -> Optional[float]:
    """Cloak visible window to alpha=0.0 before mapping; preserve existing <= 0.0 alpha."""
    if not callable(getattr(app, "attributes", None)): return None
    prev = _parse_alpha(_call(app, "attributes", "-alpha"))
    if prev is None or prev <= 0.0: return prev
    try:
        app.attributes("-alpha", 0.0)
        return prev
    except Exception: return None


def end_alpha_staging(app: Any, saved_alpha: Optional[float]) -> None:
    """Restore window alpha only when saved_alpha was positive (> 0.0)."""
    if isinstance(saved_alpha, (int, float)) and not isinstance(saved_alpha, bool) and saved_alpha > 0.0:
        _call(app, "attributes", "-alpha", float(saved_alpha))


def preapply_titlebar_override(app: Any, show_native: Optional[bool] = None) -> None:
    """Apply Tk overrideredirect while withdrawn without triggering Win32 frame styles."""
    native = bool(getattr(getattr(app, "config", None), "show_native_titlebar", False)) if show_native is None else bool(show_native)
    ovr = not native
    if callable(getattr(app, "overrideredirect", None)) and (not isinstance(app, tk.Misc) or bool(_call(app, "overrideredirect")) != ovr):
        _call(app, "overrideredirect", ovr)


def _resolve_target_size(app: Any, target_size: Optional[Tuple[int, int]]) -> Optional[Tuple[int, int]]:
    ctrl = getattr(app, "responsive_controller", None)
    for cand in (coerce_valid_size(target_size), parse_geometry_size(_call(app, "geometry")),
                 coerce_valid_size(getattr(ctrl, "_last_size", None)), coerce_valid_size(getattr(app, "_startup_size", None))):
        if cand is not None: return cand
    return None


def _is_withdrawn(app: Any) -> bool:
    if not callable(getattr(app, "wm_state", None)): return False
    st = _call(app, "wm_state")
    return st == "withdrawn" if isinstance(st, str) else (not isinstance(app, tk.Misc))


def flush_app_layout(app: Any, target_size: Optional[Tuple[int, int]] = None) -> None:
    """Invoke app.flush_responsive_layout with target_size, falling back to zero-arg."""
    fn = getattr(app, "flush_responsive_layout", None)
    if not callable(fn): return
    try: fn(target_size=target_size) if target_size is not None else fn()
    except TypeError: _call(app, "flush_responsive_layout")
    except Exception: pass


def _resolve_redraw_hwnd(app: Any) -> int:
    if sys.platform != "win32" or not isinstance(app, tk.Misc): return 0
    wid = _call(app, "winfo_id")
    return int(resolve_top_level_hwnd(wid) or 0) if (isinstance(wid, int) and not isinstance(wid, bool) and wid > 0) else 0


def reveal_staged_window(app: Any, target_size: Optional[Tuple[int, int]] = None) -> None:
    """Build layout offscreen while withdrawn, map at alpha=0.0, repaint, then reveal."""
    size = _resolve_target_size(app, target_size)
    if _is_withdrawn(app):
        flush_app_layout(app, size)
        _call(app, "update_idletasks")
    saved = begin_alpha_staging(app)
    _call(app, "deiconify"); _call(app, "state", "normal")
    if hasattr(app, "apply_titlebar_mode"): _call(app, "apply_titlebar_mode")
    _call(app, "update_idletasks")
    hwnd = _resolve_redraw_hwnd(app)
    if hwnd > 0: redraw_window_now(hwnd)
    end_alpha_staging(app, saved)
    if hwnd > 0: redraw_window_now(hwnd)
    _call(app, "lift"); _call(app, "focus_force")


__all__ = [
    "coerce_valid_size", "parse_geometry_size", "begin_alpha_staging",
    "end_alpha_staging", "preapply_titlebar_override", "flush_app_layout", "reveal_staged_window",
]
