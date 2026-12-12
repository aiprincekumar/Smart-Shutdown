# -*- coding: utf-8 -*-
"""
gui.components.pill_button: Fluent Dark rounded pill button with Pillow anti-aliased rendering.
Subclasses tk.Button to preserve 100% backward compatibility and Tkinter button semantics.
Department 05 Frontend & Desktop Engineering Compliant (Rule 28 < 240 lines).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
import tkinter.font as tkfont
from typing import Any, Callable, Optional, Tuple
from PIL import ImageTk

from gui.components.pill_renderer import PillStyle, _PillStyle, render_pill_photo
from gui.theme import BG_BASE, BG_HOVER, BG_SUBSURFACE, BORDER_MUTED, FONT_BODY_BOLD, TEXT_PRIMARY


class PillButton(tk.Button):
    """Fluent Dark rounded pill button with 3x LANCZOS surfaces and 55ms coalesced resize."""

    def __init__(
        self, parent: tk.Widget, text: str = "", command: Optional[Callable[[], None]] = None,
        font: Any = FONT_BODY_BOLD, normal_bg: str = BG_SUBSURFACE, hover_bg: str = BG_HOVER,
        pressed_bg: str = "#1A1F29", border_color: str = BORDER_MUTED, hover_border: Optional[str] = None,
        pressed_border: Optional[str] = None, fg: str = TEXT_PRIMARY, parent_bg: str = BG_BASE,
        corner_radius: int = 10, width: int = 120, height: int = 42, **kwargs: Any,
    ):
        self._init_button_state(
            normal_bg, hover_bg, pressed_bg, border_color, hover_border,
            pressed_border, parent_bg, corner_radius, width, height
        )
        cursor = kwargs.pop("cursor", "hand2")
        for k in ("highlightthickness", "relief", "bd", "compound", "padx", "pady"):
            kwargs.pop(k, None)
        super().__init__(
            parent, text=text, command=command, font=font, fg=fg, bg=parent_bg,
            activebackground=parent_bg, activeforeground=fg, relief="flat", bd=0,
            highlightthickness=0, padx=0, pady=0, compound="center", cursor=cursor, **kwargs
        )
        self._curr_w = max(self._base_w, self.get_min_required_width())
        self._render_pills(self._curr_w, self._curr_h)
        self._apply_photo(self._normal_photo)
        self._bind_pill_events()

    def _init_button_state(
        self, normal_bg: str, hover_bg: str, pressed_bg: str, border_color: str,
        hover_border: Optional[str], pressed_border: Optional[str], parent_bg: str,
        corner_radius: int, width: int, height: int
    ) -> None:
        """Initialize color properties, dimensions, and resize debounce state."""
        self.normal_bg, self._hover_bg, self.pressed_bg = normal_bg, hover_bg, pressed_bg
        self.border_color = border_color
        self.hover_border = hover_border or border_color
        self.pressed_border = pressed_border or border_color
        self.parent_bg, self.corner_radius = parent_bg, corner_radius
        self._base_w, self._target_h = max(20, int(width)), max(20, int(height))
        self._curr_w, self._curr_h = self._base_w, self._target_h
        self._is_pressed, self._is_hovered = False, False
        self._resize_after_id: Optional[str] = None
        self._pending_resize: Optional[Tuple[int, int]] = None
        self._normal_photo: Optional[ImageTk.PhotoImage] = None
        self._hover_photo: Optional[ImageTk.PhotoImage] = None
        self._pressed_photo: Optional[ImageTk.PhotoImage] = None
        self._current_photo: Optional[ImageTk.PhotoImage] = None
        self._render_sig: Optional[Tuple[Any, ...]] = None

    def _bind_pill_events(self) -> None:
        """Bind interactive mouse, resize, and destroy event listeners."""
        for seq, handler in (
            ("<Enter>", self._on_enter), ("<Leave>", self._on_leave),
            ("<Button-1>", self._on_press), ("<ButtonRelease-1>", self._on_release),
            ("<Configure>", self._on_configure), ("<Destroy>", self._on_destroy),
        ):
            self.bind(seq, handler, add="+")

    def _cancel_pending_resize(self) -> None:
        """Cancel any scheduled coalesced resize callback safely."""
        if self._resize_after_id is not None:
            try:
                self.after_cancel(self._resize_after_id)
            except tk.TclError:
                pass
            self._resize_after_id = None
        self._pending_resize = None

    def _on_destroy(self, event: Optional[tk.Event] = None) -> None:
        """Cancel pending resize timers and release PhotoImage references on destruction."""
        if event is not None and event.widget is not self:
            return
        self._cancel_pending_resize()
        self._normal_photo = self._hover_photo = self._pressed_photo = self._current_photo = None
        self._render_sig = None

    @property
    def default_bg(self) -> str:
        return self.normal_bg

    @default_bg.setter
    def default_bg(self, val: str) -> None:
        self.normal_bg = val

    @property
    def hover_bg(self) -> str:
        return self._hover_bg

    @hover_bg.setter
    def hover_bg(self, val: str) -> None:
        self._hover_bg = val

    def _ensure_hover_photo(self) -> Optional[ImageTk.PhotoImage]:
        """Lazily render hover state PhotoImage on demand."""
        if self._hover_photo is None:
            self._hover_photo = render_pill_photo(
                self, (self._curr_w, self._curr_h), self.parent_bg, self.corner_radius,
                _PillStyle(self._hover_bg, self.hover_border, is_hover=True),
            )
        return self._hover_photo

    def _ensure_pressed_photo(self) -> Optional[ImageTk.PhotoImage]:
        """Lazily render pressed state PhotoImage on demand."""
        if self._pressed_photo is None:
            self._pressed_photo = render_pill_photo(
                self, (self._curr_w, self._curr_h), self.parent_bg, self.corner_radius,
                _PillStyle(self.pressed_bg, self.pressed_border, is_pressed=True),
            )
        return self._pressed_photo

    def _current_state_photo(self) -> Optional[ImageTk.PhotoImage]:
        if self._is_pressed:
            return self._ensure_pressed_photo() or self._normal_photo
        if self._is_hovered:
            return self._ensure_hover_photo() or self._normal_photo
        return self._normal_photo

    def get_min_required_width(self, text: Optional[str] = None, font: Any = None) -> int:
        """Compute minimum pill width (px) to render text without clipping."""
        try:
            resolved_text = str(text if text is not None else (self.cget("text") or ""))
        except (tk.TclError, AttributeError):
            resolved_text = str(text or "")
        try:
            resolved_font = font if font is not None else self.cget("font")
        except (tk.TclError, AttributeError):
            resolved_font = font
        try:
            if isinstance(resolved_font, tkfont.Font):
                text_w = resolved_font.measure(resolved_text)
            else:
                text_w = tkfont.Font(root=self, font=resolved_font).measure(resolved_text)
        except (tk.TclError, AttributeError, TypeError, RuntimeError):
            text_w = len(resolved_text) * 8
        h_pad = max(4, round(self._target_h * 0.10))
        return max(20, int(text_w) + h_pad)

    def sync_minimum_width(self, target_width: Optional[int] = None) -> int:
        """Reset oversized PhotoImage widths or expand below-text widths safely."""
        self._cancel_pending_resize()
        min_w = max(self._base_w, self.get_min_required_width())
        desired_w = max(min_w, int(target_width)) if target_width is not None else min_w
        if desired_w != self._curr_w or self._curr_h != self._target_h:
            self._render_pills(desired_w, self._target_h)
            self._apply_photo(self._current_state_photo())
        return desired_w

    def set_pill_metrics(
        self, height: int, corner_radius: Optional[int] = None,
        font: Any = None, target_width: Optional[int] = None,
    ) -> None:
        """Update pill height, radius, font, and optional target_width in one pass."""
        self._target_h = max(20, int(height))
        if corner_radius is not None:
            self.corner_radius = int(corner_radius)
        if font is not None:
            super().configure(font=font)
        self._cancel_pending_resize()
        min_w = self.get_min_required_width(font=font)
        if target_width is not None:
            desired_w = max(min_w, int(target_width))
        else:
            try:
                live_w = int(self.winfo_width())
            except (tk.TclError, AttributeError, TypeError, ValueError):
                live_w = 0
            desired_w = max(min_w, live_w if live_w > 20 else self._curr_w)
        self._render_pills(desired_w, self._target_h)
        self._apply_photo(self._current_state_photo())

    def set_colors(
        self, normal_bg: Optional[str] = None, hover_bg: Optional[str] = None,
        pressed_bg: Optional[str] = None, border_color: Optional[str] = None,
        hover_border: Optional[str] = None, pressed_border: Optional[str] = None, fg: Optional[str] = None,
    ) -> None:
        """Dynamically update pill color profiles with live re-rendering."""
        if normal_bg is not None: self.normal_bg = normal_bg
        if hover_bg is not None: self._hover_bg = hover_bg
        if pressed_bg is not None: self.pressed_bg = pressed_bg
        if border_color is not None:
            self.border_color = border_color
            if hover_border is None: self.hover_border = border_color
            if pressed_border is None: self.pressed_border = border_color
        if hover_border is not None: self.hover_border = hover_border
        if pressed_border is not None: self.pressed_border = pressed_border
        if fg is not None: super().configure(fg=fg, activeforeground=fg)
        if self._curr_w > 10 and self._curr_h > 10:
            self._render_pills(self._curr_w, self._curr_h)
            self._apply_photo(self._current_state_photo())

    def configure(self, cnf=None, **kwargs: Any) -> Any:
        """Intercept configure/config calls to preserve pill styling and expand for longer text."""
        re_render = False
        text_or_font_changed = ("text" in kwargs or "font" in kwargs) or (
            isinstance(cnf, dict) and ("text" in cnf or "font" in cnf)
        )
        for attr, key in (("normal_bg", "normal_bg"), ("border_color", "border_color"), ("_hover_bg", "hover_bg")):
            if key in kwargs:
                setattr(self, attr, kwargs.pop(key))
                re_render = True
        if "bg" in kwargs and kwargs["bg"] != self.parent_bg:
            self.normal_bg, kwargs["bg"], re_render = kwargs["bg"], self.parent_bg, True
        if "highlightbackground" in kwargs:
            self.border_color = kwargs.pop("highlightbackground")
            re_render = True
        res = super().configure(cnf, **kwargs)
        if text_or_font_changed:
            min_w = self.get_min_required_width()
            if min_w > self._curr_w:
                self._curr_w = min_w
                re_render = True
        if re_render and self._curr_w > 10 and self._curr_h > 10:
            self._render_pills(self._curr_w, self._curr_h)
            self._apply_photo(self._current_state_photo())
        return res

    config = configure

    def _render_pills(self, w: int, h: int) -> None:
        """Render normal surface with signature memoization and lazy hover/pressed states."""
        nw, nh = max(20, int(w)), max(20, int(h))
        sig = (
            nw, nh, self.parent_bg, self.corner_radius, self.normal_bg, self._hover_bg,
            self.pressed_bg, self.border_color, self.hover_border, self.pressed_border,
        )
        if sig == self._render_sig and self._normal_photo is not None:
            self._curr_w, self._curr_h = nw, nh
            if self._is_hovered: self._ensure_hover_photo()
            if self._is_pressed: self._ensure_pressed_photo()
            return
        self._curr_w, self._curr_h, self._render_sig = nw, nh, sig
        self._normal_photo = render_pill_photo(
            self, (nw, nh), self.parent_bg, self.corner_radius, _PillStyle(self.normal_bg, self.border_color),
        )
        self._hover_photo = self._pressed_photo = None
        if self._is_hovered: self._ensure_hover_photo()
        if self._is_pressed: self._ensure_pressed_photo()

    def _apply_photo(self, photo: Optional[ImageTk.PhotoImage]) -> None:
        """Apply PhotoImage to button and retain python reference to prevent GC."""
        if photo is not None and photo is not self._current_photo and self.winfo_exists():
            try:
                super().configure(image=photo)
                self._current_photo = photo
            except tk.TclError:
                pass

    def _on_enter(self, _event: Optional[tk.Event] = None) -> None:
        self._is_hovered = True
        if not self._is_pressed:
            self._apply_photo(self._ensure_hover_photo())

    def _on_leave(self, _event: Optional[tk.Event] = None) -> None:
        self._is_hovered = self._is_pressed = False
        if self._normal_photo:
            self._apply_photo(self._normal_photo)

    def _on_press(self, _event: Optional[tk.Event] = None) -> None:
        self._is_pressed = True
        self._apply_photo(self._ensure_pressed_photo())

    def _on_release(self, _event: Optional[tk.Event] = None) -> None:
        self._is_pressed = False
        self._apply_photo(self._ensure_hover_photo() if self._is_hovered else self._normal_photo)

    def _reschedule_resize(self) -> None:
        """Schedule a single 55ms coalesced resize regeneration callback."""
        if self._resize_after_id is not None:
            try:
                self.after_cancel(self._resize_after_id)
            except tk.TclError:
                pass
        self._resize_after_id = self.after(55, self._apply_pending_resize)

    def _apply_pending_resize(self) -> None:
        """Execute coalesced pill image regeneration after configure settle window."""
        self._resize_after_id = None
        pending = self._pending_resize
        self._pending_resize = None
        if pending is None or not self.winfo_exists():
            return
        w = max(self.get_min_required_width(), int(pending[0]))
        h = self._target_h
        if abs(w - self._curr_w) <= 2 and abs(h - self._curr_h) <= 2:
            return
        self._render_pills(w, h)
        self._apply_photo(self._current_state_photo())

    def _on_configure(self, event: tk.Event) -> None:
        """Coalesce resize reflow events over 55ms without shrinking below text width or target height."""
        if not self.winfo_exists():
            return
        raw_w = int(getattr(event, "width", 0) or 0)
        if raw_w <= 20:
            return
        w = max(self.get_min_required_width(), raw_w)
        target_h = self._target_h
        if abs(w - self._curr_w) <= 2 and abs(target_h - self._curr_h) <= 2:
            self._cancel_pending_resize()
            return
        self._pending_resize = (w, target_h)
        self._reschedule_resize()


__all__ = ["PillButton", "PillStyle"]
