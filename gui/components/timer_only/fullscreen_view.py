# -*- coding: utf-8 -*-
"""
gui.components.timer_only.fullscreen_view: Full-Screen Timer Only layout builder.
Centers a proportionally scaled CircularCountdownGauge with Fluent Dark controls.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Callable, Tuple

from gui.components.circular_gauge import CircularCountdownGauge
from gui.components.timer_only.contracts import compute_fullscreen_gauge_size
from gui.theme import (
    BG_BASE,
    BG_HOVER,
    BG_SUBSURFACE,
    BORDER_CARD,
    FONT_BADGE,
    FONT_BODY_BOLD,
    STATUS_CRIMSON,
    TEXT_MUTED,
    TEXT_PRIMARY,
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


def build_fullscreen_view(
    window: tk.Toplevel,
    dims: Tuple[int, int],
    on_switch_mini: Callable[[], None],
    on_hide: Callable[[], None],
) -> Tuple[tk.Frame, CircularCountdownGauge]:
    """Build Full-Screen Timer Only layout inside window and return (container, gauge)."""
    sw, sh = dims
    window.geometry(f"{sw}x{sh}+0+0")
    window.config(bg=BG_BASE, highlightbackground=BG_BASE, highlightthickness=0)

    container = tk.Frame(window, bg=BG_BASE)
    container.pack(fill="both", expand=True)

    top_bar = tk.Frame(container, bg=BG_BASE)
    top_bar.pack(fill="x", padx=20, pady=14)
    _make_top_pill(top_bar, "✕ Close (Esc)", on_hide, STATUS_CRIMSON).pack(side="right", padx=(8, 0))
    _make_top_pill(top_bar, "▫ Mini Timer HUD", on_switch_mini, BG_HOVER).pack(side="right")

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

    _bind_double_click_to_mini(
        (
            container,
            gauge_wrap,
            gauge,
            gauge.canvas,
            gauge.center_frame,
            gauge.lbl_clock,
            gauge.lbl_subtitle,
            gauge.lbl_inactivity,
            hint,
        ),
        on_switch_mini,
    )
    return container, gauge


__all__ = ["build_fullscreen_view"]
