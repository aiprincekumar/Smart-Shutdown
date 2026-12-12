# -*- coding: utf-8 -*-
"""tests.helpers.smooth_render_fakes: Shared Win32 redraw, Tk spy, and tray-restore doubles."""

from contextlib import ExitStack, contextmanager
import tkinter as tk
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import core.win32_window as win32_window


def make_redraw_user32(events: list[tuple[str, object]] | None = None) -> SimpleNamespace:
    """Build a fake user32 namespace for WM_SETREDRAW, SetWindowPos, and RedrawWindow."""
    if events is None:
        return SimpleNamespace(
            SendMessageW=MagicMock(return_value=0),
            RedrawWindow=MagicMock(return_value=1),
        )
    return SimpleNamespace(
        SendMessageW=MagicMock(side_effect=lambda h, m, w, _l: events.append(("msg", (h.value, m, w))) or 0),
        SetWindowPos=MagicMock(side_effect=lambda h, _i, _x, _y, _cx, _cy, f: events.append(("swp", (h.value, f))) or 1),
        RedrawWindow=MagicMock(side_effect=lambda h, _r, _g, f: events.append(("redraw", (h.value, f))) or 1),
    )


@contextmanager
def win32_redraw_patches(fake_u32: object, platform: str = "win32"):
    """Patch win32_window platform and cached user32 bindings for redraw unit tests."""
    with (
        patch.object(win32_window, "_USER32_CONFIGURED", False),
        patch.object(win32_window, "_USER32_CONFIGURED_REF", None),
        patch.object(win32_window.sys, "platform", platform),
        patch.object(win32_window.ctypes, "windll", SimpleNamespace(user32=fake_u32)),
    ):
        yield


def make_reveal_tk_spy() -> tuple[MagicMock, list[tuple[str, object]]]:
    """Build a tk.Tk spec spy with zero-arg-only flush_responsive_layout and lifecycle trace."""
    tk_events: list[tuple[str, object]] = []
    tk_mock = MagicMock(spec=tk.Tk)
    tk_mock.wm_state.return_value = "withdrawn"
    tk_mock.geometry.return_value = "780x520+0+0"
    tk_mock.winfo_id.return_value = 321
    tk_mock.attributes.side_effect = lambda opt, val=None: 1.0 if val is None else tk_events.append(("alpha", val))

    def _flush_zero_arg_only(*args, **kwargs):
        if args or kwargs:
            raise TypeError("zero-arg only")
        tk_events.append(("flush_fallback", None))

    tk_mock.flush_responsive_layout = MagicMock(side_effect=_flush_zero_arg_only)
    tk_mock.update_idletasks.side_effect = lambda: tk_events.append(("update_idletasks", None))
    tk_mock.deiconify.side_effect = lambda: tk_events.append(("deiconify", None))
    tk_mock.state.side_effect = lambda s: tk_events.append(("state", s))
    tk_mock.apply_titlebar_mode = MagicMock(side_effect=lambda: tk_events.append(("apply_titlebar_mode", None)))
    tk_mock.lift.side_effect = lambda: tk_events.append(("lift", None))
    tk_mock.focus_force.side_effect = lambda: tk_events.append(("focus_force", None))
    return tk_mock, tk_events


def make_mapped_tk_spy() -> tuple[MagicMock, list[tuple[str, object]]]:
    """Build a mapped tk.Tk spec spy recording maximize/restore bridge calls."""
    trace: list[tuple[str, object]] = []
    tk_app = MagicMock(spec=tk.Tk)
    tk_app._is_maximized, tk_app._drag_state = False, None
    tk_app.wm_state.return_value = "normal"
    tk_app.winfo_id.return_value = 432
    tk_app.geometry.side_effect = lambda g=None: "780x520+10+10" if g is None else trace.append(("geometry", g))
    tk_app.title_bar = SimpleNamespace(set_maximized=lambda m: trace.append(("set_maximized", m)))
    tk_app.responsive_controller = SimpleNamespace(cancel=lambda: trace.append(("ctrl_cancel", None)))
    tk_app.flush_responsive_layout = MagicMock(side_effect=lambda target_size=None: trace.append(("flush", target_size)))
    tk_app.update_idletasks.side_effect = lambda: trace.append(("update_idletasks", None))
    return tk_app, trace


