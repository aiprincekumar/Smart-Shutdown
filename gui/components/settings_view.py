# -*- coding: utf-8 -*-
"""
gui.components.settings_view: Tab 5 Settings Configuration Deck Component.
Department 05 Frontend & Desktop Engineering Compliant (Rule 28 < 300 lines, < 15 KB).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, Callable, Dict, List, Optional, Tuple

from core.config import SettingsConfig
from core.history.dispatch import record_tray_or_hud_event
from core.startup import is_startup_enabled
from gui.components.app_catalog import APP_CATEGORIES
from gui.components.modern_checkbox import TriStateCheckbox
from gui.components import settings_app_grid as app_grid
from gui.components import settings_card_builders as card_builders
from gui.components import settings_chrome
from gui.components import settings_config_binder as config_binder
from gui.components import settings_features_grid as feat_grid
from gui.components import settings_interface_grid as iface_grid
from gui.components import settings_monitoring_grid as mon_grid
from gui.components import settings_startup_grid as startup_grid
from gui.components.slim_scrollbar import SlimScrollableFrame
from gui.responsive import ResponsiveMetrics
from gui.theme import (
    ACCENT_CYAN, BG_BASE, BG_SUBSURFACE, BORDER_CARD, BORDER_MUTED,
    STATUS_AMBER, STATUS_EMERALD, STATUS_RED, TEXT_SECONDARY,
)

_SCALAR_VARS = config_binder._SCALAR_VARS
_clone_config = config_binder.clone_config


class SettingsView(tk.Frame):
    """Tab 5 Settings View with 8 sub-tabs, collapsible category grid, and feature/monitoring controls."""

    SUBTABS = [
        ("startup", "🚀 Startup"), ("general", "⚙️ General"), ("application", "📱 Apps"),
        ("monitoring", "📡 Monitor"), ("limits", "🎯 Limits"), ("actions", "⚡ Actions"),
        ("features", "🧩 Features"), ("interface", "🎨 Interface"),
    ]

    def __init__(self, parent: tk.Widget, config: Optional[SettingsConfig] = None, on_save: Optional[Callable[[SettingsConfig], None]] = None, on_mode_change: Optional[Callable[[str], None]] = None, **kwargs: Any):
        self.history_store = kwargs.pop("history_store", None)
        self.on_history_event = kwargs.pop("on_history_event", None)
        self.on_hud_style_change = kwargs.pop("on_hud_style_change", None)
        super().__init__(parent, bg=BG_BASE, **kwargs)
        self.config = config_binder.clone_config(config)
        self.on_save_callback, self.on_mode_change = on_save, on_mode_change
        self.active_subtab, self.search_query = "startup", ""
        self.responsive_grid_cols: int = 2
        self._responsive_tier: str = "studio"
        self._cards: List[Tuple[tk.Frame, str, str]] = []
        self._startup_sections: List[Any] = []
        self._startup_badges: Dict[str, tk.Label] = {}
        self._app_category_sections: List[Tuple[str, str, tk.Frame, tk.Frame, List[Any]]] = []
        self._category_headers: Dict[str, Tuple[tk.Label, TriStateCheckbox, tk.Label, tk.Frame]] = {}
        self._category_collapsed: Dict[str, bool] = {c[0]: False for c in APP_CATEGORIES}
        self._monitoring_sections: List[Any] = []
        self._monitoring_badges: Dict[str, tk.Label] = {}
        self._features_sections: List[Any] = []
        self._features_badges: Dict[str, tk.Label] = {}
        self._subtab_buttons: Dict[str, tk.Button] = {}
        self._mode_buttons: Dict[str, tk.Button] = {}
        self._waiting_mode_radios: Dict[str, tk.Radiobutton] = {}
        self._hybrid_radio_btn: Optional[tk.Radiobutton] = None
        self._hybrid_timeout_widgets: Dict[str, Any] = {}
        self._syncing_ag = False
        self._syncing_startup = False
        self._clearing_search = False
        self._loading_config, self._dirty = True, False
        self._saved_mini_hud_startup = bool(getattr(self.config, "mini_hud_on_startup", False))
        self._saved_startup_presentation = (
            str(getattr(self.config, "startup_launch_mode", "tray")),
            str(getattr(self.config, "startup_hud_style", "circle_mini")),
            bool(getattr(self.config, "silent_startup", False)),
        )
        self._status_after_id: Optional[str] = None
        self._init_variables()
        self._build_ui()
        self.load_config(self.config)

    def _init_variables(self) -> None:
        """Initialize Tkinter state variables for all settings, monitors, and features."""
        config_binder.init_variables(self)

    def _build_ui(self) -> None:
        """Construct toolbar, viewport, sub-tab sections, cards, and footer."""
        card_builders.build_top_toolbar(self)
        self._build_canvas_viewport()
        app_grid.build_application_toolbar(self)
        mon_grid.build_monitoring_toolbar(self)
        feat_grid.build_features_toolbar(self)
        startup_grid.build_startup_cards(self)
        card_builders.build_general_cards(self)
        app_grid.build_application_cards(self)
        mon_grid.build_monitoring_cards(self)
        card_builders.build_limits_cards(self)
        card_builders.build_actions_cards(self)
        feat_grid.build_features_cards(self)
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

    def _on_select_all_apps(self) -> None: app_grid.sync_app_targets_state(self, select_all=True)
    def _on_deselect_all_apps(self) -> None: app_grid.sync_app_targets_state(self, select_all=False)
    def _on_restore_saved_apps(self) -> None: app_grid.sync_app_targets_state(self, saved_only=True)

    def _toggle_category_collapse(self, cat_id: str) -> None:
        self._category_collapsed[cat_id] = not self._category_collapsed.get(cat_id, False)
        app_grid.apply_category_collapse(self, cat_id)
        self.refresh_scroll_region()

    def _set_all_categories_collapsed(self, collapsed: bool) -> None:
        for cat_id in self._category_collapsed:
            self._category_collapsed[cat_id] = collapsed
            app_grid.apply_category_collapse(self, cat_id)
        self.refresh_scroll_region()

    def _on_expand_all_categories(self) -> None: self._set_all_categories_collapsed(False)
    def _on_collapse_all_categories(self) -> None: self._set_all_categories_collapsed(True)

    def _update_all_category_states(self) -> None:
        for cat_id, *_ in self._app_category_sections:
            app_grid.update_category_state(self, cat_id)

    def apply_responsive_metrics(self, metrics: ResponsiveMetrics) -> None:
        """Apply 3-tier responsive columns, toolbar wrapping, and control sizing."""
        self.responsive_grid_cols = int(metrics.grid_cols)
        self._responsive_tier = str(metrics.tier)
        settings_chrome.apply_toolbar_responsive_layout(self, metrics)
        cb_sz = 20 if metrics.tier == "wide" else 18
        settings_chrome.sync_responsive_controls(self.cards_frame, metrics.slider_height, cb_sz)
        iface_grid.apply_responsive_grid_cols(self, metrics)
        self._refresh_cards_visibility()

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
        startup_grid.handle_startup_toggle(self)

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

    def _sync_waiting_mode_ui(self) -> None: card_builders.sync_waiting_mode_ui(self)
    def has_unsaved_changes(self) -> bool: return config_binder.has_unsaved_changes(self)
    def _check_dirty(self) -> bool: return config_binder.has_unsaved_changes(self)

    def _mark_dirty(self) -> None:
        """Flag unsaved settings changes in the footer outside config loading."""
        if self._loading_config or self._syncing_ag or self._syncing_startup:
            return
        self._dirty = True
        startup_on = bool(self.var_startup.get())
        cur_pres = (
            str(self.var_startup_launch_mode.get()),
            str(self.var_startup_hud_style.get()),
            bool(self.var_silent_startup.get()),
        )
        pres_changed = cur_pres != self._saved_startup_presentation
        msg = "● Unsaved changes — click Save to sync Startup shortcut" if (startup_on and pres_changed) else "● Unsaved changes"
        self.set_footer_status(msg, STATUS_AMBER, clear_ms=0)

    def _refresh_cards_visibility(self) -> None:
        app_grid.refresh_cards_visibility(self)
        feat_matched = feat_grid.refresh_features_visibility(self, self.search_query)
        empty_lbl = getattr(self, "lbl_empty_search", None)
        if empty_lbl is not None and feat_matched > 0:
            empty_lbl.pack_forget()
        self.refresh_scroll_region()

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

    def _on_cancel_clicked(self) -> None:
        """Discard unsaved edits and restore the last saved configuration."""
        self.load_config(self.config, sync_os_startup=False)
        self.set_footer_status("✕ Changes discarded", TEXT_SECONDARY)

    def _on_reset_clicked(self) -> None:
        saved_ag, saved_mini = self._saved_close_antigravity, self._saved_mini_hud_startup
        saved_pres = self._saved_startup_presentation
        saved_targets = dict(self._saved_app_targets)
        saved_features = dict(getattr(self, "_saved_features_enabled", {}) or {})
        self.load_config(SettingsConfig(), sync_os_startup=False)
        self._saved_close_antigravity, self._saved_mini_hud_startup = saved_ag, saved_mini
        self._saved_startup_presentation = saved_pres
        self._saved_app_targets = saved_targets
        self._saved_features_enabled = saved_features
        self._dirty = True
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
        self._saved_mini_hud_startup = bool(cfg.mini_hud_on_startup)
        self._saved_startup_presentation = (cfg.startup_launch_mode, cfg.startup_hud_style, cfg.silent_startup)
        self._saved_app_targets = {k: bool(v.get()) for k, v in self.var_app_targets.items()}
        self._saved_features_enabled = {k: bool(v.get()) for k, v in self.var_features.items()}
        self._dirty = False
        if self.on_save_callback:
            self.on_save_callback(cfg)
        self.set_footer_status("✓ Settings saved", STATUS_EMERALD)

    def load_config(self, config: SettingsConfig, sync_os_startup: bool = True) -> None: config_binder.load_config_into_view(self, config, sync_os_startup=sync_os_startup)
    def sync_timer_only_transparency(self, fullscreen_transparent: bool, mini_transparent: bool) -> None: config_binder.sync_timer_only_transparency(self, fullscreen_transparent, mini_transparent)
    def get_config(self) -> SettingsConfig: return config_binder.build_config_from_view(self)
