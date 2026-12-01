# -*- coding: utf-8 -*-
"""
core.killer: Multi-layered forceful termination of open applications and visible windows at T-10 seconds.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import os
import csv
import io
import subprocess
import logging
from typing import Any, Dict, List, Optional, Set
from core.config import (
    CRITICAL_OS_WHITELIST,
    TARGETED_USER_APPS,
    get_parent_process_id,
    get_ancestor_process_ids,
    log_telemetry_event,
)

_SHELL_NAMES = frozenset({"cmd.exe", "powershell.exe", "pwsh.exe"})


def _build_protected_pids() -> Set[int]:
    """Return protected system, launcher, and ancestor PIDs excluded from force-close."""
    current_pid = os.getpid()
    parent_pid = get_parent_process_id(current_pid)
    protected = {current_pid, 0, 4} | get_ancestor_process_ids(current_pid)
    if parent_pid:
        protected.add(parent_pid)
    return protected


def _parse_tasklist_row(row: List[str], protected_pids: Set[int]) -> Optional[Dict[str, Any]]:
    """Filter and parse a single tasklist CSV row into a kill candidate or None."""
    if len(row) < 9:
        return None
    name, title = row[0].strip(), row[8].strip()
    name_lower = name.lower()
    try:
        pid = int(row[1].strip())
    except ValueError:
        return None
    if pid in protected_pids or name_lower in CRITICAL_OS_WHITELIST or name_lower.startswith("python"):
        return None
    if name_lower in TARGETED_USER_APPS:
        reason = f"Targeted user application ({name})"
    elif title and title not in ("N/A", "", "Unknown"):
        reason = f"Visible window ({title})"
    else:
        return None
    return {"pid": pid, "name": name, "title": title, "reason": reason}


def _collect_close_candidates(protected_pids: Set[int], logger: logging.Logger) -> Optional[List[Dict[str, Any]]]:
    """Enumerate running desktop processes via tasklist CSV and return kill candidates."""
    try:
        output = subprocess.check_output(["tasklist", "/FO", "CSV", "/V"], text=True, errors="replace")
    except Exception as exc:
        logger.error(f"[FORCE_CLOSE_ERROR] Failed to enumerate running processes: {exc}")
        return None
    reader = csv.reader(io.StringIO(output))
    next(reader, None)
    candidates: List[Dict[str, Any]] = []
    for row in reader:
        item = _parse_tasklist_row(row, protected_pids)
        if item is not None:
            candidates.append(item)
    return candidates


def _log_dry_run_close(candidates: List[Dict[str, Any]], logger: logging.Logger) -> None:
    """Print dry-run banner and emit FORCE_CLOSE_APPS_SIMULATED telemetry."""
    msg = f"[SAFE TEST / DRY RUN] T-10s Trigger: Simulating forceful termination of {len(candidates)} process(es)."
    logger.warning(msg)
    print("\n" + "=" * 72 + f"\n  {msg}\n  PC applications will NOT be terminated. Safe test simulation active.\n" + "=" * 72)
    for c in candidates:
        line = f"  [SIMULATED TERMINATION] PID {c['pid']:6d} | {c['name']:25s} | {c['reason']}"
        logger.info(line)
        print(line)
    print("=" * 72 + "\n")
    log_telemetry_event(logger, "FORCE_CLOSE_APPS_SIMULATED", {
        "dry_run": True,
        "count": len(candidates),
        "processes": [{"pid": c["pid"], "name": c["name"], "reason": c["reason"]} for c in candidates],
    })


def _kill_layer_one_targets(candidates: List[Dict[str, Any]], logger: logging.Logger) -> None:
    """Layer 1: Taskkill targeted desktop applications by executable name (/F /T /IM)."""
    targeted = {c["name"].lower() for c in candidates if c["name"].lower() in TARGETED_USER_APPS}
    for app_name in targeted:
        if app_name in _SHELL_NAMES:
            continue
        try:
            logger.info(f"[FORCE_CLOSE_LAYER_1] Executing: taskkill /F /T /IM {app_name}")
            subprocess.run(["taskkill", "/F", "/T", "/IM", app_name], capture_output=True, text=True)
        except Exception as exc:
            logger.warning(f"[FORCE_CLOSE_LAYER_1] Error executing taskkill on {app_name}: {exc}")


def _kill_layer_two_powershell(protected_pids: Set[int], logger: logging.Logger) -> None:
    """Layer 2: PowerShell visible window termination guarding protected PIDs."""
    protected_csv = ",".join(str(p) for p in protected_pids)
    ps_cmd = (
        f"Get-Process | Where-Object {{ $_.MainWindowHandle -ne 0 -and "
        f"$_.Id -notin @({protected_csv}) -and "
        f"$_.ProcessName -notin @('explorer','dwm','python','pythonw') }} | Stop-Process -Force"
    )
    try:
        logger.info("[FORCE_CLOSE_LAYER_2] Executing PowerShell visible window nuke...")
        res = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_cmd], capture_output=True, text=True)
        if res.returncode == 0:
            logger.info("[FORCE_CLOSE_LAYER_2] PowerShell visible window nuke executed successfully.")
        else:
            logger.debug(f"[FORCE_CLOSE_LAYER_2] PowerShell output: {res.stderr.strip()}")
    except Exception as exc:
        logger.warning(f"[FORCE_CLOSE_LAYER_2] PowerShell window nuke encountered error: {exc}")


def _kill_layer_three_pids(candidates: List[Dict[str, Any]], protected_pids: Set[int], logger: logging.Logger) -> List[Dict[str, Any]]:
    """Layer 3: Taskkill by PID for any enumerated candidate window/process."""
    killed: List[Dict[str, Any]] = []
    for c in candidates:
        pid = c["pid"]
        if pid in protected_pids:
            continue
        try:
            res = subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True, text=True)
            if res.returncode == 0:
                killed.append(c)
                logger.info(f"[FORCE_CLOSE_LAYER_3] Terminated PID {pid} ({c['name']})")
        except Exception:
            pass
    return killed


def force_close_all_apps(dry_run: bool = False, logger=None, **kwargs: Any) -> list:
    """Forcefully terminate (or simulate) open user applications and visible windows at T-10s."""
    log = logger or logging.getLogger("SmartShutdown")
    protected_pids = _build_protected_pids()
    candidates = _collect_close_candidates(protected_pids, log)
    if candidates is None:
        return []
    history_store = kwargs.get("history_store")
    mode, source, emit_fn = str(kwargs.get("mode") or ""), str(kwargs.get("source") or "killer"), kwargs.get("emit_fn")
    if dry_run:
        _log_dry_run_close(candidates, log)
        result = candidates
    else:
        log.critical(f"[FORCE_CLOSE] T-10s Trigger: Forcefully terminating all open applications and windows ({len(candidates)} candidates)...")
        _kill_layer_one_targets(candidates, log)
        _kill_layer_two_powershell(protected_pids, log)
        result = _kill_layer_three_pids(candidates, protected_pids, log)
        log_telemetry_event(log, "FORCE_CLOSE_APPS_EXECUTED", {"count": len(result), "processes": [{"pid": c["pid"], "name": c["name"]} for c in result]})
    if history_store is not None:
        from core.history.dispatch import record_force_close_event
        record_force_close_event(history_store, result, dry_run=dry_run, mode=mode, source=source, emit_fn=emit_fn)
    return result
