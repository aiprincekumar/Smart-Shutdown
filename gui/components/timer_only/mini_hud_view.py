# -*- coding: utf-8 -*-
"""
gui.components.timer_only.mini_hud_view: Ultra-compact frameless Mini Timer HUD Only builder.
Renders a compact CircularCountdownGauge with cyan 1px border, tooltip, and root-clamped drag.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Callable, Dict, Tuple

from gui.components.circular_gauge import CircularCountdownGauge
from gui.components.status_formatter import TelemetryTooltip
from gui.components.timer_only.contracts import (
    MINI_BORDER_COLOR,
    MINI_GAUGE_SIZE,
    MINI_HUD_SIZE,
    clamp_mini_position,
    compute_mini_origin,
)
from gui.theme import BG_BASE

_MINI_TOOLTIP = "Drag to move • Double-click: Full-Screen • Right-click / Esc: Hide"


def _bind_mini_widget(
    widget: tk.Widget,
    on_press: Callable[[tk.Event], None],
    on_drag: Callable[[tk.Event], None],
    handlers: Tuple[Callable[[], None], Callable[[], None]],
) -> None:
    """Bind drag, double-click fullscreen, and right-click hide onto a Mini HUD descendant."""
    on_switch_fullscreen, on_hide = handlers
    widget.bind("<ButtonPress-1>", on_press, add="+")
    widget.bind("<B1-Motion>", on_drag, add="+")
    widget.bind("<Double-Button-1>", lambda _e: on_switch_fullscreen(), add="+")
    widget.bind("<Button-3>", lambda _e: on_hide(), add="+")


def _make_drag_callbacks(
    window: tk.Toplevel,
    dims: Tuple[int, int],
    origin: Tuple[int, int],
) -> Tuple[Callable[[tk.Event], None], Callable[[tk.Event], None]]:
    """Create root-coordinate drag press and clamped motion handlers."""
    sw, sh = dims
    drag_state: Dict[str, int] = {
        "start_x_root": 0,
        "start_y_root": 0,
        "win_x": origin[0],
        "win_y": origin[1],
    }

    def _on_press(event: tk.Event) -> None:
        drag_state["start_x_root"] = int(event.x_root)
        drag_state["start_y_root"] = int(event.y_root)
        drag_state["win_x"] = window.winfo_x()
        drag_state["win_y"] = window.winfo_y()

    def _on_drag(event: tk.Event) -> None:
        dx = int(event.x_root) - drag_state["start_x_root"]
        dy = int(event.y_root) - drag_state["start_y_root"]
        nx, ny = clamp_mini_position(drag_state["win_x"] + dx, drag_state["win_y"] + dy, sw, sh)
        window.geometry(f"+{nx}+{ny}")

    return _on_press, _on_drag


def build_mini_hud_view(
    window: tk.Toplevel,
    dims: Tuple[int, int],
    on_switch_fullscreen: Callable[[], None],
    on_hide: Callable[[], None],
) -> Tuple[tk.Frame, CircularCountdownGauge]:
    """Build frameless topmost Mini Timer HUD Only layout and return (container, gauge)."""
    sw, sh = dims
    x, y = compute_mini_origin(sw, sh)
    window.geometry(f"{MINI_HUD_SIZE}x{MINI_HUD_SIZE}+{x}+{y}")
    window.config(bg=BG_BASE, highlightbackground=MINI_BORDER_COLOR, highlightthickness=1)

    container = tk.Frame(window, bg=BG_BASE, cursor="fleur")
    container.pack(fill="both", expand=True)

    gauge = CircularCountdownGauge(container, size=MINI_GAUGE_SIZE, compact=True)
    gauge.pack(expand=True)
    TelemetryTooltip(gauge.canvas, lambda: _MINI_TOOLTIP)

    on_press, on_drag = _make_drag_callbacks(window, dims, (x, y))
    handlers = (on_switch_fullscreen, on_hide)
    for descendant in (
        container,
        gauge,
        gauge.canvas,
        gauge.center_frame,
        gauge.lbl_clock,
        gauge.lbl_subtitle,
        gauge.lbl_inactivity,
    ):
        _bind_mini_widget(descendant, on_press, on_drag, handlers)

    return container, gauge


__all__ = ["build_mini_hud_view"]
