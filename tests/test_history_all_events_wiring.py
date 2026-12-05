# -*- coding: utf-8 -*-
"""
tests.test_history_all_events_wiring: Phase 5 regression suite for coordinator,
closer, killer, DPMS, tray/HUD, settings, lock, smart_shutdown, and Scripts 06/07.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import ExitStack
import ctypes
import importlib.util
import logging
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from core import instance_lock
from core.app_closer import close_antigravity_cleanly, close_user_applications
from core.config import SettingsConfig
from core.coordinator import SentinelCoordinator
from core.history import HistoryStore
from core.killer import force_close_all_apps
from core.models import TargetMode
from core.monitor_power import toggle_monitor_power_off
from core.system_tray import _dispatch_toggle_monitor
from core.telemetry_collector import describe_hardware_block
from gui.app_event_bridge import apply_save_settings, dock_app_to_tray, toggle_mini_hud_visibility
from gui.components.settings_startup_grid import handle_startup_toggle
from gui.unified_app import UnifiedSentinelApp
import smart_shutdown

ROOT_DIR = Path(__file__).resolve().parent.parent


def _load_script(name: str):
    """Load a numbered script module from scripts/ cleanly by filename."""
    spec = importlib.util.spec_from_file_location(f"test_{name}", ROOT_DIR / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _clear_ss_log() -> None:
    """Close and clear SmartShutdown logger handlers after CLI/script runs."""
    log = logging.getLogger("SmartShutdown")
    for h in list(log.handlers):
        try:
            h.close()
        except Exception:
            pass
    log.handlers.clear()


def _enter_gui_patches(stack: ExitStack) -> dict:
    """Apply hermetic GUI patches isolating OS tray, startup, hardware, and settings disk I/O."""
    net = SimpleNamespace(bytes_recv=0, bytes_sent=0)
    sys_m = {"ram_percent": 30.0, "ram_used_gb": 4.0, "ram_total_gb": 16.0, "disk_percent": 40.0, "disk_used_gb": 100.0, "disk_total_gb": 250.0, "gpu_percent": None, "gpu_temp_c": None, "igpu_percent": None, "igpu_temp_c": None, "battery_percent": None, "battery_plugged": None, "uptime_sec": 120}
    tree = {"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}
    out = {}
    for k, tgt, val in (
        ("save_cfg", "gui.app_event_bridge.save_settings_config", True),
        ("sync_win", "gui.app_event_bridge.sync_windows_startup", None),
        ("startup_ro", "gui.components.settings_view.is_startup_enabled", False),
        ("audio", "core.audio.is_audio_stream_active", False),
        ("tree", "core.process_tree.get_process_tree_telemetry", tree),
        ("tree_busy", "core.process_tree.is_process_tree_busy", False),
        ("cpu", "psutil.cpu_percent", 2.0),
        ("net", "psutil.net_io_counters", net),
        ("sys_m", "core.telemetry_collector.collect_system_metrics", sys_m),
        ("tick", "core.input_hook.get_last_input_tick", 1000),
        ("idle_u", "core.input_hook.get_user_idle_seconds", 0.0),
        ("idle_g", "core.input_hook.get_idle_seconds", 0.0),
    ):
        out[k] = stack.enter_context(patch(tgt, return_value=val))
    stack.enter_context(patch("gui.unified_app.create_system_tray_icon", side_effect=lambda *a, **k: None))
    return out


class TestCoordinatorBlockersModeAndGrace(unittest.TestCase):
    """Verify AI_BUSY_TRANSCRIPT, hardware_busy, mode_changed, and pre_shutdown_grace."""

    def test_ai_busy_transcript_cooldown_and_hardware_busy_onset(self) -> None:
        clock = [1000.0]
        store = HistoryStore(db_path=None, blocker_cooldown_sec=300.0)
        cfg = SettingsConfig(execution_mode="Simulation", cpu_threshold_pct=15.0, network_threshold_kb=50.0, audio_inhibit_enabled=True)
        coord = SentinelCoordinator(config=cfg, dry_run=True, history_store=store)
        busy_eval = {"all_completed": False, "active_count": 1, "subagent_count": 2, "summary": "2 workers", "sessions": [{"conversation_id": "conv-1", "status": "BUSY"}]}
        clear_eval = {"all_completed": True, "active_count": 0, "subagent_count": 0, "summary": "Idle", "sessions": []}
        try:
            with ExitStack() as stack:
                stack.enter_context(patch("core.history.events.time.time", side_effect=lambda: clock[0]))
                stack.enter_context(patch("core.coordinator.process_tree.is_process_tree_busy", return_value=False))
                eval_mock = stack.enter_context(patch("core.coordinator.TranscriptSentinel.evaluate_all", return_value=busy_eval))
                self.assertEqual(coord.step_ai_evaluation()["status"], "AI_BUSY_TRANSCRIPT")
                clock[0] = 1100.0
                self.assertEqual(coord.step_ai_evaluation()["status"], "AI_BUSY_TRANSCRIPT")
                clock[0] = 1305.0
                self.assertEqual(coord.step_ai_evaluation()["status"], "AI_BUSY_TRANSCRIPT")

                eval_mock.return_value = clear_eval
                coord._last_hw_telemetry = {"cpu_percent": 42.5, "net_total_kb": 120.0, "audio_active": False}
                self.assertEqual(coord.step_ai_evaluation()["status"], "HW_BUSY_INHIBITED")

            self.assertEqual(describe_hardware_block({"cpu_percent": 30.0, "net_total_kb": 5.0}, cfg)["tripped_resource"], "cpu_busy")
            self.assertEqual(describe_hardware_block({"cpu_percent": 5.0, "net_total_kb": 80.0}, cfg)["tripped_resource"], "network_busy")
            both = describe_hardware_block({"cpu_percent": 42.5, "net_total_kb": 120.0}, cfg)
            self.assertEqual((both["tripped_resource"], both["metric_value"], both["threshold_value"]), ("cpu_and_network_busy", 42.5, 15.0))

            evs = store.get_events_by_category("blockers", newest_first=False)
            self.assertEqual([e["blocker_key"] for e in evs], ["ai_busy_transcript", "ai_busy_transcript", "hardware_busy"])
            self.assertEqual((evs[0]["tripped_resource"], evs[0]["metadata"]["active_session_ids"]), ("ai_transcript", ["conv-1"]))
            self.assertEqual((evs[2]["tripped_resource"], evs[2]["metric_value"], evs[2]["threshold_value"]), ("cpu_and_network_busy", 42.5, 15.0))
        finally:
            store.close()

    def test_mode_changed_and_pre_shutdown_grace_live_and_dry(self) -> None:
        store = HistoryStore(db_path=None)
        try:
            coord = SentinelCoordinator(config=SettingsConfig(execution_mode="Live"), dry_run=False, history_store=store)
            coord.set_target_mode(TargetMode.DEMO_30S)
            coord.set_target_mode(TargetMode.DEMO_30S)
            with patch.object(coord, "_close_apps_for_shutdown"):
                coord.closed_apps_list = [{"pid": 1}, {"pid": 2}]
                coord.remaining_countdown_seconds = 10
                coord._handle_grace_closing(30)
                coord.set_target_mode(TargetMode.SIMULATION)
                coord.closed_apps_list = [{"pid": 3}]
                coord.remaining_countdown_seconds = 5
                coord._handle_grace_closing(10)

            evs = store.get_events(newest_first=False)
            self.assertEqual([e["event_code"] for e in evs], ["mode_changed", "pre_shutdown_grace", "mode_changed", "pre_shutdown_grace"])
            self.assertEqual((evs[0]["prev_mode"], evs[0]["new_mode"]), ("LIVE", "DEMO (30s)"))
            self.assertEqual((evs[1]["category"], evs[1]["apps_closed_count"]), ("power", 2))
            self.assertEqual((evs[3]["category"], evs[3]["is_dry_run"], evs[3]["simulated_count"]), ("dry_run", True, 1))
        finally:
            store.close()


class TestCloserKillerAndDpmsWiring(unittest.TestCase):
    """Verify wm_close_dispatched, antigravity_terminated, force_close_apps_*, and DPMS."""

    def test_wm_close_and_antigravity_terminated_live_and_dry(self) -> None:
        store = HistoryStore(db_path=None)
        wins = [{"hwnd": 101, "pid": 5001, "title": "Notes", "process_name": "notepad.exe"}]
        fake_proc = SimpleNamespace(info={"pid": 9876, "name": "Antigravity.exe"}, terminate=lambda: None)
        try:
            with ExitStack() as stack:
                stack.enter_context(patch("core.app_closer.enumerate_user_windows", return_value=wins))
                stack.enter_context(patch("core.app_closer.should_close_process", return_value=True))
                stack.enter_context(patch("core.app_closer.get_safeguarded_pids", return_value={0, 4}))
                post_mock = stack.enter_context(patch.object(ctypes.windll.user32, "PostMessageW", return_value=1))
                stack.enter_context(patch("core.app_closer.psutil.process_iter", return_value=[fake_proc]))
                close_user_applications(dry_run=False, history_store=store, mode="LIVE")
                close_user_applications(dry_run=True, history_store=store, mode="SIMULATION")
                self.assertEqual(post_mock.call_count, 1)
                self.assertTrue(close_antigravity_cleanly(dry_run=False, force_test_allow=True, history_store=store, mode="LIVE"))
                self.assertTrue(close_antigravity_cleanly(dry_run=True, force_test_allow=True, history_store=store, mode="SIMULATION"))

            evs = store.get_events(newest_first=False)
            self.assertEqual([(e["event_code"], e["category"]) for e in evs], [("wm_close_dispatched", "power"), ("wm_close_dispatched", "dry_run"), ("antigravity_terminated", "power"), ("antigravity_terminated", "dry_run")])
            self.assertEqual(evs[2]["metadata"]["pids"], [9876])
        finally:
            store.close()

    def test_force_close_apps_and_dpms_ok_fail_and_tray(self) -> None:
        store = HistoryStore(db_path=None)
        csv_out = '"Image Name","PID","Session Name","Session#","Mem Usage","Status","User Name","CPU Time","Window Title"\n"notepad.exe","5555","Console","1","12,000 K","Running","U","0:00:01","Doc.txt"\n'
        try:
            with patch("core.killer.subprocess.check_output", return_value=csv_out), patch("core.killer.subprocess.run", return_value=SimpleNamespace(returncode=0, stderr="")):
                self.assertEqual(len(force_close_all_apps(dry_run=False, history_store=store, mode="LIVE")), 1)
                self.assertEqual(len(force_close_all_apps(dry_run=True, history_store=store, mode="SIMULATION")), 1)
            with patch("core.monitor_power.MONITOR_DPMS_ENABLED", True):
                with patch.object(ctypes.windll.user32, "SendMessageW", return_value=0):
                    self.assertTrue(toggle_monitor_power_off(history_store=store, source="dpms", mode="LIVE"))
                with patch.object(ctypes.windll.user32, "SendMessageW", side_effect=OSError("no ctypes")), patch("core.monitor_power._dispatch_win32gui_dpms", side_effect=RuntimeError("no win32")):
                    self.assertFalse(toggle_monitor_power_off(history_store=store, source="tray", mode="LIVE"))

            called = []
            app_stub = SimpleNamespace(_dpms_source="gui", _on_toggle_monitor_clicked=lambda: called.append(app_stub._dpms_source))
            _dispatch_toggle_monitor(app_stub)
            self.assertEqual(called, ["tray"])

            evs = store.get_events(newest_first=False)
            self.assertEqual([(e["event_code"], e["category"], e["status"]) for e in evs], [
                ("force_close_apps_executed", "power", "dispatched"),
                ("force_close_apps_simulated", "dry_run", "simulated"),
                ("monitor_power_off", "power", "dispatched"),
                ("monitor_power_off", "power", "failed"),
            ])
        finally:
            store.close()


class TestGuiLockAndScriptHistoryEvents(unittest.TestCase):
    """Verify GUI, tray/HUD, settings diff/reset/startup, instance_lock, and Scripts 06/07."""

    def test_handle_startup_toggle_settings_diff_reset_and_tray_hud(self) -> None:
        store = HistoryStore(db_path=None)
        fake_view = SimpleNamespace(
            var_startup=SimpleNamespace(get=lambda: True),
            var_startup_launch_mode=SimpleNamespace(get=lambda: "mini_hud"),
            var_startup_hud_style=SimpleNamespace(get=lambda: "compact"),
            var_silent_startup=SimpleNamespace(get=lambda: True),
            var_mini_hud_startup=SimpleNamespace(get=lambda: True),
            var_timer=SimpleNamespace(get=lambda: 15), var_inactivity=SimpleNamespace(get=lambda: 1),
            config=SettingsConfig(), history_store=store, on_history_event=None,
        )
        with (
            patch("gui.components.settings_startup_grid.is_running_under_test", return_value=False),
            patch("gui.components.settings_startup_grid.save_settings_config"),
            patch("gui.components.settings_startup_grid.enable_startup", return_value=True),
        ):
            handle_startup_toggle(fake_view)

        with ExitStack() as stack:
            _enter_gui_patches(stack)
            cfg = SettingsConfig(execution_mode="Simulation", master_shutdown_timer_min=5, start_with_windows=False)
            coord = SentinelCoordinator(config=cfg, dry_run=True, history_store=store)
            app = UnifiedSentinelApp(coordinator=coord, config=cfg, dry_run=True, auto_start=False)
            stack.callback(app.destroy)
            app.withdraw(); app.attributes("-alpha", 0.0)

            apply_save_settings(app, SettingsConfig(execution_mode="Simulation", master_shutdown_timer_min=8, start_with_windows=True))
            apply_save_settings(app, SettingsConfig(execution_mode="Simulation", master_shutdown_timer_min=8, start_with_windows=True))
            app.settings_view._on_reset_clicked()
            dock_app_to_tray(app)
            toggle_mini_hud_visibility(app)
            toggle_mini_hud_visibility(app)
            app.restore_master_window()

        codes = [e["event_code"] for e in store.get_events(newest_first=False)]
        for expected in ("startup_toggled", "settings_saved", "settings_reset", "tray_docked", "mini_hud_toggled", "window_restored"):
            self.assertIn(expected, codes)
        hud_vis = [e["metadata"]["visible"] for e in store.get_events(newest_first=False) if e["event_code"] == "mini_hud_toggled"]
        self.assertEqual(hud_vis, [True, False])
        saved_ev = next(e for e in store.get_events() if e["event_code"] == "settings_saved")
        self.assertIn("master_shutdown_timer_min", saved_ev["config_changed_keys"])
        self.assertEqual(codes.count("settings_saved"), 1)
        store.close()

    def test_instance_lock_and_smart_shutdown_stale_instance_terminated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            lk = tmp_dir / "smart_shutdown.lock"
            lk.write_text("44444", encoding="utf-8")
            store = HistoryStore(db_path=tmp_dir / "main.db")
            try:
                with ExitStack() as stack:
                    for attr, val in (("LOCK_FILE", lk), ("LEGACY_ROOT_LOCK_FILE", tmp_dir / "l1.lock"), ("LEGACY_ROOT_AUTO_LOCK_FILE", tmp_dir / "l2.lock")):
                        stack.enter_context(patch.object(instance_lock, attr, val))
                    stack.enter_context(patch("core.instance_lock.atexit.register"))
                    stack.enter_context(patch("core.instance_lock.get_ancestor_process_ids", return_value=set()))
                    stack.enter_context(patch("core.instance_lock._is_smart_shutdown_pid", return_value=True))
                    stack.enter_context(patch("core.instance_lock._wait_for_pid_exit", return_value=True))
                    stack.enter_context(patch("core.instance_lock.subprocess.run", return_value=SimpleNamespace(returncode=0)))
                    instance_lock.acquire_single_instance_lock()
                    self.assertEqual(instance_lock.get_last_terminated_pids(), [44444])
                    instance_lock.release_single_instance_lock()

                with ExitStack() as stack:
                    for tgt, kw in (
                        ("smart_shutdown.acquire_single_instance_lock", {}),
                        ("smart_shutdown.migrate_legacy_root_data", {}),
                        ("smart_shutdown.hide_console_window", {}),
                        ("smart_shutdown._register_console_exit_handlers", {"return_value": None}),
                        ("smart_shutdown._dispatch_combined_gui", {"return_value": 0}),
                        ("smart_shutdown.get_runtime_history_store", {"return_value": store}),
                        ("smart_shutdown.get_last_terminated_pids", {"return_value": [44444]}),
                        ("sys.argv", {"new": ["smart_shutdown.py", "--gui", "--log-file", str(tmp_dir / "ss.log")]}),
                    ):
                        stack.enter_context(patch(tgt, **kw))
                    self.assertEqual(smart_shutdown.main(), 0)
                stale = [e for e in store.get_events() if e["event_code"] == "stale_instance_terminated"]
                self.assertEqual((len(stale), stale[0]["metadata"]["terminated_pids"]), (1, [44444]))
            finally:
                store.close(); _clear_ss_log()

    def test_script_06_cancel_or_exit_history_events(self) -> None:
        s06 = _load_script("06_cancel_or_exit_monitor")
        with ExitStack() as stack:
            tmp_dir = Path(stack.enter_context(tempfile.TemporaryDirectory()))
            store = HistoryStore(db_path=tmp_dir / "s06.db")
            stack.callback(_clear_ss_log); stack.callback(store.close)
            lk = tmp_dir / "smart_shutdown.lock"
            stack.enter_context(patch.object(s06, "LOCK_FILE", lk))
            stack.enter_context(patch.object(s06, "ROOT_DIR", tmp_dir))
            stack.enter_context(patch.object(s06, "get_ancestor_process_ids", return_value=set()))
            lk.write_text("55555", encoding="utf-8")
            with patch("subprocess.run", side_effect=[SimpleNamespace(returncode=0), SimpleNamespace(returncode=0)]), patch.object(sys, "argv", ["06.py", "--force", "--log-file", str(tmp_dir / "s6.log")]):
                self.assertEqual(s06.main(history_store=store), 0)
            lk.write_text("55556", encoding="utf-8")
            with patch("subprocess.run", side_effect=[SimpleNamespace(returncode=1), SimpleNamespace(returncode=0)]), patch.object(sys, "argv", ["06.py", "--force", "--log-file", str(tmp_dir / "s6.log")]):
                self.assertEqual(s06.main(history_store=store), 0)
            self.assertEqual([e["event_code"] for e in store.get_events(newest_first=False)], ["user_abort", "monitor_terminated"])

    def test_script_07_startup_history_events(self) -> None:
        s07 = _load_script("07_toggle_windows_boot_startup")
        with ExitStack() as stack:
            tmp_dir = Path(stack.enter_context(tempfile.TemporaryDirectory()))
            store = HistoryStore(db_path=tmp_dir / "s07.db")
            stack.callback(_clear_ss_log); stack.callback(store.close)
            for fn_name, val in (("enable_startup", True), ("disable_startup", True), ("toggle_startup", True), ("is_startup_enabled", False)):
                stack.enter_context(patch.object(s07, fn_name, return_value=val))
            for flag in ("--enable", "--disable", "--toggle"):
                with patch.object(sys, "argv", ["07.py", flag, "--log-file", str(tmp_dir / "s7.log")]):
                    self.assertEqual(s07.main(history_store=store), 0)
            evs = store.get_events(newest_first=False)
            self.assertEqual([e["event_code"] for e in evs], ["startup_toggled", "startup_toggled", "startup_toggled"])
            self.assertEqual([e["startup_enabled"] for e in evs], [1, 0, 1])


if __name__ == "__main__":
    unittest.main()
