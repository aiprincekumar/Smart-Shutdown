# -*- coding: utf-8 -*-
"""gui.timer_only_bridge: Lifecycle, snapshot, and state-sync bridge for TimerOnlyWindow."""

import tkinter as tk
from typing import Any, Dict, Optional, Tuple

from core.app_closer import is_running_under_test
from core.config import save_settings_config
from core.feature_registry import gate_feature_action
from gui.components.timer_only import TimerCountdownSnapshot, TimerOnlyWindow, normalize_timer_only_mode


def _safe(fn: Any, *args: Any) -> Any:
    try:
        return fn(*args)
    except Exception:
        return None


def _transparency_flags_from_config(app: Any, config: Any = None) -> Tuple[bool, bool]:
    """Read per-mode TimerOnlyWindow transparency flags from config safely."""
    cfg = config if config is not None else getattr(app, "config", None)
    return (
        bool(getattr(cfg, "timer_only_fullscreen_transparent", False)),
        bool(getattr(cfg, "timer_only_mini_transparent", True)),
    )


def build_timer_only_snapshot(app: Any, context: Optional[Dict[str, Any]] = None) -> TimerCountdownSnapshot:
    """Build a synchronized TimerCountdownSnapshot from app context and coordinator state."""
    ctx = context if context is not None else (app._merged_context() if hasattr(app, "_merged_context") else {})
    if not isinstance(ctx, dict):
        ctx = {}
    rem_val = ctx.get("remaining")
    if rem_val is None:
        rem_val = app._rem() if hasattr(app, "_rem") else getattr(app, "total_countdown_seconds", 900)
    total = max(1, int(getattr(app, "total_countdown_seconds", 900)))
    coord = getattr(app, "coordinator", None)
    is_paused = bool(ctx.get("is_paused", getattr(coord, "is_paused", False)))
    state_name = ctx.get("state", app._coord_state_name() if hasattr(app, "_coord_state_name") else None)
    return TimerCountdownSnapshot(
        remaining_sec=max(0, int(rem_val)), total_sec=total, is_paused=is_paused,
        idle_sec=ctx.get("idle_sec"), idle_threshold=ctx.get("idle_threshold", ctx.get("inactivity_threshold_sec")),
        state_name=state_name, has_user_input=ctx.get("has_user_input"),
    )


def _gate_timer_only(app: Any, context: str) -> bool:
    """Gate Timer Only Window display/toggle via feature_registry with terminal warning."""
    if gate_feature_action(
        "timer_only",
        config=getattr(app, "config", None),
        logger=getattr(app, "logger", None),
        context=context,
    ):
        return True
    term = getattr(app, "terminal", None)
    if term is not None and hasattr(term, "append_log"):
        _safe(term.append_log, "Timer Only Window is disabled in Settings > Features.", "warn")
    return False


def show_timer_only_window(app: Any, mode: str = "fullscreen") -> None:
    """Show or create app.timer_only_win in 'fullscreen' or 'mini' mode with live snapshot."""
    if not _gate_timer_only(app, "timer_only_bridge.show"):
        return
    if not getattr(app, "_is_running", True) or (hasattr(app, "winfo_exists") and not _safe(app.winfo_exists)):
        return
    fs_t, mini_t = _transparency_flags_from_config(app)
    snap = build_timer_only_snapshot(app)
    to_win = getattr(app, "timer_only_win", None)
    if to_win is None or not _safe(to_win.winfo_exists):
        to_win = TimerOnlyWindow(
            app,
            mode=mode,
            snapshot=snap,
            transparent_fullscreen=fs_t,
            transparent_mini=mini_t,
            on_transparency_change=lambda m, flag: handle_timer_only_transparency_change(app, m, flag),
        )
        app.timer_only_win = to_win
    else:
        _safe(to_win.set_mode_transparency, fs_t, mini_t)
        to_win.update_snapshot(snap)
        to_win.show_mode(mode)


def sync_timer_only_transparency(app: Any, config: Any = None) -> None:
    """Push per-mode transparency flags live to an existing TimerOnlyWindow."""
    to_win = getattr(app, "timer_only_win", None)
    if to_win is None or not _safe(to_win.winfo_exists):
        return
    fs_t, mini_t = _transparency_flags_from_config(app, config)
    _safe(to_win.set_mode_transparency, fs_t, mini_t)


