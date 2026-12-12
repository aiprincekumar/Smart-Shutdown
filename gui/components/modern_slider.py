# -*- coding: utf-8 -*-
"""
gui.components.modern_slider: Fluent Dark ModernSlider widget and value formatter.
Department 05 Frontend and Desktop Engineering Compliant (Rule 28 < 300 lines).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, Dict, Optional, Tuple, Union

from gui import theme as th
from gui.components import slider_geometry as sg
from gui.components.slider_geometry import SliderSpec, SliderStyle, format_slider_value

_KEY_NUDGES: Dict[str, Tuple[int, bool]] = {
    "Left": (-1, False), "Down": (-1, False), "Right": (1, False),
    "Up": (1, False), "Next": (-1, True), "Prior": (1, True),
}


class _SyncedScale(tk.Scale):
    """Unmapped backing tk.Scale that mirrors state changes onto its ModernSlider."""

    def __init__(self, master: "ModernSlider", **kwargs: Any) -> None:
        self._owner, self._syncing = master, False
        super().__init__(master, **kwargs)

    def apply_owner_state(self, state: str) -> None:
        self._syncing = True
        try:
            super().configure(state=state)
        finally:
            self._syncing = False

    def configure(self, cnf: Any = None, **kw: Any) -> Any:
        return super().configure(cnf, **kw) if self._syncing else sg.dispatch_state_configure(super().configure, self._owner.set_state, cnf, kw)

    config = configure


class ModernSlider(tk.Frame):
    """Fluent Dark slider with Canvas track, nudge buttons, and synced tk.Scale."""

    _PAD_X = 9.0

    def __init__(self, parent: tk.Widget, spec: Union[SliderSpec, tk.Variable], style: Optional[SliderStyle] = None, **kwargs: Any) -> None:
        self.spec, self._style = sg.resolve_slider_args(spec, style, kwargs)
        self._var = self.spec.variable
        self._state, self._hovered, self._dragging, self._focused = "normal", False, False, False
        self._marker_hovered, self._updating_var = False, False
        self._marker_press_x: Optional[float] = None
        self._trace_id = self._redraw_after_id = self._canvas_height_override = None
        super().__init__(parent, bg=self._style.bg, highlightthickness=0, bd=0, **kwargs)
        self.scale = _SyncedScale(self, variable=self._var, from_=self.spec.from_, to=self.spec.to_, resolution=self.spec.resolution, orient="horizontal", showvalue=False)
        self._build_layout()
        self._bind_events()
        self._trace_id = self._var.trace_add("write", self._on_var_write)
        self.set_state(self._style.state)

    def _build_layout(self) -> None:
        bg = self._style.bg
        row = tk.Frame(self, bg=bg)
        row.pack(fill="x")
        self.btn_minus = self._make_nudge_btn(row, "-", -1)
        self.btn_minus.pack(side="left")
        self.canvas = tk.Canvas(row, height=20 if self._style.compact else 24, width=160, bg=bg, highlightthickness=0, bd=0, takefocus=True, cursor="hand2")
        self.canvas.pack(side="left", fill="x", expand=True, padx=(6, 6))
        self.btn_plus = self._make_nudge_btn(row, "+", 1)
        self.btn_plus.pack(side="right")
        self.lbl_min = self.lbl_max = None
        if self._style.show_range_labels:
            bounds = tk.Frame(self, bg=bg)
            bounds.pack(fill="x", padx=(28, 28), pady=(1, 0))
            self.lbl_min = tk.Label(bounds, text=format_slider_value(self.spec.from_, self.spec.unit, self.spec.is_double), font=th.FONT_BADGE, fg=th.TEXT_MUTED, bg=bg)
            self.lbl_min.pack(side="left", anchor="w")
            self.lbl_max = tk.Label(bounds, text=format_slider_value(self.spec.to_, self.spec.unit, self.spec.is_double), font=th.FONT_BADGE, fg=th.TEXT_MUTED, bg=bg)
            self.lbl_max.pack(side="right", anchor="e")

    def _make_nudge_btn(self, parent: tk.Widget, label: str, direction: int) -> tk.Button:
        btn = tk.Button(
            parent, text=label, width=2, font=th.FONT_BODY_BOLD, bg=th.BG_SUBSURFACE, fg=th.TEXT_PRIMARY,
            activebackground=th.BG_HOVER, activeforeground=th.ACCENT_CYAN, disabledforeground=th.TEXT_MUTED,
            relief="flat", bd=0, highlightthickness=1, highlightbackground=th.BORDER_CARD,
            highlightcolor=th.BORDER_FOCUS, cursor="hand2", command=lambda: self.nudge(direction),
        )
        btn.bind("<Enter>", lambda _e: self._style_btn_hover(btn, True), add="+")
        btn.bind("<Leave>", lambda _e: self._style_btn_hover(btn, False), add="+")
        return btn

    def _style_btn_hover(self, btn: tk.Button, hovered: bool) -> None:
        if self._state == "normal":
            btn.configure(bg=th.BG_HOVER if hovered else th.BG_SUBSURFACE, highlightbackground=th.BORDER_CARD_HOVER if hovered else th.BORDER_CARD)

    def _bind_events(self) -> None:
        for seq, cb in (
            ("<ButtonPress-1>", self._on_press), ("<B1-Motion>", self._on_motion),
            ("<ButtonRelease-1>", self._on_release), ("<Enter>", lambda _e: self._set_flag("_hovered", True)),
            ("<Leave>", self._on_leave), ("<Motion>", self._on_hover_motion),
            ("<FocusIn>", lambda _e: self._set_flag("_focused", True)), ("<FocusOut>", lambda _e: self._set_flag("_focused", False)),
            ("<Configure>", self._schedule_redraw), ("<KeyPress>", self._on_key),
        ):
            self.canvas.bind(seq, cb, add="+")
        for target in (self, self.canvas, self.btn_minus, self.btn_plus):
            for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                target.bind(seq, self._on_mousewheel, add="+")
        self.bind("<Destroy>", self._on_destroy, add="+")

    def _set_flag(self, attr: str, value: bool) -> None:
        setattr(self, attr, value)
        self._redraw()

    def _on_hover_motion(self, event: tk.Event) -> None:
        hovered = self._state == "normal" and sg.is_default_marker_hit(event.x, event.y, self._default_x(), self._track_bounds()[2])
        if hovered != self._marker_hovered:
            self._marker_hovered = hovered
            self._redraw()

    def _on_leave(self, _event: tk.Event) -> None:
        self._hovered = self._marker_hovered = False
        self._redraw()

    def _canvas_size(self) -> Tuple[int, int]:
        default_h = self._canvas_height_override if self._canvas_height_override is not None else (20 if self._style.compact else 24)
        w = self.canvas.winfo_width()
        w = w if w > 1 else max(int(self.canvas.winfo_reqwidth()), 160)
        h = self._canvas_height_override if self._canvas_height_override is not None else self.canvas.winfo_height()
        return w, h if h > 1 else default_h

    def _track_bounds(self) -> Tuple[float, float, float]:
        return sg.compute_track_bounds(*self._canvas_size(), self._PAD_X)

    def _value_to_x(self, val: float) -> float:
        x_left, x_right, _ = self._track_bounds()
        return sg.value_to_x(val, self.spec.from_, self.spec.to_, x_left, x_right)

    def _default_x(self) -> Optional[float]:
        return None if self.spec.default_value is None else self._value_to_x(float(self.spec.default_value))

    def _safe_get_var(self) -> float:
        try: return float(self._var.get())
        except (tk.TclError, TypeError, ValueError): return float(self.spec.from_)

    def _apply_value(self, raw: float) -> None:
        snapped = sg.snap_slider_value(raw, self.spec.from_, self.spec.to_, self.spec.resolution, self.spec.is_double)
        self._updating_var = True
        try:
            if self._safe_get_var() != float(snapped):
                self._var.set(snapped)
        finally:
            self._updating_var = False
        self._redraw()
        if self.spec.on_change is not None:
            self.spec.on_change(float(snapped))

    def _apply_pointer_x(self, x: float) -> None:
        x_left, x_right, _ = self._track_bounds()
        self._apply_value(sg.x_to_value(x, self.spec.from_, self.spec.to_, x_left, x_right))

    def set_slider_height(self, height: int) -> None:
        """Dynamically adjust slider canvas height (clamped 18..36px) and redraw."""
        h = max(18, min(36, int(height)))
        self._canvas_height_override = h
        if self.canvas.winfo_exists():
            self.canvas.configure(height=h)
            self._redraw()

    def nudge(self, direction: int, use_page: bool = False) -> None:
        """Step the slider by 1 unit step (or page_step) when enabled."""
        if self._state == "normal":
            page = self.spec.page_step if self.spec.page_step is not None else self.spec.step * 5.0
            self._apply_value(self._safe_get_var() + direction * (page if use_page else self.spec.step))

    def reset_to_default(self) -> bool:
        """Reset slider value to spec.default_value when enabled and configured."""
        if self._state != "normal" or self.spec.default_value is None:
            return False
        self._apply_value(self.spec.default_value)
        return True

    def _on_press(self, event: tk.Event) -> Optional[str]:
        if self._state != "normal":
            return None
        self.canvas.focus_set()
        if sg.is_default_marker_hit(event.x, event.y, self._default_x(), self._track_bounds()[2]):
            self.reset_to_default()
            self._marker_press_x, self._dragging = float(event.x), False
            return "break"
        self._marker_press_x, self._dragging = None, True
        self._apply_pointer_x(event.x)
        return "break"

    def _on_motion(self, event: tk.Event) -> None:
        if self._state != "normal":
            return
        if self._marker_press_x is not None and abs(float(event.x) - self._marker_press_x) >= 4.0:
            self._marker_press_x, self._dragging = None, True
        if self._dragging:
            self._apply_pointer_x(event.x)

    def _on_release(self, _event: tk.Event) -> None:
        self._marker_press_x = None
        if self._dragging:
            self._dragging = False
            self._redraw()

    def _on_key(self, event: tk.Event) -> Optional[str]:
        if self._state != "normal":
            return None
        sym = getattr(event, "keysym", "")
        if sym in _KEY_NUDGES:
            self.nudge(*_KEY_NUDGES[sym])
            return "break"
        if sym in ("Home", "End"):
            self._apply_value(self.spec.from_ if sym == "Home" else self.spec.to_)
            return "break"
        return None

    def _on_mousewheel(self, event: tk.Event) -> Optional[str]:
        try:
            focused = self.focus_get()
        except (KeyError, tk.TclError):
            focused = None
        if self._state != "normal" or focused not in (self, self.canvas, self.btn_minus, self.btn_plus):
            return None
        num, delta = getattr(event, "num", None), int(getattr(event, "delta", 0) or 0)
        step = 1 if (num == 4 or delta > 0) else (-1 if (num == 5 or delta < 0) else 0)
        if step:
            self.nudge(step)
            return "break"
        return None

    def _schedule_redraw(self, _event: Optional[tk.Event] = None) -> None:
        if self._redraw_after_id is None and self.canvas.winfo_exists():
            self._redraw_after_id = self.after_idle(self._redraw)

    def _redraw(self, _event: Optional[tk.Event] = None) -> None:
        self._redraw_after_id = None
        if not self.canvas.winfo_exists():
            return
        self.canvas.delete("all")
        w, h = self._canvas_size()
        x_left, x_right, cy = self._track_bounds()
        thumb_x, enabled = self._value_to_x(self._safe_get_var()), self._state == "normal"
        if self._focused and enabled:
            self.canvas.create_rectangle(1, 1, w - 2, h - 2, outline=th.BORDER_FOCUS, width=1)
        thk, t_brd, t_bg, f_clr = sg.resolve_track_style(enabled, self._style.compact, h)
        self.canvas.create_line(x_left, cy, x_right, cy, width=thk + 2, capstyle="round", fill=t_brd)
        self.canvas.create_line(x_left, cy, x_right, cy, width=thk, capstyle="round", fill=t_bg)
        if thumb_x - x_left > 1.0:
            self.canvas.create_line(x_left, cy, thumb_x, cy, width=thk, capstyle="round", fill=f_clr)
        mx = self._default_x()
        if mx is not None:
            dy, clr = thk / 2.0 + 4.5, sg.resolve_marker_color(enabled, self._marker_hovered)
            self.canvas.create_line(mx, cy - dy, mx, cy + dy, width=2, capstyle="round", fill=clr, tags=("default_marker",))
            self.canvas.create_oval(mx - 2.0, cy - 2.0, mx + 2.0, cy + 2.0, fill=clr, outline="", tags=("default_marker",))
        fill, outline, r, bw = sg.resolve_thumb_palette(enabled, self._hovered, self._dragging, height=h)
        if enabled and (self._hovered or self._dragging or self._focused):
            self.canvas.create_oval(thumb_x - r - 3, cy - r - 3, thumb_x + r + 3, cy + r + 3, fill=th.SLIDER_THUMB_HALO, outline="")
        self.canvas.create_oval(thumb_x - r, cy - r, thumb_x + r, cy + r, fill=fill, outline=outline, width=bw)

    def set_state(self, state: str) -> None:
        """Enable or disable interactive controls and synchronize the backing tk.Scale."""
        norm = "disabled" if str(state) == "disabled" else "normal"
        self._state = norm
        if norm == "disabled":
            self._dragging = self._marker_hovered = False
            self._marker_press_x = None
        self.scale.apply_owner_state(norm)
        fg, bg, brd, cur = sg.resolve_button_state_palette(norm)
        for btn in (self.btn_minus, self.btn_plus):
            btn.configure(state=norm, fg=fg, bg=bg, highlightbackground=brd, cursor=cur)
        self.canvas.configure(cursor=cur, takefocus=1 if norm == "normal" else 0)
        self._redraw()

    def configure(self, cnf: Any = None, **kw: Any) -> Any:
        return sg.dispatch_state_configure(super().configure, self.set_state, cnf, kw)

    config = configure

    def cget(self, key: str) -> Any:
        return self._state if key == "state" else super().cget(key)

    def _on_var_write(self, *_args: Any) -> None:
        if not self._updating_var:
            self._redraw()

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is not self:
            return
        for fn, arg in ((self.after_cancel, self._redraw_after_id), (lambda tid: self._var.trace_remove("write", tid), self._trace_id)):
            if arg is not None:
                try: fn(arg)
                except tk.TclError: pass
        self._redraw_after_id = self._trace_id = None


__all__ = ["ModernSlider", "SliderSpec", "SliderStyle", "format_slider_value"]
