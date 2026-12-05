# -*- coding: utf-8 -*-
"""
tests.test_monitoring_end_to_end_gating: Phase 3 end-to-end Live Monitoring gating,
dual-surface hide/reflow, thermal pill/Trace-2 suppression, AI pill slot restoration,
and zero-polling / zero-inhibition verification suites.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import ExitStack
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from core.config import SettingsConfig
from core.monitoring_registry import (
    DEFAULT_MONITORING_FEATURES, MONITORING_KEYS, THERMAL_CONSUMER_KEYS,
)
from core.telemetry_collector import TelemetryCollector, evaluate_hardware_block
from gui.app_event_bridge import apply_save_settings
from gui.components.health_summary import format_health_tooltip
from gui.components.status_formatter import resolve_eligibility_banner
from gui.components.telemetry_thermal_specs import THERMAL_CARD_KEYS
from gui.unified_app import UnifiedSentinelApp

_VISIBLE_10 = ("cpu", "net", "ai", "audio", "tree", "inactivity", "ram", "disk", "igpu", "uptime")
_FULL = {
    "state": "AI_EVALUATION", "target_mode": "SIMULATION", "cpu_percent": 18.5, "cpu_threshold": 15.0,
    "cpu_temp_c": 62.0, "net_rx_kbps": 8.0, "net_tx_kbps": 4.0, "net_total_kb": 12.0, "net_threshold": 50.0,
    "subagent_count": 2, "active_sessions_count": 1, "ai_state": "WORKING",
    "audio_inhibit_enabled": True, "audio_active": True, "is_tree_busy": True, "worker_count": 2, "memory_mb": 512,
    "idle_sec": 30, "inactivity_threshold_sec": 60, "ram_percent": 82.0, "ram_used_gb": 13.1, "ram_total_gb": 16.0,
    "disk_percent": 94.0, "disk_used_gb": 470.0, "disk_total_gb": 500.0, "disk_temp_c": 41.0,
    "gpu_percent": 65.0, "gpu_temp_c": 70.0, "igpu_percent": 42.0, "igpu_temp_c": 57.0,
    "battery_percent": 75.0, "battery_plugged": True, "battery_temp_c": 34.0, "mobo_temp_c": 44.6, "uptime_sec": 3720,
}


def _enter_patches(stack: ExitStack, mock_sys: bool = True) -> dict:
    """Apply hermetic patches preventing OS, tray, startup, or live-daemon mutations."""
    net = SimpleNamespace(bytes_recv=1024, bytes_sent=512)
    tree = {"active_pids": [101], "worker_count": 1, "memory_mb": 128, "is_tree_busy": True}
    targets = {
        "tray": ("gui.unified_app.create_system_tray_icon", None),
        "save_cfg": ("gui.app_event_bridge.save_settings_config", True),
        "sync_win": ("gui.app_event_bridge.sync_windows_startup", None),
        "startup_ro": ("gui.components.settings_view.is_startup_enabled", False),
        "audio": ("core.audio.is_audio_stream_active", True),
        "tree": ("core.process_tree.get_process_tree_telemetry", tree),
        "tree_busy": ("core.process_tree.is_process_tree_busy", True),
        "cpu": ("core.telemetry_collector.psutil.cpu_percent", 22.0),
        "net": ("core.telemetry_collector.psutil.net_io_counters", net),
        "tick": ("core.input_hook.get_last_input_tick", 1000),
        "idle_u": ("core.input_hook.get_user_idle_seconds", 0.0),
        "idle_g": ("core.input_hook.get_idle_seconds", 0.0),
        "is_idle": ("core.input_hook.is_user_idle", True),
        "store": ("core.coordinator.get_runtime_history_store", None),
    }
    mocks = {k: stack.enter_context(patch(t, return_value=v)) for k, (t, v) in targets.items()}
    mocks["sentinel"] = stack.enter_context(patch("core.coordinator.TranscriptSentinel"))
    mocks["sentinel"].return_value.evaluate_all.return_value = {
        "all_completed": False, "active_count": 2, "subagent_count": 1, "waiting_count": 0, "sessions": [],
    }
    if mock_sys:
        sys_m = {
            "ram_percent": 40.0, "ram_used_gb": 6.4, "ram_total_gb": 16.0, "disk_percent": 50.0, "disk_used_gb": 250.0,
            "disk_total_gb": 500.0, "gpu_percent": None, "gpu_temp_c": None, "igpu_percent": None, "igpu_temp_c": None,
            "cpu_temp_c": None, "disk_temp_c": None, "battery_temp_c": None, "mobo_temp_c": None,
            "battery_percent": None, "battery_plugged": None, "uptime_sec": 300,
        }
        mocks["sys"] = stack.enter_context(patch("core.telemetry_collector.collect_system_metrics", return_value=sys_m))
        return mocks
    _enter_sys_probe_spies(stack, mocks)
    return mocks


def _enter_sys_probe_spies(stack: ExitStack, mocks: dict) -> None:
    """Attach hermetic spies for real collect_system_metrics and ThermalProbe paths."""
    vm = SimpleNamespace(percent=55.0, used=8 * 1024 ** 3, total=16 * 1024 ** 3)
    du = SimpleNamespace(percent=40.0, used=100 * 1024 ** 3, total=250 * 1024 ** 3)
    bat = SimpleNamespace(percent=82.0, power_plugged=True)
    therm_vals = {f"{k}_temp_c": 45.0 + i for i, k in enumerate(THERMAL_CONSUMER_KEYS)}
    for k, t, v in (
        ("vm", "core.system_metrics.psutil.virtual_memory", vm),
        ("du", "core.system_metrics.psutil.disk_usage", du),
        ("gpu", "core.system_metrics.GpuProbe.probe", {"gpu_percent": 33.0, "gpu_temp_c": 58.0}),
        ("igpu", "core.system_metrics.IGpuProbe.probe", {"igpu_percent": 22.0, "igpu_temp_c": 51.0}),
        ("bat", "core.system_metrics.psutil.sensors_battery", bat),
        ("boot", "core.system_metrics.psutil.boot_time", 1000.0),
        ("therm", "core.thermal_sensors.ThermalProbe.probe", therm_vals),
    ):
        mocks[k] = stack.enter_context(patch(t, return_value=v))
    from core.thermal_sensors import collect_thermal_metrics
    mocks["therm_fn"] = stack.enter_context(patch("core.system_metrics.collect_thermal_metrics", wraps=collect_thermal_metrics))


def _make_app(w: int = 780, h: int = 520) -> UnifiedSentinelApp:
    """Create a withdrawn offscreen UnifiedSentinelApp settled at w x h."""
    app = UnifiedSentinelApp(
        config=SettingsConfig(
            execution_mode="Simulation",
            startup_hud_style="compact",
            monitoring_features={k: True for k in MONITORING_KEYS},
        ),
        dry_run=True,
        auto_start=False,
    )
    app.withdraw()
    app.attributes("-alpha", 0.0)
    app.geometry(f"{w}x{h}+-2500+-2500")
    app.update_idletasks()
    app.update()
    return app


def _save_via_settings(app: UnifiedSentinelApp, changes: dict) -> SettingsConfig:
    """Apply monitoring toggle changes through SettingsView -> get_config() -> apply_save_settings."""
    for key, val in changes.items():
        app.settings_view.var_monitoring[key].set(bool(val))
    cfg = app.settings_view.get_config()
    apply_save_settings(app, cfg)
    app.update_idletasks()
    app.update()
    return cfg


def _assert_tv_layout(case: unittest.TestCase, tv, visible_keys: tuple, mode: str) -> None:
    """Assert visible TelemetryView cards render in mode with zero overflow and zero overlap."""
    cw, cont_w = tv.telemetry_canvas.winfo_width(), tv.cards_container.winfo_width()
    case.assertGreater(cw, 0)
    cards = [tv.telemetry_cards[k][0] for k in visible_keys]
    for card in cards:
        case.assertEqual(card.winfo_manager(), mode)
        case.assertGreater(card.winfo_width(), 0)
        case.assertGreater(card.winfo_height(), 0)
        case.assertLessEqual(card.winfo_reqwidth(), cw)
        case.assertLessEqual(card.winfo_x() + card.winfo_width(), cont_w)
    if mode != "grid":
        return
    for r in range(len(cards) // 2):
        l_c, r_c = cards[2 * r], cards[2 * r + 1]
        case.assertLessEqual(l_c.winfo_x() + l_c.winfo_width(), r_c.winfo_x())
        if 2 * r + 2 < len(cards):
            nxt = cards[2 * r + 2]
            case.assertLessEqual(max(l_c.winfo_y() + l_c.winfo_height(), r_c.winfo_y() + r_c.winfo_height()), nxt.winfo_y())


class TestDualSurfaceHideAndReflow(unittest.TestCase):
    """Battery 1: Live Save -> dual-surface hide, odd-tail/compact reflow, tooltip, and empty state."""

    def test_live_save_hides_dual_surfaces_and_reflows_780_and_720(self) -> None:
        with ExitStack() as stack:
            _enter_patches(stack)
            app = _make_app(780, 520); stack.callback(app.destroy)
            dv, tv = app.dashboard_view, app.telemetry_view
            self.assertTrue(all(f.winfo_manager() == "pack" for f in dv._health_frames.values()))
            self.assertTrue(all(c.winfo_manager() == "grid" for c, *_ in tv.telemetry_cards.values()))
            self.assertEqual(tv.lbl_header.cget("text"), "📊 Real-Time Telemetry Deck (13 Metrics)")
            self.assertEqual(int(tv.card_uptime.grid_info()["columnspan"]), 2)

            app.switch_tab("telemetry"); app.update_idletasks(); app.update()
            _save_via_settings(app, {"gpu": False, "battery": False, "mobo": False})
            self.assertEqual((dv._health_frames["gpu"].winfo_manager(), dv._health_frames["battery"].winfo_manager()), ("", ""))
            self.assertEqual((tv.card_gpu.winfo_manager(), tv.card_battery.winfo_manager(), tv.card_mobo.winfo_manager()), ("", "", ""))
            self.assertEqual(tv.lbl_header.cget("text"), "📊 Real-Time Telemetry Deck (10/13 Active)")

            u_info = tv.card_uptime.grid_info()
            self.assertEqual((int(u_info["row"]), int(u_info["column"]), int(u_info["columnspan"])), (4, 1, 1))
            _assert_tv_layout(self, tv, _VISIBLE_10, "grid")
            tv.set_compact_view(); app.update_idletasks(); app.update()
            _assert_tv_layout(self, tv, _VISIBLE_10, "pack")

            app.geometry("720x500+-2500+-2500"); app.update_idletasks(); app.update()
            _assert_tv_layout(self, tv, _VISIBLE_10, "pack")
            tv.set_studio_view(True); app.update_idletasks(); app.update()
            _assert_tv_layout(self, tv, _VISIBLE_10, "grid")
            self.assertEqual(int(tv.card_uptime.grid_info()["columnspan"]), 1)

    def test_empty_state_labels_and_filtered_tooltip(self) -> None:
        with ExitStack() as stack:
            _enter_patches(stack)
            app = _make_app(780, 520); stack.callback(app.destroy)
            dv, tv = app.dashboard_view, app.telemetry_view
            app._handle_telemetry_data_event(_FULL)
            _save_via_settings(app, {"ram": False, "gpu": False})
            tip = dv._format_tooltip_details()
            self.assertNotIn("RAM:", tip)
            self.assertIn("CPU:", tip)
            self.assertNotIn("CPU:", format_health_tooltip({**_FULL, "monitoring_features": {**DEFAULT_MONITORING_FEATURES, "cpu": False, "ram": False}}))

            all_off = {k: False for k in MONITORING_KEYS}
            dv.apply_monitoring_visibility(all_off); tv.apply_monitoring_visibility(all_off)
            self.assertEqual(dv._health_frames["inactivity"].winfo_manager(), "pack")
            self.assertEqual(tv.lbl_header.cget("text"), "📊 Real-Time Telemetry Deck (1/13 Active)")

            with patch("gui.components.dashboard_view.resolve_view_enabled_map", return_value=all_off), \
                 patch("gui.components.telemetry_view.resolve_view_enabled_map", return_value=all_off):
                dv.apply_monitoring_visibility({}); tv.apply_monitoring_visibility({})
                self.assertEqual(dv.lbl_empty_health.winfo_manager(), "pack")
                self.assertEqual(tv.lbl_empty_monitors.winfo_manager(), "pack")
                self.assertEqual(tv.lbl_header.cget("text"), "📊 Real-Time Telemetry Deck (0/13 Active)")


class TestThermalsToggleAndTraceSuppression(unittest.TestCase):
    """Battery 2: Dedicated thermals toggle, temp pill & Trace-2 suppression, and restore."""

    def test_thermals_off_suppresses_probe_pills_trace2_and_restores(self) -> None:
        with ExitStack() as stack:
            mocks = _enter_patches(stack, mock_sys=False)
            app = _make_app(780, 520); stack.callback(app.destroy)
            app.switch_tab("telemetry"); tv = app.telemetry_view
            app._handle_telemetry_data_event(_FULL); app.update_idletasks()
            mocks["therm_fn"].reset_mock(); mocks["therm"].reset_mock()

            cfg = _save_via_settings(app, {"thermals": False})
            TelemetryCollector().sample(cfg)
            mocks["therm_fn"].assert_not_called(); mocks["therm"].assert_not_called()
            self.assertEqual((tv.lbl_mobo_metrics.cget("text"), tv.pill_mobo.cget("text").strip()), ("Thermal Sensors Off", "OFF"))
            for k in THERMAL_CARD_KEYS:
                self.assertEqual(tv.telemetry_temp_pills[k].winfo_manager(), "")
                self.assertFalse(tv.telemetry_sparklines[k].is_dual)

            app._handle_telemetry_data_event({**_FULL, "monitoring_features": cfg.monitoring_features})
            for k in THERMAL_CARD_KEYS:
                self.assertEqual(tv.telemetry_temp_pills[k].winfo_manager(), "")
                self.assertFalse(tv.telemetry_sparklines[k].is_dual)
            self.assertTrue(tv.spark_net.is_dual)

            _save_via_settings(app, {"thermals": True})
            for k in THERMAL_CARD_KEYS:
                tp, pill = tv.telemetry_temp_pills[k], tv.telemetry_cards[k][2]
                slaves = tp.master.pack_slaves()
                self.assertEqual(tp.winfo_manager(), "pack")
                self.assertEqual(slaves.index(tp), slaves.index(pill) + 1)
            app._handle_telemetry_data_event(_FULL)
            self.assertTrue(all(tv.telemetry_sparklines[k].is_dual for k in THERMAL_CARD_KEYS))

    def test_thermals_on_with_all_consumers_off_skips_probe(self) -> None:
        with ExitStack() as stack:
            mocks = _enter_patches(stack, mock_sys=False)
            feats = {**DEFAULT_MONITORING_FEATURES, "thermals": True, "cpu": False, "disk": False, "gpu": False, "igpu": False, "battery": False, "mobo": False}
            collector = TelemetryCollector()
            mocks["therm_fn"].reset_mock(); mocks["therm"].reset_mock()
            snap = collector.sample(SettingsConfig(monitoring_features=feats))
            mocks["therm_fn"].assert_not_called()
            mocks["therm"].assert_not_called()
            self.assertTrue(all(snap[f"{k}_temp_c"] is None for k in THERMAL_CONSUMER_KEYS))


class TestAiPillSlotRestoration(unittest.TestCase):
    """Battery 3: TitleBar & Mini HUD AI pill hide and exact slot restoration."""

    def test_ai_toggle_hides_and_restores_exact_pill_slots(self) -> None:
        with ExitStack() as stack:
            mocks = _enter_patches(stack)
            app = _make_app(780, 520); stack.callback(app.destroy)
            app._toggle_mini_hud(); app.update_idletasks(); app.update()
            tb, mh = app.title_bar, app.mini_hud
            self.assertLess(tb.pill_ai.master.pack_slaves().index(tb.pill_ai), tb.pill_ai.master.pack_slaves().index(tb.pill_sentinel))
            self.assertLess(mh.badges_box.pack_slaves().index(mh.badge_ai), mh.badges_box.pack_slaves().index(mh.badge_sentinel))

            _save_via_settings(app, {"ai": False})
            app.coordinator.step_ai_evaluation()
            mocks["sentinel"].assert_not_called()
            self.assertEqual((app.dashboard_view._health_frames["ai"].winfo_manager(), app.telemetry_view.card_ai.winfo_manager()), ("", ""))
            self.assertEqual((tb.pill_ai.winfo_manager(), tb.pill_sentinel.winfo_manager()), ("", "pack"))
            self.assertEqual((mh.badge_ai.winfo_manager(), mh.badge_sentinel.winfo_manager()), ("", "pack"))

            app._toggle_mini_hud(); app.withdraw(); app._toggle_mini_hud(); app.update_idletasks()
            mh2 = app.mini_hud
            self.assertEqual((mh2.badge_ai.winfo_manager(), mh2.badge_sentinel.winfo_manager()), ("", "pack"))

            _save_via_settings(app, {"ai": True})
            tb_slaves, mh_slaves = tb.pill_ai.master.pack_slaves(), mh2.badges_box.pack_slaves()
            self.assertEqual((tb.pill_ai.winfo_manager(), mh2.badge_ai.winfo_manager()), ("pack", "pack"))
            self.assertLess(tb_slaves.index(tb.pill_ai), tb_slaves.index(tb.pill_sentinel))
            self.assertLess(mh_slaves.index(mh2.badge_ai), mh_slaves.index(mh2.badge_sentinel))


class TestZeroPollingAndZeroInhibition(unittest.TestCase):
    """Battery 4: Disabled inhibitors hide audio, skip backend polling, and never inhibit shutdown."""

    def test_disabled_monitors_zero_backend_polling_and_zero_inhibition(self) -> None:
        with ExitStack() as stack:
            mocks = _enter_patches(stack)
            app = _make_app(780, 520); stack.callback(app.destroy)
            collector = TelemetryCollector()
            cfg = _save_via_settings(app, {"audio": False, "cpu": False, "net": False, "tree": False, "ai": False})
            self.assertEqual((app.dashboard_view._health_frames["audio"].winfo_manager(), app.telemetry_view.card_audio.winfo_manager()), ("", ""))

            for name in ("audio", "tree", "tree_busy", "sentinel", "cpu", "net"):
                mocks[name].reset_mock()
            collector.sample(cfg)
            for name in ("audio", "tree", "cpu", "net"):
                mocks[name].assert_not_called()
            app.coordinator.step_ai_evaluation()
            mocks["sentinel"].assert_not_called(); mocks["tree_busy"].assert_not_called()

            hot = {
                "cpu_percent": 99.0, "net_total_kb": 9500.0, "audio_active": True, "is_tree_busy": True,
                "worker_count": 4, "subagent_count": 3, "ai_state": "WORKING", "state": "IDLE_MONITORING",
                "idle_sec": 60, "inactivity_threshold_sec": 60, "monitoring_features": cfg.monitoring_features,
            }
            self.assertIsNone(evaluate_hardware_block(hot, cfg))
            app.coordinator._last_hw_telemetry = hot
            self.assertIsNone(app.coordinator._evaluate_system_blockers({"active_count": 3, "sessions": [{"status": "WAITING_USER"}]}))
            self.assertTrue(resolve_eligibility_banner(hot, False, False, False, "WORKING")[0].startswith("✔ System Eligible"))


if __name__ == "__main__":
    unittest.main()
