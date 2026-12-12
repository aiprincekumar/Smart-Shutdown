# -*- coding: utf-8 -*-
"""Regression suite for maximized, wide, 4K, short-wide, and DPI-scaled CircularCountdownGauge."""

from contextlib import ExitStack
import math
import tkinter as tk
import tkinter.font as tkfont
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from core.config import SettingsConfig
from core.dashboard_actions import get_dashboard_action_spec
import core.win32_dpi as win32_dpi
import gui.components.circular_gauge as cg
from gui.components.dashboard_layout import resolve_dashboard_gauge_size
import gui.components.gauge_geometry as gg
import gui.responsive as responsive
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
        stack.enter_context(patch("gui.window_chrome_bridge.get_windows_work_area", return_value=work_area))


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


def _assert_gauge_and_pills_clean(case: unittest.TestCase, app: UnifiedSentinelApp, expected_h: int) -> None:
    """Verify gauge_card sits inside left_col above grid_frame and all 6 pills are valid."""
    dv = app.dashboard_view
    lc_box, gc_box, gf_box = _bbox(dv.left_col), _bbox(dv.gauge_card), _bbox(dv.grid_frame)
    case.assertGreaterEqual(gc_box[0], lc_box[0] - 2)
    case.assertLessEqual(gc_box[2], lc_box[2] + 2)
    case.assertGreaterEqual(gc_box[1], lc_box[1] - 2)
    case.assertLessEqual(gc_box[3], gf_box[1] + 1)
    boxes = []
    for attr in _ACTION_ATTRS:
        btn = getattr(dv, attr)
        bw, bh = int(btn.winfo_width()), int(btn.winfo_height())
        case.assertEqual(bh, expected_h, f"{attr} height {bh} != {expected_h}")
        case.assertEqual(btn._curr_h, expected_h)
        tw = tkfont.Font(root=btn, font=btn.cget("font")).measure(btn.cget("text"))
        case.assertGreaterEqual(bw, tw, f"{attr} width {bw} < text {tw}")
        b_box = _bbox(btn)
        case.assertGreaterEqual(b_box[0], lc_box[0] - 2)
        case.assertLessEqual(b_box[2], lc_box[2] + 2)
        boxes.append((attr, b_box))
    for i, (name_a, box_a) in enumerate(boxes):
        for name_b, box_b in boxes[i + 1 :]:
            case.assertFalse(_boxes_overlap(box_a, box_b), f"Overlap {name_a}{box_a} vs {name_b}{box_b}")


