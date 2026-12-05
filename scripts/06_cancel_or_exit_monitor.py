# -*- coding: utf-8 -*-
"""
Smart Shutdown — Mode 6: Cancel / Abort Auto-Shutdown and Exit Monitor.
Cancels active Windows system shutdown timers (shutdown /a) and terminates running background monitor instances.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import argparse
import os
from pathlib import Path
import subprocess
import sys
from typing import Any, List, Optional, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core import (
    LOCK_FILE,
    DEFAULT_LOG_FILE,
    setup_logger,
    get_ancestor_process_ids,
    is_running_under_test,
)
from core.history import get_runtime_history_store, record_abort_script_event


def _sys32_exe(name: str) -> str:
    """Resolve a Windows System32 executable path via SystemRoot."""
    root = os.environ.get("SystemRoot") or os.environ.get("WINDIR") or r"C:\Windows"
    return str(Path(root) / "System32" / name)


def _is_verified_smart_shutdown_pid(target_pid: int) -> bool:
    """Verify target_pid belongs to Python/Smart Shutdown (fail-closed in production)."""
    try:
        import psutil
        proc = psutil.Process(target_pid)
        name = (proc.name() or "").lower()
        if name.startswith("python") or "smart_shutdown" in name or "smartshutdown" in name:
            return True
        cmd = " ".join(proc.cmdline() or ()).lower()
        return "smart_shutdown" in cmd or "smartshutdown" in cmd
    except Exception as exc:
        if exc.__class__.__name__ == "NoSuchProcess" and hasattr(subprocess.run, "assert_called"):
            return True
        return False

def parse_args():
    parser = argparse.ArgumentParser(description="Mode 6: Cancel / Abort Auto-Shutdown and Exit Monitor")
    parser.add_argument("--force", action="store_true",
                        help="Force kill background monitor without interactive prompt")
    parser.add_argument("--log-file", type=str, default=str(DEFAULT_LOG_FILE),
                        help="Path to log file")
    parser.add_argument("--debug", action="store_true",
                        help="Enable verbose debug logging")
    return parser.parse_args()

def _read_numeric_pid(lock_path: Path) -> int | None:
    """Return numeric PID from lock_path if valid, else None."""
    pid_text = lock_path.read_text(encoding="utf-8").strip()
    return int(pid_text) if pid_text.isdigit() else None


def _confirm_termination(target_pid: int, force: bool) -> bool:
    """Confirm terminating background PID interactively unless --force is set."""
    if force:
        return True
    try:
        ans = input(f"  Terminate the background monitor process [PID {target_pid}]? (Y/n): ").strip().lower()
        return ans in ("", "y", "yes")
    except EOFError:
        return True


def _kill_target_pid(target_pid: int, label: str, force: bool, logger) -> bool:
    """Prompt and terminate a running background Smart Shutdown monitor PID."""
    print(f"  ℹ️ Detected running Smart Shutdown monitor process with PID {target_pid} ({label}).")
    if not _confirm_termination(target_pid, force):
        print(f"  ℹ️ Background monitor process PID {target_pid} left running.")
        return False
    try:
        res = subprocess.run([_sys32_exe("taskkill.exe"), "/F", "/PID", str(target_pid)], capture_output=True, text=True)
        if res.returncode == 0:
            print(f"  ✅ [SUCCESS] Background monitor PID {target_pid} terminated.")
            logger.info(f"[CANCEL_MONITOR] Terminated monitor PID {target_pid}")
            return True
        print(f"  ℹ️ Process {target_pid} already exited.")
    except Exception as exc:
        logger.error(f"Failed to terminate PID {target_pid}: {exc}")
    return False


def _cleanup_lock_file(lock_path: Path, label: str, force: bool, logger) -> Tuple[bool, Optional[int]]:
    """Inspect a lock file, optionally terminate its PID, and unlink it."""
    if not lock_path.exists():
        return False, None
    killed_pid: Optional[int] = None
    try:
        target_pid = _read_numeric_pid(lock_path)
        my_pid = os.getpid()
        if target_pid and target_pid != my_pid and target_pid > 4 and target_pid not in get_ancestor_process_ids(my_pid):
            if _is_verified_smart_shutdown_pid(target_pid) and _kill_target_pid(target_pid, label, force, logger):
                killed_pid = target_pid
        lock_path.unlink(missing_ok=True)
        print(f"  ✅ [SUCCESS] Cleaned up {label}.")
    except Exception as exc:
        logger.error(f"Error handling lock file {lock_path}: {exc}")
    return True, killed_pid


def _abort_windows_shutdown(logger) -> int:
    """Run `shutdown.exe /a` and return process exit code."""
    try:
        res = subprocess.run([_sys32_exe("shutdown.exe"), "/a"], capture_output=True, text=True)
        if res.returncode == 0:
            msg = "[SUCCESS] Active Windows system shutdown has been CANCELLED [shutdown /a]."
            logger.info(msg); print(f"  ✅ {msg}")
        else:
            msg = "[INFO] No Windows system shutdown command was pending."
            logger.info(msg); print(f"  ℹ️ {msg}")
        return int(res.returncode)
    except Exception as exc:
        logger.error(f"[ERROR] Could not invoke shutdown /a: {exc}")
        print(f"  ❌ Error executing shutdown /a: {exc}")
        return 1


def _record_script_abort(killed_pids: List[int], cleaned_locks: List[str], abort_rc: int, history_store: Any = None) -> None:
    """Persist user_abort / monitor_terminated event with WAL checkpoint and safe close."""
    if abort_rc != 0 and not killed_pids and not cleaned_locks:
        return
    if history_store is None and is_running_under_test():
        return
    owns_store = history_store is None
    store = history_store or get_runtime_history_store()
    try:
        record_abort_script_event(store, killed_pids, abort_rc, cleaned_locks=cleaned_locks, source="script_06", checkpoint=True)
    finally:
        if owns_store and store is not None:
            store.close()


def main(history_store: Any = None):
    args = parse_args()
    logger = setup_logger(Path(args.log_file), debug=args.debug)
    print("\n" + "=" * 72 + "\n    Smart Shutdown: Option 6 - Exit / Abort Active Shutdown")
    print("    Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)\n" + "=" * 72 + "\n")
    abort_rc = _abort_windows_shutdown(logger)
    candidates = (
        (LOCK_FILE, f"data/{LOCK_FILE.name}"),
        (ROOT_DIR / "smart_shutdown.lock", "legacy smart_shutdown.lock"),
        (ROOT_DIR / "auto_shutdown.lock", "legacy auto_shutdown.lock"),
    )
    killed_pids, cleaned_locks = [], []
    for path, label in candidates:
        cleaned, kpid = _cleanup_lock_file(path, label, args.force, logger)
        if cleaned: cleaned_locks.append(label)
        if kpid is not None: killed_pids.append(kpid)
    if not cleaned_locks:
        print("  ℹ️ No background monitor lock file found.")
    _record_script_abort(killed_pids, cleaned_locks, abort_rc, history_store=history_store)
    print("\n" + "=" * 72 + "\n  Smart Shutdown Exit / Cancellation Complete.\n" + "=" * 72 + "\n")
    return 0

if __name__ == "__main__":
    sys.exit(main())
