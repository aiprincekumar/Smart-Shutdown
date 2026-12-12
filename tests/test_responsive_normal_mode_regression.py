# -*- coding: utf-8 -*-
"""Regression suite for DPI-aware normal-mode geometry, tray restore, and Dashboard pill safety."""

from contextlib import ExitStack
import tkinter as tk
import tkinter.font as tkfont
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from core.config import SettingsConfig
from core.dashboard_actions import get_dashboard_action_spec
import core.win32_dpi as win32_dpi
from gui.responsive import (
    compute_dpi_compensated_metrics, compute_dpi_window_bounds, resolve_gauge_font_scale,
)
from gui.tray_lifecycle import restore_master_window_from_tray
from gui.unified_app import UnifiedSentinelApp

_ACTION_ATTRS = ("btn_pause", "btn_snooze", "btn_custom_action", "btn_abort", "btn_bypass", "btn_shutdown")


def _enter_app_patches(stack: ExitStack, dpi_scale: float = 1.0, work_area=None) -> None:
    """Isolate hardware, tray, and Win32 DPI state for deterministic offscreen app tests."""
    net = SimpleNamespace(bytes_recv=0, bytes_sent=0)
    tree = {"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}
    aware = dpi_scale > 1.001
    for tgt, val in (
        ("gui.app_event_bridge.save_settings_config", True),
        ("gui.app_event_bridge.sync_windows_startup", None),
        ("gui.components.settings_view.is_startup_enabled", False),
        ("core.audio.is_audio_stream_active", False),
        ("core.process_tree.get_process_tree_telemetry", tree),
        ("core.process_tree.is_process_tree_busy", False),
        ("psutil.cpu_percent", 2.0),
        ("psutil.net_io_counters", net),
        ("core.input_hook.get_last_input_tick", 1000),
        ("core.input_hook.get_user_idle_seconds", 0.0),
        ("core.input_hook.get_idle_seconds", 0.0),
    ):
        stack.enter_context(patch(tgt, return_value=val))
    stack.enter_context(patch("gui.unified_app.create_system_tray_icon", return_value=MagicMock()))
    stack.enter_context(patch("gui.unified_app.start_tray_icon", return_value=True))
    stack.enter_context(patch("gui.unified_app.enable_app_dpi_awareness", return_value="per_monitor_v2"))
    stack.enter_context(patch("gui.responsive_controller.resolve_app_dpi_scale", return_value=dpi_scale))
    stack.enter_context(patch("gui.responsive_controller.is_dpi_awareness_active", return_value=aware))
    stack.enter_context(patch("gui.components.dashboard_view.is_dpi_awareness_active", return_value=aware))
    stack.enter_context(patch.object(win32_dpi, "is_dpi_awareness_active", return_value=aware))
    if work_area is not None:
        stack.enter_context(patch("gui.responsive_controller.get_primary_work_area", return_value=work_area))


def _settle(app: UnifiedSentinelApp, flush: bool = False) -> None:
    """Propagate Tk layout geometry and optional responsive flush deterministically."""
    app.update_idletasks()
    app.update()
    if flush:
        app.flush_responsive_layout()
        app.update_idletasks()
        app.update()


def _bbox(widget: tk.Widget) -> tuple[int, int, int, int]:
    """Return screen-space bounding box (x0, y0, x1, y1) of widget."""
    x0, y0 = int(widget.winfo_rootx()), int(widget.winfo_rooty())
    return (x0, y0, x0 + int(widget.winfo_width()), y0 + int(widget.winfo_height()))


def _boxes_overlap(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> bool:
    """Return True when two bounding boxes overlap with > 1px intersection."""
    return (min(a[2], b[2]) - max(a[0], b[0]) > 1) and (min(a[3], b[3]) - max(a[1], b[1]) > 1)


def _assert_pills_valid(case: unittest.TestCase, app: UnifiedSentinelApp, expected_h: int) -> None:
    """Assert every Dashboard pill matches expected_h, fits text, stays inside left_col, and never overlaps."""
    dv = app.dashboard_view
    lc_box = _bbox(dv.left_col)
    boxes = []
    for attr in _ACTION_ATTRS:
        btn = getattr(dv, attr)
        bw, bh = int(btn.winfo_width()), int(btn.winfo_height())
        case.assertEqual(bh, expected_h, f"{attr} height {bh} != {expected_h}")
        case.assertEqual(btn._curr_h, expected_h)
        tw = tkfont.Font(root=btn, font=btn.cget("font")).measure(btn.cget("text"))
        case.assertGreaterEqual(bw, tw, f"{attr} width {bw} < text {tw}")
        case.assertGreaterEqual(btn._curr_w, tw)
        b_box = _bbox(btn)
        case.assertGreaterEqual(b_box[0], lc_box[0] - 2)
        case.assertLessEqual(b_box[2], lc_box[2] + 2)
        boxes.append((attr, b_box))
    for i, (name_a, box_a) in enumerate(boxes):
        for name_b, box_b in boxes[i + 1 :]:
            case.assertFalse(_boxes_overlap(box_a, box_b), f"Overlap {name_a}{box_a} vs {name_b}{box_b}")


class TestDpiMathAndStartupNormalMode(unittest.TestCase):
    """Verify pure DPI scaling math and UnifiedSentinelApp startup/tray restore at 125% and 150% DPI."""

    def test_dpi_bounds_compensated_metrics_and_gauge_scale(self) -> None:
        self.assertEqual(compute_dpi_window_bounds(1.0), (780, 520, 580, 480))
        self.assertEqual(compute_dpi_window_bounds(1.25), (975, 650, 725, 600))
        self.assertEqual(compute_dpi_window_bounds(1.5), (1170, 780, 870, 720))
        self.assertEqual(compute_dpi_window_bounds(2.0, work_area=(0, 0, 1366, 768)), (1350, 752, 1160, 752))

        m125 = compute_dpi_compensated_metrics(975, 650, dpi_scale=1.25, dpi_aware=True)
        self.assertEqual((m125.tier, m125.gauge_size, m125.pill_height, m125.font_scale), ("studio", 335, 50, 1.0))
        m150 = compute_dpi_compensated_metrics(1170, 780, dpi_scale=1.5, dpi_aware=True)
        self.assertEqual((m150.tier, m150.gauge_size, m150.pill_height, m150.font_scale), ("studio", 402, 60, 1.0))
        self.assertEqual(resolve_gauge_font_scale(1.0, 1.25, True), 0.8)
        self.assertEqual(resolve_gauge_font_scale(1.0, 1.5, True), 0.667)

    def test_startup_window_mode_and_tray_restore_at_125_and_150_dpi(self) -> None:
        cases = (
            (1.25, (0, 0, 1920, 1040), (975, 650, 725, 600), 335, 50),
            (1.5, (0, 0, 1920, 1040), (1170, 780, 870, 720), 402, 60),
        )
        for dpi, area, bounds, exp_gauge, exp_pill in cases:
            with self.subTest(dpi=dpi), ExitStack() as stack:
                _enter_app_patches(stack, dpi_scale=dpi, work_area=area)
                app = UnifiedSentinelApp(config=SettingsConfig(), dry_run=True, auto_start=False)
                try:
                    app.attributes("-alpha", 0.0)
                    _settle(app)
                    self.assertEqual((app.winfo_width(), app.winfo_height()), bounds[:2])
                    self.assertEqual(app.minsize(), bounds[2:])
                    self.assertEqual(app.dashboard_view.gauge_card._geom.size, exp_gauge)
                    self.assertEqual(app.dashboard_view.btn_pause._curr_h, exp_pill)
                    self.assertEqual(app.responsive_controller._last_metrics.font_scale, 1.0)
                    _assert_pills_valid(self, app, exp_pill)
                finally:
                    app._shutdown_and_exit()

            with self.subTest(tray_restore_dpi=dpi), ExitStack() as stack:
                _enter_app_patches(stack, dpi_scale=dpi, work_area=area)
                app = UnifiedSentinelApp(
                    config=SettingsConfig(minimize_to_tray=True),
                    dry_run=True, auto_start=False, startup_launch_mode="tray",
                )
                try:
                    app.attributes("-alpha", 0.0)
                    self.assertEqual(app.wm_state(), "withdrawn")
                    restore_master_window_from_tray(app)
                    app.geometry(f"+-2500+-2500")
                    _settle(app)
                    self.assertEqual((app.winfo_width(), app.winfo_height()), bounds[:2])
                    self.assertEqual(app.dashboard_view.gauge_card._geom.size, exp_gauge)
                    _assert_pills_valid(self, app, exp_pill)
                finally:
                    app._shutdown_and_exit()


class TestDashboardPillsLayoutAndMaxRestore(unittest.TestCase):
    """Verify Dashboard action pills never shrink, clip, or overlap across DPI, resize, and restore."""

    def test_dashboard_pills_fit_100_125_and_150_dpi_with_tk_scaling_and_long_labels(self) -> None:
        scenarios = (
            (1.0, (0, 0, 1920, 1040), (720, 500), 40, 1.0, 3),
            (1.0, (0, 0, 1920, 1040), (780, 520), 40, 1.0, 3),
            (1.25, (0, 0, 1920, 1040), (975, 650), 50, 1.25, 3),
            (1.5, (0, 0, 1920, 1040), (1170, 780), 60, 2.0, 3),
        )
        for dpi, area, (w, h), exp_pill, tk_scale, exp_cols in scenarios:
            with self.subTest(dpi=dpi, size=(w, h)), ExitStack() as stack:
                _enter_app_patches(stack, dpi_scale=dpi, work_area=area)
                app = UnifiedSentinelApp(config=SettingsConfig(), dry_run=True, auto_start=False)
                orig_scaling = float(app.tk.call("tk", "scaling"))
                try:
                    app.attributes("-alpha", 0.0)
                    if tk_scale != 1.0:
                        app.tk.call("tk", "scaling", tk_scale)
                    app.geometry(f"{w}x{h}+-2500+-2500")
                    _settle(app, flush=True)
                    _assert_pills_valid(self, app, exp_pill)
                    cols = {getattr(app.dashboard_view, a).grid_info()["column"] for a in _ACTION_ATTRS}
                    self.assertEqual(len(cols), exp_cols)

                    dv = app.dashboard_view
                    dv.set_pause_state(True)
                    dv.set_custom_action(get_dashboard_action_spec("keep_awake"), active=True)
                    _settle(app)
                    _assert_pills_valid(self, app, exp_pill)
                    dv.set_custom_action(get_dashboard_action_spec("toggle_monitor"), active=False)
                    _settle(app)
                    _assert_pills_valid(self, app, exp_pill)
                finally:
                    if tk_scale != 1.0 and app.winfo_exists():
                        app.tk.call("tk", "scaling", orig_scaling)
                    app._shutdown_and_exit()

    def test_maximize_to_restore_roundtrip_unlocks_pills_and_prevents_shrink_or_overlap(self) -> None:
        with ExitStack() as stack:
            _enter_app_patches(stack, dpi_scale=1.0, work_area=(0, 0, 1920, 1030))
            stack.enter_context(patch("gui.window_chrome_bridge.get_windows_work_area", return_value=(0, 0, 1920, 1030)))
            app = UnifiedSentinelApp(config=SettingsConfig(), dry_run=True, auto_start=False)
            try:
                app.attributes("-alpha", 0.0)
                app.geometry("780x520+-2500+-2500")
                _settle(app, flush=True)
                _assert_pills_valid(self, app, 40)

                app.toggle_maximize_restore()
                _settle(app, flush=True)
                self.assertTrue(app._is_maximized)
                _assert_pills_valid(self, app, 44)

                app.toggle_maximize_restore()
                _settle(app, flush=True)
                self.assertFalse(app._is_maximized)
                self.assertEqual((app.winfo_width(), app.winfo_height()), (780, 520))
                _assert_pills_valid(self, app, 40)
            finally:
                app._shutdown_and_exit()

    def test_narrow_660px_studio_triggers_adaptive_3x2_fallback_without_overlap(self) -> None:
        with ExitStack() as stack:
            _enter_app_patches(stack, dpi_scale=1.0, work_area=(0, 0, 1920, 1040))
            app = UnifiedSentinelApp(config=SettingsConfig(), dry_run=True, auto_start=False)
            try:
                app.attributes("-alpha", 0.0)
                app.geometry("660x480+-2500+-2500")
                _settle(app, flush=True)
                dv = app.dashboard_view
                self.assertTrue(dv.is_studio_view)
                rows = {getattr(dv, a).grid_info()["row"] for a in _ACTION_ATTRS}
                cols = {getattr(dv, a).grid_info()["column"] for a in _ACTION_ATTRS}
                self.assertEqual((rows, cols), ({0, 1, 2}, {0, 1}))
                _assert_pills_valid(self, app, 40)
            finally:
                app._shutdown_and_exit()


if __name__ == "__main__":
    unittest.main()
