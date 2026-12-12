# -*- coding: utf-8 -*-
"""gui.responsive_controller: Debounced Configure layout controller and centering helper."""

import tkinter as tk
from typing import Any, Dict, Optional, Tuple

from core.app_closer import is_running_under_test
from core.win32_dpi import enable_dpi_awareness, get_dpi_scale_factor, is_dpi_awareness_active
from core.win32_window import get_primary_work_area, resolve_top_level_hwnd
from gui.responsive import (
    ResponsiveMetrics, compute_dpi_compensated_metrics, compute_dpi_window_bounds,
    compute_responsive_metrics,
)
from gui.responsive_fonts import get_named_font, init_font_registry, rescale_named_fonts
from gui.theme import BG_BASE, BORDER_CARD, TEXT_PRIMARY, TEXT_SECONDARY

_VIEW_ATTRS = ("title_bar", "dashboard_view", "telemetry_view", "settings_view", "history_view", "logs_view")


def _coerce_size(size: Any) -> Optional[Tuple[int, int]]:
    """Return valid (w, h) int tuple when both dimensions > 1, else None."""
    if not isinstance(size, (tuple, list)) or len(size) != 2:
        return None
    w, h = size
    if isinstance(w, bool) or isinstance(h, bool) or not isinstance(w, (int, float)) or not isinstance(h, (int, float)):
        return None
    iw, ih = int(w), int(h)
    return (iw, ih) if (iw > 1 and ih > 1) else None


def _apply_target_metrics(target: Any, metrics: ResponsiveMetrics) -> None:
    """Apply ResponsiveMetrics or Studio flag to a single view or chrome target."""
    if target is None:
        return
    if hasattr(target, "apply_responsive_metrics"):
        target.apply_responsive_metrics(metrics)
    elif hasattr(target, "set_studio_view"):
        target.set_studio_view(metrics.is_studio_view)


def _layout_signature(m: ResponsiveMetrics) -> Tuple[Any, ...]:
    """Return layout-significant metrics tuple so same-regime resizes skip redundant reflows."""
    return (
        m.width < 600, m.width < 660, m.width < 720, m.tier == "wide", m.is_studio_view,
        m.grid_cols, m.gauge_size, m.pill_height, m.slider_height,
        m.sparkline_height, m.font_scale, m.pad_scale, round(m.dpi_scale, 3),
    )


def enable_app_dpi_awareness() -> str:
    """Enable process DPI awareness prior to Tk root instantiation."""
    return enable_dpi_awareness()


def resolve_app_dpi_scale(app: Any) -> float:
    """Resolve live monitor DPI scale factor for app, falling back to primary monitor."""
    if is_running_under_test():
        return 1.0
    hwnd = 0
    if app is not None:
        try:
            wid = int(app.winfo_id())
            hwnd = resolve_top_level_hwnd(wid) if wid > 0 else 0
        except (tk.TclError, AttributeError, TypeError, ValueError):
            hwnd = 0
    return get_dpi_scale_factor(hwnd if hwnd > 0 else 0)


def _screen_work_area_fallback(app: Any) -> Optional[Tuple[int, int, int, int]]:
    """Read screen dimensions as work-area fallback when SPI_GETWORKAREA returns None."""
    if app is None:
        return None
    try:
        sw, sh = app.winfo_screenwidth(), app.winfo_screenheight()
    except (tk.TclError, AttributeError, TypeError, ValueError):
        return None
    valid_ints = isinstance(sw, int) and not isinstance(sw, bool) and isinstance(sh, int) and not isinstance(sh, bool)
    return (0, 0, sw, sh) if (valid_ints and sw >= 320 and sh >= 240) else None


def resolve_startup_window_bounds(app: Any) -> Tuple[int, int, int, int]:
    """Resolve DPI-compensated (open_w, open_h, min_w, min_h) clamped to monitor work area."""
    dpi = resolve_app_dpi_scale(app)
    if dpi <= 1.001:
        return (780, 520, 580, 480)
    work_area = get_primary_work_area() or _screen_work_area_fallback(app)
    return compute_dpi_window_bounds(dpi_scale=dpi, work_area=work_area)


