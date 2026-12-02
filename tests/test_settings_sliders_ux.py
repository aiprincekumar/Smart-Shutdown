# -*- coding: utf-8 -*-
"""
tests.test_settings_sliders_ux: Hermetic E2E tests for ModernSlider interactions,
all 8 SettingsView sliders, 720x500/780x520 responsive geometry, SlimScrollableFrame
scroll coexistence, SettingsDeck presets/states, and SettingsWindow 380x480 parity.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import ExitStack
import gc
import os
from types import SimpleNamespace
import tkinter as tk
import unittest

os.environ.setdefault("ANTIGRAVITY_TEST_MODE", "1")

from core.config import SettingsConfig
from gui.components.modern_slider import ModernSlider
from gui.components.settings_deck import SettingsDeck
from gui.components.settings_view import SettingsView
from gui.settings_window import SettingsWindow
from gui.theme import (
    ACCENT_CYAN, BG_SUBSURFACE, BORDER_MUTED,
    SLIDER_DEFAULT_MARKER, SLIDER_DEFAULT_MARKER_DISABLED,
    SLIDER_PILL_BG, SLIDER_PILL_BORDER, TEXT_MUTED,
)
from tests.test_modern_slider_default_marker import (
    assert_marker_style,
    click_default_marker,
    enter_settings_patches,
    find_pill_label,
    iter_descendants,
    make_root,
    subtab_sliders,
)


def make_offscreen_settings(width: int = 720, height: int = 500) -> tuple:
    """Create an offscreen alpha-0.0 Tk root and packed SettingsView."""
    root = make_root(width, height)
    view = SettingsView(root, config=SettingsConfig())
    view.pack(fill="both", expand=True)
    root.update_idletasks()
    root.update()
    return root, view


def _assert_row_in_card(case: unittest.TestCase, card: tk.Widget, widgets: list) -> None:
    """Assert widgets have positive size, fit strictly inside card bounds, and do not overlap."""
    cx, cy = card.winfo_rootx(), card.winfo_rooty()
    cr, cb = cx + card.winfo_width(), cy + card.winfo_height()
    boxes = []
    for w in widgets:
        wx, wy, ww, wh = w.winfo_rootx(), w.winfo_rooty(), w.winfo_width(), w.winfo_height()
        case.assertGreater(ww, 0)
        case.assertGreater(wh, 0)
        case.assertGreaterEqual(wx, cx)
        case.assertLessEqual(wx + ww, cr)
        case.assertGreaterEqual(wy, cy)
        case.assertLessEqual(wy + wh, cb)
        boxes.append((wx, wx + ww, str(w)))
    boxes.sort(key=lambda item: item[0])
    for idx in range(len(boxes) - 1):
        case.assertLessEqual(boxes[idx][1], boxes[idx + 1][0], f"Overlap: {boxes[idx]} vs {boxes[idx + 1]}")


class TestBattery1ModernSliderCore(unittest.TestCase):
    """Battery 1: ModernSlider pointer, nudge, focus-gated wheel, keys, state & lifecycle."""

    def _build_slider(self, stack: ExitStack, value: int = 20, default_value=None, on_change=None) -> tuple:
        root = make_root(420, 180)
        stack.callback(gc.collect)
        stack.callback(root.destroy)
        var = tk.IntVar(value=value)
        other = tk.Entry(root)
        other.pack(pady=4)
        slider = ModernSlider(root, var, from_=0, to_=100, unit="m", step=5, page_step=20, resolution=1, default_value=default_value, on_change=on_change)
        slider.pack(fill="x", padx=16, pady=8)
        root.update_idletasks()
        root.update()
        return root, var, slider, other

    def test_click_drag_and_nudge_clamp(self) -> None:
        with ExitStack() as stack:
            root, var, slider, _ = self._build_slider(stack, value=10)
            y_mid = max(1, slider.canvas.winfo_height() // 2)
            x75 = int(round(slider._value_to_x(75)))
            slider.canvas.event_generate("<ButtonPress-1>", x=x75, y=y_mid)
            root.update_idletasks()
            self.assertTrue(slider._dragging)
            self.assertAlmostEqual(var.get(), 75, delta=2)
            x25 = int(round(slider._value_to_x(25)))
            slider.canvas.event_generate("<B1-Motion>", x=x25, y=y_mid)
            root.update_idletasks()
            self.assertAlmostEqual(var.get(), 25, delta=2)
            slider.canvas.event_generate("<ButtonRelease-1>", x=x25, y=y_mid)
            self.assertFalse(slider._dragging)
            var.set(0)
            slider.btn_minus.invoke()
            self.assertEqual(var.get(), 0)
            slider.btn_plus.invoke()
            self.assertEqual(var.get(), 5)
            var.set(100)
            slider.btn_plus.invoke()
            self.assertEqual(var.get(), 100)

    def test_focus_gated_mousewheel_and_disabled_wheel(self) -> None:
        with ExitStack() as stack:
            root, var, slider, other = self._build_slider(stack, value=30)
            other.focus_force()
            root.update()
            self.assertIsNone(slider._on_mousewheel(SimpleNamespace(delta=120, num=None)))
            slider.canvas.event_generate("<MouseWheel>", delta=120)
            root.update_idletasks()
            self.assertEqual(var.get(), 30)
            slider.canvas.focus_force()
            root.update()
            slider.canvas.event_generate("<MouseWheel>", delta=120)
            root.update_idletasks()
            self.assertEqual(var.get(), 35)
            self.assertEqual(slider._on_mousewheel(SimpleNamespace(delta=120, num=None)), "break")
            self.assertEqual(var.get(), 40)
            self.assertEqual(slider._on_mousewheel(SimpleNamespace(delta=-120, num=None)), "break")
            self.assertEqual(var.get(), 35)
            slider.set_state("disabled")
            self.assertIsNone(slider._on_mousewheel(SimpleNamespace(delta=120, num=None)))
            slider.canvas.event_generate("<MouseWheel>", delta=120)
            self.assertEqual(var.get(), 35)

    def test_keyboard_navigation(self) -> None:
        with ExitStack() as stack:
            root, var, slider, _ = self._build_slider(stack, value=50)
            slider.canvas.focus_force()
            root.update()
            seq = (
                ("<KeyPress-Right>", 55), ("<KeyPress-Up>", 60),
                ("<KeyPress-Left>", 55), ("<KeyPress-Down>", 50),
                ("<KeyPress-Prior>", 70), ("<KeyPress-Next>", 50),
                ("<KeyPress-Home>", 0), ("<KeyPress-End>", 100),
            )
            for keysym, expected in seq:
                slider.canvas.event_generate(keysym)
                root.update_idletasks()
                self.assertEqual(var.get(), expected, f"Failed on {keysym}")

    def test_disabled_state_sync_and_trace_cleanup(self) -> None:
        with ExitStack() as stack:
            root, var, slider, _ = self._build_slider(stack, value=40)
            slider.set_state("disabled")
            self.assertEqual(str(slider.scale.cget("state")), "disabled")
            self.assertEqual(str(slider.btn_minus.cget("state")), "disabled")
            self.assertEqual(str(slider.btn_plus.cget("state")), "disabled")
            slider.btn_plus.invoke()
            slider.canvas.event_generate("<ButtonPress-1>", x=int(slider._value_to_x(90)), y=10)
            slider.canvas.event_generate("<KeyPress-Right>")
            self.assertEqual(var.get(), 40)
            slider.scale.config(state="normal")
            self.assertEqual(slider.cget("state"), "normal")
            self.assertEqual(str(slider.btn_plus.cget("state")), "normal")
            slider.btn_plus.invoke()
            self.assertEqual(var.get(), 45)
            var.set(62)
            root.update_idletasks()
            self.assertEqual(slider._safe_get_var(), 62.0)
            traces_before = len(var.trace_info())
            slider.destroy()
            root.update_idletasks()
            self.assertLess(len(var.trace_info()), traces_before)
            var.set(88)

    def test_default_marker_render_click_drag_and_disabled(self) -> None:
        with ExitStack() as stack:
            _, _, no_def, _ = self._build_slider(stack, value=20)
            self.assertEqual(len(no_def.canvas.find_withtag("default_marker")), 0)
            seen = []
            root, var, slider, _ = self._build_slider(stack, value=20, default_value=25, on_change=seen.append)
            mx = slider._value_to_x(25)
            assert_marker_style(self, slider, SLIDER_DEFAULT_MARKER, mx)
            y_mid = max(1, slider.canvas.winfo_height() // 2)
            for dx in (0, 5):
                seen.clear()
                var.set(80)
                root.update_idletasks()
                click_default_marker(root, slider, offset_x=dx)
                self.assertEqual(var.get(), 25)
                self.assertAlmostEqual(slider._value_to_x(var.get()), mx, delta=0.5)
                self.assertEqual(seen, [25.0])
            x_drag = int(round(mx)) + 25
            slider.canvas.event_generate("<ButtonPress-1>", x=int(round(mx)), y=y_mid)
            slider.canvas.event_generate("<B1-Motion>", x=x_drag, y=y_mid)
            root.update_idletasks()
            self.assertTrue(slider._dragging)
            self.assertGreater(var.get(), 25)
            slider.canvas.event_generate("<ButtonRelease-1>", x=x_drag, y=y_mid)
            dragged_val = var.get()
            slider.set_state("disabled")
            assert_marker_style(self, slider, SLIDER_DEFAULT_MARKER_DISABLED, mx)
            click_default_marker(root, slider)
            self.assertEqual(var.get(), dragged_val)


class TestBattery2SettingsViewSliders(unittest.TestCase):
    """Battery 2: All 8 SettingsView sliders, range labels, pills, nudge dirty, Unlimited."""

    def test_slider_counts_labels_pills_and_nudge_dirty(self) -> None:
        with ExitStack() as stack:
            enter_settings_patches(stack)
            root, view = make_offscreen_settings(780, 520)
            stack.callback(gc.collect)
            stack.callback(root.destroy)
            gen, lim, act = subtab_sliders(view, "general"), subtab_sliders(view, "limits"), subtab_sliders(view, "actions")
            self.assertEqual((len(gen), len(lim), len(act)), (2, 5, 1))
            all_sliders = [w for w in iter_descendants(view) if isinstance(w, ModernSlider)]
            self.assertEqual(len(all_sliders), 8)
            lim_scales = [w for c, _ in lim for w in iter_descendants(c) if isinstance(w, tk.Scale)]
            self.assertEqual(len(lim_scales), 5)
            expected_units = ("m", "m", "m", "m", "s", "%", " KB/s", "s")
            for (card, slider), unit in zip(gen + lim + act, expected_units):
                self.assertTrue(slider.lbl_min.cget("text").endswith(unit))
                self.assertTrue(slider.lbl_max.cget("text").endswith(unit))
                pill = find_pill_label(card)
                self.assertEqual(int(str(pill.cget("highlightthickness"))), 1)
                self.assertEqual(pill.cget("bg"), SLIDER_PILL_BG)
                self.assertEqual(pill.cget("highlightbackground"), SLIDER_PILL_BORDER)
                self.assertTrue(pill.cget("text").endswith(unit))
            self.assertFalse(view._dirty)
            first_card, first_slider = lim[0]
            before_val = view.var_inactivity.get()
            first_slider.btn_plus.invoke()
            root.update_idletasks()
            self.assertEqual(view.var_inactivity.get(), before_val + 1)
            self.assertEqual(find_pill_label(first_card).cget("text"), f"{before_val + 1}m")
            self.assertTrue(view._dirty)

    def test_unlimited_disables_hybrid_slider_buttons_and_pill(self) -> None:
        with ExitStack() as stack:
            enter_settings_patches(stack)
            root, view = make_offscreen_settings(780, 520)
            stack.callback(gc.collect)
            stack.callback(root.destroy)
            hw = view._hybrid_timeout_widgets
            slider, pill = hw["slider"], hw["value"]
            view.var_waiting_mode.set("Unlimited")
            root.update_idletasks()
            self.assertEqual(slider.cget("state"), "disabled")
            self.assertEqual(str(slider.btn_minus.cget("state")), "disabled")
            self.assertEqual(str(slider.btn_plus.cget("state")), "disabled")
            self.assertEqual(pill.cget("fg"), TEXT_MUTED)
            self.assertEqual(pill.cget("bg"), BG_SUBSURFACE)
            self.assertEqual(pill.cget("highlightbackground"), BORDER_MUTED)
            for mode in ("Hybrid", "Timer"):
                view.var_waiting_mode.set(mode)
                root.update_idletasks()
                self.assertEqual(slider.cget("state"), "normal")
                self.assertEqual(pill.cget("fg"), ACCENT_CYAN)
                self.assertEqual(pill.cget("bg"), SLIDER_PILL_BG)
                self.assertEqual(pill.cget("highlightbackground"), SLIDER_PILL_BORDER)


class TestBattery3ResponsiveGeometryAndScroll(unittest.TestCase):
    """Battery 3: 720x500 & 780x520 slider card geometry and SlimScrollableFrame scroll."""

    def _assert_subtab_cards_fit(self, root: tk.Tk, view: SettingsView, subtab: str) -> None:
        view.set_subtab(subtab)
        root.update_idletasks()
        root.update()
        for card, slider in subtab_sliders(view, subtab):
            pill = find_pill_label(card)
            title = next(w for w in iter_descendants(pill.master) if isinstance(w, tk.Label) and w is not pill)
            _assert_row_in_card(self, card, [title, pill])
            _assert_row_in_card(self, card, [slider.btn_minus, slider.canvas, slider.btn_plus])
            _assert_row_in_card(self, card, [slider.lbl_min, slider.lbl_max])

    def test_720x500_and_780x520_slider_card_geometry(self) -> None:
        for width, height in ((720, 500), (780, 520)):
            with self.subTest(size=f"{width}x{height}"), ExitStack() as stack:
                enter_settings_patches(stack)
                root, view = make_offscreen_settings(width, height)
                stack.callback(gc.collect)
                stack.callback(root.destroy)
                for subtab in ("general", "limits", "actions"):
                    self._assert_subtab_cards_fit(root, view, subtab)

    def test_limits_unfocused_wheel_scrolls_page_without_mutating_sliders(self) -> None:
        with ExitStack() as stack:
            enter_settings_patches(stack)
            root, view = make_offscreen_settings(720, 500)
            stack.callback(gc.collect)
            stack.callback(root.destroy)
            view.set_subtab("limits")
            root.update_idletasks()
            root.update()
            view.entry_search.focus_force()
            root.update()
            lim_vars = [view.var_inactivity, view.var_timer, view.var_sim_timer, view.var_cpu, view.var_net]
            before_vals = [v.get() for v in lim_vars]
            y_before = view.canvas.yview()[0]
            target_slider = subtab_sliders(view, "limits")[0][1]
            target_slider.canvas.event_generate("<MouseWheel>", delta=-120)
            root.update_idletasks()
            self.assertGreater(view.canvas.yview()[0], y_before)
            self.assertEqual([v.get() for v in lim_vars], before_vals)


class TestBattery4DeckAndWindowParity(unittest.TestCase):
    """Battery 4: SettingsDeck and SettingsWindow ModernSlider parity."""

    def test_settings_deck_sliders_presets_and_unlimited(self) -> None:
        with ExitStack() as stack:
            root = make_root(760, 460)
            stack.callback(gc.collect)
            stack.callback(root.destroy)
            deck = SettingsDeck(root, config=SettingsConfig())
            deck.pack(fill="both", expand=True)
            root.update_idletasks()
            sliders = [w for w in iter_descendants(deck) if isinstance(w, ModernSlider)]
            self.assertEqual(len(sliders), 5)
            btn_prod = next(w for w in iter_descendants(deck) if isinstance(w, tk.Button) and w.cget("text") == "15m Prod")
            btn_prod.invoke()
            root.update_idletasks()
            self.assertEqual(deck.lbl_inactivity.cget("text"), "60s")
            self.assertEqual(deck.lbl_timer.cget("text"), "15m")
            self.assertEqual(deck.lbl_hybrid.cget("text"), "10m")
            deck.var_mode.set("Unlimited")
            root.update_idletasks()
            self.assertEqual(deck._hybrid_slider.cget("state"), "disabled")
            self.assertEqual(deck.lbl_hybrid.cget("fg"), TEXT_MUTED)
            self.assertEqual(deck.lbl_hybrid.cget("bg"), BG_SUBSURFACE)
            self.assertEqual(deck.lbl_hybrid.cget("highlightbackground"), BORDER_MUTED)

    def test_settings_window_380x480_sliders_unclipped_actions_and_config(self) -> None:
        with ExitStack() as stack:
            win = SettingsWindow(config=SettingsConfig())
            stack.callback(gc.collect)
            stack.callback(win.destroy)
            win.attributes("-alpha", 0.0)
            win.geometry("380x480+-2500+-2500")
            win.update_idletasks()
            win.update()
            sliders = [w for w in iter_descendants(win) if isinstance(w, ModernSlider)]
            self.assertEqual(len(sliders), 4)
            btn_min = next(w for w in iter_descendants(win) if isinstance(w, tk.Button) and "Minimize" in w.cget("text"))
            btn_save = next(w for w in iter_descendants(win) if isinstance(w, tk.Button) and "Save & Apply" in w.cget("text"))
            wy = win.winfo_rooty()
            for btn in (btn_min, btn_save):
                self.assertGreater(btn.winfo_width(), 0)
                self.assertGreater(btn.winfo_height(), 0)
                self.assertGreaterEqual(btn.winfo_rooty(), wy)
                self.assertLessEqual(btn.winfo_rooty() + btn.winfo_height(), wy + 480)
            before_inact, before_timer = win.user_inactivity_var.get(), win.shutdown_timer_var.get()
            sliders[0].btn_plus.invoke()
            sliders[2].btn_plus.invoke()
            cfg = win.get_config()
            self.assertEqual(cfg.user_inactivity_sec, before_inact + 5)
            self.assertEqual(cfg.master_shutdown_timer_min, before_timer + 1)


if __name__ == "__main__":
    unittest.main()
