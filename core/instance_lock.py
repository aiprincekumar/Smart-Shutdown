# -*- coding: utf-8 -*-
"""core.instance_lock: Win32 Toolhelp32 and single-instance lock."""

import atexit, ctypes, os, subprocess, time, zlib
from ctypes import wintypes as w
from pathlib import Path
from typing import List, Optional
from core.paths import LEGACY_ROOT_AUTO_LOCK_FILE, LEGACY_ROOT_LOCK_FILE, LOCK_FILE

_KILLED: List[int] = []
_MUTEX_HANDLE: Optional[int] = None
_INVALID_HANDLE = ctypes.c_void_p(-1).value
_D, _H, _B = w.DWORD, w.HANDLE, w.BOOL

class PROCESSENTRY32(ctypes.Structure):
    """Toolhelp32 entry."""
    _fields_ = [("dwSize", _D), ("cntUsage", _D), ("th32ProcessID", _D), ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", _D), ("cntThreads", _D), ("th32ParentProcessID", _D), ("pcPriClassBase", w.LONG), ("dwFlags", _D), ("szExeFile", ctypes.c_char * 260)]

def get_parent_process_id(pid: int) -> Optional[int]:
    """Get parent PID."""
    try:
        k32, p = ctypes.windll.kernel32, ctypes.POINTER(PROCESSENTRY32)
        k32.CreateToolhelp32Snapshot.argtypes, k32.CreateToolhelp32Snapshot.restype = [_D, _D], _H
        for fn in (k32.Process32First, k32.Process32Next): fn.argtypes, fn.restype = [_H, p], _B
        k32.CloseHandle.argtypes, k32.CloseHandle.restype = [_H], _B
        snap = k32.CreateToolhelp32Snapshot(2, 0)
        if not snap or snap == _INVALID_HANDLE: return None
        try:
            pe = PROCESSENTRY32(dwSize=ctypes.sizeof(PROCESSENTRY32))
            ppid, ok = None, bool(k32.Process32First(snap, ctypes.byref(pe)))
            while ok:
                if pe.th32ProcessID == pid: ppid = pe.th32ParentProcessID; break
                ok = bool(k32.Process32Next(snap, ctypes.byref(pe)))
            return ppid
        finally: k32.CloseHandle(snap)
    except Exception: return None

def get_ancestor_process_ids(pid: int) -> set:
    """Get ancestor PIDs."""
    anc, cur = set(), pid
    while cur:
        p = get_parent_process_id(cur)
        if not p or p in anc or p in (0, 4): break
        anc.add(p); cur = p
    return anc

def _read_lock_pid(lp: Optional[Path] = None, logger=None) -> Optional[int]:
    """Read lock PID."""
    t = Path(lp) if lp is not None else LOCK_FILE
    if not t.exists(): return None
    try:
        s = t.read_text().strip()
        return int(s) if s.isdigit() else None
    except Exception: return None

def _is_smart_shutdown_pid(pid: int) -> bool:
    """Verify Smart Shutdown PID."""
    try:
        import psutil
        p = psutil.Process(pid); n = (p.name() or "").lower()
    except Exception: return False
    if "smart_shutdown" in n or "smartshutdown" in n: return True
    try:
        c = " ".join(p.cmdline() or ()).lower()
        return "smart_shutdown" in c or "smartshutdown" in c
    except Exception: return False

def _wait_for_pid_exit(pid: int, timeout: float = 1.0) -> bool:
    """Wait for PID exit."""
    try: import psutil
    except ImportError: time.sleep(min(0.2, max(0.0, timeout))); return True
    dl = time.monotonic() + max(0.0, timeout)
    while time.monotonic() < dl:
        if not psutil.pid_exists(pid): return True
        time.sleep(0.05)
    return not psutil.pid_exists(pid)

def _terminate_stale_instance(old_pid: int, my_pid: int, anc: set, logger=None) -> None:
    """Kill stale PID."""
    if old_pid == my_pid or old_pid <= 4 or old_pid in anc or not _is_smart_shutdown_pid(old_pid): return
    try:
        tk = str(Path(os.environ.get("SystemRoot") or r"C:\Windows") / "System32" / "taskkill.exe")
        r = subprocess.run([tk, "/F", "/PID", str(old_pid)], capture_output=True, text=True, creationflags=0x08000000 if os.name == "nt" else 0)
        if r.returncode == 0:
            if old_pid not in _KILLED: _KILLED.append(old_pid)
            if logger: logger.info(f"Killed PID {old_pid}")
    except Exception as e:
        if logger: logger.debug(f"Kill {old_pid}: {e}")
    _wait_for_pid_exit(old_pid, 1.0)

def _cleanup_candidate_lock(lp: Path, my_pid: int, anc: set, logger=None) -> None:
    """Clean stale lock."""
    old = _read_lock_pid(lp, logger=logger)
    if old is not None: _terminate_stale_instance(old, my_pid, anc, logger=logger)
    if lp != LOCK_FILE and lp.exists():
        try: lp.unlink(missing_ok=True)
        except OSError: pass

def get_last_terminated_pids() -> List[int]:
    """Return killed PIDs."""
    return list(_KILLED)

def _os_mutex(acq: bool, lp: Optional[Path] = None) -> None:
    """Win32 mutex."""
    global _MUTEX_HANDLE
    if os.name != "nt": return
    try:
        k = ctypes.windll.kernel32
        if acq and _MUTEX_HANDLE is None and lp is not None:
            k.CreateMutexW.argtypes, k.CreateMutexW.restype = [w.LPVOID, _B, w.LPCWSTR], _H
            _MUTEX_HANDLE = k.CreateMutexW(None, False, f"Local\\SS_{zlib.crc32(str(lp).lower().encode()):08x}") or None
        elif not acq and _MUTEX_HANDLE is not None:
            k.CloseHandle.argtypes, k.CloseHandle.restype = [_H], _B
            k.CloseHandle(_MUTEX_HANDLE); _MUTEX_HANDLE = None
    except Exception:
        if not acq: _MUTEX_HANDLE = None

def acquire_single_instance_lock(logger=None) -> None:
    """Acquire single-instance lock."""
    _KILLED.clear()
    pid, anc = os.getpid(), get_ancestor_process_ids(os.getpid())
    for c in (LOCK_FILE, LEGACY_ROOT_LOCK_FILE, LEGACY_ROOT_AUTO_LOCK_FILE): _cleanup_candidate_lock(c, pid, anc, logger=logger)
    _os_mutex(True, LOCK_FILE)
    try:
        LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
        LOCK_FILE.write_text(str(pid))
        if logger: logger.debug(f"Locked PID {pid}")
    except Exception: pass
    atexit.register(release_single_instance_lock, logger=logger)

def release_single_instance_lock(logger=None) -> None:
    """Release single-instance lock."""
    _KILLED.clear(); _os_mutex(False)
    try:
        if LOCK_FILE.exists() and LOCK_FILE.read_text().strip() == str(os.getpid()):
            LOCK_FILE.unlink(missing_ok=True)
            if logger: logger.debug(f"Unlocked PID {os.getpid()}")
    except Exception: pass
