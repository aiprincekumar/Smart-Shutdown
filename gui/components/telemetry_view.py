# -*- coding: utf-8 -*-
"""
gui.components.telemetry_view: Tab 2 Real-Time Telemetry Deck Component.
Hosts 11 live telemetry cards inside a SlimScrollableFrame with responsive 2-column
Studio / 1-column Compact layouts and embedded CPU/Network CanvasSparklines.
Department 05 Frontend & Desktop Engineering Compliant (Rule 28 < 280 lines).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, Dict, Tuple

from gui.components.health_system_cards import pick_metric, to_float
from gui.components.slim_scrollbar import SlimScrollableFrame
from gui.components.sparklines import CanvasSparkline
from gui.components.status_formatter import render_mini_progress, render_status_pill
from gui.components.telemetry_specs import (
    FormattedTelemetryCard,
    TELEMETRY_CARD_FORMATTERS,
    TELEMETRY_CARD_SPECS,
    TelemetryCardSpec,
    format_telemetry_cpu,
    merge_telemetry_snapshot,
)
from gui.theme import (
    ACCENT_CYAN,
    BG_BASE,
    BG_SUBSURFACE,
    BG_SURFACE,
    BORDER_MUTED,
    FONT_BADGE,
    FONT_BODY,
    FONT_HEADER,
    FONT_SUBHEADER,
    STATUS_EMERALD,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)

_CPU_RAW_KEYS: Tuple[str, ...] = ("cpu_percent", "cpu_pct")
_NET_RX_KEYS: Tuple[str, ...] = ("net_rx_kbps", "download_kb", "net_download_kb")
_NET_TX_KEYS: Tuple[str, ...] = ("net_tx_kbps", "upload_kb", "net_upload_kb")
_NET_RAW_KEYS: Tuple[str, ...] = _NET_RX_KEYS + _NET_TX_KEYS


class TelemetryView(tk.Frame):
    """Tab 2 Telemetry View hosting 11 real-time hardware, AI, and system cards."""

    def __init__(self, parent: tk.Widget, **kwargs: Any) -> None:
        super().__init__(parent, bg=BG_BASE, **kwargs)
        self.is_studio_view = True
        self.cpu_peak = 0.0
        self._last_telemetry: Dict[str, Any] = {}
        self.telemetry_cards: Dict[str, Tuple[tk.Frame, tk.Label, tk.Label]] = {}
        self.telemetry_bars: Dict[str, tk.Canvas] = {}
        self.telemetry_subs: Dict[str, tk.Label] = {}

        self._build_header()
        self._build_viewport()
        self._build_cards()
        self.set_studio_view(True)

    def _build_header(self) -> None:
        """Construct the slim pinned Telemetry Deck header above the scroll viewport."""
        self.header_frame = tk.Frame(self, bg=BG_BASE)
        self.header_frame.pack(fill="x", padx=4, pady=(2, 4))
        self.lbl_header = tk.Label(
            self.header_frame,
            text="📊 Real-Time Telemetry Deck (11 Metrics)",
            font=FONT_HEADER,
            fg=TEXT_PRIMARY,
            bg=BG_BASE,
            anchor="w",
        )
        self.lbl_header.pack(side="left", fill="x")

    def _build_viewport(self) -> None:
        """Instantiate SlimScrollableFrame and expose viewport widget aliases."""
        self.telemetry_viewport = SlimScrollableFrame(self, bg=BG_BASE, canvas_height=340)
        self.telemetry_viewport.pack(fill="both", expand=True)
        self.telemetry_canvas = self.telemetry_viewport.canvas
        self.telemetry_scrollbar = self.telemetry_viewport.scrollbar
        self.cards_container = self.telemetry_viewport.inner_frame

    def _build_cards(self) -> None:
        """Construct all 11 telemetry cards from TELEMETRY_CARD_SPECS and link aliases."""
        for spec in TELEMETRY_CARD_SPECS:
            card, lbl_metric, pill = self._create_card_shell(spec)
            self._build_card_body(card, spec)
            self.telemetry_cards[spec.key] = (card, lbl_metric, pill)
            setattr(self, f"card_{spec.key}", card)
            setattr(self, f"lbl_{spec.key}_metrics", lbl_metric)
            setattr(self, f"pill_{spec.key}", pill)
            self.telemetry_viewport.bind_mousewheel(card)
        self._link_legacy_aliases()

    def _create_card_shell(self, spec: TelemetryCardSpec) -> Tuple[tk.Frame, tk.Label, tk.Label]:
        """Create one Fluent Dark card shell with header title, status pill, and metric label."""
        card = tk.Frame(
            self.cards_container, bg=BG_SURFACE, highlightbackground=BORDER_MUTED,
            highlightthickness=1, padx=10, pady=7,
        )
        hdr = tk.Frame(card, bg=BG_SURFACE)
        hdr.pack(fill="x", anchor="w")
        tk.Label(hdr, text=spec.title, font=FONT_SUBHEADER, fg=TEXT_PRIMARY, bg=BG_SURFACE).pack(side="left")
        pill = tk.Label(
            hdr, text=f" {spec.initial_pill.strip()} ", font=FONT_BADGE,
            fg=TEXT_PRIMARY, bg=spec.initial_pill_color, padx=6, pady=1,
        )
        pill.pack(side="right")
        lbl_metric = tk.Label(
            card, text=spec.initial_metric, font=FONT_BODY,
            fg=TEXT_SECONDARY, bg=BG_SURFACE, anchor="w",
        )
        lbl_metric.pack(fill="x", pady=(4, 0))
        return card, lbl_metric, pill

    def _build_card_body(self, card: tk.Frame, spec: TelemetryCardSpec) -> None:
        """Attach sparkline waveform or footer sub-label and 44x10 indicator canvas."""
        if spec.kind == "spark_cpu":
            self.spark_cpu = CanvasSparkline(
                card, width=180, height=36, bg=BG_SUBSURFACE,
                line_color=STATUS_EMERALD, fill_color="#0d2e26",
            )
            self.spark_cpu.pack(fill="x", expand=True, pady=(4, 2))
            return
        if spec.kind == "spark_net":
            self.spark_net = CanvasSparkline(
                card, width=180, height=36, bg=BG_SUBSURFACE,
                line_color=ACCENT_CYAN, fill_color="#082a36",
                line_color2="#6366F1", fill_color2="#1e1b4b",
            )
            self.spark_net.pack(fill="x", expand=True, pady=(4, 2))
            return
        foot = tk.Frame(card, bg=BG_SURFACE)
        foot.pack(fill="x", pady=(3, 0))
        sub_lbl = tk.Label(foot, text=spec.sub_text, font=FONT_BODY, fg=TEXT_MUTED, bg=BG_SURFACE, anchor="w")
        sub_lbl.pack(side="left")
        bar = tk.Canvas(foot, width=44, height=10, bg=BG_SURFACE, highlightthickness=0, bd=0)
        bar.pack(side="right", padx=(6, 0))
        if spec.kind == "pill":
            render_status_pill(bar, False, spec.initial_pill_color)
        else:
            render_mini_progress(bar, 0.0, spec.initial_pill_color)
        self.telemetry_subs[spec.key] = sub_lbl
        self.telemetry_bars[spec.key] = bar
        setattr(self, f"lbl_{spec.key}_sub", sub_lbl)
        setattr(self, f"bar_{spec.key}", bar)

    def _link_legacy_aliases(self) -> None:
        """Preserve legacy attribute aliases for existing callers and unit tests."""
        self.card_input = self.card_inactivity
        self.lbl_input_metrics = self.lbl_inactivity_metrics
        self.pill_input = self.pill_inactivity
        self.lbl_input_sub = self.lbl_inactivity_sub
        self.card_l1, self.lbl_l1_val, self.pill_l1 = self.card_input, self.lbl_input_metrics, self.pill_input
        self.card_l2, self.lbl_l2_val, self.pill_l2 = self.card_ai, self.lbl_ai_metrics, self.pill_ai
        self.card_l3, self.lbl_l3_val, self.pill_l3 = self.card_cpu, self.lbl_cpu_metrics, self.pill_cpu
        self.card_l4, self.lbl_l4_val, self.pill_l4 = self.card_net, self.lbl_net_metrics, self.pill_net

    def set_studio_view(self, is_studio: bool = True) -> None:
        """Switch between 11-card vertical stack (compact) and 2-col grid with full-width Uptime (studio)."""
        self.is_studio_view = bool(is_studio)
        for spec in TELEMETRY_CARD_SPECS:
            card = self.telemetry_cards[spec.key][0]
            card.pack_forget()
            card.grid_forget()

        if not self.is_studio_view:
            self.cards_container.grid_columnconfigure(0, weight=0, uniform="")
            self.cards_container.grid_columnconfigure(1, weight=0, uniform="")
            for row in range(6):
                self.cards_container.grid_rowconfigure(row, weight=0)
            for spec in TELEMETRY_CARD_SPECS:
                self.telemetry_cards[spec.key][0].pack(fill="x", padx=4, pady=3)
            self.refresh_scroll_region()
            return

        self.cards_container.grid_columnconfigure(0, weight=1, uniform="card_col")
        self.cards_container.grid_columnconfigure(1, weight=1, uniform="card_col")
        for row in range(6):
            self.cards_container.grid_rowconfigure(row, weight=0)
        last_idx = len(TELEMETRY_CARD_SPECS) - 1
        for idx, spec in enumerate(TELEMETRY_CARD_SPECS):
            card = self.telemetry_cards[spec.key][0]
            if idx == last_idx:
                card.grid(row=5, column=0, columnspan=2, padx=4, pady=4, sticky="nsew")
            else:
                card.grid(row=idx // 2, column=idx % 2, padx=4, pady=4, sticky="nsew")
        self.refresh_scroll_region()

    def set_compact_view(self) -> None:
        """Switch TelemetryView to Compact single-column stacked layout."""
        self.set_studio_view(False)

    def refresh_scroll_region(self) -> None:
        """Synchronize scrollregion and 5px scrollbar state after layout or tab changes."""
        if self.winfo_exists() and self.telemetry_viewport.winfo_exists():
            self.telemetry_viewport._sync_scroll_state()

    def _apply_card_format(self, key: str, fmt: FormattedTelemetryCard, kind: str) -> None:
        """Apply formatted metric readout, badge pill, sub-label, and mini canvas indicator."""
        _, lbl_metric, pill = self.telemetry_cards[key]
        lbl_metric.config(text=fmt.metric_text)
        pill.config(text=f" {fmt.pill_text} ", bg=fmt.pill_color)
        if fmt.sub_text and key in self.telemetry_subs:
            self.telemetry_subs[key].config(text=fmt.sub_text)
        bar = self.telemetry_bars.get(key)
        if bar is None:
            return
        if kind == "pill":
            render_status_pill(bar, bool(fmt.indicator_val), fmt.pill_color)
        elif kind == "bar":
            render_mini_progress(bar, float(fmt.indicator_val), fmt.pill_color)

    def _push_sparklines(self, merged: Dict[str, Any], raw: Dict[str, Any]) -> None:
        """Push waveform samples strictly when raw CPU or RX/TX keys appear in payload."""
        if any(k in raw for k in _CPU_RAW_KEYS):
            cpu_val = max(0.0, to_float(pick_metric(merged, "cpu_percent", "cpu_pct"), 0.0))
            self.spark_cpu.push_value(cpu_val, max_val=100.0)
        if any(k in raw for k in _NET_RAW_KEYS):
            rx_raw = next((merged.get(k) for k in _NET_RX_KEYS if merged.get(k) is not None), None)
            tx_raw = next((merged.get(k) for k in _NET_TX_KEYS if merged.get(k) is not None), None)
            rx_kb = max(0.0, to_float(rx_raw, 0.0))
            tx_kb = max(0.0, to_float(tx_raw, 0.0))
            self.spark_net.push_dual_values(rx_kb, tx_kb, max_val=max(100.0, rx_kb, tx_kb))

    def update_telemetry(self, data: Dict[str, Any]) -> None:
        """Merge incoming telemetry and update all 11 cards, indicators, and sparklines."""
        if not data:
            return
        merged = merge_telemetry_snapshot(self._last_telemetry, data)
        cpu_fmt, self.cpu_peak = format_telemetry_cpu(merged, self.cpu_peak)
        self._apply_card_format("cpu", cpu_fmt, "spark_cpu")
        for spec in TELEMETRY_CARD_SPECS:
            formatter = TELEMETRY_CARD_FORMATTERS.get(spec.key)
            if formatter is not None:
                self._apply_card_format(spec.key, formatter(merged), spec.kind)
        self._push_sparklines(merged, data)
