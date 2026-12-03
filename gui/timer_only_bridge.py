# -*- coding: utf-8 -*-
"""gui.timer_only_bridge: Lifecycle, snapshot, and state-sync bridge for TimerOnlyWindow."""

import tkinter as tk
from typing import Any, Dict, Optional

from gui.components.timer_only import TimerCountdownSnapshot, TimerOnlyWindow, normalize_timer_only_mode


def _safe(fn: Any, *args: Any) -> Any:
    try:
        return fn(*args)
    except Exception:
        return None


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


def show_timer_only_window(app: Any, mode: str = "fullscreen") -> None:
    """Show or create app.timer_only_win in 'fullscreen' or 'mini' mode with live snapshot."""
    if not getattr(app, "_is_running", True) or (hasattr(app, "winfo_exists") and not _safe(app.winfo_exists)):
        return
    to_win = getattr(app, "timer_only_win", None)
    if to_win is None or not _safe(to_win.winfo_exists):
        to_win = TimerOnlyWindow(app, mode=mode)
        app.timer_only_win = to_win
    else:
        to_win.show_mode(mode)
    to_win.update_snapshot(build_timer_only_snapshot(app))


def toggle_timer_only_window(app: Any, mode: str) -> None:
    """Toggle TimerOnlyWindow visibility for the requested exclusive mode."""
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


def hide_fullscreen_timer_only(app: Any) -> None:
    """Withdraw a visible fullscreen TimerOnlyWindow before lifting the restored cockpit."""
    to_win = getattr(app, "timer_only_win", None)
    if to_win is not None and bool(_safe(to_win.is_visible)) and getattr(to_win, "mode", None) == "fullscreen":
        _safe(to_win.hide_window)


def destroy_timer_only_window(app: Any) -> None:
    """Destroy any live TimerOnlyWindow and clear app.timer_only_win."""
    to_win = getattr(app, "timer_only_win", None)
    if to_win is not None and _safe(to_win.winfo_exists):
        _safe(to_win.destroy)
        app.timer_only_win = None


__all__ = [
    "TimerCountdownSnapshot", "build_timer_only_snapshot", "show_timer_only_window",
    "toggle_timer_only_window", "sync_timer_only_countdown", "sync_timer_only_state",
    "hide_fullscreen_timer_only", "destroy_timer_only_window",
]
