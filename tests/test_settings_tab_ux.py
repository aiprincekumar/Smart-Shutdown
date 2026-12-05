# -*- coding: utf-8 -*-
"""
tests.test_settings_tab_ux: Hermetic UX, control round-trip, state-sync, scroll viewport,
720x500 responsive wrapping, search ordering, and empty-state tests for SettingsView.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import ExitStack
import inspect
import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from core.config import SettingsConfig
from core.coordinator import SentinelCoordinator
from core.history import HistoryStore
from gui.components.modern_checkbox import ModernCheckbox
from gui.components.settings_view import SettingsView
from gui.components.slim_scrollbar import SlimScrollableFrame
from gui.theme import BG_SUBSURFACE, BORDER_CARD, STATUS_AMBER, STATUS_RED, TEXT_SECONDARY
from gui.unified_app import UnifiedSentinelApp


def _enter_settings_patches(stack: ExitStack) -> None:
    """Patch startup, test-mode, and persistence side-effects for hermetic SettingsView tests."""
    for target, val in (
        ("gui.components.settings_config_binder.is_startup_enabled", False), ("core.startup.is_startup_enabled", False),
        ("gui.components.settings_startup_grid.enable_startup", True), ("gui.components.settings_startup_grid.disable_startup", True),
        ("gui.components.settings_startup_grid.save_settings_config", True), ("gui.components.settings_startup_grid.is_running_under_test", True),
    ):
        stack.enter_context(patch(target, return_value=val))


def _enter_app_patches(stack: ExitStack) -> None:
    """Patch OS tray, startup, hardware, and disk persistence for UnifiedSentinelApp tests."""
    _enter_settings_patches(stack)
    net = SimpleNamespace(bytes_recv=0, bytes_sent=0)
    sys_m = {
        "ram_percent": 30.0, "ram_used_gb": 4.0, "ram_total_gb": 16.0, "disk_percent": 40.0,
        "disk_used_gb": 100.0, "disk_total_gb": 250.0, "gpu_percent": None, "gpu_temp_c": None,
        "igpu_percent": None, "igpu_temp_c": None, "battery_percent": None, "battery_plugged": None, "uptime_sec": 120,
    }
    tree = {"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}
    for target, val in (
        ("gui.app_event_bridge.save_settings_config", True), ("gui.app_event_bridge.sync_windows_startup", None),
        ("core.audio.is_audio_stream_active", False), ("core.process_tree.get_process_tree_telemetry", tree),
        ("core.process_tree.is_process_tree_busy", False), ("psutil.cpu_percent", 2.0),
        ("psutil.net_io_counters", net), ("core.telemetry_collector.collect_system_metrics", sys_m),
        ("core.input_hook.get_last_input_tick", 1000), ("core.input_hook.get_user_idle_seconds", 0.0),
        ("core.input_hook.get_idle_seconds", 0.0),
    ):
        stack.enter_context(patch(target, return_value=val))
    stack.enter_context(patch("gui.unified_app.create_system_tray_icon", return_value=None))


def _make_offscreen_settings(width: int = 780, height: int = 520, cfg: SettingsConfig | None = None, **view_kw) -> tuple:
    """Create a withdrawn offscreen Tk root and packed SettingsView settled at width x height."""
    root = tk.Tk()
    root.attributes("-alpha", 0.0)
    root.geometry(f"{width}x{height}+-2500+-2500")
    view = SettingsView(root, config=cfg or SettingsConfig(), **view_kw)
    view.pack(fill="both", expand=True)
    root.update_idletasks()
    root.update()
    return root, view


def _iter_descendants(widget: tk.Widget) -> list:
    """Return a flat list of all descendant widgets under widget."""
    out = []
    queue = list(widget.winfo_children())
    while queue:
        curr = queue.pop(0)
        out.append(curr)
        queue.extend(curr.winfo_children())
    return out


class TestBattery1MissingControlsAndDemo10s(unittest.TestCase):
    """Battery 1: General/Actions control round-trips, bounds clamping, 5 Limits sliders, Demo (10s)."""

    def test_missing_controls_load_roundtrip_clamp_and_limits_five_sliders(self) -> None:
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            cfg = SettingsConfig(
                ai_recheck_interval_min=12, pre_shutdown_close_window_sec=75,
                waiting_mode="Timer", waiting_hybrid_timeout_min=25,
            )
            root, view = _make_offscreen_settings(780, 520, cfg=cfg)
            try:
                self.assertEqual(view.var_ai_recheck.get(), 12)
                self.assertEqual(view.var_pre_close.get(), 75)
                self.assertEqual(view.var_waiting_mode.get(), "Timer")
                self.assertEqual(view.var_hybrid_timeout.get(), 25)
                view.var_ai_recheck.set(18)
                view.var_pre_close.set(90)
                view.var_waiting_mode.set("Unlimited")
                view.var_hybrid_timeout.set(45)
                updated = view.get_config()
                self.assertEqual(updated.ai_recheck_interval_min, 18)
                self.assertEqual(updated.pre_shutdown_close_window_sec, 90)
                self.assertEqual(updated.waiting_mode, "Unlimited")
                self.assertEqual(updated.waiting_hybrid_timeout_min, 45)
                view.var_ai_recheck.set(0)
                view.var_pre_close.set(2)
                view.var_waiting_mode.set("InvalidMode")
                view.var_hybrid_timeout.set(0)
                low_clamped = view.get_config()
                self.assertEqual(low_clamped.ai_recheck_interval_min, 1)
                self.assertEqual(low_clamped.pre_shutdown_close_window_sec, 10)
                self.assertEqual(low_clamped.waiting_mode, "Hybrid")
                self.assertEqual(low_clamped.waiting_hybrid_timeout_min, 1)
                view.var_ai_recheck.set(99)
                view.var_pre_close.set(999)
                view.var_hybrid_timeout.set(120)
                high_clamped = view.get_config()
                self.assertEqual(high_clamped.ai_recheck_interval_min, 30)
                self.assertEqual(high_clamped.pre_shutdown_close_window_sec, 120)
                self.assertEqual(high_clamped.waiting_hybrid_timeout_min, 60)
                limits_cards = [c for c in view._cards if c[1] == "limits"]
                self.assertEqual(len(limits_cards), 5)
                limits_scales = [w for card, _, _ in limits_cards for w in _iter_descendants(card) if isinstance(w, tk.Scale)]
                self.assertEqual(len(limits_scales), 5)
            finally:
                root.destroy()

    def _assert_mode_buttons_single_row(self, view: SettingsView) -> None:
        btn_10s = view._mode_buttons["Demo (10s)"]
        modes_row = btn_10s.master
        rx, ry = modes_row.winfo_rootx(), modes_row.winfo_rooty()
        rr, rb = rx + modes_row.winfo_width(), ry + modes_row.winfo_height()
        boxes = []
        for mode_name in ("Live", "Demo (30s)", "Demo (10s)", "Simulation"):
            btn = view._mode_buttons[mode_name]
            bx, by, bw, bh = btn.winfo_rootx(), btn.winfo_rooty(), btn.winfo_width(), btn.winfo_height()
            self.assertGreater(bw, 0)
            self.assertGreater(bh, 0)
            self.assertGreaterEqual(bx, rx)
            self.assertLessEqual(bx + bw, rr)
            self.assertGreaterEqual(by, ry)
            self.assertLessEqual(by + bh, rb)
            boxes.append((bx, bx + bw, by))
        self.assertEqual(len({b[2] for b in boxes}), 1)
        boxes.sort(key=lambda item: item[0])
        for idx in range(len(boxes) - 1):
            self.assertLessEqual(boxes[idx][1], boxes[idx + 1][0])

    def _assert_mode_btn_state(self, btn: tk.Button, active: bool, active_color: str = "") -> None:
        self.assertEqual(int(btn.cget("highlightthickness")), 1)
        self.assertEqual(btn.cget("bg"), "#0D2535" if active else BG_SUBSURFACE)
        self.assertEqual(btn.cget("fg"), active_color if active else TEXT_SECONDARY)
        self.assertEqual(btn.cget("highlightbackground"), active_color if active else BORDER_CARD)

    def test_demo_10s_single_row_and_independent_mode_sync(self) -> None:
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            on_mode_change = MagicMock()
            root, view = _make_offscreen_settings(720, 500, on_mode_change=on_mode_change)
            try:
                self.assertIn("Demo (10s)", view._mode_buttons)
                self.assertIn("Demo (30s)", view._mode_buttons)
                view.set_subtab("actions")
                root.update_idletasks()
                root.update()
                self._assert_mode_buttons_single_row(view)

                view.set_mode("Demo (10s)")
                on_mode_change.assert_called_once_with("Demo (10s)")
                self.assertEqual(view.get_config().execution_mode, "Demo (10s)")

                on_mode_change.reset_mock()
                view.sync_mode_buttons("Demo (10s)")
                on_mode_change.assert_not_called()
                btn_10s, btn_30s = view._mode_buttons["Demo (10s)"], view._mode_buttons["Demo (30s)"]
                self._assert_mode_btn_state(btn_10s, True, STATUS_AMBER)
                self._assert_mode_btn_state(btn_30s, False)

                view.sync_mode_buttons("Demo (30s)")
                self._assert_mode_btn_state(btn_30s, True, STATUS_RED)
                self._assert_mode_btn_state(btn_10s, False)
            finally:
                root.destroy()


class TestBattery2StateSyncFooterAndResetPreservation(unittest.TestCase):
    """Battery 2: Subtab search/scroll reset, footer feedback, reset history, and Restore Saved."""

    def test_set_subtab_clears_search_and_resets_scroll_to_top(self) -> None:
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            root, view = _make_offscreen_settings(780, 520)
            try:
                view.set_subtab("application")
                root.update_idletasks()
                root.update()
                view.canvas.yview_moveto(0.5)
                root.update_idletasks()
                self.assertGreater(view.canvas.yview()[0], 0.0)
                view.search_var.set("cpu")
                root.update_idletasks()
                self.assertEqual(view.search_query, "cpu")
                view.canvas.yview_moveto(0.5)
                root.update_idletasks()
                view.set_subtab("general")
                root.update_idletasks()
                self.assertEqual(view.search_var.get(), "")
                self.assertEqual(view.search_query, "")
                self.assertEqual(view.canvas.yview()[0], 0.0)
            finally:
                root.destroy()

    def test_save_footer_reset_history_and_restore_saved_apps_survival(self) -> None:
        store = HistoryStore(db_path=None)
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            cfg = SettingsConfig(execution_mode="Simulation")
            root, view = _make_offscreen_settings(780, 520, cfg=cfg, history_store=store)
            try:
                view.var_app_targets["Google Chrome"].set(False)
                view._on_save_clicked()
                self.assertIn("saved", view.lbl_status.cget("text").lower())
                view._on_reset_clicked()
                self.assertTrue(view.var_app_targets["Google Chrome"].get())
                self.assertIn("defaults loaded", view.lbl_status.cget("text").lower())
                reset_evs = [e for e in store.get_events(newest_first=False) if e["event_code"] == "settings_reset"]
                self.assertEqual(len(reset_evs), 1)
                self.assertEqual(reset_evs[0]["mode"], view.var_exec_mode.get())
                view._on_restore_saved_apps()
                self.assertFalse(view.var_app_targets["Google Chrome"].get())
            finally:
                root.destroy()
                store.close()


class TestBattery3ViewportWrappingToolbarOrderAndEmptyState(unittest.TestCase):
    """Battery 3: SlimScrollableFrame, no bind_all, 720x500 wrapping, search order & empty state."""

    def test_slim_scrollable_frame_no_bind_all_and_unified_app_switch_tab(self) -> None:
        store = HistoryStore(db_path=None)
        with ExitStack() as stack:
            _enter_app_patches(stack)
            cfg = SettingsConfig(execution_mode="Simulation")
            coord = SentinelCoordinator(config=cfg, dry_run=True, history_store=store)
            app = UnifiedSentinelApp(coordinator=coord, config=cfg, dry_run=True, auto_start=False)
            try:
                app.withdraw()
                app.attributes("-alpha", 0.0)
                view = app.settings_view
                self.assertIsInstance(view.settings_viewport, SlimScrollableFrame)
                self.assertNotIn("bind_all", inspect.getsource(SettingsView))
                view.refresh_scroll_region()
                app.switch_tab("settings")
                app.update_idletasks()
                self.assertEqual(app.current_tab, "settings")
                self.assertTrue(app.settings_visible)
            finally:
                app.destroy()
                store.close()

    def _assert_app_cards_wrap(self, view: SettingsView) -> None:
        for _c, _l, _cf, _gf, cards in view._app_category_sections:
            for card, _t, desc, _k, _v, _cb in cards:
                self._assert_card_wrap_and_checkbox(card, desc)

    def _assert_monitoring_cards_wrap(self, view: SettingsView) -> None:
        for _g, _sf, _gf, _cnt, entries in view._monitoring_sections:
            for card, spec, _b, _cb in entries:
                self._assert_card_wrap_and_checkbox(card, spec.description)

    def test_720x500_application_and_monitoring_wrapping_and_checkbox_bounds(self) -> None:
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            root, view = _make_offscreen_settings(720, 500)
            try:
                for subtab, check in (
                    ("application", self._assert_app_cards_wrap),
                    ("monitoring", self._assert_monitoring_cards_wrap),
                ):
                    view.set_subtab(subtab)
                    root.update_idletasks()
                    root.update()
                    check(view)
            finally:
                root.destroy()

    def _assert_card_wrap_and_checkbox(self, card: tk.Frame, desc_text: str) -> None:
        descendants = _iter_descendants(card)
        desc_lbls = [w for w in descendants if isinstance(w, tk.Label) and w.cget("text") == desc_text]
        self.assertEqual(len(desc_lbls), 1)
        self.assertGreater(int(desc_lbls[0].cget("wraplength")), 0)

        cbs = [w for w in descendants if isinstance(w, ModernCheckbox)]
        self.assertEqual(len(cbs), 1)
        cb = cbs[0]
        card_right = card.winfo_rootx() + card.winfo_width()
        wx, ww = cb.winfo_rootx(), cb.winfo_width()
        self.assertGreaterEqual(ww, 18)
        self.assertGreaterEqual(wx, card.winfo_rootx())
        self.assertLessEqual(wx + ww, card_right)

    def test_chrome_search_app_toolbar_order_and_empty_search_state(self) -> None:
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            root, view = _make_offscreen_settings(780, 520)
            try:
                view.search_var.set("chrome")
                root.update_idletasks()
                slaves = view.cards_frame.pack_slaves()
                browsers_frame = next(sec[2] for sec in view._app_category_sections if sec[0] == "browsers")
                self.assertEqual(view.app_toolbar.winfo_manager(), "pack")
                self.assertEqual(browsers_frame.winfo_manager(), "pack")
                self.assertEqual(slaves.index(view.app_toolbar), slaves.index(browsers_frame) - 1)
                for card, subtab, _ in view._cards:
                    if subtab in ("general", "actions"):
                        self.assertNotIn(card, slaves)
                for _gid, sec_frame, _cards in view._startup_sections:
                    self.assertNotIn(sec_frame, slaves)

                view.search_var.set("__nonexistent_setting_query__")
                root.update_idletasks()
                self.assertEqual(view.lbl_empty_search.winfo_manager(), "pack")
                self.assertEqual(view.lbl_empty_search.cget("text"), "No matching settings found")
                self.assertEqual(view.app_toolbar.winfo_manager(), "")
                self.assertEqual(view.monitoring_toolbar.winfo_manager(), "")
                view.search_var.set("")
                root.update_idletasks()
                self.assertEqual(view.lbl_empty_search.winfo_manager(), "")
            finally:
                root.destroy()


if __name__ == "__main__":
    unittest.main()
