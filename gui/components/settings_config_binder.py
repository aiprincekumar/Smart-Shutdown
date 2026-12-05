# -*- coding: utf-8 -*-
"""
gui.components.settings_config_binder: Variable initialization, config loading,
dirty-state tracking, and SettingsConfig construction for SettingsView (Rule 28 split).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import sys
import tkinter as tk
from typing import Any, Optional

from core.config import DEFAULT_APP_CLOSING_TARGETS, SettingsConfig
from core.dashboard_actions import DEFAULT_DASHBOARD_ACTION, normalize_dashboard_action
from core.feature_registry import FEATURE_SPECS, normalize_features_enabled
from core.models import DEFAULT_SIMULATION_SECONDS
from core.monitoring_registry import DEFAULT_MONITORING_FEATURES, MONITORING_FEATURE_SPECS, resolve_enabled_monitors
from core.startup import is_startup_enabled as _default_is_startup_enabled

is_startup_enabled = _default_is_startup_enabled


def _resolve_is_startup_enabled() -> Any:
    """Resolve is_startup_enabled honoring patches on either settings_config_binder or settings_view."""
    if is_startup_enabled is not _default_is_startup_enabled:
        return is_startup_enabled
    sv_mod = sys.modules.get("gui.components.settings_view")
    sv_fn = getattr(sv_mod, "is_startup_enabled", None) if sv_mod is not None else None
    return sv_fn if sv_fn is not None else is_startup_enabled
from gui.components import settings_app_grid as app_grid
from gui.components import settings_features_grid as feat_grid
from gui.components import settings_monitoring_grid as mon_grid
from gui.components import settings_startup_grid as startup_grid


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
    ("var_startup_launch_mode", "startup_launch_mode", tk.StringVar, "tray"),
    ("var_startup_hud_style", "startup_hud_style", tk.StringVar, "circle_mini"),
    ("var_silent_startup", "silent_startup", tk.BooleanVar, False),
    ("var_start_minimized_tray", "start_minimized_to_tray", tk.BooleanVar, True),
    ("var_mini_hud_startup", "mini_hud_on_startup", tk.BooleanVar, False),
    ("var_show_native_titlebar", "show_native_titlebar", tk.BooleanVar, False),
    ("var_target_action", "target_action", tk.StringVar, "Shutdown"),
    ("var_dashboard_action", "dashboard_custom_button_action", tk.StringVar, DEFAULT_DASHBOARD_ACTION),
    ("var_timer_only_fs_transparent", "timer_only_fullscreen_transparent", tk.BooleanVar, False),
    ("var_timer_only_mini_transparent", "timer_only_mini_transparent", tk.BooleanVar, True),
)


def clone_config(config: Optional[SettingsConfig]) -> SettingsConfig:
    """Return a deep-cloned, clamped SettingsConfig so UI edits never alias app.config."""
    cloned = SettingsConfig.from_dict(config.to_dict()) if config is not None else SettingsConfig()
    cloned.clamp()
    return cloned


def init_variables(view: Any) -> None:
    """Initialize Tkinter state variables for all settings, 14 monitors, and 9 features."""
    c = view.config
    view.var_startup = tk.BooleanVar(value=False)
    view.var_inactivity = tk.IntVar(value=max(1, c.user_inactivity_sec // 60))
    view.var_exec_mode = tk.StringVar(value=getattr(c, "execution_mode", "Live"))
    view.var_close_antigravity = tk.BooleanVar(value=getattr(c, "close_antigravity", True))
    for vname, attr, var_cls, default in _SCALAR_VARS:
        setattr(view, vname, var_cls(value=getattr(c, attr, default)))
    view.var_monitoring = {
        spec.key: tk.BooleanVar(value=(spec.group == "required")) for spec in MONITORING_FEATURE_SPECS
    }
    view.var_audio = view.var_monitoring["audio"]
    resolved_feat = normalize_features_enabled(getattr(c, "features_enabled", None))
    view.var_features = {
        spec.key: tk.BooleanVar(value=bool(resolved_feat.get(spec.key, spec.default_enabled)))
        for spec in FEATURE_SPECS
    }
    t = getattr(c, "app_closing_targets", {}) or {}
    view.var_app_targets = {k: tk.BooleanVar(value=bool(t.get(k, v))) for k, v in DEFAULT_APP_CLOSING_TARGETS.items()}
    _bind_variable_traces(view)
    view._saved_close_antigravity = view.var_close_antigravity.get()
    view._saved_app_targets = {k: v.get() for k, v in view.var_app_targets.items()}
    view._saved_features_enabled = {k: v.get() for k, v in view.var_features.items()}


def _bind_variable_traces(view: Any) -> None:
    """Attach synchronization and dirty-state traces to all SettingsView variables."""
    if "AntiGravity" in view.var_app_targets:
        view.var_app_targets["AntiGravity"].set(view.var_close_antigravity.get())
        view.var_app_targets["AntiGravity"].trace_add("write", lambda *_: view._sync_antigravity(True))
    view.var_close_antigravity.trace_add("write", lambda *_: view._sync_antigravity(False))
    view.var_waiting_mode.trace_add("write", lambda *_: view._sync_waiting_mode_ui())
    view.var_hybrid_timeout.trace_add("write", lambda *_: view._sync_waiting_mode_ui())
    for svar in (view.var_startup, view.var_startup_launch_mode, view.var_startup_hud_style, view.var_silent_startup):
        svar.trace_add("write", lambda *_: startup_grid.sync_startup_ui_state(view))
    for vname, *_ in _SCALAR_VARS:
        getattr(view, vname).trace_add("write", lambda *_: view._mark_dirty())
    for var in (
        view.var_inactivity,
        view.var_close_antigravity,
        *view.var_app_targets.values(),
        *view.var_monitoring.values(),
        *view.var_features.values(),
    ):
        var.trace_add("write", lambda *_: view._mark_dirty())


def load_config_into_view(view: Any, config: SettingsConfig, sync_os_startup: bool = True) -> None:
    """Load clamped SettingsConfig into controls and sync startup/monitor/feature counters."""
    view._loading_config = True
    try:
        view.config = clone_config(config)
        c = view.config
        for vname, attr, _var_cls, default in _SCALAR_VARS:
            getattr(view, vname).set(getattr(c, attr, default))
        view.var_inactivity.set(max(1, c.user_inactivity_sec // 60))
        resolved_mon = resolve_enabled_monitors(c)
        if not getattr(c, "audio_inhibit_enabled", True):
            resolved_mon["audio"] = False
        for key, var in view.var_monitoring.items():
            var.set(True if key == "inactivity" else bool(resolved_mon.get(key, DEFAULT_MONITORING_FEATURES.get(key, False))))
        resolved_feat = normalize_features_enabled(getattr(c, "features_enabled", None))
        for key, var in view.var_features.items():
            var.set(bool(resolved_feat.get(key, True)))
        view.var_startup.set(bool(_resolve_is_startup_enabled()()) if sync_os_startup else bool(getattr(c, "start_with_windows", False)))
        view.sync_mode_buttons(getattr(c, "execution_mode", "Live"))
        close_ag = getattr(c, "close_antigravity", True)
        view.var_close_antigravity.set(close_ag)
        targets = getattr(c, "app_closing_targets", {}) or {}
        for app_name, var in view.var_app_targets.items():
            var.set(close_ag if app_name == "AntiGravity" else bool(targets.get(app_name, True)))
        view._saved_close_antigravity = close_ag
        view._saved_mini_hud_startup = bool(getattr(c, "mini_hud_on_startup", False))
        view._saved_startup_presentation = (
            str(getattr(c, "startup_launch_mode", "tray")),
            str(getattr(c, "startup_hud_style", "circle_mini")),
            bool(getattr(c, "silent_startup", False)),
        )
        view._saved_app_targets = {k: v.get() for k, v in view.var_app_targets.items()}
        view._saved_features_enabled = {k: v.get() for k, v in view.var_features.items()}
        view._update_all_category_states()
        app_grid.update_master_app_counter(view)
        mon_grid.sync_monitoring_counters(view)
        feat_grid.sync_features_counters(view)
    finally:
        view._loading_config = False
    view._dirty = False
    view._sync_waiting_mode_ui()
    startup_grid.sync_startup_ui_state(view)


def sync_timer_only_transparency(view: Any, fullscreen_transparent: bool, mini_transparent: bool) -> None:
    """Sync external TimerOnlyWindow transparency toggles without altering dirty state."""
    fs_flag = bool(fullscreen_transparent)
    mini_flag = bool(mini_transparent)
    was_dirty = view._dirty
    prev_loading = view._loading_config
    view._loading_config = True
    try:
        if hasattr(view, "config") and view.config is not None:
            view.config.timer_only_fullscreen_transparent = fs_flag
            view.config.timer_only_mini_transparent = mini_flag
        if hasattr(view, "var_timer_only_fs_transparent"):
            view.var_timer_only_fs_transparent.set(fs_flag)
        if hasattr(view, "var_timer_only_mini_transparent"):
            view.var_timer_only_mini_transparent.set(mini_flag)
    finally:
        view._loading_config = prev_loading
        view._dirty = was_dirty


def build_config_from_view(view: Any) -> SettingsConfig:
    """Build and clamp SettingsConfig from current UI variable values."""
    close_ag = bool(view.var_close_antigravity.get())
    targets = {k: bool(v.get()) for k, v in view.var_app_targets.items()}
    targets["AntiGravity"] = close_ag
    monitoring = {
        k: (True if k == "inactivity" else bool(v.get()))
        for k, v in view.var_monitoring.items()
    }
    features = normalize_features_enabled({k: bool(v.get()) for k, v in view.var_features.items()})
    launch_mode = str(view.var_startup_launch_mode.get() or "tray")
    hud_style = str(view.var_startup_hud_style.get() or "circle_mini")
    silent_startup = bool(view.var_silent_startup.get())
    cfg = SettingsConfig(
        user_inactivity_sec=int(view.var_inactivity.get() * 60),
        master_shutdown_timer_min=int(view.var_timer.get()),
        simulation_timer_sec=int(view.var_sim_timer.get()),
        ai_recheck_interval_min=int(view.var_ai_recheck.get()),
        pre_shutdown_close_window_sec=int(view.var_pre_close.get()),
        waiting_mode=str(view.var_waiting_mode.get()),
        waiting_hybrid_timeout_min=int(view.var_hybrid_timeout.get()),
        cpu_threshold_pct=float(view.var_cpu.get()),
        network_threshold_kb=float(view.var_net.get()),
        audio_inhibit_enabled=bool(view.var_monitoring["audio"].get()),
        start_with_windows=bool(view.var_startup.get()),
        startup_launch_mode=launch_mode,
        startup_hud_style=hud_style,
        silent_startup=silent_startup,
        start_minimized_to_tray=(launch_mode == "tray"),
        minimize_to_tray=bool(view.var_minimize_tray.get()),
        mini_hud_on_startup=(launch_mode == "mini_hud"),
        show_native_titlebar=bool(view.var_show_native_titlebar.get()),
        target_action=str(view.var_target_action.get()),
        execution_mode=str(view.var_exec_mode.get()),
        dashboard_custom_button_action=normalize_dashboard_action(view.var_dashboard_action.get()),
        timer_only_fullscreen_transparent=bool(view.var_timer_only_fs_transparent.get()),
        timer_only_mini_transparent=bool(view.var_timer_only_mini_transparent.get()),
        close_antigravity=close_ag,
        app_closing_targets=targets,
        monitoring_features=monitoring,
        features_enabled=features,
    )
    cfg.clamp()
    return cfg


def has_unsaved_changes(view: Any) -> bool:
    """Return True if any SettingsView control has diverged from saved configuration."""
    if bool(getattr(view, "_dirty", False)):
        return True
    saved_feat = getattr(view, "_saved_features_enabled", None)
    var_feat = getattr(view, "var_features", None)
    if saved_feat is not None and var_feat is not None:
        current_feat = {k: bool(v.get()) for k, v in var_feat.items()}
        if current_feat != saved_feat:
            return True
    return False
