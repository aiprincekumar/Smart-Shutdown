# -*- coding: utf-8 -*-
"""
gui.components.timer_only.fullscreen_view: Full-Screen Timer Only layout builder.
Centers a proportionally scaled CircularCountdownGauge with Fluent Dark controls.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, Callable, Tuple

from gui.components.circular_gauge import CircularCountdownGauge
from gui.components.timer_only.contracts import (
    TimerOnlyViewCallbacks,
    TimerOnlyViewHandle,
    apply_window_transparent_color,
    compute_fullscreen_gauge_size,
    format_transparent_toggle_label,
)
from gui.theme import (
    ACCENT_CYAN,
    BG_BASE,
    BG_HOVER,
    BG_SUBSURFACE,
    BG_SURFACE,
    BORDER_CARD,
    FONT_BADGE,
    FONT_BODY_BOLD,
    STATUS_CRIMSON,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    TRANSPARENT_KEY_COLOR,
)


def _make_top_pill(
    parent: tk.Frame,
    text: str,
    command: Callable[[], None],
    hover_bg: str,
) -> tk.Button:
    """Create a Fluent Dark top-bar control pill with hover feedback."""
    btn = tk.Button(
        parent,
        text=text,
        command=command,
        bg=BG_SUBSURFACE,
        fg=TEXT_PRIMARY,
        activebackground=hover_bg,
        activeforeground=TEXT_PRIMARY,
        highlightbackground=BORDER_CARD,
        highlightcolor=BORDER_CARD,
        highlightthickness=1,
        bd=0,
        relief="flat",
        cursor="hand2",
        font=FONT_BODY_BOLD,
        padx=14,
        pady=6,
    )
    btn.bind("<Enter>", lambda _e: btn.config(bg=hover_bg), add="+")
    btn.bind("<Leave>", lambda _e: btn.config(bg=BG_SUBSURFACE), add="+")
    return btn


def _bind_double_click_to_mini(
    widgets: Tuple[tk.Widget, ...],
    on_switch_mini: Callable[[], None],
) -> None:
    """Bind double-click on non-button fullscreen surfaces to enter Mini HUD mode."""
    for widget in widgets:
        widget.bind("<Double-Button-1>", lambda _e: on_switch_mini(), add="+")


def _apply_hint_style(hint: tk.Label, enabled: bool) -> None:
    """Style the bottom Full-Screen hint as a floating pill when transparent."""
    if enabled:
        hint.config(
            bg=BG_SURFACE,
            fg=TEXT_SECONDARY,
            highlightbackground=BORDER_CARD,
            highlightthickness=1,
            padx=12,
            pady=4,
        )
    else:
        hint.config(
            bg=BG_BASE,
            fg=TEXT_MUTED,
            highlightbackground=BG_BASE,
            highlightthickness=0,
            padx=0,
            pady=0,
        )


def _build_fullscreen_top_bar(
    container: tk.Frame,
    callbacks: TimerOnlyViewCallbacks,
    transparent: bool,
) -> Tuple[tk.Frame, tk.Button]:
    """Create top-right control bar with transparency toggle, Mini HUD switch, and Close."""
    top_bar = tk.Frame(container, bg=BG_BASE)
    top_bar.pack(fill="x", padx=20, pady=14)
    _make_top_pill(top_bar, "✕ Close (Esc)", callbacks.on_hide, STATUS_CRIMSON).pack(side="right", padx=(8, 0))
    _make_top_pill(top_bar, "▫ Mini Timer HUD", callbacks.on_switch_mode, BG_HOVER).pack(side="right")
    btn_transparent = _make_top_pill(
        top_bar,
        format_transparent_toggle_label(bool(transparent)),
        callbacks.on_toggle_transparent,
        BG_HOVER,
    )
    btn_transparent.pack(side="right", padx=(0, 8))
    return top_bar, btn_transparent


def _apply_fullscreen_transparency(widgets: Tuple[Any, ...], enabled: bool) -> None:
    """Update Full-Screen outer surfaces, gauge backing disc, hint pill, and -transparentcolor."""
    window, container, top_bar, gauge_wrap, gauge, hint, btn_transparent = widgets
    flag = bool(enabled)
    bg = TRANSPARENT_KEY_COLOR if flag else BG_BASE
    border = ACCENT_CYAN if flag else BORDER_CARD
    window.config(bg=bg, highlightbackground=bg, highlightthickness=0)
    for frame in (container, top_bar, gauge_wrap):
        frame.config(bg=bg)
    gauge.set_transparent_background(flag, disc_outline=BORDER_CARD if flag else "")
    _apply_hint_style(hint, flag)
    btn_transparent.config(
        text=format_transparent_toggle_label(flag),
        highlightbackground=border,
        highlightcolor=border,
    )
    apply_window_transparent_color(window, flag)


def build_fullscreen_view(
    window: tk.Toplevel,
    dims: Tuple[int, int],
    callbacks: TimerOnlyViewCallbacks,
    transparent: bool = False,
) -> TimerOnlyViewHandle:
    """Build Full-Screen Timer Only layout inside window and return view handles."""
    sw, sh = dims
    window.geometry(f"{sw}x{sh}+0+0")
    window.config(bg=BG_BASE, highlightbackground=BG_BASE, highlightthickness=0)

    container = tk.Frame(window, bg=BG_BASE)
    container.pack(fill="both", expand=True)
    top_bar, btn_transparent = _build_fullscreen_top_bar(container, callbacks, transparent)

    gauge_wrap = tk.Frame(container, bg=BG_BASE)
    gauge_wrap.pack(expand=True)
    gauge = CircularCountdownGauge(gauge_wrap, size=compute_fullscreen_gauge_size(sw, sh))
    gauge.pack(anchor="center")

    hint = tk.Label(
        container,
        text="TIMER ONLY  •  ESC TO HIDE  •  DOUBLE-CLICK: MINI",
        font=FONT_BADGE,
        fg=TEXT_MUTED,
        bg=BG_BASE,
    )
    hint.pack(side="bottom", pady=16)

    surfaces = (
        container, gauge_wrap, gauge, gauge.canvas, gauge.center_frame,
        gauge.lbl_clock, gauge.lbl_subtitle, gauge.lbl_inactivity, hint,
    )
    _bind_double_click_to_mini(surfaces, callbacks.on_switch_mode)

    widgets = (window, container, top_bar, gauge_wrap, gauge, hint, btn_transparent)
    apply_transparency = lambda enabled: _apply_fullscreen_transparency(widgets, enabled)
    apply_transparency(bool(transparent))
    return TimerOnlyViewHandle(
        container=container,
        gauge=gauge,
        apply_transparency=apply_transparency,
        btn_transparent=btn_transparent,
    )


__all__ = ["build_fullscreen_view"]
