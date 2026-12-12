# -*- coding: utf-8 -*-
"""
gui.components.sparklines: Real-time waveform canvas sparkline renderer.
Buffers rolling telemetry points and renders anti-aliased waveform line graphs with soft area fill.
Department 05 Frontend & Desktop Engineering Compliant (Rule 28 < 200 lines).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from collections import deque
import tkinter as tk
from typing import List, Optional

from gui.theme import BG_SUBSURFACE, STATUS_EMERALD


class CanvasSparkline(tk.Canvas):
    """
    Waveform canvas sparkline component.
    Maintains circular buffers (default 30 points) and renders smooth
    anti-aliased lines and translucent area fills. Supports single & dual trace.
    """

    def __init__(
        self,
        parent: tk.Widget,
        width: int = 180,
        height: int = 36,
        bg: str = BG_SUBSURFACE,
        line_color: str = STATUS_EMERALD,
        fill_color: Optional[str] = None,
        line_color2: str = "#6366F1",
        fill_color2: Optional[str] = None,
        maxlen: int = 30,
        **kwargs,
    ):
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=bg,
            highlightthickness=0,
            bd=0,
            **kwargs,
        )
        self.canvas_width = width
        self.canvas_height = height
        self.line_color = line_color
        self.fill_color = fill_color
        self.line_color2 = line_color2
        self.fill_color2 = fill_color2
        self.maxlen = maxlen
        self.is_dual = False
        self.last_max_val = 100.0
        self._resize_after_id: Optional[str] = None

        self.buffer: deque = deque([0.0] * maxlen, maxlen=maxlen)
        self.buffer2: deque = deque([0.0] * maxlen, maxlen=maxlen)

        self.bind("<Configure>", self._on_configure, add="+")
        self.bind("<Destroy>", self._on_destroy, add="+")

    def _on_configure(self, event=None) -> None:
        """Coalesce canvas resize events to redraw sparklines smoothly."""
        if event and event.width > 10 and event.height > 10:
            self.canvas_width = event.width
            self.canvas_height = event.height
            self._schedule_redraw()

    def _schedule_redraw(self) -> None:
        if self._resize_after_id is None and self.winfo_exists():
            self._resize_after_id = self.after_idle(self._flush_redraw)

    def _flush_redraw(self) -> None:
        self._resize_after_id = None
        if self.winfo_exists():
            self._redraw()

    def _on_destroy(self, event=None) -> None:
        if event is not None and event.widget is not self:
            return
        if self._resize_after_id is not None:
            try:
                self.after_cancel(self._resize_after_id)
            except tk.TclError:
                pass
            self._resize_after_id = None

    def set_height(self, height: int) -> None:
        """Dynamically adjust sparkline height (clamped 22..64px) and redraw."""
        target = max(22, min(64, int(height)))
        if target != self.canvas_height:
            self.canvas_height = target
            self.configure(height=target)
            self._redraw()

    def push_value(self, val: float, max_val: float = 100.0) -> None:
        """Push a single metric value, update buffer, and render curve."""
        self.is_dual = False
        self.last_max_val = max(1.0, float(max_val))
        self.buffer.append(max(0.0, float(val)))
        self._redraw()

    def push_dual_values(self, val1: float, val2: float, max_val: float = 100.0) -> None:
        """Push dual values (e.g. download and upload) for dual-trace rendering."""
        self.is_dual = True
        self.last_max_val = max(1.0, float(max_val))
        self.buffer.append(max(0.0, float(val1)))
        self.buffer2.append(max(0.0, float(val2)))
        self._redraw()

    def set_colors(self, line_color: str, fill_color: Optional[str] = None, redraw: bool = False) -> None:
        """Update primary stroke and fill colors, optionally redrawing without pushing data."""
        if self.line_color == line_color and self.fill_color == fill_color:
            return
        self.line_color = line_color
        self.fill_color = fill_color
        if redraw:
            self._redraw()

    def set_trace2_colors(self, line_color2: str, fill_color2: Optional[str] = None, redraw: bool = False) -> None:
        """Update secondary stroke and fill colors, optionally redrawing without pushing data."""
        if self.line_color2 == line_color2 and self.fill_color2 == fill_color2:
            return
        self.line_color2 = line_color2
        self.fill_color2 = fill_color2
        if redraw:
            self._redraw()

    def clear(self) -> None:
        """Reset buffers and clear canvas."""
        self.buffer = deque([0.0] * self.maxlen, maxlen=self.maxlen)
        self.buffer2 = deque([0.0] * self.maxlen, maxlen=self.maxlen)
        self.delete("all")

    def _calculate_points(self, buf: deque, max_val: float) -> List[float]:
        """Normalize buffer values and compute canvas coordinate points."""
        w = max(self.canvas_width, self.winfo_width())
        h = max(self.canvas_height, self.winfo_height())
        pad_x, pad_y = 2, 3
        usable_w = max(10, w - 2 * pad_x)
        usable_h = max(10, h - 2 * pad_y)

        n = len(buf)
        if n < 2:
            return []

        points = []
        for i, v in enumerate(buf):
            norm = min(1.0, max(0.0, float(v) / max_val))
            x = pad_x + (i / (n - 1)) * usable_w
            y = (h - pad_y) - norm * usable_h
            points.extend([x, y])
        return points

    def _draw_fill(self, pts: List[float], fill_color: Optional[str], h: int) -> None:
        """Draw translucent polygon area fill beneath a sparkline coordinate list."""
        if len(pts) >= 4 and fill_color:
            self.create_polygon([pts[0], h, *pts, pts[-2], h], fill=fill_color, outline="", smooth=True)

    def _redraw(self) -> None:
        """Redraw area fills before stroke lines so Trace 1 fill never occludes Trace 2."""
        if not self.winfo_exists():
            return
        self.delete("all")
        h = max(self.canvas_height, self.winfo_height())
        pts2 = self._calculate_points(self.buffer2, self.last_max_val) if self.is_dual else []
        pts = self._calculate_points(self.buffer, self.last_max_val)
        if self.is_dual:
            self._draw_fill(pts2, self.fill_color2, h)
        self._draw_fill(pts, self.fill_color, h)
        if self.is_dual and len(pts2) >= 4:
            self.create_line(pts2, fill=self.line_color2, width=2, smooth=True)
        if len(pts) >= 4:
            self.create_line(pts, fill=self.line_color, width=2, smooth=True)
