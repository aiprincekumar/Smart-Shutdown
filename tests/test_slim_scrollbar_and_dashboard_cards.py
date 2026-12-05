# -*- coding: utf-8 -*-
"""
tests.test_slim_scrollbar_and_dashboard_cards: Unit and offscreen Tk integration
tests for SlimCanvasScrollbar, MouseWheel scrolling, and 11-card DashboardView updates.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import ExitStack
import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from core.config import SettingsConfig
from core.monitoring_registry import MONITORING_KEYS
from gui.components.slim_scrollbar import SlimCanvasScrollbar
from gui.theme import ACCENT_CYAN, STATUS_AMBER, STATUS_CRIMSON, STATUS_EMERALD, STATUS_SLATE
from gui.unified_app import UnifiedSentinelApp


def _enter_isolation_patches(stack: ExitStack) -> None:
    """Apply strict hermetic isolation patches before constructing UnifiedSentinelApp."""
    net_obj = SimpleNamespace(bytes_recv=0, bytes_sent=0)
    sys_metrics = {
        "ram_percent": 40.0, "ram_used_gb": 6.4, "ram_total_gb": 16.0,
        "disk_percent": 50.0, "disk_used_gb": 250.0, "disk_total_gb": 500.0,
        "gpu_percent": None, "gpu_temp_c": None, "igpu_percent": None, "igpu_temp_c": None,
        "battery_percent": None, "battery_plugged": None, "uptime_sec": 300,
    }
    for cm in (
        patch("gui.unified_app.create_system_tray_icon", side_effect=lambda *a, **k: None),
        patch("gui.app_event_bridge.save_settings_config", return_value=True),
        patch("gui.app_event_bridge.sync_windows_startup", return_value=None),
        patch("gui.components.settings_view.is_startup_enabled", return_value=False),
        patch("core.audio.is_audio_stream_active", return_value=False),
        patch(
            "core.process_tree.get_process_tree_telemetry",
            return_value={"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False},
        ),
        patch("core.process_tree.is_process_tree_busy", return_value=False),
        patch("psutil.cpu_percent", return_value=2.0),
        patch("psutil.net_io_counters", return_value=net_obj),
        patch("core.telemetry_collector.collect_system_metrics", return_value=sys_metrics),
        patch("core.input_hook.get_last_input_tick", return_value=1000),
        patch("core.input_hook.get_user_idle_seconds", return_value=0.0),
        patch("core.input_hook.get_idle_seconds", return_value=0.0),
    ):
        stack.enter_context(cm)


def _create_offscreen_app(width: int, height: int) -> UnifiedSentinelApp:
    """Instantiate offscreen UnifiedSentinelApp with alpha=0.0 and settled layout."""
    cfg = SettingsConfig(
        audio_inhibit_enabled=True,
        execution_mode="Simulation",
        monitoring_features={k: True for k in MONITORING_KEYS},
    )
    app = UnifiedSentinelApp(config=cfg, dry_run=True, auto_start=False)
    app.attributes("-alpha", 0.0)
    app.geometry(f"{width}x{height}+-2500+-2500")
    app.update_idletasks()
    app.update()
    return app


def _make_offscreen_root(geometry: str = "240x240+-2500+-2500") -> tk.Tk:
    """Create a hidden offscreen Tk root window for widget unit tests."""
    root = tk.Tk()
    root.attributes("-alpha", 0.0)
    root.geometry(geometry)
    root.update_idletasks()
    return root


class TestSlimCanvasScrollbar(unittest.TestCase):
    """Unit tests for SlimCanvasScrollbar geometry, auto-hide, hover, click, and drag."""

    def test_width_clamping_and_autohide_thumb(self) -> None:
        root = _make_offscreen_root()
        try:
            narrow = SlimCanvasScrollbar(root, width=2)
            default_sb = SlimCanvasScrollbar(root, width=5)
            wide = SlimCanvasScrollbar(root, width=10)
            self.assertEqual(int(narrow.cget("width")), 4)
            self.assertEqual(int(default_sb.cget("width")), 5)
            self.assertEqual(int(wide.cget("width")), 6)

            default_sb.pack(side="right", fill="y")
            root.update_idletasks()
            root.update()
            default_sb.set(0.0, 1.0)
            self.assertEqual(default_sb.find_withtag("thumb"), ())

            default_sb.set(0.0, 0.5)
            thumbs = default_sb.find_withtag("thumb")
            self.assertEqual(len(thumbs), 1)
            self.assertEqual(default_sb.itemcget(thumbs[0], "fill"), "#2A364B")
        finally:
            root.destroy()

    def test_hover_track_click_drag_and_release(self) -> None:
        root = _make_offscreen_root("120x200+-2500+-2500")
        calls = []
        try:
            sb = SlimCanvasScrollbar(root, command=lambda *a: calls.append(a), width=5)
            sb.pack(side="right", fill="y")
            root.update_idletasks()
            root.update()
            sb.set(0.0, 0.5)

            sb.event_generate("<Enter>")
            root.update_idletasks()
            self.assertEqual(sb.itemcget(sb.find_withtag("thumb")[0], "fill"), "#475B7A")

            sb.event_generate("<Leave>")
            root.update_idletasks()
            self.assertEqual(sb.itemcget(sb.find_withtag("thumb")[0], "fill"), "#2A364B")

            sb._on_press(SimpleNamespace(y=170))
            self.assertTrue(calls)
            self.assertEqual(calls[-1][0], "moveto")
            self.assertGreater(float(calls[-1][1]), 0.0)
            self.assertEqual(sb.itemcget(sb.find_withtag("thumb")[0], "fill"), ACCENT_CYAN)

            sb._on_drag(SimpleNamespace(y=130))
            self.assertGreaterEqual(len(calls), 2)
            self.assertEqual(calls[-1][0], "moveto")
            self.assertEqual(sb.itemcget(sb.find_withtag("thumb")[0], "fill"), ACCENT_CYAN)

            sb._on_release()
            self.assertFalse(sb._dragging)
            self.assertEqual(sb.itemcget(sb.find_withtag("thumb")[0], "fill"), "#2A364B")
        finally:
            root.destroy()


class TestDashboardLiveMetricsAndScrolling(unittest.TestCase):
    """Integration tests for 11-card updates, fallback states, MouseWheel, and view switching."""

    def test_end_to_end_11_card_updates_and_desktop_fallbacks(self) -> None:
        with ExitStack() as stack:
            _enter_isolation_patches(stack)
            app = _create_offscreen_app(780, 520)
            try:
                dv = app.dashboard_view
                app._handle_telemetry_data_event({
                    "state": "AI_EVALUATION", "cpu_percent": 18.5, "cpu_threshold": 15.0,
                    "net_total_kb": 12.0, "net_threshold": 50.0,
                    "subagent_count": 2, "ai_state": "WORKING",
                    "audio_inhibit_enabled": True, "audio_active": True,
                    "is_tree_busy": True, "worker_count": 2, "memory_mb": 512,
                    "idle_sec": 30, "inactivity_threshold_sec": 60,
                    "ram_percent": 82.0, "ram_used_gb": 13.1, "ram_total_gb": 16.0,
                    "disk_percent": 94.0, "disk_used_gb": 470.0, "disk_total_gb": 500.0,
                    "gpu_percent": 65.0, "gpu_temp_c": 70.0, "igpu_percent": 38.0, "igpu_temp_c": 55.0,
                    "battery_percent": 75.0, "battery_plugged": True, "uptime_sec": 3720,
                })
                self.assertEqual(dv.chip_cpu.cget("text"), "18.5% [Spike]")
                self.assertEqual(dv.chip_net.cget("text"), "12.0 KB/s [Idle]")
                self.assertEqual(dv.chip_ai.cget("text"), "Active AI Work (2 Active)")
                self.assertEqual(dv.chip_audio.cget("text"), "[ 🔊 Playing ]")
                self.assertEqual(dv.chip_tree.cget("text"), "Busy (2 workers / 512 MB)")
                self.assertEqual(dv.chip_inactivity.cget("text"), "30s [Threshold: 60s]")
                self.assertEqual((dv.chip_ram.cget("text"), dv.chip_ram.cget("fg")), ("13.1/16.0 GB (82%)", STATUS_AMBER))
                self.assertEqual((dv.chip_disk.cget("text"), dv.chip_disk.cget("fg")), ("470/500 GB (94%)", STATUS_CRIMSON))
                self.assertEqual((dv.chip_gpu.cget("text"), dv.chip_gpu.cget("fg")), ("65% · 70°C", STATUS_EMERALD))
                self.assertEqual((dv.chip_igpu.cget("text"), dv.chip_igpu.cget("fg")), ("38% · 55°C", STATUS_EMERALD))
                self.assertEqual((dv.chip_battery.cget("text"), dv.chip_battery.cget("fg")), ("75% (Charging)", STATUS_EMERALD))
                self.assertEqual((dv.chip_uptime.cget("text"), dv.chip_uptime.cget("fg")), ("1h 02m", STATUS_EMERALD))

                app._handle_telemetry_data_event({"igpu_percent": 38.0, "igpu_temp_c": None})
                self.assertEqual((dv.chip_igpu.cget("text"), dv.chip_igpu.cget("fg")), ("38%", STATUS_EMERALD))

                app._handle_telemetry_data_event({
                    "gpu_percent": None, "gpu_temp_c": None, "igpu_percent": None, "igpu_temp_c": None,
                    "battery_percent": None, "battery_plugged": None,
                })
                self.assertEqual((dv.chip_gpu.cget("text"), dv.chip_gpu.cget("fg")), ("Unavailable", STATUS_SLATE))
                self.assertEqual((dv.chip_igpu.cget("text"), dv.chip_igpu.cget("fg")), ("Unavailable", STATUS_SLATE))
                self.assertEqual((dv.chip_battery.cget("text"), dv.chip_battery.cget("fg")), ("AC (No Battery)", STATUS_SLATE))
            finally:
                app.destroy()

    def test_mousewheel_scroll_on_child_card_label_and_view_toggle(self) -> None:
        with ExitStack() as stack:
            _enter_isolation_patches(stack)
            app = _create_offscreen_app(720, 500)
            try:
                dv = app.dashboard_view
                first, last = dv.health_canvas.yview()
                self.assertEqual(first, 0.0)
                self.assertLess(last, 1.0)
                self.assertTrue(dv.health_scrollbar.find_withtag("thumb"))

                dv.chip_ram.event_generate("<MouseWheel>", delta=-120)
                app.update_idletasks()
                scrolled_first, _ = dv.health_canvas.yview()
                self.assertGreater(scrolled_first, 0.0)

                dv.chip_ram.event_generate("<MouseWheel>", delta=120)
                app.update_idletasks()
                self.assertEqual(dv.health_canvas.yview()[0], 0.0)

                dv.set_compact_view()
                app.update_idletasks()
                app.update()
                self.assertFalse(dv.is_studio_view)
                self.assertGreater(dv.health_canvas.winfo_height(), 0)
                self.assertEqual(len([w for w in dv.health_card.winfo_children() if isinstance(w, tk.Frame)]), 12)

                dv.set_studio_view(True)
                app.update_idletasks()
                app.update()
                self.assertTrue(dv.is_studio_view)
                self.assertLess(dv.health_canvas.yview()[1], 1.0)
            finally:
                app.destroy()


if __name__ == "__main__":
    unittest.main()
