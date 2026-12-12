# -*- coding: utf-8 -*-
"""Black-box acceptance tests for Milestone M1: responsive foundation, fonts, DPI, and controller."""

import ast
import ctypes
from ctypes import wintypes
import gc
import pathlib
import time
import tkinter as tk
import tkinter.font as tkfont
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch
import weakref

import core.win32_dpi as win32_dpi
import core.win32_window as win32_window
import gui.responsive as responsive
import gui.responsive_controller as rc
import gui.responsive_fonts as rf
import gui.theme as theme

_ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent


def _has_tkinter_import(rel_path: str) -> bool:
    src = (_ROOT_DIR / rel_path).read_bytes().decode("utf-8-sig")
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Import) and any("tkinter" in a.name for a in node.names):
            return True
        if isinstance(node, ast.ImportFrom) and node.module and "tkinter" in node.module:
            return True
    return False


class TestResponsivePureLogic(unittest.TestCase):
    """Verify pure zero-Tk breakpoint tiers, 268px Studio anchors, font scaling, and DPI boost."""

    def test_gui_responsive_has_zero_tkinter_imports(self) -> None:
        self.assertFalse(_has_tkinter_import("gui/responsive.py"))

    def test_breakpoint_tier_and_grid_columns_boundaries(self) -> None:
        for w, tier, cols in (
            (580, "compact", 1), (659, "compact", 1),
            (660, "compact", 2), (759, "compact", 2),
            (760, "studio", 2), (1199, "studio", 2), (1200, "wide", 3),
        ):
            self.assertEqual(responsive.resolve_breakpoint_tier(w), tier)
            self.assertEqual(responsive.compute_grid_columns(tier, w), cols)

    def test_studio_regression_anchors_720x500_and_780x520(self) -> None:
        for w, h, expected_tier in ((720, 500, "compact"), (780, 520, "studio")):
            m = responsive.compute_responsive_metrics(w, h, dpi_scale=1.0)
            self.assertEqual(m.tier, expected_tier)
            self.assertTrue(m.is_studio_view)
            self.assertEqual((m.grid_cols, m.gauge_size), (2, 268))
            self.assertEqual((m.pill_height, m.slider_height, m.sparkline_height), (40, 24, 30))
            self.assertEqual((m.font_scale, m.pad_scale, m.zoom_factor), (1.0, 1.0, 1.0))

    def test_compact_subregime_below_660(self) -> None:
        m = responsive.compute_responsive_metrics(600, 480, dpi_scale=1.0)
        self.assertEqual(m.tier, "compact")
        self.assertFalse(m.is_studio_view)
        self.assertEqual(m.grid_cols, 1)
        self.assertEqual((m.pill_height, m.slider_height, m.sparkline_height), (36, 20, 26))
        self.assertEqual((m.font_scale, m.pad_scale), (0.90, 0.85))
        self.assertEqual(m.gauge_size, max(168, min(224, int(min(600 * 0.34, 480 * 0.42)))))

        m_tiny = responsive.compute_responsive_metrics(320, 300, dpi_scale=1.0)
        self.assertEqual(m_tiny.gauge_size, 168)

    def test_studio_960_to_1199_height_threshold(self) -> None:
        m_short = responsive.compute_responsive_metrics(1080, 520, dpi_scale=1.0)
        self.assertEqual(m_short.tier, "studio")
        self.assertEqual(m_short.gauge_size, 268)
        self.assertEqual((m_short.font_scale, m_short.pad_scale), (1.0, 1.0))

        m_tall = responsive.compute_responsive_metrics(1080, 700, dpi_scale=1.0)
        self.assertEqual(m_tall.tier, "studio")
        self.assertEqual(m_tall.gauge_size, min(300, max(268, round(268 + (1080 - 960) * 32 / 239))))
        self.assertEqual((m_tall.font_scale, m_tall.pad_scale), (1.04, 1.05))

    def test_wide_tier_and_dpi_scale_boost_and_clamps(self) -> None:
        m_wide = responsive.compute_responsive_metrics(1280, 800, dpi_scale=1.0)
        self.assertEqual(m_wide.tier, "wide")
        self.assertTrue(m_wide.is_studio_view)
        self.assertEqual(m_wide.grid_cols, 3)
        self.assertEqual((m_wide.pill_height, m_wide.slider_height, m_wide.sparkline_height), (44, 28, 40))
        self.assertEqual(m_wide.pad_scale, 1.15)
        self.assertGreater(m_wide.gauge_size, 420)
        self.assertLessEqual(m_wide.gauge_size, responsive.MAX_GAUGE_SIZE)

        m_dpi = responsive.compute_responsive_metrics(780, 520, dpi_scale=1.5)
        self.assertEqual(m_dpi.dpi_scale, 1.5)
        self.assertEqual(m_dpi.font_scale, 1.125)
        self.assertEqual(m_dpi.zoom_factor, 1.125)

        m_max_clamp = responsive.compute_responsive_metrics(1920, 1080, dpi_scale=3.0)
        self.assertEqual(m_max_clamp.font_scale, 1.25)
        self.assertGreater(m_max_clamp.gauge_size, m_wide.gauge_size)
        self.assertLessEqual(m_max_clamp.gauge_size, responsive.MAX_GAUGE_SIZE)

        m_low_dpi = responsive.compute_responsive_metrics(600, 480, dpi_scale=0.5)
        self.assertEqual(m_low_dpi.dpi_scale, 1.0)
        self.assertEqual(m_low_dpi.font_scale, 0.90)

    def test_compute_scaled_font_size_clamping(self) -> None:
        self.assertEqual(responsive.compute_scaled_font_size(10, 1.0), 10)
        self.assertEqual(responsive.compute_scaled_font_size(6, 0.5), 7)
        self.assertEqual(responsive.compute_scaled_font_size(40, 1.5), 44)
        self.assertEqual(responsive.compute_scaled_font_size(12, 1.25, min_pt=8, max_pt=20), 15)


