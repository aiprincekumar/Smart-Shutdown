# -*- coding: utf-8 -*-
"""
tests.test_settings_e2e_ui: Hermetic UI/UX E2E tests for SettingsView conditional states,
dynamic Hybrid radio label, sub-tab active borders, search clear + Escape, dirty footer
state, and 720x500 responsive geometry across all 5 sub-tabs.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import ExitStack
import os
import tkinter as tk
import unittest
from unittest.mock import patch

os.environ.setdefault("ANTIGRAVITY_TEST_MODE", "1")

from core.config import SettingsConfig
from gui.components.settings_view import SettingsView
from gui.theme import ACCENT_CYAN, BORDER_MUTED


def _enter_settings_patches(stack: ExitStack) -> None:
    """Patch startup, test-mode, and persistence side-effects for hermetic SettingsView tests."""
    for target, val in (
        ("gui.components.settings_view.is_startup_enabled", False),
        ("core.startup.is_startup_enabled", False),
        ("gui.components.settings_startup_grid.enable_startup", True),
        ("gui.components.settings_startup_grid.disable_startup", True),
        ("gui.components.settings_startup_grid.save_settings_config", True),
        ("gui.components.settings_startup_grid.is_running_under_test", True),
    ):
        stack.enter_context(patch(target, return_value=val))


def _make_offscreen_settings(width: int = 780, height: int = 520, cfg: SettingsConfig | None = None) -> tuple:
    """Create an offscreen alpha-0.0 Tk root and packed SettingsView settled at width x height."""
    root = tk.Tk()
    root.attributes("-alpha", 0.0)
    root.geometry(f"{width}x{height}+-2500+-2500")
    view = SettingsView(root, config=cfg or SettingsConfig())
    view.pack(fill="both", expand=True)
    root.update_idletasks()
    root.update()
    return root, view


def _iter_descendants(widget: tk.Widget) -> list:
    """Return all descendant widgets under widget."""
    out, queue = [], list(widget.winfo_children())
    while queue:
        curr = queue.pop(0)
        out.append(curr)
        queue.extend(curr.winfo_children())
    return out


def _assert_row_fits(case: unittest.TestCase, container: tk.Widget, widgets: list) -> None:
    """Assert widgets fit inside container with positive size and zero horizontal overlap/clipping."""
    cx, cy = container.winfo_rootx(), container.winfo_rooty()
    cr, cb = cx + container.winfo_width(), cy + container.winfo_height()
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


def _scroll_height(canvas: tk.Canvas) -> int:
    """Return total scrollable pixel height from canvas scrollregion."""
    parts = [float(x) for x in str(canvas.cget("scrollregion") or "0 0 0 0").split()]
    return int(parts[3] - parts[1]) if len(parts) == 4 else 0


class TestBattery4ConditionalStatesAndSearchUX(unittest.TestCase):
    """Battery 4: Hybrid timeout disable/enable, dynamic label, sub-tab border, search clear & dirty state."""

    def _assert_hybrid_conditional_controls(self, root: tk.Tk, view: SettingsView) -> None:
        hw = view._hybrid_timeout_widgets
        view.var_waiting_mode.set("Unlimited")
        root.update_idletasks()
        self.assertEqual(str(hw["scale"].cget("state")), "disabled")
        self.assertEqual(hw["note"].winfo_manager(), "pack")
        for mode in ("Hybrid", "Timer"):
            view.var_waiting_mode.set(mode)
            root.update_idletasks()
            self.assertEqual(str(hw["scale"].cget("state")), "normal")
            self.assertEqual(hw["note"].winfo_manager(), "")
        view.var_hybrid_timeout.set(27)
        root.update_idletasks()
        self.assertEqual(view._hybrid_radio_btn.cget("text"), "Hybrid (27m)")

    def _assert_subtab_active_borders(self, root: tk.Tk, view: SettingsView) -> None:
        for tid, _ in SettingsView.SUBTABS:
            view.set_subtab(tid)
            root.update_idletasks()
            for other_id, btn in view._subtab_buttons.items():
                self.assertEqual(int(btn.cget("highlightthickness")), 1)
                self.assertEqual(btn.cget("highlightbackground"), ACCENT_CYAN if other_id == tid else BORDER_MUTED)

    def _assert_search_clear_and_escape(self, root: tk.Tk, view: SettingsView) -> None:
        view.set_subtab("general")
        self.assertEqual(view.btn_clear_search.winfo_manager(), "")
        view.search_var.set("cpu")
        root.update_idletasks()
        self.assertEqual(view.btn_clear_search.winfo_manager(), "pack")
        view.btn_clear_search.invoke()
        root.update_idletasks()
        self.assertEqual(view.search_var.get(), "")
        self.assertEqual(view.btn_clear_search.winfo_manager(), "")

        view.entry_search.insert(0, "hibernate")
        root.update_idletasks()
        self.assertEqual(view.btn_clear_search.winfo_manager(), "pack")
        view.entry_search.focus_force()
        view.entry_search.event_generate("<Escape>")
        root.update_idletasks()
        self.assertEqual(view.search_var.get(), "")
        self.assertEqual(view.btn_clear_search.winfo_manager(), "")
        self.assertTrue(all(c.winfo_manager() == "pack" for c, sub, _ in view._cards if sub == "general"))

    def _assert_dirty_footer_and_save(self, root: tk.Tk, view: SettingsView) -> None:
        view.var_cpu.set(55.0)
        root.update_idletasks()
        self.assertTrue(view._dirty)
        self.assertIn("unsaved", view.lbl_status.cget("text").lower())
        view._on_save_clicked()
        self.assertFalse(view._dirty)
        self.assertIn("saved", view.lbl_status.cget("text").lower())

    def test_hybrid_conditional_ui_subtab_borders_search_clear_and_dirty_footer(self) -> None:
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            root, view = _make_offscreen_settings(780, 520)
            stack.callback(root.destroy)
            self._assert_hybrid_conditional_controls(root, view)
            self._assert_subtab_active_borders(root, view)
            self._assert_search_clear_and_escape(root, view)
            self._assert_dirty_footer_and_save(root, view)


class TestBattery5Responsive720x500Geometry(unittest.TestCase):
    """Battery 5: 720x500 toolbar, footer, sub-tab toolbars, and collapse/expand scrollregion sync."""

    def _verify_application_scroll_and_toolbar(self, root: tk.Tk, view: SettingsView) -> None:
        app_left = [w for w in _iter_descendants(view.app_toolbar) if isinstance(w, tk.Button)]
        _assert_row_fits(self, view.app_toolbar, app_left + [view.lbl_app_counter.master])
        expanded_h = _scroll_height(view.canvas)
        view._on_collapse_all_categories()
        root.update_idletasks()
        self.assertGreater(expanded_h, _scroll_height(view.canvas))
        view._on_expand_all_categories()
        root.update_idletasks()
        self.assertEqual(_scroll_height(view.canvas), expanded_h)

    def _verify_subtab_geometry(self, root: tk.Tk, view: SettingsView, subtab: str) -> None:
        subtab_btns = [view._subtab_buttons[tid] for tid, _ in SettingsView.SUBTABS]
        footer_items = [view.btn_reset, view.lbl_status, view.btn_save]
        view.set_subtab(subtab)
        root.update_idletasks()
        root.update()
        _assert_row_fits(self, view.toolbar, subtab_btns + [view.entry_search])
        if subtab == "startup":
            view.search_var.set("tray")
            root.update_idletasks()
            root.update()
            _assert_row_fits(self, view.toolbar, subtab_btns + [view.entry_search, view.btn_clear_search])
            view.clear_search()
            root.update_idletasks()
        _assert_row_fits(self, view.footer, footer_items)
        if subtab == "application":
            self._verify_application_scroll_and_toolbar(root, view)
        if subtab == "monitoring":
            mon_btns = [w for w in _iter_descendants(view.monitoring_toolbar) if isinstance(w, tk.Button)]
            _assert_row_fits(self, view.monitoring_toolbar, [view.lbl_monitoring_counter.master] + mon_btns)

    def test_720x500_all_subtabs_and_collapse_expand_scrollregion(self) -> None:
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            root, view = _make_offscreen_settings(720, 500)
            stack.callback(root.destroy)
            for subtab, _ in SettingsView.SUBTABS:
                with self.subTest(subtab=subtab):
                    self._verify_subtab_geometry(root, view, subtab)


if __name__ == "__main__":
    unittest.main()