def make_freeze_recorder(trace: list[tuple[str, object]]):
    """Return a freeze_window_redraw fake recording enter/exit lifecycle events."""

    @contextmanager
    def _fake_freeze(hwnd: int):
        trace.append(("freeze_enter", hwnd))
        try:
            yield
        finally:
            trace.append(("freeze_exit", hwnd))

    return _fake_freeze


def make_freeze_hwnd_recorder(seen_hwnds: list[int]):
    """Return a freeze_window_redraw fake recording only entered HWNDs."""

    @contextmanager
    def _fake_freeze(hwnd: int):
        seen_hwnds.append(hwnd)
        yield

    return _fake_freeze


def trace_tray_restore(app, restore_fn) -> tuple[list[tuple[str, object]], MagicMock]:
    """Invoke tray restore while recording flush/deiconify order and after_idle calls."""
    trace: list[tuple[str, object]] = []
    orig_flush = app.flush_responsive_layout
    orig_deiconify = app.deiconify

    def _spy_flush(target_size=None):
        trace.append(("flush", (app.wm_state(), target_size)))
        return orig_flush(target_size=target_size)

    def _spy_deiconify():
        trace.append(("deiconify", app.wm_state()))
        return orig_deiconify()

    with (
        patch.object(app, "flush_responsive_layout", side_effect=_spy_flush),
        patch.object(app, "deiconify", side_effect=_spy_deiconify),
        patch.object(app, "after_idle") as idle_spy,
    ):
        restore_fn(app)
    return trace, idle_spy


def make_timer_only_test_host(root: tk.Tk) -> None:
    """Attach minimal TimerOnlyWindow host attributes onto a hidden Tk root."""
    root._is_running = True
    root.config = SimpleNamespace(
        timer_only_fullscreen_transparent=False,
        timer_only_mini_transparent=True,
        monitoring_features={"timer_only": True},
    )
    root.total_countdown_seconds = 900
    root.coordinator = SimpleNamespace(is_paused=False, state="COUNTDOWN_ACTIVE")
    root._merged_context = lambda: {"remaining": 420, "idle_sec": 35.0, "idle_threshold": 60.0, "state": "COUNTDOWN_ACTIVE"}
    root._coord_state_name = lambda: "COUNTDOWN_ACTIVE"


def install_timer_only_reveal_spies(stack: ExitStack, to_mod, events: list[tuple[str, object]]) -> None:
    """Install withdraw, _rebuild_for_mode, and deiconify spies on TimerOnlyWindow."""
    orig_wd = to_mod.TimerOnlyWindow.withdraw
    orig_di = to_mod.TimerOnlyWindow.deiconify
    orig_rb = to_mod.TimerOnlyWindow._rebuild_for_mode

    def _wd(win):
        events.append(("withdraw", getattr(win, "_container", None) is None))
        return orig_wd(win)

    def _rb(win, mode):
        events.append(("rebuild", mode))
        return orig_rb(win, mode)

    def _di(win):
        txt = win.gauge.lbl_clock.cget("text") if win.gauge is not None else ""
        events.append(("deiconify", (win.wm_state(), txt)))
        return orig_di(win)

    stack.enter_context(patch.object(to_mod.TimerOnlyWindow, "withdraw", _wd))
    stack.enter_context(patch.object(to_mod.TimerOnlyWindow, "_rebuild_for_mode", _rb))
    stack.enter_context(patch.object(to_mod.TimerOnlyWindow, "deiconify", _di))
