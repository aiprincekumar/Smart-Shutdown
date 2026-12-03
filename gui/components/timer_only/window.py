# -*- coding: utf-8 -*-
"""
gui.components.timer_only.window: Exclusive two-mode TimerOnlyWindow orchestrator.
Manages Full-Screen and Mini Timer HUD Only states with HWND_TOPMOST enforcement.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, Optional

from core.win32_window import make_hwnd_topmost
from gui.components.circular_gauge import CircularCountdownGauge
from gui.components.timer_only.contracts import (
    TimerCountdownSnapshot,
    normalize_timer_only_mode,
)
from gui.components.timer_only.fullscreen_view import build_fullscreen_view
from gui.components.timer_only.mini_hud_view import build_mini_hud_view
from gui.theme import BG_BASE


class TimerOnlyWindow(tk.Toplevel):
    """Dedicated Timer Only window enforcing exclusive Full-Screen and Mini HUD modes."""

    def __init__(self, parent: tk.Tk, mode: str = "fullscreen", **kwargs: Any):
        super().__init__(parent, bg=BG_BASE, **kwargs)
        self._mode: str = normalize_timer_only_mode(mode)
        self._snapshot: TimerCountdownSnapshot = TimerCountdownSnapshot()
        self._container: Optional[tk.Frame] = None
        self.gauge: Optional[CircularCountdownGauge] = None

        self.title("Smart Shutdown — Timer Only")
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.hide_window)
        self.bind("<Escape>", lambda _e: self.hide_window())
        self.bind("<F11>", lambda _e: self.toggle_mode())

        self._rebuild_for_mode(self._mode)

    @property
    def mode(self) -> str:
        """Return active exclusive mode ('fullscreen' or 'mini')."""
        return self._mode

    def is_visible(self) -> bool:
        """Return True when the window exists and is not withdrawn."""
        try:
            return bool(self.winfo_exists()) and self.wm_state() != "withdrawn"
        except tk.TclError:
            return False

    def show_mode(self, mode: str = "fullscreen") -> None:
        """Show the window in the requested mode ('fullscreen' or 'mini')."""
        target = normalize_timer_only_mode(mode)
        if target != self._mode or self._container is None:
            self._rebuild_for_mode(target)
        self.deiconify()
        self.lift()
        self._enforce_topmost()
        self.focus_force()

    def set_mode(self, mode: str) -> None:
        """Switch exclusively between 'fullscreen' and 'mini' modes."""
        self.show_mode(mode)

    def toggle_mode(self) -> None:
        """Toggle between 'fullscreen' and 'mini' modes."""
        next_mode = "mini" if self._mode == "fullscreen" else "fullscreen"
        self.show_mode(next_mode)

    def hide_window(self) -> None:
        """Hide the Timer Only window without destroying it."""
        try:
            self.withdraw()
        except tk.TclError:
            pass

    def update_snapshot(self, snapshot: TimerCountdownSnapshot) -> None:
        """Store and render a TimerCountdownSnapshot onto the active gauge."""
        self._snapshot = snapshot
        if self.gauge is not None:
            self.gauge.update_countdown(
                snapshot.remaining_sec,
                snapshot.total_sec,
                snapshot.is_paused,
                idle_sec=snapshot.idle_sec,
                idle_threshold=snapshot.idle_threshold,
                state_name=snapshot.state_name,
                has_user_input=snapshot.has_user_input,
            )

    def update_countdown(
        self,
        remaining_sec: int,
        total_sec: int,
        is_paused: bool = False,
        **opts: Any,
    ) -> None:
        """Forward live countdown and inactivity telemetry to the active CircularCountdownGauge."""
        snapshot = TimerCountdownSnapshot(
            remaining_sec=remaining_sec,
            total_sec=total_sec,
            is_paused=is_paused,
            idle_sec=opts.get("idle_sec"),
            idle_threshold=opts.get("idle_threshold"),
            state_name=opts.get("state_name"),
            has_user_input=opts.get("has_user_input"),
        )
        self.update_snapshot(snapshot)

    def _rebuild_for_mode(self, mode: str) -> None:
        """Destroy current layout and build either Full-Screen or Mini HUD layout."""
        self._mode = normalize_timer_only_mode(mode)
        if self._container is not None:
            self._container.destroy()
            self._container = None
            self.gauge = None

        self.overrideredirect(True)
        self.attributes("-topmost", True)
        sw = max(800, self.winfo_screenwidth())
        sh = max(600, self.winfo_screenheight())

        if self._mode == "mini":
            self._container, self.gauge = build_mini_hud_view(
                self,
                (sw, sh),
                lambda: self.set_mode("fullscreen"),
                self.hide_window,
            )
        else:
            self._container, self.gauge = build_fullscreen_view(
                self,
                (sw, sh),
                lambda: self.set_mode("mini"),
                self.hide_window,
            )

        self._enforce_topmost()
        self.update_snapshot(self._snapshot)

    def _enforce_topmost(self) -> None:
        """Enforce HWND_TOPMOST for reliable overlay above other windows."""
        try:
            hwnd = int(self.wm_frame(), 16) if hasattr(self, "wm_frame") else self.winfo_id()
            make_hwnd_topmost(hwnd)
        except Exception:
            pass


__all__ = ["TimerOnlyWindow"]
