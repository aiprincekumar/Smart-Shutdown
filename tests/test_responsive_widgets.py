# -*- coding: utf-8 -*-
"""Black-box acceptance tests for Wave 2 Lane A: resize-ready custom canvas widgets."""

import ast
import pathlib
import time
import tkinter as tk
import tkinter.font as tkfont
from types import SimpleNamespace
import unittest

import gui.components.circular_gauge as cg
import gui.components.gauge_geometry as gg
from gui.components.modern_checkbox import ModernCheckbox, TriStateCheckbox
from gui.components.modern_slider import ModernSlider, SliderSpec, SliderStyle
from gui.components.pill_button import PillButton
import gui.components.scrollbar_math as sm
from gui.components.slim_scrollbar import SlimScrollableFrame
from gui.components.sparklines import CanvasSparkline
from gui.components.timer_only.window import TimerOnlyWindow
from gui.theme import BG_BASE, FONT_BODY_BOLD

_ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent


def _node_imports_tkinter(node: ast.AST) -> bool:
    for sub in ast.walk(node):
        if isinstance(sub, ast.Import) and any("tkinter" in a.name for a in sub.names):
            return True
        if isinstance(sub, ast.ImportFrom) and sub.module and "tkinter" in sub.module:
            return True
    return False


def _has_tkinter_import(rel_path: str, allow_type_checking: bool = False) -> bool:
    src = (_ROOT_DIR / rel_path).read_bytes().decode("utf-8-sig")
    tree = ast.parse(src)
    for node in tree.body:
        if allow_type_checking and isinstance(node, ast.If) and getattr(node.test, "id", "") == "TYPE_CHECKING":
            continue
        if _node_imports_tkinter(node):
            return True
    return False


def _has_bind_all_call(rel_path: str) -> bool:
    src = (_ROOT_DIR / rel_path).read_bytes().decode("utf-8-sig")
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "bind_all":
            return True
    return False


class TestCircularGaugeResponsive(unittest.TestCase):
    """Verify gauge_geometry zero-Tk math, CircularCountdownGauge.set_size, and TimerOnlyWindow parity."""

    def test_gauge_geometry_zero_tk_and_268_parity(self) -> None:
        self.assertFalse(_has_tkinter_import("gui/components/gauge_geometry.py"))
        g = gg.build_gauge_geometry(268, font_scale=1.0)
        self.assertEqual(g.size, 268)
        self.assertEqual(g.clock_font[1], 36)
        self.assertEqual(g.sub_font[1], 9)
        self.assertEqual(g.inner_radius, 102.0)
        self.assertEqual(g.outer_radius, 116.0)
        self.assertIs(cg._build_gauge_geometry, gg.build_gauge_geometry)

    def test_set_size_clamps_skips_sub4px_and_scales_across_sizes(self) -> None:
        root = tk.Tk()
        root.withdraw()
        try:
            gauge = cg.CircularCountdownGauge(root, size=268)
            gauge.pack()
            gauge.update_countdown(450, 900, False, idle_sec=20.0, idle_threshold=60.0)

            self.assertFalse(gauge.set_size(270))
            self.assertEqual(gauge._geom.size, 268)

            self.assertTrue(gauge.set_size(100))
            self.assertEqual(gauge._geom.size, 140)
            self.assertTrue(gauge.set_size(500))
            self.assertEqual(gauge._geom.size, 500)
            self.assertTrue(gauge.set_size(2500))
            self.assertEqual(gauge._geom.size, gg.MAX_GAUGE_SIZE)

            clock_sizes, sub_sizes = [], []
            for target in (148, 180, 268, 340, 540, 960):
                self.assertTrue(gauge.set_size(target))
                self.assertEqual(gauge._geom.size, target)
                self.assertEqual(int(gauge.canvas.cget("width")), target)
                self.assertEqual(int(gauge.canvas.cget("height")), target)
                self.assertEqual(gauge.canvas.coords(gauge.center_win), [target / 2.0, target / 2.0])
                clock_sizes.append(gauge._geom.clock_font[1])
                sub_sizes.append(gauge._geom.sub_font[1])
            self.assertTrue(all(clock_sizes[i] < clock_sizes[i + 1] for i in range(len(clock_sizes) - 1)))
            self.assertTrue(all(sub_sizes[i] <= sub_sizes[i + 1] for i in range(len(sub_sizes) - 1)))
            self.assertLess(sub_sizes[0], sub_sizes[-1])

            self.assertTrue(gauge.set_size(268))
            self.assertEqual(gauge._geom.clock_font[1], 36)
            self.assertEqual(gauge._geom.inner_radius, 102.0)
            gauge.set_transparent_background(True)
            self.assertTrue(gauge.set_size(300))
            self.assertEqual(gauge._geom.size, 300)
        finally:
            root.destroy()

    def test_timer_only_window_mini_gauge_parity(self) -> None:
        root = tk.Tk()
        root.withdraw()
        try:
            win = TimerOnlyWindow(root, mode="mini")
            win.withdraw()
            self.assertIsNotNone(win.gauge)
            self.assertEqual(win.gauge._geom.size, 148)
            self.assertFalse(getattr(win.gauge, "_auto_resize", False))
            win.destroy()
        finally:
            root.destroy()


