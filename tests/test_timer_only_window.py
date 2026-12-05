# -*- coding: utf-8 -*-
"""Comprehensive offscreen Tk, parity, anti-clipping, sync, and lifecycle tests for TimerOnlyWindow."""

from contextlib import ExitStack
import math
import os
from types import SimpleNamespace
import tkinter as tk
import tkinter.font as tkfont
from typing import Any, Optional, Tuple
import unittest
from unittest.mock import patch

os.environ.setdefault("ANTIGRAVITY_TEST_MODE", "1")

from core.config import SettingsConfig
from core.coordinator import SentinelCoordinator
from core.history import HistoryStore
from gui.app_event_bridge import apply_save_settings, cleanup_app_runtime
from gui.components.circular_gauge import CircularCountdownGauge
from gui.components.dashboard_view import DashboardView
from gui.components.timer_only_window import MINI_GAUGE_SIZE, MINI_HUD_SIZE, TimerOnlyWindow
from gui.unified_app import UnifiedSentinelApp

_PARITY_TAGS = ("track_outer", "track_inner", "halo_outer", "arc_outer", "cap_outer", "arc_inner", "cap_inner")
_PARITY_STATES = (
    ("active", 720, 900, False, 0.0, 60.0, "IDLE_MONITORING", True),
    ("idle", 900, 900, False, 0.0, 60.0, "IDLE_MONITORING", False),
    ("away", 480, 900, False, 30.0, 120.0, "COUNTDOWN_ACTIVE", False),
    ("paused", 450, 900, True, 15.0, 120.0, "COUNTDOWN_ACTIVE", False),
    ("critical", 20, 900, False, 45.0, 60.0, "COUNTDOWN_ACTIVE", False),
)


