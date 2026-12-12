# -*- coding: utf-8 -*-
"""
gui.components.timer_only.window: Exclusive two-mode TimerOnlyWindow orchestrator.
Manages Full-Screen and Mini Timer HUD Only states with HWND_TOPMOST enforcement.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import sys
import tkinter as tk
from typing import Any, Callable, Dict, Optional

from core.app_closer import is_running_under_test
from core.win32_window import make_hwnd_topmost, prepare_hwnd_for_tray_hide, resolve_top_level_hwnd
from gui.components.circular_gauge import CircularCountdownGauge
from gui.components.timer_only.contracts import (
    TimerCountdownSnapshot,
    TimerOnlyViewCallbacks,
    TimerOnlyViewHandle,
    normalize_timer_only_mode,
)
from gui.components.timer_only.fullscreen_view import build_fullscreen_view
from gui.components.timer_only.mini_hud_view import build_mini_hud_view
from gui.theme import BG_BASE
from gui.window_reveal_staging import begin_alpha_staging, end_alpha_staging


class TimerOnlyWindow(tk.Toplevel):
    """Dedicated Timer Only window enforcing exclusive Full-Screen and Mini HUD modes."""

    def __init__(self, parent: tk.Tk, mode: str = "fullscreen", **kwargs: Any):
        snapshot = kwargs.pop("snapshot", None)
        transparent_fullscreen = bool(kwargs.pop("transparent_fullscreen", False))
        transparent_mini = bool(kwargs.pop("transparent_mini", False))
        on_transparency_change = kwargs.pop("on_transparency_change", None)
        super().__init__(parent, bg=BG_BASE, **kwargs)
        self.withdraw()
        self._mode: str = normalize_timer_only_mode(mode)
        self._snapshot: TimerCountdownSnapshot = snapshot if isinstance(snapshot, TimerCountdownSnapshot) else TimerCountdownSnapshot()
        self._transparent_by_mode: Dict[str, bool] = {
            "fullscreen": transparent_fullscreen,
            "mini": transparent_mini,
        }
        self._on_transparency_change: Optional[Callable[[str, bool], None]] = on_transparency_change
        self._container: Optional[tk.Frame] = None
        self._view_handle: Optional[TimerOnlyViewHandle] = None
        self._btn_transparent: Optional[Any] = None
        self._mini_context_menu: Optional[tk.Menu] = None
        self.gauge: Optional[CircularCountdownGauge] = None

        self.title("Smart Shutdown — Timer Only")
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.hide_window)
        self.bind("<Escape>", lambda _e: self.hide_window())
        self.bind("<F11>", lambda _e: self.toggle_mode())

        self._rebuild_for_mode(self._mode)
        self._reveal_atomically(focus=False)

    @property
    def mode(self) -> str:
        """Return active exclusive mode ('fullscreen' or 'mini')."""
        return self._mode

    @property
    def is_transparent(self) -> bool:
        """Return True when the active mode has transparent background enabled."""
        return bool(self._transparent_by_mode.get(self._mode, False))

    def get_mode_transparency(self, mode: str) -> bool:
        """Return persisted transparency flag for 'fullscreen' or 'mini'."""
        return bool(self._transparent_by_mode.get(normalize_timer_only_mode(mode), False))

    def set_transparent(
        self,
        enabled: bool,
        mode: Optional[str] = None,
        notify: bool = False,
    ) -> None:
        """Update transparency for the active or target mode in place."""
        target_mode = self._mode if mode is None else normalize_timer_only_mode(mode)
        flag = bool(enabled)
        self._transparent_by_mode[target_mode] = flag
        if target_mode == self._mode and self._view_handle is not None:
            self._view_handle.apply_transparency(flag)
        if notify and callable(self._on_transparency_change):
            self._on_transparency_change(target_mode, flag)

    def set_mode_transparency(self, fullscreen: bool, mini: bool) -> None:
        """Sync both mode transparency flags without resetting window coordinates."""
        self._transparent_by_mode["fullscreen"] = bool(fullscreen)
        self._transparent_by_mode["mini"] = bool(mini)
        if self._view_handle is not None:
            self._view_handle.apply_transparency(self.is_transparent)

    def toggle_transparent(self) -> bool:
        """Toggle transparency for the active mode and emit reverse sync callback."""
        target = not self.is_transparent
        self.set_transparent(target, mode=self._mode, notify=True)
        return target

    def is_visible(self) -> bool:
        """Return True when the window exists and is not withdrawn."""
        try:
            return bool(self.winfo_exists()) and self.wm_state() != "withdrawn"
        except tk.TclError:
            return False

    def _reveal_atomically(self, focus: bool = False) -> None:
        """Map TimerOnlyWindow behind alpha=0.0 staging and enforce topmost z-order."""
        saved_alpha = begin_alpha_staging(self)
        self.deiconify()
        try:
            self.attributes("-topmost", True)
        except Exception:
            pass
        self.update_idletasks()
        end_alpha_staging(self, saved_alpha)
        if focus:
            self.lift()
        self._enforce_topmost()
        if focus:
            self.focus_force()

    def show_mode(self, mode: str = "fullscreen") -> None:
        """Show the window in the requested mode ('fullscreen' or 'mini')."""
        target = normalize_timer_only_mode(mode)
        if target != self._mode or self._container is None:
            if self.is_visible():
                try:
                    self.withdraw()
                except tk.TclError:
                    pass
            self._rebuild_for_mode(target)
        elif self._view_handle is not None:
            self._view_handle.apply_transparency(self.is_transparent)
        self._reveal_atomically(focus=True)

    def set_mode(self, mode: str) -> None:
        """Switch exclusively between 'fullscreen' and 'mini' modes."""
        self.show_mode(mode)

    def toggle_mode(self) -> None:
        """Toggle between 'fullscreen' and 'mini' modes."""
        next_mode = "mini" if self._mode == "fullscreen" else "fullscreen"
        self.show_mode(next_mode)

    def hide_window(self) -> None:
        """Hide the Timer Only window without destroying it or triggering Focus Assist."""
        if self._mode == "fullscreen":
            try:
                self.attributes("-topmost", False)
            except Exception:
                pass
            if sys.platform == "win32" and not is_running_under_test():
                try:
                    hwnd = resolve_top_level_hwnd(int(self.winfo_id()))
                    if hwnd > 0:
                        prepare_hwnd_for_tray_hide(hwnd, clear_topmost=True)
                except Exception:
                    pass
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

    def _clear_active_view(self) -> None:
        """Destroy current layout container and any Mini HUD context menu cleanly."""
        if self._mini_context_menu is not None:
            try:
                self._mini_context_menu.destroy()
            except tk.TclError:
                pass
            self._mini_context_menu = None
        if self._container is not None:
            try:
                self._container.destroy()
            except tk.TclError:
                pass
            self._container = None
        self._view_handle = None
        self._btn_transparent = None
        self.gauge = None

    def _rebuild_for_mode(self, mode: str) -> None:
        """Destroy current layout and build either Full-Screen or Mini HUD layout."""
        self._mode = normalize_timer_only_mode(mode)
        self._clear_active_view()

        self.overrideredirect(True)
        self.attributes("-topmost", True)
        sw = max(800, self.winfo_screenwidth())
        sh = max(600, self.winfo_screenheight())
        callbacks = TimerOnlyViewCallbacks(
            on_switch_mode=self.toggle_mode,
            on_hide=self.hide_window,
            on_toggle_transparent=self.toggle_transparent,
        )
        active_transparent = self.get_mode_transparency(self._mode)
        if self._mode == "mini":
            handle = build_mini_hud_view(self, (sw, sh), callbacks, transparent=active_transparent)
        else:
            handle = build_fullscreen_view(self, (sw, sh), callbacks, transparent=active_transparent)

        self._view_handle = handle
        self._container = handle.container
        self.gauge = handle.gauge
        self._btn_transparent = handle.btn_transparent
        self._mini_context_menu = handle.context_menu
        self.update_idletasks()
        self.update_snapshot(self._snapshot)

    def destroy(self) -> None:
        """Clean up active Tk menus and child views before destroying the window."""
        self._clear_active_view()
        try:
            super().destroy()
        except tk.TclError:
            pass

    def _enforce_topmost(self) -> None:
        """Enforce HWND_TOPMOST for reliable overlay above other windows."""
        try:
            self.update_idletasks()
            frame_id = self.wm_frame() if hasattr(self, "wm_frame") else ""
            hwnd = int(frame_id, 16) if frame_id and frame_id != "0x0" else int(self.winfo_id())
            make_hwnd_topmost(hwnd)
        except Exception:
            pass


__all__ = ["TimerOnlyWindow"]
