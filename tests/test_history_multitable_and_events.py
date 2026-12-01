# -*- coding: utf-8 -*-
"""
tests.test_history_multitable_and_events: Phase 5 regression suite for v2 multi-table
DDL/VIEW/triggers, lossless v1->v2 migration, recovery/mode/duration, failed shutdown
rollback, selective re-backfill, and log_importer overhaul.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import ExitStack
from datetime import datetime
import logging
from pathlib import Path
import sqlite3
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from core.config import SettingsConfig
from core.coordinator import SentinelCoordinator
from core.gui import CountdownWindow
from core.history import (
    CATEGORY_TABLE_MAP,
    INSERT_EVENT_SQL,
    HistoryEventInput,
    HistoryStore,
    build_blocker_event,
    build_pause_event,
    build_power_event,
    build_recovery_events,
    build_session_event,
    detect_history_object_type,
    parse_legacy_log_lines,
    rebackfill_log_imports,
)
from core.shutdown import execute_system_shutdown
from core.shutdown_dispatcher import execute_shutdown

_V1_DDL = (
    "CREATE TABLE history_events ("
    "id INTEGER PRIMARY KEY AUTOINCREMENT, event_uid TEXT UNIQUE NOT NULL, "
    "timestamp_epoch REAL NOT NULL, timestamp_iso TEXT NOT NULL, "
    "timestamp_display TEXT NOT NULL, category TEXT NOT NULL, "
    "event_code TEXT NOT NULL, title TEXT NOT NULL, "
    "reason TEXT NOT NULL DEFAULT '', mode TEXT NOT NULL DEFAULT '', "
    "target_action TEXT NOT NULL DEFAULT '', is_dry_run INTEGER NOT NULL DEFAULT 0, "
    "status TEXT NOT NULL DEFAULT '', source TEXT NOT NULL DEFAULT '', "
    "pid INTEGER NOT NULL DEFAULT 0, metadata_json TEXT NOT NULL DEFAULT '{}');"
    "CREATE INDEX idx_history_ts ON history_events(timestamp_epoch DESC);"
    "CREATE INDEX idx_history_cat_ts ON history_events(category, timestamp_epoch DESC);"
    "CREATE INDEX idx_history_code ON history_events(event_code);"
    "CREATE TABLE history_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);"
)


def _seed_v1_db(db_file: Path) -> None:
    """Create a realistic legacy v1 monolithic SQLite DB covering all 5 categories."""
    conn = sqlite3.connect(str(db_file))
    try:
        conn.executescript(_V1_DDL)
        rows = [
            (1, "v1_p1", 1764100001.0, "2026-11-26T00:00:01", "2026-11-26 00:00:01", "power", "shutdown_executed", "Clean Shutdown Executed", "Countdown 00:00", "LIVE", "Shutdown", 0, "dispatched", "coordinator", 11, '{"action_type":"Shutdown"}'),
            (2, "v1_b1", 1764100002.0, "2026-11-26T00:00:02", "2026-11-26 00:00:02", "blockers", "blocker_inhibitor", "Audio Stream Inhibitor Active", "audio_active", "LIVE", "", 0, "", "coordinator", 11, '{"blocker_key":"audio_active"}'),
            (3, "v1_z1", 1764100003.0, "2026-11-26T00:00:03", "2026-11-26 00:00:03", "snoozes", "user_snooze", "User Snooze Activated", "+5m", "LIVE", "", 0, "", "coordinator", 11, '{"snooze_delta_sec":300,"remaining_sec":900}'),
            (4, "v1_d1", 1764100004.0, "2026-11-26T00:00:04", "2026-11-26 00:00:04", "dry_run", "dry_run_power", "Dry-Run Shutdown Simulated", "Sim", "SIMULATION", "Shutdown", 1, "dispatched", "coordinator", 11, '{"simulated_action":"Shutdown"}'),
            (5, "v1_s1", 1764100005.0, "2026-11-26T00:00:05", "2026-11-26 00:00:05", "sessions", "session_start", "Session Started", "Mode: LIVE", "LIVE", "", 0, "", "lifecycle", 11, '{"session_id":"sid_v1"}'),
            (6, "v1_r1", 1764100006.0, "2026-11-26T00:00:06", "2026-11-26 00:00:06", "sessions", "system_reboot", "System Reboot Detected", "Boot +60s", "LIVE", "", 0, "", "lifecycle", 11, '{"boot_time_epoch":1764099900.0}'),
        ]
        conn.executemany(
            "INSERT INTO history_events (id,event_uid,timestamp_epoch,timestamp_iso,timestamp_display,category,event_code,title,reason,mode,target_action,is_dry_run,status,source,pid,metadata_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?);",
            rows,
        )
        conn.execute("INSERT INTO history_meta (key, value) VALUES ('schema_version', '1');")
        conn.commit()
    finally:
        conn.close()


def _quiet_logger(name: str) -> logging.Logger:
    """Create a quiet logger without touching live workspace logs."""
    log = logging.getLogger(name)
    log.handlers.clear()
    log.addHandler(logging.NullHandler())
    log.propagate = False
    return log


class TestMultiTableV2MigrationAndView(unittest.TestCase):
    """Verify v1->v2 migration, writable VIEW/triggers, and category queries."""

    def test_v1_migration_creates_5_tables_view_triggers_and_backup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_file = Path(tmp) / "legacy.db"
            _seed_v1_db(db_file)
            store = HistoryStore(db_path=db_file)
            try:
                self.assertEqual(store.get_meta("schema_version"), "2")
                self.assertEqual(store.get_meta("migrated_v1_to_v2"), "1")
                self.assertEqual(detect_history_object_type(store._conn), "view")
                self.assertTrue(Path(f"{db_file}.v1.bak").exists())
                self.assertEqual(store._conn.execute("PRAGMA quick_check(1);").fetchone()[0], "ok")

                tbl_counts = {t: store._conn.execute(f"SELECT COUNT(*) FROM {t};").fetchone()[0] for t in CATEGORY_TABLE_MAP.values()}
                self.assertEqual(tbl_counts, {"power_events": 2, "blocker_events": 1, "session_events": 1, "snooze_events": 1, "dry_run_events": 1})
                view_count = store._conn.execute("SELECT COUNT(*) FROM history_events;").fetchone()[0]
                self.assertEqual(sum(tbl_counts.values()), view_count)
                self.assertEqual(view_count, 6)
                dropped = store._conn.execute("SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_history_%';").fetchall()
                self.assertEqual(dropped, [])
            finally:
                store.close()

    def test_writable_view_instead_of_insert_and_delete_triggers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = HistoryStore(db_path=Path(tmp) / "view_rw.db")
            try:
                rows = [
                    ("u_p", 1001.0, "2026-11-26T00:00:01", "2026-11-26 00:00:01", "power", "shutdown_executed", "Shutdown", "", "LIVE", "Shutdown", 0, "dispatched", "test", 1, "{}"),
                    ("u_b", 1002.0, "2026-11-26T00:00:02", "2026-11-26 00:00:02", "blockers", "blocker_inhibitor", "Audio", "audio_active", "LIVE", "", 0, "", "test", 1, '{"blocker_key":"audio_active"}'),
                    ("u_s", 1003.0, "2026-11-26T00:00:03", "2026-11-26 00:00:03", "sessions", "session_start", "Start", "Init", "LIVE", "", 0, "", "test", 1, '{"session_id":"s1"}'),
                    ("u_z", 1004.0, "2026-11-26T00:00:04", "2026-11-26 00:00:04", "snoozes", "user_snooze", "Snooze", "+5m", "LIVE", "", 0, "", "test", 1, "{}"),
                    ("u_d", 1005.0, "2026-11-26T00:00:05", "2026-11-26 00:00:05", "dry_run", "dry_run_power", "Dry", "Sim", "SIMULATION", "Shutdown", 1, "simulated", "test", 1, "{}"),
                ]
                store._conn.executemany(INSERT_EVENT_SQL, rows)
                store._conn.commit()
                self.assertEqual(store.get_category_counts(), {"power": 1, "blockers": 1, "snoozes": 1, "dry_run": 1, "sessions": 1})

                store._conn.execute("DELETE FROM history_events WHERE event_uid = 'u_b';")
                store._conn.commit()
                self.assertEqual(store._conn.execute("SELECT COUNT(*) FROM blocker_events;").fetchone()[0], 0)
                self.assertEqual(store.count_events(), 4)
            finally:
                store.close()

    def test_category_filters_and_typed_queries(self) -> None:
        store = HistoryStore(db_path=None)
        try:
            store.record_event(build_power_event("Shutdown", dry_run=False, mode="LIVE", metadata={"apps_closed_count": 3}))
            store.record_event(build_blocker_event("audio_active", details="Stream", mode="LIVE"))
            store.record_event(build_pause_event("user_snooze", "Snoozed", snooze_delta_sec=300, remaining_sec=900))
            store.record_event(build_power_event("Shutdown", dry_run=True, mode="SIMULATION"))
            store.record_event(build_session_event("mode_changed", "Mode Switched", mode="LIVE", metadata={"prev_mode": "SIMULATION", "new_mode": "LIVE"}))

            self.assertEqual(store.get_category_counts(), {"power": 1, "blockers": 1, "snoozes": 1, "dry_run": 1, "sessions": 1})
            self.assertEqual(len(store.get_events(category="power")), 1)
            self.assertEqual(store.get_events(category="power")[0]["apps_closed_count"], 3)
            blk = store.get_events_by_category("blockers")
            self.assertEqual((len(blk), blk[0]["blocker_key"], blk[0]["tripped_resource"]), (1, "audio_active", "audio"))
        finally:
            store.close()


class TestRecoveryModesAndFailedShutdowns(unittest.TestCase):
    """Verify Hibernate/crash+reboot recovery, mode sync, duration, and failed rollback."""

    def test_hibernate_clean_exit_and_crash_plus_reboot_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_file = Path(tmp) / "recov.db"
            with patch("core.history.store.psutil.boot_time", return_value=2000.0):
                s1 = HistoryStore(db_path=db_file)
                s1.begin_session(mode="LIVE")
                s1.record_power_dispatch("Hibernate", dry_run=False, mode="LIVE", reason="Idle")
                self.assertEqual((s1.get_meta("active_session_clean_exit"), s1.get_meta("last_power_action")), ("1", "Hibernate"))
                s1.close()

                s2 = HistoryStore(db_path=db_file)
                ev2 = s2.begin_session(mode="LIVE")
                self.assertEqual([e["event_code"] for e in ev2], ["session_start"])
                s2.close()

            snap = {"active_session_clean_exit": "0", "last_power_action": "", "active_session_pid": "4242", "active_session_id": "abc", "last_boot_time": "2000.0"}
            self.assertEqual([e.event_code for e in build_recovery_events(snap, 2200.0, mode="LIVE")], ["unexpected_exit", "system_reboot"])

            with patch("core.history.store.psutil.boot_time", return_value=2200.0):
                s3 = HistoryStore(db_path=db_file)
                ev3 = s3.begin_session(mode="LIVE")
                self.assertEqual([e["event_code"] for e in ev3], ["unexpected_exit", "system_reboot", "session_start"])
                s3.close()

    def test_end_session_duration_and_sync_active_session_mode(self) -> None:
        store = HistoryStore(db_path=None)
        try:
            store.begin_session(mode="LIVE", details="Unified GUI startup")
            store.sync_active_session_mode("DEMO (30s)", details="Unified GUI startup")
            self.assertEqual(store.get_meta("active_session_mode"), "DEMO (30s)")
            start_row = store.get_events_by_category("sessions")[0]
            self.assertEqual(start_row["mode"], "DEMO (30s)")
            end_row = store.end_session("User quit")
            self.assertIsNotNone(end_row)
            self.assertEqual(end_row["mode"], "DEMO (30s)")
            self.assertTrue(bool(end_row["session_id"]))
            self.assertIsInstance(end_row["duration_sec"], float)
            self.assertGreaterEqual(end_row["duration_sec"], 0.0)
        finally:
            store.close()

    def test_failed_shutdown_in_place_rollback_across_all_four_engines(self) -> None:
        store = HistoryStore(db_path=None)
        log = _quiet_logger("test.fail.rollback")
        try:
            coord = SentinelCoordinator(config=SettingsConfig(execution_mode="Live", target_action="Shutdown"), dry_run=False, logger=log, history_store=store)
            with patch("core.coordinator.release_single_instance_lock"), patch("core.coordinator.shutdown_dispatcher.execute_shutdown", return_value=False):
                coord._handle_countdown_zero()
            with patch("core.shutdown_dispatcher.subprocess.run", side_effect=subprocess.CalledProcessError(1, "shutdown.exe", stderr="Denied")):
                self.assertFalse(execute_shutdown(dry_run=False, logger=log, target_action="Shutdown", history_store=store))
            with patch("core.shutdown.subprocess.run", side_effect=RuntimeError("boom")):
                self.assertFalse(execute_system_shutdown(dry_run=False, logger=log, history_store=store))
            with ExitStack() as stack:
                for tgt in ("core.gui.hide_console_window", "core.gui.play_sound_alert", "core.gui.winsound.MessageBeep", "core.gui.release_single_instance_lock"):
                    stack.enter_context(patch(tgt))
                stack.enter_context(patch("core.gui.force_close_all_apps", return_value=[]))
                stack.enter_context(patch("core.gui.execute_system_shutdown", return_value=False))
                win = CountdownWindow(countdown_seconds=20, dry_run=False, analyzer=None, logger=log, history_store=store)
                win.withdraw(); win.attributes("-alpha", 0.0)
                win.on_shutdown_now()

            evs = store.get_events(newest_first=False)
            self.assertEqual(len(evs), 4)
            self.assertTrue(all(e["event_code"] == "power_action_failed" and e["status"] == "failed" for e in evs))
            self.assertEqual(store.get_kpis()["shutdowns"], 0)
            self.assertEqual(store.get_meta("active_session_clean_exit"), "0")
            self.assertEqual(evs[0]["metadata"]["previous_event_code"], "shutdown_executed")
        finally:
            store.close()

    def test_rebackfill_preserves_live_rows_and_dedups_overlaps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = HistoryStore(db_path=Path(tmp) / "rebackfill.db")
            log_file = Path(tmp) / "smart.log"
            t_ok = datetime(2026, 11, 26, 15, 30, 0).timestamp()
            t_fail = datetime(2026, 11, 26, 15, 35, 0).timestamp()
            try:
                live_ok = store.record_power_dispatch("Shutdown", dry_run=False, mode="LIVE", reason="Live", timestamp_epoch=t_ok, checkpoint=False)
                live_fail = store.record_power_dispatch("Shutdown", dry_run=False, mode="LIVE", reason="Denied", status="failed", trigger_code="power_action_failed", timestamp_epoch=t_fail, checkpoint=False)
                store.record_event(HistoryEventInput(category="sessions", event_code="session_start", title="Old Import", source="log_import", timestamp_epoch=datetime(2026, 11, 25, 10, 0, 0).timestamp()))
                log_file.write_text(
                    "[2026-11-25 21:45:47] [CRITICAL] [SHUTDOWN_DISPATCH] Executing: shutdown.exe /s /t 0\n"
                    "[2026-11-26 15:30:02] [CRITICAL] [SHUTDOWN_DISPATCH] Executing: shutdown.exe /s /t 0\n"
                    "[2026-11-26 15:35:03] [CRITICAL] [COORDINATOR] Countdown 00:00! Dispatching power action.\n"
                    "[2026-11-26 16:00:00] [INFO] [COORDINATOR] Inhibited by audio_active.\n",
                    encoding="utf-8",
                )
                inserted = rebackfill_log_imports(store, log_path=log_file)
                evs = store.get_events(newest_first=False)
                self.assertEqual(inserted, 2)
                self.assertFalse(any(e["title"] == "Old Import" for e in evs))
                uids = {e["event_uid"]: e for e in evs}
                self.assertEqual(uids[live_ok["event_uid"]]["id"], live_ok["id"])
                self.assertEqual(uids[live_fail["event_uid"]]["id"], live_fail["id"])
                self.assertEqual(sum(1 for e in evs if e["event_code"] == "shutdown_executed"), 2)
                self.assertEqual(sum(1 for e in evs if e["event_code"] == "blocker_inhibitor"), 1)
            finally:
                store.close()


class TestLogImporterOverhaul(unittest.TestCase):
    """Verify full-text retention, TELEMETRY JSON parsing, CLI dedup, AG burst & physical guard."""

    def test_no_120_char_truncation_and_full_telemetry_payload(self) -> None:
        long_reason = "X" * 240
        lines = [
            f"[2026-11-26 09:00:00] [INFO] [COORDINATOR] Inhibited by hardware_busy ({long_reason}).",
            '[2026-11-26 09:05:00] [INFO] [TELEMETRY] {"event": "WM_CLOSE_DISPATCHED", "payload": {"count": 2, "windows": [{"pid": 11, "title": "Doc"}]}}',
            '[2026-11-26 09:05:10] [INFO] [TELEMETRY] {"event": "FORCE_CLOSE_APPS_EXECUTED", "payload": {"count": 1, "processes": [{"pid": 22, "name": "app.exe"}]}}',
            '[2026-11-26 09:05:20] [INFO] [TELEMETRY] {"event": "FORCE_CLOSE_APPS_SIMULATED", "payload": {"dry_run": true, "count": 3, "processes": [{"pid": 33, "name": "sim.exe"}]}}',
            '[2026-11-26 09:05:30] [INFO] [TELEMETRY] {"event": "AUTO_RESUMED_TASKS_COMPLETE", "payload": {"remaining_seconds": 840}}',
        ]
        evs = parse_legacy_log_lines(lines)
        self.assertGreater(len(evs[0].reason), 240)
        self.assertIn(long_reason, evs[0].reason)
        self.assertEqual([e.event_code for e in evs], ["blocker_inhibitor", "wm_close_dispatched", "force_close_apps_executed", "force_close_apps_simulated", "auto_resume"])
        self.assertEqual(evs[1].metadata["windows"][0]["pid"], 11)
        self.assertEqual(evs[2].metadata["apps_closed_count"], 1)
        self.assertEqual(evs[3].metadata["simulated_count"], 3)
        self.assertEqual(evs[4].metadata["remaining_seconds"], 840)

    def test_cli_dedup_ag_burst_collapse_and_physical_interrupt_abort_guard(self) -> None:
        lines = [
            "[2026-11-26 10:00:00] [INFO] [CHECK_ONCE] Start inspection",
            "[2026-11-26 10:00:03] [INFO] [MODE_5_START] Checking once",
            "[2026-11-26 10:01:00] [INFO] [FORCE_CLOSE_TEST] Check 1",
            "[2026-11-26 10:01:01] [INFO] [FORCE_CLOSE_TEST] Check 2",
            "[2026-11-26 10:02:00] [INFO] [TERMINATE ANTIGRAVITY] PID 101 (Antigravity.exe)",
            "[2026-11-26 10:02:01] [INFO] [TERMINATE ANTIGRAVITY] PID 102 (Antigravity.exe)",
            "[2026-11-26 10:02:02] [INFO] [TERMINATE ANTIGRAVITY] PID 103 (Antigravity.exe)",
            "[2026-11-26 10:03:00] [WARNING] [COORDINATOR] Physical input detected (200 > 100).",
            "[2026-11-26 10:03:02] [INFO] [SHUTDOWN_DISPATCH] Aborting pending shutdown: shutdown.exe /a",
            "[2026-11-26 10:03:02] [INFO] [TELEMETRY] {\"event\": \"SHUTDOWN_ABORT_EXECUTED\", \"payload\": {\"command\": [\"shutdown.exe\", \"/a\"]}}",
            "[2026-11-26 10:03:08] [INFO] [SHUTDOWN_DISPATCH] Aborting pending shutdown: shutdown.exe /a",
        ]
        evs = parse_legacy_log_lines(lines)
        codes = [e.event_code for e in evs]
        self.assertEqual(codes, ["cli_diagnostic", "cli_diagnostic", "antigravity_terminated", "physical_interrupt", "user_abort"])
        self.assertEqual(evs[2].metadata["pids"], [101, 102, 103])
        self.assertEqual(evs[2].metadata["apps_closed_count"], 3)


if __name__ == "__main__":
    unittest.main()
