# -*- coding: utf-8 -*-
"""gui.window_chrome_bridge: Work-area maximize/restore, frameless titlebar mode, taskbar minimize, and drag."""

import sys, time
import tkinter as tk
from typing import Any, Dict, Optional, Tuple

from core.win32_window import (
    apply_frameless_window_styles,
    freeze_window_redraw,
    get_cursor_pos,
    get_primary_work_area,
    get_window_rect,
    move_hwnd_pos,
    resolve_top_level_hwnd,
    show_window_minimized,
)
from gui.window_reveal_staging import coerce_valid_size, flush_app_layout, parse_geometry_size

_DRAG_ANTI_STARVATION_SEC = 0.008


def _is_override_redirect(app: Any) -> bool:
    """Return True when the window currently has Tk override-redirect enabled."""
    try:
        return bool(app.overrideredirect())
    except Exception:
        return False


def _resolve_window_hwnd(app: Any) -> int:
    """Resolve top-level Win32 HWND for a Tk window (wrapper parent when present)."""
    if sys.platform != "win32":
        return 0
    try:
        app.update_idletasks()
        return resolve_top_level_hwnd(int(app.winfo_id()))
    except Exception:
        return 0


def _apply_frameless_win32_styles(hwnd: int) -> None:
    """Ensure frameless window shows in taskbar (WS_EX_APPWINDOW) and supports minimize."""
    if sys.platform != "win32" or not hwnd:
        return
    apply_frameless_window_styles(int(hwnd))


def get_windows_work_area(app: Any) -> Tuple[int, int, int, int]:
    """Return (left, top, right, bottom) of the primary monitor work area via SPI_GETWORKAREA."""
    area = get_primary_work_area()
    if area is not None:
        return area
    return (0, 0, int(app.winfo_screenwidth()), int(app.winfo_screenheight()))


def _unlock_dashboard_pills_on_restore(app: Any) -> None:
    """Reset stale wide PillButton PhotoImages on restore before layout propagation."""
    dv = getattr(app, "dashboard_view", None)
    if dv is None or not isinstance(app, tk.Misc):
        return
    for attr in ("btn_pause", "btn_snooze", "btn_custom_action", "btn_abort", "btn_bypass", "btn_shutdown"):
        btn = getattr(dv, attr, None)
        sync_fn = getattr(btn, "sync_minimum_width", None)
        if callable(sync_fn):
            try:
                sync_fn()
            except Exception:
                pass


def _resolve_mapped_hwnd(app: Any) -> int:
    """Resolve top-level Win32 HWND when app is a mapped Tk window, else 0."""
    if sys.platform != "win32" or not isinstance(app, tk.Misc):
        return 0
    try:
        return 0 if app.wm_state() == "withdrawn" else resolve_top_level_hwnd(int(app.winfo_id()))
    except Exception:
        return 0


def _sync_layout_after_max_restore(
    app: Any, restoring: bool, target_size: Optional[Tuple[int, int]] = None
) -> None:
    """Synchronously flush responsive layout and perform one idle pass inside freeze."""
    _ = restoring
    ctrl = getattr(app, "responsive_controller", None)
    if callable(getattr(ctrl, "cancel", None)):
        try: ctrl.cancel()
        except Exception: pass
    flush_app_layout(app, target_size=target_size)
    if callable(getattr(app, "update_idletasks", None)):
        try: app.update_idletasks()
        except Exception: pass


def toggle_maximize_restore(app: Any) -> None:
    """Toggle between work-area maximized size and saved normal geometry atomically."""
    _cancel_pending_drag(app)
    restoring = bool(getattr(app, "_is_maximized", False))
    if not restoring:
        app._restore_geometry = app.geometry()
        left, top, right, bottom = get_windows_work_area(app)
        w, h = max(100, right - left), max(100, bottom - top)
        target_geom: Optional[str] = f"{w}x{h}+{left}+{top}"
        target_size: Optional[Tuple[int, int]] = (w, h)
        app._is_maximized = True
    else:
        app._is_maximized = False
        restore_geom = getattr(app, "_restore_geometry", None)
        target_geom = restore_geom if restore_geom else None
        target_size = parse_geometry_size(restore_geom) or coerce_valid_size(getattr(app, "_startup_size", None))
    with freeze_window_redraw(_resolve_mapped_hwnd(app)):
        app.geometry(target_geom) if target_geom is not None else app._center_window()
        tb = getattr(app, "title_bar", None)
        if tb is not None and hasattr(tb, "set_maximized"):
            tb.set_maximized(app._is_maximized)
        _sync_layout_after_max_restore(app, restoring, target_size=target_size)


