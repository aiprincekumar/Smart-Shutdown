# -*- coding: utf-8 -*-
"""gui.unified_app: Unified Master Desktop Application for Smart Shutdown."""

import logging, tkinter as tk
from typing import Optional, Dict, Any

from core.config import SettingsConfig
from core.coordinator import SentinelCoordinator, LifecycleState
from core.feature_registry import set_active_feature_config
from core.history import get_runtime_history_store
from gui.dashboard_action_bridge import execute_custom_dashboard_action, sync_dashboard_action_button
from core.monitoring_registry import is_monitor_enabled, resolve_enabled_monitors
from core.system_tray import create_system_tray_icon, start_tray_icon
from gui.app_event_bridge import (
    GuiLogQueueHandler, apply_mode_change, apply_save_settings, build_merged_context,
    cleanup_app_runtime, dock_app_to_tray, drain_coordinator_events,
    handle_force_shutdown_action, handle_pause_toggle_action, handle_snooze_action, hydrate_history_view,
    resolve_initial_total_seconds, resolve_startup_mode, settings_str_to_mode, sync_mini_hud_badges,
    toggle_mini_hud_visibility, update_title_bar_ai,
)
from gui.app_event_handlers import (
    handle_history_event, handle_mode_change_event, handle_state_change_event, handle_telemetry_data_event,
    handle_tick_event, sync_idle_snap, update_state_display,
)
from gui.components import FloatingMiniOverlay, TitleBarComponent, TargetMode, DashboardView, TelemetryView, LogsView, HistoryView, SettingsView
from gui.components.status_resolver import ResolvedPillState, resolve_sentinel_pill_state, resolve_mode_enum, extract_timer_snapshot
from gui.dialogs import CloseConfirmDialog
from gui.history_bridge import append_app_history_record
from gui.theme import BG_BASE, BORDER_CARD, ACCENT_CYAN, STATUS_GREEN, STATUS_AMBER, STATUS_RED, TEXT_PRIMARY, TEXT_SECONDARY, FONT_BADGE
from gui.timer_only_bridge import (
    TimerCountdownSnapshot, show_timer_only_window, sync_timer_only_countdown, toggle_timer_only_window,
)
from gui.tray_lifecycle import (
    apply_hud_style_change, apply_startup_launch_mode, handle_window_close_request, init_app_tray_icon,
    minimize_app_to_background, resolve_app_launch_mode, resolve_hud_style, restore_master_window_from_tray, shutdown_and_exit_app,
)
from gui.window_chrome_bridge import apply_titlebar_mode, get_windows_work_area, minimize_to_taskbar, toggle_maximize_restore

logger_instance = logging.getLogger("SmartShutdown")


