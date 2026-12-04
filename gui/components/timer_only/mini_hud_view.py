# -*- coding: utf-8 -*-
"""
gui.components.timer_only.mini_hud_view: Ultra-compact frameless Mini Timer HUD Only builder.
Renders a compact CircularCountdownGauge with cyan 1px border, tooltip, and root-clamped drag.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, Callable, Dict, Tuple

from gui.components.circular_gauge import CircularCountdownGauge
from gui.components.status_formatter import TelemetryTooltip
from gui.components.timer_only.contracts import (
    MINI_BORDER_COLOR,
    MINI_GAUGE_SIZE,
    MINI_HUD_SIZE,
    TimerOnlyViewCallbacks,
    TimerOnlyViewHandle,
    apply_window_transparent_color,
    clamp_mini_position,
    compute_mini_origin,
)
from gui.theme import (
    ACCENT_CYAN,
    BG_BASE,
    BG_HOVER,
    BG_SURFACE,
    TEXT_PRIMARY,
    TRANSPARENT_KEY_COLOR,
)

try:
    from core.app_closer import is_running_under_test
except Exception:  # pragma: no cover
    def is_running_under_test() -> bool:
        return False

_MINI_TOOLTIP = "Drag to move • Double-click: Full-Screen • Right-click: Menu • Esc: Hide"


def _build_mini_context_menu(
    window: tk.Toplevel,
    callbacks: TimerOnlyViewCallbacks,
    transparent_var: tk.BooleanVar,
) -> tk.Menu:
    """Create Fluent Dark right-click context menu for Mini Timer HUD Only."""
    menu = tk.Menu(
        window,
        tearoff=0,
        bg=BG_SURFACE,
        fg=TEXT_PRIMARY,
        activebackground=BG_HOVER,
        activeforeground=ACCENT_CYAN,
        selectcolor=ACCENT_CYAN,
        bd=1,
        relief="flat",
    )
    menu.add_checkbutton(
        label="Transparent Background",
        variable=transparent_var,
        command=callbacks.on_toggle_transparent,
    )
    menu.add_separator()
    menu.add_command(label="Full-Screen Timer", command=callbacks.on_switch_mode)
    menu.add_command(label="Hide Mini Timer HUD", command=callbacks.on_hide)
    return menu


def _popup_mini_menu(window: tk.Toplevel, menu: tk.Menu, event: tk.Event) -> None:
    """Open Mini HUD context menu at pointer, avoiding blocking modal loops in tests."""
    rx = int(getattr(event, "x_root", 0))
    ry = int(getattr(event, "y_root", 0))
    window._last_context_menu_pos = (rx, ry)
    if is_running_under_test():
        menu.update_idletasks()
        return
    try:
        menu.tk_popup(rx, ry)
    finally:
        menu.grab_release()


def _bind_mini_widget(
    widget: tk.Widget,
    on_press: Callable[[tk.Event], None],
    on_drag: Callable[[tk.Event], None],
    handlers: Tuple[Callable[[], None], Callable[[tk.Event], None]],
) -> None:
    """Bind drag, double-click fullscreen, and right-click menu onto a Mini HUD descendant."""
    on_switch_fullscreen, on_popup = handlers
    widget.bind("<ButtonPress-1>", on_press, add="+")
    widget.bind("<B1-Motion>", on_drag, add="+")
    widget.bind("<Double-Button-1>", lambda _e: on_switch_fullscreen(), add="+")
    widget.bind("<Button-3>", on_popup, add="+")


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


def _apply_mini_transparency(
    widgets: Tuple[Any, ...],
    transparent_var: tk.BooleanVar,
    enabled: bool,
) -> None:
    """Toggle Mini HUD chroma-key backdrop and circular rim without moving window geometry."""
    window, container, gauge = widgets
    flag = bool(enabled)
    if flag:
        window.config(bg=TRANSPARENT_KEY_COLOR, highlightbackground=TRANSPARENT_KEY_COLOR, highlightthickness=0)
        container.config(bg=TRANSPARENT_KEY_COLOR)
        gauge.set_transparent_background(True, disc_outline=MINI_BORDER_COLOR)
    else:
        window.config(bg=BG_BASE, highlightbackground=MINI_BORDER_COLOR, highlightthickness=1)
        container.config(bg=BG_BASE)
        gauge.set_transparent_background(False)
    transparent_var.set(flag)
    apply_window_transparent_color(window, flag)


def build_mini_hud_view(
    window: tk.Toplevel,
    dims: Tuple[int, int],
    callbacks: TimerOnlyViewCallbacks,
    transparent: bool = False,
) -> TimerOnlyViewHandle:
    """Build frameless topmost Mini Timer HUD Only layout and return view handles."""
    sw, sh = dims
    x, y = compute_mini_origin(sw, sh)
    window.geometry(f"{MINI_HUD_SIZE}x{MINI_HUD_SIZE}+{x}+{y}")
    window.config(bg=BG_BASE, highlightbackground=MINI_BORDER_COLOR, highlightthickness=1)

    container = tk.Frame(window, bg=BG_BASE, cursor="fleur")
    container.pack(fill="both", expand=True)

    gauge = CircularCountdownGauge(container, size=MINI_GAUGE_SIZE, compact=True)
    gauge.pack(expand=True)
    TelemetryTooltip(gauge.canvas, lambda: _MINI_TOOLTIP)

    transparent_var = tk.BooleanVar(master=window, value=bool(transparent))
    menu = _build_mini_context_menu(window, callbacks, transparent_var)

    on_press, on_drag = _make_drag_callbacks(window, dims, (x, y))
    handlers = (callbacks.on_switch_mode, lambda e: _popup_mini_menu(window, menu, e))
    descendants = (
        container, gauge, gauge.canvas, gauge.center_frame,
        gauge.lbl_clock, gauge.lbl_subtitle, gauge.lbl_inactivity,
    )
    for descendant in descendants:
        _bind_mini_widget(descendant, on_press, on_drag, handlers)

    widgets = (window, container, gauge)
    apply_transparency = lambda enabled: _apply_mini_transparency(widgets, transparent_var, enabled)
    apply_transparency(bool(transparent))
    return TimerOnlyViewHandle(
        container=container,
        gauge=gauge,
        apply_transparency=apply_transparency,
        context_menu=menu,
    )


__all__ = ["build_mini_hud_view"]
