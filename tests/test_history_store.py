# -*- coding: utf-8 -*-
"""
tests.test_history_store: Phase 1 unit & durability tests for core.history SQLite WAL store,
corrupt DB recovery, OS reboot/crash detection, 300s blocker cooldown, A3 KPIs, log_importer,
and is_running_under_test() :memory: isolation.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import ast
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from core.config import DEFAULT_HISTORY_FILE, DEFAULT_LOG_FILE
from core.history import (
    HistoryEventInput,
    HistoryStore,
    build_pause_event,
    build_power_event,
    build_session_event,
    compute_history_kpis,
    get_runtime_history_store,
    import_legacy_log_once,
    parse_legacy_log_lines,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
_CTRL = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith)

_REAL_LOG_EXCERPT = """\
[2026-11-24 23:59:59] [INFO] [LAUNCHER] Old pre-cutoff session ignored
[2026-11-25 03:11:03] [INFO] [STARTUP] Windows Auto-Startup successfully ENABLED.
[2026-11-25 03:11:03] [INFO] [TELEMETRY] {"event": "STARTUP_ENABLED", "payload": {}}
[2026-11-25 04:01:33] [INFO] [FORCE_CLOSE_TEST] Diagnostic check of processes targeted at T-10s...
[2026-11-25 04:01:37] [WARNING] [SAFE TEST / DRY RUN] T-10s Trigger: Simulating forceful termination of 42 process(es).
[2026-11-25 04:01:37] [INFO] [TELEMETRY] {"event": "FORCE_CLOSE_APPS_SIMULATED", "payload": {"dry_run": true}}
[2026-11-25 21:45:47] [CRITICAL] [COORDINATOR] Countdown 00:00! Dispatching power action.
[2026-11-25 21:45:47] [CRITICAL] [SHUTDOWN_DISPATCH] Executing: shutdown.exe /s /t 0
[2026-11-25 21:45:47] [INFO] [TELEMETRY] {"event": "SHUTDOWN_DISPATCH_EXECUTED", "payload": {"action": "Shutdown"}}
[2026-11-25 22:01:36] [CRITICAL] [COORDINATOR] Countdown 00:00! Dispatching power action.
[2026-11-25 22:01:36] [CRITICAL] [SHUTDOWN_DISPATCH] Executing: shutdown.exe /s /t 0
[2026-11-25 22:01:36] [INFO] [TELEMETRY] {"event": "SHUTDOWN_DISPATCH_EXECUTED", "payload": {"action": "Shutdown"}}
[2026-11-25 22:16:33] [INFO] [COORDINATOR] Waiting user prompt: Hybrid window active (227.1s / 600.0s): blocking shutdown
[2026-11-25 22:16:36] [INFO] [COORDINATOR] Waiting user prompt: Hybrid window active (229.3s / 600.0s): blocking shutdown
[2026-11-25 22:16:40] [INFO] [COORDINATOR] Waiting user prompt: Hybrid window active (233.9s / 600.0s): blocking shutdown
[2026-11-25 23:18:52] [CRITICAL] [COORDINATOR] Countdown 00:00! Dispatching power action.
[2026-11-25 23:18:52] [CRITICAL] [SHUTDOWN_DISPATCH] Executing: shutdown.exe /s /t 0
[2026-11-25 23:18:52] [INFO] [TELEMETRY] {"event": "SHUTDOWN_DISPATCH_EXECUTED", "payload": {"action": "Shutdown"}}
[2026-11-26 01:27:02] [INFO] [COORDINATOR] Inhibited by audio_active.
[2026-11-26 01:27:07] [INFO] [COORDINATOR] Inhibited by audio_active.
[2026-11-26 01:27:10] [INFO] [COORDINATOR] Inhibited by audio_active.
[2026-11-26 02:00:00] [WARNING] [SAFE DRY RUN] Windows Hibernate simulated (delay=0s)
[2026-11-26 02:00:05] [INFO] [SAFE DRY RUN] Windows shutdown abort simulated: 'shutdown.exe /a'
"""


def _assert_history_module_ok(case: unittest.TestCase, path: Path) -> None:
    """Assert UTF-8 BOM, size/line budgets, zero tkinter, and Rule 28 AST limits."""
    raw = path.read_bytes()
    case.assertTrue(raw.startswith(b"\xef\xbb\xbf"), f"Missing BOM: {path.name}")
    case.assertLess(len(raw), 16384, f"Exceeds 16 KB: {path.name} ({len(raw)})")
    src = raw.decode("utf-8-sig")
    case.assertLess(len(src.splitlines()), 500, f"Exceeds 500L: {path.name}")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            case.assertFalse(any("tkinter" in a.name for a in node.names), path.name)
        if isinstance(node, ast.ImportFrom) and node.module:
            case.assertNotIn("tkinter", node.module, path.name)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            case.assertLessEqual((node.end_lineno or node.lineno) - node.lineno + 1, 50, f"{path.name}:{node.name}")
            case.assertLessEqual(_ast_depth(node), 4, f"{path.name}:{node.name}")
            case.assertLessEqual(len(node.args.args) + len(node.args.kwonlyargs), 4, f"{path.name}:{node.name}")


def _ast_depth(node: ast.AST, cur: int = 0) -> int:
    """Compute maximum control-flow nesting depth inside a function AST node."""
    best = cur
    for ch in ast.iter_child_nodes(node):
        if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        best = max(best, _ast_depth(ch, cur + 1 if isinstance(ch, _CTRL) else cur))
    return best


class TestHistoryStoreDurabilityAndRecovery(unittest.TestCase):
    """Verify SQLite WAL pragmas, wal_checkpoint(TRUNCATE), unlimited retention, and .corrupt.<ts> heal."""

    def test_wal_pragmas_and_pre_power_checkpoint_persists_across_reopen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_file = Path(tmp) / "history.db"
            store = HistoryStore(db_path=db_file)
            try:
                jmode = store._conn.execute("PRAGMA journal_mode;").fetchone()[0]
                sync_mode = store._conn.execute("PRAGMA synchronous;").fetchone()[0]
                busy_ms = store._conn.execute("PRAGMA busy_timeout;").fetchone()[0]
                self.assertEqual((str(jmode).lower(), int(sync_mode), int(busy_ms)), ("wal", 2, 5000))

                rec = store.record_power_dispatch("Shutdown", dry_run=False, mode="LIVE", reason="Countdown 00:00")
                self.assertEqual(rec["event_code"], "shutdown_executed")
                self.assertEqual(store.get_meta("active_session_clean_exit"), "1")
                self.assertEqual(store.get_meta("last_power_action"), "Shutdown")
                wal_file = Path(f"{db_file}-wal")
                self.assertTrue((not wal_file.exists()) or wal_file.stat().st_size == 0)
            finally:
                store.close()

            reopened = HistoryStore(db_path=db_file)
            try:
                events = reopened.get_events()
                self.assertEqual(len(events), 1)
                self.assertEqual(events[0]["event_code"], "shutdown_executed")
                self.assertEqual(reopened.get_kpis(), {"reboots": 0, "pauses": 0, "shutdowns": 1})
            finally:
                reopened.close()

    def test_unlimited_retention_over_150_events(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = HistoryStore(db_path=Path(tmp) / "unlimited.db")
            try:
                batch = [
                    build_session_event("mode_changed", f"Event #{idx}", reason="Retention check", event_uid=f"u_{idx}")
                    for idx in range(155)
                ]
                inserted = store.record_events_batch(batch)
                self.assertEqual(inserted, 155)
                for idx in range(5):
                    store.record_event(HistoryEventInput(category="sessions", event_code="mode_changed", title=f"Tail #{idx}"))
                self.assertEqual(store.count_events(), 160)
                self.assertEqual(len(store.get_events()), 160)
            finally:
                store.close()

    def test_corrupt_db_quarantined_and_healed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_file = Path(tmp) / "broken.db"
            garbage = b"CORRUPT_HEADER_DATA_BYTES" * 16
            db_file.write_bytes(garbage)
            Path(f"{db_file}-wal").write_bytes(b"stale_wal")
            Path(f"{db_file}-shm").write_bytes(b"stale_shm")

            healed = HistoryStore(db_path=db_file)
            try:
                backups = list(Path(tmp).glob("broken.db.corrupt.*"))
                self.assertEqual(len(backups), 1)
                self.assertEqual(backups[0].read_bytes(), garbage)
                wal_path = Path(f"{db_file}-wal")
                self.assertTrue((not wal_path.exists()) or wal_path.read_bytes() != b"stale_wal")
                self.assertFalse(Path(f"{db_file}-shm").read_bytes() == b"stale_shm" if Path(f"{db_file}-shm").exists() else False)
                healed.record_event(build_power_event("Shutdown", dry_run=False, mode="LIVE", reason="Post-heal"))
                self.assertEqual(healed.count_events(), 1)
            finally:
                healed.close()
            self.assertFalse(Path(f"{db_file}-wal").exists())


class TestSessionLifecycleAndCooldown(unittest.TestCase):
    """Verify OS boot_time reboot detection, unexpected exit, clean exit, and 300s cooldown."""

    def test_reboot_unexpected_exit_and_clean_exit_transitions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_file = Path(tmp) / "lifecycle.db"
            with patch("core.history.store.psutil.boot_time", return_value=1000.0):
                s1 = HistoryStore(db_path=db_file)
                ev1 = s1.begin_session(mode="LIVE")
                self.assertEqual([e["event_code"] for e in ev1], ["session_start"])
                self.assertEqual(s1.get_meta("active_session_clean_exit"), "0")
                s1.close()  # Simulate abrupt termination without end_session()

                s2 = HistoryStore(db_path=db_file)
                ev2 = s2.begin_session(mode="LIVE")
                self.assertEqual([e["event_code"] for e in ev2], ["unexpected_exit", "session_start"])
                end_rec = s2.end_session("Graceful quit")
                self.assertIsNotNone(end_rec)
                self.assertIsNone(s2.end_session("Duplicate"))
                self.assertEqual(s2.get_meta("active_session_clean_exit"), "1")
                s2.close()

            with patch("core.history.store.psutil.boot_time", return_value=1120.0):
                s3 = HistoryStore(db_path=db_file)
                ev3 = s3.begin_session(mode="LIVE")
                self.assertEqual([e["event_code"] for e in ev3], ["system_reboot", "session_start"])
                self.assertEqual(s3.get_kpis()["reboots"], 1)
                s3.close()

    def test_300s_blocker_cooldown_and_clear_latch(self) -> None:
        store = HistoryStore(db_path=None, blocker_cooldown_sec=300.0)
        try:
            self.assertIsNotNone(store.record_blocker_onset("audio_active", "Stream 1", now=1000.0))
            self.assertIsNone(store.record_blocker_onset("audio_active", "Stream 2", now=1150.0))
            self.assertIsNotNone(store.record_blocker_onset("hardware_busy", "CPU 40%", now=1155.0))
            self.assertIsNotNone(store.record_blocker_onset("audio_active", "Stream 3", now=1300.0))
            store.clear_blocker_latch("audio_active")
            self.assertIsNotNone(store.record_blocker_onset("audio_active", "Stream 4", now=1305.0))
            self.assertEqual(store.count_events(), 4)
        finally:
            store.close()


class TestHistoryKpisAndTestIsolation(unittest.TestCase):
    """Verify exact A3 KPI predicates and is_running_under_test() :memory: isolation."""

    def test_exact_a3_kpis_shutdown_only_predicate(self) -> None:
        store = HistoryStore(db_path=None)
        try:
            items = [
                build_session_event("system_reboot", "System Reboot Detected"),
                build_session_event("system_reboot", "System Reboot Detected"),
                build_pause_event("countdown_paused", "Countdown Paused"),
                build_pause_event("user_snooze", "Snoozed +15m"),
                build_pause_event("countdown_resumed", "Countdown Resumed"),
                build_pause_event("auto_pause", "AI Auto-Pause"),
                build_power_event("Shutdown", dry_run=False, mode="LIVE"),
                build_power_event("Shutdown", dry_run=False, mode="LIVE", force=True),
                build_power_event("Hibernate", dry_run=False, mode="LIVE"),
                build_power_event("Sleep", dry_run=False, mode="LIVE"),
                build_power_event("Lock Screen", dry_run=False, mode="LIVE"),
                build_power_event("Shutdown", dry_run=True, mode="SIMULATION"),
                build_power_event("Shutdown", dry_run=False, mode="LIVE", status="failed"),
            ]
            for ev in items:
                store.record_event(ev)
            self.assertEqual(store.get_kpis(), {"reboots": 2, "pauses": 2, "shutdowns": 2})

            legacy_events = [
                {"category": "power", "title": "Clean Shutdown Complete"},
                {"category": "power", "title": "System Hibernate Triggered"},
                {"category": "power", "title": "Dry-Run Shutdown Simulated"},
                {"category": "sessions", "title": "System Rebooted"},
                {"category": "snoozes", "title": "User Snooze +5m"},
                {"category": "snoozes", "title": "Auto-Paused by AI"},
            ]
            self.assertEqual(compute_history_kpis(legacy_events), {"reboots": 1, "pauses": 1, "shutdowns": 1})
        finally:
            store.close()

    def test_is_running_under_test_memory_isolation(self) -> None:
        existed_before = DEFAULT_HISTORY_FILE.exists()
        store = HistoryStore(db_path=None)
        runtime_store = get_runtime_history_store()
        try:
            self.assertTrue(store._is_memory)
            self.assertIsNone(store.db_path)
            self.assertTrue(runtime_store._is_memory)
            self.assertIsNot(store, runtime_store)
            store.begin_session(mode="LIVE")
            self.assertEqual(store.count_events(), 1)
            if not existed_before:
                self.assertFalse(DEFAULT_HISTORY_FILE.exists())
        finally:
            store.close()
            runtime_store.close()


class TestLegacyLogImporterAndStandards(unittest.TestCase):
    """Verify idempotent log_importer parsing, clear() sentinel preservation, and Rule 28."""

    def test_import_real_excerpt_dedup_idempotency_and_clear_sentinel(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            log_file = tmp_dir / "sample.log"
            db_file = tmp_dir / "imported.db"
            log_file.write_text(_REAL_LOG_EXCERPT, encoding="utf-8")

            s1 = HistoryStore(db_path=db_file)
            started = s1.begin_session(mode="LIVE", log_path=log_file)
            self.assertEqual([e["event_code"] for e in started], ["session_start"])
            self.assertEqual(s1.get_meta("log_imported_v1"), "1")
            self.assertEqual(s1.get_kpis(), {"reboots": 0, "pauses": 0, "shutdowns": 3})

            codes = [e["event_code"] for e in s1.get_events()]
            self.assertEqual(codes.count("shutdown_executed"), 3)
            self.assertEqual(codes.count("dry_run_power"), 1)
            self.assertEqual(codes.count("cli_diagnostic"), 1)
            self.assertEqual(codes.count("blocker_inhibitor"), 2)
            self.assertEqual(codes.count("startup_toggled"), 1)
            self.assertEqual(import_legacy_log_once(s1, log_path=log_file), 0)

            self.assertTrue(s1.clear())
            self.assertEqual(s1.count_events(), 0)
            self.assertEqual(s1.get_meta("log_imported_v1"), "1")
            s1.end_session("Clean")
            s1.close()

            s2 = HistoryStore(db_path=db_file)
            s2.begin_session(mode="LIVE", log_path=log_file)
            self.assertEqual(s2.get_kpis()["shutdowns"], 0)
            s2.close()

    def test_real_workspace_log_has_zero_false_dry_run_shutdowns(self) -> None:
        real_log = Path(DEFAULT_LOG_FILE)
        if not real_log.exists():
            self.skipTest("logs/smart_shutdown.log absent")
        events = parse_legacy_log_lines(real_log.read_text(encoding="utf-8-sig", errors="replace").splitlines())
        dry_runs = [e for e in events if e.event_code == "dry_run_power"]
        shutdowns = [e for e in events if e.event_code == "shutdown_executed"]
        self.assertEqual(dry_runs, [])
        self.assertGreaterEqual(len(shutdowns), 3)

    def test_core_history_rule28_bom_size_and_zero_tk(self) -> None:
        for name in (
            "__init__.py", "schema.py", "migration.py", "models.py", "events.py",
            "store.py", "queries.py", "dispatch.py", "log_importer.py", "log_parsers.py",
        ):
            _assert_history_module_ok(self, ROOT_DIR / "core" / "history" / name)


if __name__ == "__main__":
    unittest.main()
