# -*- coding: utf-8 -*-
"""
gui.components.dashboard_action_grid: Pure action pill palette and 2x3 / 3x2
adaptive grid reflow helpers for Tab 1 DashboardView.
Department 05 Frontend & Desktop Engineering Compliant (Rule 28 < 180 lines).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, Dict, Optional, Sequence, Tuple

from gui.theme import (
    BG_BUTTON_ABORT, BG_BUTTON_BYPASS, BG_BUTTON_SHUTDOWN,
    BORDER_BUTTON_ABORT, BORDER_BUTTON_BYPASS, BORDER_BUTTON_SHUTDOWN,
    TEXT_BUTTON_ABORT, TEXT_BUTTON_BYPASS, TEXT_BUTTON_SHUTDOWN,
)

ACTION_BUTTON_GROUPS: Tuple[str, ...] = (
    "btn_pause", "btn_snooze", "btn_custom_action",
    "btn_abort", "btn_bypass", "btn_shutdown",
)

ACTION_BUTTON_SPECS: Tuple[Tuple[Any, ...], ...] = (
    ("btn_pause", "|| Pause", "_handle_pause", "#1F2A3C", "#2A3950", "#151D2B", "#3E5272", "#5B78A3", "#344663", "#FFFFFF", 0, 0),
    ("btn_snooze", "zᶻ +15m Snooze", "_handle_snooze", "#1F2A3C", "#2A3950", "#151D2B", "#3E5272", "#5B78A3", "#344663", "#FFFFFF", 0, 1),
    ("btn_custom_action", "⏯ Toggle Monitor", "_handle_toggle_monitor", "#1F2A3C", "#2A3950", "#151D2B", "#3E5272", "#5B78A3", "#344663", "#FFFFFF", 0, 2),
    ("btn_abort", "✕ Abort", "_handle_abort", BG_BUTTON_ABORT, "#352920", "#181310", BORDER_BUTTON_ABORT, "#F59E0B", "#D97706", TEXT_BUTTON_ABORT, 1, 0),
    ("btn_bypass", "🛡 Bypass Blocks", "_handle_bypass_toggle", BG_BUTTON_BYPASS, "#1A3542", "#0D1C22", BORDER_BUTTON_BYPASS, "#22D3EE", "#0891B2", TEXT_BUTTON_BYPASS, 1, 1),
    ("btn_shutdown", "⚡ Shutdown Now", "_handle_shutdown_now", BG_BUTTON_SHUTDOWN, "#451A20", "#200D10", BORDER_BUTTON_SHUTDOWN, "#F87171", "#EF4444", TEXT_BUTTON_SHUTDOWN, 1, 2),
)

CUSTOM_ACTION_STYLE_MAP: Dict[str, Tuple[str, ...]] = {
    "accent": ("#1F2A3C", "#2A3950", "#151D2B", "#3E5272", "#5B78A3", "#344663", "#FFFFFF"),
    "neutral": ("#1F2A3C", "#2A3950", "#151D2B", "#3E5272", "#5B78A3", "#344663", "#FFFFFF"),
    "info": ("#162A38", "#1F3B4D", "#101E28", "#2E5B78", "#38BDF8", "#0284C7", "#E0F2FE"),
    "warning": ("#2C2217", "#3D2F20", "#1C150E", "#78532A", "#F59E0B", "#D97706", "#FEF3C7"),
    "danger": ("#33181C", "#451A20", "#200D10", "#7F2A35", "#F87171", "#EF4444", "#FEE2E2"),
    "success": ("#142C24", "#1A3D31", "#0E1F19", "#28644F", "#34D399", "#10B981", "#D1FAE5"),
}


def _collect_action_buttons(view: Any) -> Tuple[Any, ...]:
    """Collect the 6 action PillButton widgets from DashboardView if present."""
    return tuple(getattr(view, attr, None) for attr in ACTION_BUTTON_GROUPS)


def _button_min_width(btn: Any, font: Any = None) -> int:
    """Return minimum required width (honoring _base_w and live/target font width)."""
    base_w = max(20, int(getattr(btn, "_base_w", 90) or 90))
    getter = getattr(btn, "get_min_required_width", None)
    if not callable(getter):
        return base_w
    try:
        return max(base_w, int(getter(font=font) if font is not None else getter()))
    except TypeError:
        try: return max(base_w, int(getter()))
        except (tk.TclError, AttributeError, TypeError, ValueError): return base_w
    except (tk.TclError, AttributeError, TypeError, ValueError):
        return base_w


def resolve_action_grid_width(view: Any, metrics: Any = None) -> int:
    """Estimate available width for left_col action grid from ResponsiveMetrics or live widget."""
    m = metrics if metrics is not None else getattr(view, "_current_metrics", None)
    if m is not None:
        mw = int(getattr(m, "width", 0) or 0)
        if mw > 20:
            if getattr(view, "is_studio_view", True):
                w0 = 5 if getattr(m, "tier", "studio") == "wide" else 1
                w_tot = 11 if w0 == 5 else 2
                return max(0, ((mw - 18) * w0) // w_tot - 12)
            return max(0, mw - 26)
    try:
        return max(0, int(view.left_col.winfo_width() or 0))
    except (tk.TclError, AttributeError, TypeError, ValueError):
        return 0


def _sync_btn_min_width(btn: Any, target_width: Optional[int] = None) -> bool:
    """Sync one PillButton to target_width or minimum required width; return True if changed."""
    sync_fn = getattr(btn, "sync_minimum_width", None)
    if not callable(sync_fn):
        return False
    prev_w = int(getattr(btn, "_curr_w", 0) or 0)
    try:
        new_w = int(sync_fn(target_width=target_width)) if target_width is not None else int(sync_fn())
    except TypeError:
        new_w = int(sync_fn())
    return new_w != prev_w


def unlock_oversized_action_pills(view: Any, available_width: Optional[int] = None) -> bool:
    """Reset stale wide PillButton PhotoImages to target column widths when container shrinks."""
    btns = _collect_action_buttons(view)
    if any(b is None for b in btns):
        return False
    avail_w = int(available_width) if available_width is not None else resolve_action_grid_width(view)
    if avail_w <= 20:
        return False
    st = getattr(getattr(view, "grid_frame", None), "_action_grid_state", None)
    cols = 2 if (isinstance(st, (tuple, list)) and st and st[0] == 2) else 3
    rows = (btns[:3], btns[3:]) if cols == 3 else (btns[:2], btns[2:4], btns[4:6])
    if max(sum(int(getattr(b, "_curr_w", 0) or 0) for b in r) for r in rows) + 4 + cols * 4 <= avail_w:
        return False
    _, _, tws, _ = compute_action_grid_plan(view, avail_w)
    return any([_sync_btn_min_width(btn, tws[i] if tws and i < len(tws) else None) for i, btn in enumerate(btns)])


def _apply_2x3_action_grid(gf: tk.Widget, btns: Tuple[Any, ...], mins: Tuple[int, ...]) -> None:
    """Apply balanced 2x3 action pill grid with per-column minimum widths."""
    c0, c1, c2 = max(mins[0], mins[3]), max(mins[1], mins[4]), max(mins[2], mins[5])
    gf.grid_columnconfigure(0, weight=5, minsize=c0, uniform="")
    gf.grid_columnconfigure(1, weight=6, minsize=c1, uniform="")
    gf.grid_columnconfigure(2, weight=6, minsize=c2, uniform="")
    gf.grid_rowconfigure(0, weight=0)
    gf.grid_rowconfigure(1, weight=0)
    gf.grid_rowconfigure(2, weight=0, minsize=0)
    for idx, btn in enumerate(btns):
        btn.grid(row=idx // 3, column=idx % 3, padx=2, pady=3, sticky="ew")


def _apply_3x2_action_grid(gf: tk.Widget, btns: Tuple[Any, ...], mins: Tuple[int, ...]) -> None:
    """Reflow action pills into 2-col x 3-row layout when narrow width cannot fit 3 cols."""
    c0 = max(mins[0], mins[2], mins[4])
    c1 = max(mins[1], mins[3], mins[5])
    gf.grid_columnconfigure(0, weight=1, minsize=c0, uniform="act_2col")
    gf.grid_columnconfigure(1, weight=1, minsize=c1, uniform="act_2col")
    gf.grid_columnconfigure(2, weight=0, minsize=0, uniform="")
    for r in range(3):
        gf.grid_rowconfigure(r, weight=0)
    for idx, btn in enumerate(btns):
        btn.grid(row=idx // 2, column=idx % 2, padx=2, pady=3, sticky="ew")


def estimate_action_button_widths(avail_w: int, cols: int, mins: Sequence[int]) -> Tuple[int, ...]:
    """Compute target pill widths matching Tk 5:6:6 (3-col) or 1:1 (2-col) grid allocation."""
    im = tuple(int(m) for m in mins)
    if avail_w <= 20 or len(im) < 6:
        return im
    inner_w = max(0, int(avail_w) - 4 - int(cols) * 4)
    if cols == 3:
        c0, c1, c2 = max(im[0], im[3]), max(im[1], im[4]), max(im[2], im[5])
        extra = max(0, inner_w - (c0 + c1 + c2))
        d0, d1 = (extra * 5) // 17, (extra * 6) // 17
        d2 = extra - d0 - d1
        return (c0 + d0, c1 + d1, c2 + d2, c0 + d0, c1 + d1, c2 + d2)
    w = max(max(im[0], im[2], im[4]), max(im[1], im[3], im[5]), inner_w // 2)
    return (w, w, w, w, w, w)


def compute_action_grid_plan(
    view: Any, available_width: Optional[int] = None, font: Any = None,
) -> Tuple[int, Tuple[int, ...], Optional[Tuple[int, ...]], Optional[Tuple[int, ...]]]:
    """Compute (cols, mins, target_widths, state_sig) for action pills."""
    btns = _collect_action_buttons(view)
    if any(b is None for b in btns): return 3, (), None, None
    avail_w = int(available_width) if available_width is not None else resolve_action_grid_width(view)
    mins = tuple(_button_min_width(b, font=font) for b in btns)
    c0, c1, c2 = max(mins[0], mins[3]), max(mins[1], mins[4]), max(mins[2], mins[5])
    cols = 3 if (avail_w <= 20 or (c0 + c1 + c2 + 16) <= avail_w) else 2
    sig = (cols, c0, c1, c2) if cols == 3 else (cols, max(mins[0], mins[2], mins[4]), max(mins[1], mins[3], mins[5]))
    return cols, mins, estimate_action_button_widths(avail_w, cols, mins), sig


def apply_action_pill_metrics(view: Any, metrics: Any, pill_font: Any, target_widths: Optional[Sequence[int]] = None) -> None:
    """Update height, radius, font, and optional target_width on all 6 pills."""
    h = int(getattr(metrics, "pill_height", 40) or 40)
    r = max(8, round(11 * float(getattr(metrics, "dpi_scale", 1.0) or 1.0)))
    for i, attr in enumerate(ACTION_BUTTON_GROUPS):
        btn = getattr(view, attr, None)
        if btn is None: continue
        if not hasattr(btn, "set_pill_metrics"): btn.configure(font=pill_font); continue
        tw = int(target_widths[i]) if target_widths is not None and i < len(target_widths) else None
        extra = {} if tw is None else {"target_width": tw}
        try: btn.set_pill_metrics(h, corner_radius=r, font=pill_font, **extra)
        except TypeError: btn.set_pill_metrics(h, corner_radius=r, font=pill_font)


def sync_action_grid_layout(view: Any, available_width: Optional[int] = None, skip_unlock: bool = False) -> int:
    """Keep 2x3 action pills when text fits or adaptively reflow to 3x2 without clipping."""
    gf, btns = getattr(view, "grid_frame", None), _collect_action_buttons(view)
    if gf is None or any(b is None for b in btns): return 3
    avail_w = int(available_width) if available_width is not None else resolve_action_grid_width(view)
    unlocked = False if skip_unlock else unlock_oversized_action_pills(view, avail_w)
    cols, mins, _, state_sig = compute_action_grid_plan(view, avail_w)
    if not unlocked and getattr(gf, "_action_grid_state", None) == state_sig: return cols
    _apply_2x3_action_grid(gf, btns, mins) if cols == 3 else _apply_3x2_action_grid(gf, btns, mins)
    gf._action_grid_state = state_sig
    return cols


__all__ = [
    "ACTION_BUTTON_GROUPS", "ACTION_BUTTON_SPECS", "CUSTOM_ACTION_STYLE_MAP",
    "resolve_action_grid_width", "estimate_action_button_widths", "compute_action_grid_plan",
    "apply_action_pill_metrics", "unlock_oversized_action_pills", "sync_action_grid_layout",
]