def compute_centered_geometry(app: tk.Misc, width: int = 780, height: int = 520) -> str:
    """Compute centered window geometry string matching startup_launch_mode rules."""
    if getattr(app, "startup_launch_mode", "window") == "window":
        app.update_idletasks()
    sw, sh = app.winfo_screenwidth(), app.winfo_screenheight()
    x = max(0, (sw - width) // 2)
    y = max(0, (sh - height) // 2 - 20)
    return f"{width}x{height}+{x}+{y}"


def compute_work_area_centered_geometry(
    app: tk.Misc,
    width: int = 780,
    height: int = 520,
    work_area: Optional[Tuple[int, int, int, int]] = None,
) -> str:
    """Center (width x height) cleanly inside monitor work area (left, top, right, bottom)."""
    area = work_area if work_area is not None else get_primary_work_area()
    if area is None or len(area) != 4 or area[2] <= area[0] or area[3] <= area[1]:
        return compute_centered_geometry(app, int(width), int(height))
    if getattr(app, "startup_launch_mode", "window") == "window" and callable(getattr(app, "update_idletasks", None)):
        app.update_idletasks()
    left, top, right, bottom = (int(v) for v in area)
    x = left + max(0, (right - left - int(width)) // 2)
    y = top + max(0, (bottom - top - int(height)) // 2)
    return f"{int(width)}x{int(height)}+{x}+{y}"


def build_nav_tabs_bar(app: tk.Misc) -> None:
    """Build top navigation tab bar on app using named FONT_BADGE token."""
    bar = tk.Frame(app, bg=BG_BASE, highlightbackground=BORDER_CARD, highlightthickness=1, pady=3, padx=3)
    bar.pack(fill="x", padx=6, pady=(4, 2))
    app.nav_tabs_bar, app.nav_tab_buttons = bar, {}
    tabs = [("dashboard", "🎛️ Dashboard"), ("telemetry", "📊 Telemetry"), ("logs", "📝 Logs"), ("history", "📜 History"), ("settings", "⚙️ Settings")]
    font_badge = get_named_font(app, "FONT_BADGE")
    for col, (tid, label) in enumerate(tabs):
        bar.grid_columnconfigure(col, weight=1)
        btn = tk.Button(bar, text=label, font=font_badge, bg="#161B26", fg=TEXT_SECONDARY, activebackground="#1E2638", activeforeground=TEXT_PRIMARY, relief="flat", bd=0, highlightthickness=1, highlightbackground="#1E2838", padx=4, pady=4, cursor="hand2", command=lambda t=tid: app.switch_tab(t))
        btn.grid(row=0, column=col, padx=2, pady=1, sticky="ew")
        btn.bind("<Enter>", lambda _e, b=btn, t=tid: b.config(bg="#1E2638", fg="#E2E8F0", highlightbackground="#2E3F57") if app.current_tab != t else None)
        btn.bind("<Leave>", lambda _e, b=btn, t=tid: b.config(bg="#161B26", fg=TEXT_SECONDARY, highlightbackground="#1E2838") if app.current_tab != t else None)
        app.nav_tab_buttons[tid] = btn


class ResponsiveLayoutController:
    """Debounced <Configure> coordinator dispatching ResponsiveMetrics to app views."""

    def __init__(self, app: tk.Misc, debounce_ms: int = 80) -> None:
        self.app = app
        self.debounce_ms = max(1, int(debounce_ms))
        self._after_id: Optional[str] = None
        self._pending_size: Optional[Tuple[int, int]] = None
        self._last_size: Optional[Tuple[int, int]] = None
        self._last_metrics: Optional[ResponsiveMetrics] = None
        self._pending_tab_metrics: Dict[str, ResponsiveMetrics] = {}
        self._tab_applied_sig: Dict[str, Tuple[Any, ...]] = {}
        self.app.bind("<Destroy>", self._on_destroy, add="+")

    def seed_initial_metrics(
        self,
        width: int = 780,
        height: int = 520,
        dpi_scale: Optional[float] = None,
        dpi_aware: Optional[bool] = None,
    ) -> ResponsiveMetrics:
        """Seed initial layout signature matching initial Studio build to prevent startup re-dispatch."""
        dpi = float(dpi_scale) if dpi_scale is not None else self._resolve_dpi_scale()
        aware = is_dpi_awareness_active() if dpi_aware is None else bool(dpi_aware)
        self._last_size = (int(width), int(height))
        self._last_metrics = compute_dpi_compensated_metrics(
            int(width), int(height), dpi_scale=dpi, dpi_aware=aware
        )
        self._pending_tab_metrics.clear()
        self._tab_applied_sig.clear()
        return self._last_metrics

    def _safe_after_cancel(self, after_id: Optional[str]) -> None:
        if not after_id:
            return
        try:
            self.app.after_cancel(after_id)
        except (tk.TclError, AttributeError):
            pass

    def _resolve_live_size(self) -> Optional[Tuple[int, int]]:
        try:
            w = int(self.app.winfo_width())
            h = int(self.app.winfo_height())
        except (tk.TclError, AttributeError, ValueError):
            return None
        if (w <= 1 or h <= 1) and self._pending_size is not None:
            w, h = self._pending_size
        if w <= 1 or h <= 1:
            try:
                w = int(self.app.winfo_reqwidth())
                h = int(self.app.winfo_reqheight())
            except (tk.TclError, AttributeError, ValueError):
                return None
        return (w, h) if (w > 1 and h > 1) else None

    def _resolve_dpi_scale(self) -> float:
        return resolve_app_dpi_scale(self.app)

    def _dispatch_views(self, metrics: ResponsiveMetrics) -> None:
        _apply_target_metrics(getattr(self.app, "title_bar", None), metrics)
        tab_decks = getattr(self.app, "tab_decks", None)
        current_tab = getattr(self.app, "current_tab", None)
        if isinstance(tab_decks, dict) and current_tab in tab_decks:
            sig = _layout_signature(metrics)
            self._pending_tab_metrics.pop(current_tab, None)
            _apply_target_metrics(tab_decks[current_tab], metrics)
            self._tab_applied_sig[current_tab] = sig
            for tid in tab_decks:
                if tid != current_tab:
                    self._pending_tab_metrics[tid] = metrics
            return
        for attr in _VIEW_ATTRS[1:]:
            _apply_target_metrics(getattr(self.app, attr, None), metrics)

    def sync_active_tab(self, tab_id: str) -> None:
        """Apply any deferred ResponsiveMetrics to tab_id right before packing into view."""
        metrics = self._pending_tab_metrics.pop(tab_id, None)
        if metrics is None:
            return
        sig = _layout_signature(metrics)
        if self._tab_applied_sig.get(tab_id) == sig:
            return
        tab_decks = getattr(self.app, "tab_decks", None)
        if not isinstance(tab_decks, dict):
            return
        _apply_target_metrics(tab_decks.get(tab_id), metrics)
        self._tab_applied_sig[tab_id] = sig

    def _is_active_tab_synced(self, sig: Tuple[Any, ...]) -> bool:
        tab_decks = getattr(self.app, "tab_decks", None)
        current_tab = getattr(self.app, "current_tab", None)
        if not isinstance(tab_decks, dict) or current_tab not in tab_decks:
            return True
        return current_tab not in self._pending_tab_metrics and self._tab_applied_sig.get(current_tab) == sig

    def on_configure(self, event: Optional[tk.Event]) -> None:
        """Schedule debounced layout reflow when root window size changes."""
        if event is None or getattr(event, "widget", None) is not self.app:
            return
        w = int(getattr(event, "width", 0) or 0)
        h = int(getattr(event, "height", 0) or 0)
        if w <= 1 or h <= 1 or (w, h) == self._last_size:
            return
        self._pending_size = (w, h)
        self.cancel()
        try:
            self._after_id = self.app.after(self.debounce_ms, self.flush)
            self.app._configure_after_id = self._after_id
        except (tk.TclError, AttributeError):
            self._after_id = None

    def flush(self, target_size: Optional[Tuple[int, int]] = None) -> Optional[ResponsiveMetrics]:
        """Apply target or current window dimensions immediately and dispatch to views."""
        self.cancel()
        try:
            if not self.app.winfo_exists():
                return None
        except (tk.TclError, AttributeError):
            return None
        size = _coerce_size(target_size) or self._resolve_live_size()
        self._pending_size = None
        if size is None:
            return None
        w, h = size
        metrics = compute_dpi_compensated_metrics(
            w, h,
            dpi_scale=self._resolve_dpi_scale(),
            dpi_aware=is_dpi_awareness_active(),
        )
        self._last_size = (w, h)
        prev = self._last_metrics
        self._last_metrics = metrics
        sig = _layout_signature(metrics)
        if prev is not None and _layout_signature(prev) == sig and self._is_active_tab_synced(sig):
            return metrics
        rescale_named_fonts(self.app, metrics.font_scale)
        self.app.is_studio_view = metrics.is_studio_view
        self._dispatch_views(metrics)
        return metrics

    def cancel(self) -> None:
        """Idempotently cancel any pending debounced <Configure> callback."""
        self._safe_after_cancel(self._after_id)
        self._after_id = None
        app_id = getattr(self.app, "_configure_after_id", None)
        if app_id:
            self._safe_after_cancel(app_id)
        if hasattr(self.app, "_configure_after_id"):
            self.app._configure_after_id = None

    def _on_destroy(self, event: Optional[tk.Event] = None) -> None:
        if event is None or getattr(event, "widget", None) is self.app:
            self.cancel()


def apply_initial_dpi_layout(
    app: Any,
    size: Optional[Tuple[int, int]] = None,
    dpi_scale: Optional[float] = None,
    dpi_aware: Optional[bool] = None,
) -> ResponsiveMetrics:
    """Seed initial metrics and immediately apply DPI-compensated layout when dpi_scale > 1.0."""
    ctrl = getattr(app, "responsive_controller", None)
    if ctrl is None:
        ctrl = ResponsiveLayoutController(app)
        app.responsive_controller = ctrl
    dpi0 = float(dpi_scale) if dpi_scale is not None else resolve_app_dpi_scale(app)
    aware0 = is_dpi_awareness_active() if dpi_aware is None else bool(dpi_aware)
    w, h = (int(size[0]), int(size[1])) if size is not None else resolve_startup_window_bounds(app)[:2]
    metrics = ctrl.seed_initial_metrics(w, h, dpi_scale=dpi0, dpi_aware=aware0)
    if dpi0 > 1.001:
        rescale_named_fonts(app, metrics.font_scale)
        app.is_studio_view = metrics.is_studio_view
        ctrl._dispatch_views(metrics)
    return metrics


__all__ = [
    "compute_centered_geometry",
    "compute_work_area_centered_geometry",
    "enable_app_dpi_awareness",
    "resolve_app_dpi_scale",
    "resolve_startup_window_bounds",
    "apply_initial_dpi_layout",
    "ResponsiveLayoutController",
]