def _minimize_frameless_fallback(app: Any) -> None:
    """Fallback for non-Windows override-redirect windows where iconify() raises TclError."""
    def _restore_override(_event: Any = None) -> None:
        try:
            if _event is not None and getattr(_event, "widget", app) is not app:
                return
            if not getattr(app, "_frameless_restore_pending", False):
                return
            if app.wm_state() != "normal":
                return
            app._frameless_restore_pending = False
            app.overrideredirect(True)
        except Exception:
            pass

    app._frameless_restore_pending = True
    if not getattr(app, "_frameless_map_bound", False):
        app.bind("<Map>", _restore_override, add="+")
        app._frameless_map_bound = True
    app.overrideredirect(False)
    app.iconify()


def minimize_to_taskbar(app: Any) -> None:
    """Minimize app cleanly to taskbar in both native and frameless (overrideredirect) modes."""
    if not _is_override_redirect(app):
        app.update_idletasks()
        app.iconify()
        app.update_idletasks()
        return
    hwnd = _resolve_window_hwnd(app)
    if hwnd:
        _apply_frameless_win32_styles(hwnd)
        show_window_minimized(hwnd)
        app.update_idletasks()
        return
    _minimize_frameless_fallback(app)


def _resolve_drag_hwnd(app: Any) -> int:
    """Resolve Win32 HWND once on drag start; return 0 for mocks or non-Win32."""
    if sys.platform != "win32":
        return 0
    if isinstance(app, tk.Misc):
        return _resolve_window_hwnd(app)
    winfo_id = getattr(app, "winfo_id", None)
    if callable(winfo_id):
        try:
            wid = winfo_id()
            if isinstance(wid, int) and not isinstance(wid, bool) and wid > 0:
                return _resolve_window_hwnd(app)
        except Exception:
            return 0
    return 0


def _cancel_after_idle_handle(app: Any, state: Dict[str, Any]) -> None:
    """Cancel an active after_idle handle on app without raising."""
    after_id = state.get("after_id")
    state["after_id"] = None
    if after_id is None:
        return
    after_cancel = getattr(app, "after_cancel", None)
    if callable(after_cancel):
        try:
            after_cancel(after_id)
        except Exception:
            pass


def _cancel_pending_drag(app: Any) -> None:
    """Cancel any pending coalesced drag callback and reset active drag flags."""
    state = getattr(app, "_drag_state", None)
    if not isinstance(state, dict):
        return
    _cancel_after_idle_handle(app, state)
    state["pending_pos"] = None
    state["active"] = False
    state["moved"] = False


def _capture_win32_drag_origin(
    hwnd: int, event: Any
) -> Tuple[bool, Optional[Tuple[int, int]], Optional[Tuple[int, int]]]:
    """Capture Win32 cursor and window start coordinates for live OS pointer drags."""
    if (
        sys.platform != "win32"
        or hwnd <= 0
        or not isinstance(event, tk.Event)
        or getattr(event, "send_event", False)
    ):
        return (False, None, None)
    cur = get_cursor_pos()
    rect = get_window_rect(hwnd)
    if cur is None or rect is None:
        return (False, None, None)
    return (True, cur, (rect[0], rect[1]))


def _make_drag_state(
    active: bool,
    hwnd: int,
    tk_offset: Optional[Tuple[int, int]],
    win32_origin: Tuple[bool, Optional[Tuple[int, int]], Optional[Tuple[int, int]]],
) -> Dict[str, Any]:
    """Create initial coalesced drag state dictionary."""
    use_win32, cur_start, win_start = win32_origin
    return {
        "active": active,
        "hwnd": hwnd,
        "use_win32_coords": use_win32,
        "win32_cursor_start": cur_start,
        "win32_win_start": win_start,
        "tk_event_start": None,
        "tk_offset": tk_offset,
        "pending_pos": None,
        "last_applied_pos": None,
        "after_id": None,
        "scheduled_ts": 0.0,
        "moved": False,
    }