def _patch_app(stack: ExitStack) -> None:
    """Isolate OS tray, startup, hardware telemetry, and disk I/O for hermetic app tests."""
    net = SimpleNamespace(bytes_recv=0, bytes_sent=0)
    sys_m = {
        "ram_percent": 30.0, "ram_used_gb": 4.0, "ram_total_gb": 16.0, "disk_percent": 40.0,
        "disk_used_gb": 100.0, "disk_total_gb": 250.0, "gpu_percent": None, "gpu_temp_c": None,
        "igpu_percent": None, "igpu_temp_c": None, "battery_percent": None, "battery_plugged": None, "uptime_sec": 120,
    }
    tree = {"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}
    for tgt, val in (
        ("gui.app_event_bridge.save_settings_config", True), ("gui.app_event_bridge.sync_windows_startup", None),
        ("gui.components.settings_view.is_startup_enabled", False), ("core.audio.is_audio_stream_active", False),
        ("core.process_tree.get_process_tree_telemetry", tree), ("core.process_tree.is_process_tree_busy", False),
        ("psutil.cpu_percent", 2.0), ("psutil.net_io_counters", net), ("core.telemetry_collector.collect_system_metrics", sys_m),
        ("core.input_hook.get_last_input_tick", 1000), ("core.input_hook.get_user_idle_seconds", 0.0),
        ("core.input_hook.get_idle_seconds", 0.0), ("gui.unified_app.create_system_tray_icon", None),
        ("gui.unified_app.start_tray_icon", False),
    ):
        stack.enter_context(patch(tgt, return_value=val))


def _make_app(stack: ExitStack, cfg: Optional[SettingsConfig] = None) -> Tuple[UnifiedSentinelApp, HistoryStore]:
    """Create a hermetic UnifiedSentinelApp instance backed by an in-memory HistoryStore."""
    _patch_app(stack)
    store = HistoryStore(db_path=None)
    config = cfg or SettingsConfig(execution_mode="Simulation")
    coord = SentinelCoordinator(config=config, dry_run=True, history_store=store)
    app = UnifiedSentinelApp(coordinator=coord, config=config, dry_run=True, auto_start=False)
    app.attributes("-alpha", 0.0)
    return app, store


def _assert_gauge_parity(case: unittest.TestCase, ref: CircularCountdownGauge, cmp_g: CircularCountdownGauge) -> None:
    """Assert labels, colors, and concentric canvas rings match between two gauges."""
    for attr in ("lbl_clock", "lbl_subtitle", "lbl_inactivity"):
        r_lbl, c_lbl = getattr(ref, attr), getattr(cmp_g, attr)
        case.assertEqual(c_lbl.cget("text"), r_lbl.cget("text"))
        case.assertEqual(c_lbl.cget("fg"), r_lbl.cget("fg"))
    for tag in _PARITY_TAGS:
        r_ids, c_ids = ref.canvas.find_withtag(tag), cmp_g.canvas.find_withtag(tag)
        case.assertEqual(bool(c_ids), bool(r_ids), f"Tag mismatch for {tag}")
        if r_ids and c_ids:
            opt = "fill" if tag.startswith("cap") else "outline"
            case.assertEqual(cmp_g.canvas.itemcget(c_ids[0], opt), ref.canvas.itemcget(r_ids[0], opt))


class TestTimerOnlyWindow(unittest.TestCase):
    """Unit, parity, geometry, font-fit, and input tests for TimerOnlyWindow."""

    def setUp(self) -> None:
        self.root = tk.Tk()
        self.root.withdraw()

    def tearDown(self) -> None:
        try:
            self.root.destroy()
        except Exception:
            pass

    def test_gauge_cloning_parity_and_dashboard_268_preserved(self) -> None:
        g268 = CircularCountdownGauge(self.root, size=268)
        self.assertEqual(g268._geom.clock_font[1], 36)
        self.assertEqual(g268._geom.sub_font[1], 9)
        self.assertEqual(g268._geom.inner_radius, 102.0)
        self.assertEqual(g268._geom.outer_radius, 116.0)
        dash = DashboardView(self.root)
        win_fs = TimerOnlyWindow(self.root, mode="fullscreen")
        win_mini = TimerOnlyWindow(self.root, mode="mini")
        try:
            for name, rem, total, paused, idle_s, thresh_s, st, has_in in _PARITY_STATES:
                with self.subTest(state=name):
                    kw = {"idle_sec": idle_s, "idle_threshold": thresh_s, "state_name": st, "has_user_input": has_in}
                    dash.gauge_card.update_countdown(rem, total, paused, **kw)
                    win_fs.update_countdown(rem, total, paused, **kw)
                    win_mini.update_countdown(rem, total, paused, **kw)
                    _assert_gauge_parity(self, dash.gauge_card, win_fs.gauge)
                    _assert_gauge_parity(self, dash.gauge_card, win_mini.gauge)
        finally:
            win_fs.destroy(); win_mini.destroy(); dash.destroy(); g268.destroy()

    def test_exclusive_two_modes_invalid_clamp_and_keys(self) -> None:
        for bad_mode in ("normal", "windowed", ""):
            win_bad = TimerOnlyWindow(self.root, mode=bad_mode)
            self.assertEqual(win_bad.mode, "fullscreen")
            win_bad.destroy()

        win = TimerOnlyWindow(self.root, mode="fullscreen")
        try:
            win.attributes("-alpha", 0.0)
            win.focus_force()
            win.update()
            sw, sh = max(800, win.winfo_screenwidth()), max(600, win.winfo_screenheight())
            self.assertTrue(win.geometry().startswith(f"{sw}x{sh}+0+0"))
            win.event_generate("<F11>")
            win.update()
            self.assertEqual(win.mode, "mini")
            self.assertEqual(win.gauge._geom.size, MINI_GAUGE_SIZE)
            self.assertTrue(win.gauge._compact)
            self.assertEqual(win.winfo_width(), MINI_HUD_SIZE)
            self.assertEqual(win.winfo_height(), MINI_HUD_SIZE)
            win.focus_force()
            win.update()
            win.event_generate("<Escape>")
            self.assertFalse(win.is_visible())
        finally:
            win.destroy()

    def test_mini_hud_empirical_font_fit_and_circle_fit(self) -> None:
        win = TimerOnlyWindow(self.root, mode="mini")
        try:
            win.attributes("-alpha", 0.0)
            g = win.gauge._geom
            clr_rad = g.inner_radius - (g.inner_width / 2.0)
            clr_diam = clr_rad * 2.0
            f_sub = tkfont.Font(root=self.root, font=win.gauge.lbl_subtitle.cget("font"))
            cases = (
                ("MINUTES REMAINING", 900, 900, False, 0.0, 60.0, "IDLE_MONITORING", False, "USER IDLE"),
                ("COUNTDOWN PAUSED", 600, 900, True, 0.0, 60.0, "COUNTDOWN_ACTIVE", False, "USER AWAY"),
                ("MINUTES REMAINING", 300, 900, False, 3599.0, 3600.0, "COUNTDOWN_ACTIVE", False, "AWAY: 59:59 / 60:00"),
                ("MINUTES REMAINING", 300, 900, False, 59.0, 60.0, "ACTIVE", True, "ACTIVE: 00:59 / 01:00"),
            )
            for exp_sub, rem, total, paused, idle_s, thresh_s, st, has_in, exp_inac in cases:
                win.update_countdown(rem, total, paused, idle_sec=idle_s, idle_threshold=thresh_s, state_name=st, has_user_input=has_in)
                win.update_idletasks()
                self.assertEqual(win.gauge.lbl_subtitle.cget("text"), exp_sub)
                self.assertEqual(win.gauge.lbl_inactivity.cget("text"), exp_inac)
                req_w, req_h = win.gauge.center_frame.winfo_reqwidth(), win.gauge.center_frame.winfo_reqheight()
                self.assertLess(math.hypot(req_w / 2.0, req_h / 2.0), clr_rad)
            for txt in ("MINUTES REMAINING", "COUNTDOWN PAUSED", "AWAY: 59:59 / 60:00", "ACTIVE: 00:59 / 01:00", "USER IDLE"):
                self.assertLess(f_sub.measure(txt), clr_diam)
        finally:
            win.destroy()

    def test_mini_hud_bindings_drag_clamp_dblclick_and_right_click(self) -> None:
        win = TimerOnlyWindow(self.root, mode="mini")
        try:
            win.attributes("-alpha", 0.0)
            win.update()
            descendants = (
                win._container, win.gauge, win.gauge.canvas, win.gauge.center_frame,
                win.gauge.lbl_clock, win.gauge.lbl_subtitle, win.gauge.lbl_inactivity,
            )
            for widget in descendants:
                for seq in ("<ButtonPress-1>", "<B1-Motion>", "<Double-Button-1>", "<Button-3>"):
                    self.assertTrue(bool(widget.bind(seq)), f"Missing {seq} on {widget}")

            sw, sh = max(800, win.winfo_screenwidth()), max(600, win.winfo_screenheight())
            x0, y0 = win.winfo_x(), win.winfo_y()
            win.gauge.lbl_clock.event_generate("<ButtonPress-1>", x=4, y=4, rootx=x0 + 4, rooty=y0 + 4)
            win.gauge.lbl_clock.event_generate("<B1-Motion>", x=4, y=4, rootx=x0 + 99999, rooty=y0 + 99999)
            win.update()
            self.assertEqual((win.winfo_x(), win.winfo_y()), (sw - MINI_HUD_SIZE, sh - MINI_HUD_SIZE))
            win.gauge.lbl_clock.event_generate("<B1-Motion>", x=4, y=4, rootx=-99999, rooty=-99999)
            win.update()
            self.assertEqual((win.winfo_x(), win.winfo_y()), (0, 0))

            for _ in range(2):
                win.gauge.lbl_inactivity.event_generate("<ButtonPress-1>", x=2, y=2)
                win.gauge.lbl_inactivity.event_generate("<ButtonRelease-1>", x=2, y=2)
            win.update()
            self.assertEqual(win.mode, "fullscreen")
            win.set_mode("mini")
            win.update()
            win.gauge.lbl_subtitle.event_generate("<Button-3>", rootx=50, rooty=50)
            self.assertEqual(getattr(win, "_last_context_menu_pos", None), (50, 50))
            self.assertTrue(win.is_visible())
            menu = win._mini_context_menu
            self.assertIsNotNone(menu)
            labels = [menu.entrycget(i, "label") for i in range((menu.index("end") or 0) + 1) if menu.type(i) != "separator"]
            for expected in ("Transparent Background", "Full-Screen Timer", "Hide Mini Timer HUD"):
                self.assertIn(expected, labels)
            menu.invoke(menu.index("Hide Mini Timer HUD"))
            self.assertFalse(win.is_visible())
            win.show_mode("mini"); win.focus_force(); win.update()
            win.event_generate("<Escape>")
            self.assertFalse(win.is_visible())
        finally:
            win.destroy()


class TestTimerOnlyAppIntegration(unittest.TestCase):
    """Integration tests for UnifiedSentinelApp live sync, toggles, preservation, and teardown."""

    def test_default_button_opens_live_snapshot_and_syncs_states(self) -> None:
        with ExitStack() as stack:
            app, store = _make_app(stack)
            try:
                self.assertEqual(app.dashboard_view.btn_custom_action.cget("text"), "⏱ Timer Only")
                self.assertIs(app.dashboard_view.btn_monitor, app.dashboard_view.btn_custom_action)
                app.coordinator.remaining_countdown_seconds = 420
                app._last_telemetry_snapshot.update({"remaining": 420, "idle_sec": 35.0, "idle_threshold": 60.0, "has_user_input": False})
                app.dashboard_view.btn_custom_action.invoke()
                to_win = app.timer_only_win
                self.assertIsNotNone(to_win)
                to_win.attributes("-alpha", 0.0)
                self.assertEqual(to_win.mode, "fullscreen")
                self.assertEqual(to_win.gauge.lbl_clock.cget("text"), "07:00")
                self.assertEqual(to_win.gauge.lbl_inactivity.cget("text"), "AWAY: 00:35 / 01:00")

                app.coordinator.remaining_countdown_seconds = 360
                app._last_telemetry_snapshot.update({"remaining": 360, "has_user_input": True})
                app.update_countdown_display(360, 900, is_paused=False, idle_sec=10.0, idle_threshold=60.0)
                app._update_state_display("ACTIVE", context={"remaining": 360, "has_user_input": True, "idle_sec": 10.0, "idle_threshold": 60.0})
                self.assertEqual(to_win.gauge.lbl_clock.cget("text"), "06:00")
                self.assertEqual(to_win.gauge.lbl_inactivity.cget("text"), "ACTIVE: 00:10 / 01:00")

                app.update_countdown_display(360, 900, is_paused=True, idle_sec=0.0, idle_threshold=60.0)
                self.assertEqual(to_win.gauge.lbl_subtitle.cget("text"), "COUNTDOWN PAUSED")
                app._update_state_display("IDLE_MONITORING", context={"has_user_input": False, "idle_sec": 0.0, "idle_threshold": 60.0})
                self.assertEqual(to_win.gauge.lbl_inactivity.cget("text"), "USER IDLE")

                app.toggle_timer_only_fullscreen()
                self.assertFalse(to_win.is_visible())
                app.toggle_timer_only_mini()
                self.assertTrue(to_win.is_visible())
                self.assertEqual(to_win.mode, "mini")
                app.toggle_timer_only_mini()
                self.assertFalse(to_win.is_visible())
            finally:
                app.destroy(); store.close()

    def test_settings_toggle_monitor_preservation_mini_overlay_and_teardown(self) -> None:
        with ExitStack() as stack:
            app, store = _make_app(stack)
            try:
                app.show_timer_only("fullscreen")
                app.timer_only_win.attributes("-alpha", 0.0)
                self.assertTrue(app.timer_only_win.is_visible())
                app.restore_master_window()
                self.assertFalse(app.timer_only_win.is_visible())

                cfg2 = SettingsConfig(
                    execution_mode="Simulation",
                    dashboard_custom_button_action="toggle_monitor",
                    startup_hud_style="compact",
                )
                apply_save_settings(app, cfg2)
                self.assertEqual(app.dashboard_view.btn_custom_action.cget("text"), "🖥 Toggle Monitor")
                with patch("gui.dashboard_action_bridge.toggle_monitor_power_off", return_value=True) as dpms_mock:
                    app.dashboard_view.btn_custom_action.invoke()
                    dpms_mock.assert_called_once()
                self.assertFalse(app.timer_only_win.is_visible())

                app._toggle_mini_hud()
                self.assertIsNotNone(app.mini_hud)
                app.mini_hud.attributes("-alpha", 0.0)
                app.mini_hud.update_idletasks()
                self.assertTrue(app.mini_hud.geometry().startswith("220x65+"))

                cleanup_app_runtime(app)
                self.assertIsNone(app.timer_only_win)
            finally:
                app.destroy(); store.close()


if __name__ == "__main__":
    unittest.main()