def _persist_transparency_config(app: Any, cfg: Any) -> None:
    """Clamp, propagate to coordinator, and persist updated transparency settings."""
    if hasattr(cfg, "clamp"):
        cfg.clamp()
    coord = getattr(app, "coordinator", None)
    if hasattr(coord, "update_config"):
        _safe(coord.update_config, cfg)
    if not is_running_under_test():
        _safe(save_settings_config, cfg)
    if hasattr(app, "_last_saved_config_dict") and hasattr(cfg, "to_dict"):
        app._last_saved_config_dict = cfg.to_dict()


def _sync_settings_view_transparency(app: Any, cfg: Any) -> None:
    """Sync per-mode transparency toggles to an active SettingsView if present."""
    sv = getattr(app, "settings_view", None)
    if sv is None or not _safe(sv.winfo_exists) or not hasattr(sv, "sync_timer_only_transparency"):
        return
    fs_t, mini_t = _transparency_flags_from_config(app, cfg)
    _safe(sv.sync_timer_only_transparency, fs_t, mini_t)


def _log_transparency_change(app: Any, target_mode: str, enabled: bool) -> None:
    """Append a status log entry when TimerOnlyWindow transparency changes."""
    term = getattr(app, "terminal", None)
    if not hasattr(term, "append_log"):
        return
    mode_lbl = "Full-Screen" if target_mode == "fullscreen" else "Mini HUD"
    state_lbl = "Transparent" if enabled else "Solid"
    _safe(term.append_log, f"Timer Only ({mode_lbl}) background set to {state_lbl}.", "info")


def handle_timer_only_transparency_change(app: Any, mode: str, enabled: bool) -> None:
    """Persist and propagate in-window TimerOnlyWindow transparency changes to app and SettingsView."""
    cfg = getattr(app, "config", None)
    if cfg is None:
        return
    target_mode = normalize_timer_only_mode(mode)
    field_name = "timer_only_fullscreen_transparent" if target_mode == "fullscreen" else "timer_only_mini_transparent"
    setattr(cfg, field_name, bool(enabled))
    _persist_transparency_config(app, cfg)
    _sync_settings_view_transparency(app, cfg)
    _log_transparency_change(app, target_mode, enabled)


def toggle_timer_only_window(app: Any, mode: str) -> None:
    """Toggle TimerOnlyWindow visibility for the requested exclusive mode."""
    if not _gate_timer_only(app, "timer_only_bridge.toggle"):
        return
    target = normalize_timer_only_mode(mode)
    to_win = getattr(app, "timer_only_win", None)
    if to_win is not None and _safe(to_win.winfo_exists) and _safe(to_win.is_visible) and getattr(to_win, "mode", None) == target:
        to_win.hide_window()
        return
    show_timer_only_window(app, target)


def sync_timer_only_countdown(app: Any, snapshot: TimerCountdownSnapshot) -> None:
    """Push live countdown snapshot to an existing TimerOnlyWindow safely."""
    to_win = getattr(app, "timer_only_win", None)
    if to_win is None:
        return
    try:
        if to_win.winfo_exists():
            to_win.update_snapshot(snapshot)
    except tk.TclError:
        pass


def sync_timer_only_state(app: Any, state_name: str, context: Optional[Dict[str, Any]] = None) -> None:
    """Sync coordinator/presence state transitions into an active TimerOnlyWindow."""
    to_win = getattr(app, "timer_only_win", None)
    if to_win is None:
        return
    try:
        if not to_win.winfo_exists():
            return
        base = context if isinstance(context, dict) else (app._merged_context() if hasattr(app, "_merged_context") else {})
        merged = dict(base) if isinstance(base, dict) else {}
        merged["state"] = state_name
        to_win.update_snapshot(build_timer_only_snapshot(app, context=merged))
    except Exception:
        pass


def hide_fullscreen_timer_only(app: Any) -> bool:
    """Withdraw a visible fullscreen TimerOnlyWindow; return True when one was hidden."""
    to_win = getattr(app, "timer_only_win", None)
    if to_win is not None and bool(_safe(to_win.is_visible)) and getattr(to_win, "mode", None) == "fullscreen":
        _safe(to_win.hide_window)
        return True
    return False


def destroy_timer_only_window(app: Any) -> None:
    """Destroy any live TimerOnlyWindow and clear app.timer_only_win."""
    to_win = getattr(app, "timer_only_win", None)
    if to_win is not None and _safe(to_win.winfo_exists):
        _safe(to_win.destroy)
        app.timer_only_win = None


__all__ = [
    "TimerCountdownSnapshot", "build_timer_only_snapshot", "show_timer_only_window",
    "toggle_timer_only_window", "sync_timer_only_countdown", "sync_timer_only_state",
    "sync_timer_only_transparency", "handle_timer_only_transparency_change",
    "hide_fullscreen_timer_only", "destroy_timer_only_window",
]
