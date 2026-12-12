# -*- coding: utf-8 -*-
"""
gui.components.history_cards: Fluent Dark timeline card, empty-state, and
Load-More row builders for Tab 4 HistoryView with local MouseWheel binding.
Department 04/05 Compliant (Rule 28 < 180 lines).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, Callable, Dict, Optional, Tuple

from gui.components.history_layout import bind_history_card_wrap
from gui.components.history_presenter import (
    PAGE_SIZE,
    format_display_timestamp,
    resolve_card_visuals,
)
from gui.responsive_fonts import get_named_font
from gui.theme import (
    ACCENT_CYAN,
    BG_BASE,
    BG_HOVER,
    BG_SUBSURFACE,
    BG_SURFACE,
    BORDER_CARD,
    BORDER_MUTED,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)


def _render_card_top_row(
    card: tk.Frame,
    ev: Dict[str, Any],
    visuals: Tuple[str, str, str],
) -> tk.Label:
    """Render card title, formatted local timestamp, and semantic mode/status pill."""
    icon, badge_label, badge_color = visuals
    top_row = tk.Frame(card, bg=BG_SURFACE)
    top_row.pack(fill="x")
    font_bold = get_named_font(card, "FONT_BODY_BOLD")
    font_badge = get_named_font(card, "FONT_BADGE")

    title_text = f"{icon} {ev.get('title', '')}".strip()
    title_lbl = tk.Label(
        top_row, text=title_text, font=font_bold, fg=TEXT_PRIMARY,
        bg=BG_SURFACE, anchor="w", justify="left", wraplength=390,
    )
    title_lbl.pack(side="left", fill="x", expand=True)

    tk.Label(
        top_row, text=f" {badge_label} ", font=font_badge,
        fg=TEXT_PRIMARY, bg=badge_color, padx=5, pady=1,
    ).pack(side="right", padx=(6, 0))

    tk.Label(
        top_row, text=format_display_timestamp(ev), font=font_badge,
        fg=TEXT_SECONDARY, bg=BG_SURFACE,
    ).pack(side="right")
    return title_lbl


def _render_card_reason_chip(card: tk.Frame, ev: Dict[str, Any]) -> Optional[tk.Label]:
    """Render wrapped reason/detail chip when the event carries a reason string."""
    reason_text = str(ev.get("reason") or "").strip()
    if not reason_text:
        return None
    bot_row = tk.Frame(card, bg=BG_SURFACE)
    bot_row.pack(fill="x", pady=(4, 0))
    chip = tk.Frame(bot_row, bg=BG_SUBSURFACE, padx=6, pady=2)
    chip.pack(side="left", fill="x")
    reason_lbl = tk.Label(
        chip, text=f"Reason: {reason_text}", font=get_named_font(card, "FONT_BADGE"),
        fg=TEXT_SECONDARY, bg=BG_SUBSURFACE, anchor="w", justify="left", wraplength=540,
    )
    reason_lbl.pack(anchor="w")
    return reason_lbl


def render_history_card(
    parent: tk.Widget,
    ev: Dict[str, Any],
    bind_wheel_fn: Callable[[tk.Widget], None],
) -> tk.Frame:
    """Create a Fluent Dark history event card and attach local MouseWheel bindings."""
    card = tk.Frame(
        parent, bg=BG_SURFACE, highlightbackground=BORDER_CARD,
        highlightthickness=1, padx=10, pady=6,
    )
    card.pack(fill="x", padx=4, pady=3)
    visuals = resolve_card_visuals(ev)
    title_lbl = _render_card_top_row(card, ev, visuals)
    reason_lbl = _render_card_reason_chip(card, ev)
    bind_history_card_wrap(card, title_lbl, reason_lbl)
    bind_wheel_fn(card)
    return card


def render_empty_state(
    parent: tk.Widget,
    bind_wheel_fn: Callable[[tk.Widget], None],
) -> tk.Label:
    """Render muted empty-state banner when no events match active filters."""
    lbl = tk.Label(
        parent, text="No events match current filter or history is empty.",
        font=get_named_font(parent, "FONT_BODY"), fg=TEXT_MUTED, bg=BG_BASE, pady=22,
    )
    lbl.pack(fill="x")
    bind_wheel_fn(lbl)
    return lbl


def render_load_more_row(
    parent: tk.Widget,
    remaining: int,
    on_load_more: Callable[[], None],
    bind_wheel_fn: Callable[[tk.Widget], None],
) -> tk.Button:
    """Render Load More pagination button for remaining matching events."""
    row = tk.Frame(parent, bg=BG_BASE, pady=6)
    row.pack(fill="x", padx=4)
    step = min(PAGE_SIZE, max(1, int(remaining)))
    btn = tk.Button(
        row, text=f"📜 Load More (+{step} of {remaining} remaining)",
        font=get_named_font(parent, "FONT_BODY_BOLD"), bg="#0D2535", fg=ACCENT_CYAN,
        activebackground=BG_HOVER, activeforeground=TEXT_PRIMARY,
        relief="flat", bd=0, highlightbackground=BORDER_MUTED, highlightthickness=1,
        padx=14, pady=5, cursor="hand2", command=on_load_more,
    )
    btn.pack(anchor="center")
    bind_wheel_fn(row)
    return btn


__all__ = [
    "render_history_card",
    "render_empty_state",
    "render_load_more_row",
]
