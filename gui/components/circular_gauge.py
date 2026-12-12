# -*- coding: utf-8 -*-
"""
gui.components.circular_gauge: Modular Circular Countdown Gauge Component.
Features dual concentric rings: Master Shutdown Countdown (outer ring) and
Physical User Inactivity Timer (inner ring), with dynamic resize support.
Department 05 Frontend and Desktop Engineering Compliant (Rule 28 < 250 lines).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
import tkinter.font as tkfont
from typing import Any, Optional, Tuple

from gui.components.gauge_geometry import (
    MAX_GAUGE_SIZE, GaugeGeometry, _build_gauge_geometry, _compute_cap_ovals,
    build_gauge_geometry, compute_backing_disc_bbox, compute_cap_ovals,
    fit_center_font_sizes, resolve_inner_color, resolve_outer_colors,
)
from gui.components.status_resolver import resolve_input_activity_state
from gui.theme import (
    BG_BASE, FONT_BADGE, FONT_CLOCK, STATUS_AMBER, TEXT_MUTED, TEXT_PRIMARY,
    TRACK_RING, TRANSPARENT_KEY_COLOR,
)


class CircularCountdownGauge(tk.Frame):
    """Multi-layer concentric dual-ring countdown gauge (default 268x268)."""

    _DYNAMIC_TAGS = (
        "halo", "halo_outer", "arc", "arc_outer",
        "cap", "cap_outer", "arc_inner", "cap_inner",
    )

    def __init__(
        self, parent: tk.Widget, size: int = 268,
        compact: bool = False, auto_resize: bool = False, **kwargs: Any,
    ):
        transparent_bg = bool(kwargs.pop("transparent_bg", False))
        disc_outline = str(kwargs.pop("disc_outline", "") or "")
        super().__init__(parent, bg=BG_BASE, highlightthickness=0, bd=0, **kwargs)
        self._compact = bool(compact)
        self._auto_resize = bool(auto_resize)
        self._transparent_bg = False
        self._disc_outline = disc_outline
        self._font_scale: float = 1.0
        self._fonts_clamped: bool = False
        self._last_countdown_args: Optional[Tuple[Any, ...]] = None
        self._geom = _build_gauge_geometry(min(MAX_GAUGE_SIZE, int(size)), font_scale=self._font_scale)
        g = self._geom
        self.canvas = tk.Canvas(self, width=g.size, height=g.size, bg=BG_BASE, highlightthickness=0, bd=0)
        self.canvas.pack(anchor="center", expand=True, pady=0 if self._compact else (2, 4))
        self.canvas.create_oval(*g.outer_bbox, outline=TRACK_RING, width=g.outer_width, tags=("track", "track_outer"))
        self.canvas.create_oval(*g.inner_bbox, outline="#181F2A", width=g.inner_width, tags="track_inner")
        self._build_center_labels()
        if transparent_bg:
            self.set_transparent_background(True, disc_outline=disc_outline)
        self.update_countdown(900, 900, False)

    def _backing_disc_bbox(self) -> Tuple[int, int, int, int]:
        """Return bounding box covering the outer gauge track and glow halo."""
        return compute_backing_disc_bbox(self._geom)

    def set_transparent_background(self, enabled: bool, disc_outline: str = "") -> None:
        """Toggle chroma-key outer backdrop with an opaque BG_BASE circular backing disc."""
        self._transparent_bg = bool(enabled)
        if disc_outline or not self._transparent_bg:
            self._disc_outline = str(disc_outline or "")
        bg = TRANSPARENT_KEY_COLOR if self._transparent_bg else BG_BASE
        self.config(bg=bg)
        self.canvas.config(bg=bg)
        self.canvas.delete("backing_disc")
        if self._transparent_bg:
            outline = self._disc_outline
            self.canvas.create_oval(*self._backing_disc_bbox(), fill=BG_BASE, outline=outline, width=1 if outline else 0, tags=("backing_disc",))
            self.canvas.tag_lower("backing_disc")

    def set_size(self, size: int, font_scale: float = 1.0) -> bool:
        """Resize gauge canvas, rings, and typography proportionally; returns True if updated."""
        target = max(140, min(MAX_GAUGE_SIZE, int(size)))
        fs = float(font_scale)
        if abs(target - self._geom.size) < 4 and abs(fs - self._font_scale) < 0.05:
            return False
        if not self.canvas.winfo_exists():
            return False
        self._geom = _build_gauge_geometry(target, font_scale=fs)
        self._font_scale = fs
        g = self._geom
        self.canvas.configure(width=g.size, height=g.size)
        self.canvas.coords("track_outer", *g.outer_bbox)
        self.canvas.itemconfig("track_outer", width=g.outer_width)
        self.canvas.coords("track_inner", *g.inner_bbox)
        self.canvas.itemconfig("track_inner", width=g.inner_width)
        self._apply_center_fonts(g.clock_font, g.sub_font)
        self.lbl_clock.pack_configure(pady=(0, g.label_pady))
        self.lbl_subtitle.pack_configure(pady=(0, g.label_pady))
        self.canvas.coords(self.center_win, g.center, g.center)
        if self._transparent_bg:
            self.set_transparent_background(True, disc_outline=self._disc_outline)
        if self._last_countdown_args is not None:
            self.update_countdown(*self._last_countdown_args)
        self._fit_center_labels_to_inner_ring()
        return True

    def _apply_center_fonts(self, clock_font: Tuple[str, int, str], sub_font: Tuple[str, int, str]) -> None:
        """Apply clock and secondary font tuples to the three centered gauge labels."""
        self.lbl_clock.configure(font=clock_font)
        self.lbl_subtitle.configure(font=sub_font)
        self.lbl_inactivity.configure(font=sub_font)

    def _measure_center_label_box(self, g: GaugeGeometry) -> Tuple[int, int]:
        """Measure pixel bounding box (req_w, req_h) of centered labels at geom fonts."""
        f_clock = tkfont.Font(root=self, font=g.clock_font)
        f_sub = tkfont.Font(root=self, font=g.sub_font)
        w_pad, h_pad = (0, 0) if g.size < 200 else (6, 16)
        req_w = max(f_clock.measure(str(self.lbl_clock.cget("text") or "15:00")), f_sub.measure(str(self.lbl_subtitle.cget("text") or "MINUTES REMAINING")), f_sub.measure(str(self.lbl_inactivity.cget("text") or "USER IDLE"))) + w_pad
        req_h = int(f_clock.metrics("linespace")) + 2 * int(f_sub.metrics("linespace")) + 2 * int(g.label_pady) + h_pad
        return req_w, req_h

    def _fit_center_labels_to_inner_ring(self) -> None:
        """Reset center labels to geom fonts and down-fit inside inner ring chord if needed."""
        if self._compact:
            return
        g = self._geom
        try:
            self._apply_center_fonts(g.clock_font, g.sub_font)
            req_w, req_h = self._measure_center_label_box(g)
        except (tk.TclError, AttributeError, TypeError, ValueError):
            self._fonts_clamped = False
            return
        fitted = fit_center_font_sizes(g, req_w, req_h)
        if fitted is None:
            self._fonts_clamped = False
            return
        clock_sz, sub_sz = fitted
        self._apply_center_fonts((FONT_CLOCK[0], clock_sz, FONT_CLOCK[2]), (FONT_BADGE[0], sub_sz, FONT_BADGE[2]))
        self._fonts_clamped = True

    def _build_center_labels(self) -> None:
        """Create centered digital clock, status subtitle, and inactivity readout."""
        g = self._geom
        lbl_pad = {"padx": 0, "pady": 0, "bd": 0} if (self._compact or g.size < 200) else {}
        self.center_frame = tk.Frame(self.canvas, bg=BG_BASE)
        self.lbl_clock = tk.Label(self.center_frame, text="15:00", font=g.clock_font, fg=TEXT_PRIMARY, bg=BG_BASE, **lbl_pad)
        self.lbl_clock.pack(pady=(0, g.label_pady))
        self.lbl_subtitle = tk.Label(self.center_frame, text="MINUTES REMAINING", font=g.sub_font, fg=TEXT_MUTED, bg=BG_BASE, **lbl_pad)
        self.lbl_subtitle.pack(pady=(0, g.label_pady))
        self.lbl_inactivity = tk.Label(self.center_frame, text="USER IDLE", font=g.sub_font, fg="#94A3B8", bg=BG_BASE, **lbl_pad)
        self.lbl_inactivity.pack()
        self.center_win = self.canvas.create_window(g.center, g.center, window=self.center_frame, tags="center_win")

    def _format_inactivity_label(
        self, phase: str, idle_sec: Optional[float], idle_threshold: Optional[float],
    ) -> Tuple[str, str, bool]:
        """Format inactivity label text, color, and active-timer flag."""
        has_timer = bool(idle_sec is not None and int(idle_sec) > 0 and idle_threshold and idle_threshold > 0)
        is_active = phase in ("AWAY", "ACTIVE")
        if has_timer:
            im, isec = int(idle_sec) // 60, int(idle_sec) % 60
            tm, tsec = int(idle_threshold) // 60, int(idle_threshold) % 60
            return f"{phase}: {im:02d}:{isec:02d} / {tm:02d}:{tsec:02d}", ("#34D399" if is_active else "#C084FC"), True
        return f"USER {phase}", ("#34D399" if is_active else "#94A3B8"), False

    def _update_center_labels(
        self, remaining_sec: int, is_paused: bool,
        idle_sec: Optional[float], idle_threshold: Optional[float],
        state_name: Optional[str] = None, has_user_input: Optional[bool] = None,
    ) -> None:
        """Update center clock text, pause subtitle, and unified presence/inactivity label."""
        m, s = remaining_sec // 60, remaining_sec % 60
        self.lbl_clock.config(text=f"{m:02d}:{s:02d}")
        self.lbl_subtitle.config(text="COUNTDOWN PAUSED" if is_paused else "MINUTES REMAINING", fg=STATUS_AMBER if is_paused else TEXT_MUTED)
        phase = resolve_input_activity_state(state_name=state_name, idle_sec=idle_sec, idle_threshold=idle_threshold, has_user_input=has_user_input)
        txt, fg, has_timer = self._format_inactivity_label(phase, idle_sec, idle_threshold)
        self.lbl_inactivity.config(text=txt, fg=fg)
        if has_timer or self._fonts_clamped:
            self._fit_center_labels_to_inner_ring()

    def _resolve_outer_colors(self, remaining_sec: int, pct: float, is_paused: bool) -> Tuple[str, str]:
        return resolve_outer_colors(remaining_sec, pct, is_paused)

    def _draw_outer_ring(self, remaining_sec: int, total_sec: int, is_paused: bool) -> None:
        """Draw outer countdown halo, core arc, and rounded caps (clamped < 360)."""
        pct = max(0.0, min(1.0, remaining_sec / total_sec))
        extent = min(359.9, 360.0 * pct) if pct > 0 else 0.0
        if extent <= 0:
            return
        g = self._geom
        arc_color, halo_color = self._resolve_outer_colors(remaining_sec, pct, is_paused)
        self.canvas.create_arc(*g.outer_bbox, start=90, extent=-extent, style="arc", width=g.halo_width, outline=halo_color, tags=("halo", "halo_outer"))
        self.canvas.create_arc(*g.outer_bbox, start=90, extent=-extent, style="arc", width=g.outer_width, outline=arc_color, tags=("arc", "arc_outer"))
        for bbox in _compute_cap_ovals(g.center, g.outer_radius, g.outer_cap_r, extent):
            self.canvas.create_oval(*bbox, fill=arc_color, outline="", tags=("cap", "cap_outer"))

    def _draw_inner_ring(self, idle_sec: Optional[float], idle_threshold: Optional[float]) -> None:
        """Draw inner physical user inactivity ring and rounded end caps."""
        if idle_sec is None or not idle_threshold or idle_threshold <= 0:
            return
        idle_ratio = max(0.0, min(1.0, float(idle_sec) / float(idle_threshold)))
        inner_extent = min(359.9, 360.0 * idle_ratio) if idle_ratio > 0 else 0.0
        if inner_extent <= 0:
            return
        inner_color = resolve_inner_color(idle_ratio)
        g = self._geom
        self.canvas.create_arc(*g.inner_bbox, start=90, extent=-inner_extent, style="arc", width=g.inner_width, outline=inner_color, tags="arc_inner")
        for bbox in _compute_cap_ovals(g.center, g.inner_radius, g.inner_cap_r, inner_extent):
            self.canvas.create_oval(*bbox, fill=inner_color, outline="", tags="cap_inner")

    def update_countdown(
        self, remaining_sec: int, total_sec: int, is_paused: bool = False,
        idle_sec: Optional[float] = None, idle_threshold: Optional[float] = None,
        state_name: Optional[str] = None, has_user_input: Optional[bool] = None,
    ) -> None:
        """Update outer and inner circular progress arcs, digital clock, and glow transitions."""
        remaining_sec, total_sec = max(0, remaining_sec), max(1, total_sec)
        self._last_countdown_args = (remaining_sec, total_sec, is_paused, idle_sec, idle_threshold, state_name, has_user_input)
        self._update_center_labels(remaining_sec, is_paused, idle_sec, idle_threshold, state_name=state_name, has_user_input=has_user_input)
        for tag in self._DYNAMIC_TAGS:
            self.canvas.delete(tag)
        self._draw_outer_ring(remaining_sec, total_sec, is_paused)
        self._draw_inner_ring(idle_sec, idle_threshold)
        self.canvas.tag_raise(self.center_win)


__all__ = [
    "CircularCountdownGauge", "GaugeGeometry", "build_gauge_geometry",
    "_build_gauge_geometry", "compute_cap_ovals", "_compute_cap_ovals",
]