def _ensure_drag_state(app: Any) -> Dict[str, Any]:
    """Return existing drag state or construct fallback state from _drag_offset."""
    state = getattr(app, "_drag_state", None)
    if isinstance(state, dict):
        return state
    state = _make_drag_state(True, 0, None, (False, None, None))
    app._drag_state = state
    return state


def _try_win32_drag_target(event: Any, state: Dict[str, Any]) -> Optional[Tuple[int, int]]:
    """Return Win32 screen-space drag target, or None if Tk fallback is required."""
    if not state.get("use_win32_coords"):
        return None
    cur = get_cursor_pos()
    cur_start = state.get("win32_cursor_start")
    win_start = state.get("win32_win_start")
    if cur is None or cur_start is None or win_start is None:
        return None
    tk_start = state.get("tk_event_start")
    if cur == cur_start and getattr(event, "time", None) == 0 and tk_start is not None:
        if (int(event.x_root), int(event.y_root)) != tk_start:
            state["use_win32_coords"] = False
            return None
    return (win_start[0] + (cur[0] - cur_start[0]), win_start[1] + (cur[1] - cur_start[1]))


def _compute_drag_target(app: Any, event: Any, state: Dict[str, Any]) -> Tuple[int, int]:
    """Compute target (x, y) using Win32 pointer delta or Tk fallback coordinates."""
    win32_pos = _try_win32_drag_target(event, state)
    if win32_pos is not None:
        return win32_pos
    tk_offset = state.get("tk_offset")
    dx, dy = getattr(app, "_drag_offset", (0, 0)) if tk_offset is None else tk_offset
    return (int(event.x_root) - dx, int(event.y_root) - dy)


def _apply_drag_position(app: Any, nx: int, ny: int, hwnd: int) -> None:
    """Move window via Win32 SetWindowPos when HWND is valid, else app.geometry()."""
    if sys.platform == "win32" and hwnd > 0 and move_hwnd_pos(hwnd, nx, ny):
        return
    app.geometry(f"+{nx}+{ny}")


def _flush_titlebar_drag(app: Any) -> None:
    """Apply latest pending coalesced drag target if frameless guards still hold."""
    state = getattr(app, "_drag_state", None)
    if not isinstance(state, dict):
        return
    state["after_id"] = None
    pos = state.get("pending_pos")
    state["pending_pos"] = None
    if pos is None or getattr(app, "_is_maximized", False) or not _is_override_redirect(app):
        return
    if pos == state.get("last_applied_pos"):
        return
    _apply_drag_position(app, pos[0], pos[1], int(state.get("hwnd", 0)))
    state["last_applied_pos"] = pos
    state["moved"] = True


def _schedule_or_flush_drag(app: Any, state: Dict[str, Any]) -> None:
    """Coalesce motion updates via after_idle with anti-starvation flush safeguard."""
    if not isinstance(app, tk.Misc):
        _flush_titlebar_drag(app)
        return
    if state.get("after_id") is None:
        state["scheduled_ts"] = time.perf_counter()
        state["after_id"] = app.after_idle(lambda a=app: _flush_titlebar_drag(a))
        return
    if (time.perf_counter() - float(state.get("scheduled_ts", 0.0))) >= _DRAG_ANTI_STARVATION_SEC:
        _cancel_after_idle_handle(app, state)
        _flush_titlebar_drag(app)


def _should_use_native_drag(app: Any, event: Any, hwnd: int) -> bool:
    """Return False: WM_NCLBUTTONDOWN modal loops panic Tk timers and stall clicks."""
    # Synchronous SendMessageW(WM_NCLBUTTONDOWN) releases the GIL during DefWindowProcW SC_MOVE,
    # causing Tk WM_TIMER callbacks to abort (PyEval_RestoreThread tstate==NULL); PostMessageW also
    # triggers a ~506ms DragDetect stall on stationary clicks. Coalesced SetWindowPos is crash-free.
    _ = (app, event, hwnd)
    return False


