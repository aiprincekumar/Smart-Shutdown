# -*- coding: utf-8 -*-
"""
core.coordinator_monitoring: Zero-execution monitor gating and blocker/telemetry helpers.
Department 06 Backend & Systems Engineering / Department 02 Architecture Compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import suppress
from typing import Any, Dict, Optional, Tuple

from core.feature_registry import gate_feature_action
from core.models import AntiGravityAIState, LifecycleState, TargetMode
from core.monitoring_registry import (
    THERMAL_CONSUMER_KEYS, is_monitor_enabled, resolve_enabled_monitors, should_poll_thermals,
)

_SYSTEM_METRIC_KEYS: Tuple[str, ...] = ("ram", "disk", "gpu", "igpu", "battery", "uptime")
_THERMAL_PROBE_KEYS: Tuple[str, ...] = ("cpu", "disk", "gpu", "battery", "mobo")
_DISABLED_RESET_MAP: Dict[str, Tuple[Tuple[str, Any], ...]] = {
    "cpu": (("cpu_percent", 0.0),),
    "net": (("net_rx_kbps", 0.0), ("net_tx_kbps", 0.0), ("net_total_kb", 0.0)),
    "audio": (("audio_active", False), ("audio_inhibit_enabled", False)),
    "tree": (("worker_count", 0), ("memory_mb", 0), ("is_tree_busy", False), ("active_pids", ())),
    "ram": (("ram_percent", 0.0), ("ram_used_gb", 0.0), ("ram_total_gb", 0.0)),
    "disk": (("disk_percent", 0.0), ("disk_used_gb", 0.0), ("disk_total_gb", 0.0)),
    "gpu": (("gpu_percent", None),),
    "igpu": (("igpu_percent", None),),
    "battery": (("battery_percent", None), ("battery_plugged", None)),
    "uptime": (("uptime_sec", 0),),
}


def should_run_system_metrics(enabled: Dict[str, bool]) -> bool:
    """Return True if any system card or thermal sensor probe is enabled."""
    norm = resolve_enabled_monitors(enabled)
    return any(norm.get(k, True) for k in _SYSTEM_METRIC_KEYS) or should_poll_thermals(norm)


def should_run_thermal_probe(enabled: Dict[str, bool]) -> bool:
    """Return True iff thermals toggle and at least one ThermalProbe consumer are enabled."""
    norm = resolve_enabled_monitors(enabled)
    return bool(norm.get("thermals", True) and any(norm.get(k, True) for k in _THERMAL_PROBE_KEYS))


def build_disabled_ai_eval() -> Dict[str, Any]:
    """Return neutral AI evaluation payload when AI monitoring is disabled."""
    return {"all_completed": True, "active_count": 0, "subagent_count": 0, "waiting_count": 0, "summary": "AI Monitoring Disabled", "sessions": []}


def clear_disabled_hw_telemetry(hw: Optional[Dict[str, Any]], enabled: Dict[str, bool]) -> Dict[str, Any]:
    """Return a copy of hw with all disabled monitor metrics and thermals reset cleanly."""
    norm = resolve_enabled_monitors(enabled)
    out = dict(hw) if hw else {}
    for feat_key, resets in _DISABLED_RESET_MAP.items():
        if not norm.get(feat_key, True):
            for field, val in resets:
                out[field] = list(val) if isinstance(val, tuple) else val
    therm_on = bool(norm.get("thermals", True))
    for owner in THERMAL_CONSUMER_KEYS:
        if not therm_on or not norm.get(owner, True):
            out[f"{owner}_temp_c"] = None
    return out


def _record_blocker(coord: Any, reason_key: str, details: str = "", metadata: Optional[Dict[str, Any]] = None) -> None:
    """Persist 300s-deduped blocker onset onto coordinator history store if attached."""
    store = getattr(coord, "history_store", None)
    if store is None:
        return
    mode = coord.target_mode.value if hasattr(coord, "target_mode") else ""
    try:
        kw: Dict[str, Any] = {"details": details, "mode": mode}
        if metadata:
            kw["metadata"] = metadata
        rec = store.record_blocker_onset(reason_key, **kw)
    except Exception as exc:
        log = getattr(coord, "logger", None)
        if log:
            log.debug(f"[HISTORY] Coordinator persistence skipped: {exc}")
        return
    if rec is not None:
        coord.emit_event("HISTORY_EVENT", rec)


def _resolve_hw_blocker_diag(coord: Any, hw_reason: str) -> Tuple[str, Optional[Dict[str, Any]]]:
    """Build diagnostic details and metadata for audio_active or hardware_busy blockers."""
    if hw_reason == "hardware_busy":
        from core.telemetry_collector import describe_hardware_block
        desc = describe_hardware_block(getattr(coord, "_last_hw_telemetry", None) or {}, coord.config)
        if desc:
            return str(desc.get("details") or hw_reason), dict(desc)
        return hw_reason, {"tripped_resource": "hardware"}
    if hw_reason == "audio_active":
        return "Active WASAPI audio stream", {"tripped_resource": "audio", "metric_value": 1.0, "threshold_value": 1.0}
    return hw_reason, None


def evaluate_ai_if_enabled(coord: Any, idle_buffer: int = 30, emit: bool = True, sentinel_cls: Any = None) -> Dict[str, Any]:
    """Evaluate AI transcripts only when AI monitor is enabled; otherwise reset neutrally."""
    if not is_monitor_enabled(coord.config, "ai"):
        coord._last_active_count = coord._last_subagent_count = 0
        coord._last_summary = ""
        prev_ai = getattr(coord, "ai_state", AntiGravityAIState.READY.value)
        coord.ai_state = AntiGravityAIState.READY.value
        if emit or prev_ai != coord.ai_state:
            coord._emit_ai(summary="", active_count=0, subagent_count=0)
        return build_disabled_ai_eval()
    cls = sentinel_cls
    if cls is None:
        from core.transcript_sentinel import TranscriptSentinel as cls
    eval_res = cls(brain_dir=coord.brain_dir, logger=coord.logger).evaluate_all(idle_buffer=idle_buffer)
    coord._update_ai_snapshot(eval_res, emit=emit)
    return eval_res


def evaluate_system_blockers_gated(coord: Any, eval_res: Dict[str, Any], tree_mod: Any, hw_eval_fn: Any) -> Optional[Dict[str, Any]]:
    """Evaluate enabled process tree, AI transcript, and hardware/audio inhibitors."""
    if coord.bypass_inhibitors:
        return None
    if is_monitor_enabled(coord.config, "tree") and tree_mod.is_process_tree_busy():
        coord.state = LifecycleState.AI_EVALUATION
        coord._emit_state(reason="process_tree_busy", is_tree_busy=True)
        hw = getattr(coord, "_last_hw_telemetry", None) or {}
        wc, pids, mem = int(hw.get("worker_count", 0) or 0), list(hw.get("active_pids", []) or []), int(hw.get("memory_mb", 0) or 0)
        _record_blocker(coord, "process_tree_busy", f"AI descendant process tree busy ({wc} workers, {mem} MB)", metadata={
            "worker_count": wc, "active_pids": pids, "memory_mb": mem, "metric_value": float(wc), "tripped_resource": "process_tree",
        })
        return {"status": "AI_BUSY_PROCESS", "eval_res": eval_res}
    if is_monitor_enabled(coord.config, "ai") and eval_res.get("active_count", 0) > 0:
        coord.state, coord.ai_state = LifecycleState.AI_EVALUATION, AntiGravityAIState.WORKING.value
        coord._emit_ai(reason="transcripts_active", active_count=coord._last_active_count, subagent_count=coord._last_subagent_count)
        ac, sc = int(eval_res.get("active_count", 0) or 0), int(eval_res.get("subagent_count", 0) or 0)
        summary = str(eval_res.get("summary") or "")
        sids = [str(s.get("conversation_id") or "") for s in eval_res.get("sessions", []) if isinstance(s, dict) and s.get("status") in ("BUSY", "IN_FLIGHT", "SETTLING") and s.get("conversation_id")]
        _record_blocker(coord, "ai_busy_transcript", summary or f"{ac} active AI transcript(s) ({sc} subagent(s))", metadata={
            "active_count": ac, "subagent_count": sc, "summary": summary, "active_session_ids": sids,
            "metric_value": float(ac), "tripped_resource": "ai_transcript",
        })
        return {"status": "AI_BUSY_TRANSCRIPT", "eval_res": eval_res}
    hw_reason = hw_eval_fn(coord._last_hw_telemetry, coord.config)
    if hw_reason:
        coord.state = LifecycleState.AI_EVALUATION
        coord.logger.info(f"[COORDINATOR] Inhibited by {hw_reason}.")
        coord._emit_state(reason=hw_reason)
        details, meta = _resolve_hw_blocker_diag(coord, hw_reason)
        _record_blocker(coord, hw_reason, details, metadata=meta)
        return {"status": "HW_BUSY_INHIBITED", "reason": hw_reason, "eval_res": eval_res}
    return None


def _sample_accelerator(enabled: bool, therm_on: bool, probe_obj: Any, prefix: str) -> Dict[str, Optional[float]]:
    """Sample GPU or iGPU probe when enabled, preserving thermal gating and 0-arg stubs."""
    pct_key, temp_key = f"{prefix}_percent", f"{prefix}_temp_c"
    if not enabled or probe_obj is None:
        return {pct_key: None, temp_key: None}
    try:
        data = dict(probe_obj.probe(include_thermal=therm_on))
    except TypeError:
        data = dict(probe_obj.probe())
    if not therm_on:
        data[temp_key] = None
    return data


def _collect_therm_slice(thermal_probe: Any, norm: Dict[str, bool], therm_on: bool, samplers: Dict[str, Any]) -> Dict[str, Optional[float]]:
    """Collect enabled thermal sensor slice with zero calls when therm_on is False."""
    if not therm_on:
        raw_therm = {}
    else:
        enabled_thermals = {k: bool(norm.get(k, True)) for k in _THERMAL_PROBE_KEYS}
        try:
            raw_therm = samplers["thermal"](thermal_probe, enabled_thermals=enabled_thermals)
        except TypeError:
            raw_therm = samplers["thermal"](thermal_probe)
    return {f"{k}_temp_c": (raw_therm.get(f"{k}_temp_c") if therm_on and norm.get(k, True) else None) for k in _THERMAL_PROBE_KEYS}


def _sample_basic_metrics(norm: Dict[str, bool], samplers: Dict[str, Any]) -> Dict[str, Any]:
    """Sample enabled scalar system metrics (RAM, disk, battery, uptime) with zero calls when off."""
    ram_data = samplers["ram"]() if norm.get("ram", True) else {"ram_percent": 0.0, "ram_used_gb": 0.0, "ram_total_gb": 0.0}
    disk_data = samplers["disk"]() if norm.get("disk", True) else {"disk_percent": 0.0, "disk_used_gb": 0.0, "disk_total_gb": 0.0}
    bat_data = samplers["battery"]() if norm.get("battery", True) else {"battery_percent": None, "battery_plugged": None}
    uptime_sec = samplers["uptime"]() if norm.get("uptime", True) else 0
    return {**ram_data, **disk_data, **bat_data, "uptime_sec": uptime_sec}


def collect_enabled_system_metrics(gpu_probe: Any, thermal_probe: Any, enabled: Dict[str, bool], samplers: Dict[str, Any]) -> Dict[str, Any]:
    """Collect only enabled system/thermal metrics with zero calls to disabled probes."""
    norm = resolve_enabled_monitors(enabled)
    therm_flag, therm_on = bool(norm.get("thermals", True)), should_run_thermal_probe(norm)
    gpu_on, igpu_on = bool(norm.get("gpu", True)), bool(norm.get("igpu", True))
    gpu_obj = (gpu_probe or samplers["gpu_cls"]()) if gpu_on else None
    igpu_obj = (samplers.get("igpu_probe") or (samplers["igpu_cls"]() if "igpu_cls" in samplers else None)) if igpu_on else None
    gpu_data = _sample_accelerator(gpu_on, therm_flag, gpu_obj, "gpu")
    igpu_data = _sample_accelerator(igpu_on, therm_flag, igpu_obj, "igpu")
    therm_data = _collect_therm_slice(thermal_probe, norm, therm_on, samplers)
    if gpu_on and therm_flag and gpu_data.get("gpu_temp_c") is None:
        gpu_data["gpu_temp_c"] = therm_data.get("gpu_temp_c")
    return {**_sample_basic_metrics(norm, samplers), **therm_data, **gpu_data, **igpu_data}


def _run_loop_iteration(coord: Any) -> None:
    """Run one coordinator poll iteration with guarded telemetry emission."""
    try:
        coord._process_pending_commands()
        hw_sample = coord._telemetry_collector.sample(coord.config)
        with coord._state_lock:
            coord._last_hw_telemetry = hw_sample
            if not coord.dry_run and coord.state == LifecycleState.SHUTDOWN_EXECUTED and not coord.shutdown_dispatched:
                coord.reset_to_idle(reason="power_action_failed")
            coord._step_background_state()
            if coord._loop_counter % 2 == 0 and coord.state not in (LifecycleState.AI_EVALUATION, LifecycleState.WAITING_USER_PROMPT):
                coord._poll_ai_state()
            coord._loop_counter += 1
            coord.emit_event("TELEMETRY", coord._build_telemetry_payload(coord._last_hw_telemetry))
    except Exception as exc:
        coord.logger.error(f"[COORDINATOR] Worker loop error: {exc}")


def run_coordinator_background_loop(coord: Any, poll_interval: float, keep_awake_fn: Any) -> None:
    """Execute the coordinator worker loop while holding display/system keep-awake state."""
    keep_awake_fn(True)
    try:
        while not coord._stop_event.is_set():
            _run_loop_iteration(coord)
            coord._interruptible_sleep(poll_interval, 0.2)
    finally:
        keep_awake_fn(False)


_POWER_FEATURE_KEY_MAP = {"shutdown": "shutdown", "sleep": "sleep", "hibernate": "hibernate", "lock screen": "lock_screen", "lock": "lock_screen", "restart": "restart", "reboot": "restart"}


def is_power_feature_enabled(coord: Any, context: str = "coordinator") -> bool:
    """Return True when the configured target_action is enabled in coord.config."""
    action = str(getattr(getattr(coord, "config", None), "target_action", "Shutdown") or "Shutdown").strip().lower()
    return gate_feature_action(_POWER_FEATURE_KEY_MAP.get(action, "shutdown"), config=getattr(coord, "config", None), logger=getattr(coord, "logger", None), context=context)


def finalize_power_sequence_state(coord: Any) -> None:
    """Reset coordinator out of SHUTDOWN_EXECUTED after failed or non-terminating live power actions."""
    if coord.dry_run:
        return
    action = str(getattr(getattr(coord, "config", None), "target_action", "Shutdown") or "Shutdown").strip().lower()
    if not coord.shutdown_dispatched:
        coord.reset_to_idle(reason="power_action_failed")
    elif action in ("sleep", "hibernate", "lock screen", "lock"):
        coord.reset_to_idle(reason="non_terminating_power_action_completed")


def execute_power_sequence_flow(coord: Any, trigger_label: str, force: bool, release_lock_fn: Any, prepare_fn: Any, finalize_fn: Any) -> None:
    """Persist power dispatch, flush WAL/logs, execute action, release lock on live success, and reset if needed."""
    pre_rec = prepare_fn(coord, trigger_label, force=force)
    coord._flush_before_power_action()
    coord.shutdown_dispatched = coord._dispatch_power_action()
    if coord.shutdown_dispatched and not coord.dry_run:
        with suppress(Exception): release_lock_fn(logger=coord.logger)
    elif not coord.shutdown_dispatched and not coord.dry_run:
        finalize_fn(coord.history_store, pre_rec, False, emit_fn=coord.emit_event, reason=f"{trigger_label} failed", force=force, mode=coord.target_mode.value, action=getattr(coord.config, "target_action", "Shutdown"))
    coord._emit_state(shutdown_dispatched=coord.shutdown_dispatched)
    finalize_power_sequence_state(coord)
    if coord.target_mode in (TargetMode.SIMULATION, TargetMode.DEMO_30S, TargetMode.DEMO_10S) or coord.dry_run:
        coord._schedule_demo_reset()


__all__ = ["build_disabled_ai_eval", "clear_disabled_hw_telemetry", "collect_enabled_system_metrics", "evaluate_ai_if_enabled", "evaluate_system_blockers_gated", "execute_power_sequence_flow", "finalize_power_sequence_state", "is_power_feature_enabled", "run_coordinator_background_loop", "should_run_system_metrics", "should_run_thermal_probe"]