class TestPillButtonResponsive(unittest.TestCase):
    """Verify PillButton tk.Button inheritance, coalesced resize, and set_pill_metrics."""

    def test_pill_button_inheritance_and_set_pill_metrics(self) -> None:
        root = tk.Tk()
        root.withdraw()
        try:
            btn = PillButton(root, text="Pause", width=110, height=40, parent_bg=BG_BASE)
            btn.pack(fill="x")
            self.assertIsInstance(btn, tk.Button)
            self.assertEqual(btn._curr_h, 40)

            scaled_font = tkfont.Font(root=root, family=FONT_BODY_BOLD[0], size=11, weight="bold")
            for h in (36, 40, 44):
                btn.set_pill_metrics(h, corner_radius=11, font=scaled_font if h == 44 else None)
                self.assertEqual(btn._curr_h, h)
                self.assertIsNone(getattr(btn, "_resize_after_id", None))
        finally:
            root.destroy()

    def test_pill_button_coalesced_configure_and_mapped_width_refresh(self) -> None:
        root = tk.Tk()
        root.attributes("-alpha", 0.0)
        root.geometry("300x120+-2500+-2500")
        try:
            btn = PillButton(root, text="Shutdown Now", width=110, height=40, parent_bg=BG_BASE)
            btn.pack(fill="x", padx=10, pady=10)
            root.update_idletasks()
            root.update()

            btn._on_configure(SimpleNamespace(widget=btn, width=140, height=40))
            first_id = getattr(btn, "_resize_after_id", None)
            btn._on_configure(SimpleNamespace(widget=btn, width=185, height=40))
            second_id = getattr(btn, "_resize_after_id", None)
            self.assertIsNotNone(second_id)
            if first_id is not None:
                self.assertNotEqual(first_id, second_id)

            deadline = time.monotonic() + 0.5
            while getattr(btn, "_resize_after_id", None) is not None and time.monotonic() < deadline:
                root.update()
                time.sleep(0.015)

            self.assertIsNone(getattr(btn, "_resize_after_id", None))
            self.assertEqual(btn._curr_w, 185)
            btn.set_pill_metrics(44, corner_radius=12)
            self.assertEqual(btn._curr_h, 44)
            self.assertEqual(btn._curr_w, max(20, int(btn.winfo_width())))
        finally:
            root.destroy()

    def test_pill_button_min_width_floor_narrow_clamp_expand_and_unlock(self) -> None:
        root = tk.Tk()
        root.withdraw()
        try:
            btn = PillButton(root, text="|| Pause", width=90, height=40, parent_bg=BG_BASE)
            btn.pack()
            root.update_idletasks()
            req_w = btn.get_min_required_width()
            self.assertGreaterEqual(req_w, 40)
            btn._on_configure(SimpleNamespace(widget=btn, width=22, height=28))
            btn._apply_pending_resize()
            self.assertGreaterEqual(btn._curr_w, req_w)
            self.assertEqual(btn._curr_h, 40)

            btn.configure(text="☕ Keep Awake (ON)")
            long_min = btn.get_min_required_width()
            self.assertGreater(long_min, 90)
            self.assertGreaterEqual(btn._curr_w, long_min)

            btn.set_pill_metrics(50, corner_radius=14)
            self.assertEqual(btn._curr_h, 50)
            long_min_50 = btn.get_min_required_width()
            btn._render_pills(308, 50)
            self.assertEqual(btn._curr_w, 308)
            unlocked = btn.sync_minimum_width()
            self.assertEqual(unlocked, long_min_50)
            self.assertEqual(btn._curr_w, long_min_50)
            self.assertEqual(btn._curr_h, 50)
        finally:
            root.destroy()


