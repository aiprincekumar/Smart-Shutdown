# -*- coding: utf-8 -*-
"""
gui.components.slim_scrollbar: Ultra-slim 5px custom Tkinter Canvas scrollbar and
scrollable viewport with auto-hide, hover/drag accents, and local MouseWheel.
Department 05 Frontend & Desktop Engineering Compliant (Rule 28 < 185 lines).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, Callable, Optional, Tuple

from gui.components.scrollbar_math import (
    compute_drag_fraction,
    compute_jump_fraction,
    compute_thumb_geometry,
    compute_wheel_step,
)
from gui.theme import ACCENT_CYAN, BG_BASE

_THUMB_REST, _THUMB_HOVER, _THUMB_DRAG, _MIN_THUMB_PX = "#2A364B", "#475B7A", ACCENT_CYAN, 24


class SlimCanvasScrollbar(tk.Canvas):
    """Ultra-slim (4-6px) custom Canvas vertical scrollbar with rounded pill thumb."""

    def __init__(self, parent: tk.Widget, command: Optional[Callable[..., None]] = None, width: int = 5, bg: str = BG_BASE) -> None:
        track_w = max(4, min(6, int(width)))
        super().__init__(parent, width=track_w, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self._command, self._range = command, (0.0, 1.0)
        self._hover, self._dragging = False, False
        self._drag_y, self._drag_first = 0, 0.0
        self._thumb_box: Tuple[float, float] = (0.0, 0.0)
        self.bind("<Enter>", lambda _e: self._set_hover(True), add="+")
        self.bind("<Leave>", lambda _e: self._set_hover(False), add="+")
        self.bind("<ButtonPress-1>", self._on_press, add="+")
        self.bind("<B1-Motion>", self._on_drag, add="+")
        self.bind("<ButtonRelease-1>", self._on_release, add="+")
        self.bind("<Configure>", lambda _e: self._redraw(), add="+")

    def set(self, first: Any, last: Any) -> None:
        """Receive normalized (first, last) fraction bounds from yscrollcommand."""
        f0 = max(0.0, min(1.0, float(first)))
        self._range = (f0, max(f0, min(1.0, float(last))))
        self._redraw()

    def _set_hover(self, hovering: bool) -> None:
        self._hover = hovering
        self._redraw()

    def _thumb_color(self) -> str:
        if self._dragging:
            return _THUMB_DRAG
        return _THUMB_HOVER if self._hover else _THUMB_REST

    def _redraw(self) -> None:
        """Render rounded pill thumb centered on track; auto-hide when content fits."""
        self.delete("all")
        first, last = self._range
        geom = compute_thumb_geometry(self.winfo_height(), first, last, _MIN_THUMB_PX)
        if geom is None:
            self._thumb_box = (0.0, 0.0)
            return
        y0, y1, _, _ = geom
        self._thumb_box = (y0, y1)
        w = max(4, self.winfo_width() if self.winfo_width() > 1 else int(self.cget("width")))
        line_w = 4 if (self._hover or self._dragging) else 3
        self.create_line(w / 2.0, y0, w / 2.0, y1, width=line_w, fill=self._thumb_color(), capstyle="round", tags=("thumb",))

    def _on_press(self, event: tk.Event) -> None:
        """Anchor thumb drag on thumb click, or jump-center viewport on track click."""
        first, last = self._range
        span = last - first
        if span >= 0.999 or not self._command:
            return
        y0, y1 = self._thumb_box
        if not (y0 - 4.0 <= event.y <= y1 + 4.0) and (1.0 - span) > 1e-6:
            first = compute_jump_fraction(float(event.y), self.winfo_height(), first, last, _MIN_THUMB_PX)
            self._command("moveto", first)
        self._dragging, self._drag_y, self._drag_first = True, int(event.y), first
        self._redraw()

    def _on_drag(self, event: tk.Event) -> None:
        """Translate vertical mouse drag delta into proportional yview_moveto offset."""
        if not self._dragging or not self._command:
            return
        first, last = self._range
        span = last - first
        geom = compute_thumb_geometry(self.winfo_height(), first, last, _MIN_THUMB_PX)
        if geom is None or (1.0 - span) <= 1e-6:
            return
        _, _, _, travel = geom
        target = compute_drag_fraction(int(event.y) - self._drag_y, travel, self._drag_first, span)
        self._command("moveto", target)
        self._redraw()

    def _on_release(self, _event: Optional[tk.Event] = None) -> None:
        self._dragging = False
        self._redraw()


class SlimScrollableFrame(tk.Frame):
    """Vertically scrollable Canvas viewport paired with an ultra-slim 5px scrollbar."""

    def __init__(self, parent: tk.Widget, bg: str = BG_BASE, canvas_height: int = 240) -> None:
        super().__init__(parent, bg=bg, highlightthickness=0, bd=0)
        self._sync_after_id: Optional[str] = None
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0, width=280, height=canvas_height, yscrollincrement=20)
        self.scrollbar = SlimCanvasScrollbar(self, command=self.canvas.yview, width=5, bg=bg)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y", padx=(3, 0))
        self.inner_frame = tk.Frame(self.canvas, bg=bg, highlightthickness=0, padx=2, pady=2)
        self._window_id = self.canvas.create_window((0, 0), window=self.inner_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.inner_frame.bind("<Configure>", self._on_inner_configure, add="+")
        self.canvas.bind("<Configure>", self._on_canvas_configure, add="+")
        self.bind("<Destroy>", self._on_destroy, add="+")
        for target in (self.canvas, self.inner_frame, self.scrollbar):
            self.bind_mousewheel(target)

    def _sync_scroll_state(self) -> None:
        """Synchronize scrollregion, clamp scroll offset when content fits, and redraw thumb."""
        if not self.canvas.winfo_exists():
            return
        bbox = self.canvas.bbox("all")
        if bbox:
            self.canvas.configure(scrollregion=bbox)
        first, last = self.canvas.yview()
        total_h = (bbox[3] - bbox[1]) if bbox else 0
        canvas_h = self.canvas.winfo_height()
        if (first <= 0.0 and last >= 1.0) or (canvas_h > 1 and total_h <= canvas_h):
            if first > 0.0:
                self.canvas.yview_moveto(0.0)
            first, last = self.canvas.yview()
        self.scrollbar.set(first, last)

    def _schedule_sync(self) -> None:
        """Coalesce rapid configure bursts onto the next Tk idle pass."""
        if self._sync_after_id is None and self.winfo_exists():
            self._sync_after_id = self.after_idle(self._run_scheduled_sync)

    def _run_scheduled_sync(self) -> None:
        self._sync_after_id = None
        if self.winfo_exists() and self.canvas.winfo_exists():
            self._sync_scroll_state()

    def _on_destroy(self, event: Optional[tk.Event] = None) -> None:
        if event is not None and event.widget is not self:
            return
        if self._sync_after_id is not None:
            try:
                self.after_cancel(self._sync_after_id)
            except tk.TclError:
                pass
            self._sync_after_id = None

    def _on_inner_configure(self, _event: Optional[tk.Event] = None) -> None:
        self._schedule_sync()

    def _on_canvas_configure(self, event: tk.Event) -> None:
        if event.width > 1:
            self.canvas.itemconfigure(self._window_id, width=event.width)
        self._schedule_sync()

    def _on_mousewheel(self, event: tk.Event) -> Optional[str]:
        first, last = self.canvas.yview()
        if (last - first) >= 0.999:
            return None
        step = compute_wheel_step(getattr(event, "num", None), int(getattr(event, "delta", 0) or 0))
        if step == 0:
            return None
        self.canvas.yview_scroll(step, "units")
        return "break"

    def bind_mousewheel(self, widget: tk.Widget) -> None:
        """Recursively bind local MouseWheel scrolling to widget and its descendants."""
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            widget.bind(seq, self._on_mousewheel, add="+")
        for child in widget.winfo_children():
            self.bind_mousewheel(child)
