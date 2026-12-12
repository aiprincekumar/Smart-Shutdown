# -*- coding: utf-8 -*-
"""
gui.components.settings_chrome: Top toolbar, search clear button, footer, empty state,
and responsive < 660px 4x2 subtab/toolbar wrapping helpers for SettingsView.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, Sequence

from gui.responsive import ResponsiveMetrics
from gui.responsive_fonts import get_named_font
from gui.theme import (
    ACCENT_CYAN, BG_HOVER, BG_SUBSURFACE, BG_SURFACE, BORDER_MUTED,
    STATUS_AMBER, STATUS_EMERALD, TEXT_MUTED, TEXT_PRIMARY, TEXT_SECONDARY,
)


def build_empty_search_label(view: Any) -> None:
    """Create empty-state feedback label shown when search matches zero settings."""
    view.lbl_empty_search = tk.Label(view.cards_frame, text="No matching settings found", font=get_named_font(view, "FONT_BODY"), fg=TEXT_MUTED, bg=BG_SURFACE, highlightbackground=BORDER_MUTED, highlightthickness=1, padx=14, pady=24)


def build_top_toolbar(view: Any) -> None:
    """Build single-row 8-subtab navigation bar and search entry fitting 720px width."""
    view.toolbar = tk.Frame(view, bg=BG_SURFACE, highlightbackground=BORDER_MUTED, highlightthickness=1, padx=4, pady=4)
    view.toolbar.pack(fill="x", padx=4, pady=(2, 4))
    left = tk.Frame(view.toolbar, bg=BG_SURFACE)
    left.pack(side="left")
    view._toolbar_left = left
    font_badge = get_named_font(view, "FONT_BADGE")
    for tid, label in view.SUBTABS:
        act = (tid == view.active_subtab)
        btn = tk.Button(left, text=label, font=font_badge, relief="flat", bd=0, padx=3, pady=3, cursor="hand2", bg="#0D2535" if act else BG_SUBSURFACE, fg=ACCENT_CYAN if act else TEXT_SECONDARY, highlightthickness=1, highlightbackground=ACCENT_CYAN if act else BORDER_MUTED, activebackground=BG_HOVER, activeforeground=TEXT_PRIMARY, command=lambda t=tid: view.set_subtab(t))
        btn.pack(side="left", padx=1)
        view._subtab_buttons[tid] = btn
    right = tk.Frame(view.toolbar, bg=BG_SURFACE)
    right.pack(side="right")
    view._toolbar_right = right
    view.search_var = tk.StringVar()
    view.entry_search = tk.Entry(right, textvariable=view.search_var, bg=BG_SUBSURFACE, fg=TEXT_PRIMARY, insertbackground=TEXT_PRIMARY, font=get_named_font(view, "FONT_BODY"), relief="flat", highlightthickness=1, highlightbackground=BORDER_MUTED, width=10)
    view.entry_search.pack(side="left", padx=2)
    view.btn_clear_search = tk.Button(right, text="✕", font=font_badge, bg=BG_SUBSURFACE, fg=TEXT_SECONDARY, activebackground=BG_HOVER, activeforeground=TEXT_PRIMARY, relief="flat", bd=0, padx=3, pady=1, cursor="hand2", command=view.clear_search)
    view.entry_search.bind("<Escape>", lambda _e: view.clear_search())
    view.search_var.trace_add("write", lambda *_: view.filter_settings(view.search_var.get()))


def sync_search_clear_button(view: Any) -> None:
    """Show the compact search clear button only when search_var is non-empty."""
    btn = getattr(view, "btn_clear_search", None)
    if btn is None:
        return
    try:
        if not btn.winfo_exists():
            return
        has_text = bool(getattr(view, "search_var", None) and view.search_var.get())
        if has_text and btn.winfo_manager() != "pack":
            btn.pack(side="left", padx=(0, 2))
        elif not has_text and btn.winfo_manager() == "pack":
            btn.pack_forget()
    except tk.TclError:
        pass


def build_footer(view: Any) -> None:
    """Build Settings footer bar with Reset Defaults, status feedback, and Save Changes."""
    font_bold = get_named_font(view, "FONT_BODY_BOLD")
    view.footer = tk.Frame(view, bg=BG_SURFACE, highlightbackground=BORDER_MUTED, highlightthickness=1, padx=6, pady=4)
    view.footer.pack(fill="x", padx=4, pady=(2, 4))
    view.btn_reset = tk.Button(view.footer, text="🔄 Reset Defaults", font=font_bold, bg=BG_SUBSURFACE, fg=STATUS_AMBER, activebackground=BG_HOVER, activeforeground=TEXT_PRIMARY, relief="flat", bd=0, padx=12, pady=4, cursor="hand2", command=view._on_reset_clicked)
    view.btn_reset.pack(side="left", padx=4)
    view.lbl_status = tk.Label(view.footer, text="", font=get_named_font(view, "FONT_BADGE"), fg=STATUS_EMERALD, bg=BG_SURFACE)
    view.lbl_status.pack(side="left", padx=10)
    view.btn_save = tk.Button(view.footer, text="💾 Save Changes", font=font_bold, bg="#0D2535", fg=ACCENT_CYAN, activebackground=BG_HOVER, activeforeground=TEXT_PRIMARY, relief="flat", bd=0, padx=16, pady=4, cursor="hand2", command=view._on_save_clicked)
    view.btn_save.pack(side="right", padx=4)


def _reflow_button_strip(host: tk.Widget, buttons: Sequence[tk.Button], cols: int, compact: bool) -> None:
    """Switch a button strip between single-row pack (>=660px) and wrapped grid (<660px)."""
    for btn in buttons:
        btn.pack_forget()
        btn.grid_forget()
    for c in range(cols):
        host.grid_columnconfigure(c, weight=(1 if compact else 0), uniform=("subtab_col" if compact else ""))
    if not compact:
        for btn in buttons:
            btn.pack(side="left", padx=1)
        return
    for idx, btn in enumerate(buttons):
        btn.grid(row=idx // cols, column=idx % cols, padx=1, pady=1, sticky="ew")


def _reflow_sub_toolbar(left: Any, right: Any, buttons: Sequence[tk.Button], compact: bool, btn_host: Any, cols: int) -> None:
    """Stack subtab toolbar clusters and wrap buttons below 660px; restore single-row >=660px."""
    if left is None or right is None:
        return
    left.pack_forget()
    right.pack_forget()
    if compact:
        left.pack(side="top", fill="x")
        right.pack(side="top", fill="x", pady=(3, 0))
    else:
        left.pack(side="left")
        right.pack(side="right")
    if btn_host is not None and buttons:
        _reflow_button_strip(btn_host, buttons, cols, compact)


def apply_toolbar_responsive_layout(view: Any, metrics: ResponsiveMetrics) -> None:
    """Apply <660px 4x2 subtab/toolbar wrapping or >=660px single-row toolbar layout."""
    compact = metrics.width < 660
    left = getattr(view, "_toolbar_left", None)
    right = getattr(view, "_toolbar_right", None)
    sub_btns = [view._subtab_buttons[tid] for tid, _ in view.SUBTABS if tid in view._subtab_buttons]
    _reflow_sub_toolbar(left, right, sub_btns, compact, left, 4)
    _reflow_sub_toolbar(getattr(view, "_app_toolbar_left", None), getattr(view, "_app_toolbar_right", None), getattr(view, "_app_toolbar_buttons", ()), compact, getattr(view, "_app_toolbar_left", None), 3)
    _reflow_sub_toolbar(getattr(view, "_mon_toolbar_left", None), getattr(view, "_mon_toolbar_right", None), getattr(view, "_mon_toolbar_buttons", ()), compact, getattr(view, "_mon_toolbar_right", None), 3)
    _reflow_sub_toolbar(getattr(view, "_feat_toolbar_left", None), getattr(view, "_feat_toolbar_right", None), getattr(view, "_feat_toolbar_buttons", ()), compact, getattr(view, "_feat_toolbar_right", None), 3)


def sync_responsive_controls(root_widget: tk.Widget, slider_height: int, checkbox_size: int) -> None:
    """Safely update ModernSlider heights and checkbox sizes across settings cards."""
    stack = [root_widget]
    while stack:
        curr = stack.pop()
        if hasattr(curr, "set_slider_height"):
            curr.set_slider_height(slider_height)
        elif hasattr(curr, "set_size") and "Checkbox" in type(curr).__name__:
            curr.set_size(checkbox_size)
        stack.extend(curr.winfo_children())
