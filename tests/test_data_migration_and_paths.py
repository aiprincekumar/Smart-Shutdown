# -*- coding: utf-8 -*-
"""
tests.test_data_migration_and_paths: Unit & integration tests for core.paths,
core.instance_lock, core.data_migration, core.config facade, and Rule 28 budgets.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import ast
import importlib
import logging
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import core
import core.config as core_config
from core.data_migration import migrate_legacy_root_data
from core.history import HistoryStore, build_session_event
import core.instance_lock as instance_lock
import core.paths as core_paths
from core.settings_store import load_settings_dict, save_json_dict_atomic
import smart_shutdown

ROOT_DIR = Path(__file__).resolve().parent.parent
_CTRL = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith)


def _ast_depth(node: ast.AST, cur: int = 0) -> int:
    """Compute maximum control-flow nesting depth inside a function AST node."""
    best = cur
    for ch in ast.iter_child_nodes(node):
        if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        best = max(best, _ast_depth(ch, cur + 1 if isinstance(ch, _CTRL) else cur))
    return best


def _seed_events(db_path: Path, uids: list[str]) -> None:
    """Create a WAL history database with deterministic event_uid rows."""
    store = HistoryStore(db_path=db_path)
    try:
        batch = [
            build_session_event("mode_changed", f"Event {uid}", reason="Migration test", event_uid=uid)
            for uid in uids
        ]
        store.record_events_batch(batch)
    finally:
        store.close()


def _write_uncheckpointed_wal_rows(db_path: Path, uids: list[str]) -> None:
    """Write committed rows solely into SQLite -wal via child os._exit(0)."""
    script = (
        "import os, sqlite3, sys; "
        "from core.history.models import prepare_row_payload, INSERT_EVENT_SQL; "
        "from core.history.events import build_session_event; "
        "c = sqlite3.connect(sys.argv[1]); "
        "c.execute('PRAGMA journal_mode=WAL;'); "
        "c.execute('PRAGMA wal_autocheckpoint=0;'); "
        "rows = [prepare_row_payload(build_session_event('mode_changed', f'WAL {u}', event_uid=u))[0] for u in sys.argv[2:]]; "
        "c.executemany(INSERT_EVENT_SQL, rows); "
        "c.commit(); "
        "os._exit(0)"
    )
    res = subprocess.run([sys.executable, "-B", "-c", script, str(db_path), *uids], capture_output=True, text=True)
    if res.returncode != 0:
        raise AssertionError(f"WAL seed child failed: {res.stderr}")


class TestPathsAndConfigFacade(unittest.TestCase):
    """Verify uncompiled/compiled path routing, import-time safety, and re-exports."""

    def test_uncompiled_paths_and_facade_reexports(self) -> None:
        self.assertFalse(core_paths.IS_COMPILED)
        self.assertEqual(core_paths.WORKSPACE_DIR, ROOT_DIR)
        self.assertEqual(core_paths.DATA_DIR, ROOT_DIR / "data")
        self.assertEqual(core_paths.DEFAULT_LOG_DIR, ROOT_DIR / "logs")
        self.assertEqual(core_paths.DEFAULT_LOG_FILE, ROOT_DIR / "logs" / "smart_shutdown.log")
        self.assertEqual(core_paths.LOCK_FILE, ROOT_DIR / "data" / "smart_shutdown.lock")
        self.assertEqual(core_paths.DEFAULT_SETTINGS_FILE, ROOT_DIR / "data" / "smart_shutdown_settings.json")
        self.assertEqual(core_paths.DEFAULT_HISTORY_FILE, ROOT_DIR / "data" / "smart_shutdown_history.db")

        for name in (
            "DATA_DIR", "APP_DIR", "DEFAULT_LOG_DIR", "DEFAULT_LOG_FILE",
            "LOCK_FILE", "DEFAULT_SETTINGS_FILE", "DEFAULT_HISTORY_FILE",
            "acquire_single_instance_lock", "release_single_instance_lock",
        ):
            self.assertTrue(hasattr(core_config, name), name)
        for name in ("DATA_DIR", "APP_DIR", "DEFAULT_HISTORY_FILE", "migrate_legacy_root_data"):
            self.assertTrue(hasattr(core, name), name)

    def test_compiled_paths_route_data_and_logs_to_localappdata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_exe = Path(tmp) / "bin" / "SmartShutdown.exe"
            fake_local = Path(tmp) / "LocalAppData"
            try:
                with patch.object(sys, "frozen", True, create=True), patch.object(
                    sys, "executable", str(fake_exe)
                ), patch.dict(os.environ, {"LOCALAPPDATA": str(fake_local)}):
                    reloaded = importlib.reload(core_paths)
                    self.assertTrue(reloaded.IS_COMPILED)
                    self.assertEqual(reloaded.APP_DIR, fake_exe.parent.resolve())
                    self.assertEqual(reloaded.DATA_DIR, fake_local / "Smart Shutdown")
                    self.assertEqual(reloaded.DEFAULT_LOG_DIR, fake_local / "Smart Shutdown" / "logs")
                    self.assertEqual(reloaded.LOCK_FILE, fake_local / "Smart Shutdown" / "smart_shutdown.lock")
                    self.assertFalse(reloaded.DATA_DIR.exists())
            finally:
                importlib.reload(core_paths)

    def test_import_time_zero_mkdir_and_test_mode_noop_guard(self) -> None:
        tree = ast.parse((ROOT_DIR / "core" / "paths.py").read_text(encoding="utf-8-sig"))
        calls = [n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)]
        self.assertNotIn("mkdir", calls)
        self.assertEqual(migrate_legacy_root_data().get("skipped"), "test_mode")
        with tempfile.TemporaryDirectory() as tmp:
            same = Path(tmp) / "same"
            same.mkdir()
            self.assertEqual(migrate_legacy_root_data(src_dir=same, dst_dir=same).get("skipped"), "same_dir")


class TestLegacyDataMigration(unittest.TestCase):
    """Verify WAL DB migration, split-brain merge, corruption quarantine, and settings migration."""

    def test_wal_migration_110_rows_preserves_logs_and_cleans_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / "root", Path(tmp) / "root" / "data"
            src.mkdir()
            log_file = src / "logs" / "smart_shutdown.log"
            log_file.parent.mkdir(parents=True)
            log_file.write_text("[2026-11-28 00:00:00] [INFO] kept\n", encoding="utf-8")

            src_db = src / "smart_shutdown_history.db"
            _seed_events(src_db, [f"base_{i}" for i in range(104)])
            _write_uncheckpointed_wal_rows(src_db, [f"wal_{i}" for i in range(6)])
            self.assertTrue(Path(f"{src_db}-wal").exists())

            res = migrate_legacy_root_data(src_dir=src, dst_dir=dst)
            self.assertEqual(res["db_status"], "migrated")
            self.assertEqual(res["rows"], 110)

            dst_db = dst / "smart_shutdown_history.db"
            conn = sqlite3.connect(str(dst_db))
            try:
                qc = conn.execute("PRAGMA quick_check(1);").fetchone()[0]
                cnt = conn.execute("SELECT COUNT(*) FROM history_events;").fetchone()[0]
                flag = conn.execute(
                    "SELECT value FROM history_meta WHERE key=?;",
                    ("migrated_from_root_v1",),
                ).fetchone()[0]
            finally:
                conn.close()
            self.assertEqual((str(qc).lower(), int(cnt), str(flag)), ("ok", 110, "1"))
            self.assertFalse(src_db.exists())
            self.assertFalse(Path(f"{src_db}-wal").exists())
            self.assertFalse(Path(f"{src_db}-shm").exists())
            self.assertTrue(log_file.exists())

    def test_split_brain_merge_deduplicates_by_event_uid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / "src", Path(tmp) / "dst"
            src.mkdir(); dst.mkdir()
            _seed_events(src / "smart_shutdown_history.db", ["u1", "u2", "u3", "u4", "u5"])
            _seed_events(dst / "smart_shutdown_history.db", ["u3", "u6", "u7"])

            res = migrate_legacy_root_data(src_dir=src, dst_dir=dst)
            self.assertEqual(res["db_status"], "merged")
            self.assertEqual(res["rows"], 7)
            store = HistoryStore(db_path=dst / "smart_shutdown_history.db")
            try:
                self.assertEqual(store.count_events(), 7)
                self.assertEqual(store.get_meta("migrated_from_root_v1"), "1")
            finally:
                store.close()
            self.assertFalse((src / "smart_shutdown_history.db").exists())

    def test_corrupt_legacy_db_quarantined_without_crash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / "src", Path(tmp) / "dst"
            src.mkdir()
            garbage = b"NOT_A_VALID_SQLITE_DB" * 8
            src_db = src / "smart_shutdown_history.db"
            src_db.write_bytes(garbage)
            Path(f"{src_db}-wal").write_bytes(b"bad_wal")
            Path(f"{src_db}-shm").write_bytes(b"bad_shm")
            save_json_dict_atomic(src / "smart_shutdown_settings.json", {"master_shutdown_timer_min": 20})

            res = migrate_legacy_root_data(src_dir=src, dst_dir=dst)
            self.assertEqual(res["db_status"], "quarantined")
            quarantined = list(src.glob("smart_shutdown_history.db.corrupt.*"))
            self.assertEqual(len(quarantined), 1)
            self.assertEqual(quarantined[0].read_bytes(), garbage)
            self.assertFalse((dst / "smart_shutdown_history.db").exists())
            self.assertEqual(load_settings_dict(dst / "smart_shutdown_settings.json")["master_shutdown_timer_min"], 20)

    def test_atomic_settings_migration_bak_recovery_and_preserve_existing_dst(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / "src", Path(tmp) / "dst"
            src.mkdir()
            save_json_dict_atomic(src / "smart_shutdown_settings.json", {"user_inactivity_sec": 90})
            (src / "smart_shutdown_settings.json").write_text("{corrupt", encoding="utf-8")
            save_json_dict_atomic(src / "sentinel_settings.json", {"master_shutdown_timer_min": 25})

            res = migrate_legacy_root_data(src_dir=src, dst_dir=dst)
            self.assertIn("smart_shutdown_settings.json", res["settings_migrated"])
            self.assertIn("sentinel_settings.json", res["settings_migrated"])
            self.assertEqual(load_settings_dict(dst / "smart_shutdown_settings.json")["user_inactivity_sec"], 90)
            self.assertTrue((dst / "smart_shutdown_settings.json.bak").exists())
            self.assertFalse((src / "smart_shutdown_settings.json").exists())
            self.assertFalse((src / "smart_shutdown_settings.json.bak").exists())

            save_json_dict_atomic(src / "smart_shutdown_settings.json", {"user_inactivity_sec": 15})
            save_json_dict_atomic(dst / "smart_shutdown_settings.json", {"user_inactivity_sec": 180})
            migrate_legacy_root_data(src_dir=src, dst_dir=dst)
            self.assertEqual(load_settings_dict(dst / "smart_shutdown_settings.json")["user_inactivity_sec"], 180)
            self.assertFalse((src / "smart_shutdown_settings.json").exists())


class TestInstanceLockAndRule28Budgets(unittest.TestCase):
    """Verify multi-lock takeover, data/ mkdir, and Phase 1 Rule 28 + BOM compliance."""

    def test_acquire_single_instance_lock_creates_dir_and_cleans_legacy_locks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            new_lock = root / "data" / "smart_shutdown.lock"
            old_lock = root / "smart_shutdown.lock"
            auto_lock = root / "auto_shutdown.lock"
            old_lock.write_text("424242", encoding="utf-8")
            auto_lock.write_text("434343", encoding="utf-8")

            with patch.object(instance_lock, "LOCK_FILE", new_lock), patch.object(
                instance_lock, "LEGACY_ROOT_LOCK_FILE", old_lock
            ), patch.object(instance_lock, "LEGACY_ROOT_AUTO_LOCK_FILE", auto_lock), patch(
                "core.instance_lock.get_ancestor_process_ids", return_value=set()
            ), patch("core.instance_lock._is_smart_shutdown_pid", return_value=True), patch(
                "core.instance_lock.subprocess.run", return_value=SimpleNamespace(returncode=0, stderr="")
            ) as mock_run, patch("core.instance_lock._wait_for_pid_exit", return_value=True):
                instance_lock.acquire_single_instance_lock()
                self.assertEqual(mock_run.call_count, 2)
                self.assertTrue(new_lock.parent.is_dir())
                self.assertEqual(new_lock.read_text(encoding="utf-8").strip(), str(os.getpid()))
                self.assertFalse(old_lock.exists())
                self.assertFalse(auto_lock.exists())
                instance_lock.release_single_instance_lock()
                self.assertFalse(new_lock.exists())

    def test_phase1_rule28_bom_ast_and_batch_crlf(self) -> None:
        budgets = (
            ("core/paths.py", 100, 4096),
            ("core/instance_lock.py", 160, 6144),
            ("core/data_migration.py", 180, 8192),
            ("core/config.py", 260, 11264),
            ("core/__init__.py", 200, 16384),
            ("smart_shutdown.py", 360, 20480),
            ("scripts/06_cancel_or_exit_monitor.py", 200, 12288),
            ("tests/test_data_migration_and_paths.py", 500, 16384),
        )
        for rel, max_l, max_b in budgets:
            raw = (ROOT_DIR / rel).read_bytes()
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"), f"Missing BOM: {rel}")
            self.assertLess(len(raw), max_b, f"{rel} bytes={len(raw)}")
            src = raw.decode("utf-8-sig")
            self.assertLess(len(src.splitlines()), max_l, f"{rel} lines={len(src.splitlines())}")
            for node in ast.walk(ast.parse(src)):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    self.assertLessEqual((node.end_lineno or node.lineno) - node.lineno + 1, 50, f"{rel}:{node.name}")
                    self.assertLessEqual(_ast_depth(node), 4, f"{rel}:{node.name}")
                    self.assertLessEqual(len(node.args.args) + len(node.args.kwonlyargs), 4, f"{rel}:{node.name}")
        bat = (ROOT_DIR / "launchers/06_Cancel_or_Exit_Monitor.bat").read_bytes()
        self.assertFalse(bat.startswith(b"\xef\xbb\xbf"))
        self.assertIn(b"\r\n", bat)
        self.assertNotIn(b"\n", bat.replace(b"\r\n", b""))

    def test_smart_shutdown_main_orders_lock_then_migration_then_store(self) -> None:
        order = []
        fake_store = SimpleNamespace(begin_session=lambda **_kw: order.append("begin"), end_session=lambda *_a: order.append("end"))
        with tempfile.TemporaryDirectory() as tmp:
            try:
                with patch("smart_shutdown.acquire_single_instance_lock", side_effect=lambda **_kw: order.append("lock")), patch(
                    "smart_shutdown.migrate_legacy_root_data", side_effect=lambda **_kw: order.append("migrate")
                ), patch(
                    "smart_shutdown.get_runtime_history_store", side_effect=lambda **_kw: order.append("store") or fake_store
                ), patch(
                    "smart_shutdown._dispatch_combined_gui", side_effect=lambda *_a: order.append("gui") or 0
                ), patch("smart_shutdown.hide_console_window"), patch(
                    "sys.argv", ["smart_shutdown.py", "--gui", "--no-hide", "--log-file", str(Path(tmp) / "t.log")]
                ):
                    self.assertEqual(smart_shutdown.main(), 0)
            finally:
                log = logging.getLogger("SmartShutdown")
                for h in list(log.handlers):
                    h.close()
                log.handlers.clear()
        self.assertEqual(order, ["lock", "migrate", "store", "begin", "gui", "end"])


if __name__ == "__main__":
    unittest.main()