class TestFontRegistryLifecycle(unittest.TestCase):
    """Verify FontRegistry WeakKeyDictionary GC, fallback, and live font measure rescaling."""

    def test_theme_font_token_specs_preserve_immutable_tuples(self) -> None:
        expected_keys = {
            "FONT_TITLE", "FONT_CLOCK", "FONT_HEADER", "FONT_SUBHEADER",
            "FONT_HEALTH_HEADER", "FONT_BODY", "FONT_BODY_BOLD",
            "FONT_BADGE", "FONT_ICONS", "FONT_CONSOLE", "FONT_TERMINAL",
        }
        self.assertEqual(set(theme.FONT_TOKEN_SPECS.keys()), expected_keys)
        for key, spec in theme.FONT_TOKEN_SPECS.items():
            self.assertIsInstance(spec, tuple)
            self.assertEqual(spec, getattr(theme, key))

    def test_sequential_tk_roots_weakref_gc_and_distinct_fonts(self) -> None:
        baseline = len(rf._FONT_REGISTRIES)
        root1 = tk.Tk()
        root1.withdraw()
        root1_ref = weakref.ref(root1)
        rf.init_font_registry(root1)
        self.assertIn(root1, rf._FONT_REGISTRIES)
        f1_name = str(rf.get_named_font(root1, "FONT_BODY"))
        root1.destroy()
        del root1
        gc.collect()
        self.assertIsNone(root1_ref())
        self.assertEqual(len(rf._FONT_REGISTRIES), baseline)

        root2 = tk.Tk()
        root2.withdraw()
        try:
            rf.init_font_registry(root2)
            f2_name = str(rf.get_named_font(root2, "FONT_BODY"))
            self.assertNotEqual(f1_name, f2_name)
        finally:
            root2.destroy()

    def test_concurrent_tk_roots_independent_rescaling_and_gc(self) -> None:
        r1 = tk.Tk()
        r1.withdraw()
        r2 = tk.Tk()
        r2.withdraw()
        r1_ref = weakref.ref(r1)
        try:
            lbl1 = tk.Label(r1, text="Alpha", font=rf.get_named_font(r1, "FONT_HEADER"))
            lbl2 = tk.Label(r2, text="Beta", font=rf.get_named_font(r2, "FONT_HEADER"))
            rf.rescale_named_fonts(r1, 1.25)
            rf.rescale_named_fonts(r2, 0.90)
            sz1 = abs(int(tkfont.Font(root=r1, font=lbl1.cget("font")).cget("size")))
            sz2 = abs(int(tkfont.Font(root=r2, font=lbl2.cget("font")).cget("size")))
            self.assertGreater(sz1, sz2)
            del lbl1
            r1.destroy()
            del r1
            gc.collect()
            self.assertIsNone(r1_ref())
            self.assertIn(r2, rf._FONT_REGISTRIES)
        finally:
            if r2.winfo_exists():
                r2.destroy()

    def test_get_named_font_fallback_on_destroyed_or_mocked_widget(self) -> None:
        mock_broken = SimpleNamespace(winfo_toplevel=MagicMock(side_effect=tk.TclError("bad window")))
        self.assertEqual(rf.get_named_font(mock_broken, "FONT_BODY"), theme.FONT_TOKEN_SPECS["FONT_BODY"])

        root = tk.Tk()
        root.withdraw()
        lbl = tk.Label(root)
        root.destroy()
        self.assertEqual(rf.get_named_font(lbl, "FONT_CONSOLE"), theme.FONT_TOKEN_SPECS["FONT_CONSOLE"])

    def test_rescale_named_fonts_changes_tkfont_measure_width(self) -> None:
        root = tk.Tk()
        root.withdraw()
        try:
            reg = rf.init_font_registry(root)
            sample = "Smart Shutdown Responsive Telemetry"
            lbl = tk.Label(root, text=sample, font=rf.get_named_font(root, "FONT_HEALTH_HEADER"))
            f_widget = tkfont.Font(root=root, font=lbl.cget("font"))
            w_base = f_widget.measure(sample)
            applied_up = rf.rescale_named_fonts(root, 1.25)
            self.assertEqual(applied_up, 1.25)
            self.assertEqual(reg._last_scale, 1.25)
            w_up = tkfont.Font(root=root, font=lbl.cget("font")).measure(sample)
            self.assertGreater(w_up, w_base)
            rf.rescale_named_fonts(root, 0.88)
            w_down = tkfont.Font(root=root, font=lbl.cget("font")).measure(sample)
            self.assertLess(w_down, w_base)
        finally:
            root.destroy()


