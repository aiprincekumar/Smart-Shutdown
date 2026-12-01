# -*- coding: utf-8 -*-
"""
core.instance_lock: Win32 Toolhelp32 hierarchy and single-instance lock.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import atexit, ctypes, os, subprocess, time
from ctypes import wintypes
from pathlib import Path
from typing import List, Optional

from core.paths import LEGACY_ROOT_AUTO_LOCK_FILE, LEGACY_ROOT_LOCK_FILE, LOCK_FILE

_LAST_TERMINATED_PIDS: List[int] = []


class PROCESSENTRY32(ctypes.Structure):
    """Win32 Toolhelp32 entry."""
    _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", wintypes.LONG), ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_char * 260)]


def get_parent_process_id(pid: int) -> Optional[int]:
    """Retrieve parent PID via Toolhelp32."""
    try:
        k32 = ctypes.windll.kernel32
        snap = k32.CreateToolhelp32Snapshot(0x00000002, 0)
        if snap == -1: return None
        pe = PROCESSENTRY32(dwSize=ctypes.sizeof(PROCESSENTRY32))
        ppid, ok = None, bool(k32.Process32First(snap, ctypes.byref(pe)))
        while ok:
            if pe.th32ProcessID == pid: ppid = pe.th32ParentProcessID; break
            ok = bool(k32.Process32Next(snap, ctypes.byref(pe)))
        k32.CloseHandle(snap)
        return ppid
    except Exception: return None


def get_ancestor_process_ids(pid: int) -> set:
    """Retrieve ancestor PIDs up to kernel roots."""
    ancestors, curr = set(), pid
    while curr:
        parent = get_parent_process_id(curr)
        if not parent or parent in ancestors or parent in (0, 4): break
        ancestors.add(parent); curr = parent
    return ancestors


def _read_lock_pid(lock_path: Optional[Path] = None, logger=None) -> Optional[int]:
    """Read numeric PID from lock_path."""
    target = Path(lock_path) if lock_path is not None else LOCK_FILE
    if not target.exists(): return None
    try:
        raw = target.read_text(encoding="utf-8").strip()
        return int(raw) if raw.isdigit() else None
    except Exception as exc:
        if logger: logger.debug(f"[SINGLE_INSTANCE] Lock read error: {exc}")
        return None


def _is_smart_shutdown_pid(pid: int) -> bool:
    """Return True if PID belongs to Python/Smart Shutdown."""
    try:
        import psutil
        proc = psutil.Process(pid)
        name = (proc.name() or "").lower()
    except ImportError: return True
    except Exception as exc: return exc.__class__.__name__ != "NoSuchProcess"
    if name.startswith("python") or "smart_shutdown" in name or "smartshutdown" in name: return True
    try:
        cmd = " ".join(proc.cmdline() or ()).lower()
        return "smart_shutdown" in cmd or "smartshutdown" in cmd
    except Exception: return False


def _wait_for_pid_exit(pid: int, timeout: float = 1.0) -> bool:
    """Wait up to timeout for PID exit."""
    try: import psutil
    except ImportError: time.sleep(min(0.2, max(0.0, timeout))); return True
    deadline = time.monotonic() + max(0.0, timeout)
    while time.monotonic() < deadline:
        if not psutil.pid_exists(pid): return True
        time.sleep(0.05)
    return not psutil.pid_exists(pid)


def _terminate_stale_instance(old_pid: int, my_pid: int, ancestors: set, logger=None) -> None:
    """Terminate older instance unless self, kernel, or ancestor."""
    if old_pid == my_pid or old_pid <= 4 or old_pid in ancestors or not _is_smart_shutdown_pid(old_pid): return
    try:
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        res = subprocess.run(["taskkill", "/F", "/PID", str(old_pid)], capture_output=True, text=True, creationflags=flags)
        if res.returncode == 0:
            if old_pid not in _LAST_TERMINATED_PIDS: _LAST_TERMINATED_PIDS.append(old_pid)
            if logger: logger.info(f"[SINGLE_INSTANCE] Terminated previous PID {old_pid}")
    except Exception as exc:
        if logger: logger.debug(f"[SINGLE_INSTANCE] Kill PID {old_pid} error: {exc}")
    _wait_for_pid_exit(old_pid, timeout=1.0)


def _cleanup_candidate_lock(lock_path: Path, my_pid: int, ancestors: set, logger=None) -> None:
    """Stop stale owner and unlink legacy root locks."""
    old_pid = _read_lock_pid(lock_path, logger=logger)
    if old_pid is not None: _terminate_stale_instance(old_pid, my_pid, ancestors, logger=logger)
    if lock_path != LOCK_FILE and lock_path.exists():
        try: lock_path.unlink(missing_ok=True)
        except OSError: pass


def get_last_terminated_pids() -> List[int]:
    """Return copy of stale PIDs terminated during last lock acquisition."""
    return list(_LAST_TERMINATED_PIDS)


def acquire_single_instance_lock(logger=None) -> None:
    """Ensure single instance across data/ and legacy root lock files."""
    _LAST_TERMINATED_PIDS.clear()
    my_pid, ancestors = os.getpid(), get_ancestor_process_ids(os.getpid())
    for candidate in (LOCK_FILE, LEGACY_ROOT_LOCK_FILE, LEGACY_ROOT_AUTO_LOCK_FILE):
        _cleanup_candidate_lock(candidate, my_pid, ancestors, logger=logger)
    try:
        LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
        LOCK_FILE.write_text(str(my_pid), encoding="utf-8")
        if logger: logger.debug(f"[SINGLE_INSTANCE] Acquired lock PID {my_pid}")
    except Exception as exc:
        if logger: logger.warning(f"[SINGLE_INSTANCE] Write lock error: {exc}")
    atexit.register(release_single_instance_lock, logger=logger)


def release_single_instance_lock(logger=None) -> None:
    """Release LOCK_FILE upon exit if owned by current PID."""
    _LAST_TERMINATED_PIDS.clear()
    try:
        if LOCK_FILE.exists() and LOCK_FILE.read_text(encoding="utf-8").strip() == str(os.getpid()):
            LOCK_FILE.unlink(missing_ok=True)
            if logger: logger.debug(f"[SINGLE_INSTANCE] Released lock PID {os.getpid()}")
    except Exception: pass
