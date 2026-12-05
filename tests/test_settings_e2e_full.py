# -*- coding: utf-8 -*-
"""
tests.test_settings_e2e_full: Hermetic E2E & regression tests for 18-field/33-app/14-monitor
round-trip, coordinator runtime wiring, startup toggle rollback, mode save diffs & tray fallback.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import ExitStack
import os
from pathlib import Path
import tempfile
import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import ANY, patch

os.environ.setdefault("ANTIGRAVITY_TEST_MODE", "1")

from core import app_closer, shutdown_dispatcher
from core.app_targets import DEFAULT_APP_CLOSING_TARGETS
from core.config import SettingsConfig, load_settings_config, save_settings_config, should_close_process
from core.coordinator import LifecycleState, SentinelCoordinator, TargetMode
from core.history import HistoryStore
from core.monitoring_registry import DEFAULT_MONITORING_FEATURES
from gui.app_event_bridge import dock_app_to_tray
from gui.components.settings_deck import SettingsDeck
from gui.components.settings_view import SettingsView
from gui.components.status_formatter import resolve_eligibility_banner
from gui.unified_app import UnifiedSentinelApp


def _patch_all(stack: ExitStack, pairs: tuple) -> None:
    for target, val in pairs:
        stack.enter_context(patch(target, return_value=val))


def _enter_settings_patches(stack: ExitStack) -> None:
    _patch_all(stack, (
        ("gui.components.settings_view.is_startup_enabled", False),
        ("core.startup.is_startup_enabled", False),
        ("gui.components.settings_startup_grid.enable_startup", True),
        ("gui.components.settings_startup_grid.disable_startup", True),
        ("gui.components.settings_startup_grid.save_settings_config", True),
        ("gui.components.settings_startup_grid.is_running_under_test", True),
    ))


def _enter_app_patches(stack: ExitStack) -> None:
    _enter_settings_patches(stack)
    net = SimpleNamespace(bytes_recv=0, bytes_sent=0)
    sys_m = {
        "ram_percent": 30.0, "ram_used_gb": 4.0, "ram_total_gb": 16.0, "disk_percent": 40.0,
        "disk_used_gb": 100.0, "disk_total_gb": 250.0, "gpu_percent": None, "gpu_temp_c": None,
        "igpu_percent": None, "igpu_temp_c": None, "battery_percent": None, "battery_plugged": None, "uptime_sec": 120,
    }
    tree = {"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}
    _patch_all(stack, (
        ("gui.app_event_bridge.save_settings_config", True), ("gui.app_event_bridge.sync_windows_startup", None),
        ("core.audio.is_audio_stream_active", False), ("core.process_tree.get_process_tree_telemetry", tree),
        ("core.process_tree.is_process_tree_busy", False), ("psutil.cpu_percent", 2.0), ("psutil.net_io_counters", net),
        ("core.telemetry_collector.collect_system_metrics", sys_m), ("core.input_hook.get_last_input_tick", 1000),
        ("core.input_hook.get_user_idle_seconds", 0.0), ("core.input_hook.get_idle_seconds", 0.0),
        ("gui.unified_app.create_system_tray_icon", None),
    ))


def _enter_coord_eval_patches(stack: ExitStack, eval_fn) -> None:
    _patch_all(stack, (
        ("core.coordinator.input_hook.is_user_idle", True),
        ("core.coordinator.input_hook.get_last_input_tick", 500),
        ("core.coordinator.process_tree.is_process_tree_busy", False),
        ("core.coordinator.evaluate_hardware_block", None),
        ("core.audio.is_audio_stream_active", False),
    ))
    stack.enter_context(patch("core.coordinator.TranscriptSentinel.evaluate_all", side_effect=eval_fn))


def _make_offscreen_settings(cfg: SettingsConfig | None = None, **view_kw) -> tuple:
    root = tk.Tk()
    root.attributes("-alpha", 0.0)
    root.geometry("780x520+-2500+-2500")
    view = SettingsView(root, config=cfg or SettingsConfig(), **view_kw)
    view.pack(fill="both", expand=True)
    root.update_idletasks()
    root.update()
    return root, view


def _iter_descendants(widget: tk.Widget) -> list:
    out, queue = [], list(widget.winfo_children())
    while queue:
        curr = queue.pop(0)
        out.append(curr)
        queue.extend(curr.winfo_children())
    return out


class TestBattery1FullConfigRoundTripAndIsolation(unittest.TestCase):
    """Battery 1: Full 18-field, 33-app, 14-monitor round-trip, wordpad isolation, and SettingsDeck Timer."""

    def test_all_18_fields_33_apps_14_monitors_json_and_ui_roundtrip(self) -> None:
        self.assertEqual(len(DEFAULT_APP_CLOSING_TARGETS), 33)
        self.assertEqual(len(DEFAULT_MONITORING_FEATURES), 14)
        apps = {**DEFAULT_APP_CLOSING_TARGETS, "AntiGravity": False, "Visual Studio Code": False,
                "Google Chrome": False, "Microsoft Word": False, "Slack / Discord": False, "Spotify": False, "7-Zip": False}
        mon = {**DEFAULT_MONITORING_FEATURES, "inactivity": False, "audio": False, "cpu": False,
               "gpu": False, "thermals": False, "mobo": False}
        cfg = SettingsConfig(
            user_inactivity_sec=1800, ai_recheck_interval_min=15, master_shutdown_timer_min=45,
            simulation_timer_sec=2400, pre_shutdown_close_window_sec=90, waiting_mode="Timer",
            waiting_hybrid_timeout_min=35, cpu_threshold_pct=42.5, network_threshold_kb=2500.0,
            audio_inhibit_enabled=False, start_with_windows=False, minimize_to_tray=False,
            startup_launch_mode="mini_hud", startup_hud_style="circle_mini", silent_startup=False,
            target_action="Hibernate", execution_mode="Simulation",
            close_antigravity=False, app_closing_targets=apps, monitoring_features=mon,
        )
        cfg.clamp()
        self.assertTrue(cfg.monitoring_features["inactivity"])
        self.assertFalse(cfg.app_closing_targets["AntiGravity"])

        with tempfile.TemporaryDirectory() as tmp_dir:
            cfg_path = Path(tmp_dir) / "settings.json"
            self.assertTrue(save_settings_config(cfg, cfg_path))
            loaded = load_settings_config(cfg_path)
            self.assertEqual(loaded.to_dict(), cfg.to_dict())

        with ExitStack() as stack:
            _enter_settings_patches(stack)
            root, view = _make_offscreen_settings(cfg=loaded)
            try:
                self.assertEqual(view.get_config().to_dict(), cfg.to_dict())
            finally:
                root.destroy()

    def test_wordpad_vs_microsoft_word_isolation_and_settings_deck_timer(self) -> None:
        targets = {**DEFAULT_APP_CLOSING_TARGETS, "Notepad": False, "Microsoft Word": True}
        self.assertFalse(should_close_process("wordpad.exe", "Document - WordPad", targets))
        self.assertFalse(should_close_process("custom.exe", "Notes - WordPad", targets))
        self.assertTrue(should_close_process("winword.exe", "Quarterly Report - Word", targets))

        with ExitStack() as stack:
            _enter_settings_patches(stack)
            root = tk.Tk(); root.attributes("-alpha", 0.0); root.geometry("760x480+-2500+-2500")
            try:
                deck = SettingsDeck(root, config=SettingsConfig())
                deck.pack(fill="both", expand=True); root.update_idletasks()
                fixed_btn = next(w for w in _iter_descendants(deck) if isinstance(w, tk.Radiobutton) and w.cget("text") == "Fixed Timer")
                self.assertEqual(fixed_btn.cget("value"), "Timer")
                fixed_btn.invoke()
                self.assertEqual(deck.get_config().waiting_mode, "Timer")
                deck.load_config(SettingsConfig(waiting_mode="Timer"))
                self.assertEqual(deck.var_mode.get(), "Timer")
            finally:
                root.destroy()


class TestBattery2CoordinatorRuntimeWiring(unittest.TestCase):
    """Battery 2: AI recheck cadence, waiting modes, gate_blocked, grace clamping, actions & app closer."""

    def test_ai_recheck_throttling_and_waiting_hybrid_wakeup(self) -> None:
        store, clock = HistoryStore(db_path=None), [1000.0]
        session_res = {"active_count": 1, "subagent_count": 0, "waiting_count": 0,
                       "sessions": [{"status": "WORKING", "silence": 0.0}], "summary": "busy"}
        with ExitStack() as stack:
            stack.enter_context(patch("core.coordinator.time.monotonic", side_effect=lambda: clock[0]))
            stack.enter_context(patch("core.coordinator_helpers.time.monotonic", side_effect=lambda: clock[0]))
            _enter_coord_eval_patches(stack, lambda *a, **k: session_res)
            cfg = SettingsConfig(ai_recheck_interval_min=5, waiting_mode="Hybrid", waiting_hybrid_timeout_min=2, execution_mode="Live")
            coord = SentinelCoordinator(config=cfg, dry_run=False, history_store=store)
            spy_eval = stack.enter_context(patch.object(coord, "step_ai_evaluation", wraps=coord.step_ai_evaluation))

            self.assertTrue(coord.step_user_inactivity_check())
            self.assertEqual(coord.state, LifecycleState.AI_EVALUATION)
            coord._step_background_state(); self.assertEqual(spy_eval.call_count, 1)
            clock[0] = 1150.0; coord._step_background_state(); self.assertEqual(spy_eval.call_count, 1)
            clock[0] = 1301.0; coord._step_background_state(); self.assertEqual(spy_eval.call_count, 2)

            coord.update_config(SettingsConfig(ai_recheck_interval_min=15, waiting_mode="Hybrid", waiting_hybrid_timeout_min=2, execution_mode="Live"))
            coord.state = LifecycleState.AI_EVALUATION
            session_res = {"active_count": 0, "subagent_count": 0, "waiting_count": 1,
                           "sessions": [{"status": "WAITING_USER", "silence": 90.0}], "summary": "waiting"}
            clock[0] = 2000.0; coord._step_background_state()
            self.assertEqual(spy_eval.call_count, 3)
            self.assertEqual(coord.state, LifecycleState.WAITING_USER_PROMPT)
            self.assertAlmostEqual(coord._waiting_deadline_ts, 2030.0, places=2)

            clock[0] = 2015.0; coord._step_background_state(); self.assertEqual(spy_eval.call_count, 3)
            session_res = {"active_count": 0, "subagent_count": 0, "waiting_count": 1,
                           "sessions": [{"status": "WAITING_USER", "silence": 120.0}], "summary": "expired"}
            clock[0] = 2031.0; coord._step_background_state()
            self.assertEqual(spy_eval.call_count, 4)
            self.assertEqual(coord.state, LifecycleState.COUNTDOWN_ACTIVE)
        store.close()

    def test_waiting_modes_and_gate_blocked_telemetry(self) -> None:
        store, silence = HistoryStore(db_path=None), [3600.0]
        with ExitStack() as stack:
            _enter_coord_eval_patches(stack, lambda *a, **k: {
                "active_count": 0, "subagent_count": 0, "waiting_count": 1,
                "sessions": [{"status": "WAITING_USER", "silence": silence[0]}], "summary": "prompt",
            })
            coord = SentinelCoordinator(config=SettingsConfig(waiting_mode="Unlimited", waiting_hybrid_timeout_min=1), dry_run=True, history_store=store)
            self.assertEqual(coord.step_ai_evaluation()["status"], "WAITING_USER_BLOCKED")
            self.assertEqual(coord.state, LifecycleState.WAITING_USER_PROMPT)
            self.assertTrue(coord._build_telemetry_payload()["gate_blocked"])

            for mode in ("Timer", "Hybrid"):
                coord.update_config(SettingsConfig(waiting_mode=mode, waiting_hybrid_timeout_min=1))
                coord.state = LifecycleState.AI_EVALUATION; silence[0] = 30.0
                self.assertEqual(coord.step_ai_evaluation()["status"], "WAITING_USER_BLOCKED")
                self.assertTrue(coord._build_telemetry_payload()["gate_blocked"])
                silence[0] = 60.0
                self.assertEqual(coord.step_ai_evaluation()["status"], "READY_COUNTDOWN")
                self.assertEqual(coord.state, LifecycleState.COUNTDOWN_ACTIVE)
                self.assertFalse(coord._build_telemetry_payload()["gate_blocked"])
        store.close()

    def test_grace_window_clamping_and_status_formatter_grace_key(self) -> None:
        store = HistoryStore(db_path=None)
        with patch("core.coordinator.input_hook.get_last_input_tick", return_value=500):
            c_clamped = SentinelCoordinator(config=SettingsConfig(master_shutdown_timer_min=1, pre_shutdown_close_window_sec=90, execution_mode="Live"), dry_run=False, history_store=store)
            self.assertEqual(c_clamped._effective_grace_window(), 60)
            c_normal = SentinelCoordinator(config=SettingsConfig(master_shutdown_timer_min=15, pre_shutdown_close_window_sec=75, execution_mode="Live"), dry_run=False, history_store=store)
            self.assertEqual(c_normal._effective_grace_window(), 75)
        store.close()
        txt_in, *_ = resolve_eligibility_banner({"state": "COUNTDOWN_ACTIVE", "remaining": 100, "grace": 45, "target_mode": "LIVE", "cpu_percent": 1.0}, False, True, True, "READY")
        self.assertIn("Grace period in 55s", txt_in)
        txt_act, *_ = resolve_eligibility_banner({"state": "COUNTDOWN_ACTIVE", "remaining": 40, "grace": 45, "target_mode": "LIVE", "cpu_percent": 1.0}, False, True, True, "READY")
        self.assertIn("Grace period active", txt_act)

    def test_target_action_dispatch_and_app_closer_filtering(self) -> None:
        store = HistoryStore(db_path=None)
        for action in ("Shutdown", "Hibernate", "Sleep", "Lock Screen"):
            with self.subTest(action=action), ExitStack() as stack:
                _patch_all(stack, (("core.coordinator.input_hook.get_last_input_tick", 500),
                                   ("core.coordinator.app_closer.close_user_applications", []),
                                   ("core.coordinator.app_closer.close_antigravity_cleanly", False)))
                exec_mock = stack.enter_context(patch("core.coordinator.shutdown_dispatcher.execute_shutdown", return_value=True))
                coord = SentinelCoordinator(config=SettingsConfig(target_action=action, execution_mode="Live"), dry_run=False, history_store=store)
                coord.state, coord.remaining_countdown_seconds = LifecycleState.COUNTDOWN_ACTIVE, 1
                coord.tick_countdown(1)
                exec_mock.assert_called_once()
                self.assertEqual(exec_mock.call_args.kwargs.get("target_action", "Shutdown"), action)

        with ExitStack() as stack:
            run_mock = stack.enter_context(patch("core.shutdown_dispatcher._run_cmd", return_value=True))
            susp_mock = stack.enter_context(patch("core.shutdown_dispatcher._dispatch_suspend", return_value=True))
            lock_mock = stack.enter_context(patch("core.shutdown_dispatcher._dispatch_lock", return_value=True))
            self.assertTrue(shutdown_dispatcher.execute_shutdown(dry_run=False, delay_seconds=0, target_action="Shutdown"))
            self.assertEqual(run_mock.call_args.args[0], ["shutdown.exe", "/s", "/t", "0"])
            self.assertTrue(shutdown_dispatcher.execute_shutdown(dry_run=False, delay_seconds=0, target_action="Hibernate"))
            susp_mock.assert_called_with(hibernate=True, log=ANY)
            self.assertTrue(shutdown_dispatcher.execute_shutdown(dry_run=False, delay_seconds=0, target_action="Sleep"))
            susp_mock.assert_called_with(hibernate=False, log=ANY)
            self.assertTrue(shutdown_dispatcher.execute_shutdown(dry_run=False, delay_seconds=0, target_action="Lock Screen"))
            lock_mock.assert_called_once()

        windows = [
            {"hwnd": 1, "pid": 101, "process_name": "chrome.exe", "title": "Google Chrome"},
            {"hwnd": 2, "pid": 102, "process_name": "winword.exe", "title": "Doc - Word"},
            {"hwnd": 3, "pid": 103, "process_name": "wordpad.exe", "title": "Notes - WordPad"},
            {"hwnd": 4, "pid": 104, "process_name": "antigravity.exe", "title": "AntiGravity"},
        ]
        targets = {**DEFAULT_APP_CLOSING_TARGETS, "Google Chrome": False, "Notepad": False, "Microsoft Word": True}
        with ExitStack() as stack:
            _patch_all(stack, (("core.app_closer.is_running_under_test", False), ("core.app_closer.enumerate_user_windows", windows)))
            closed = app_closer.close_user_applications(dry_run=True, app_targets=targets, close_antigravity=False)
            self.assertEqual([w["process_name"] for w in closed], ["winword.exe"])
        store.close()


class TestBattery3StartupRollbackModeAndTrayFallback(unittest.TestCase):
    """Battery 3: Startup rollback, Reset var_startup, mode Save diff, and minimize_to_tray fallback."""

    def test_startup_toggle_rollback_and_reset_clears_var_startup(self) -> None:
        store = HistoryStore(db_path=None)
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            _patch_all(stack, (("gui.components.settings_startup_grid.is_running_under_test", False),
                               ("gui.components.settings_startup_grid.enable_startup", False)))
            save_mock = stack.enter_context(patch("gui.components.settings_startup_grid.save_settings_config", return_value=True))
            root, view = _make_offscreen_settings(history_store=store)
            try:
                view.var_startup.set(True); view._on_startup_toggle()
                self.assertFalse(view.var_startup.get()); self.assertFalse(view.config.start_with_windows)
                save_mock.assert_not_called(); self.assertIn("failed", view.lbl_status.cget("text").lower())
            finally:
                root.destroy()

        with ExitStack() as stack:
            _enter_settings_patches(stack)
            _patch_all(stack, (("gui.components.settings_view.is_startup_enabled", True), ("core.startup.is_startup_enabled", True)))
            root, view = _make_offscreen_settings(history_store=store)
            try:
                self.assertTrue(view.var_startup.get())
                view._on_reset_clicked(); self.assertFalse(view.var_startup.get())
            finally:
                root.destroy()
        store.close()

    def test_unified_app_mode_save_history_diff_and_minimize_to_tray_fallback(self) -> None:
        store = HistoryStore(db_path=None)
        with ExitStack() as stack:
            _enter_app_patches(stack)
            cfg = SettingsConfig(execution_mode="Live", minimize_to_tray=True)
            coord = SentinelCoordinator(config=cfg, dry_run=False, history_store=store)
            app = UnifiedSentinelApp(coordinator=coord, config=cfg, dry_run=False, auto_start=False)
            try:
                app.withdraw(); app.attributes("-alpha", 0.0)
                app.settings_view.set_mode("Simulation")
                self.assertEqual(app.coordinator.target_mode, TargetMode.SIMULATION)
                app.settings_view._on_save_clicked()

                saved_evs = [e for e in store.get_events(newest_first=False) if e["event_code"] == "settings_saved"]
                self.assertEqual(len(saved_evs), 1)
                self.assertIn("execution_mode", saved_evs[0]["metadata"]["config_changed_keys"])
                self.assertEqual(app._last_saved_config_dict["execution_mode"], "Simulation")

                self.assertIsNone(app.tray_icon)
                with patch.object(app, "dock_to_tray") as dock_mock, patch("gui.unified_app.CloseConfirmDialog") as dlg_mock:
                    app._on_window_close_request()
                    dock_mock.assert_called_once(); dlg_mock.assert_not_called()

                dock_app_to_tray(app)
                tray_evs = [e for e in store.get_events(newest_first=False) if e["event_code"] == "tray_docked"]
                self.assertEqual(len(tray_evs), 1)
                self.assertFalse(tray_evs[0]["metadata"]["tray_available"])
            finally:
                app.destroy(); store.close()


if __name__ == "__main__":
    unittest.main()
