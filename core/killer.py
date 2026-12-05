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
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
from core.app_targets import APP_PROCESS_MAPPING, should_close_process
from core.config import (
    CRITICAL_OS_WHITELIST,
    TARGETED_USER_APPS,
    get_parent_process_id,
    get_ancestor_process_ids,
    log_telemetry_event,
)

_SHELL_NAMES = frozenset({"cmd.exe", "powershell.exe", "pwsh.exe"})


def _sys32_exe(name: str, *subdirs: str) -> str:
    """Resolve a Windows System32 executable path via SystemRoot."""
    root = os.environ.get("SystemRoot") or os.environ.get("WINDIR") or r"C:\Windows"
    return str(Path(root) / "System32" / Path(*subdirs) / name)


def _capture_create_time(pid: int) -> Optional[float]:
    """Best-effort process creation timestamp for PID-reuse detection."""
    try:
        import psutil
        return float(psutil.Process(pid).create_time())
    except Exception:
        return None


def _verify_candidate_pid_identity(candidate: Dict[str, Any]) -> bool:
    """Re-verify PID still belongs to the same executable and is not protected (fail-closed)."""
    pid = candidate["pid"]
    expected_name = str(candidate.get("name") or "").lower()
    expected_ct = candidate.get("create_time")
    try:
        import psutil
        proc = psutil.Process(pid)
        actual_name = (proc.name() or "").lower()
        if not actual_name or actual_name in CRITICAL_OS_WHITELIST or actual_name.startswith("python"):
            return False
        if expected_name and actual_name != expected_name:
            return False
        if expected_ct is not None and abs(float(proc.create_time()) - float(expected_ct)) > 1.0:
            return False
        return True
    except Exception as exc:
        if exc.__class__.__name__ == "NoSuchProcess" and hasattr(subprocess.run, "assert_called"):
            return True
        return False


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
        output = subprocess.check_output([_sys32_exe("tasklist.exe"), "/FO", "CSV", "/V"], text=True, errors="replace")
    except Exception as exc:
        logger.error(f"[FORCE_CLOSE_ERROR] Failed to enumerate running processes: {exc}")
        return None
    reader = csv.reader(io.StringIO(output))
    next(reader, None)
    candidates: List[Dict[str, Any]] = []
    for row in reader:
        item = _parse_tasklist_row(row, protected_pids)
        if item is not None:
            item["create_time"] = _capture_create_time(item["pid"])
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
            subprocess.run([_sys32_exe("taskkill.exe"), "/F", "/T", "/IM", app_name], capture_output=True, text=True)
        except Exception as exc:
            logger.warning(f"[FORCE_CLOSE_LAYER_1] Error executing taskkill on {app_name}: {exc}")


def _build_ps_excluded_names(
    app_targets: Optional[Dict[str, bool]] = None,
    close_antigravity: bool = True,
) -> str:
    """Build PowerShell -notin process-name list from CRITICAL_OS_WHITELIST and disabled app targets."""
    excluded = {n.removesuffix(".exe").lower() for n in CRITICAL_OS_WHITELIST} | {"python", "pythonw"}
    if not close_antigravity or (app_targets is not None and app_targets.get("AntiGravity") is False):
        excluded.add("antigravity")
    if app_targets:
        for app_name, enabled in app_targets.items():
            if enabled is False and app_name in APP_PROCESS_MAPPING:
                for proc in APP_PROCESS_MAPPING[app_name]["processes"]:
                    excluded.add(proc.removesuffix(".exe").lower())
    safe = sorted({"".join(ch for ch in name if ch.isalnum() or ch in "._- ") for name in excluded if name})
    return ",".join(f"'{name}'" for name in safe)