class TestWin32DpiHelpers(unittest.TestCase):
    """Verify zero-Tk core/win32_dpi.py, 64-bit ctypes mocks, test guards, and re-exports."""

    def test_core_win32_dpi_has_zero_tkinter_imports(self) -> None:
        self.assertFalse(_has_tkinter_import("core/win32_dpi.py"))

    def test_enable_dpi_awareness_skips_under_test_and_handles_non_win32(self) -> None:
        self.assertEqual(win32_dpi.enable_dpi_awareness(), "test_skipped")
        with patch.object(win32_dpi, "is_running_under_test", return_value=False), patch.object(
            win32_dpi.sys, "platform", "linux"
        ):
            self.assertEqual(win32_dpi.enable_dpi_awareness(), "non_win32")

    def test_enable_dpi_awareness_tier1_per_monitor_v2(self) -> None:
        fake_fn = MagicMock(return_value=1)
        fake_windll = SimpleNamespace(user32=SimpleNamespace(SetProcessDpiAwarenessContext=fake_fn), shcore=SimpleNamespace())
        with (
            patch.object(win32_dpi, "is_running_under_test", return_value=False),
            patch.object(win32_dpi.sys, "platform", "win32"),
            patch.object(win32_dpi, "_DPI_INITIALIZED", False),
            patch.object(win32_dpi.ctypes, "windll", fake_windll, create=True),
        ):
            self.assertEqual(win32_dpi.enable_dpi_awareness(), "per_monitor_v2")
            self.assertEqual(fake_fn.argtypes, [ctypes.c_void_p])
            arg = fake_fn.call_args[0][0]
            arg_val = arg.value if isinstance(arg, ctypes.c_void_p) else int(arg)
            self.assertEqual(arg_val, ctypes.c_void_p(-4).value)
            self.assertEqual(win32_dpi.enable_dpi_awareness(), "already_initialized")

    def test_enable_dpi_awareness_tier2_shcore_and_tier3_fallback(self) -> None:
        fake_shcore = SimpleNamespace(SetProcessDpiAwareness=MagicMock(return_value=0))
        fake_windll_t2 = SimpleNamespace(user32=SimpleNamespace(), shcore=fake_shcore)
        with (
            patch.object(win32_dpi, "is_running_under_test", return_value=False),
            patch.object(win32_dpi.sys, "platform", "win32"),
            patch.object(win32_dpi, "_DPI_INITIALIZED", False),
            patch.object(win32_dpi.ctypes, "windll", fake_windll_t2, create=True),
        ):
            self.assertEqual(win32_dpi.enable_dpi_awareness(), "per_monitor")
            fake_shcore.SetProcessDpiAwareness.assert_called_once_with(2)

        fake_t3 = MagicMock(return_value=1)
        fake_windll_t3 = SimpleNamespace(user32=SimpleNamespace(SetProcessDPIAware=fake_t3), shcore=None)
        with (
            patch.object(win32_dpi, "is_running_under_test", return_value=False),
            patch.object(win32_dpi.sys, "platform", "win32"),
            patch.object(win32_dpi, "_DPI_INITIALIZED", False),
            patch.object(win32_dpi.ctypes, "windll", fake_windll_t3, create=True),
        ):
            self.assertEqual(win32_dpi.enable_dpi_awareness(), "system")
            fake_t3.assert_called_once_with()

    def test_get_window_dpi_and_scale_factor_96_144_192(self) -> None:
        self.assertEqual(win32_dpi.get_dpi_scale_factor(1234), 1.0)
        for dpi_val, expected_scale in ((96, 1.0), (144, 1.5), (192, 2.0)):
            fake_get_dpi = MagicMock(return_value=dpi_val)
            fake_user32 = SimpleNamespace(GetDpiForWindow=fake_get_dpi)
            fake_windll = SimpleNamespace(user32=fake_user32)
            with (
                patch.object(win32_dpi, "is_running_under_test", return_value=False),
                patch.object(win32_dpi.sys, "platform", "win32"),
                patch.object(win32_dpi.ctypes, "windll", fake_windll, create=True),
            ):
                self.assertEqual(win32_dpi.get_window_dpi(4242), dpi_val)
                self.assertEqual(fake_get_dpi.argtypes, [wintypes.HWND])
                self.assertEqual(fake_get_dpi.restype, wintypes.UINT)
                self.assertEqual(win32_dpi.get_dpi_scale_factor(4242), expected_scale)

    def test_win32_window_reexports_and_api_table_isolation(self) -> None:
        for name in ("enable_dpi_awareness", "get_window_dpi", "get_dpi_scale_factor"):
            self.assertIn(name, win32_window.__all__)
            self.assertIs(getattr(win32_window, name), getattr(win32_dpi, name))

        fake_user32 = MagicMock()
        with (
            patch.object(win32_window, "_USER32_CONFIGURED", False),
            patch.object(win32_window, "_USER32_CONFIGURED_REF", None),
        ):
            win32_window._configure_user32_window_apis(fake_user32)
        self.assertNotIn("SetProcessDpiAwarenessContext", fake_user32.method_calls)
        self.assertNotIn("GetDpiForWindow", fake_user32.method_calls)


