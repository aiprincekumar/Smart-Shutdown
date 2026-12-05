# -*- coding: utf-8 -*-
"""
gui.history_bridge: Zero-Tk history persistence bridge helpers for UnifiedSentinelApp
and gui.app_event_bridge. Rule 28 compliant (< 120 L, <= 4 params, CC <= 10).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from typing import Any, Dict, Optional

from core.history.dispatch import (
    record_settings_change,
    record_startup_event,
    record_tray_or_hud_event,
)


def resolve_app_history_store(app: Any) -> Any:
    """Resolve active HistoryStore attached to app or its coordinator."""
    return getattr(app, "history_store", None) or getattr(getattr(app, "coordinator", None), "history_store", None)


def append_app_history_record(app: Any, rec: Optional[Dict[str, Any]]) -> None:
    """Append a persisted history record to app.history_view if mounted."""
    if rec is not None and hasattr(app, "history_view"):
        app.history_view.append_persisted_event(rec)


def _app_mode_str(app: Any) -> str:
    """Return active coordinator mode string safely."""
    mode = getattr(getattr(app, "coordinator", None), "target_mode", None)
    return str(getattr(mode, "value", "") or "")


def hydrate_app_history_view(app: Any) -> None:
    """Hydrate HistoryView from attached SQLite WAL store without blocking startup."""
    store = resolve_app_history_store(app)
    if store is not None and hasattr(app, "history_view"):
        app.history_view.load_events(store.get_events())


def record_saved_settings_history(app: Any, old_dict: Dict[str, Any], new_cfg: Any, old_start: bool) -> None:
    """Record settings_saved diff and startup_toggled (only if changed via Save Settings)."""
    store = resolve_app_history_store(app)
    if store is None:
        return
    mode_val = _app_mode_str(app)
    new_dict = new_cfg.to_dict() if hasattr(new_cfg, "to_dict") else {}
    rec = record_settings_change(store, old_dict, new_dict, source="gui", mode=mode_val)
    append_app_history_record(app, rec)
    new_start = bool(getattr(new_cfg, "start_with_windows", False))
    if new_start != bool(old_start):
        st_rec = record_startup_event(
            store, new_start, bool(getattr(new_cfg, "mini_hud_on_startup", False)),
            source="gui", mode=mode_val, reason="Settings saved",
            countdown=int(new_cfg.master_shutdown_timer_min * 60),
            idle_buffer=int(new_cfg.user_inactivity_sec),
            launch_mode=str(getattr(new_cfg, "startup_launch_mode", "tray")),
            hud_style=str(getattr(new_cfg, "startup_hud_style", "circle_mini")),
            silent_startup=bool(getattr(new_cfg, "silent_startup", False)),
        )
        append_app_history_record(app, st_rec)


def record_tray_dock_history(app: Any, tray_available: bool) -> None:
    """Record tray_docked session event and append to HistoryView."""
    store = resolve_app_history_store(app)
    reason = "Docked to Windows system tray" if tray_available else "Tray unavailable; minimized to taskbar"
    rec = record_tray_or_hud_event(
        store, "tray_docked", "Docked to System Tray" if tray_available else "Minimized (Tray Unavailable)",
        reason=reason, mode=_app_mode_str(app), source="gui",
        metadata={"visible": False, "tray_available": bool(tray_available), "source": "gui"},
    )
    append_app_history_record(app, rec)


def record_mini_hud_history(app: Any, visible: bool, source: str = "tray") -> None:
    """Record mini_hud_toggled session event and append to HistoryView."""
    store = resolve_app_history_store(app)
    rec = record_tray_or_hud_event(
        store, "mini_hud_toggled", "Floating Mini-HUD Shown" if visible else "Floating Mini-HUD Hidden",
        reason="Mini-HUD visibility toggled", mode=_app_mode_str(app), source=source,
        metadata={"visible": bool(visible), "tray_available": bool(getattr(app, "tray_icon", None) is not None), "source": source},
    )
    append_app_history_record(app, rec)


def record_window_restore_history(app: Any, source: str = "gui") -> None:
    """Record window_restored session event and append to HistoryView."""
    store = resolve_app_history_store(app)
    rec = record_tray_or_hud_event(
        store, "window_restored", "Master Cockpit Restored",
        reason="Master cockpit restored from Mini-HUD / Tray", mode=_app_mode_str(app), source=source,
        metadata={"visible": True, "tray_available": bool(getattr(app, "tray_icon", None) is not None), "source": source},
    )
    append_app_history_record(app, rec)


__all__ = [
    "resolve_app_history_store",
    "append_app_history_record",
    "hydrate_app_history_view",
    "record_saved_settings_history",
    "record_tray_dock_history",
    "record_mini_hud_history",
    "record_window_restore_history",
]
