# -*- coding: utf-8 -*-
"""
tests.test_audit_security_fixes: Regression tests for Win32 handles, fail-closed PID checks,
OS mutex backing, PID-reuse TOCTOU hardening, and System32 executable resolution.
"""

import ctypes
import importlib.util
import logging
import os
import sys
import tempfile
import unittest
from ctypes import wintypes
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import core.instance_lock as instance_lock
import core.killer as killer
import core.shutdown as shutdown
import core.shutdown_dispatcher as shutdown_dispatcher
import core.startup as startup


def _load_script_06():
    spec = importlib.util.spec_from_file_location(
        "test_s06_sec", ROOT_DIR / "scripts" / "06_cancel_or_exit_monitor.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestInstanceLockSecurity(unittest.TestCase):
    """Verify Toolhelp32 ctypes signatures, fail-closed PID check, OS mutex, and System32 taskkill."""

    def test_toolhelp32_signatures_and_invalid_handle(self) -> None:
        ppid = instance_lock.get_parent_process_id(os.getpid())
        self.assertIsInstance(ppid, int)
        k32 = ctypes.windll.kernel32
        self.assertEqual(k32.CreateToolhelp32Snapshot.restype, wintypes.HANDLE)
        self.assertEqual(k32.CreateToolhelp32Snapshot.argtypes, [wintypes.DWORD, wintypes.DWORD])
        self.assertEqual(k32.Process32First.restype, wintypes.BOOL)
        self.assertEqual(k32.Process32Next.restype, wintypes.BOOL)
        self.assertEqual(k32.CloseHandle.restype, wintypes.BOOL)

        with patch.object(k32, "CreateToolhelp32Snapshot", return_value=instance_lock._INVALID_HANDLE):
            self.assertIsNone(instance_lock.get_parent_process_id(os.getpid()))

    def test_is_smart_shutdown_pid_fails_closed(self) -> None:
        import psutil

        with patch.dict(sys.modules, {"psutil": None}):
            self.assertFalse(instance_lock._is_smart_shutdown_pid(12345))
        with patch("psutil.Process", side_effect=psutil.NoSuchProcess(12345)):
            self.assertFalse(instance_lock._is_smart_shutdown_pid(12345))
        with patch("psutil.Process", side_effect=psutil.AccessDenied(12345)):
            self.assertFalse(instance_lock._is_smart_shutdown_pid(12345))
        fake_notepad = SimpleNamespace(name=lambda: "notepad.exe", cmdline=lambda: ["notepad.exe"])
        with patch("psutil.Process", return_value=fake_notepad):
            self.assertFalse(instance_lock._is_smart_shutdown_pid(12345))
        fake_py = SimpleNamespace(name=lambda: "python.exe", cmdline=lambda: ["python.exe", "smart_shutdown.py"])
        with patch("psutil.Process", return_value=fake_py):
            self.assertTrue(instance_lock._is_smart_shutdown_pid(12345))

    def test_acquire_and_release_os_mutex_and_system32_taskkill(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            lk = tmp_dir / "smart_shutdown.lock"
            lk.write_text("99991", encoding="utf-8")
            with patch.object(instance_lock, "LOCK_FILE", lk), patch.object(
                instance_lock, "LEGACY_ROOT_LOCK_FILE", tmp_dir / "l1.lock"
            ), patch.object(instance_lock, "LEGACY_ROOT_AUTO_LOCK_FILE", tmp_dir / "l2.lock"), patch(
                "core.instance_lock.atexit.register"
            ), patch("core.instance_lock.get_ancestor_process_ids", return_value=set()), patch(
                "core.instance_lock._is_smart_shutdown_pid", return_value=True
            ), patch("core.instance_lock._wait_for_pid_exit", return_value=True), patch(
                "core.instance_lock.subprocess.run", return_value=SimpleNamespace(returncode=0, stderr="")
            ) as mock_run:
                instance_lock.acquire_single_instance_lock()
                self.assertIsNotNone(instance_lock._MUTEX_HANDLE)
                cmd = mock_run.call_args.args[0]
                self.assertTrue(cmd[0].lower().endswith(r"\system32\taskkill.exe"))
                instance_lock.release_single_instance_lock()
                self.assertIsNone(instance_lock._MUTEX_HANDLE)


class TestScript06AndSystem32Paths(unittest.TestCase):
    """Verify script 06 PID identity verification and System32 executable resolution."""

    def test_script_06_refuses_non_smart_shutdown_pid_and_uses_system32(self) -> None:
        s06 = _load_script_06()
        log = logging.getLogger("test.s06.sec")
        with tempfile.TemporaryDirectory() as tmp:
            lk = Path(tmp) / "smart_shutdown.lock"
            lk.write_text("44444", encoding="utf-8")
            fake_notepad = SimpleNamespace(name=lambda: "notepad.exe", cmdline=lambda: ["notepad.exe"])
            with patch.object(s06, "get_ancestor_process_ids", return_value=set()), patch(
                "psutil.Process", return_value=fake_notepad
            ), patch("subprocess.run") as mock_run:
                cleaned, kpid = s06._cleanup_lock_file(lk, "data/smart_shutdown.lock", True, log)
                self.assertTrue(cleaned)
                self.assertIsNone(kpid)
                mock_run.assert_not_called()

            lk.write_text("44445", encoding="utf-8")
            fake_py = SimpleNamespace(name=lambda: "python.exe", cmdline=lambda: ["python.exe", "smart_shutdown.py"])
            with patch.object(s06, "get_ancestor_process_ids", return_value=set()), patch(
                "psutil.Process", return_value=fake_py
            ), patch("subprocess.run", return_value=SimpleNamespace(returncode=0)) as mock_run:
                cleaned, kpid = s06._cleanup_lock_file(lk, "data/smart_shutdown.lock", True, log)
                self.assertTrue(cleaned)
                self.assertEqual(kpid, 44445)
                self.assertTrue(mock_run.call_args.args[0][0].lower().endswith(r"\system32\taskkill.exe"))

            with patch("subprocess.run", return_value=SimpleNamespace(returncode=0)) as mock_abort:
                self.assertEqual(s06._abort_windows_shutdown(log), 0)
                self.assertTrue(mock_abort.call_args.args[0][0].lower().endswith(r"\system32\shutdown.exe"))

    def test_killer_pid_reuse_guard_and_system32_paths(self) -> None:
        log = logging.getLogger("test.killer.sec")
        csv_out = (
            '"Image Name","PID","Session Name","Session#","Mem Usage","Status","User Name","CPU Time","Window Title"\n'
            '"notepad.exe","5555","Console","1","12,000 K","Running","U","0:00:01","Doc.txt"\n'
        )
        with patch("core.killer.subprocess.check_output", return_value=csv_out) as mock_co, patch(
            "core.killer._capture_create_time", return_value=1000.0
        ):
            cands = killer._collect_close_candidates(set(), log)
        self.assertEqual(len(cands), 1)
        self.assertTrue(mock_co.call_args.args[0][0].lower().endswith(r"\system32\tasklist.exe"))

        reused_proc = SimpleNamespace(name=lambda: "svchost.exe", create_time=lambda: 2000.0)
        with patch("psutil.Process", return_value=reused_proc), patch("core.killer.subprocess.run") as mock_run:
            killed = killer._kill_layer_three_pids(cands, set(), log)
            self.assertEqual(killed, [])
            mock_run.assert_not_called()

        same_proc = SimpleNamespace(name=lambda: "notepad.exe", create_time=lambda: 1000.0)
        with patch("psutil.Process", return_value=same_proc), patch(
            "core.killer.subprocess.run", return_value=SimpleNamespace(returncode=0)
        ) as mock_run:
            killed = killer._kill_layer_three_pids(cands, set(), log)
            self.assertEqual(len(killed), 1)
            self.assertTrue(mock_run.call_args.args[0][0].lower().endswith(r"\system32\taskkill.exe"))

        with patch("core.killer.subprocess.run", return_value=SimpleNamespace(returncode=0, stderr="")) as mock_ps:
            killer._kill_layer_two_powershell(set(), log)
            self.assertTrue(
                mock_ps.call_args.args[0][0].lower().endswith(r"\system32\windowspowershell\v1.0\powershell.exe")
            )

    def test_startup_shutdown_and_dispatcher_system32_resolution(self) -> None:
        log = logging.getLogger("test.sys32.sec")
        with tempfile.TemporaryDirectory() as tmp:
            lnk = Path(tmp) / "Smart_Shutdown.lnk"
            lnk.write_text("stub", encoding="utf-8")
            with patch("core.startup.get_startup_shortcut_path", return_value=lnk), patch(
                "core.startup.subprocess.run", return_value=SimpleNamespace(returncode=1, stdout="", stderr="")
            ) as mock_ps:
                startup.startup_matches_settings(startup.StartupShortcutOptions())
                self.assertTrue(
                    mock_ps.call_args.args[0][0].lower().endswith(r"\system32\windowspowershell\v1.0\powershell.exe")
                )

        with patch("core.shutdown.subprocess.run", return_value=SimpleNamespace(returncode=0)) as mock_sd:
            self.assertTrue(shutdown.execute_system_shutdown(dry_run=False, logger=log))
            self.assertTrue(mock_sd.call_args.args[0][0].lower().endswith(r"\system32\shutdown.exe"))

        with patch("core.shutdown_dispatcher.subprocess.run", return_value=SimpleNamespace(returncode=0)) as mock_disp:
            self.assertTrue(shutdown_dispatcher.execute_shutdown(dry_run=False, delay_seconds=0, logger=log))
            self.assertEqual(mock_disp.call_args.args[0], ["shutdown.exe", "/s", "/t", "0"])
            self.assertTrue(mock_disp.call_args.kwargs["executable"].lower().endswith(r"\system32\shutdown.exe"))
            self.assertTrue(shutdown_dispatcher.abort_shutdown(dry_run=False, logger=log))
            self.assertTrue(mock_disp.call_args.kwargs["executable"].lower().endswith(r"\system32\shutdown.exe"))


class TestWave2SecurityAndPowerFixes(unittest.TestCase):
    """Wave 2 regression tests: C-03, H-01, H-05, H-06, C-02."""

    def test_c03_python_exe_without_smart_shutdown_cmdline_rejected(self) -> None:
        other_py = SimpleNamespace(name=lambda: "python.exe", cmdline=lambda: ["python.exe", "other_app.py"])
        with patch("psutil.Process", return_value=other_py):
            self.assertFalse(instance_lock._is_smart_shutdown_pid(12345))
        compiled = SimpleNamespace(name=lambda: "SmartShutdown.exe", cmdline=lambda: ["SmartShutdown.exe"])
        with patch("psutil.Process", return_value=compiled):
            self.assertTrue(instance_lock._is_smart_shutdown_pid(12345))

    def test_h01_unknown_target_action_rejected_and_safe_sleep_fallback(self) -> None:
        log = logging.getLogger("test.h01.sec")
        with patch("core.shutdown_dispatcher.subprocess.run") as mock_run:
            self.assertFalse(shutdown_dispatcher.execute_shutdown(dry_run=False, target_action="Reboot", logger=log))
            self.assertFalse(shutdown_dispatcher.execute_shutdown(dry_run=False, target_action="", logger=log))
            mock_run.assert_not_called()

        with patch.object(ctypes.windll.powrprof, "SetSuspendState", side_effect=OSError("fail")), patch(
            "core.shutdown_dispatcher.subprocess.run", return_value=SimpleNamespace(returncode=0)
        ) as mock_ps:
            self.assertTrue(shutdown_dispatcher._dispatch_suspend(hibernate=False, log=log))
            cmd = mock_ps.call_args.args[0]
            self.assertTrue(cmd[0].lower().endswith(r"\system32\windowspowershell\v1.0\powershell.exe"))
            self.assertNotIn("rundll32", cmd[0].lower())

    def test_h05_monitor_power_uses_send_message_timeout_w(self) -> None:
        import core.monitor_power as monitor_power

        with patch.object(monitor_power, "MONITOR_DPMS_ENABLED", True), patch.object(
            monitor_power.time, "sleep"
        ), patch.object(ctypes.windll.user32, "SendMessageTimeoutW", return_value=1) as mock_smt:
            self.assertTrue(monitor_power.toggle_monitor_power_off(settle_delay_sec=0))
            mock_smt.assert_called_once()
            args = mock_smt.call_args.args
            self.assertEqual(args[:6], (monitor_power.HWND_BROADCAST, monitor_power.WM_SYSCOMMAND, monitor_power.SC_MONITORPOWER, monitor_power.MONITOR_OFF, monitor_power.SMTO_ABORTIFHUNG, monitor_power.DPMS_TIMEOUT_MS))

    def test_h06_killer_layer2_whitelist_and_layer12_telemetry(self) -> None:
        log = logging.getLogger("test.h06.sec")
        with patch("core.killer.subprocess.run", return_value=SimpleNamespace(returncode=0, stderr="")) as mock_ps:
            killer._kill_layer_two_powershell(set(), log, app_targets={"Google Chrome": False, "AntiGravity": False}, close_antigravity=False)
            ps_cmd = mock_ps.call_args.args[0][-1]
            self.assertIn("'svchost'", ps_cmd)
            self.assertIn("'chrome'", ps_cmd)
            self.assertIn("'antigravity'", ps_cmd)

        cands = [{"pid": 7777, "name": "notepad.exe", "title": "Doc", "reason": "Test", "create_time": 100.0}]
        with patch("core.killer._was_terminated_earlier", return_value=True):
            killed = killer._kill_layer_three_pids(cands, set(), log)
            self.assertEqual(len(killed), 1)
            self.assertEqual(killed[0]["pid"], 7777)

    def test_c02_dashboard_actions_execution_state_argtypes_and_single_thread(self) -> None:
        import threading
        import core.dashboard_actions as da

        seen_threads = []
        fake_fn = MagicMock(side_effect=lambda flags: seen_threads.append((threading.get_ident(), flags)) or 1)
        fake_windll = SimpleNamespace(kernel32=SimpleNamespace(SetThreadExecutionState=fake_fn))
        with patch.object(da.ctypes, "windll", fake_windll), patch.object(
            da, "_is_running_under_test", return_value=False
        ), patch.object(da, "KEEP_AWAKE_ENABLED", True):
            self.assertTrue(da.set_keep_awake_execution_state(True))
            self.assertTrue(da.set_keep_awake_execution_state(False))
        self.assertEqual(fake_fn.argtypes, [ctypes.c_uint32])
        self.assertEqual(fake_fn.restype, ctypes.c_uint32)
        self.assertEqual(len(seen_threads), 2)
        self.assertEqual(seen_threads[0][0], seen_threads[1][0])
        self.assertEqual(seen_threads[1][1], da.ES_CONTINUOUS)


if __name__ == "__main__":
    unittest.main()
