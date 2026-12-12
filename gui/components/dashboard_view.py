# -*- coding: utf-8 -*-
"""
gui.components.dashboard_view: Tab 1 Master Dashboard Cockpit View Component.
Department 05 Frontend & Desktop Engineering Compliant (Rule 28 < 350 lines).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, Callable, Dict, Optional, Tuple

from core.dashboard_actions import DashboardActionSpec
from core.monitor_power import toggle_monitor_power_off
from core.win32_dpi import is_dpi_awareness_active
from gui.components.circular_gauge import CircularCountdownGauge
from gui.components.dashboard_layout import (
    ACTION_BUTTON_SPECS, CUSTOM_ACTION_STYLE_MAP, apply_health_card_layout,
    bind_action_grid_resize, bind_eligibility_wrap, configure_dashboard_columns,
    sync_action_grid_layout, sync_dashboard_gauge_size, sync_dashboard_responsive_widgets,
    sync_eligibility_wrap,
)
from gui.components.health_summary import (
    HEALTH_CARD_SPECS, SYSTEM_CARD_FORMATTERS, ai_pill_color, format_ai_card, format_audio_card,
    format_cpu_card, format_health_tooltip, format_inactivity_card, format_net_card,
    format_process_tree_card, merge_health_telemetry,
)
from gui.components.monitoring_visibility import has_payload_metrics, resolve_view_enabled_map
from gui.components.pill_button import PillButton
from gui.components.slim_scrollbar import SlimScrollableFrame
from gui.components.status_formatter import TelemetryTooltip, render_mini_progress, render_status_pill, resolve_eligibility_banner
from gui.responsive_fonts import get_named_font
from gui.theme import (
    BG_BANNER_ELIGIBLE, BG_BASE, BG_BUTTON_BYPASS, BORDER_BANNER_ELIGIBLE, BORDER_BUTTON_BYPASS,
    BORDER_CARD, STATUS_EMERALD, STATUS_SLATE, TEXT_BUTTON_BYPASS, TEXT_PRIMARY,
)


class DashboardView(tk.Frame):
    """Tab 1 Dashboard: Advanced Luminous Windows 11 Fluent Dark monitoring cockpit."""

    def __init__(
        self, parent: tk.Widget,
        on_pause: Optional[Callable[[], None]] = None, on_snooze: Optional[Callable[[], None]] = None,
        on_toggle_monitor: Optional[Callable[[], None]] = None, on_abort: Optional[Callable[[], None]] = None,
        on_bypass_toggle: Optional[Callable[[], None]] = None, on_shutdown_now: Optional[Callable[[], None]] = None,
        on_custom_action: Optional[Callable[[], None]] = None, **kwargs: Any,
    ):
        super().__init__(parent, bg=BG_BASE, **kwargs)
        self.on_pause, self.on_snooze, self.on_toggle_monitor = on_pause, on_snooze, on_toggle_monitor
        self.on_abort, self.on_bypass_toggle, self.on_shutdown_now = on_abort, on_bypass_toggle, on_shutdown_now
        self.on_custom_action = on_custom_action
        self.is_paused, self.bypass_active, self.is_studio_view = False, False, True
        self._health_grid_cols: int = 1
        self._current_metrics: Optional[Any] = None
        self._last_telemetry: Dict[str, Any] = {}
        self._enabled_monitors: Dict[str, bool] = resolve_view_enabled_map(None)
        self._build_components()
        self.set_studio_view(True)

    def _build_components(self) -> None:
        """Instantiate layout columns, circular gauge, health cards, eligibility banner, and 2x3 pill grid."""
        self.left_col, self.right_col = tk.Frame(self, bg=BG_BASE), tk.Frame(self, bg=BG_BASE)
        self._build_gauge_card()
        self._build_health_card()
        self._build_eligibility_card()
        self._build_action_grid()
        self.update_countdown(900, 900, False)

    def _build_gauge_card(self) -> None:
        """Instantiate modular 268x268 CircularCountdownGauge and link backward compatibility aliases."""
        self.gauge_card = CircularCountdownGauge(self.left_col)
        self.canvas_gauge = self.canvas_prog = self.gauge_card.canvas
        self.lbl_clock = self.lbl_timer = self.gauge_card.lbl_clock
        self.lbl_subtitle = self.gauge_card.lbl_subtitle

    def _build_health_card(self) -> None:
        """Construct pinned health summary header, scrollable viewport, and 12 floating cards."""
        self.health_header = tk.Label(self.right_col, text="Informative Live Health Summary", font=get_named_font(self, "FONT_HEALTH_HEADER"), fg=TEXT_PRIMARY, bg=BG_BASE)
        self.health_viewport = SlimScrollableFrame(self.right_col, bg=BG_BASE, canvas_height=240)
        self.health_canvas, self.health_scrollbar, self.health_card = self.health_viewport.canvas, self.health_viewport.scrollbar, self.health_viewport.inner_frame
        self.health_cards: Dict[str, Tuple[tk.Label, tk.Canvas]] = {}
        self._health_frames: Dict[str, tk.Frame] = {}
        for spec in HEALTH_CARD_SPECS:
            card, chip, bar = self._create_floating_card(spec.label, spec.default_chip, spec.default_color, is_switch=spec.is_switch)
            self._health_frames[spec.key], self.health_cards[spec.key] = card, (chip, bar)
            setattr(self, f"chip_{spec.key}", chip); setattr(self, f"bar_{spec.key}", bar)
        self.lbl_empty_health = tk.Label(self.health_card, text="No dashboard monitors enabled.", font=get_named_font(self, "FONT_BODY"), fg=STATUS_SLATE, bg=BG_BASE, pady=24)

    def _create_floating_card(self, label_text: str, default_chip: str, chip_color: str, is_switch: bool = False) -> Tuple[tk.Frame, tk.Label, tk.Canvas]:
        """Create an independent floating health card with green checkmark badge, metric label, and mini progress pill."""
        card_bg = "#141D2C"
        font_body, font_bold = get_named_font(self, "FONT_BODY"), get_named_font(self, "FONT_BODY_BOLD")
        card = tk.Frame(self.health_card, bg=card_bg, highlightbackground=BORDER_CARD, highlightthickness=1, padx=10, pady=5)
        card.pack(fill="x", pady=2)
        left_box = tk.Frame(card, bg=card_bg); left_box.pack(side="left", anchor="w")
        tk.Label(left_box, text="✔ ", font=font_bold, fg=STATUS_EMERALD, bg=card_bg, padx=0).pack(side="left")
        tk.Label(left_box, text=label_text, font=font_body, fg=TEXT_PRIMARY, bg=card_bg, padx=0).pack(side="left")
        right_box = tk.Frame(card, bg=card_bg); right_box.pack(side="right", anchor="e")
        chip = tk.Label(right_box, text=default_chip, font=font_bold, fg=chip_color, bg=card_bg, padx=0)
        chip.pack(side="left", padx=(0, 6))
        bar = tk.Canvas(right_box, width=44, height=10, bg=card_bg, highlightthickness=0, bd=0); bar.pack(side="left")
        self._update_status_pill(bar, False, STATUS_SLATE) if is_switch else self._update_mini_bar(bar, 0.0, chip_color)
        self.health_viewport.bind_mousewheel(card)
        return card, chip, bar

    def _update_mini_bar(self, canvas: tk.Canvas, pct: float, color: str) -> None:
        render_mini_progress(canvas, pct, color)

    def _update_status_pill(self, canvas: tk.Canvas, active: bool, color: str) -> None:
        render_status_pill(canvas, active, color)

    def _build_eligibility_card(self) -> None:
        """Construct dedicated status container and luminous dynamic single-row eligibility banner."""
        self.eligibility_card = tk.Frame(self.right_col, bg=BG_BANNER_ELIGIBLE, highlightbackground=BORDER_BANNER_ELIGIBLE, highlightthickness=1, padx=12, pady=9)
        self.lbl_eligibility = tk.Label(self.eligibility_card, text="✔  System Eligible for Shutdown — No Inhibitors", font=get_named_font(self, "FONT_BODY_BOLD"), fg=BORDER_BANNER_ELIGIBLE, bg=BG_BANNER_ELIGIBLE, padx=4, pady=2, wraplength=0)
        self.lbl_eligibility.pack(fill="x", expand=True)
        bind_eligibility_wrap(self.eligibility_card, self.lbl_eligibility)
        self.tooltip = TelemetryTooltip(self.eligibility_card, self._format_tooltip_details)
        self.lbl_tooltip = TelemetryTooltip(self.lbl_eligibility, self._format_tooltip_details)

    def _format_tooltip_details(self) -> str:
        return format_health_tooltip(self._last_telemetry)

    def _build_action_grid(self) -> None:
        """Construct balanced 2x3 action grid holding exactly 6 ergonomic action pill buttons."""
        self.grid_frame = tk.Frame(self.left_col, bg=BG_BASE, highlightthickness=0, padx=2, pady=4)
        self.grid_frame.grid_columnconfigure(0, weight=5)
        self.grid_frame.grid_columnconfigure(1, weight=6); self.grid_frame.grid_columnconfigure(2, weight=6)
        self.grid_frame.grid_rowconfigure(0, weight=0); self.grid_frame.grid_rowconfigure(1, weight=0)
        pill_font = get_named_font(self, "FONT_BODY_BOLD")
        for attr, txt, cmd_name, bg, hbg, pbg, bdr, hbdr, pbdr, fg, r, c in ACTION_BUTTON_SPECS:
            btn = PillButton(
                self.grid_frame, text=txt, command=getattr(self, cmd_name), font=pill_font,
                normal_bg=bg, hover_bg=hbg, pressed_bg=pbg, border_color=bdr,
                hover_border=hbdr, pressed_border=pbdr, fg=fg, parent_bg=BG_BASE,
                width=90 if c == 0 else 110, corner_radius=11, height=40,
            )
            btn.grid(row=r, column=c, padx=2, pady=3, sticky="ew")
            setattr(self, attr, btn)
        self.btn_monitor, self.btn_cancel = self.btn_custom_action, self.btn_abort
        sync_action_grid_layout(self)
        bind_action_grid_resize(self)

    def set_compact_view(self) -> None:
        """Switch to Compact single-column stacked layout."""
        configure_dashboard_columns(self, False)

    def set_studio_view(self, is_studio: bool = True) -> None:
        """Switch between Compact stacked layout and Studio/Wide dual-column layout."""
        tier = getattr(self._current_metrics, "tier", "studio") if self._current_metrics else "studio"
        configure_dashboard_columns(self, is_studio, tier=tier)

    def _sync_eligibility_and_scroll(self, metrics: Any) -> None:
        """Refresh eligibility wrap length and health viewport scrollbar after layout reflow."""
        if hasattr(self, "eligibility_card") and hasattr(self, "lbl_eligibility"):
            w = int(self.eligibility_card.winfo_width() or metrics.width)
            sync_eligibility_wrap(self.eligibility_card, self.lbl_eligibility, container_width=w)
        if self.winfo_exists() and self.health_viewport.winfo_exists():
            self.health_viewport._sync_scroll_state()

    def apply_responsive_metrics(self, metrics: Any) -> None:
        """Apply ResponsiveMetrics breakpoint columns, gauge/pill scaling, and health reflow."""
        self._current_metrics = metrics
        new_cols = 2 if getattr(metrics, "tier", "studio") == "wide" else 1
        cols_changed = new_cols != self._health_grid_cols
        self._health_grid_cols = new_cols
        self.set_studio_view(True) if getattr(metrics, "is_studio_view", True) else self.set_compact_view()
        if cols_changed:
            visible = [self._health_frames[s.key] for s in HEALTH_CARD_SPECS if self._enabled_monitors.get(s.key, True)]
            apply_health_card_layout(self.health_card, visible, self._health_grid_cols, self.lbl_empty_health)
        sync_dashboard_responsive_widgets(
            self, metrics, get_named_font(self, "FONT_BODY_BOLD"), dpi_aware=is_dpi_awareness_active()
        )
        self._sync_eligibility_and_scroll(metrics)

    def update_countdown(self, remaining_sec: int, total_sec: int, is_paused: bool = False, idle_sec: Optional[float] = None, idle_threshold: Optional[float] = None) -> None:
        """Update circular progress arcs, digital timer clock readout, and luminous glow transitions."""
        if idle_sec is None:
            idle_sec = self._last_telemetry.get("idle_sec", self._last_telemetry.get("user_inactivity_sec"))
        if idle_threshold is None:
            idle_threshold = self._last_telemetry.get("inactivity_threshold_sec", self._last_telemetry.get("idle_threshold"))
        self.gauge_card.update_countdown(remaining_sec, total_sec, is_paused, idle_sec=idle_sec, idle_threshold=idle_threshold, state_name=self._last_telemetry.get("state"), has_user_input=self._last_telemetry.get("has_user_input"))
        self.set_pause_state(is_paused)

    def apply_monitoring_visibility(self, enabled_map: Any) -> None:
        """Show/hide floating health cards per enabled_map, reflow grid/stack, and refresh banner."""
        self._enabled_monitors = resolve_view_enabled_map(enabled_map)
        visible = [self._health_frames[s.key] for s in HEALTH_CARD_SPECS if self._enabled_monitors.get(s.key, True)]
        apply_health_card_layout(self.health_card, visible, self._health_grid_cols, self.lbl_empty_health)
        self._last_telemetry["monitoring_features"] = dict(self._enabled_monitors)
        self._refresh_health_cards(self._last_telemetry) if has_payload_metrics(self._last_telemetry) else self._recalculate_eligibility()
        if self.winfo_exists() and self.health_viewport.winfo_exists():
            self.health_viewport._sync_scroll_state()

    def _refresh_health_cards(self, data: Dict[str, Any]) -> None:
        """Refresh enabled health cards and eligibility banner from telemetry dict."""
        cpu_safe, net_idle = self._update_hw_telemetry(data)
        ai_st = self._update_ai_telemetry(data)
        self._update_audio_tree_telemetry(data)
        self._update_system_telemetry(data)
        self._update_eligibility_banner(data, cpu_safe, net_idle, ai_st)

    def update_health(self, telemetry_data: Dict[str, Any]) -> None:
        """Update live telemetry chips, mini progress pills, and dynamic eligibility banner."""
        if not telemetry_data:
            return
        merge_health_telemetry(self._last_telemetry, telemetry_data)
        if "monitoring_features" not in telemetry_data:
            self._last_telemetry["monitoring_features"] = dict(self._enabled_monitors)
        self._refresh_health_cards(self._last_telemetry)

    def _update_hw_telemetry(self, data: Dict[str, Any]) -> Tuple[bool, bool]:
        """Update enabled CPU, Network, and User Inactivity telemetry indicators."""
        cpu_safe, net_idle = True, True
        if self._enabled_monitors.get("cpu", True):
            cpu_txt, cpu_col, cpu_pct, cpu_safe = format_cpu_card(data)
            self.chip_cpu.config(text=cpu_txt, fg=cpu_col); self._update_mini_bar(self.bar_cpu, cpu_pct, cpu_col)
        if self._enabled_monitors.get("net", True):
            net_txt, net_col, net_pct, net_idle = format_net_card(data)
            self.chip_net.config(text=net_txt, fg=net_col); self._update_mini_bar(self.bar_net, net_pct, net_col)
        inact_txt, inact_col, inact_pct = format_inactivity_card(data)
        self.chip_inactivity.config(text=inact_txt, fg=inact_col); self._update_mini_bar(self.bar_inactivity, inact_pct, inact_col)
        return cpu_safe, net_idle

    def _update_ai_telemetry(self, data: Dict[str, Any]) -> str:
        """Update Antigravity AI Engine status chip and indicator pill when enabled."""
        if not self._enabled_monitors.get("ai", True):
            return "READY"
        text, chip_color, dot_active, ai_st = format_ai_card(data)
        self.chip_ai.config(text=text, fg=chip_color)
        self._update_status_pill(self.bar_ai, dot_active, ai_pill_color(chip_color, dot_active))
        return ai_st

    def _update_audio_tree_telemetry(self, data: Dict[str, Any]) -> None:
        """Update Audio Stream and Process Tree telemetry chips and status pills when enabled."""
        if self._enabled_monitors.get("audio", True):
            audio_txt, audio_col, audio_active = format_audio_card(data)
            self.chip_audio.config(text=audio_txt, fg=audio_col); self._update_status_pill(self.bar_audio, audio_active, audio_col)
        if self._enabled_monitors.get("tree", True):
            tree_txt, tree_col, tree_active = format_process_tree_card(data)
            self.chip_tree.config(text=tree_txt, fg=tree_col); self._update_status_pill(self.bar_tree, tree_active, tree_col)

    def _update_system_telemetry(self, data: Dict[str, Any]) -> None:
        """Update enabled RAM, Disk, GPU, iGPU, Battery, and Uptime floating health cards."""
        for key, formatter in SYSTEM_CARD_FORMATTERS.items():
            if not self._enabled_monitors.get(key, True):
                continue
            chip, bar = self.health_cards[key]
            text, color, val = formatter(data)
            chip.config(text=text, fg=color)
            self._update_status_pill(bar, bool(val), color) if (key == "uptime" or isinstance(val, bool)) else self._update_mini_bar(bar, float(val), color)

    def _update_eligibility_banner(self, telemetry_data: Dict[str, Any], cpu_safe: bool, net_idle: bool, ai_st: str) -> None:
        """Update eligibility banner text, icon, border glow, and container background via status_formatter."""
        if not hasattr(self, "lbl_eligibility"):
            return
        text, fg, bg, border = resolve_eligibility_banner(telemetry_data, self.bypass_active, cpu_safe, net_idle, ai_st)
        self.eligibility_card.config(bg=bg, highlightbackground=border)
        self.lbl_eligibility.config(text=text, fg=fg, bg=bg)

    def _recalculate_eligibility(self) -> None:
        """Recalculate eligibility banner from last known telemetry state."""
        cpu_safe = format_cpu_card(self._last_telemetry)[3] if self._enabled_monitors.get("cpu", True) else True
        net_idle = format_net_card(self._last_telemetry)[3] if self._enabled_monitors.get("net", True) else True
        ai_st = format_ai_card(self._last_telemetry)[3] if self._enabled_monitors.get("ai", True) else "READY"
        self._update_eligibility_banner(self._last_telemetry, cpu_safe, net_idle, ai_st)

    def _sync_action_grid_and_gauge(self) -> None:
        """Reflow action pills and re-clamp gauge if grid_frame layout state changed."""
        gf = getattr(self, "grid_frame", None)
        prev_state = getattr(gf, "_action_grid_state", None)
        sync_action_grid_layout(self)
        if getattr(gf, "_action_grid_state", None) != prev_state:
            if self.winfo_exists():
                self.update_idletasks()
            sync_dashboard_gauge_size(self)

    def set_pause_state(self, is_paused: bool, is_idle: bool = False) -> None:
        """Update pause button text, internal flag, and synced eligibility banner."""
        self.is_paused = is_paused
        self.btn_pause.config(text="▶ Resume" if is_paused else "|| Pause")
        self._sync_action_grid_and_gauge()
        if self._last_telemetry:
            self._last_telemetry["is_paused"] = is_paused
            self._recalculate_eligibility()

    def set_bypass_state(self, active: bool) -> None:
        """Update bypass button highlight, text state, and eligibility badge."""
        self.bypass_active = active
        bg_col, hov_col, prs_col = ("#103540", "#184D5D", "#0B252E") if active else (BG_BUTTON_BYPASS, "#1A3542", "#0D1C22")
        self.btn_bypass.set_colors(normal_bg=bg_col, hover_bg=hov_col, pressed_bg=prs_col, border_color=BORDER_BUTTON_BYPASS, hover_border="#22D3EE", pressed_border="#0891B2", fg=TEXT_BUTTON_BYPASS)
        self.btn_bypass.config(text="🛡 Bypass: ON" if active else "🛡 Bypass Blocks")
        self._sync_action_grid_and_gauge()
        self._recalculate_eligibility()

    def set_custom_action(self, spec: DashboardActionSpec, active: bool = False) -> None:
        """Update the dynamic 3rd dashboard button's label, style, and active state."""
        btn = getattr(self, "btn_custom_action", None)
        if btn is None:
            return
        palette = CUSTOM_ACTION_STYLE_MAP["success"] if active else CUSTOM_ACTION_STYLE_MAP.get(spec.style_token, CUSTOM_ACTION_STYLE_MAP["accent"])
        btn.configure(text=f"{spec.button_text} (ON)" if active else spec.button_text)
        btn.set_colors(*palette)
        self._sync_action_grid_and_gauge()

    def _handle_pause(self) -> None:
        if self.on_pause: self.on_pause()
    def _handle_snooze(self) -> None:
        if self.on_snooze: self.on_snooze()
    def _handle_toggle_monitor(self) -> None:
        if self.on_custom_action: self.on_custom_action()
        elif self.on_toggle_monitor: self.on_toggle_monitor()
        else: toggle_monitor_power_off()
    def _handle_abort(self) -> None:
        if self.on_abort: self.on_abort()
    def _handle_bypass_toggle(self) -> None:
        if self.on_bypass_toggle: self.on_bypass_toggle()
        else: self.set_bypass_state(not self.bypass_active)
    def _handle_shutdown_now(self) -> None:
        if self.on_shutdown_now: self.on_shutdown_now()