class TestModernSliderResponsive(unittest.TestCase):
    """Verify slider_geometry runtime zero-Tk, resize coalescing, and set_slider_height."""

    def test_slider_geometry_has_zero_runtime_tkinter_import(self) -> None:
        self.assertFalse(_has_tkinter_import("gui/components/slider_geometry.py", allow_type_checking=True))

    def test_modern_slider_resize_height_and_default_marker_preserved(self) -> None:
        root = tk.Tk()
        root.withdraw()
        try:
            var = tk.IntVar(value=25)
            slider = ModernSlider(
                root,
                SliderSpec(variable=var, from_=1, to_=60, unit="m", step=1, default_value=15),
                SliderStyle(show_range_labels=True),
            )
            slider.pack(fill="x")
            self.assertIsInstance(slider.scale, tk.Scale)
            self.assertTrue(hasattr(slider, "btn_minus"))
            self.assertTrue(hasattr(slider, "btn_plus"))
            self.assertTrue(bool(slider.canvas.find_withtag("default_marker")))

            slider.set_slider_height(20)
            self.assertEqual(int(slider.canvas.cget("height")), 20)
            slider.set_slider_height(28)
            self.assertEqual(int(slider.canvas.cget("height")), 28)
            slider.set_slider_height(10)
            self.assertEqual(int(slider.canvas.cget("height")), 18)
            slider.set_slider_height(50)
            self.assertEqual(int(slider.canvas.cget("height")), 36)

            self.assertTrue(bool(slider.canvas.find_withtag("default_marker")))
            slider.reset_to_default()
            self.assertEqual(var.get(), 15)

            slider.canvas.event_generate("<Configure>", width=320, height=36)
            root.update_idletasks()
            root.update()
        finally:
            root.destroy()


class TestScrollSparklineCheckboxResponsive(unittest.TestCase):
    """Verify SlimScrollableFrame, CanvasSparkline, and ModernCheckbox responsive APIs."""

    def test_scrollbar_math_zero_tk_and_slim_scrollbar_zero_bind_all(self) -> None:
        self.assertFalse(_has_tkinter_import("gui/components/scrollbar_math.py"))
        self.assertFalse(_has_bind_all_call("gui/components/slim_scrollbar.py"))
        self.assertIsNone(sm.compute_thumb_geometry(100, 0.0, 1.0))
        geom = sm.compute_thumb_geometry(200, 0.0, 0.5)
        self.assertIsNotNone(geom)
        self.assertEqual(geom[0], 2.0)

    def test_slim_scrollable_frame_coalesced_sync_and_destroy_safety(self) -> None:
        root = tk.Tk()
        root.withdraw()
        try:
            sf = SlimScrollableFrame(root, bg=BG_BASE, canvas_height=180)
            sf.pack(fill="both", expand=True)
            for idx in range(15):
                tk.Label(sf.inner_frame, text=f"Row {idx}").pack(fill="x", pady=4)
            sf._sync_scroll_state()
            sf._on_inner_configure()
            sf._on_canvas_configure(SimpleNamespace(width=280, height=180))
            root.update_idletasks()
            root.update()
            sb_width = int(sf.scrollbar.cget("width"))
            self.assertGreaterEqual(sb_width, 4)
            self.assertLessEqual(sb_width, 6)
        finally:
            root.destroy()

    def test_canvas_sparkline_set_height_and_coalesced_resize(self) -> None:
        root = tk.Tk()
        root.withdraw()
        try:
            sp = CanvasSparkline(root, width=180, height=30)
            sp.pack(fill="x")
            sp.push_value(45.0, 100.0)
            sp.set_height(26)
            self.assertEqual(sp.canvas_height, 26)
            sp.set_height(40)
            self.assertEqual(sp.canvas_height, 40)
            sp.set_height(10)
            self.assertEqual(sp.canvas_height, 22)
            sp.set_height(100)
            self.assertEqual(sp.canvas_height, 64)
            sp._on_configure(SimpleNamespace(width=360, height=40))
            root.update_idletasks()
            root.update()
            self.assertEqual(sp.canvas_width, 360)
        finally:
            root.destroy()

    def test_modern_checkbox_and_tristate_set_size_clamping(self) -> None:
        root = tk.Tk()
        root.withdraw()
        try:
            var = tk.BooleanVar(value=True)
            cb = ModernCheckbox(root, variable=var)
            tri = TriStateCheckbox(root)
            self.assertEqual(cb.size, 18)
            self.assertEqual(tri.size, 18)

            cb.set_size(12)
            self.assertEqual(cb.size, 18)
            cb.set_size(22)
            self.assertEqual((cb.size, int(cb.cget("width")), int(cb.cget("height"))), (22, 22, 22))
            cb.set_size(40)
            self.assertEqual(cb.size, 24)

            tri.set_size(20)
            self.assertEqual(tri.size, 20)
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