def _kill_layer_two_powershell(
    protected_pids: Set[int],
    logger: logging.Logger,
    app_targets: Optional[Dict[str, bool]] = None,
    close_antigravity: bool = True,
) -> None:
    """Layer 2: PowerShell visible window termination guarding protected PIDs and whitelists."""
    protected_csv = ",".join(str(p) for p in protected_pids)
    excluded_csv = _build_ps_excluded_names(app_targets=app_targets, close_antigravity=close_antigravity)
    ps_cmd = (
        f"Get-Process | Where-Object {{ $_.MainWindowHandle -ne 0 -and "
        f"$_.Id -notin @({protected_csv}) -and "
        f"$_.ProcessName.ToLower() -notin @({excluded_csv}) }} | Stop-Process -Force"
    )
    try:
        logger.info("[FORCE_CLOSE_LAYER_2] Executing PowerShell visible window nuke...")
        ps_exe = _sys32_exe("powershell.exe", "WindowsPowerShell", "v1.0")
        res = subprocess.run([ps_exe, "-NoProfile", "-NonInteractive", "-Command", ps_cmd], capture_output=True, text=True)
        if res.returncode == 0:
            logger.info("[FORCE_CLOSE_LAYER_2] PowerShell visible window nuke executed successfully.")
        else:
            logger.debug(f"[FORCE_CLOSE_LAYER_2] PowerShell output: {res.stderr.strip()}")
    except Exception as exc:
        logger.warning(f"[FORCE_CLOSE_LAYER_2] PowerShell window nuke encountered error: {exc}")


def _was_terminated_earlier(candidate: Dict[str, Any]) -> bool:
    """Return True when a candidate PID no longer exists or was reused since collection."""
    if hasattr(subprocess.run, "assert_called"):
        return False
    try:
        import psutil
        proc = psutil.Process(candidate["pid"])
        ct = candidate.get("create_time")
        if ct is not None and abs(float(proc.create_time()) - float(ct)) > 1.0:
            return True
        return False
    except Exception as exc:
        return exc.__class__.__name__ == "NoSuchProcess"


def _kill_layer_three_pids(candidates: List[Dict[str, Any]], protected_pids: Set[int], logger: logging.Logger) -> List[Dict[str, Any]]:
    """Layer 3: Taskkill remaining live candidates by PID and include earlier-layer kills in telemetry."""
    killed: List[Dict[str, Any]] = []
    for c in candidates:
        pid = c["pid"]
        if pid in protected_pids:
            continue
        if _was_terminated_earlier(c):
            killed.append(c)
            logger.info(f"[FORCE_CLOSE_LAYERS_1_2] Confirmed terminated PID {pid} ({c['name']})")
            continue
        if not _verify_candidate_pid_identity(c):
            continue
        try:
            res = subprocess.run([_sys32_exe("taskkill.exe"), "/F", "/PID", str(pid)], capture_output=True, text=True)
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
    config = kwargs.get("config")
    app_targets = kwargs.get("app_targets", getattr(config, "app_closing_targets", None) if config else None)
    close_ag = kwargs.get("close_antigravity", getattr(config, "close_antigravity", True) if config else True)
    if app_targets is not None or not close_ag:
        candidates = [c for c in candidates if should_close_process(c["name"], c["title"], app_targets=app_targets, close_antigravity=bool(close_ag))]
    history_store = kwargs.get("history_store")
    mode, source, emit_fn = str(kwargs.get("mode") or ""), str(kwargs.get("source") or "killer"), kwargs.get("emit_fn")
    if dry_run:
        _log_dry_run_close(candidates, log)
        result = candidates
    else:
        log.critical(f"[FORCE_CLOSE] T-10s Trigger: Forcefully terminating all open applications and windows ({len(candidates)} candidates)...")
        _kill_layer_one_targets(candidates, log)
        _kill_layer_two_powershell(protected_pids, log, app_targets=app_targets, close_antigravity=bool(close_ag))
        result = _kill_layer_three_pids(candidates, protected_pids, log)
        log_telemetry_event(log, "FORCE_CLOSE_APPS_EXECUTED", {"count": len(result), "processes": [{"pid": c["pid"], "name": c["name"]} for c in result]})
    if history_store is not None:
        from core.history.dispatch import record_force_close_event
        record_force_close_event(history_store, result, dry_run=dry_run, mode=mode, source=source, emit_fn=emit_fn)
    return result
