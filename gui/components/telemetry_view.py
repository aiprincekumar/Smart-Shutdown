# -*- coding: utf-8 -*-
"""
gui.components.telemetry_view: Tab 2 Real-Time Telemetry Deck Component.
Hosts 13 live telemetry cards inside a SlimScrollableFrame with responsive 7-row
Studio / 1-column Compact layouts, dual thermal status pills, and 13 CanvasSparklines.
Department 05 Frontend & Desktop Engineering Compliant (Rule 28 < 280 lines).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, Dict, Tuple

from gui.components.monitoring_visibility import are_thermals_enabled, compute_telemetry_grid_plan, format_telemetry_deck_title, has_payload_metrics, resolve_view_enabled_map
from gui.components.slim_scrollbar import SlimScrollableFrame
from gui.components.sparklines import CanvasSparkline
from gui.components.telemetry_sparklines import SPARKLINE_SPECS, extract_sparkline_sample, resolve_sparkline_colors
from gui.components.telemetry_specs import FormattedTelemetryCard, TELEMETRY_CARD_FORMATTERS, TELEMETRY_CARD_SPECS, TelemetryCardSpec, format_telemetry_cpu, format_telemetry_mobo, merge_telemetry_snapshot
from gui.components.telemetry_thermal_specs import THERMAL_CARD_KEYS, THERMAL_TEMP_FIELDS, resolve_thermal_trace_colors
from gui.theme import BG_BASE, BG_SUBSURFACE, BG_SURFACE, BORDER_MUTED, FONT_BADGE, FONT_BODY, FONT_HEADER, FONT_SUBHEADER, TEXT_MUTED, TEXT_PRIMARY, TEXT_SECONDARY


class TelemetryView(tk.Frame):
    """Tab 2 Telemetry View hosting 13 real-time hardware, thermal, AI, and system cards."""

    def __init__(self, parent: tk.Widget, **kwargs: Any) -> None:
        super().__init__(parent, bg=BG_BASE, **kwargs)
        self.is_studio_view = True
        self.cpu_peak = 0.0
        self._last_telemetry: Dict[str, Any] = {}
        self._enabled_monitors: Dict[str, bool] = resolve_view_enabled_map(None)
        self.telemetry_cards: Dict[str, Tuple[tk.Frame, tk.Label, tk.Label]] = {}
        self.telemetry_temp_pills: Dict[str, tk.Label] = {}
        self.telemetry_bars: Dict[str, tk.Canvas] = {}
        self.telemetry_sparklines: Dict[str, CanvasSparkline] = {}
        self.telemetry_subs: Dict[str, tk.Label] = {}

        self._build_header()
        self._build_viewport()
        self._build_cards()
        self.set_studio_view(True)

    def _build_header(self) -> None:
        self.header_frame = tk.Frame(self, bg=BG_BASE)
        self.header_frame.pack(fill="x", padx=4, pady=(2, 4))
        self.lbl_header = tk.Label(self.header_frame, text="📊 Real-Time Telemetry Deck (13 Metrics)", font=FONT_HEADER, fg=TEXT_PRIMARY, bg=BG_BASE, anchor="w")
        self.lbl_header.pack(side="left", fill="x")

    def _build_viewport(self) -> None:
        self.telemetry_viewport = SlimScrollableFrame(self, bg=BG_BASE, canvas_height=340)
        self.telemetry_viewport.pack(fill="both", expand=True)
        self.telemetry_canvas = self.telemetry_viewport.canvas
        self.telemetry_scrollbar = self.telemetry_viewport.scrollbar
        self.cards_container = self.telemetry_viewport.inner_frame

    def _build_cards(self) -> None:
        """Construct all 13 telemetry cards and empty-state label."""
        for spec in TELEMETRY_CARD_SPECS:
            card, lbl_metric, pill = self._create_card_shell(spec)
            self._build_card_body(card, spec)
            self.telemetry_cards[spec.key] = (card, lbl_metric, pill)
            setattr(self, f"card_{spec.key}", card)
            setattr(self, f"lbl_{spec.key}_metrics", lbl_metric)
            setattr(self, f"pill_{spec.key}", pill)
            self.telemetry_viewport.bind_mousewheel(card)
        self._link_legacy_aliases()
        self.lbl_empty_monitors = tk.Label(self.cards_container, text="No telemetry monitors enabled.", font=FONT_BODY, fg=TEXT_MUTED, bg=BG_SURFACE, highlightbackground=BORDER_MUTED, highlightthickness=1, padx=14, pady=24)

    def _create_card_shell(self, spec: TelemetryCardSpec) -> Tuple[tk.Frame, tk.Label, tk.Label]:
        """Create card shell with title, status/thermal pills, and metric label."""
        card = tk.Frame(self.cards_container, bg=BG_SURFACE, highlightbackground=BORDER_MUTED, highlightthickness=1, padx=10, pady=7)
        hdr = tk.Frame(card, bg=BG_SURFACE)
        hdr.pack(fill="x", anchor="w")
        tk.Label(hdr, text=spec.title, font=FONT_SUBHEADER, fg=TEXT_PRIMARY, bg=BG_SURFACE).pack(side="left")
        pill = tk.Label(hdr, text=f" {spec.initial_pill.strip()} ", font=FONT_BADGE, fg=TEXT_PRIMARY, bg=spec.initial_pill_color, padx=6, pady=1)
        pill.pack(side="right")
        if spec.key in THERMAL_CARD_KEYS:
            tp = tk.Label(hdr, text=" 🌡 --°C ", font=FONT_BADGE, fg=TEXT_PRIMARY, bg=spec.initial_pill_color, padx=5, pady=1)
            tp.pack(side="right", padx=(0, 4))
            self.telemetry_temp_pills[spec.key] = tp
            setattr(self, f"temp_pill_{spec.key}", tp)
        lbl_metric = tk.Label(card, text=spec.initial_metric, font=FONT_BODY, fg=TEXT_SECONDARY, bg=BG_SURFACE, anchor="w")
        lbl_metric.pack(fill="x", pady=(4, 0))
        return card, lbl_metric, pill

    def _build_card_body(self, card: tk.Frame, spec: TelemetryCardSpec) -> None:
        sp = SPARKLINE_SPECS[spec.key]
        spark = CanvasSparkline(card, width=180, height=30, bg=BG_SUBSURFACE, line_color=sp.line_color, fill_color=sp.fill_color, line_color2=sp.line_color2, fill_color2=sp.fill_color2)
        spark.pack(fill="x", expand=True, pady=(4, 2))
        self.telemetry_sparklines[spec.key] = spark
        setattr(self, f"spark_{spec.key}", spark)
        if spec.sub_text:
            sub_lbl = tk.Label(card, text=spec.sub_text, font=FONT_BODY, fg=TEXT_MUTED, bg=BG_SURFACE, anchor="w")
            sub_lbl.pack(fill="x", pady=(1, 0))
            self.telemetry_subs[spec.key] = sub_lbl
            setattr(self, f"lbl_{spec.key}_sub", sub_lbl)

    def _link_legacy_aliases(self) -> None:
        """Preserve legacy attribute aliases for existing callers and unit tests."""
        self.card_input = self.card_inactivity
        self.lbl_input_metrics = self.lbl_inactivity_metrics
        self.pill_input = self.pill_inactivity
        self.lbl_input_sub = self.lbl_inactivity_sub
        self.spark_input = self.spark_inactivity
        self.card_l1, self.lbl_l1_val, self.pill_l1 = self.card_input, self.lbl_input_metrics, self.pill_input
        self.card_l2, self.lbl_l2_val, self.pill_l2 = self.card_ai, self.lbl_ai_metrics, self.pill_ai
        self.card_l3, self.lbl_l3_val, self.pill_l3 = self.card_cpu, self.lbl_cpu_metrics, self.pill_cpu
        self.card_l4, self.lbl_l4_val, self.pill_l4 = self.card_net, self.lbl_net_metrics, self.pill_net

    def apply_monitoring_visibility(self, enabled_map: Any) -> None:
        """Apply 14-monitor visibility, thermal pill/Trace-2 suppression, and grid reflow."""
        self._enabled_monitors = resolve_view_enabled_map(enabled_map)
        self._last_telemetry["monitoring_features"] = dict(self._enabled_monitors)
        therm_on = bool(self._enabled_monitors.get("thermals", True))
        for key in THERMAL_CARD_KEYS:
            temp_pill = self.telemetry_temp_pills[key]
            if not therm_on:
                temp_pill.pack_forget()
                spark = self.telemetry_sparklines[key]
                spark.is_dual = False
                spark._redraw()
            elif temp_pill.winfo_manager() != "pack":
                temp_pill.pack(side="right", padx=(0, 4), after=self.telemetry_cards[key][2])
        if has_payload_metrics(self._last_telemetry):
            self._refresh_enabled_cards(self._last_telemetry, self._last_telemetry, False)
        elif not therm_on and self._enabled_monitors.get("mobo", True):
            self._apply_card_format("mobo", format_telemetry_mobo(self._last_telemetry), will_not_push=True)
        self.set_studio_view(self.is_studio_view)

    def set_studio_view(self, is_studio: bool = True) -> None:
        """Switch between Compact stack and Studio 2-column grid for visible monitors."""
        self.is_studio_view = bool(is_studio)
        for spec in TELEMETRY_CARD_SPECS:
            card = self.telemetry_cards[spec.key][0]
            card.pack_forget(); card.grid_forget()
        self.lbl_empty_monitors.pack_forget(); self.lbl_empty_monitors.grid_forget()
        visible = [s for s in TELEMETRY_CARD_SPECS if self._enabled_monitors.get(s.key, True)]
        self.lbl_header.config(text=format_telemetry_deck_title(len(visible), len(TELEMETRY_CARD_SPECS)))
        for row in range((len(TELEMETRY_CARD_SPECS) + 1) // 2):
            self.cards_container.grid_rowconfigure(row, weight=0)
        if not visible or not self.is_studio_view:
            self.cards_container.grid_columnconfigure(0, weight=0, uniform="")
            self.cards_container.grid_columnconfigure(1, weight=0, uniform="")
            if not visible:
                self.lbl_empty_monitors.pack(fill="x", padx=6, pady=24)
            else:
                for spec in visible:
                    self.telemetry_cards[spec.key][0].pack(fill="x", padx=4, pady=3)
            self.refresh_scroll_region()
            return
        self.cards_container.grid_columnconfigure(0, weight=1, uniform="card_col")
        self.cards_container.grid_columnconfigure(1, weight=1, uniform="card_col")
        for key, row, col, span in compute_telemetry_grid_plan(visible, True):
            self.telemetry_cards[key][0].grid(row=row, column=col, columnspan=span, padx=4, pady=4, sticky="nsew")
        self.refresh_scroll_region()

    def set_compact_view(self) -> None:
        """Switch TelemetryView to Compact single-column stacked layout."""
        self.set_studio_view(False)

    def refresh_scroll_region(self) -> None:
        """Synchronize scrollregion and 5px scrollbar state after layout or tab changes."""
        if self.winfo_exists() and self.telemetry_viewport.winfo_exists():
            self.telemetry_viewport._sync_scroll_state()

    def _apply_card_format(
        self, key: str, fmt: FormattedTelemetryCard, will_not_push: bool = True,
    ) -> None:
        """Apply formatted metric readout, dual pills, sub-label, and sparkline colors."""
        _, lbl_metric, pill = self.telemetry_cards[key]
        lbl_metric.config(text=fmt.metric_text)
        pill.config(text=f" {fmt.pill_text} ", bg=fmt.pill_color)
        if fmt.temp_pill_text is not None and key in self.telemetry_temp_pills:
            self.telemetry_temp_pills[key].config(text=f" {fmt.temp_pill_text} ", bg=fmt.temp_pill_color)
        if fmt.sub_text and key in self.telemetry_subs:
            self.telemetry_subs[key].config(text=fmt.sub_text)
        if key == "net":
            return
        line_col, fill_col = resolve_sparkline_colors(fmt.pill_color, SPARKLINE_SPECS[key])
        spark = self.telemetry_sparklines[key]
        if key not in THERMAL_CARD_KEYS:
            spark.set_colors(line_col, fill_col, redraw=will_not_push)
            return
        if not are_thermals_enabled(self._last_telemetry):
            spark.is_dual = False
            spark.set_colors(line_col, fill_col, redraw=will_not_push)
            return
        t_col, t_fill = resolve_thermal_trace_colors(self._last_telemetry.get(THERMAL_TEMP_FIELDS[key]))
        t2_changed = (spark.line_color2 != t_col or spark.fill_color2 != t_fill)
        spark.set_colors(line_col, fill_col, redraw=will_not_push and not t2_changed)
        spark.set_trace2_colors(t_col, t_fill, redraw=will_not_push)

    def _push_sparklines(self, merged: Dict[str, Any], raw: Dict[str, Any]) -> None:
        """Push normalized samples to enabled sparklines whose trigger keys appear in raw."""
        for spec in TELEMETRY_CARD_SPECS:
            if not self._enabled_monitors.get(spec.key, True):
                continue
            sample = extract_sparkline_sample(spec.key, merged, raw)
            if sample is None:
                continue
            vals, max_val = sample
            spark = self.telemetry_sparklines[spec.key]
            if len(vals) == 2:
                spark.push_dual_values(vals[0], vals[1], max_val=max_val)
            else:
                spark.push_value(vals[0], max_val=max_val)

    def _refresh_enabled_cards(self, merged: Dict[str, Any], raw: Dict[str, Any], push_sparklines: bool) -> None:
        """Format and apply card text, pills, and colors for enabled monitors."""
        if self._enabled_monitors.get("cpu", True):
            cpu_trig = any(k in raw for k in SPARKLINE_SPECS["cpu"].triggers)
            cpu_fmt, self.cpu_peak = format_telemetry_cpu(merged, self.cpu_peak)
            self._apply_card_format("cpu", cpu_fmt, will_not_push=not (push_sparklines and cpu_trig))
        for spec in TELEMETRY_CARD_SPECS:
            if not self._enabled_monitors.get(spec.key, True):
                continue
            formatter = TELEMETRY_CARD_FORMATTERS.get(spec.key)
            if formatter is not None:
                has_trig = any(k in raw for k in SPARKLINE_SPECS[spec.key].triggers)
                self._apply_card_format(spec.key, formatter(merged), will_not_push=not (push_sparklines and has_trig))

    def update_telemetry(self, data: Dict[str, Any], push_sparklines: bool = True) -> None:
        """Merge incoming telemetry and update enabled cards and live sparklines."""
        if not data:
            return
        merged = merge_telemetry_snapshot(self._last_telemetry, data)
        if "monitoring_features" not in data:
            merged["monitoring_features"] = dict(self._enabled_monitors)
        self._refresh_enabled_cards(merged, data, push_sparklines)
        if push_sparklines:
            self._push_sparklines(merged, data)
