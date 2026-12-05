# -*- coding: utf-8 -*-
"""
core.shutdown: Windows shutdown execution engine (graceful OS shutdown & dry-run simulation).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import os
import subprocess
import logging
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from core.config import log_telemetry_event
from core.feature_registry import gate_feature_action


def _sys32_exe(name: str) -> str:
    """Resolve a Windows System32 executable path via SystemRoot."""
    root = os.environ.get("SystemRoot") or os.environ.get("WINDIR") or r"C:\Windows"
    return str(Path(root) / "System32" / name)


def _flush_logs_and_checkpoint(
    logger: logging.Logger,
    history_store: Optional[Any],
    dry_run: bool,
    meta: Tuple[bool, str],
) -> Optional[Dict[str, Any]]:
    """Persist unlogged shutdown event if needed, checkpoint WAL, and flush logs."""
    recorded_by_caller, reason = meta
    pre_rec: Optional[Dict[str, Any]] = None
    if history_store is not None:
        try:
            if not recorded_by_caller:
                pre_rec = history_store.record_power_dispatch("Shutdown", dry_run=dry_run, reason=reason, source="shutdown")
            history_store.checkpoint_wal()
        except Exception as exc:
            logger.debug(f"[SHUTDOWN] History checkpoint skipped: {exc}")
    for handler in list(getattr(logger, "handlers", [])):
        try:
            handler.flush()
        except Exception:
            pass
    return pre_rec


def _record_shutdown_failure(
    history_store: Optional[Any],
    pre_rec: Optional[Dict[str, Any]],
    recorded_by_caller: bool,
    exc: Exception,
) -> None:
    """Update pre-logged shutdown row in-place on live command failure when owned locally."""
    if history_store is not None and not recorded_by_caller:
        from core.history.dispatch import finalize_power_dispatch
        finalize_power_dispatch(history_store, pre_rec, False, reason=str(exc), action="Shutdown", source="shutdown")


def execute_system_shutdown(
    dry_run: bool = False, skip_shutdown: bool = False, logger=None, **kwargs: Any,
) -> bool:
    """Triggers Windows system shutdown or simulates it in dry-run mode."""
    history_store = kwargs.pop("history_store", None)
    recorded_by_caller = bool(kwargs.pop("recorded_by_caller", False))
    config = kwargs.pop("config", None)
    logger = logger or logging.getLogger("SmartShutdown")
    if not gate_feature_action("shutdown", config=config, logger=logger, context="execute_system_shutdown"):
        return False
    if dry_run or skip_shutdown:
        msg = "[TEST_SHUTDOWN_SKIP] Real app force-close completed. Windows shutdown skipped per --test-shutdown-skip." if skip_shutdown else "[SAFE TEST / DRY RUN] Simulating shutdown: In production, 'shutdown.exe /s /t 0' would execute now."
        logger.warning(msg)
        print("\n" + "="*72 + f"\n  {msg}\n  PC will NOT shut down. Safe test verification successful!\n" + "="*72 + "\n")
        log_telemetry_event(logger, "SHUTDOWN_SIMULATED", {"dry_run": dry_run, "skip_shutdown": skip_shutdown})
        _flush_logs_and_checkpoint(logger, history_store, True, (recorded_by_caller, "Test shutdown skipped" if skip_shutdown else "Dry-run simulation"))
        return True

    msg = "[CRITICAL] Initiating Windows shutdown via 'shutdown.exe /s /t 0'..."
    logger.critical(msg)
    log_telemetry_event(logger, "SHUTDOWN_TRIGGERED", {"command": "shutdown.exe /s /t 0"})
    pre_rec = _flush_logs_and_checkpoint(logger, history_store, False, (recorded_by_caller, "System shutdown triggered"))
    print("\n" + "!"*72 + f"\n  {msg}\n" + "!"*72 + "\n")
    try:
        subprocess.run([_sys32_exe("shutdown.exe"), "/s", "/t", "0"], check=True)
        return True
    except Exception as e:
        err = f"[ERROR] Failed to execute shutdown command: {e}"
        logger.error(err); print(err)
        _record_shutdown_failure(history_store, pre_rec, recorded_by_caller, e)
        return False
