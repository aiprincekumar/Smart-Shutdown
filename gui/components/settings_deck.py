# -*- coding: utf-8 -*-
"""
gui.components.settings_deck: Collapsible / Embedded Settings Panel.
Provides sliders for timing parameters, waiting mode selection, presets, and save actions.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from dataclasses import dataclass
import tkinter as tk
from typing import Any, Callable, Optional, Tuple

from core.dashboard_actions import DEFAULT_DASHBOARD_ACTION
from core.feature_registry import DEFAULT_FEATURES_ENABLED
from core.models import DEFAULT_SIMULATION_SECONDS
from core.monitoring_registry import DEFAULT_MONITORING_FEATURES
from gui.components.modern_slider import ModernSlider, SliderSpec, SliderStyle, format_slider_value
from gui.components.settings_card_builders import bind_slider_label
from gui.settings_window import SettingsConfig
from gui.theme import (
    ACCENT_BLUE, ACCENT_CYAN, ACCENT_HOVER, BG_SUBSURFACE, BG_SURFACE,
    BORDER_COLOR, BORDER_MUTED, FONT_BADGE, FONT_BODY, FONT_BODY_BOLD,
    FONT_SUBHEADER, SLIDER_PILL_BG, SLIDER_PILL_BORDER,
    TEXT_MUTED, TEXT_PRIMARY, TEXT_SECONDARY,
)


@dataclass(frozen=True)
class _DeckSliderSpec:
    """Grid and numeric configuration for a compact SettingsDeck slider row."""

    var_attr: str
    lbl_attr: str
    cfg_attr: str
    row: int
    col: int
    label: str
    from_: int
    to_: int
    unit: str
    step: float = 1.0
    page_step: Optional[float] = None
    resolution: float = 1.0
    default_value: Optional[float] = None


_DECK_SLIDER_SPECS: Tuple[_DeckSliderSpec, ...] = (
    _DeckSliderSpec("var_inactivity", "lbl_inactivity", "user_inactivity_sec", 0, 0, "User Inactivity (10-300s):", 10, 300, "s", 5, 30, 1, 60),
    _DeckSliderSpec("var_recheck", "lbl_recheck", "ai_recheck_interval_min", 0, 1, "AI Recheck Interval (1-30m):", 1, 30, "m", 1, 5, 1, 5),
    _DeckSliderSpec("var_timer", "lbl_timer", "master_shutdown_timer_min", 1, 0, "Master Shutdown Timer (1-60m):", 1, 60, "m", 1, 5, 1, 15),
    _DeckSliderSpec("var_close_win", "lbl_close_win", "pre_shutdown_close_window_sec", 1, 1, "Pre-Shutdown Close Window (10-120s):", 10, 120, "s", 5, 15, 1, 30),
    _DeckSliderSpec("var_hybrid", "lbl_hybrid", "waiting_hybrid_timeout_min", 2, 0, "Hybrid Prompt Timeout (1-60m):", 1, 60, "m", 1, 5, 1, 10),
)


class SettingsDeck(tk.Frame):
    """Embedded settings panel with 5 sliders, waiting mode, presets, and save action."""

    def __init__(self, parent: tk.Widget, config: Optional[SettingsConfig] = None, on_save: Optional[Callable[[SettingsConfig], None]] = None, **kwargs: Any):
        super().__init__(parent, bg=BG_SURFACE, highlightbackground=BORDER_COLOR, highlightthickness=1, padx=12, pady=10, **kwargs)
        self.config = config or SettingsConfig()
        self.config.clamp()
        self.on_save_callback = on_save
        self._hybrid_slider: Optional[ModernSlider] = None
        self._hybrid_title: Optional[tk.Label] = None
        self._build_ui()
        self.load_config(self.config)

    def _build_ui(self) -> None:
        """Construct the settings sliders, radio buttons, and action buttons."""
        tk.Label(self, text="⚙️ Smart Shutdown Timers & Automation Governance", bg=BG_SURFACE, fg=TEXT_PRIMARY, font=FONT_SUBHEADER).pack(anchor="w", pady=(0, 8))
        self._build_sliders_grid()
        self._build_action_row()

    def _build_sliders_grid(self) -> None:
        """Construct the 5 timing sliders and waiting policy radio selector."""
        grid_frame = tk.Frame(self, bg=BG_SURFACE)
        grid_frame.pack(fill="x", expand=True)
        grid_frame.columnconfigure(0, weight=1)
        grid_frame.columnconfigure(1, weight=1)
        for spec in _DECK_SLIDER_SPECS:
            var = tk.IntVar(value=getattr(self.config, spec.cfg_attr))
            setattr(self, spec.var_attr, var)
            lbl_val, slider = self._create_slider_row(grid_frame, spec, var)
            setattr(self, spec.lbl_attr, lbl_val)
            if spec.cfg_attr == "waiting_hybrid_timeout_min":
                self._hybrid_slider = slider
        self._build_waiting_mode_radios(grid_frame)

    def _build_waiting_mode_radios(self, grid_frame: tk.Frame) -> None:
        """Construct the Waiting Gate Policy radio button selector."""
        self.var_mode = tk.StringVar(value=self.config.waiting_mode)
        mode_frame = tk.Frame(grid_frame, bg=BG_SURFACE)
        mode_frame.grid(row=2, column=1, sticky="w", padx=6, pady=4)
        tk.Label(mode_frame, text="Waiting Gate Policy:", bg=BG_SURFACE, fg=TEXT_SECONDARY, font=FONT_BODY).pack(anchor="w")
        r_box = tk.Frame(mode_frame, bg=BG_SURFACE)
        r_box.pack(anchor="w", pady=(2, 0))
        for label, mode in (("Hybrid", "Hybrid"), ("Fixed Timer", "Timer"), ("Unlimited", "Unlimited")):
            tk.Radiobutton(
                r_box, text=label, variable=self.var_mode, value=mode,
                bg=BG_SURFACE, fg=TEXT_PRIMARY, selectcolor=BG_SUBSURFACE,
                activebackground=BG_SURFACE, activeforeground=TEXT_PRIMARY, font=FONT_BODY,
            ).pack(side="left", padx=3)
        trace_id = self.var_mode.trace_add("write", lambda *_: self._sync_waiting_mode())
        self.bind("<Destroy>", lambda e: self._remove_mode_trace(e, trace_id), add="+")

    def _remove_mode_trace(self, event: tk.Event, trace_id: str) -> None:
        """Safely detach var_mode trace when SettingsDeck is destroyed."""
        if event.widget is self:
            try:
                self.var_mode.trace_remove("write", trace_id)
            except tk.TclError:
                pass

    def _sync_waiting_mode(self) -> None:
        """Disable and dim Hybrid Prompt Timeout controls when mode is Unlimited."""
        slider = self._hybrid_slider
        lbl = getattr(self, "lbl_hybrid", None)
        if slider is None or lbl is None:
            return
        unlimited = str(self.var_mode.get()) == "Unlimited"
        try:
            if not (slider.winfo_exists() and lbl.winfo_exists()):
                return
            slider.set_state("disabled" if unlimited else "normal")
            if self._hybrid_title is not None and self._hybrid_title.winfo_exists():
                self._hybrid_title.config(fg=TEXT_MUTED if unlimited else TEXT_SECONDARY)
            lbl.config(
                fg=TEXT_MUTED if unlimited else ACCENT_CYAN,
                bg=BG_SUBSURFACE if unlimited else SLIDER_PILL_BG,
                highlightbackground=BORDER_MUTED if unlimited else SLIDER_PILL_BORDER,
            )
        except tk.TclError:
            pass

    def _build_action_row(self) -> None:
        """Construct quick preset buttons and Save/Reset action buttons."""
        action_row = tk.Frame(self, bg=BG_SURFACE)
        action_row.pack(fill="x", pady=(10, 0))
        tk.Label(action_row, text="Presets:", bg=BG_SURFACE, fg=TEXT_SECONDARY, font=FONT_BODY).pack(side="left", padx=(0, 4))
        for text, preset in (
            ("30s Test", (10, 1, 1, 10, 1, "Hybrid")),
            ("5m Std", (60, 5, 5, 30, 5, "Hybrid")),
            ("15m Prod", (60, 5, 15, 30, 10, "Hybrid")),
        ):
            tk.Button(
                action_row, text=text, bg=BG_SUBSURFACE, fg=TEXT_PRIMARY,
                activebackground=BORDER_COLOR, activeforeground=TEXT_PRIMARY,
                relief="flat", font=FONT_BODY, padx=6, pady=2,
                command=lambda p=preset: self._apply_preset(p),
            ).pack(side="left", padx=2)
        self.btn_save = tk.Button(
            action_row, text="💾 Save Settings", bg=ACCENT_BLUE, fg=TEXT_PRIMARY,
            activebackground=ACCENT_HOVER, activeforeground=TEXT_PRIMARY,
            relief="flat", font=FONT_BODY_BOLD, padx=10, pady=2, command=self._on_save_clicked,
        )
        self.btn_save.pack(side="right", padx=(4, 0))
        tk.Button(
            action_row, text="↺ Reset", bg=BG_SUBSURFACE, fg=TEXT_PRIMARY,
            activebackground=BORDER_COLOR, activeforeground=TEXT_PRIMARY,
            relief="flat", font=FONT_BODY, padx=8, pady=2, command=self._on_reset_clicked,
        ).pack(side="right", padx=2)

    def _create_slider_row(self, parent: tk.Widget, spec: _DeckSliderSpec, var: tk.IntVar) -> Tuple[tk.Label, ModernSlider]:
        """Build a compact ModernSlider row with an accent value pill badge."""
        frame = tk.Frame(parent, bg=BG_SURFACE)
        frame.grid(row=spec.row, column=spec.col, sticky="nsew", padx=6, pady=4)
        header = tk.Frame(frame, bg=BG_SURFACE)
        header.pack(fill="x")
        title_lbl = tk.Label(header, text=spec.label, bg=BG_SURFACE, fg=TEXT_SECONDARY, font=FONT_BODY)
        title_lbl.pack(side="left")
        if spec.cfg_attr == "waiting_hybrid_timeout_min":
            self._hybrid_title = title_lbl
        lbl_val = tk.Label(
            header, text=format_slider_value(var.get(), spec.unit, False),
            font=FONT_BADGE, fg=ACCENT_CYAN, bg=SLIDER_PILL_BG,
            highlightbackground=SLIDER_PILL_BORDER, highlightthickness=1, padx=8, pady=1,
        )
        lbl_val.pack(side="right")
        slider = ModernSlider(
            frame,
            SliderSpec(var, spec.from_, spec.to_, spec.unit, spec.step, spec.page_step, spec.resolution, default_value=spec.default_value),
            SliderStyle(bg=BG_SURFACE, show_range_labels=True, compact=True),
        )
        slider.pack(fill="x", pady=(4, 0))
        bind_slider_label(var, lbl_val, spec.unit, False)
        return lbl_val, slider

    def _apply_preset(self, preset: Tuple[int, int, int, int, int, str]) -> None:
        """Apply predefined timing preset values."""
        inact, rchk, tmr, cls_win, hyb, mode = preset
        self.var_inactivity.set(inact)
        self.var_recheck.set(rchk)
        self.var_timer.set(tmr)
        self.var_close_win.set(cls_win)
        self.var_hybrid.set(hyb)
        self.var_mode.set(mode)
        self._sync_waiting_mode()

    def _on_reset_clicked(self) -> None:
        """Restore factory defaults."""
        self.load_config(SettingsConfig())

    def _on_save_clicked(self) -> None:
        """Harvest inputs and fire save callback."""
        cfg = self.get_config()
        if self.on_save_callback:
            self.on_save_callback(cfg)

    def load_config(self, cfg: SettingsConfig) -> None:
        """Synchronize inputs with an existing SettingsConfig instance."""
        self.config = cfg
        self.config.clamp()
        self._apply_preset((
            cfg.user_inactivity_sec, cfg.ai_recheck_interval_min, cfg.master_shutdown_timer_min,
            cfg.pre_shutdown_close_window_sec, cfg.waiting_hybrid_timeout_min, cfg.waiting_mode,
        ))

    def get_config(self) -> SettingsConfig:
        """Construct a validated SettingsConfig from UI values while preserving hidden flags."""
        c = self.config
        cfg = SettingsConfig(
            user_inactivity_sec=self.var_inactivity.get(),
            ai_recheck_interval_min=self.var_recheck.get(),
            master_shutdown_timer_min=self.var_timer.get(),
            pre_shutdown_close_window_sec=self.var_close_win.get(),
            waiting_mode=self.var_mode.get(),
            waiting_hybrid_timeout_min=self.var_hybrid.get(),
            cpu_threshold_pct=getattr(c, "cpu_threshold_pct", 15.0),
            network_threshold_kb=getattr(c, "network_threshold_kb", 50.0),
            audio_inhibit_enabled=getattr(c, "audio_inhibit_enabled", True),
            start_with_windows=getattr(c, "start_with_windows", False),
            startup_launch_mode=getattr(c, "startup_launch_mode", "tray"),
            startup_hud_style=getattr(c, "startup_hud_style", "circle_mini"),
            silent_startup=bool(getattr(c, "silent_startup", False)),
            start_minimized_to_tray=bool(getattr(c, "start_minimized_to_tray", True)),
            minimize_to_tray=getattr(c, "minimize_to_tray", True),
            mini_hud_on_startup=bool(getattr(c, "mini_hud_on_startup", False)),
            show_native_titlebar=bool(getattr(c, "show_native_titlebar", False)),
            target_action=getattr(c, "target_action", "Shutdown"),
            execution_mode=getattr(c, "execution_mode", "Live"),
            dashboard_custom_button_action=getattr(c, "dashboard_custom_button_action", DEFAULT_DASHBOARD_ACTION),
            timer_only_fullscreen_transparent=bool(getattr(c, "timer_only_fullscreen_transparent", False)),
            timer_only_mini_transparent=bool(getattr(c, "timer_only_mini_transparent", True)),
            simulation_timer_sec=getattr(c, "simulation_timer_sec", DEFAULT_SIMULATION_SECONDS),
            close_antigravity=getattr(c, "close_antigravity", True),
            app_closing_targets=dict(getattr(c, "app_closing_targets", {}) or {}),
            monitoring_features=dict(getattr(c, "monitoring_features", DEFAULT_MONITORING_FEATURES) or DEFAULT_MONITORING_FEATURES),
            features_enabled=dict(getattr(c, "features_enabled", DEFAULT_FEATURES_ENABLED) or DEFAULT_FEATURES_ENABLED),
        )
        cfg.clamp()
        return cfg
