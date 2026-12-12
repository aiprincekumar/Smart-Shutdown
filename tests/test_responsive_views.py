# -*- coding: utf-8 -*-
"""Black-box acceptance tests for Wave 2 Lane B: offscreen Responsive Hybrid views and TitleBar."""

import ast
from contextlib import ExitStack
import pathlib
import tkinter as tk
import tkinter.font as tkfont
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from core.config import SettingsConfig
from core.monitoring_registry import MONITORING_KEYS
import gui.components.monitoring_visibility as mon_vis
from gui.components.settings_view import SettingsView
from gui.unified_app import UnifiedSentinelApp

_ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent


def _enter_isolation_patches(stack: ExitStack) -> None:
    net = SimpleNamespace(bytes_recv=0, bytes_sent=0)
    sys_m = {
        "ram_percent": 40.0, "ram_used_gb": 6.4, "ram_total_gb": 16.0, "disk_percent": 50.0,
        "disk_used_gb": 250.0, "disk_total_gb": 500.0, "gpu_percent": None, "gpu_temp_c": None,
        "igpu_percent": None, "igpu_temp_c": None, "cpu_temp_c": None, "disk_temp_c": None,
        "battery_temp_c": None, "mobo_temp_c": None, "battery_percent": None, "battery_plugged": None,
        "uptime_sec": 300,
    }
    tree = {"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}
    for tgt, val in (
        ("gui.app_event_bridge.save_settings_config", True),
        ("gui.app_event_bridge.sync_windows_startup", None),
        ("gui.components.settings_view.is_startup_enabled", False),
        ("core.audio.is_audio_stream_active", False),
        ("core.process_tree.get_process_tree_telemetry", tree),
        ("core.process_tree.is_process_tree_busy", False),
        ("psutil.cpu_percent", 2.0),
        ("psutil.net_io_counters", net),
        ("core.telemetry_collector.collect_system_metrics", sys_m),
        ("core.input_hook.get_last_input_tick", 1000),
        ("core.input_hook.get_user_idle_seconds", 0.0),
        ("core.input_hook.get_idle_seconds", 0.0),
    ):
        stack.enter_context(patch(tgt, return_value=val))
    stack.enter_context(patch("gui.unified_app.create_system_tray_icon", side_effect=lambda *a, **k: None))


def _make_app(w: int = 780, h: int = 520) -> UnifiedSentinelApp:
    cfg = SettingsConfig(monitoring_features={k: True for k in MONITORING_KEYS})
    app = UnifiedSentinelApp(config=cfg, dry_run=True, auto_start=False)
    app.attributes("-alpha", 0.0)
    _resize_and_flush(app, w, h)
    return app


def _resize_and_flush(app: UnifiedSentinelApp, w: int, h: int) -> None:
    app.geometry(f"{w}x{h}+-2500+-2500")
    app.update_idletasks()
    app.update()
    app.flush_responsive_layout()
    app.update_idletasks()
    app.update()


def _assert_no_horizontal_overlap(case: unittest.TestCase, left_w: tk.Widget, right_w: tk.Widget) -> None:
    case.assertLessEqual(left_w.winfo_rootx() + left_w.winfo_width(), right_w.winfo_rootx() + 2)


class TestResponsiveViewsMatrix(unittest.TestCase):
    """Verify TitleBar, Dashboard, Telemetry, Settings, History, and Logs across 600px..1440px."""

    def test_titlebar_and_all_tabs_geometry_matrix_zero_clipping(self) -> None:
        with ExitStack() as stack:
            _enter_isolation_patches(stack)
            app = _make_app(780, 520)
            try:
                tb = app.title_bar
                for w, h in ((600, 480), (720, 500), (780, 520), (1280, 800), (1440, 900)):
                    _resize_and_flush(app, w, h)
                    self.assertGreater(tb.winfo_width(), 0)
                    self.assertGreater(tb.winfo_height(), 0)
                    self.assertEqual(
                        tuple(tb.right_cluster.pack_slaves()),
                        (tb.btn_hud, tb.btn_min, tb.btn_max, tb.btn_close),
                    )
                    for btn in tb.right_cluster.pack_slaves():
                        self.assertGreater(btn.winfo_width(), 0)
                        self.assertGreater(btn.winfo_height(), 0)
                    self.assertLessEqual(
                        tb.right_cluster.winfo_rootx() + tb.right_cluster.winfo_width(),
                        app.winfo_rootx() + app.winfo_width() + 2,
                    )
                    _assert_no_horizontal_overlap(self, tb.left_cluster, tb.right_cluster)
                    if w >= 660:
                        self.assertEqual(tb.lbl_branding.cget("text"), "🛡️ Smart Shutdown")
                for w, h in ((600, 480), (1280, 800)):
                    _resize_and_flush(app, w, h)
                    for tab in ("dashboard", "telemetry", "logs", "history", "settings"):
                        app.switch_tab(tab)
                        app.update_idletasks()
                        app.update()
                        view = getattr(app, f"{tab}_view")
                        self.assertGreater(view.winfo_width(), 0)
                        self.assertGreater(view.winfo_height(), 0)
            finally:
                app._shutdown_and_exit()

    def test_dashboard_view_compact_studio_wide_and_visibility_reflow(self) -> None:
        with ExitStack() as stack:
            _enter_isolation_patches(stack)
            app = _make_app(600, 480)
            try:
                dv = app.dashboard_view
                self.assertFalse(dv.is_studio_view)
                self.assertEqual(dv.left_col.winfo_manager(), "pack")
                self.assertEqual(dv.btn_pause._curr_h, 36)
                self.assertLessEqual(dv.gauge_card.canvas.winfo_width(), 224)

                for w, h in ((720, 500), (780, 520)):
                    _resize_and_flush(app, w, h)
                    self.assertTrue(dv.is_studio_view)
                    self.assertEqual(dv.left_col.winfo_manager(), "grid")
                    self.assertEqual(dv.gauge_card.canvas.winfo_width(), 268)
                    self.assertEqual(dv.gauge_card.canvas.winfo_height(), 268)
                    self.assertEqual(dv.btn_pause._curr_h, 40)
                    frames = [w for w in dv.health_card.winfo_children() if isinstance(w, tk.Frame)]
                    self.assertEqual(len(frames), 12)
                    self.assertTrue(all(f.winfo_manager() == "pack" for f in frames))

                for w, h in ((1280, 800), (1440, 900)):
                    _resize_and_flush(app, w, h)
                    self.assertTrue(dv.is_studio_view)
                    self.assertGreaterEqual(dv.gauge_card.canvas.winfo_width(), 300)
                    self.assertEqual(dv.btn_pause._curr_h, 44)
                    frames = [f for f in dv.health_card.winfo_children() if isinstance(f, tk.Frame)]
                    self.assertEqual(len(frames), 12)
                    self.assertTrue(all(f.winfo_manager() == "grid" for f in frames))
                    self.assertEqual({f.grid_info()["column"] for f in frames}, {0, 1})
                    _assert_no_horizontal_overlap(self, frames[0], frames[1])

                dv.apply_monitoring_visibility({"cpu": True, "net": True, "ai": True, "ram": True})
                app.update_idletasks()
                visible = [f for f in dv._health_frames.values() if f.winfo_manager() == "grid"]
                self.assertGreaterEqual(len(visible), 4)
            finally:
                app._shutdown_and_exit()

    def test_telemetry_view_compact_studio_3col_wide_and_sparkline_scaling(self) -> None:
        src = (_ROOT_DIR / "gui/components/monitoring_visibility.py").read_bytes().decode("utf-8-sig")
        for node in ast.walk(ast.parse(src)):
            self.assertFalse(isinstance(node, ast.Import) and any("tkinter" in a.name for a in node.names))
        plan3 = mon_vis.compute_telemetry_grid_plan([f"k{i}" for i in range(13)], True, cols=3)
        self.assertEqual(len(plan3), 13)
        self.assertEqual(plan3[-1][2:], (0, 3))

        with ExitStack() as stack:
            _enter_isolation_patches(stack)
            app = _make_app(600, 480)
            try:
                app.switch_tab("telemetry")
                tv = app.telemetry_view
                _resize_and_flush(app, 600, 480)
                self.assertFalse(tv.is_studio_view)
                self.assertEqual(tv.spark_cpu.canvas_height, 26)
                self.assertTrue(all(c.winfo_manager() == "pack" for c, _, _ in tv.telemetry_cards.values()))

                _resize_and_flush(app, 720, 500)
                self.assertTrue(tv.is_studio_view)
                self.assertEqual(tv.spark_cpu.canvas_height, 30)
                self.assertEqual(tv.card_uptime.grid_info()["columnspan"], 2)

                _resize_and_flush(app, 1280, 800)
                self.assertTrue(tv.is_studio_view)
                self.assertEqual(tv.spark_cpu.canvas_height, 40)
                cards = [c for c, _, _ in tv.telemetry_cards.values()]
                self.assertEqual({c.grid_info()["column"] for c in cards}, {0, 1, 2})
                self.assertEqual(tv.card_uptime.grid_info()["columnspan"], 3)
                _assert_no_horizontal_overlap(self, cards[0], cards[1])
                _assert_no_horizontal_overlap(self, cards[1], cards[2])
            finally:
                app._shutdown_and_exit()

    def test_settings_view_responsive_grids_subtabs_and_wide_host(self) -> None:
        self.assertEqual(len(SettingsView.SUBTABS), 8)
        sv_src = (_ROOT_DIR / "gui/components/settings_view.py").read_bytes().decode("utf-8-sig")
        self.assertNotIn("bind_all", sv_src)

        with ExitStack() as stack:
            _enter_isolation_patches(stack)
            app = _make_app(600, 480)
            try:
                app.switch_tab("settings")
                sv = app.settings_view
                _resize_and_flush(app, 600, 480)
                for btn in sv._subtab_buttons.values():
                    self.assertGreater(btn.winfo_width(), 0)
                    self.assertGreater(btn.winfo_height(), 0)
                    self.assertLessEqual(btn.winfo_rootx() + btn.winfo_width(), app.winfo_rootx() + app.winfo_width() + 2)

                _resize_and_flush(app, 780, 520)
                sv.set_subtab("limits")
                app.update_idletasks()
                limits_cards = [c for c, tab, _ in sv._cards if tab == "limits"]
                self.assertTrue(all(c.winfo_manager() == "pack" for c in limits_cards))

                sv.set_subtab("application")
                app.update_idletasks()
                _, _, _, grid_780, _ = sv._app_category_sections[0]
                self.assertEqual({w.grid_info()["column"] for w in grid_780.winfo_children()}, {0, 1})

                _resize_and_flush(app, 1280, 800)
                for subtab, attr in (("application", "_app_category_sections"), ("monitoring", "_monitoring_sections"), ("features", "_features_sections")):
                    sv.set_subtab(subtab)
                    app.update_idletasks()
                    sec = next(s for s in getattr(sv, attr) if len(s[-1]) >= 3)
                    grid_frame = sec[3] if attr == "_app_category_sections" else sec[2]
                    cols = {w.grid_info()["column"] for w in grid_frame.winfo_children() if w.winfo_manager() == "grid"}
                    self.assertEqual(cols, {0, 1, 2})

                sv.set_subtab("general")
                app.update_idletasks()
                gen_cards = [c for c, tab, _ in sv._cards if tab == "general"]
                self.assertTrue(all(c.winfo_manager() == "grid" for c in gen_cards))
                self.assertEqual({c.grid_info()["column"] for c in gen_cards}, {0, 1})

                _resize_and_flush(app, 780, 520)
                self.assertTrue(all(c.winfo_manager() == "pack" for c in gen_cards))
            finally:
                app._shutdown_and_exit()

    def test_history_view_and_logs_view_responsive_layouts(self) -> None:
        with ExitStack() as stack:
            _enter_isolation_patches(stack)
            app = _make_app(720, 500)
            try:
                app.switch_tab("history")
                hv = app.history_view
                for idx in range(4):
                    hv.add_event("user_pause", f"Pause #{idx}", reason="Responsive layout verification")
                _resize_and_flush(app, 720, 500)
                self.assertLessEqual(hv.toolbar.winfo_reqwidth(), 695)
                cards_720 = [w for w in hv.cards_frame.winfo_children() if isinstance(w, tk.Frame)]
                self.assertTrue(all(c.winfo_manager() == "pack" for c in cards_720))

                _resize_and_flush(app, 1280, 800)
                cards_wide = [w for w in hv.cards_frame.winfo_children() if isinstance(w, tk.Frame)]
                self.assertTrue(all(c.winfo_manager() == "grid" for c in cards_wide))
                self.assertEqual({c.grid_info()["column"] for c in cards_wide}, {0, 1})
                hv.load_events([])
                app.update_idletasks()
                empty_lbl = next(w for w in hv.cards_frame.winfo_children() if isinstance(w, tk.Label))
                self.assertEqual(empty_lbl.grid_info()["columnspan"], 2)

                app.switch_tab("logs")
                lv = app.logs_view
                lv.append_log("Responsive font scale verification", "info")
                self.assertTrue(str(lv.text_area.cget("font")).startswith("ssd_font_console_"))
                sizes = []
                for w, h in ((600, 480), (780, 520), (1280, 800)):
                    _resize_and_flush(app, w, h)
                    sizes.append(abs(int(tkfont.Font(root=app, font=lv.text_area.cget("font")).cget("size"))))
                    self.assertGreater(lv.toolbar.winfo_height(), 0)
                    self.assertGreater(lv.action_bar.winfo_height(), 0)
                self.assertTrue(sizes[0] <= sizes[1] <= sizes[2] and sizes[0] < sizes[2])
            finally:
                app._shutdown_and_exit()


if __name__ == "__main__":
    unittest.main()
