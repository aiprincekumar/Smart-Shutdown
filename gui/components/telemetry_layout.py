# -*- coding: utf-8 -*-
"""
gui.components.telemetry_layout: Multi-column grid reflow, sparkline height scaling,
and dynamic label wrap helpers for Tab 2 TelemetryView (Rule 28 < 120 lines).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, Dict, Optional, Sequence

from gui.components.monitoring_visibility import compute_telemetry_grid_plan


def _card_widget(entry: Any) -> tk.Widget:
    """Return card Frame from either a raw widget or (card, lbl, pill) tuple."""
    return entry[0] if isinstance(entry, tuple) else entry


def apply_telemetry_grid_layout(
    container: tk.Widget,
    cards_by_key: Dict[str, Any],
    visible_specs: Sequence[Any],
    empty_lbl: tk.Label,
    cols: int,
) -> None:
    """Forget pack/grid on all cards, reset columns, and lay out 1/2/3-col grid or empty state."""
    for entry in cards_by_key.values():
        card = _card_widget(entry)
        card.pack_forget()
        card.grid_forget()
    empty_lbl.pack_forget()
    empty_lbl.grid_forget()
    for col in range(4):
        container.grid_columnconfigure(col, weight=0, uniform="")
    for row in range(len(cards_by_key) + 1):
        container.grid_rowconfigure(row, weight=0)
    if not visible_specs:
        empty_lbl.pack(fill="x", padx=6, pady=24)
        return
    if cols <= 1:
        for spec in visible_specs:
            key = spec if isinstance(spec, str) else getattr(spec, "key", str(spec))
            _card_widget(cards_by_key[key]).pack(fill="x", padx=4, pady=3)
        return
    n_cols = max(2, int(cols))
    for col in range(n_cols):
        container.grid_columnconfigure(col, weight=1, uniform="card_col")
    for key, row, col, span in compute_telemetry_grid_plan(visible_specs, True, cols=n_cols):
        _card_widget(cards_by_key[key]).grid(
            row=row, column=col, columnspan=span, padx=4, pady=4, sticky="nsew",
        )


def update_telemetry_sparkline_heights(sparklines: Dict[str, Any], height: int) -> None:
    """Scale all CanvasSparkline heights when M2 set_height() API is present."""
    for spark in sparklines.values():
        if hasattr(spark, "set_height"):
            spark.set_height(height)


def bind_telemetry_card_wrap(
    card: tk.Widget,
    lbl_metric: tk.Label,
    sub_lbl: Optional[tk.Label] = None,
) -> None:
    """Bind <Configure> (delta >= 8px) to keep metric and sub-label wraplength inside card width."""
    def _on_cfg(event: tk.Event) -> None:
        w = int(getattr(event, "width", 0) or 0)
        if w < 120:
            return
        last_w = int(getattr(card, "_last_wrap_w", 0) or 0)
        if abs(w - last_w) < 8:
            return
        card._last_wrap_w = w
        wrap = max(160, w - 24)
        lbl_metric.config(wraplength=wrap)
        if sub_lbl is not None:
            sub_lbl.config(wraplength=wrap)

    card.bind("<Configure>", _on_cfg, add="+")


__all__ = [
    "apply_telemetry_grid_layout",
    "update_telemetry_sparkline_heights",
    "bind_telemetry_card_wrap",
]
