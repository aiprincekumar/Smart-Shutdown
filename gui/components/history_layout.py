# -*- coding: utf-8 -*-
"""
gui.components.history_layout: Responsive toolbar builder/reflow, 1/2-column card
grid manager, and dynamic card wraplength binding for HistoryView.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, Optional, Sequence

from gui.components.history_presenter import DATE_FILTER_OPTIONS, SUBTAB_DEFS
from gui.responsive_fonts import get_named_font
from gui.theme import (
    ACCENT_CYAN, BG_HOVER, BG_SUBSURFACE, BG_SURFACE, BORDER_MUTED,
    TEXT_PRIMARY, TEXT_SECONDARY,
)


def build_history_toolbar(view: Any) -> None:
    """Construct compact 6-subtab toolbar, search entry, and date filter menu."""
    font_badge = get_named_font(view, "FONT_BADGE")
    view.toolbar = tk.Frame(view, bg=BG_SURFACE, highlightbackground=BORDER_MUTED, highlightthickness=1, padx=5, pady=4)
    view.toolbar.pack(fill="x", padx=4, pady=(2, 4))
    left = tk.Frame(view.toolbar, bg=BG_SURFACE)
    left.pack(side="left")
    view._toolbar_left = left
    for tid, label in SUBTAB_DEFS:
        act = (tid == view.active_subtab)
        btn = tk.Button(left, text=label, font=font_badge, bg="#0D2535" if act else BG_SUBSURFACE, fg=ACCENT_CYAN if act else TEXT_SECONDARY, activebackground=BG_HOVER, activeforeground=TEXT_PRIMARY, relief="flat", bd=0, padx=5, pady=3, cursor="hand2", command=lambda t=tid: view.set_subtab(t))
        btn.pack(side="left", padx=1)
        view._subtab_buttons[tid] = btn
    right = tk.Frame(view.toolbar, bg=BG_SURFACE)
    right.pack(side="right")
    view._toolbar_right = right
    tk.Label(right, text="🔍", font=font_badge, fg=TEXT_SECONDARY, bg=BG_SURFACE).pack(side="left", padx=2)
    view.search_var = tk.StringVar()
    view.entry_search = tk.Entry(right, textvariable=view.search_var, bg=BG_SUBSURFACE, fg=TEXT_PRIMARY, insertbackground=TEXT_PRIMARY, font=get_named_font(view, "FONT_BODY"), relief="flat", highlightthickness=1, highlightbackground=BORDER_MUTED, width=12)
    view.entry_search.pack(side="left", padx=(0, 4))
    view.search_var.trace_add("write", lambda *_: view.filter_history(view.search_var.get()))
    view.date_var = tk.StringVar(value="All Dates")
    view.opt_date = tk.OptionMenu(right, view.date_var, *DATE_FILTER_OPTIONS, command=view._on_date_changed)
    view.opt_date.config(bg=BG_SUBSURFACE, fg=TEXT_SECONDARY, activebackground=BG_HOVER, activeforeground=TEXT_PRIMARY, font=font_badge, highlightthickness=1, highlightbackground=BORDER_MUTED, bd=0, padx=4, pady=2, relief="flat", cursor="hand2")
    view.opt_date["menu"].config(bg=BG_SURFACE, fg=TEXT_PRIMARY, activebackground=BG_HOVER, activeforeground=ACCENT_CYAN)
    view.opt_date.pack(side="left")


def apply_history_toolbar_layout(view: Any, width: int) -> None:
    """Stack toolbar rows below 660px and restore single-row layout at >=660px."""
    left, right = getattr(view, "_toolbar_left", None), getattr(view, "_toolbar_right", None)
    if left is None or right is None:
        return
    compact = int(width) < 660
    left.pack_forget(); right.pack_forget()
    buttons = [view._subtab_buttons[tid] for tid, _ in SUBTAB_DEFS if tid in view._subtab_buttons]
    for btn in buttons:
        btn.pack_forget(); btn.grid_forget()
    for c in range(3):
        left.grid_columnconfigure(c, weight=(1 if compact else 0), uniform=("hist_tab" if compact else ""))
    if compact:
        left.pack(side="top", fill="x"); right.pack(side="top", fill="x", pady=(3, 0))
        for idx, btn in enumerate(buttons):
            btn.grid(row=idx // 3, column=idx % 3, padx=1, pady=1, sticky="ew")
        return
    left.pack(side="left"); right.pack(side="right")
    for btn in buttons:
        btn.pack(side="left", padx=1)


def _layout_cards_grid(cards_frame: tk.Widget, cards: Sequence[tk.Widget], load_more_btn: Optional[tk.Button]) -> None:
    """Lay out history cards or empty banner across 2 equal columns."""
    cards_frame.grid_columnconfigure(0, weight=1, uniform="hist_col")
    cards_frame.grid_columnconfigure(1, weight=1, uniform="hist_col")
    if not cards:
        for child in cards_frame.winfo_children():
            if isinstance(child, tk.Label): child.grid(row=0, column=0, columnspan=2, sticky="ew")
        return
    for idx, card in enumerate(cards):
        card.grid(row=idx // 2, column=idx % 2, padx=4, pady=3, sticky="nsew")
    if load_more_btn is not None:
        load_more_btn.master.grid(row=(len(cards) + 1) // 2, column=0, columnspan=2, padx=4, pady=4, sticky="ew")


def _layout_cards_pack(cards_frame: tk.Widget, cards: Sequence[tk.Widget], load_more_btn: Optional[tk.Button]) -> None:
    """Lay out history cards or empty banner vertically via pack()."""
    if not cards:
        for child in cards_frame.winfo_children():
            if isinstance(child, tk.Label): child.pack(fill="x")
        return
    for card in cards: card.pack(fill="x", padx=4, pady=3)
    if load_more_btn is not None: load_more_btn.master.pack(fill="x", padx=4)


def apply_history_cards_layout(cards_frame: tk.Widget, cards: Sequence[tk.Widget], load_more_btn: Optional[tk.Button], cols: int) -> None:
    """Forget all children cleanly and apply 1-col pack or 2-col grid layout."""
    for child in cards_frame.winfo_children():
        child.pack_forget(); child.grid_forget()
    cards_frame.grid_columnconfigure(0, weight=0, uniform="")
    cards_frame.grid_columnconfigure(1, weight=0, uniform="")
    if int(cols) >= 2:
        _layout_cards_grid(cards_frame, cards, load_more_btn)
    else:
        _layout_cards_pack(cards_frame, cards, load_more_btn)


def _sync_wrap(lbl: Optional[tk.Label], width: int, min_w: int, pad_px: int) -> None:
    if lbl is None:
        return
    try:
        if not lbl.winfo_exists():
            return
        target = max(min_w, width - pad_px)
        if abs(target - int(float(lbl.cget("wraplength") or 0))) >= 8:
            lbl.config(wraplength=target)
    except (tk.TclError, ValueError):
        pass


def bind_history_card_wrap(card: tk.Widget, title_lbl: tk.Label, reason_lbl: Optional[tk.Label] = None) -> None:
    """Bind dynamic wraplength updates onto a HistoryCard when resized >= 8px."""
    def _on_cfg(event: tk.Event) -> None:
        w = int(getattr(event, "width", 0) or 0)
        if getattr(event, "widget", None) is card and w > 1:
            _sync_wrap(title_lbl, w, 180, 185)
            _sync_wrap(reason_lbl, w, 220, 56)

    card.bind("<Configure>", _on_cfg, add="+")
