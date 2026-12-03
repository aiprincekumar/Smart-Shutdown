# -*- coding: utf-8 -*-
"""
gui.components.dashboard_view: Tab 1 Master Dashboard Cockpit View Component.
Department 05 Frontend & Desktop Engineering Compliant (Rule 28 < 350 lines).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, Callable, Dict, Optional, Tuple

from gui.theme import (
    BG_BASE, BORDER_CARD, BG_BUTTON_ABORT, BORDER_BUTTON_ABORT, TEXT_BUTTON_ABORT,
    BG_BUTTON_BYPASS, BORDER_BUTTON_BYPASS, TEXT_BUTTON_BYPASS, BG_BUTTON_SHUTDOWN,
    BORDER_BUTTON_SHUTDOWN, TEXT_BUTTON_SHUTDOWN, BG_BANNER_ELIGIBLE, BORDER_BANNER_ELIGIBLE,
    STATUS_EMERALD, STATUS_SLATE, TEXT_PRIMARY, FONT_BODY, FONT_BODY_BOLD, FONT_HEALTH_HEADER,
)
from core.dashboard_actions import DashboardActionSpec
from core.monitor_power import toggle_monitor_power_off
from gui.components.pill_button import PillButton
from gui.components.circular_gauge import CircularCountdownGauge
from gui.components.slim_scrollbar import SlimScrollableFrame
from gui.components.health_summary import (
    HEALTH_CARD_SPECS, SYSTEM_CARD_FORMATTERS, ai_pill_color, format_ai_card, format_audio_card,
    format_cpu_card, format_health_tooltip, format_inactivity_card, format_net_card,
    format_process_tree_card, merge_health_telemetry,
)
from gui.components.monitoring_visibility import has_payload_metrics, resolve_view_enabled_map
from gui.components.status_formatter import resolve_eligibility_banner, render_mini_progress, render_status_pill, TelemetryTooltip


class DashboardView(tk.Frame):
    """Tab 1 Dashboard: Advanced Luminous Windows 11 Fluent Dark monitoring cockpit."""

    def __init__(
        self, parent: tk.Widget,
        on_pause: Optional[Callable[[], None]] = None,
        on_snooze: Optional[Callable[[], None]] = None,
        on_toggle_monitor: Optional[Callable[[], None]] = None,
        on_abort: Optional[Callable[[], None]] = None,
        on_bypass_toggle: Optional[Callable[[], None]] = None,
        on_shutdown_now: Optional[Callable[[], None]] = None,
        on_custom_action: Optional[Callable[[], None]] = None,
        **kwargs: Any,
    ):
        super().__init__(parent, bg=BG_BASE, **kwargs)
        self.on_pause, self.on_snooze, self.on_toggle_monitor = on_pause, on_snooze, on_toggle_monitor
        self.on_abort, self.on_bypass_toggle, self.on_shutdown_now = on_abort, on_bypass_toggle, on_shutdown_now
        self.on_custom_action = on_custom_action
        self.is_paused = False
        self.bypass_active = False
        self.is_studio_view = True
        self._last_telemetry: Dict[str, Any] = {}
        self._enabled_monitors: Dict[str, bool] = resolve_view_enabled_map(None)
        self._build_components()
        self.set_studio_view(True)

    def _build_components(self) -> None:
        """Instantiate layout columns, circular gauge, health cards, eligibility banner, and 2x3 pill grid."""
        self.left_col = tk.Frame(self, bg=BG_BASE)
        self.right_col = tk.Frame(self, bg=BG_BASE)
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
        self.health_header = tk.Label(self.right_col, text="Informative Live Health Summary", font=FONT_HEALTH_HEADER, fg=TEXT_PRIMARY, bg=BG_BASE)
        self.health_viewport = SlimScrollableFrame(self.right_col, bg=BG_BASE, canvas_height=240)
        self.health_canvas = self.health_viewport.canvas
        self.health_scrollbar = self.health_viewport.scrollbar
        self.health_card = self.health_viewport.inner_frame
        self.health_cards: Dict[str, Tuple[tk.Label, tk.Canvas]] = {}
        self._health_frames: Dict[str, tk.Frame] = {}
        for spec in HEALTH_CARD_SPECS:
            card, chip, bar = self._create_floating_card(spec.label, spec.default_chip, spec.default_color, is_switch=spec.is_switch)
            self._health_frames[spec.key] = card
            self.health_cards[spec.key] = (chip, bar)
            setattr(self, f"chip_{spec.key}", chip)
            setattr(self, f"bar_{spec.key}", bar)
        self.lbl_empty_health = tk.Label(self.health_card, text="No dashboard monitors enabled.", font=FONT_BODY, fg=STATUS_SLATE, bg=BG_BASE, pady=24)

    def _create_floating_card(self, label_text: str, default_chip: str, chip_color: str, is_switch: bool = False) -> Tuple[tk.Frame, tk.Label, tk.Canvas]:
        """Create an independent floating health card with green checkmark badge, metric label, and mini progress pill."""
        card_bg = "#141D2C"
        card = tk.Frame(self.health_card, bg=card_bg, highlightbackground=BORDER_CARD, highlightthickness=1, padx=10, pady=5)
        card.pack(fill="x", pady=2)
        left_box = tk.Frame(card, bg=card_bg)
        left_box.pack(side="left", anchor="w")
        tk.Label(left_box, text="✔ ", font=FONT_BODY_BOLD, fg=STATUS_EMERALD, bg=card_bg, padx=0).pack(side="left")
        tk.Label(left_box, text=label_text, font=FONT_BODY, fg=TEXT_PRIMARY, bg=card_bg, padx=0).pack(side="left")
        right_box = tk.Frame(card, bg=card_bg)
        right_box.pack(side="right", anchor="e")
        chip = tk.Label(right_box, text=default_chip, font=FONT_BODY_BOLD, fg=chip_color, bg=card_bg, padx=0)
        chip.pack(side="left", padx=(0, 6))
        bar = tk.Canvas(right_box, width=44, height=10, bg=card_bg, highlightthickness=0, bd=0)
        bar.pack(side="left")
        if is_switch: self._update_status_pill(bar, False, STATUS_SLATE)
        else: self._update_mini_bar(bar, 0.0, chip_color)
        self.health_viewport.bind_mousewheel(card)
        return card, chip, bar

    def _update_mini_bar(self, canvas: tk.Canvas, pct: float, color: str) -> None:
        render_mini_progress(canvas, pct, color)

    def _update_status_pill(self, canvas: tk.Canvas, active: bool, color: str) -> None:
        render_status_pill(canvas, active, color)

    def _build_eligibility_card(self) -> None:
        """Construct dedicated status container and luminous dynamic single-row eligibility banner."""
        self.eligibility_card = tk.Frame(self.right_col, bg=BG_BANNER_ELIGIBLE, highlightbackground=BORDER_BANNER_ELIGIBLE, highlightthickness=1, padx=12, pady=9)
        self.lbl_eligibility = tk.Label(self.eligibility_card, text="✔  System Eligible for Shutdown — No Inhibitors", font=FONT_BODY_BOLD, fg=BORDER_BANNER_ELIGIBLE, bg=BG_BANNER_ELIGIBLE, padx=4, pady=2, wraplength=0)
        self.lbl_eligibility.pack(fill="x", expand=True)
        self.tooltip = TelemetryTooltip(self.eligibility_card, self._format_tooltip_details)
        self.lbl_tooltip = TelemetryTooltip(self.lbl_eligibility, self._format_tooltip_details)

    def _format_tooltip_details(self) -> str:
        return format_health_tooltip(self._last_telemetry)

    def _build_action_grid(self) -> None:
        """Construct balanced 2x3 action grid holding exactly 6 ergonomic action pill buttons."""
        self.grid_frame = tk.Frame(self.left_col, bg=BG_BASE, highlightthickness=0, padx=2, pady=4)
        self.grid_frame.grid_columnconfigure(0, weight=5)
        self.grid_frame.grid_columnconfigure(1, weight=6)
        self.grid_frame.grid_columnconfigure(2, weight=6)
        self.grid_frame.grid_rowconfigure(0, weight=0)
        self.grid_frame.grid_rowconfigure(1, weight=0)

        btn_specs = [
            ("btn_pause", "|| Pause", self._handle_pause, "#1F2A3C", "#2A3950", "#151D2B", "#3E5272", "#5B78A3", "#344663", "#FFFFFF", 0, 0),
            ("btn_snooze", "zᶻ +15m Snooze", self._handle_snooze, "#1F2A3C", "#2A3950", "#151D2B", "#3E5272", "#5B78A3", "#344663", "#FFFFFF", 0, 1),
            ("btn_custom_action", "⏯ Toggle Monitor", self._handle_toggle_monitor, "#1F2A3C", "#2A3950", "#151D2B", "#3E5272", "#5B78A3", "#344663", "#FFFFFF", 0, 2),
            ("btn_abort", "✕ Abort", self._handle_abort, BG_BUTTON_ABORT, "#352920", "#181310", BORDER_BUTTON_ABORT, "#F59E0B", "#D97706", TEXT_BUTTON_ABORT, 1, 0),
            ("btn_bypass", "🛡 Bypass Blocks", self._handle_bypass_toggle, BG_BUTTON_BYPASS, "#1A3542", "#0D1C22", BORDER_BUTTON_BYPASS, "#22D3EE", "#0891B2", TEXT_BUTTON_BYPASS, 1, 1),
            ("btn_shutdown", "⚡ Shutdown Now", self._handle_shutdown_now, BG_BUTTON_SHUTDOWN, "#451A20", "#200D10", BORDER_BUTTON_SHUTDOWN, "#F87171", "#EF4444", TEXT_BUTTON_SHUTDOWN, 1, 2),
        ]
        for attr, txt, cmd, bg, hbg, pbg, bdr, hbdr, pbdr, fg, r, c in btn_specs:
            btn_w = 90 if c == 0 else 110
            btn = PillButton(
                self.grid_frame, text=txt, command=cmd, normal_bg=bg, hover_bg=hbg, pressed_bg=pbg,
                border_color=bdr, hover_border=hbdr, pressed_border=pbdr, fg=fg, parent_bg=BG_BASE, width=btn_w, corner_radius=11, height=40,
            )
            btn.grid(row=r, column=c, padx=2, pady=3, sticky="ew")
            setattr(self, attr, btn)

        self.btn_monitor = self.btn_custom_action
        self.btn_cancel = self.btn_abort

    def _clear_layout_bindings(self) -> None:
        """Clear geometry managers for columns and child cards before layout switch."""
        for col in (self.left_col, self.right_col):
            col.pack_forget()
            col.grid_forget()
        for w in (self.gauge_card, self.grid_frame, self.health_header, self.health_viewport):
            w.pack_forget()
        if hasattr(self, "eligibility_card"):
            self.eligibility_card.pack_forget()

    def _pack_right_column(self, fill: str, expand: bool) -> None:
        """Pack pinned health header, scrollable viewport, and bottom eligibility banner."""
        self.health_header.pack(anchor="w", pady=(0, 4))
        self.health_viewport.pack(fill=fill, expand=expand, pady=(0, 4))
        if hasattr(self, "eligibility_card"):
            self.eligibility_card.pack(fill="x", pady=(4, 0))

    def set_compact_view(self) -> None:
        """Switch to Compact single-column stacked layout."""
        self.is_studio_view = False
        self._clear_layout_bindings()
        self.grid_columnconfigure(0, weight=0, uniform="")
        self.grid_columnconfigure(1, weight=0, uniform="")
        self.grid_rowconfigure(0, weight=0)
        self.left_col.pack(side="top", fill="x", padx=4, pady=(2, 4))
        self.right_col.pack(side="top", fill="x", padx=4, pady=4)
        self.gauge_card.pack(fill="x", pady=(0, 4))
        self.grid_frame.pack(fill="x", pady=(4, 0))
        self._pack_right_column("x", False)

    def set_studio_view(self, is_studio: bool = True) -> None:
        """Switch between Compact stacked layout and Studio dual-column layout."""
        if not is_studio:
            self.set_compact_view()
            return
        self.is_studio_view = True
        self._clear_layout_bindings()
        self.grid_columnconfigure(0, weight=1, uniform="studio_col")
        self.grid_columnconfigure(1, weight=1, uniform="studio_col")
        self.grid_rowconfigure(0, weight=1)
        self.left_col.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=4)
        self.right_col.grid(row=0, column=1, sticky="nsew", padx=(4, 8), pady=4)
        self.gauge_card.pack(fill="both", expand=True, pady=(0, 4))
        self.grid_frame.pack(fill="x", expand=False, pady=(4, 0))
        self._pack_right_column("both", True)

    def update_countdown(self, remaining_sec: int, total_sec: int, is_paused: bool = False, idle_sec: Optional[float] = None, idle_threshold: Optional[float] = None) -> None:
        """Update circular progress arcs, digital timer clock readout, and luminous glow transitions."""
        if idle_sec is None:
            idle_sec = self._last_telemetry.get("idle_sec", self._last_telemetry.get("user_inactivity_sec"))
        if idle_threshold is None:
            idle_threshold = self._last_telemetry.get("inactivity_threshold_sec", self._last_telemetry.get("idle_threshold"))
        self.gauge_card.update_countdown(remaining_sec, total_sec, is_paused, idle_sec=idle_sec, idle_threshold=idle_threshold, state_name=self._last_telemetry.get("state"), has_user_input=self._last_telemetry.get("has_user_input"))
        self.set_pause_state(is_paused)

    def apply_monitoring_visibility(self, enabled_map: Any) -> None:
        """Show/hide floating health cards per enabled_map, reflow stack, and refresh banner."""
        self._enabled_monitors = resolve_view_enabled_map(enabled_map)
        for frame in self._health_frames.values():
            frame.pack_forget()
        self.lbl_empty_health.pack_forget()
        visible = [self._health_frames[s.key] for s in HEALTH_CARD_SPECS if self._enabled_monitors.get(s.key, True)]
        for frame in visible:
            frame.pack(fill="x", pady=2)
        if not visible:
            self.lbl_empty_health.pack(fill="x", padx=8, pady=24)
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
            if key == "uptime" or isinstance(val, bool): self._update_status_pill(bar, bool(val), color)
            else: self._update_mini_bar(bar, float(val), color)

    def _update_eligibility_banner(self, telemetry_data: Dict[str, Any], cpu_safe: bool, net_idle: bool, ai_st: str) -> None:
        """Update eligibility banner text, icon, border glow, and container background via status_formatter."""
        if not hasattr(self, "lbl_eligibility"): return
        text, fg, bg, border = resolve_eligibility_banner(telemetry_data, self.bypass_active, cpu_safe, net_idle, ai_st)
        self.eligibility_card.config(bg=bg, highlightbackground=border)
        self.lbl_eligibility.config(text=text, fg=fg, bg=bg)

    def _recalculate_eligibility(self) -> None:
        """Recalculate eligibility banner from last known telemetry state."""
        cpu_safe = format_cpu_card(self._last_telemetry)[3] if self._enabled_monitors.get("cpu", True) else True
        net_idle = format_net_card(self._last_telemetry)[3] if self._enabled_monitors.get("net", True) else True
        ai_st = format_ai_card(self._last_telemetry)[3] if self._enabled_monitors.get("ai", True) else "READY"
        self._update_eligibility_banner(self._last_telemetry, cpu_safe, net_idle, ai_st)

    def set_pause_state(self, is_paused: bool, is_idle: bool = False) -> None:
        """Update pause button text, internal flag, and synced eligibility banner."""
        self.is_paused = is_paused
        self.btn_pause.config(text="▶ Resume" if is_paused else "|| Pause")
        if self._last_telemetry:
            self._last_telemetry["is_paused"] = is_paused
            self._recalculate_eligibility()

    def set_bypass_state(self, active: bool) -> None:
        """Update bypass button highlight, text state, and eligibility badge."""
        self.bypass_active = active
        bg_col = "#103540" if active else BG_BUTTON_BYPASS
        hov_col = "#184D5D" if active else "#1A3542"
        prs_col = "#0B252E" if active else "#0D1C22"
        self.btn_bypass.set_colors(normal_bg=bg_col, hover_bg=hov_col, pressed_bg=prs_col, border_color=BORDER_BUTTON_BYPASS, hover_border="#22D3EE", pressed_border="#0891B2", fg=TEXT_BUTTON_BYPASS)
        self.btn_bypass.config(text="🛡 Bypass: ON" if active else "🛡 Bypass Blocks")
        self._recalculate_eligibility()

    def set_custom_action(self, spec: DashboardActionSpec, active: bool = False) -> None:
        """Update the dynamic 3rd dashboard button's label, style, and active state."""
        btn = getattr(self, "btn_custom_action", None)
        if btn is None:
            return
        style_map = {
            "accent": ("#1F2A3C", "#2A3950", "#151D2B", "#3E5272", "#5B78A3", "#344663", "#FFFFFF"),
            "neutral": ("#1F2A3C", "#2A3950", "#151D2B", "#3E5272", "#5B78A3", "#344663", "#FFFFFF"),
            "info": ("#162A38", "#1F3B4D", "#101E28", "#2E5B78", "#38BDF8", "#0284C7", "#E0F2FE"),
            "warning": ("#2C2217", "#3D2F20", "#1C150E", "#78532A", "#F59E0B", "#D97706", "#FEF3C7"),
            "danger": ("#33181C", "#451A20", "#200D10", "#7F2A35", "#F87171", "#EF4444", "#FEE2E2"),
            "success": ("#142C24", "#1A3D31", "#0E1F19", "#28644F", "#34D399", "#10B981", "#D1FAE5"),
        }
        palette = style_map["success"] if active else style_map.get(spec.style_token, style_map["accent"])
        btn.configure(text=f"{spec.button_text} (ON)" if active else spec.button_text)
        btn.set_colors(*palette)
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
