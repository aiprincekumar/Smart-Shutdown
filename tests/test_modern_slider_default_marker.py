# -*- coding: utf-8 -*-
"""tests.test_modern_slider_default_marker: Shared helpers & default-marker parity tests.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import ExitStack
import gc
import os
import tkinter as tk
import unittest
from unittest.mock import patch

os.environ.setdefault("ANTIGRAVITY_TEST_MODE", "1")

from core.config import SettingsConfig
from gui.components.modern_slider import ModernSlider
from gui.components.settings_deck import SettingsDeck
from gui.components.settings_view import SettingsView
from gui.settings_window import SettingsWindow
from gui.theme import SLIDER_DEFAULT_MARKER_DISABLED


def enter_settings_patches(stack: ExitStack) -> None:
    """Patch startup, test-mode, and persistence side-effects for hermetic tests."""
    for target, val in (
        ("gui.components.settings_view.is_startup_enabled", False), ("core.startup.is_startup_enabled", False),
        ("gui.components.settings_startup_grid.enable_startup", True), ("gui.components.settings_startup_grid.disable_startup", True),
        ("gui.components.settings_startup_grid.save_settings_config", True), ("gui.components.settings_startup_grid.is_running_under_test", True),
    ):
        stack.enter_context(patch(target, return_value=val))


def make_root(width: int = 420, height: int = 200) -> tk.Tk:
    """Create an offscreen alpha-0.0 Tk root settled at width x height."""
    root = tk.Tk()
    root.attributes("-alpha", 0.0)
    root.geometry(f"{width}x{height}+-2500+-2500")
    root.update()
    return root


def iter_descendants(widget: tk.Widget) -> list:
    """Return all descendant widgets under widget."""
    return [item for child in widget.winfo_children() for item in (child, *iter_descendants(child))]


def subtab_sliders(view: SettingsView, subtab: str) -> list:
    """Return (card, ModernSlider) pairs registered under a SettingsView subtab."""
    return [(card, w) for card, tab, _ in view._cards if tab == subtab for w in iter_descendants(card) if isinstance(w, ModernSlider)]


def find_pill_label(card: tk.Widget) -> tk.Label:
    """Locate the numeric pill badge tk.Label inside a SettingsView slider card."""
    return next(w for w in iter_descendants(card) if isinstance(w, tk.Label) and int(str(w.cget("highlightthickness"))) == 1)


def click_default_marker(root: tk.Misc, slider: ModernSlider, offset_x: int = 0) -> None:
    """Click the default marker on slider.canvas at mx + offset_x and flush events."""
    mx = slider._default_x()
    assert mx is not None
    y_mid, x = max(1, slider.canvas.winfo_height() // 2), int(round(mx)) + offset_x
    slider.canvas.event_generate("<ButtonPress-1>", x=x, y=y_mid)
    slider.canvas.event_generate("<ButtonRelease-1>", x=x, y=y_mid)
    root.update_idletasks()


def assert_marker_style(case: unittest.TestCase, slider: ModernSlider, fill: str, expected_x: float = None) -> None:
    """Assert default_marker canvas items exist with expected fill and optional x."""
    items = slider.canvas.find_withtag("default_marker")
    case.assertEqual(len(items), 2)
    for item in items:
        case.assertEqual(slider.canvas.itemcget(item, "fill").lower(), fill.lower())
        if expected_x is not None:
            coords = slider.canvas.coords(item)
            case.assertAlmostEqual((coords[0] + coords[2]) / 2.0, expected_x, delta=0.5)


class TestSettingsDefaultsMarkerParity(unittest.TestCase):
    """Verify SettingsConfig default parity and default-marker click reset across all UIs."""

    def test_settings_view_default_markers_and_click_reset(self) -> None:
        c = SettingsConfig()
        with ExitStack() as stack:
            enter_settings_patches(stack)
            root = make_root(780, 520)
            stack.callback(gc.collect)
            stack.callback(root.destroy)
            view = SettingsView(root, config=c)
            view.pack(fill="both", expand=True)
            root.update()
            expected = (c.ai_recheck_interval_min, c.waiting_hybrid_timeout_min, max(1, c.user_inactivity_sec // 60), c.master_shutdown_timer_min, c.simulation_timer_sec, c.cpu_threshold_pct, c.network_threshold_kb, c.pre_shutdown_close_window_sec)
            self.assertEqual(expected, (5, 10, 1, 15, 300, 15.0, 50.0, 30))
            sliders = subtab_sliders(view, "general") + subtab_sliders(view, "limits") + subtab_sliders(view, "actions")
            self.assertEqual(tuple(s.spec.default_value for _, s in sliders), expected)
            view.set_subtab("limits")
            root.update()
            timer_card, timer_slider = subtab_sliders(view, "limits")[1]
            view.var_timer.set(45)
            self.assertEqual(find_pill_label(timer_card).cget("text"), "45m")
            click_default_marker(root, timer_slider)
            self.assertEqual((view.var_timer.get(), find_pill_label(timer_card).cget("text"), view._dirty), (15, "15m", True))

    def test_settings_deck_default_markers_unlimited_and_click_reset(self) -> None:
        c = SettingsConfig()
        with ExitStack() as stack:
            root = make_root(760, 460)
            stack.callback(gc.collect)
            stack.callback(root.destroy)
            deck = SettingsDeck(root, config=c)
            deck.pack(fill="both", expand=True)
            root.update()
            d_sliders = [w for w in iter_descendants(deck) if isinstance(w, ModernSlider)]
            d_expected = (c.user_inactivity_sec, c.ai_recheck_interval_min, c.master_shutdown_timer_min, c.pre_shutdown_close_window_sec, c.waiting_hybrid_timeout_min)
            self.assertEqual(d_expected, (60, 5, 15, 30, 10))
            self.assertEqual(tuple(s.spec.default_value for s in d_sliders), d_expected)
            deck.var_timer.set(40)
            click_default_marker(root, d_sliders[2])
            self.assertEqual((deck.var_timer.get(), deck.lbl_timer.cget("text")), (15, "15m"))
            deck.var_mode.set("Unlimited")
            root.update_idletasks()
            assert_marker_style(self, deck._hybrid_slider, SLIDER_DEFAULT_MARKER_DISABLED)
            deck.var_hybrid.set(35)
            click_default_marker(root, deck._hybrid_slider)
            self.assertEqual(deck.var_hybrid.get(), 35)

    def test_settings_window_default_markers_and_click_reset(self) -> None:
        c = SettingsConfig()
        with ExitStack() as stack:
            win = SettingsWindow(config=c)
            stack.callback(gc.collect)
            stack.callback(win.destroy)
            win.attributes("-alpha", 0.0)
            win.geometry("380x480+-2500+-2500")
            win.update()
            w_sliders = [w for w in iter_descendants(win) if isinstance(w, ModernSlider)]
            w_expected = (c.user_inactivity_sec, c.ai_recheck_interval_min, c.master_shutdown_timer_min, c.pre_shutdown_close_window_sec)
            self.assertEqual(w_expected, (60, 5, 15, 30))
            self.assertEqual(tuple(s.spec.default_value for s in w_sliders), w_expected)
            win.shutdown_timer_var.set(42)
            click_default_marker(win, w_sliders[2])
            self.assertEqual(win.shutdown_timer_var.get(), 15)


if __name__ == "__main__":
    unittest.main()