def _on_titlebar_drag_start(app: Any, event: Any) -> Optional[str]:
    """Arm coalesced 64-bit Win32/Tk drag state on pointer press without modal loops."""
    _cancel_pending_drag(app)
    tk_offset = (int(event.x_root) - int(app.winfo_x()), int(event.y_root) - int(app.winfo_y()))
    app._drag_offset = tk_offset
    if getattr(app, "_is_maximized", False) or not _is_override_redirect(app):
        app._drag_state = _make_drag_state(False, 0, tk_offset, (False, None, None))
        return None
    hwnd = _resolve_drag_hwnd(app)
    win32_origin = _capture_win32_drag_origin(hwnd, event)
    state = _make_drag_state(True, hwnd, tk_offset, win32_origin)
    state["tk_event_start"] = (int(event.x_root), int(event.y_root))
    app._drag_state = state
    return None


def _on_titlebar_drag_motion(app: Any, event: Any) -> None:
    """Record coalesced motion target and schedule/flush window position update."""
    if getattr(app, "_is_maximized", False) or not _is_override_redirect(app):
        return
    state = _ensure_drag_state(app)
    if not state.get("active", True):
        return
    pos = _compute_drag_target(app, event, state)
    pending = state.get("pending_pos")
    if pos == state.get("last_applied_pos") and (pending is None or pending == pos):
        return
    state["pending_pos"] = pos
    _schedule_or_flush_drag(app, state)


def _on_titlebar_drag_end(app: Any, event: Any = None) -> None:
    """Flush remaining drag target and sync Tk coordinate cache once at release."""
    _ = event
    state = getattr(app, "_drag_state", None)
    if not isinstance(state, dict):
        return
    _cancel_after_idle_handle(app, state)
    _flush_titlebar_drag(app)
    if state.get("moved") and int(state.get("hwnd", 0)) > 0 and isinstance(app, tk.Misc):
        try:
            app.update_idletasks()
        except Exception:
            pass
    state["active"] = False
    state["pending_pos"] = None
    state["after_id"] = None


def _resolve_draggable_targets(tb: Any) -> Tuple[Any, ...]:
    """Resolve deduplicated non-button titlebar widgets eligible for dragging."""
    excluded = {
        getattr(tb, name, None)
        for name in ("btn_mode", "btn_hud", "btn_min", "btn_max", "btn_close")
    }
    getter = getattr(tb, "get_draggable_widgets", None)
    if callable(getter):
        raw_targets = list(getter())
    else:
        raw_targets = [tb] + [
            getattr(tb, attr, None)
            for attr in ("left_cluster", "right_cluster", "lbl_branding", "pill_ai", "pill_sentinel")
        ]
    seen: set[int] = set()
    targets: list[Any] = []
    for w in raw_targets:
        if w is None or w in excluded or isinstance(w, tk.Button):
            continue
        wid = id(w)
        if wid in seen:
            continue
        seen.add(wid)
        targets.append(w)
    return tuple(targets)


def bind_titlebar_drag(app: Any) -> None:
    """Bind custom mouse-drag handlers once to all non-button titlebar surfaces."""
    tb = getattr(app, "title_bar", None)
    if tb is None:
        return
    for w in _resolve_draggable_targets(tb):
        if getattr(w, "_titlebar_drag_bound", False):
            continue
        w.bind("<ButtonPress-1>", lambda e, a=app: _on_titlebar_drag_start(a, e), add="+")
        w.bind("<B1-Motion>", lambda e, a=app: _on_titlebar_drag_motion(a, e), add="+")
        w.bind("<ButtonRelease-1>", lambda e, a=app: _on_titlebar_drag_end(a, e), add="+")
        w._titlebar_drag_bound = True


def apply_titlebar_mode(app: Any, show_native: Optional[bool] = None) -> None:
    """Apply native Windows title bar ON/OFF with WS_EX_APPWINDOW taskbar support."""
    _cancel_pending_drag(app)
    native = bool(getattr(app.config, "show_native_titlebar", False)) if show_native is None else bool(show_native)
    ovr = not native
    changed = (not isinstance(app, tk.Misc)) or (_is_override_redirect(app) != ovr)
    if changed:
        app.overrideredirect(ovr)
        app.update_idletasks()
    if native:
        app._frameless_styles_applied = False; return
    bind_titlebar_drag(app)
    if changed or getattr(app, "_frameless_styles_applied", False) is not True:
        _apply_frameless_win32_styles(_resolve_window_hwnd(app))
        app._frameless_styles_applied = True
