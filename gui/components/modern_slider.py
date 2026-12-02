# -*- coding: utf-8 -*-
"""
gui.components.modern_slider: Fluent Dark ModernSlider widget and value formatter.
Provides an interactive Canvas track with rounded pill trough, active cyan fill,
thumb halo, fine-step -/+ nudge buttons, keyboard navigation, focus-gated
mousewheel support, and an unmapped _SyncedScale child for tk.Scale compatibility.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from dataclasses import dataclass
import tkinter as tk
from typing import Any, Callable, Dict, Optional, Tuple, Union

from gui.theme import (
    ACCENT_CYAN, BG_HOVER, BG_SUBSURFACE, BG_SURFACE, BORDER_CARD,
    BORDER_CARD_HOVER, BORDER_FOCUS, BORDER_MUTED, FONT_BADGE, FONT_BODY_BOLD,
    SLIDER_DEFAULT_MARKER, SLIDER_DEFAULT_MARKER_DISABLED,
    SLIDER_DEFAULT_MARKER_HOVER, SLIDER_FILL_ACTIVE, SLIDER_FILL_DISABLED,
    SLIDER_THUMB_BG, SLIDER_THUMB_BORDER, SLIDER_THUMB_DISABLED,
    SLIDER_THUMB_HALO, SLIDER_THUMB_HOVER, SLIDER_TRACK_BG,
    SLIDER_TRACK_BORDER, SLIDER_TRACK_DISABLED, TEXT_MUTED, TEXT_PRIMARY,
)


def format_slider_value(val: Any, unit: str = "", is_double: bool = False) -> str:
    """Format a numeric slider value with its unit suffix consistently."""
    try:
        numeric = float(val)
    except (TypeError, ValueError):
        numeric = 0.0
    return f"{numeric:.1f}{unit}" if is_double else f"{int(round(numeric))}{unit}"


@dataclass(frozen=True)
class SliderSpec:
    """Numeric range, step, resolution, and callback specification for ModernSlider."""

    variable: tk.Variable
    from_: float
    to_: float
    unit: str = ""
    step: float = 1.0
    page_step: Optional[float] = None
    resolution: float = 1.0
    is_double: bool = False
    on_change: Optional[Callable[[float], None]] = None
    default_value: Optional[float] = None


@dataclass(frozen=True)
class SliderStyle:
    """Visual layout and initial state options for ModernSlider."""

    bg: str = BG_SURFACE
    show_range_labels: bool = True
    compact: bool = False
    state: str = "normal"


def _dispatch_state_configure(
    super_cfg: Callable[..., Any], on_state: Callable[[str], None], cnf: Any, kw: Dict[str, Any],
) -> Any:
    """Shared configure() wrapper that routes 'state' changes to on_state."""
    merged = dict(cnf) if isinstance(cnf, dict) else {}
    merged.update(kw)
    if not merged and cnf is None:
        return super_cfg()
    if "state" in merged:
        target = str(merged.pop("state"))
        res = super_cfg(**merged) if merged else None
        on_state(target)
        return res
    return super_cfg(cnf, **kw)


class _SyncedScale(tk.Scale):
    """Unmapped backing tk.Scale that mirrors state changes onto its ModernSlider."""

    def __init__(self, master: "ModernSlider", **kwargs: Any) -> None:
        self._owner = master
        self._syncing = False
        super().__init__(master, **kwargs)

    def apply_owner_state(self, state: str) -> None:
        """Update underlying tk.Scale state without re-entering owner.set_state."""
        self._syncing = True
        try:
            super().configure(state=state)
        finally:
            self._syncing = False

    def configure(self, cnf: Any = None, **kw: Any) -> Any:
        if self._syncing:
            return super().configure(cnf, **kw)
        return _dispatch_state_configure(super().configure, self._owner.set_state, cnf, kw)

    config = configure


def _resolve_slider_args(
    spec: Union[SliderSpec, tk.Variable], style: Optional[SliderStyle], kwargs: Dict[str, Any],
) -> Tuple[SliderSpec, SliderStyle]:
    """Normalize either (SliderSpec, SliderStyle) or keyword args into typed configs."""
    if isinstance(spec, SliderSpec):
        return spec, style or SliderStyle()
    if "from_" not in kwargs or "to_" not in kwargs:
        raise TypeError("ModernSlider requires SliderSpec or 'from_' and 'to_' keyword arguments")
    raw_default = kwargs.pop("default_value", None)
    resolved_spec = SliderSpec(
        variable=spec, from_=float(kwargs.pop("from_")), to_=float(kwargs.pop("to_")),
        unit=str(kwargs.pop("unit", "")), step=float(kwargs.pop("step", 1.0)),
        page_step=kwargs.pop("page_step", None), resolution=float(kwargs.pop("resolution", 1.0)),
        is_double=bool(kwargs.pop("is_double", False)), on_change=kwargs.pop("on_change", None),
        default_value=None if raw_default is None else float(raw_default),
    )
    resolved_style = style or SliderStyle(
        bg=str(kwargs.pop("bg", BG_SURFACE)),
        show_range_labels=bool(kwargs.pop("show_range_labels", True)),
        compact=bool(kwargs.pop("compact", False)),
        state=str(kwargs.pop("state", "normal")),
    )
    return resolved_spec, resolved_style


class ModernSlider(tk.Frame):
    """Fluent Dark slider with Canvas track, nudge buttons, and synced tk.Scale."""

    _PAD_X = 9.0

    def __init__(
        self,
        parent: tk.Widget,
        spec: Union[SliderSpec, tk.Variable],
        style: Optional[SliderStyle] = None,
        **kwargs: Any,
    ) -> None:
        self.spec, self._style = _resolve_slider_args(spec, style, kwargs)
        self._var = self.spec.variable
        self._state, self._hovered, self._dragging, self._focused = "normal", False, False, False
        self._marker_hovered = False
        self._marker_press_x: Optional[float] = None
        self._updating_var = False
        self._trace_id: Optional[str] = None
        super().__init__(parent, bg=self._style.bg, highlightthickness=0, bd=0, **kwargs)
        self.scale = _SyncedScale(
            self, variable=self._var, from_=self.spec.from_, to=self.spec.to_,
            resolution=self.spec.resolution, orient="horizontal", showvalue=False,
        )
        self._build_layout()
        self._bind_events()
        self._trace_id = self._var.trace_add("write", self._on_var_write)
        self.set_state(self._style.state)

    def _build_layout(self) -> None:
        bg = self._style.bg
        row_track = tk.Frame(self, bg=bg)
        row_track.pack(fill="x")
        self.btn_minus = self._make_nudge_btn(row_track, "-", -1)
        self.btn_minus.pack(side="left")
        canvas_h = 20 if self._style.compact else 24
        self.canvas = tk.Canvas(
            row_track, height=canvas_h, width=160, bg=bg,
            highlightthickness=0, bd=0, takefocus=True, cursor="hand2",
        )
        self.canvas.pack(side="left", fill="x", expand=True, padx=(6, 6))
        self.btn_plus = self._make_nudge_btn(row_track, "+", 1)
        self.btn_plus.pack(side="right")
        self.lbl_min: Optional[tk.Label] = None
        self.lbl_max: Optional[tk.Label] = None
        if self._style.show_range_labels:
            self._build_range_labels()

    def _make_nudge_btn(self, parent: tk.Widget, label: str, direction: int) -> tk.Button:
        btn = tk.Button(
            parent, text=label, width=2, font=FONT_BODY_BOLD,
            bg=BG_SUBSURFACE, fg=TEXT_PRIMARY, activebackground=BG_HOVER,
            activeforeground=ACCENT_CYAN, disabledforeground=TEXT_MUTED,
            relief="flat", bd=0, highlightthickness=1, highlightbackground=BORDER_CARD,
            highlightcolor=BORDER_FOCUS, cursor="hand2",
            command=lambda: self.nudge(direction),
        )
        btn.bind("<Enter>", lambda _e: self._style_btn_hover(btn, True), add="+")
        btn.bind("<Leave>", lambda _e: self._style_btn_hover(btn, False), add="+")
        return btn

    def _style_btn_hover(self, btn: tk.Button, hovered: bool) -> None:
        if self._state == "normal":
            btn.configure(
                bg=BG_HOVER if hovered else BG_SUBSURFACE,
                highlightbackground=BORDER_CARD_HOVER if hovered else BORDER_CARD,
            )

    def _build_range_labels(self) -> None:
        bg = self._style.bg
        row_bounds = tk.Frame(self, bg=bg)
        row_bounds.pack(fill="x", padx=(28, 28), pady=(1, 0))
        min_txt = format_slider_value(self.spec.from_, self.spec.unit, self.spec.is_double)
        max_txt = format_slider_value(self.spec.to_, self.spec.unit, self.spec.is_double)
        self.lbl_min = tk.Label(row_bounds, text=min_txt, font=FONT_BADGE, fg=TEXT_MUTED, bg=bg)
        self.lbl_min.pack(side="left", anchor="w")
        self.lbl_max = tk.Label(row_bounds, text=max_txt, font=FONT_BADGE, fg=TEXT_MUTED, bg=bg)
        self.lbl_max.pack(side="right", anchor="e")

    def _bind_events(self) -> None:
        canvas_binds = (
            ("<ButtonPress-1>", self._on_press), ("<B1-Motion>", self._on_motion),
            ("<ButtonRelease-1>", self._on_release),
            ("<Enter>", lambda _e: self._set_flag("_hovered", True)),
            ("<Leave>", self._on_leave),
            ("<Motion>", self._on_hover_motion),
            ("<FocusIn>", lambda _e: self._set_flag("_focused", True)),
            ("<FocusOut>", lambda _e: self._set_flag("_focused", False)),
            ("<Configure>", self._redraw), ("<KeyPress>", self._on_key),
        )
        for seq, cb in canvas_binds:
            self.canvas.bind(seq, cb, add="+")
        for target in (self, self.canvas, self.btn_minus, self.btn_plus):
            for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                target.bind(seq, self._on_mousewheel, add="+")
        self.bind("<Destroy>", self._on_destroy, add="+")

    def _set_flag(self, attr: str, value: bool) -> None:
        setattr(self, attr, value)
        self._redraw()

    def _on_hover_motion(self, event: tk.Event) -> None:
        hovered = self._state == "normal" and self._is_default_marker_hit(event.x, event.y)
        if hovered != self._marker_hovered:
            self._marker_hovered = hovered
            self._redraw()

    def _on_leave(self, _event: tk.Event) -> None:
        self._hovered = False
        self._marker_hovered = False
        self._redraw()

    def _canvas_size(self) -> Tuple[int, int]:
        w = self.canvas.winfo_width()
        w = w if w > 1 else max(int(self.canvas.winfo_reqwidth()), 160)
        h = self.canvas.winfo_height()
        return w, h if h > 1 else (20 if self._style.compact else 24)

    def _track_bounds(self) -> Tuple[float, float, float]:
        w, h = self._canvas_size()
        return self._PAD_X, max(self._PAD_X + 10.0, float(w) - self._PAD_X), float(h) / 2.0

    def _value_to_x(self, val: float) -> float:
        x_left, x_right, _ = self._track_bounds()
        span = self.spec.to_ - self.spec.from_
        if span <= 0:
            return x_left
        ratio = max(0.0, min(1.0, (val - self.spec.from_) / span))
        return x_left + ratio * (x_right - x_left)

    def _default_x(self) -> Optional[float]:
        if self.spec.default_value is None:
            return None
        return self._value_to_x(float(self.spec.default_value))

    def _is_default_marker_hit(self, x: float, y: float) -> bool:
        mx = self._default_x()
        if mx is None:
            return False
        _, _, cy = self._track_bounds()
        return abs(float(x) - mx) <= 7.0 and abs(float(y) - cy) <= 11.0

    def _x_to_value(self, x: float) -> float:
        x_left, x_right, _ = self._track_bounds()
        if x_right <= x_left:
            return self.spec.from_
        ratio = max(0.0, min(1.0, (float(x) - x_left) / (x_right - x_left)))
        return self.spec.from_ + ratio * (self.spec.to_ - self.spec.from_)

    def _snap_value(self, raw: float) -> Union[int, float]:
        clamped = max(self.spec.from_, min(self.spec.to_, float(raw)))
        res = self.spec.resolution if self.spec.resolution > 0 else 1.0
        snapped = self.spec.from_ + round((clamped - self.spec.from_) / res) * res
        bounded = max(self.spec.from_, min(self.spec.to_, snapped))
        return round(bounded, 4) if self.spec.is_double else int(round(bounded))

    def _safe_get_var(self) -> float:
        try:
            return float(self._var.get())
        except (tk.TclError, TypeError, ValueError):
            return float(self.spec.from_)

    def _apply_value(self, raw: float) -> None:
        snapped = self._snap_value(raw)
        self._updating_var = True
        try:
            if self._safe_get_var() != float(snapped):
                self._var.set(snapped)
        finally:
            self._updating_var = False
        self._redraw()
        if self.spec.on_change is not None:
            self.spec.on_change(float(snapped))

    def nudge(self, direction: int, use_page: bool = False) -> None:
        """Step the slider by 1 unit step (or page_step) when enabled."""
        if self._state != "normal":
            return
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
        if self._is_default_marker_hit(event.x, event.y):
            self.reset_to_default()
            self._marker_press_x = float(event.x)
            self._dragging = False
            return "break"
        self._marker_press_x = None
        self._dragging = True
        self._apply_value(self._x_to_value(event.x))
        return "break"

    def _on_motion(self, event: tk.Event) -> None:
        if self._state != "normal":
            return
        if self._marker_press_x is not None and abs(float(event.x) - self._marker_press_x) >= 4.0:
            self._marker_press_x = None
            self._dragging = True
        if self._dragging:
            self._apply_value(self._x_to_value(event.x))

    def _on_release(self, _event: tk.Event) -> None:
        self._marker_press_x = None
        if self._dragging:
            self._dragging = False
            self._redraw()

    def _on_key(self, event: tk.Event) -> Optional[str]:
        if self._state != "normal":
            return None
        actions: Dict[str, Callable[[], None]] = {
            "Left": lambda: self.nudge(-1), "Down": lambda: self.nudge(-1),
            "Right": lambda: self.nudge(1), "Up": lambda: self.nudge(1),
            "Next": lambda: self.nudge(-1, use_page=True),
            "Prior": lambda: self.nudge(1, use_page=True),
            "Home": lambda: self._apply_value(self.spec.from_),
            "End": lambda: self._apply_value(self.spec.to_),
        }
        handler = actions.get(getattr(event, "keysym", ""))
        if handler is None:
            return None
        handler()
        return "break"

    def _has_slider_focus(self) -> bool:
        try:
            focused = self.focus_get()
        except (KeyError, tk.TclError):
            return False
        return focused in (self, self.canvas, self.btn_minus, self.btn_plus)

    def _on_mousewheel(self, event: tk.Event) -> Optional[str]:
        if self._state != "normal" or not self._has_slider_focus():
            return None
        num, delta = getattr(event, "num", None), int(getattr(event, "delta", 0) or 0)
        if num == 4 or delta > 0:
            self.nudge(1)
            return "break"
        if num == 5 or delta < 0:
            self.nudge(-1)
            return "break"
        return None

    def _redraw(self, _event: Optional[tk.Event] = None) -> None:
        if not self.canvas.winfo_exists():
            return
        self.canvas.delete("all")
        w, h = self._canvas_size()
        x_left, x_right, cy = self._track_bounds()
        thumb_x = self._value_to_x(self._safe_get_var())
        enabled = self._state == "normal"
        if self._focused and enabled:
            self.canvas.create_rectangle(1, 1, w - 2, h - 2, outline=BORDER_FOCUS, width=1)
        th = 5 if self._style.compact else 6
        t_bg = SLIDER_TRACK_BG if enabled else SLIDER_TRACK_DISABLED
        t_brd = SLIDER_TRACK_BORDER if enabled else BORDER_MUTED
        f_clr = SLIDER_FILL_ACTIVE if enabled else SLIDER_FILL_DISABLED
        self.canvas.create_line(x_left, cy, x_right, cy, width=th + 2, capstyle="round", fill=t_brd)
        self.canvas.create_line(x_left, cy, x_right, cy, width=th, capstyle="round", fill=t_bg)
        if thumb_x - x_left > 1.0:
            self.canvas.create_line(x_left, cy, thumb_x, cy, width=th, capstyle="round", fill=f_clr)
        self._draw_default_marker(cy, enabled)
        self._draw_thumb(thumb_x, cy, enabled)

    def _draw_default_marker(self, cy: float, enabled: bool) -> None:
        mx = self._default_x()
        if mx is None:
            return
        dy = (5 if self._style.compact else 6) / 2.0 + 4.5
        if not enabled:
            clr = SLIDER_DEFAULT_MARKER_DISABLED
        elif self._marker_hovered:
            clr = SLIDER_DEFAULT_MARKER_HOVER
        else:
            clr = SLIDER_DEFAULT_MARKER
        self.canvas.create_line(mx, cy - dy, mx, cy + dy, width=2, capstyle="round", fill=clr, tags=("default_marker",))
        self.canvas.create_oval(mx - 2.0, cy - 2.0, mx + 2.0, cy + 2.0, fill=clr, outline="", tags=("default_marker",))

    def _draw_thumb(self, tx: float, cy: float, enabled: bool) -> None:
        if enabled and (self._hovered or self._dragging or self._focused):
            hr = 10 if self._dragging else 9
            self.canvas.create_oval(tx - hr, cy - hr, tx + hr, cy + hr, fill=SLIDER_THUMB_HALO, outline="")
        active = enabled and (self._hovered or self._dragging)
        r = 7 if active else 6
        fill = SLIDER_THUMB_BG if enabled else SLIDER_THUMB_DISABLED
        outline = (SLIDER_THUMB_HOVER if active else SLIDER_THUMB_BORDER) if enabled else SLIDER_FILL_DISABLED
        self.canvas.create_oval(tx - r, cy - r, tx + r, cy + r, fill=fill, outline=outline, width=2 if enabled else 1)

    def set_state(self, state: str) -> None:
        """Enable or disable interactive controls and synchronize the backing tk.Scale."""
        norm = "disabled" if str(state) == "disabled" else "normal"
        self._state = norm
        if norm == "disabled":
            self._dragging = False
            self._marker_hovered = False
            self._marker_press_x = None
        self.scale.apply_owner_state(norm)
        fg = TEXT_PRIMARY if norm == "normal" else TEXT_MUTED
        bg = BG_SUBSURFACE if norm == "normal" else SLIDER_TRACK_DISABLED
        brd = BORDER_CARD if norm == "normal" else BORDER_MUTED
        cur = "hand2" if norm == "normal" else "arrow"
        for btn in (self.btn_minus, self.btn_plus):
            btn.configure(state=norm, fg=fg, bg=bg, highlightbackground=brd, cursor=cur)
        self.canvas.configure(cursor=cur, takefocus=1 if norm == "normal" else 0)
        self._redraw()

    def configure(self, cnf: Any = None, **kw: Any) -> Any:
        return _dispatch_state_configure(super().configure, self.set_state, cnf, kw)

    config = configure

    def cget(self, key: str) -> Any:
        return self._state if key == "state" else super().cget(key)

    def _on_var_write(self, *_args: Any) -> None:
        if not self._updating_var:
            self._redraw()

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is self and self._trace_id is not None:
            try:
                self._var.trace_remove("write", self._trace_id)
            except tk.TclError:
                pass
            self._trace_id = None