class UnifiedSentinelApp(tk.Tk):
    """Single Unified Master Desktop Application for Smart Shutdown."""

    MODE_LABELS = {
        TargetMode.LIVE: ("⚡ LIVE SHUTDOWN", STATUS_RED), TargetMode.DEMO_30S: ("⚡ DEMO (30s) REAL SHUTDOWN", STATUS_RED),
        TargetMode.SIMULATION: ("🛡️ SIMULATION DRY-RUN", STATUS_AMBER), TargetMode.DEMO_10S: ("🧪 DEMO (10s) SIMULATION", STATUS_AMBER),
    }
    _ARMING_STATES = ("COUNTDOWN_ACTIVE", "PRE_SHUTDOWN_GRACE", "SHUTDOWN_EXECUTED", "AI_EVALUATION", "WAITING_USER_PROMPT")
    _TIMER_KEYS = ("remaining", "idle_sec", "user_inactivity_sec", "idle_threshold", "inactivity_threshold_sec")
    _TV_SYNC_KEYS = (
        "state", "idle_sec", "idle_threshold", "inactivity_threshold_sec", "audio_active", "has_user_input",
        "audio_inhibit_enabled", "ai_state", "subagent_count", "workers", "active_count", "active_sessions_count",
        "is_tree_busy", "worker_count", "active_pids", "memory_mb", "reason", "target_mode",
        "cpu_threshold", "net_threshold", "monitoring_features",
        "ram_percent", "ram_used_gb", "ram_total_gb", "disk_percent", "disk_used_gb", "disk_total_gb",
        "gpu_percent", "gpu_temp_c", "igpu_percent", "igpu_temp_c", "battery_percent", "battery_plugged", "uptime_sec",
        "cpu_temp_c", "disk_temp_c", "battery_temp_c", "mobo_temp_c",
    )

    def __init__(self, coordinator: Optional[SentinelCoordinator] = None, config: Optional[SettingsConfig] = None, dry_run: bool = False, auto_start: bool = True, start_in_mini_hud: bool = False, startup_launch_mode: Optional[str] = None, logger: Optional[logging.Logger] = None):
        super().__init__()
        self.dry_run, self.auto_start = dry_run, auto_start
        self.startup_launch_mode = startup_launch_mode if startup_launch_mode in ("tray", "mini_hud", "window") else ("mini_hud" if start_in_mini_hud else "window")
        self.start_in_mini_hud = (self.startup_launch_mode == "mini_hud")
        if self.startup_launch_mode != "window": self.withdraw()
        self.logger = logger or logger_instance
        self.config = config or (coordinator.config if coordinator else SettingsConfig()); self.config.clamp()
        set_active_feature_config(self.config)
        self.startup_hud_style = resolve_hud_style(self, self.config)
        mode0 = resolve_startup_mode(self.config, self.dry_run)
        self.dry_run = mode0 in (TargetMode.SIMULATION, TargetMode.DEMO_10S)
        if self.dry_run and getattr(self.config, "execution_mode", "Live") == "Live": self.config.execution_mode = "Simulation"
        self._last_saved_config_dict: Dict[str, Any] = self.config.to_dict()
        self.coordinator = coordinator or SentinelCoordinator(config=self.config, dry_run=self.dry_run, logger=self.logger)
        self.history_store = getattr(self.coordinator, "history_store", None) or get_runtime_history_store(logger=self.logger)
        self.history_store.begin_session(mode=mode0.value, details="Unified GUI startup")
        if hasattr(self.history_store, "sync_active_session_mode"):
            self.history_store.sync_active_session_mode(mode0.value, details="Unified GUI startup")
        self.mini_hud: Optional[FloatingMiniOverlay] = None
        self.timer_only_win = None
        self._close_dialog: Optional[CloseConfirmDialog] = None
        self._cleanup_done: bool = False
        self._is_maximized: bool = False
        self._restore_geometry: Optional[str] = None
        self._drag_offset = (0, 0)
        self._event_after_id, self._hud_disarmed, self._last_telemetry_snapshot = None, False, {}
        self.settings_visible, self._is_running, self.is_studio_view, self.current_tab = True, True, True, "dashboard"
        self.total_countdown_seconds = resolve_initial_total_seconds(mode0, self.config)
        self.title("Smart Shutdown"); self.geometry("780x520"); self.minsize(720, 500); self.configure(bg=BG_BASE)
        self._center_window(); self.bind("<Configure>", self._on_configure); self._build_ui()
        self.apply_titlebar_mode()
        self.protocol("WM_DELETE_WINDOW", self._on_window_close_request)
        self.coordinator.attach_event_queue(self.coordinator.event_queue)
        self._log_handler: Optional[GuiLogQueueHandler] = GuiLogQueueHandler(self.coordinator)
        self.logger.addHandler(self._log_handler)
        self.tray_icon = init_app_tray_icon(self, create_system_tray_icon, start_tray_icon)
        self._start_runtime_loops()

    def _start_runtime_loops(self) -> None:
        if self.auto_start:
            self.coordinator.start_background_loop(); self.terminal.append_log("Smart Shutdown coordinator started.", "info")
        apply_startup_launch_mode(self)
        self._event_after_id = self.after(100, self._process_events)

    def _center_window(self) -> None:
        if getattr(self, "startup_launch_mode", "window") == "window": self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"780x520+{max(0, (sw - 780) // 2)}+{max(0, (sh - 520) // 2 - 20)}")

    def _get_windows_work_area(self) -> tuple[int, int, int, int]:
        return get_windows_work_area(self)

    def toggle_maximize_restore(self) -> None:
        toggle_maximize_restore(self)

    def apply_titlebar_mode(self, show_native: Optional[bool] = None) -> None:
        apply_titlebar_mode(self, show_native=show_native)

    def minimize_to_taskbar(self) -> None: minimize_to_taskbar(self)

    def _on_configure(self, event=None) -> None:
        if event and event.widget == self and (event.width >= 600) != self.is_studio_view:
            self.is_studio_view = (event.width >= 600)
            self.dashboard_view.set_studio_view(self.is_studio_view); self.telemetry_view.set_studio_view(self.is_studio_view)

    def _build_ui(self) -> None:
        mode0 = resolve_startup_mode(self.config, self.dry_run)
        self.title_bar = TitleBarComponent(self, on_mode_change=self._on_mode_changed, on_detach_hud=self._toggle_mini_hud, on_taskbar_minimize=self.minimize_to_taskbar, on_maximize_restore=self.toggle_maximize_restore, on_close=self._on_window_close_request)
        self.title_bar.pack(fill="x"); self.title_bar.set_mode(mode0)
        self.title_bar.set_close_tooltip(bool(getattr(self.config, "minimize_to_tray", True)))
        m_txt, m_bg = self.MODE_LABELS.get(mode0, ("⚡ LIVE SHUTDOWN", STATUS_RED))
        self.pill_status, self.chip_dryrun = tk.Label(self, text=" IDLE ", bg=STATUS_GREEN), tk.Label(self, text=f" {m_txt} ", bg=m_bg)
        self.btn_hud, self.btn_toggle_cfg = tk.Button(self, text="🪟 Detach Mini HUD", command=self._toggle_mini_hud), tk.Button(self, text="⚙️ Show Settings", command=self._toggle_settings)
        self._build_nav_tabs_bar()
        self.main_container = tk.Frame(self, bg=BG_BASE, padx=8, pady=4, highlightbackground="#06B6D4", highlightthickness=1)
        self.main_container.pack(fill="both", expand=True)
        self._build_dashboard_deck()
        self.telemetry_deck = self.telemetry_view = TelemetryView(self.main_container)
        self.terminal = self.logs_view = LogsView(self.main_container)
        self.history_deck = self.history_view = HistoryView(self.main_container, history_store=self.history_store, confirm_clear=True)
        self.settings_deck = self.settings_view = SettingsView(self.main_container, config=self.config, on_save=self._on_save_settings, on_mode_change=self._on_mode_from_settings, on_hud_style_change=self._on_hud_style_changed, history_store=self.history_store, on_history_event=lambda r: self.history_view.append_persisted_event(r))
        self.tab_decks = {"dashboard": self.dashboard_view, "telemetry": self.telemetry_view, "logs": self.logs_view, "history": self.history_view, "settings": self.settings_view}
        hydrate_history_view(self)
        self.switch_tab("dashboard"); self.settings_visible = True
        st0, rem0 = self._coord_state_name(), self._rem()
        idle_s, idle_t, snap0 = self._sync_idle_snap(st0)
        enabled0 = resolve_enabled_monitors(self.config)
        self.dashboard_view.apply_monitoring_visibility(enabled0)
        self.telemetry_view.apply_monitoring_visibility(enabled0)
        self.title_bar.set_ai_visible(bool(enabled0.get("ai", True)))
        self.dashboard_view.update_health(snap0)
        self.telemetry_view.update_telemetry(snap0, push_sparklines=False)
        self._update_state_display(st0, context=snap0)
        self.update_countdown_display(rem0, max(1, self.total_countdown_seconds), idle_sec=idle_s, idle_threshold=idle_t)

    def _build_nav_tabs_bar(self) -> None:
        self.nav_tabs_bar = tk.Frame(self, bg=BG_BASE, highlightbackground=BORDER_CARD, highlightthickness=1, pady=3, padx=3)
        self.nav_tabs_bar.pack(fill="x", padx=6, pady=(4, 2)); self.nav_tab_buttons: Dict[str, tk.Button] = {}
        for col, (tid, label) in enumerate([("dashboard", "🎛️ Dashboard"), ("telemetry", "📊 Telemetry"), ("logs", "📝 Logs"), ("history", "📜 History"), ("settings", "⚙️ Settings")]):
            self.nav_tabs_bar.grid_columnconfigure(col, weight=1)
            btn = tk.Button(self.nav_tabs_bar, text=label, font=FONT_BADGE, bg="#161B26", fg=TEXT_SECONDARY, activebackground="#1E2638", activeforeground=TEXT_PRIMARY, relief="flat", bd=0, highlightthickness=1, highlightbackground="#1E2838", padx=4, pady=4, cursor="hand2", command=lambda t=tid: self.switch_tab(t))
            btn.grid(row=0, column=col, padx=2, pady=1, sticky="ew")
            btn.bind("<Enter>", lambda _e, b=btn, t=tid: b.config(bg="#1E2638", fg="#E2E8F0", highlightbackground="#2E3F57") if self.current_tab != t else None)
            btn.bind("<Leave>", lambda _e, b=btn, t=tid: b.config(bg="#161B26", fg=TEXT_SECONDARY, highlightbackground="#1E2838") if self.current_tab != t else None)
            self.nav_tab_buttons[tid] = btn

    def switch_tab(self, tab_id: str) -> None:
        if tab_id not in self.tab_decks: return
        self.current_tab = tab_id
        for tid, btn in self.nav_tab_buttons.items():
            act = (tid == tab_id)
            btn.config(bg="#0D2535" if act else "#161B26", fg=ACCENT_CYAN if act else TEXT_SECONDARY, highlightbackground="#06B6D4" if act else "#1E2838", highlightthickness=1)
        for tid, deck in self.tab_decks.items(): deck.pack(fill="both", expand=True) if tid == tab_id else deck.pack_forget()
        deck = self.tab_decks.get(tab_id)
        if hasattr(deck, "refresh_scroll_region"):
            deck.refresh_scroll_region()
        self.settings_visible = (tab_id == "settings")
        self.btn_toggle_cfg.config(text="⚙️ Hide Settings" if self.settings_visible else "⚙️ Show Settings")

    def _build_dashboard_deck(self) -> None:
        self.dashboard_view = DashboardView(self.main_container, on_pause=self._on_pause_clicked, on_snooze=lambda: self._on_snooze_clicked(900), on_toggle_monitor=self._on_toggle_monitor_clicked, on_abort=self._on_cancel_clicked, on_bypass_toggle=self._on_bypass_toggle_clicked, on_shutdown_now=self._on_force_shutdown_clicked, on_custom_action=self._on_custom_action_clicked)
        sync_dashboard_action_button(self)
        self.countdown_card = self.dashboard_view
        self.lbl_timer, self.btn_pause, self.btn_snooze, self.btn_cancel, self.canvas_prog = (
            self.dashboard_view.lbl_timer, self.dashboard_view.btn_pause, self.dashboard_view.btn_snooze, self.dashboard_view.btn_abort, self.dashboard_view.canvas_gauge,
        )

    def _coord_state_name(self) -> str:
        st = getattr(self.coordinator, "state", LifecycleState.IDLE_MONITORING)
        return st.value if hasattr(st, "value") else str(st)

    def _rem(self) -> int:
        return getattr(self.coordinator, "remaining_countdown_seconds", self.total_countdown_seconds)

    def _sync_idle_snap(self, st: str, idle_s: Optional[float] = None, **extra: Any) -> tuple: return sync_idle_snap(self, st, idle_s=idle_s, extra=extra)
    def _merged_context(self, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]: return build_merged_context(self.coordinator, self._last_telemetry_snapshot, extra=extra)

    def _apply_timer_payload(self, data: Dict[str, Any]) -> bool:
        fb_rem = self._last_telemetry_snapshot.get("remaining", getattr(self.coordinator, "remaining_countdown_seconds", 0))
        fb_paused = self._last_telemetry_snapshot.get("is_paused", getattr(self.coordinator, "is_paused", False))
        rem, p, idle_s, thresh_s = extract_timer_snapshot(data, fb_rem, fb_paused)
        if rem > self.total_countdown_seconds: self.total_countdown_seconds = rem
        self.update_countdown_display(rem, self.total_countdown_seconds, is_paused=p, idle_sec=idle_s, idle_threshold=thresh_s)
        return p

    def _process_events(self) -> None:
        if not self._is_running or not self.winfo_exists(): self._event_after_id = None; return
        drain_coordinator_events(self)
        if self._is_running and self.winfo_exists(): self._event_after_id = self.after(100, self._process_events)

    def _handle_mode_change_event(self, data: Dict[str, Any]) -> None: handle_mode_change_event(self, data)
    def _handle_tick_event(self, data: Dict[str, Any]) -> None: handle_tick_event(self, data)
    def _handle_state_change_event(self, data: Dict[str, Any]) -> None: handle_state_change_event(self, data)
    def _handle_telemetry_data_event(self, data: Dict[str, Any]) -> None: handle_telemetry_data_event(self, data)
    def _handle_log_event(self, data: Dict[str, Any]) -> None: self.logs_view.append_log(data.get("message", str(data)), data.get("level", "info"))
    def _handle_history_event(self, data: Dict[str, Any]) -> None: handle_history_event(self, data)
    def _handle_ai_state_change_event(self, data: Dict[str, Any]) -> None: self._update_title_bar_ai(data); self.dashboard_view.update_health(data); self.telemetry_view.update_telemetry(data, push_sparklines=False)

    def _update_title_bar_ai(self, data: Optional[Dict[str, Any]] = None) -> None: update_title_bar_ai(self, data)

    def _sync_mini_hud_badges(self, resolved: ResolvedPillState, hud_state: Optional[str] = None, ctx: Optional[Dict[str, Any]] = None) -> None:
        sync_mini_hud_badges(self, resolved, hud_state=hud_state, ctx=ctx)

    def _update_state_display(self, state_name: str, hud_state: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> None:
        update_state_display(self, state_name, hud_state=hud_state, context=context)

    def update_countdown_display(self, remaining: int, total: int, is_paused: Optional[bool] = None, idle_sec: Optional[float] = None, idle_threshold: Optional[float] = None) -> None:
        is_p = is_paused if is_paused is not None else getattr(self.coordinator, "is_paused", False)
        if idle_sec is None: idle_sec = self._last_telemetry_snapshot.get("idle_sec", self._last_telemetry_snapshot.get("user_inactivity_sec"))
        if idle_threshold is None: idle_threshold = self._last_telemetry_snapshot.get("idle_threshold", self._last_telemetry_snapshot.get("inactivity_threshold_sec"))
        self.dashboard_view.update_countdown(remaining, total, is_p, idle_sec=idle_sec, idle_threshold=idle_threshold)
        if self.mini_hud and self.mini_hud.winfo_exists(): self.mini_hud.update_countdown(remaining, total, is_p, idle_sec=idle_sec, idle_threshold=idle_threshold)
        sync_timer_only_countdown(self, TimerCountdownSnapshot(
            remaining_sec=remaining, total_sec=total, is_paused=bool(is_p), idle_sec=idle_sec, idle_threshold=idle_threshold,
            state_name=self._coord_state_name(), has_user_input=self._last_telemetry_snapshot.get("has_user_input"),
        ))

    def show_timer_only(self, mode: str = "fullscreen") -> None: show_timer_only_window(self, mode)
    def toggle_timer_only_fullscreen(self) -> None: toggle_timer_only_window(self, "fullscreen")
    def toggle_timer_only_mini(self) -> None: toggle_timer_only_window(self, "mini")

    def _on_pause_clicked(self) -> None: handle_pause_toggle_action(self)

    def _on_snooze_clicked(self, seconds: int = 300) -> None: handle_snooze_action(self, seconds)

    def _on_custom_action_clicked(self) -> None: execute_custom_dashboard_action(self)

    def _on_toggle_monitor_clicked(self) -> None:
        from gui.dashboard_action_bridge import _exec_toggle_monitor
        _exec_toggle_monitor(self)

    def _on_bypass_toggle_clicked(self) -> None:
        active = self.coordinator.toggle_bypass_inhibitors() if hasattr(self.coordinator, "toggle_bypass_inhibitors") else not getattr(self.coordinator, "bypass_inhibitors", False)
        if not hasattr(self.coordinator, "toggle_bypass_inhibitors"): self.coordinator.bypass_inhibitors = active
        self._last_telemetry_snapshot["bypass_inhibitors"] = active
        self.dashboard_view.set_bypass_state(active); self._update_state_display(self._coord_state_name())
        s = "ACTIVE (Blockers Bypassed)" if active else "OFF (Normal Thresholds)"
        self.terminal.append_log(f"Blocker bypass: {s}.", "warn" if active else "info")

    def _on_cancel_clicked(self) -> None:
        self.coordinator.cancel_and_reset(); self._hud_disarmed = True
        rem = self._rem(); self.total_countdown_seconds = rem
        idle_s, idle_t, snap = self._sync_idle_snap(LifecycleState.IDLE_MONITORING.value, is_paused=False, remaining=rem, reason="user_cancelled", is_tree_busy=False, worker_count=0, memory_mb=0)
        self._last_telemetry_snapshot.pop("user_inactivity_sec", None)
        self.dashboard_view.update_health(snap); self.telemetry_view.update_telemetry(snap, push_sparklines=False); self._update_state_display(snap["state"], hud_state="DISARMED", context=snap); self.update_countdown_display(rem, rem, is_paused=False, idle_sec=idle_s, idle_threshold=idle_t)
        self.terminal.append_log("Countdown aborted and reset.", "warn")

    def _on_force_shutdown_clicked(self) -> None: handle_force_shutdown_action(self)

    def _toggle_dry_run(self) -> None:
        self.dry_run = not self.dry_run; self.coordinator.dry_run = self.dry_run
        self._on_mode_changed(TargetMode.SIMULATION if self.dry_run else TargetMode.LIVE)

    def _on_mode_changed(self, new_mode: TargetMode) -> None: apply_mode_change(self, new_mode)
    def _on_mode_from_settings(self, mode_str: str) -> None: self._on_mode_changed(settings_str_to_mode(mode_str))
    def _toggle_settings(self) -> None: self.settings_visible = not self.settings_visible; self.switch_tab("settings" if self.settings_visible else "dashboard")
    def _on_mode_from_mini_hud(self, mode_str: str) -> None: self._on_mode_changed(resolve_mode_enum(mode_str))
    def restore_mini_hud(self) -> None:
        if self.mini_hud and self.mini_hud.winfo_exists():
            ctx = self._merged_context()
            self.mini_hud.restore_hud(idle_sec=ctx.get("idle_sec"), idle_threshold=ctx.get("idle_threshold"))
            self.mini_hud.set_ai_visible(is_monitor_enabled(self.config, "ai"))
        else:
            self._toggle_mini_hud()
    def toggle_mini_hud(self) -> None: toggle_mini_hud_visibility(self)
    def _on_dock_mini_hud(self) -> None: self.restore_master_window()
    def dock_to_tray(self) -> None: dock_app_to_tray(self)
    def _on_save_settings(self, new_cfg: SettingsConfig) -> None: apply_save_settings(self, new_cfg)
    def _on_hud_style_changed(self, style: str) -> None: apply_hud_style_change(self, style, live_switch=True)
    def _cleanup_runtime(self) -> None: cleanup_app_runtime(self)

    def restore_master_window(self) -> None: restore_master_window_from_tray(self)

    def _show_compact_mini_hud(self) -> None:
        if self.mini_hud and self.mini_hud.winfo_exists(): self.restore_mini_hud(); return
        rem, is_p, ctx, ai_vis = self._rem(), getattr(self.coordinator, "is_paused", False), self._merged_context(), is_monitor_enabled(self.config, "ai")
        self.mini_hud = FloatingMiniOverlay(parent=self, on_pause=self._on_pause_clicked, on_resume=self._on_pause_clicked, on_cancel=self._on_cancel_clicked, on_reset=self._on_cancel_clicked, on_dock=self._on_dock_mini_hud, on_tray=self.dock_to_tray, on_mode_toggle=self._on_mode_from_mini_hud, remaining_sec=rem, total_sec=self.total_countdown_seconds, ai_visible=ai_vis)
        self.mini_hud.update_countdown(rem, self.total_countdown_seconds, is_p, idle_sec=ctx.get("idle_sec"), idle_threshold=ctx.get("idle_threshold"))
        sync_mini_hud_badges(self, resolve_sentinel_pill_state(self._coord_state_name(), ctx), ctx=ctx)
        self.mini_hud.set_ai_visible(ai_vis)
        self.btn_hud.config(text="🪟 Dock Mini HUD"); self.title_bar.btn_hud.tooltip = "Dock Floating Mini HUD"
        self.terminal.append_log("Floating Mini-HUD detached.", "info")

    def _toggle_mini_hud(self) -> None:
        if self.mini_hud and self.mini_hud.winfo_exists(): self._on_dock_mini_hud(); return
        if resolve_hud_style(self) == "circle_mini": self.toggle_timer_only_mini(); return
        self._show_compact_mini_hud()

    def _on_window_close_request(self) -> None: handle_window_close_request(self, dialog_cls=CloseConfirmDialog)
    def _minimize_to_background(self) -> None: minimize_app_to_background(self)
    def _shutdown_and_exit(self) -> None: shutdown_and_exit_app(self)

    def destroy(self) -> None:
        self._cleanup_runtime()
        try: super().destroy()
        except tk.TclError: pass


def launch_unified_gui(config: Optional[SettingsConfig] = None, dry_run: bool = False, auto_start: bool = True, start_in_mini_hud: Optional[bool] = None, startup_launch_mode: Optional[str] = None, logger: Optional[logging.Logger] = None) -> UnifiedSentinelApp:
    mode = resolve_app_launch_mode(config, start_in_mini_hud, startup_launch_mode)
    app = UnifiedSentinelApp(config=config, dry_run=dry_run, auto_start=auto_start, start_in_mini_hud=(mode == "mini_hud"), startup_launch_mode=mode, logger=logger)
    app.mainloop(); return app


if __name__ == "__main__":
    launch_unified_gui(dry_run=False)