class TestResponsiveLayoutController(unittest.TestCase):
    """Verify ResponsiveLayoutController 80ms debounce, flush(), and <Destroy> cleanup."""

    def test_compute_centered_geometry_formats_centered_string(self) -> None:
        fake_app = SimpleNamespace(
            startup_launch_mode="window",
            update_idletasks=MagicMock(),
            winfo_screenwidth=lambda: 1920,
            winfo_screenheight=lambda: 1080,
        )
        geom = rc.compute_centered_geometry(fake_app, 780, 520)
        self.assertEqual(geom, "780x520+570+260")
        fake_app.update_idletasks.assert_called_once_with()

    def test_configure_debounces_80ms_coalescing_and_filters_noise(self) -> None:
        root = tk.Tk()
        root.withdraw()
        try:
            root.dashboard_view = MagicMock()
            root.title_bar = MagicMock()
            root.logs_view = SimpleNamespace(set_studio_view=MagicMock())
            ctrl = rc.ResponsiveLayoutController(root, debounce_ms=80)

            child = tk.Frame(root)
            ctrl.on_configure(None)
            ctrl.on_configure(SimpleNamespace(widget=child, width=800, height=600))
            ctrl.on_configure(SimpleNamespace(widget=root, width=1, height=1))
            self.assertIsNone(ctrl._after_id)

            ctrl.on_configure(SimpleNamespace(widget=root, width=600, height=480))
            first_id = ctrl._after_id
            ctrl.on_configure(SimpleNamespace(widget=root, width=780, height=520))
            ctrl.on_configure(SimpleNamespace(widget=root, width=1280, height=800))
            self.assertIsNotNone(ctrl._after_id)
            self.assertNotEqual(ctrl._after_id, first_id)
            self.assertEqual(root._configure_after_id, ctrl._after_id)
            root.dashboard_view.apply_responsive_metrics.assert_not_called()

            deadline = time.monotonic() + 0.6
            with (
                patch.object(root, "winfo_width", return_value=1),
                patch.object(root, "winfo_height", return_value=1),
            ):
                while ctrl._after_id is not None and time.monotonic() < deadline:
                    root.update()
                    time.sleep(0.015)

            self.assertIsNone(ctrl._after_id)
            self.assertIsNone(root._configure_after_id)
            self.assertEqual(root.dashboard_view.apply_responsive_metrics.call_count, 1)
            metrics = root.dashboard_view.apply_responsive_metrics.call_args[0][0]
            self.assertEqual((metrics.width, metrics.height, metrics.tier), (1280, 800, "wide"))
            root.logs_view.set_studio_view.assert_called_once_with(True)
        finally:
            if root.winfo_exists():
                root.destroy()

    def test_flush_withdrawn_pending_size_fallback_and_dispatch(self) -> None:
        root = tk.Tk()
        root.withdraw()
        try:
            root.dashboard_view = MagicMock()
            root.telemetry_view = MagicMock(spec=["set_studio_view"])
            ctrl = rc.ResponsiveLayoutController(root, debounce_ms=80)

            ctrl.on_configure(SimpleNamespace(widget=root, width=600, height=480))
            metrics = ctrl.flush()
            self.assertIsNotNone(metrics)
            self.assertEqual(metrics.tier, "compact")
            self.assertFalse(metrics.is_studio_view)
            self.assertEqual(metrics.grid_cols, 1)
            self.assertFalse(root.is_studio_view)
            self.assertIsNone(ctrl._after_id)
            self.assertIsNone(ctrl._pending_size)
            root.dashboard_view.apply_responsive_metrics.assert_called_once_with(metrics)
            root.telemetry_view.set_studio_view.assert_called_once_with(False)

            ctrl.on_configure(SimpleNamespace(widget=root, width=600, height=480))
            self.assertIsNone(ctrl._after_id)
        finally:
            if root.winfo_exists():
                root.destroy()

    def test_destroy_cancels_pending_timer_with_zero_tcl_error(self) -> None:
        root = tk.Tk()
        root.withdraw()
        ctrl = rc.ResponsiveLayoutController(root, debounce_ms=80)
        ctrl.on_configure(SimpleNamespace(widget=root, width=1280, height=800))
        self.assertIsNotNone(ctrl._after_id)
        root.destroy()
        self.assertIsNone(ctrl._after_id)
        self.assertIsNone(root._configure_after_id)
        self.assertIsNone(ctrl.flush())
        ctrl.cancel()


if __name__ == "__main__":
    unittest.main()
