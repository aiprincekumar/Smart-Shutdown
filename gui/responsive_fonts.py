# -*- coding: utf-8 -*-
"""gui.responsive_fonts: WeakKeyDictionary-backed named Tk font registry and rescaler."""

import tkinter as tk
import tkinter.font as tkfont
from typing import Dict, Optional, Tuple, Union
import weakref

from gui.responsive import compute_scaled_font_size
from gui.theme import FONT_TOKEN_SPECS


def _parse_font_style(style_str: str) -> Tuple[str, str]:
    """Parse Tk font style string into (weight, slant) keywords."""
    tokens = {tok.strip().lower() for tok in str(style_str or "").split() if tok.strip()}
    weight = "bold" if "bold" in tokens else "normal"
    slant = "italic" if "italic" in tokens else "roman"
    return weight, slant


def _resolve_root(widget_or_root: tk.Misc) -> Optional[tk.Misc]:
    """Resolve top-level Tk root for a widget, returning None if destroyed or mocked."""
    try:
        top = widget_or_root.winfo_toplevel()
        return top if top is not None else widget_or_root
    except (tk.TclError, AttributeError):
        return None


class FontRegistry:
    """Per-root lazy named tkinter.font.Font registry with deduplicated rescaling."""

    def __init__(self, root: tk.Misc) -> None:
        self._root_ref: weakref.ReferenceType[tk.Misc] = weakref.ref(root)
        self._fonts: Dict[str, tkfont.Font] = {}
        self._base_sizes: Dict[str, int] = {}
        self._last_scale: float = 1.0
        try:
            root.bind("<Destroy>", self._on_destroy, add="+")
        except (tk.TclError, AttributeError):
            pass

    @property
    def root(self) -> Optional[tk.Misc]:
        """Return live root widget from weak reference, or None if collected."""
        return self._root_ref()

    def _on_destroy(self, event: Optional[tk.Event] = None) -> None:
        root = self._root_ref()
        if event is None or root is None or getattr(event, "widget", None) is root:
            self.dispose()

    def dispose(self) -> None:
        """Release cached Font objects and remove root from _FONT_REGISTRIES."""
        root = self._root_ref()
        self._fonts.clear()
        self._base_sizes.clear()
        if root is not None:
            _FONT_REGISTRIES.pop(root, None)

    def _create_or_reuse_font(self, key: str, fam: str, base_sz: int, style_str: str) -> tkfont.Font:
        """Create root-scoped named Tk font or reuse if Tcl name already exists."""
        root = self._root_ref()
        if root is None:
            raise tk.TclError("Root widget has been garbage collected")
        tcl_name = f"ssd_{key.lower()}_{id(root)}"
        weight, slant = _parse_font_style(style_str)
        target_sz = compute_scaled_font_size(base_sz, self._last_scale)
        existing_names = tkfont.names(root)
        if tcl_name in existing_names:
            font_obj = tkfont.Font(root=root, name=tcl_name, exists=True)
            font_obj.configure(family=fam, size=target_sz, weight=weight, slant=slant)
            return font_obj
        return tkfont.Font(root=root, name=tcl_name, exists=False, family=fam, size=target_sz, weight=weight, slant=slant)

    def get(self, key: str) -> tkfont.Font:
        """Lazily create and return named tkfont.Font for a FONT_TOKEN_SPECS key."""
        if key not in FONT_TOKEN_SPECS:
            raise KeyError(f"Unknown font token: {key}")
        if key in self._fonts:
            return self._fonts[key]
        fam, sz, style_str = FONT_TOKEN_SPECS[key]
        base_sz = abs(int(sz))
        font_obj = self._create_or_reuse_font(key, fam, base_sz, style_str)
        self._base_sizes[key] = base_sz
        self._fonts[key] = font_obj
        return font_obj

    def rescale(self, font_scale: float) -> float:
        """Rescale registered named fonts in place only when target point size changes."""
        scale_val = float(font_scale)
        for key, font_obj in self._fonts.items():
            base_sz = self._base_sizes[key]
            target = compute_scaled_font_size(base_sz, scale_val)
            if abs(int(font_obj.cget("size"))) != target:
                font_obj.configure(size=target)
        self._last_scale = scale_val
        return self._last_scale


_FONT_REGISTRIES: weakref.WeakKeyDictionary[tk.Misc, FontRegistry] = weakref.WeakKeyDictionary()


def init_font_registry(root: tk.Misc) -> FontRegistry:
    """Return existing FontRegistry for root or initialize and cache a new one."""
    resolved = _resolve_root(root) or root
    reg = _FONT_REGISTRIES.get(resolved)
    if reg is None:
        reg = FontRegistry(resolved)
        _FONT_REGISTRIES[resolved] = reg
    return reg


def get_named_font(widget_or_root: tk.Misc, key: str) -> Union[tkfont.Font, Tuple[str, int, str]]:
    """Return named tkfont.Font for widget's root, falling back to tuple on TclError."""
    spec = FONT_TOKEN_SPECS[key]
    root = _resolve_root(widget_or_root)
    if root is None:
        return spec
    try:
        reg = init_font_registry(root)
        return reg.get(key)
    except (tk.TclError, AttributeError, TypeError, RuntimeError):
        return spec


def rescale_named_fonts(root: tk.Misc, font_scale: float) -> float:
    """Rescale all registered named fonts on root and return applied scale."""
    resolved = _resolve_root(root)
    if resolved is None:
        return float(font_scale)
    try:
        reg = init_font_registry(resolved)
        return reg.rescale(font_scale)
    except (tk.TclError, AttributeError, TypeError, RuntimeError):
        return float(font_scale)


__all__ = ["FontRegistry", "init_font_registry", "get_named_font", "rescale_named_fonts"]