class TestMaximizedPureResponsiveAndGeometry(unittest.TestCase):
    """Verify proportional wide/4K responsive metrics, DPI font scale, and gauge geometry."""

    def test_wide_maximized_and_4k_proportional_scaling(self) -> None:
        m_1040 = responsive.compute_responsive_metrics(1920, 1040, dpi_scale=1.0)
        m_1080 = responsive.compute_responsive_metrics(1920, 1080, dpi_scale=1.0)
        m_1040_125 = responsive.compute_dpi_compensated_metrics(1920, 1040, dpi_scale=1.25, dpi_aware=True)
        m_1440_125 = responsive.compute_dpi_compensated_metrics(2560, 1440, dpi_scale=1.25, dpi_aware=True)
        m_4k_1x = responsive.compute_dpi_compensated_metrics(3840, 2160, dpi_scale=1.0, dpi_aware=False)
        m_4k_15x = responsive.compute_dpi_compensated_metrics(3840, 2160, dpi_scale=1.5, dpi_aware=True)
        m_4k_2x = responsive.compute_dpi_compensated_metrics(3840, 2160, dpi_scale=2.0, dpi_aware=True)

        for m in (m_1040, m_1080, m_1040_125, m_1440_125, m_4k_1x, m_4k_15x, m_4k_2x):
            self.assertGreater(m.gauge_size, 420)
            self.assertLessEqual(m.gauge_size, responsive.MAX_GAUGE_SIZE)
            self.assertGreaterEqual(responsive.estimate_left_col_gauge_limit(m, 2), m.gauge_size)

        self.assertLessEqual(m_1040.gauge_size, m_1080.gauge_size)
        self.assertLess(m_1080.gauge_size, m_4k_1x.gauge_size)
        self.assertLess(m_1040_125.gauge_size, m_1440_125.gauge_size)
        self.assertGreater(m_4k_1x.gauge_size, 800)
        self.assertGreater(m_4k_15x.gauge_size, 800)
        self.assertGreater(m_4k_2x.gauge_size, 800)

    def test_normal_compact_height_sensitivity_and_font_scale(self) -> None:
        self.assertEqual(responsive.compute_responsive_metrics(720, 500, 1.0).gauge_size, 268)
        self.assertEqual(responsive.compute_responsive_metrics(780, 520, 1.0).gauge_size, 268)
        m_975 = responsive.compute_dpi_compensated_metrics(975, 650, dpi_scale=1.25, dpi_aware=True)
        m_1170 = responsive.compute_dpi_compensated_metrics(1170, 780, dpi_scale=1.5, dpi_aware=True)
        self.assertEqual((m_975.gauge_size, m_975.pill_height), (335, 50))
        self.assertEqual((m_1170.gauge_size, m_1170.pill_height), (402, 60))

        m_1920_600 = responsive.compute_responsive_metrics(1920, 600, 1.0)
        m_1920_1080 = responsive.compute_responsive_metrics(1920, 1080, 1.0)
        self.assertLess(m_1920_600.gauge_size, m_1920_1080.gauge_size)
        m_short_wide = responsive.compute_responsive_metrics(1600, 560, 1.0)
        self.assertGreaterEqual(m_short_wide.gauge_size, 220)
        self.assertLess(m_short_wide.gauge_size, 360)

        self.assertEqual(responsive.resolve_gauge_font_scale(1.0, 2.0, True), 0.5)
        self.assertEqual(responsive.resolve_gauge_font_scale(1.0, 2.5, True), 0.4)
        self.assertEqual(responsive.resolve_gauge_font_scale(1.0, 1.25, True), 0.8)
        self.assertEqual(responsive.resolve_gauge_font_scale(1.0, 1.5, True), 0.667)

    def test_gauge_geometry_proportional_rings_backing_disc_and_chord_fit(self) -> None:
        geoms = [gg.build_gauge_geometry(sz, font_scale=1.0) for sz in (540, 685, 960, 1449, 2000)]
        for g in geoms:
            outer_pad = g.outer_bbox[0]
            self.assertGreater(outer_pad, g.halo_width // 2 + 1)
            self.assertGreater(g.outer_radius, g.inner_radius)
            self.assertGreater(g.outer_width, g.inner_width)
            self.assertEqual(g.outer_cap_r, g.outer_width / 2.0)
            self.assertEqual(g.inner_cap_r, g.inner_width / 2.0)
            disc = gg.compute_backing_disc_bbox(g)
            self.assertGreaterEqual(disc[0], 3)
            self.assertEqual(disc[2], g.size - disc[0])

        for i in range(len(geoms) - 1):
            self.assertLess(geoms[i].inner_radius, geoms[i + 1].inner_radius)
            self.assertLess(geoms[i].outer_width, geoms[i + 1].outer_width)
            self.assertLess(geoms[i].halo_width, geoms[i + 1].halo_width)

        g540 = geoms[0]
        self.assertIsNone(gg.fit_center_font_sizes(g540, 80.0, 60.0))
        fitted = gg.fit_center_font_sizes(g540, g540.inner_radius * 2.2, g540.inner_radius * 1.4)
        self.assertIsNotNone(fitted)
        self.assertLess(fitted[0], g540.clock_font[1])
        self.assertLess(fitted[1], g540.sub_font[1])


class TestCircularGaugeTypographyAndChordFit(unittest.TestCase):
    """Verify CircularCountdownGauge center typography stays inside inner ring chord and restores."""

    def test_center_labels_chord_fit_large_high_font_scale_and_restore(self) -> None:
        root = tk.Tk()
        root.attributes("-alpha", 0.0)
        root.geometry("1100x1100+-2500+-2500")
        try:
            gauge = cg.CircularCountdownGauge(root, size=268)
            gauge.pack()
            for sz, fs in ((540, 1.0), (685, 1.0), (960, 1.0), (268, 2.0)):
                self.assertTrue(gauge.set_size(sz, font_scale=fs))
                gauge.update_countdown(450, 900, False, idle_sec=3599.0, idle_threshold=3600.0)
                self.assertEqual(gauge.lbl_inactivity.cget("text"), "AWAY: 59:59 / 60:00")
                root.update_idletasks()
                req_w = max(
                    gauge.center_frame.winfo_reqwidth(),
                    gauge.lbl_clock.winfo_reqwidth(),
                    gauge.lbl_subtitle.winfo_reqwidth(),
                    gauge.lbl_inactivity.winfo_reqwidth(),
                )
                req_h = gauge.center_frame.winfo_reqheight()
                clear_r = gauge._geom.inner_radius - (gauge._geom.inner_width / 2.0)
                self.assertLess(math.hypot(req_w / 2.0, req_h / 2.0), clear_r)

            self.assertTrue(gauge._fonts_clamped)
            self.assertTrue(gauge.set_size(685, font_scale=1.0))
            gauge.update_countdown(450, 900, False, idle_sec=3599.0, idle_threshold=3600.0)
            root.update_idletasks()
            self.assertFalse(gauge._fonts_clamped)
            restored_sz = abs(int(tkfont.Font(root=root, font=gauge.lbl_clock.cget("font")).cget("size")))
            self.assertEqual(restored_sz, gauge._geom.clock_font[1])
            self.assertGreater(restored_sz, 36)
        finally:
            root.destroy()


class TestMaximizedDashboardLayout(unittest.TestCase):
    """Verify offscreen UnifiedSentinelApp maximized, DPI roundtrip, short-wide, and 4K bounds."""

    def test_maximized_1920x1040_1x_gauge_and_pills_zero_overlap(self) -> None:
        with ExitStack() as stack:
            _enter_app_patches(stack, dpi_scale=1.0, work_area=(0, 0, 1920, 1040))
            app = UnifiedSentinelApp(config=SettingsConfig(), dry_run=True, auto_start=False)
            try:
                app.attributes("-alpha", 0.0)
                app.geometry("780x520+-2500+-2500")
                _settle(app, flush=True)

                app.toggle_maximize_restore()
                app.geometry("+-2500+-2500")
                _settle(app, flush=True)
                self.assertTrue(app._is_maximized)
                self.assertGreater(app.dashboard_view.gauge_card.canvas.winfo_width(), 420)
                _assert_gauge_and_pills_clean(self, app, 44)
            finally:
                app._shutdown_and_exit()

    def test_maximized_1920x1040_125pct_dpi_and_restore_roundtrip(self) -> None:
        with ExitStack() as stack:
            _enter_app_patches(stack, dpi_scale=1.25, work_area=(0, 0, 1920, 1040))
            app = UnifiedSentinelApp(config=SettingsConfig(), dry_run=True, auto_start=False)
            orig_scaling = float(app.tk.call("tk", "scaling"))
            try:
                app.attributes("-alpha", 0.0)
                app.tk.call("tk", "scaling", 1.25)
                app.geometry("+-2500+-2500")
                _settle(app, flush=True)
                self.assertEqual((app.winfo_width(), app.winfo_height()), (975, 650))

                app.toggle_maximize_restore()
                app.geometry("+-2500+-2500")
                _settle(app, flush=True)
                self.assertTrue(app._is_maximized)
                self.assertGreater(app.dashboard_view.gauge_card.canvas.winfo_width(), 420)
                _assert_gauge_and_pills_clean(self, app, 55)

                app.toggle_maximize_restore()
                app.geometry("+-2500+-2500")
                _settle(app, flush=True)
                self.assertFalse(app._is_maximized)
                self.assertEqual((app.winfo_width(), app.winfo_height()), (975, 650))
                self.assertEqual(app.dashboard_view.gauge_card._geom.size, 335)
                _assert_gauge_and_pills_clean(self, app, 50)
            finally:
                if app.winfo_exists():
                    app.tk.call("tk", "scaling", orig_scaling)
                app._shutdown_and_exit()

    def test_short_wide_1600x560_and_narrow_660x480_custom_action_reflow(self) -> None:
        with ExitStack() as stack:
            _enter_app_patches(stack, dpi_scale=1.0, work_area=(0, 0, 1920, 1040))
            app = UnifiedSentinelApp(config=SettingsConfig(), dry_run=True, auto_start=False)
            try:
                app.attributes("-alpha", 0.0)
                app.geometry("1600x560+-2500+-2500")
                _settle(app, flush=True)
                self.assertLess(app.dashboard_view.gauge_card.canvas.winfo_width(), 360)
                _assert_gauge_and_pills_clean(self, app, 44)

                app.geometry("660x480+-2500+-2500")
                _settle(app, flush=True)
                app.dashboard_view.set_custom_action(get_dashboard_action_spec("keep_awake"), active=True)
                _settle(app)
                _assert_gauge_and_pills_clean(self, app, 40)
            finally:
                app._shutdown_and_exit()

    def test_resolve_dashboard_gauge_size_4k_bounds(self) -> None:
        lw = ((3840 - 18) * 5) // 11 - 12
        fake_view = SimpleNamespace(is_studio_view=True, grid_frame=SimpleNamespace(_action_grid_state=(3, lw)))
        for dpi, aware, lh, gh in ((1.0, False, 2160 - 114, 108), (2.0, True, 2160 - 228, 196)):
            m = responsive.compute_dpi_compensated_metrics(3840, 2160, dpi_scale=dpi, dpi_aware=aware)
            size = resolve_dashboard_gauge_size(fake_view, m, left_width=lw, left_height=lh, grid_height=gh)
            self.assertGreater(size, 800)
            self.assertLessEqual(size, lw - 8)
            self.assertLessEqual(size, lh - gh - 14)


if __name__ == "__main__":
    unittest.main()
