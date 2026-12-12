# -*- coding: utf-8 -*-
"""
gui.components.settings_grid_layout: Shared 1/2/3-column grid engine and wide-mode
2-column card host manager preserving pack() semantics below 1200px.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, Optional, Sequence, Tuple

from gui.theme import BG_BASE


def configure_responsive_columns(grid_frame: tk.Widget, cols: int, uniform_group: str) -> None:
    """Configure active equal-weight columns and clear stale higher column weights."""
    active = max(1, int(cols))
    for col in range(active):
        grid_frame.grid_columnconfigure(col, weight=1, uniform=uniform_group)
    for col in range(active, 5):
        grid_frame.grid_columnconfigure(col, weight=0, uniform="")


def reflow_responsive_grid(
    grid_frame: tk.Widget,
    widgets: Sequence[tk.Widget],
    cols: int,
    uniform_group: str,
    pad: Tuple[int, int] = (4, 3),
) -> None:
    """Arrange widgets in a uniform grid across 1, 2, or 3+ responsive columns."""
    active = max(1, int(cols))
    configure_responsive_columns(grid_frame, active, uniform_group)
    for idx, widget in enumerate(widgets):
        widget.pack_forget()
        widget.grid(
            row=idx // active,
            column=idx % active,
            sticky="nsew",
            padx=pad[0],
            pady=pad[1],
        )


def _ensure_wide_host(cards_frame: tk.Widget) -> tk.Frame:
    """Lazily create and reuse the wide-tier 2-column sub-container inside cards_frame."""
    host = getattr(cards_frame, "_wide_cards_host", None)
    if host is not None:
        try:
            if host.winfo_exists():
                return host
        except tk.TclError:
            pass
    try:
        bg = cards_frame.cget("bg")
    except tk.TclError:
        bg = BG_BASE
    host = tk.Frame(cards_frame, bg=bg)
    setattr(cards_frame, "_wide_cards_host", host)
    return host


def reflow_wide_card_subtabs(
    cards_frame: tk.Widget,
    cards: Sequence[Tuple[tk.Frame, str, str]],
    active_subtab: str,
    query: str,
    is_wide: bool,
) -> Tuple[int, Optional[tk.Frame]]:
    """Reflow _cards via pack() (<1200px/search/interface) or 2-col wide_host (>=1200px)."""
    matched = [
        card
        for card, subtab, keywords in cards
        if ((query in keywords.lower()) if query else (subtab == active_subtab))
    ]
    for card, _subtab, _kw in cards:
        card.pack_forget()
        card.grid_forget()

    wide_host: Optional[tk.Frame] = getattr(cards_frame, "_wide_cards_host", None)
    if wide_host is not None:
        try:
            if wide_host.winfo_exists():
                wide_host.pack_forget()
        except tk.TclError:
            wide_host = None

    use_wide = bool(is_wide and not query and active_subtab in ("general", "actions", "limits"))
    if not use_wide:
        for card in matched:
            card.pack(fill="x", padx=6, pady=4)
        return len(matched), None

    host = _ensure_wide_host(cards_frame)
    host.pack(fill="x", padx=2, pady=2)
    host.lower()
    configure_responsive_columns(host, 2, "wide_card_col")
    for idx, card in enumerate(matched):
        card.grid(in_=host, row=idx // 2, column=idx % 2, sticky="nsew", padx=6, pady=4)
    return len(matched), host
