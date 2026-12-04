# -*- coding: utf-8 -*-
"""
gui.components.settings_view: Tab 5 Settings Configuration Deck Component.
Department 05 Frontend & Desktop Engineering Compliant (Rule 28 < 500 lines, < 18 KB).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Optional, Callable, List, Tuple, Any, Dict

from core.config import SettingsConfig, DEFAULT_APP_CLOSING_TARGETS
from core.dashboard_actions import DEFAULT_DASHBOARD_ACTION, normalize_dashboard_action
from core.history.dispatch import record_tray_or_hud_event
from core.models import DEFAULT_SIMULATION_SECONDS
from core.monitoring_registry import MONITORING_FEATURE_SPECS, resolve_enabled_monitors
from core.startup import is_startup_enabled
from gui.components.app_catalog import APP_CATEGORIES
from gui.components.modern_checkbox import TriStateCheckbox
from gui.components import settings_app_grid as app_grid
from gui.components import settings_card_builders as card_builders
from gui.components import settings_interface_grid as iface_grid
from gui.components import settings_monitoring_grid as mon_grid
from gui.components.slim_scrollbar import SlimScrollableFrame
from gui.theme import (
    BG_BASE, BG_SUBSURFACE, BORDER_CARD, BORDER_MUTED,
    ACCENT_CYAN, STATUS_AMBER, STATUS_EMERALD, STATUS_RED, TEXT_SECONDARY,
)


_SCALAR_VARS = (
    ("var_ai_recheck", "ai_recheck_interval_min", tk.IntVar, 5),
    ("var_waiting_mode", "waiting_mode", tk.StringVar, "Hybrid"),
    ("var_hybrid_timeout", "waiting_hybrid_timeout_min", tk.IntVar, 10),
    ("var_timer", "master_shutdown_timer_min", tk.IntVar, 15),
    ("var_sim_timer", "simulation_timer_sec", tk.IntVar, DEFAULT_SIMULATION_SECONDS),
    ("var_pre_close", "pre_shutdown_close_window_sec", tk.IntVar, 30),
    ("var_cpu", "cpu_threshold_pct", tk.DoubleVar, 15.0),
    ("var_net", "network_threshold_kb", tk.DoubleVar, 50.0),
    ("var_minimize_tray", "minimize_to_tray", tk.BooleanVar, True),
    ("var_mini_hud_startup", "mini_hud_on_startup", tk.BooleanVar, True),
    ("var_target_action", "target_action", tk.StringVar, "Shutdown"),
    ("var_dashboard_action", "dashboard_custom_button_action", tk.StringVar, DEFAULT_DASHBOARD_ACTION),
    ("var_timer_only_fs_transparent", "timer_only_fullscreen_transparent", tk.BooleanVar, False),
    ("var_timer_only_mini_transparent", "timer_only_mini_transparent", tk.BooleanVar, False),
)


def _clone_config(config: Optional[SettingsConfig]) -> SettingsConfig:
    """Return a deep-cloned, clamped SettingsConfig so UI edits never alias app.config."""
    cloned = SettingsConfig.from_dict(config.to_dict()) if config is not None else SettingsConfig()
    cloned.clamp()
    return cloned


class SettingsView(tk.Frame):
    """Tab 5 Settings View with 6 sub-tabs, collapsible category grid, and monitoring controls."""

    SUBTABS = [("general", "⚙️ General"), ("application", "📱 Application"), ("monitoring", "📡 Monitoring"), ("limits", "🎯 Limits"), ("actions", "⚡ Actions"), ("interface", "🎨 Interface")]

    def __init__(self, parent: tk.Widget, config: Optional[SettingsConfig] = None, on_save: Optional[Callable[[SettingsConfig], None]] = None, on_mode_change: Optional[Callable[[str], None]] = None, **kwargs: Any):
        self.history_store = kwargs.pop("history_store", None)
        self.on_history_event = kwargs.pop("on_history_event", None)
        super().__init__(parent, bg=BG_BASE, **kwargs)
        self.config = _clone_config(config)
        self.on_save_callback, self.on_mode_change = on_save, on_mode_change
        self.active_subtab, self.search_query = "general", ""
        self._cards: List[Tuple[tk.Frame, str, str]] = []
        self._app_category_sections: List[Tuple[str, str, tk.Frame, tk.Frame, List[Any]]] = []
        self._category_headers: Dict[str, Tuple[tk.Label, TriStateCheckbox, tk.Label, tk.Frame]] = {}
        self._category_collapsed: Dict[str, bool] = {c[0]: False for c in APP_CATEGORIES}
        self._monitoring_sections: List[Any] = []
        self._monitoring_badges: Dict[str, tk.Label] = {}
        self._subtab_buttons: Dict[str, tk.Button] = {}
        self._mode_buttons: Dict[str, tk.Button] = {}
        self._waiting_mode_radios: Dict[str, tk.Radiobutton] = {}
        self._hybrid_radio_btn: Optional[tk.Radiobutton] = None
        self._hybrid_timeout_widgets: Dict[str, Any] = {}
        self._syncing_ag = False
        self._clearing_search = False
        self._loading_config, self._dirty = True, False
        self._saved_mini_hud_startup = bool(getattr(self.config, "mini_hud_on_startup", True))
        self._status_after_id: Optional[str] = None
        self._init_variables()
        self._build_ui()
        self.load_config(self.config)

    def _init_variables(self) -> None:
        """Initialize Tkinter state variables for all settings and 14 monitors."""
        c = self.config
        self.var_startup = tk.BooleanVar(value=False)
        self.var_inactivity = tk.IntVar(value=max(1, c.user_inactivity_sec // 60))
        self.var_exec_mode = tk.StringVar(value=getattr(c, "execution_mode", "Live"))
        self.var_close_antigravity = tk.BooleanVar(value=getattr(c, "close_antigravity", True))
        for vname, attr, var_cls, default in _SCALAR_VARS:
            setattr(self, vname, var_cls(value=getattr(c, attr, default)))
        self.var_monitoring = {spec.key: tk.BooleanVar(value=True) for spec in MONITORING_FEATURE_SPECS}
        self.var_audio = self.var_monitoring["audio"]
        t = getattr(c, "app_closing_targets", {}) or {}
        self.var_app_targets = {k: tk.BooleanVar(value=bool(t.get(k, v))) for k, v in DEFAULT_APP_CLOSING_TARGETS.items()}
        if "AntiGravity" in self.var_app_targets:
            self.var_app_targets["AntiGravity"].set(self.var_close_antigravity.get())
            self.var_app_targets["AntiGravity"].trace_add("write", lambda *_: self._sync_antigravity(True))
        self.var_close_antigravity.trace_add("write", lambda *_: self._sync_antigravity(False))
        self.var_waiting_mode.trace_add("write", lambda *_: self._sync_waiting_mode_ui())
        self.var_hybrid_timeout.trace_add("write", lambda *_: self._sync_waiting_mode_ui())
        for vname, *_ in _SCALAR_VARS:
            getattr(self, vname).trace_add("write", lambda *_: self._mark_dirty())
        for var in (self.var_inactivity, self.var_close_antigravity, *self.var_app_targets.values(), *self.var_monitoring.values()):
            var.trace_add("write", lambda *_: self._mark_dirty())
        self._saved_close_antigravity = self.var_close_antigravity.get()
        self._saved_app_targets = {k: v.get() for k, v in self.var_app_targets.items()}

    def _build_ui(self) -> None:
        """Construct toolbar, viewport, sub-tab sections, cards, and footer."""
        card_builders.build_top_toolbar(self)
        self._build_canvas_viewport()
        app_grid.build_application_toolbar(self)
        mon_grid.build_monitoring_toolbar(self)
        card_builders.build_general_cards(self)
        app_grid.build_application_cards(self)
        mon_grid.build_monitoring_cards(self)
        card_builders.build_limits_cards(self)
        card_builders.build_actions_cards(self)
        iface_grid.build_interface_cards(self)
        card_builders.build_empty_search_label(self)
        card_builders.build_footer(self)
        self._refresh_cards_visibility()
        self.settings_viewport.bind_mousewheel(self.cards_frame)
        self.bind("<Destroy>", self._cancel_footer_timer, add="+")

    def _build_canvas_viewport(self) -> None:
        self.canvas_container = tk.Frame(self, bg=BG_BASE, highlightbackground=BORDER_MUTED, highlightthickness=1)
        self.canvas_container.pack(fill="both", expand=True, padx=4, pady=2)
        self.settings_viewport = SlimScrollableFrame(self.canvas_container, bg=BG_BASE, canvas_height=340)
        self.settings_viewport.pack(fill="both", expand=True)
        self.canvas = self.settings_viewport.canvas
        self.scrollbar = self.settings_viewport.scrollbar
        self.cards_frame = self.settings_viewport.inner_frame

    def refresh_scroll_region(self) -> None:
        """Synchronize SlimScrollableFrame scrollregion and slim thumb bounds."""
        try:
            if self.winfo_exists() and hasattr(self, "settings_viewport") and self.settings_viewport.winfo_exists():
                self.settings_viewport._sync_scroll_state()
        except tk.TclError:
            pass

    def _on_app_toggled(self, cat_id: str, orig_cb: Optional[Callable[[], None]] = None) -> None:
        if orig_cb:
            orig_cb()
        app_grid.update_category_state(self, cat_id)
        app_grid.update_master_app_counter(self)

    def _on_category_checkbox_clicked(self, cat_id: str) -> None:
        app_grid.toggle_category_checkbox(self, cat_id)

    def _on_select_all_apps(self) -> None:
        app_grid.sync_app_targets_state(self, select_all=True)

    def _on_deselect_all_apps(self) -> None:
        app_grid.sync_app_targets_state(self, select_all=False)

    def _on_restore_saved_apps(self) -> None:
        app_grid.sync_app_targets_state(self, saved_only=True)

    def _toggle_category_collapse(self, cat_id: str) -> None:
        self._category_collapsed[cat_id] = not self._category_collapsed.get(cat_id, False)
        app_grid.apply_category_collapse(self, cat_id)
        self.refresh_scroll_region()

    def _set_all_categories_collapsed(self, collapsed: bool) -> None:
        for cat_id in self._category_collapsed:
            self._category_collapsed[cat_id] = collapsed
            app_grid.apply_category_collapse(self, cat_id)
        self.refresh_scroll_region()

    def _on_expand_all_categories(self) -> None:
        self._set_all_categories_collapsed(False)

    def _on_collapse_all_categories(self) -> None:
        self._set_all_categories_collapsed(True)

    def _update_all_category_states(self) -> None:
        for cat_id, *_ in self._app_category_sections:
            app_grid.update_category_state(self, cat_id)

    def _sync_antigravity(self, from_target: bool = False) -> None:
        if self._syncing_ag:
            return
        self._syncing_ag = True
        try:
            ag = self.var_app_targets.get("AntiGravity")
            if from_target and ag is not None and self.var_close_antigravity.get() != ag.get():
                self.var_close_antigravity.set(ag.get())
            elif not from_target and ag is not None and ag.get() != self.var_close_antigravity.get():
                ag.set(self.var_close_antigravity.get())
            app_grid.update_category_state(self, "developer")
            app_grid.update_master_app_counter(self)
        finally:
            self._syncing_ag = False

    def _on_antigravity_toggle(self) -> None:
        self._sync_antigravity(False)

    def _on_startup_toggle(self) -> None:
        app_grid.handle_startup_toggle(self)

    def sync_mode_buttons(self, mode_val: str) -> None:
        """Synchronize execution mode button highlights without firing on_mode_change."""
        self.var_exec_mode.set(mode_val)
        for val, btn in self._mode_buttons.items():
            active = (val == mode_val)
            color = STATUS_RED if val in ("Live", "Demo (30s)") else (STATUS_AMBER if val == "Demo (10s)" else ACCENT_CYAN)
            btn.config(
                bg="#0D2535" if active else BG_SUBSURFACE,
                fg=color if active else TEXT_SECONDARY,
                highlightbackground=color if active else BORDER_CARD,
                highlightthickness=1,
            )

    def set_mode(self, mode_val: str) -> None:
        self.sync_mode_buttons(mode_val)
        if self.on_mode_change:
            self.on_mode_change(mode_val)

    def set_subtab(self, subtab_name: str) -> None:
        self.active_subtab = subtab_name.lower()
        for tid, btn in self._subtab_buttons.items():
            act = (tid == self.active_subtab)
            btn.config(bg="#0D2535" if act else BG_SUBSURFACE, fg=ACCENT_CYAN if act else TEXT_SECONDARY, highlightbackground=ACCENT_CYAN if act else BORDER_MUTED)
        self.search_query = ""
        if hasattr(self, "search_var") and self.search_var.get() != "":
            self._clearing_search = True
            try:
                self.search_var.set("")
            finally:
                self._clearing_search = False
        card_builders.sync_search_clear_button(self)
        self._refresh_cards_visibility()
        try:
            if hasattr(self, "canvas") and self.canvas.winfo_exists():
                self.canvas.yview_moveto(0.0)
        except tk.TclError:
            pass
        self.refresh_scroll_region()

    def filter_settings(self, query: str) -> None:
        card_builders.sync_search_clear_button(self)
        if self._clearing_search:
            return
        self.search_query = query.strip().lower()
        self._refresh_cards_visibility()

    def clear_search(self) -> None:
        """Clear search text, reset filter, and restore active sub-tab cards."""
        if hasattr(self, "search_var") and self.search_var.get() != "":
            self.search_var.set("")
        else:
            self.search_query = ""
            card_builders.sync_search_clear_button(self)
            self._refresh_cards_visibility()

    def _sync_waiting_mode_ui(self) -> None:
        card_builders.sync_waiting_mode_ui(self)

    def _mark_dirty(self) -> None:
        """Flag unsaved settings changes in the footer outside config loading."""
        if self._loading_config or self._syncing_ag:
            return
        self._dirty = True
        startup_on = bool(self.var_startup.get())
        mini_changed = bool(self.var_mini_hud_startup.get()) != self._saved_mini_hud_startup
        msg = "● Unsaved changes — click Save to sync Startup shortcut" if (startup_on and mini_changed) else "● Unsaved changes"
        self.set_footer_status(msg, STATUS_AMBER, clear_ms=0)

    def _refresh_cards_visibility(self) -> None:
        app_grid.refresh_cards_visibility(self)

    def _cancel_footer_timer(self, event: Any = None) -> None:
        """Cancel any pending footer status clear timer safely on update or widget destroy."""
        if event is not None and getattr(event, "widget", None) is not self:
            return
        aid, self._status_after_id = self._status_after_id, None
        if aid is not None:
            try:
                self.after_cancel(aid)
            except tk.TclError:
                pass

    def set_footer_status(self, message: str, color: str = STATUS_EMERALD, clear_ms: int = 3500) -> None:
        """Display transient feedback in the footer with safe auto-clear."""
        self._cancel_footer_timer()
        lbl = getattr(self, "lbl_status", None)
        if lbl is None:
            return
        try:
            if not (self.winfo_exists() and lbl.winfo_exists()):
                return
            lbl.config(text=message, fg=color)
            if message and clear_ms > 0:
                self._status_after_id = self.after(clear_ms, self._clear_footer_status)
        except tk.TclError:
            pass

    def _clear_footer_status(self) -> None:
        self._status_after_id = None
        lbl = getattr(self, "lbl_status", None)
        try:
            if lbl is not None and self.winfo_exists() and lbl.winfo_exists():
                lbl.config(text="")
        except tk.TclError:
            pass

    def _on_reset_clicked(self) -> None:
        saved_ag, saved_mini = self._saved_close_antigravity, self._saved_mini_hud_startup
        saved_targets = dict(self._saved_app_targets)
        self.load_config(SettingsConfig(), sync_os_startup=False)
        self._saved_close_antigravity, self._saved_mini_hud_startup = saved_ag, saved_mini
        self._saved_app_targets, self._dirty = saved_targets, True
        if self.history_store is not None:
            emit = (lambda _t, r: self.on_history_event(r)) if callable(self.on_history_event) else None
            record_tray_or_hud_event(
                self.history_store, "settings_reset", "Settings Reset to Defaults",
                reason="User clicked Reset Defaults", mode=self.var_exec_mode.get(), source="gui", emit_fn=emit,
            )
        self.set_footer_status("↺ Defaults loaded — click Save to apply", STATUS_AMBER, clear_ms=0)

    def _on_save_clicked(self) -> None:
        cfg = self.get_config()
        self.config = cfg
        self._saved_close_antigravity = bool(self.var_close_antigravity.get())
        self._saved_mini_hud_startup = bool(self.var_mini_hud_startup.get())
        self._saved_app_targets = {k: bool(v.get()) for k, v in self.var_app_targets.items()}
        self._dirty = False
        if self.on_save_callback:
            self.on_save_callback(cfg)
        self.set_footer_status("✓ Settings saved", STATUS_EMERALD)

    def load_config(self, config: SettingsConfig, sync_os_startup: bool = True) -> None:
        """Load clamped SettingsConfig into controls and sync startup checkbox state."""
        self._loading_config = True
        try:
            self.config = _clone_config(config)
            c = self.config
            for vname, attr, _var_cls, default in _SCALAR_VARS:
                getattr(self, vname).set(getattr(c, attr, default))
            self.var_inactivity.set(max(1, c.user_inactivity_sec // 60))
            resolved_mon = resolve_enabled_monitors(c)
            if not getattr(c, "audio_inhibit_enabled", True):
                resolved_mon["audio"] = False
            for key, var in self.var_monitoring.items():
                var.set(True if key == "inactivity" else bool(resolved_mon.get(key, True)))
            self.var_startup.set(bool(is_startup_enabled()) if sync_os_startup else bool(getattr(c, "start_with_windows", False)))
            self.sync_mode_buttons(getattr(c, "execution_mode", "Live"))
            close_ag = getattr(c, "close_antigravity", True)
            self.var_close_antigravity.set(close_ag)
            targets = getattr(c, "app_closing_targets", {}) or {}
            for app_name, var in self.var_app_targets.items():
                var.set(close_ag if app_name == "AntiGravity" else bool(targets.get(app_name, True)))
            self._saved_close_antigravity = close_ag
            self._saved_mini_hud_startup = bool(getattr(c, "mini_hud_on_startup", True))
            self._saved_app_targets = {k: v.get() for k, v in self.var_app_targets.items()}
            self._update_all_category_states()
            app_grid.update_master_app_counter(self)
            mon_grid.sync_monitoring_counters(self)
        finally:
            self._loading_config = False
        self._dirty = False
        self._sync_waiting_mode_ui()

    def sync_timer_only_transparency(
        self,
        fullscreen_transparent: bool,
        mini_transparent: bool,
    ) -> None:
        """Sync external TimerOnlyWindow transparency toggles without altering dirty state."""
        fs_flag = bool(fullscreen_transparent)
        mini_flag = bool(mini_transparent)
        was_dirty = self._dirty
        prev_loading = self._loading_config
        self._loading_config = True
        try:
            if hasattr(self, "config") and self.config is not None:
                self.config.timer_only_fullscreen_transparent = fs_flag
                self.config.timer_only_mini_transparent = mini_flag
            if hasattr(self, "var_timer_only_fs_transparent"):
                self.var_timer_only_fs_transparent.set(fs_flag)
            if hasattr(self, "var_timer_only_mini_transparent"):
                self.var_timer_only_mini_transparent.set(mini_flag)
        finally:
            self._loading_config = prev_loading
            self._dirty = was_dirty

    def get_config(self) -> SettingsConfig:
        """Build and clamp SettingsConfig from current UI variable values."""
        close_ag = bool(self.var_close_antigravity.get())
        targets = {k: bool(v.get()) for k, v in self.var_app_targets.items()}
        targets["AntiGravity"] = close_ag
        monitoring = {
            k: (True if k == "inactivity" else bool(v.get()))
            for k, v in self.var_monitoring.items()
        }
        cfg = SettingsConfig(
            user_inactivity_sec=int(self.var_inactivity.get() * 60),
            master_shutdown_timer_min=int(self.var_timer.get()),
            simulation_timer_sec=int(self.var_sim_timer.get()),
            ai_recheck_interval_min=int(self.var_ai_recheck.get()),
            pre_shutdown_close_window_sec=int(self.var_pre_close.get()),
            waiting_mode=str(self.var_waiting_mode.get()),
            waiting_hybrid_timeout_min=int(self.var_hybrid_timeout.get()),
            cpu_threshold_pct=float(self.var_cpu.get()),
            network_threshold_kb=float(self.var_net.get()),
            audio_inhibit_enabled=bool(self.var_monitoring["audio"].get()),
            start_with_windows=bool(self.var_startup.get()),
            minimize_to_tray=bool(self.var_minimize_tray.get()),
            mini_hud_on_startup=bool(self.var_mini_hud_startup.get()),
            target_action=str(self.var_target_action.get()),
            execution_mode=str(self.var_exec_mode.get()),
            dashboard_custom_button_action=normalize_dashboard_action(self.var_dashboard_action.get()),
            timer_only_fullscreen_transparent=bool(self.var_timer_only_fs_transparent.get()),
            timer_only_mini_transparent=bool(self.var_timer_only_mini_transparent.get()),
            close_antigravity=close_ag,
            app_closing_targets=targets,
            monitoring_features=monitoring,
        )
        cfg.clamp()
        return cfg
