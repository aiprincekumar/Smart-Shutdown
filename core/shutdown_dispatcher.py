# -*- coding: utf-8 -*-
"""
core.shutdown_dispatcher: Windows power action execution and abort dispatcher.
Department 06 Backend & Systems Engineering / Department 02 Architecture Compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import ctypes
import logging
import os
import subprocess
from ctypes import wintypes
from pathlib import Path
from typing import Any, List, Optional, Tuple
from core.config import log_telemetry_event
from core.feature_registry import gate_feature_action

logger_instance = logging.getLogger("SmartShutdown")

_POWER_ACTION_MAP = {
    "shutdown": "Shutdown",
    "hibernate": "Hibernate",
    "sleep": "Sleep",
    "lock": "Lock Screen",
    "lock screen": "Lock Screen",
}
_ACTION_FEATURE_KEY_MAP = {
    "Shutdown": "shutdown",
    "Hibernate": "hibernate",
    "Sleep": "sleep",
    "Lock Screen": "lock_screen",
}


def _sys32_exe(name: str) -> str:
    """Resolve a Windows System32 executable path via SystemRoot."""
    root = os.environ.get("SystemRoot") or os.environ.get("WINDIR") or r"C:\Windows"
    return str(Path(root) / "System32" / name)


def _sys32_powershell() -> str:
    """Resolve Windows PowerShell executable path via SystemRoot."""
    root = os.environ.get("SystemRoot") or os.environ.get("WINDIR") or r"C:\Windows"
    return str(Path(root) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe")


def _call_set_suspend_state(hibernate: bool) -> bool:
    """Invoke powrprof.SetSuspendState with explicit Win32 argtypes/restype."""
    fn = ctypes.windll.powrprof.SetSuspendState
    try:
        fn.argtypes = [wintypes.BOOL, wintypes.BOOL, wintypes.BOOL]
        fn.restype = wintypes.BOOL
    except Exception:
        pass
    return bool(fn(1 if hibernate else 0, 0, 0))


def _call_lock_workstation() -> bool:
    """Invoke user32.LockWorkStation with explicit Win32 argtypes/restype."""
    fn = ctypes.windll.user32.LockWorkStation
    try:
        fn.argtypes = []
        fn.restype = wintypes.BOOL
    except Exception:
        pass
    return bool(fn())


def _run_cmd(cmd: List[str], log: logging.Logger, label: str) -> bool:
    """Execute a system power subprocess command safely and log exit status."""
    try:
        res = subprocess.run(cmd, executable=_sys32_exe(cmd[0]), check=True, capture_output=True, text=True)
        log.info(f"[SHUTDOWN_DISPATCH] {label} command exit code: {res.returncode}")
        return True
    except subprocess.CalledProcessError as e:
        log.error(f"[SHUTDOWN_DISPATCH_ERROR] {label} failed (code {e.returncode}): {e.stderr}")
        return False
    except Exception as e:
        log.error(f"[SHUTDOWN_DISPATCH_ERROR] Unexpected {label} error: {e}")
        return False


def _dispatch_suspend(hibernate: bool, log: logging.Logger) -> bool:
    """Dispatch Windows Hibernate or Sleep via Win32 SetSuspendState or safe PowerShell fallback."""
    if hibernate:
        if _run_cmd(["shutdown.exe", "/h"], log, "Hibernate"):
            return True
        try:
            return _call_set_suspend_state(hibernate=True)
        except Exception as e:
            log.error(f"[SHUTDOWN_DISPATCH_ERROR] Hibernate SetSuspendState failed: {e}")
            return False

    try:
        if _call_set_suspend_state(hibernate=False):
            return True
    except Exception as e:
        log.warning(f"[SHUTDOWN_DISPATCH] SetSuspendState sleep failed ({e}), trying PowerShell fallback.")
    ps_cmd = "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.Application]::SetSuspendState('Suspend', $false, $false)"
    try:
        res = subprocess.run([_sys32_powershell(), "-NoProfile", "-NonInteractive", "-Command", ps_cmd], check=True, capture_output=True, text=True)
        log.info(f"[SHUTDOWN_DISPATCH] Sleep PowerShell fallback exit code: {res.returncode}")
        return True
    except Exception as e:
        log.error(f"[SHUTDOWN_DISPATCH_ERROR] Sleep fallback failed: {e}")
        return False


def _dispatch_lock(log: logging.Logger) -> bool:
    """Dispatch Windows workstation lock via user32 with rundll32 fallback."""
    try:
        if _call_lock_workstation():
            return True
    except Exception as e:
        log.warning(f"[SHUTDOWN_DISPATCH] LockWorkStation failed ({e}), trying rundll32 fallback.")
    return _run_cmd(["rundll32.exe", "user32.dll,LockWorkStation"], log, "Lock Screen")


def _flush_log_handlers(log: logging.Logger) -> None:
    """Flush active logger handlers before OS power dispatch."""
    for handler in list(getattr(log, "handlers", [])):
        try:
            handler.flush()
        except Exception:
            pass


def _prepare_history_and_logs(
    log: logging.Logger,
    action: str,
    dry_run: bool,
    history_ctx: Tuple[Optional[Any], bool],
) -> Optional[dict]:
    """Persist unlogged power dispatch, checkpoint SQLite WAL, and flush logs."""
    history_store, recorded_by_caller = history_ctx
    pre_rec: Optional[dict] = None
    if history_store is not None:
        try:
            if not recorded_by_caller:
                pre_rec = history_store.record_power_dispatch(
                    action, dry_run=dry_run, reason="Direct shutdown_dispatcher call", source="shutdown_dispatcher",
                )
            history_store.checkpoint_wal()
        except Exception as exc:
            log.debug(f"[SHUTDOWN_DISPATCH] History pre-power checkpoint skipped: {exc}")
    _flush_log_handlers(log)
    return pre_rec


def _dispatch_power_action(action: str, delay: int, log: logging.Logger) -> bool:
    """Route normalized target action to the corresponding OS power routine."""
    if action == "Hibernate":
        log.critical("[SHUTDOWN_DISPATCH] Executing: shutdown.exe /h (Hibernate)")
        log_telemetry_event(log, "SHUTDOWN_DISPATCH_EXECUTED", {"action": action, "command": ["shutdown.exe", "/h"]})
        _flush_log_handlers(log)
        return _dispatch_suspend(hibernate=True, log=log)

    if action == "Sleep":
        log.critical("[SHUTDOWN_DISPATCH] Executing: SetSuspendState(0, 0, 0) (Sleep)")
        log_telemetry_event(log, "SHUTDOWN_DISPATCH_EXECUTED", {"action": action, "command": ["SetSuspendState", "0,0,0"]})
        _flush_log_handlers(log)
        return _dispatch_suspend(hibernate=False, log=log)

    if action == "Lock Screen":
        log.critical("[SHUTDOWN_DISPATCH] Executing: LockWorkStation (Lock Screen)")
        log_telemetry_event(log, "SHUTDOWN_DISPATCH_EXECUTED", {"action": action, "command": ["LockWorkStation"]})
        _flush_log_handlers(log)
        return _dispatch_lock(log=log)

    cmd = ["shutdown.exe", "/s", "/t", str(delay)]
    log.critical(f"[SHUTDOWN_DISPATCH] Executing: {' '.join(cmd)}")
    log_telemetry_event(log, "SHUTDOWN_DISPATCH_EXECUTED", {"action": "Shutdown", "command": cmd})
    _flush_log_handlers(log)
    return _run_cmd(cmd, log, "Shutdown")


def execute_shutdown(
    dry_run: bool = False,
    delay_seconds: int = 0,
    logger: Optional[logging.Logger] = None,
    target_action: str = "Shutdown",
    **kwargs: Any,
) -> bool:
    """Execute Windows power action or simulate execution in dry-run mode."""
    history_store = kwargs.pop("history_store", None)
    recorded_by_caller = bool(kwargs.pop("recorded_by_caller", False))
    config = kwargs.pop("config", None)
    log = logger or logger_instance
    delay = max(0, int(delay_seconds))
    raw_action = (target_action if target_action is not None else "").strip()
    action = _POWER_ACTION_MAP.get(raw_action.lower())
    if action is None:
        log.error(f"[SHUTDOWN_DISPATCH_ERROR] Unknown target_action rejected: {target_action!r}")
        return False
    feature_key = _ACTION_FEATURE_KEY_MAP.get(action, "shutdown")
    if not gate_feature_action(feature_key, config=config, logger=log, context="shutdown_dispatcher"):
        return False

    pre_rec = _prepare_history_and_logs(log, action, dry_run, (history_store, recorded_by_caller))
    if dry_run:
        log.warning(f"[SAFE DRY RUN] Windows {action} simulated (delay={delay}s)")
        log_telemetry_event(log, "SHUTDOWN_DISPATCH_SIMULATED", {"action": action, "delay": delay})
        _flush_log_handlers(log)
        return True

    ok = _dispatch_power_action(action, delay, log)
    if not ok and history_store is not None and not recorded_by_caller:
        from core.history.dispatch import finalize_power_dispatch
        finalize_power_dispatch(history_store, pre_rec, False, reason="OS power command failed", action=action, source="shutdown_dispatcher")
    return ok


def abort_shutdown(
    dry_run: bool = False,
    logger: Optional[logging.Logger] = None,
) -> bool:
    """Aborts a pending Windows shutdown using 'shutdown.exe /a'."""
    log = logger or logger_instance

    if dry_run:
        log.info("[SAFE DRY RUN] Windows shutdown abort simulated: 'shutdown.exe /a'")
        log_telemetry_event(log, "SHUTDOWN_ABORT_SIMULATED", {})
        return True

    cmd = ["shutdown.exe", "/a"]
    log.info(f"[SHUTDOWN_DISPATCH] Aborting pending shutdown: {' '.join(cmd)}")
    log_telemetry_event(log, "SHUTDOWN_ABORT_EXECUTED", {"command": cmd})

    try:
        res = subprocess.run(cmd, executable=_sys32_exe(cmd[0]), check=True, capture_output=True, text=True)
        log.info(f"[SHUTDOWN_DISPATCH] Abort command succeeded (code {res.returncode})")
        return True
    except subprocess.CalledProcessError as e:
        log.warning(f"[SHUTDOWN_ABORT_INFO] Abort completed (info: {e.stderr.strip()})")
        return True
    except Exception as e:
        log.error(f"[SHUTDOWN_ABORT_ERROR] Unexpected error aborting shutdown: {e}")
        return False
