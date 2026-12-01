# -*- coding: utf-8 -*-
"""
tests.test_history_lifecycle_wiring: Phase 2 lifecycle, pre-power WAL checkpoint,
blocker cooldown, dispatcher, CountdownWindow, monitor, and CLI wiring tests.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import ast
from contextlib import ExitStack
import logging
from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import core
from core.config import DEFAULT_LOG_FILE, SettingsConfig, setup_logger
from core.coordinator import SentinelCoordinator
from core.gui import CountdownWindow
from core.history import HistoryStore
from core.models import TargetMode
from core.monitor import run_monitor_loop
from core.shutdown import execute_system_shutdown
from core.shutdown_dispatcher import execute_shutdown
import smart_shutdown

ROOT_DIR = Path(__file__).resolve().parent.parent
_CTRL = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith)
_SENTINEL_ALL_CLEAR = {"all_completed": True, "active_count": 0, "subagent_count": 0, "waiting_count": 0, "sessions": [], "summary": "Idle"}


def _ast_depth(node: ast.AST, cur: int = 0) -> int:
    """Compute maximum control-flow nesting depth inside a function AST node."""
    best = cur
    for ch in ast.iter_child_nodes(node):
        if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        best = max(best, _ast_depth(ch, cur + 1 if isinstance(ch, _CTRL) else cur))
    return best


def _drain_events(coord: SentinelCoordinator) -> list:
    """Drain all pending TelemetryEvent items from coordinator.event_queue."""
    items = []
    while not coord.event_queue.empty():
        items.append(coord.event_queue.get_nowait())
    return items


def _clear_ss_log() -> None:
    """Close and clear SmartShutdown logger handlers."""
    log = logging.getLogger("SmartShutdown")
    for h in list(log.handlers):
        try: h.close()
        except Exception: pass
    log.handlers.clear()


def _assert_no_live_log(case: unittest.TestCase) -> None:
    """Assert SmartShutdown has no FileHandler for DEFAULT_LOG_FILE."""
    live = str(DEFAULT_LOG_FILE.resolve()).lower()
    for h in logging.getLogger("SmartShutdown").handlers:
        if isinstance(h, logging.FileHandler):
            case.assertNotEqual(str(Path(h.baseFilename).resolve()).lower(), live)


def _read_second_conn(db_file: Path) -> tuple:
    """Inspect committed rows and WAL byte size from an independent SQLite connection."""
    conn = sqlite3.connect(str(db_file), timeout=5.0)
    try:
        rows = conn.execute(
            "SELECT event_code, target_action, is_dry_run, status FROM history_events ORDER BY id ASC;"
        ).fetchall()
    finally:
        conn.close()
    wal = Path(f"{db_file}-wal")
    wal_size = wal.stat().st_size if wal.exists() else 0
    return rows, wal_size


def _make_coord(store: HistoryStore, mode: str = "Live", action: str = "Shutdown", dry_run: bool = False) -> SentinelCoordinator:
    """Instantiate SentinelCoordinator with injected HistoryStore and explicit mode/action."""
    cfg = SettingsConfig(execution_mode=mode, target_action=action, audio_inhibit_enabled=True)
    return SentinelCoordinator(config=cfg, dry_run=dry_run, logger=logging.getLogger("SmartShutdownTest"), history_store=store)


class TestPrePowerWalCheckpointAndKpis(unittest.TestCase):
    """Verify pre-power WAL truncation from a 2nd connection and Shutdown-only KPIs."""

    def test_coordinator_pre_power_wal_checkpoint_before_execute_shutdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_file = Path(tmp) / "h.db"
            store = HistoryStore(db_path=db_file)
            seen_inside_dispatch = []

            def _fake_exec(**kwargs):
                rows, wal_size = _read_second_conn(db_file)
                seen_inside_dispatch.append((rows, wal_size, kwargs.get("recorded_by_caller"), kwargs.get("history_store")))
                return True

            try:
                coord = _make_coord(store, mode="Live", action="Shutdown", dry_run=False)
                with ExitStack() as stack:
                    stack.enter_context(patch("core.coordinator.release_single_instance_lock"))
                    stack.enter_context(patch.object(coord, "_close_apps_for_shutdown"))
                    stack.enter_context(patch("core.coordinator.shutdown_dispatcher.execute_shutdown", side_effect=_fake_exec))
                    coord._handle_countdown_zero()
                    coord.force_shutdown_now()
                self.assertEqual(len(seen_inside_dispatch), 2)
                self.assertEqual(seen_inside_dispatch[0][0], [("shutdown_executed", "Shutdown", 0, "dispatched")])
                self.assertEqual(seen_inside_dispatch[0][1], 0)
                self.assertTrue(seen_inside_dispatch[0][2])
                self.assertIs(seen_inside_dispatch[0][3], store)
                self.assertEqual(len(seen_inside_dispatch[1][0]), 2)
                self.assertEqual(seen_inside_dispatch[1][0][1], ("force_shutdown", "Shutdown", 0, "dispatched"))
                self.assertEqual(seen_inside_dispatch[1][1], 0)
            finally:
                store.close()

    def test_power_variants_kpis_and_live_dispatch_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = HistoryStore(db_path=Path(tmp) / "variants.db")
            try:
                with ExitStack() as stack:
                    stack.enter_context(patch("core.coordinator.release_single_instance_lock"))
                    stack.enter_context(patch("core.coordinator.shutdown_dispatcher.execute_shutdown", return_value=True))
                    for act, mode, dry in (("Shutdown", "Live", False), ("Hibernate", "Live", False), ("Sleep", "Live", False), ("Lock Screen", "Live", False), ("Shutdown", "Simulation", True)):
                        coord = _make_coord(store, mode=mode, action=act, dry_run=dry)
                        stack.enter_context(patch.object(coord, "_schedule_demo_reset"))
                        coord._handle_countdown_zero()
                    self.assertEqual(store.get_kpis(), {"reboots": 0, "pauses": 0, "shutdowns": 1})

                    live_coord = _make_coord(store, mode="Live", action="Shutdown", dry_run=False)
                    stack.enter_context(patch.object(live_coord, "_close_apps_for_shutdown"))
                    live_coord.force_shutdown_now()
                    self.assertEqual(store.get_kpis()["shutdowns"], 2)

                with patch("core.coordinator.release_single_instance_lock"), patch(
                    "core.coordinator.shutdown_dispatcher.execute_shutdown", return_value=False
                ):
                    fail_coord = _make_coord(store, mode="Live", action="Shutdown", dry_run=False)
                    fail_coord._handle_countdown_zero()
                    evs = store.get_events(newest_first=False)
                    self.assertEqual((evs[-1]["event_code"], evs[-1]["status"], store.get_kpis()["shutdowns"]), ("power_action_failed", "failed", 2))
                    self.assertEqual(sum(1 for e in evs if e["event_code"] == "shutdown_executed" and e["status"] == "dispatched"), 1)
            finally:
                store.close()

    def test_direct_dispatchers_checkpoint_before_os_command(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_file = Path(tmp) / "direct.db"
            store = HistoryStore(db_path=db_file)
            observed = []

            def _fake_run(cmd, **_kwargs):
                rows, wal_size = _read_second_conn(db_file)
                observed.append((list(cmd), rows, wal_size))
                return SimpleNamespace(returncode=0, stdout="", stderr="")

            dlog = logging.getLogger("test.direct.dispatch")
            dlog.handlers.clear(); dlog.addHandler(logging.NullHandler()); dlog.propagate = False
            try:
                with patch("core.shutdown_dispatcher.subprocess.run", side_effect=_fake_run), patch(
                    "core.shutdown.subprocess.run", side_effect=_fake_run
                ):
                    self.assertTrue(execute_shutdown(dry_run=False, logger=dlog, target_action="Shutdown", history_store=store))
                    self.assertTrue(execute_system_shutdown(dry_run=False, logger=dlog, history_store=store))
                    self.assertTrue(execute_shutdown(dry_run=True, logger=dlog, target_action="Hibernate", history_store=store))
                self.assertEqual(len(observed), 2)
                self.assertEqual(observed[0][0][:2], ["shutdown.exe", "/s"])
                self.assertEqual((len(observed[0][1]), observed[0][2]), (1, 0))
                self.assertEqual((len(observed[1][1]), observed[1][2]), (2, 0))
                self.assertEqual(store.get_kpis()["shutdowns"], 2)
            finally:
                store.close()


class TestBlockerCooldownAndLifecycleEvents(unittest.TestCase):
    """Verify 300s blocker cooldown, disarm reset, and coordinator lifecycle HISTORY_EVENT."""

    def test_20x_audio_poll_collapses_resets_on_disarm_and_expires_after_300s(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            clock = [1000.0]
            store = HistoryStore(db_path=Path(tmp) / "blockers.db", blocker_cooldown_sec=300.0)
            try:
                coord = _make_coord(store, mode="Simulation", dry_run=True)
                with ExitStack() as stack:
                    stack.enter_context(patch("core.history.events.time.time", side_effect=lambda: clock[0]))
                    stack.enter_context(patch("core.coordinator.TranscriptSentinel.evaluate_all", return_value=_SENTINEL_ALL_CLEAR))
                    stack.enter_context(patch("core.coordinator.process_tree.is_process_tree_busy", return_value=False))
                    stack.enter_context(patch("core.coordinator.evaluate_hardware_block", return_value="audio_active"))
                    for idx in range(20):
                        clock[0] = 1000.0 + idx * 5.0
                        res = coord.step_ai_evaluation()
                        self.assertEqual(res["reason"], "audio_active")
                    self.assertEqual(store.count_events(), 1)
                    hist_evs = [e for e in _drain_events(coord) if e.event_type == "HISTORY_EVENT"]
                    self.assertEqual(len(hist_evs), 1)
                    self.assertEqual(hist_evs[0].data["event_code"], "blocker_inhibitor")

                    coord.cancel_and_reset()
                    _drain_events(coord)
                    clock[0] += 5.0
                    coord.step_ai_evaluation()
                    self.assertEqual(store.count_events(), 3)

                    clock[0] += 305.0
                    coord.step_ai_evaluation()
                    self.assertEqual(store.count_events(), 4)
            finally:
                store.close()

    def test_pause_resume_snooze_bypass_cancel_interrupt_emit_history_events(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = HistoryStore(db_path=Path(tmp) / "actions.db")
            try:
                coord = _make_coord(store, mode="Simulation", dry_run=True)
                with patch("core.coordinator.input_hook.get_last_input_tick", return_value=1000), patch(
                    "core.coordinator.input_hook.get_user_idle_seconds", return_value=0.0
                ):
                    coord.start_countdown(120)
                    coord.pause_countdown()
                    coord.pause_countdown()
                    coord.resume_countdown()
                    coord.resume_countdown()
                    coord.snooze_countdown(300)
                    coord.toggle_bypass_inhibitors()
                    coord.check_physical_interrupt(current_tick=1500)
                    coord.cancel_and_reset()

                codes = [e["event_code"] for e in store.get_events(newest_first=False)]
                self.assertEqual(
                    codes,
                    ["countdown_armed", "countdown_paused", "countdown_resumed", "user_snooze", "bypass_toggled", "physical_interrupt", "user_abort"],
                )
                hist_evs = [e for e in _drain_events(coord) if e.event_type == "HISTORY_EVENT"]
                self.assertEqual([e.data["event_code"] for e in hist_evs], codes)
                self.assertEqual(store.get_kpis(), {"reboots": 0, "pauses": 2, "shutdowns": 0})
            finally:
                store.close()


class TestLegacyWindowMonitorAndCli(unittest.TestCase):
    """Verify withdrawn CountdownWindow, run_monitor_loop, smart_shutdown CLI, and Rule 28."""

    def test_countdown_window_lifecycle_and_pre_power_checkpoint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_file = Path(tmp) / "gui.db"
            store = HistoryStore(db_path=db_file)
            observed = []

            def _fake_sys_shutdown(**kwargs):
                rows, wal_size = _read_second_conn(db_file)
                observed.append((rows, wal_size, kwargs.get("recorded_by_caller"), kwargs.get("history_store")))
                return True

            try:
                with ExitStack() as stack:
                    stack.enter_context(patch("core.gui.hide_console_window"))
                    stack.enter_context(patch("core.gui.play_sound_alert"))
                    stack.enter_context(patch("core.gui.winsound.MessageBeep"))
                    stack.enter_context(patch("core.gui.release_single_instance_lock"))
                    stack.enter_context(patch("core.gui.force_close_all_apps", return_value=[]))
                    stack.enter_context(patch("core.gui.execute_system_shutdown", side_effect=_fake_sys_shutdown))

                    win = CountdownWindow(countdown_seconds=60, dry_run=True, analyzer=None, history_store=store)
                    win.withdraw(); win.attributes("-alpha", 0.0); win.geometry("680x520+-2500+-2500")
                    win._apply_busy_task_state({"blocking_reason": "Command running"})
                    win._apply_busy_task_state({"blocking_reason": "Command running"})
                    win._apply_completed_task_state({"all_completed": True})
                    win.on_toggle_pause(); win.on_toggle_pause(); win.on_reset_timer(); win.on_cancel()

                    win2 = CountdownWindow(countdown_seconds=30, dry_run=False, analyzer=None, history_store=store)
                    win2.withdraw(); win2.attributes("-alpha", 0.0); win2.geometry("680x520+-2500+-2500")
                    win2.on_shutdown_now()

                codes = [e["event_code"] for e in store.get_events(newest_first=False)]
                self.assertEqual(codes, ["auto_pause", "auto_resume", "countdown_paused", "countdown_resumed", "timer_reset", "user_abort", "force_shutdown"])
                self.assertEqual((len(observed), observed[0][1], observed[0][2]), (1, 0, True))
                self.assertIs(observed[0][3], store)
                self.assertEqual(store.get_kpis(), {"reboots": 0, "pauses": 1, "shutdowns": 1})
            finally:
                store.close()

    def test_run_monitor_loop_and_smart_shutdown_cli_modes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = HistoryStore(db_path=Path(tmp) / "cli.db")
            fake_eval = {"all_completed": True, "summary": "Ready", "sessions": []}
            fake_win = SimpleNamespace(cancelled=True, shutdown_triggered=False, mainloop=lambda: None)
            with patch("core.monitor.hide_console_window"), patch("core.monitor.CountdownWindow", return_value=fake_win):
                run_monitor_loop(SimpleNamespace(brain_dir=Path(tmp)), dry_run=True, hide_console=False, history_store=store)
            self.assertEqual([e["event_code"] for e in store.get_events(newest_first=False)], ["session_start", "session_end"])
            store.close()
            self._verify_cli_subcommands(Path(tmp), fake_eval)
            self._verify_headless_cli(Path(tmp))
            setup_logger(DEFAULT_LOG_FILE)
            _assert_no_live_log(self); _clear_ss_log()

    def _verify_cli_subcommands(self, tmp_dir: Path, fake_eval: dict) -> None:
        cli_store = HistoryStore(db_path=tmp_dir / "main.db")
        try:
            with ExitStack() as stack:
                for tgt, kw in (
                    ("smart_shutdown.get_runtime_history_store", {"return_value": cli_store}),
                    ("smart_shutdown.acquire_single_instance_lock", {}),
                    ("smart_shutdown.hide_console_window", {}),
                    ("smart_shutdown.enable_startup", {"return_value": True}),
                    ("smart_shutdown.show_startup_status", {}),
                    ("smart_shutdown.force_close_all_apps", {"return_value": [{"pid": 1}]}),
                    ("smart_shutdown.AntigravitySessionAnalyzer.evaluate_all", {"return_value": fake_eval}),
                ):
                    stack.enter_context(patch(tgt, **kw))
                for argv in (["--startup-status"], ["--enable-startup"], ["--force-close-test"], ["--check-once", "--no-hide"]):
                    with patch("sys.argv", ["smart_shutdown.py", *argv, "--log-file", str(tmp_dir / "c.log")]):
                        self.assertEqual(smart_shutdown.main(), 0)
                _assert_no_live_log(self)
            self.assertEqual(
                [(e["event_code"], e["is_dry_run"]) for e in cli_store.get_events(newest_first=False)],
                [("startup_toggled", False), ("cli_diagnostic", True), ("cli_diagnostic", False)],
            )
        finally:
            cli_store.close(); _clear_ss_log()

    def _verify_headless_cli(self, tmp_dir: Path) -> None:
        hl_store = HistoryStore(db_path=tmp_dir / "hl.db")
        fake_win = SimpleNamespace(cancelled=False, shutdown_triggered=False, mainloop=lambda: None)
        try:
            with ExitStack() as stack:
                for tgt, kw in (
                    ("smart_shutdown.get_runtime_history_store", {"return_value": hl_store}),
                    ("smart_shutdown.acquire_single_instance_lock", {}),
                    ("smart_shutdown.hide_console_window", {}),
                    ("core.monitor.hide_console_window", {}),
                    ("core.monitor.CountdownWindow", {"return_value": fake_win}),
                    ("sys.argv", {"new": ["smart_shutdown.py", "--headless", "--dry-run", "--log-file", str(tmp_dir / "h.log")]}),
                ):
                    stack.enter_context(patch(tgt, **kw))
                self.assertEqual(smart_shutdown.main(), 0)
                _assert_no_live_log(self)
            self.assertEqual([e["event_code"] for e in hl_store.get_events(newest_first=False)], ["session_start", "session_end"])
        finally:
            hl_store.close(); _clear_ss_log()

    def test_rule28_exports_and_file_budgets(self) -> None:
        for attr in ("HistoryStore", "get_runtime_history_store", "compute_history_kpis", "import_legacy_log_once"):
            self.assertTrue(hasattr(core, attr), attr)
        budgets = (
            ("core/coordinator.py", 350, 24576), ("core/coordinator_helpers.py", 200, None),
            ("core/gui.py", 400, 18432), ("core/shutdown_dispatcher.py", 250, None),
            ("core/shutdown.py", 120, None), ("core/monitor.py", 120, None),
            ("core/__init__.py", 200, None), ("smart_shutdown.py", 360, None),
            ("tests/test_history_lifecycle_wiring.py", 380, 20480),
        )
        for rel, max_l, max_b in budgets:
            raw = (ROOT_DIR / rel).read_bytes()
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"), f"Missing BOM: {rel}")
            lines = raw.decode("utf-8-sig").splitlines()
            self.assertLess(len(lines), max_l, f"{rel} lines={len(lines)}")
            if max_b is not None:
                self.assertLess(len(raw), max_b, f"{rel} bytes={len(raw)}")
        tree = ast.parse((ROOT_DIR / "tests/test_history_lifecycle_wiring.py").read_text(encoding="utf-8-sig"))
        for n in ast.walk(tree):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.assertLessEqual((n.end_lineno or n.lineno) - n.lineno + 1, 50, n.name)
                self.assertLessEqual(_ast_depth(n), 4, n.name)


if __name__ == "__main__":
    unittest.main()
