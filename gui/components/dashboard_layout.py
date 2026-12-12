# -*- coding: utf-8 -*-
"""
gui.components.dashboard_layout: Layout orchestration, gauge clamping, and
responsive reflow helpers for Tab 1 DashboardView (Rule 28 < 340 lines).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from types import SimpleNamespace
from typing import Any, Optional, Sequence, Tuple

from core.win32_dpi import is_dpi_awareness_active
from gui.components.dashboard_action_grid import (
    ACTION_BUTTON_GROUPS, ACTION_BUTTON_SPECS, CUSTOM_ACTION_STYLE_MAP,
    apply_action_pill_metrics, compute_action_grid_plan, resolve_action_grid_width,
    sync_action_grid_layout, unlock_oversized_action_pills,
)
from gui.responsive import estimate_left_col_gauge_limit, resolve_gauge_font_scale


def _clear_dashboard_bindings(view: Any) -> None:
    """Forget pack/grid managers on DashboardView columns and child widgets."""
    for col in (view.left_col, view.right_col):
        col.pack_forget(); col.grid_forget()
    for widget in (view.gauge_card, view.grid_frame, view.health_header, view.health_viewport):
        widget.pack_forget()
    if hasattr(view, "eligibility_card"): view.eligibility_card.pack_forget()


def _pack_right_column(view: Any, fill: str, expand: bool) -> None:
    """Pack pinned health header, scrollable viewport, and bottom eligibility banner."""
    view.health_header.pack(anchor="w", pady=(0, 4))
    view.health_viewport.pack(fill=fill, expand=expand, pady=(0, 4))
    if hasattr(view, "eligibility_card"): view.eligibility_card.pack(fill="x", pady=(4, 0))


def configure_dashboard_columns(view: Any, is_studio: bool, tier: str = "studio") -> None:
    """Reflow DashboardView between 1-col Compact and 2-col Studio/Wide cockpit."""
    view.is_studio_view = bool(is_studio)
    target_mode = (view.is_studio_view, str(tier))
    try: mgr = view.left_col.winfo_manager()
    except (tk.TclError, AttributeError): mgr = ""
    if getattr(view, "_applied_column_mode", None) == target_mode and mgr in ("pack", "grid"):
        return
    _clear_dashboard_bindings(view)
    if not view.is_studio_view:
        view.grid_columnconfigure(0, weight=0, uniform=""); view.grid_columnconfigure(1, weight=0, uniform="")
        view.grid_rowconfigure(0, weight=0)
        view.left_col.pack(side="top", fill="x", padx=4, pady=(2, 4))
        view.right_col.pack(side="top", fill="x", padx=4, pady=4)
        view.gauge_card.pack(fill="x", pady=(0, 4)); view.grid_frame.pack(fill="x", pady=(4, 0))
        _pack_right_column(view, "x", False)
        view._applied_column_mode = target_mode
        return
    w0, w1 = (5, 6) if tier == "wide" else (1, 1)
    view.grid_columnconfigure(0, weight=w0, uniform="studio_col")
    view.grid_columnconfigure(1, weight=w1, uniform="studio_col")
    view.grid_rowconfigure(0, weight=1)
    view.left_col.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=4)
    view.right_col.grid(row=0, column=1, sticky="nsew", padx=(4, 8), pady=4)
    view.grid_frame.pack(side="bottom", fill="x", expand=False, pady=(4, 0))
    view.gauge_card.pack(side="top", fill="both", expand=True, pady=(0, 4))
    _pack_right_column(view, "both", True)
    view._applied_column_mode = target_mode


def apply_health_card_layout(
    health_card: tk.Widget, frames: Sequence[tk.Frame], cols: int, empty_lbl: tk.Label,
) -> None:
    """Reflow visible floating health cards in 1-col pack or 2-col grid without mixing."""
    for child in health_card.winfo_children():
        if isinstance(child, tk.Frame) or child is empty_lbl:
            child.pack_forget(); child.grid_forget()
    for frame in frames:
        frame.pack_forget(); frame.grid_forget()
    empty_lbl.pack_forget(); empty_lbl.grid_forget()
    if cols <= 1 or not frames:
        health_card.grid_columnconfigure(0, weight=0, uniform=""); health_card.grid_columnconfigure(1, weight=0, uniform="")
        if not frames:
            empty_lbl.pack(fill="x", padx=8, pady=24); return
        for frame in frames:
            frame.pack(fill="x", pady=2)
        return
    health_card.grid_columnconfigure(0, weight=1, uniform="health_col")
    health_card.grid_columnconfigure(1, weight=1, uniform="health_col")
    for idx, frame in enumerate(frames):
        frame.grid(row=idx // 2, column=idx % 2, padx=3, pady=3, sticky="nsew")


def sync_eligibility_wrap(card: tk.Widget, lbl: tk.Label, container_width: Optional[int] = None) -> None:
    """Update eligibility label wraplength cleanly for narrow vs Studio/Wide regimes."""
    try:
        top_w = int(card.winfo_toplevel().winfo_width())
    except (tk.TclError, AttributeError, ValueError):
        top_w = 0
    w = int(container_width) if container_width is not None else int(card.winfo_width())
    target = max(200, (w if w > 40 else top_w) - 36) if (1 < top_w < 660 or 40 < w < 300) else 0
    if int(lbl.cget("wraplength") or 0) != target:
        lbl.config(wraplength=target)


def bind_eligibility_wrap(card: tk.Widget, lbl: tk.Label) -> None:
    """Bind <Configure> on eligibility_card (delta >= 8px) for dynamic banner wrap."""
    def _on_cfg(event: tk.Event) -> None:
        w = int(getattr(event, "width", 0) or 0)
        if w <= 20 or abs(w - int(getattr(card, "_last_wrap_w", 0) or 0)) < 8:
            return
        card._last_wrap_w = w
        sync_eligibility_wrap(card, lbl, container_width=w)

    card.bind("<Configure>", _on_cfg, add="+")


def _pos_int(val: Any, min_val: int = 0) -> int:
    """Return int(val) when val is a non-boolean number > min_val, else 0."""
    return int(val) if isinstance(val, (int, float)) and not isinstance(val, bool) and val > min_val else 0


def _safe_winfo_int(widget: Any, method: str) -> int:
    """Safely read a positive integer geometry metric from a Tk widget or mock."""
    fn = getattr(widget, method, None) if widget is not None else None
    if not callable(fn):
        return 0
    try:
        return _pos_int(fn(), 0)
    except (tk.TclError, AttributeError, TypeError, ValueError):
        return 0


def _resolve_grid_rows(view: Any) -> int:
    """Return active action grid row count (3 for 3x2 fallback, 2 for 2x3)."""
    gf = getattr(view, "grid_frame", None)
    state = getattr(gf, "_action_grid_state", (3,))
    return 3 if (isinstance(state, (tuple, list)) and state and state[0] == 2) else 2


def _resolve_grid_height(view: Any, metrics: Any, grid_rows: int, grid_height: Any) -> int:
    """Resolve live or estimated grid_frame height (px)."""
    if _pos_int(grid_height, 1):
        return int(grid_height)
    gf = getattr(view, "grid_frame", None)
    live_h = max(_safe_winfo_int(gf, "winfo_height"), _safe_winfo_int(gf, "winfo_reqheight"))
    if live_h > 1:
        return live_h
    pill_h = _pos_int(getattr(metrics, "pill_height", 40) if metrics is not None else 40, 0) or 40
    return (pill_h + 6) * grid_rows + 8


def _safe_est_gauge_limit(metrics: Any, grid_rows: int, target: int) -> int:
    """Compute estimate_left_col_gauge_limit safely even on partial metrics mocks."""
    if metrics is None:
        return target
    mw = _pos_int(getattr(metrics, "width", None), 20)
    mh = _pos_int(getattr(metrics, "height", None), 20)
    ph = _pos_int(getattr(metrics, "pill_height", None), 0)
    if not (mw and mh and ph):
        return target
    dpi_raw = getattr(metrics, "dpi_scale", 1.0)
    dpi = float(dpi_raw) if isinstance(dpi_raw, (int, float)) and not isinstance(dpi_raw, bool) and dpi_raw > 0 else 1.0
    proxy = SimpleNamespace(
        width=mw, height=mh, pill_height=ph, dpi_scale=dpi,
        tier=str(getattr(metrics, "tier", "studio") or "studio"),
        is_studio_view=bool(getattr(metrics, "is_studio_view", True)),
    )
    return int(estimate_left_col_gauge_limit(proxy, grid_rows=grid_rows))


def _live_geometry_consistent(view: Any, metrics: Any) -> bool:
    """Check whether realized left_col dimensions match the metrics window within +-24px."""
    lc = getattr(view, "left_col", None)
    if _safe_winfo_int(lc, "winfo_width") <= 20 or _safe_winfo_int(lc, "winfo_height") <= 20:
        return False
    top_fn = getattr(view, "winfo_toplevel", None)
    if not callable(top_fn):
        return True
    try:
        top = top_fn()
    except (tk.TclError, AttributeError):
        return False
    tw, th = _safe_winfo_int(top, "winfo_width"), _safe_winfo_int(top, "winfo_height")
    if tw <= 20 or th <= 20:
        return False
    mw, mh = _pos_int(getattr(metrics, "width", 0), 20), _pos_int(getattr(metrics, "height", 0), 20)
    if not (mw and mh):
        return True
    return abs(tw - mw) <= 24 and abs(th - mh) <= 24


def _resolve_live_bounds(
    view: Any, metrics: Any, explicit_size: Tuple[Optional[int], Optional[int]],
) -> Tuple[int, int]:
    """Return (avail_w, avail_h) from explicit args or consistent realized left_col."""
    exp_w, exp_h = explicit_size
    if not getattr(view, "is_studio_view", True):
        aw = int(exp_w) if exp_w is not None else resolve_action_grid_width(view, metrics)
        return aw, (int(exp_h) if exp_h is not None else 0)
    lc = getattr(view, "left_col", None)
    live_ok = _live_geometry_consistent(view, metrics)
    lw = int(exp_w) if exp_w is not None else (_safe_winfo_int(lc, "winfo_width") if live_ok else 0)
    lh = int(exp_h) if exp_h is not None else (_safe_winfo_int(lc, "winfo_height") if live_ok else 0)
    return lw, lh


def resolve_dashboard_gauge_size(
    view: Any, metrics: Any = None, left_width: Optional[int] = None,
    left_height: Optional[int] = None, **overrides: Any,
) -> int:
    """Resolve physical gauge size (px) clamped safely inside left_col above action pills."""
    grid_height = overrides.pop("grid_height", None)
    if overrides:
        raise TypeError(f"Unexpected keyword argument(s): {', '.join(sorted(overrides))}")
    m = metrics if metrics is not None else getattr(view, "_current_metrics", None)
    target = int(getattr(m, "gauge_size", 268) or 268)
    grid_rows = _resolve_grid_rows(view)
    est_limit = _safe_est_gauge_limit(m, grid_rows, target)
    gf_h = _resolve_grid_height(view, m, grid_rows, grid_height)
    lw, lh = _resolve_live_bounds(view, m, (left_width, left_height))
    w_pad = 8 if getattr(view, "is_studio_view", True) else 16
    max_w = max(140, lw - w_pad) if lw > 20 else target
    max_h = max(140, lh - gf_h - 14) if lh > 20 else target
    return max(140, min(target, est_limit, max_w, max_h))


def _resolve_view_dpi_aware(view: Any, dpi_aware: Optional[bool] = None) -> bool:
    """Resolve and cache DPI awareness flag for view font-scale calculation."""
    if dpi_aware is not None:
        view._dpi_aware_cached = bool(dpi_aware)
        return bool(dpi_aware)
    for attr in ("_dpi_aware_override", "_dpi_aware_cached"):
        val = getattr(view, attr, None)
        if val is not None:
            return bool(val)
    return bool(is_dpi_awareness_active())


def _apply_clamped_gauge(view: Any, metrics: Any, explicit_size: Tuple[Optional[int], Optional[int]] = (None, None), dpi_aware: Optional[bool] = None) -> bool:
    """Resolve clamped gauge size and apply font_scale to view.gauge_card safely."""
    if getattr(view, "_syncing_gauge", False):
        return False
    gauge = getattr(view, "gauge_card", None)
    if gauge is None or not callable(getattr(gauge, "set_size", None)):
        return False
    lw, lh = explicit_size
    has_live = _live_geometry_consistent(view, metrics) or _pos_int(lw, 20) > 0 or _pos_int(lh, 20) > 0
    if metrics is None and not has_live:
        return False
    view._syncing_gauge = True
    try:
        target = resolve_dashboard_gauge_size(view, metrics, left_width=lw, left_height=lh)
        aware = _resolve_view_dpi_aware(view, dpi_aware)
        fs_base = float(getattr(metrics, "font_scale", 1.0) or 1.0)
        dpi_val = float(getattr(metrics, "dpi_scale", 1.0) or 1.0)
        return bool(gauge.set_size(target, font_scale=resolve_gauge_font_scale(fs_base, dpi_val, aware)))
    finally:
        view._syncing_gauge = False


def sync_dashboard_gauge_size(view: Any, left_width: Optional[int] = None, left_height: Optional[int] = None) -> bool:
    """Re-clamp and update view.gauge_card from current metrics and left_col geometry."""
    return _apply_clamped_gauge(view, getattr(view, "_current_metrics", None), (left_width, left_height))


def _flush_view_idletasks(view: Any) -> bool:
    """Run update_idletasks safely when view exists and exposes the method; return exists."""
    fn_exists = getattr(view, "winfo_exists", None)
    try:
        exists = bool(callable(fn_exists) and fn_exists())
    except (tk.TclError, AttributeError):
        return False
    if exists and callable(getattr(view, "update_idletasks", None)):
        view.update_idletasks()
    return exists


_apply_action_pill_metrics = apply_action_pill_metrics


def sync_dashboard_responsive_widgets(view: Any, metrics: Any, pill_font: Any, dpi_aware: Optional[bool] = None) -> None:
    """Sync action pills, 2x3/3x2 grid geometry, and clamped gauge in a single pass."""
    if getattr(view, "_current_metrics", None) is None:
        view._current_metrics = metrics
    view._pending_metrics_sync = True
    avail_w = resolve_action_grid_width(view, metrics)
    _, _, target_widths, _ = compute_action_grid_plan(view, avail_w, font=pill_font)
    _apply_action_pill_metrics(view, metrics, pill_font, target_widths=target_widths)
    sync_action_grid_layout(view, available_width=avail_w, skip_unlock=True)
    lc = getattr(view, "left_col", None)
    if lc is not None and avail_w > 20:
        lc._last_action_avail_w = avail_w
    _apply_clamped_gauge(view, metrics, dpi_aware=dpi_aware)


def _dim_changed(widget: Any, attr: str, val: int) -> bool:
    """Record val when > 20 and changed >= 4px from widget.<attr>; return True if updated."""
    if val <= 20 or abs(val - int(getattr(widget, attr, 0) or 0)) < 4:
        return False
    setattr(widget, attr, val)
    return True


def _handle_left_col_configure(view: Any, lc: Any, event: tk.Event) -> None:
    """Reflow action pills on width change and re-clamp gauge on (w, h) change >= 4px."""
    w, h = _pos_int(getattr(event, "width", 0), 0), _pos_int(getattr(event, "height", 0), 0)
    just_settled = False
    if getattr(view, "_pending_metrics_sync", False):
        exp_w = resolve_action_grid_width(view, getattr(view, "_current_metrics", None))
        if w > 20 and exp_w > 20 and abs(w - exp_w) > 24:
            return
        if w > 20:
            view._pending_metrics_sync = False
            just_settled = True
    dw, dh = _dim_changed(lc, "_last_action_avail_w", w), _dim_changed(lc, "_last_action_avail_h", h)
    if dw or just_settled:
        sync_action_grid_layout(view, available_width=w)
    if not (dw or dh):
        return
    sync_dashboard_gauge_size(view, left_width=(w if w > 20 else None), left_height=(h if h > 20 else None))


def _handle_grid_frame_configure(view: Any, gf: Any, event: tk.Event) -> None:
    """Re-clamp gauge above grid_frame when action grid height shifts >= 4px."""
    gh = _pos_int(getattr(event, "height", 0), 0)
    if _dim_changed(gf, "_last_grid_h", gh):
        sync_dashboard_gauge_size(view)


def bind_action_grid_resize(view: Any) -> None:
    """Bind <Configure> on left_col and grid_frame (delta >= 4px) for pills and gauge clamp."""
    lc = getattr(view, "left_col", None)
    if lc is not None:
        lc.bind("<Configure>", lambda e: _handle_left_col_configure(view, lc, e), add="+")
    gf = getattr(view, "grid_frame", None)
    if gf is not None and callable(getattr(gf, "bind", None)):
        gf.bind("<Configure>", lambda e: _handle_grid_frame_configure(view, gf, e), add="+")


__all__ = [
    "ACTION_BUTTON_GROUPS", "ACTION_BUTTON_SPECS", "CUSTOM_ACTION_STYLE_MAP",
    "configure_dashboard_columns", "apply_health_card_layout", "sync_eligibility_wrap",
    "bind_eligibility_wrap", "bind_action_grid_resize", "resolve_action_grid_width",
    "unlock_oversized_action_pills", "sync_action_grid_layout",
    "resolve_dashboard_gauge_size", "sync_dashboard_gauge_size",
    "sync_dashboard_responsive_widgets",
]
