# -*- coding: utf-8 -*-
"""
core.coordinator_helpers: Stateless payload builders, gate evaluators, and power-flush helpers.
Extracted from core.coordinator per Universal Rule 28 (< 140 lines, < 8 KB).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import suppress
import time
from typing import Any, Dict, Optional, Union

from core.coordinator_monitoring import evaluate_system_blockers_gated
from core.history.dispatch import record_settings_change, record_store_event
from core.history.events import build_pause_event, build_session_event
from core.models import AntiGravityAIState, LifecycleState, TargetMode
from core.monitoring_registry import is_monitor_enabled, resolve_enabled_monitors
from core.telemetry_collector import normalize_telemetry_defaults


def resolve_target_mode(mode: Union[TargetMode, str]) -> TargetMode:
    """Normalize enum or string mode descriptor to TargetMode."""
    if isinstance(mode, TargetMode): return mode
    m = str(mode).upper()
    for token, target in (("30", TargetMode.DEMO_30S), ("10", TargetMode.DEMO_10S), ("DEMO", TargetMode.DEMO_30S)):
        if token in m: return target
    return TargetMode.SIMULATION if ("SIM" in m or "DRY" in m) else TargetMode.LIVE


def read_idle_seconds(hook_mod: Any) -> float:
    """Safely read physical user inactivity seconds from input hook module."""
    try: return float(getattr(hook_mod, "get_user_idle_seconds", hook_mod.get_idle_seconds)())
    except Exception: return 0.0


def clamp_effective_grace_window(target_mode: TargetMode, pre_close_sec: int, default_mode_sec: int) -> int:
    """Resolve effective pre-shutdown grace window safely clamped for the active TargetMode."""
    if target_mode == TargetMode.DEMO_30S: return 10
    if target_mode == TargetMode.SIMULATION: return min(10, default_mode_sec)
    if target_mode == TargetMode.DEMO_10S: return min(2, int(pre_close_sec))
    return min(int(pre_close_sec), max(1, default_mode_sec))


def compute_waiting_deadline_ts(coord: Any, blocked: Dict[str, Any], unlimited_mode: Any, now: Optional[float] = None) -> Optional[float]:
    """Return monotonic wakeup timestamp when waiting gate blocks with finite timeout."""
    if blocked.get("status") != "WAITING_USER_BLOCKED" or coord._get_waiting_mode_enum() == unlimited_mode: return None
    gate_res = blocked.get("gate_res")
    if gate_res is None: return None
    rem = float(getattr(gate_res, "timeout_seconds", 0.0)) - float(getattr(gate_res, "elapsed_wait_seconds", 0.0))
    return (time.monotonic() if now is None else now) + max(0.5, rem)


def is_ai_recheck_due(coord: Any, now: Optional[float] = None) -> bool:
    """Return True when background AI evaluation is due per ai_recheck_interval_min or waiting deadline."""
    last_ts = float(getattr(coord, "_last_ai_eval_ts", 0.0) or 0.0)
    if last_ts <= 0.0 or coord.target_mode in (TargetMode.DEMO_30S, TargetMode.DEMO_10S): return True
    curr, deadline = (time.monotonic() if now is None else now), getattr(coord, "_waiting_deadline_ts", None)
    if coord.state == LifecycleState.WAITING_USER_PROMPT and deadline is not None and curr >= deadline: return True
    return (curr - last_ts) >= float(coord.config.ai_recheck_interval_min) * 60.0

def has_input_tick_advanced(baseline_tick: Optional[int], current_tick: Optional[int]) -> bool:
    """Return True when 32-bit input tick advanced past baseline (handles 49.7-day rollover and tick 0)."""
    if baseline_tick is None or current_tick is None: return False
    return 0 < ((int(current_tick) - int(baseline_tick)) & 0xFFFFFFFF) < 0x80000000

def build_state_payload(coord: Any, hook_mod: Any, extra: Dict[str, Any]) -> Dict[str, Any]:
    """Assemble standardized coordinator state event payload merged with extra overrides."""
    eff_thresh, idle_sec = int(coord.effective_user_inactivity_threshold()), coord._read_idle_seconds()
    p = {
        "state": coord.state.value if isinstance(coord.state, LifecycleState) else str(coord.state),
        "target_mode": coord.target_mode.value, "mode": coord.target_mode.value,
        "is_demo": coord.target_mode in (TargetMode.DEMO_30S, TargetMode.DEMO_10S), "is_paused": coord.is_paused,
        "active_count": coord._last_active_count, "subagent_count": coord._last_subagent_count, "workers": coord._last_subagent_count,
        "dry_run": coord.dry_run, "idle_sec": round(idle_sec, 1),
        "has_user_input": has_input_tick_advanced(coord.baseline_input_tick, hook_mod.get_last_input_tick()),
        "idle_threshold": eff_thresh, "inactivity_threshold_sec": eff_thresh,
        "idle_remaining_sec": max(0, eff_thresh - int(idle_sec)), "idle_pct": round(max(0.0, min(1.0, idle_sec / max(1, eff_thresh))), 3),
        "remaining": coord.remaining_countdown_seconds, "remaining_seconds": coord.remaining_countdown_seconds,
        "total_seconds": coord._default_mode_seconds(), "target_action": getattr(coord.config, "target_action", "Shutdown"),
    }
    p.update(extra)
    return p


def build_telemetry_payload(coord: Any, hw: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Build normalized TELEMETRY event payload synchronized with SettingsConfig."""
    hw_data = normalize_telemetry_defaults(hw if hw is not None else coord._last_hw_telemetry, coord.config)
    hw_data.setdefault("monitoring_features", resolve_enabled_monitors(coord.config))
    return coord._state_payload(
        **hw_data, is_paused=coord.is_paused, waiting_mode=coord.config.waiting_mode,
        gate_blocked=(coord.state == LifecycleState.WAITING_USER_PROMPT), bypass_inhibitors=coord.bypass_inhibitors, ai_state=coord.ai_state,
    )


def evaluate_waiting_gates(coord: Any, eval_res: Dict[str, Any], gate_mod: Any) -> Optional[Dict[str, Any]]:
    """Evaluate interactive prompt waiting gates across active AI sessions."""
    if not is_monitor_enabled(coord.config, "ai"): return None
    mode, hybrid_timeout = coord._get_waiting_mode_enum(), float(coord.config.waiting_hybrid_timeout_min * 60)
    for session in eval_res.get("sessions", []):
        if session.get("status") != "WAITING_USER": continue
        gate_res = gate_mod.evaluate_waiting_state(session_state=session, mode=mode, timeout_seconds=hybrid_timeout)
        if gate_res.should_block_shutdown:
            coord.state, coord.ai_state = LifecycleState.WAITING_USER_PROMPT, AntiGravityAIState.INPUT_PENDING.value
            coord.logger.info(f"[COORDINATOR] Waiting user prompt: {gate_res.details}")
            coord._emit_state(reason="waiting_user_input", details=gate_res.details); coord._emit_ai(details=gate_res.details)
            record_coord_blocker(coord, "waiting_user_input", gate_res.details)
            return {"status": "WAITING_USER_BLOCKED", "gate_res": gate_res, "eval_res": eval_res}
    return None


def evaluate_system_blockers(coord: Any, eval_res: Dict[str, Any], tree_mod: Any, hw_eval_fn: Any) -> Optional[Dict[str, Any]]:
    """Evaluate enabled process tree, active transcripts, and hardware/audio inhibitors."""
    return evaluate_system_blockers_gated(coord, eval_res, tree_mod, hw_eval_fn)


def _hist_err(coord: Any, exc: Exception) -> None:
    log = getattr(coord, "logger", None)
    if log: log.debug(f"[HISTORY] Coordinator persistence skipped: {exc}")


def _hist_ctx(coord: Any) -> tuple:
    return getattr(coord, "history_store", None), (coord.target_mode.value if hasattr(coord, "target_mode") else "")


def record_coord_history(coord: Any, ev_input: Any) -> Optional[Dict[str, Any]]:
    """Persist a coordinator history event and emit HISTORY_EVENT onto event_queue."""
    return record_store_event(_hist_ctx(coord)[0], ev_input, emit_fn=coord.emit_event)


def record_coord_blocker(coord: Any, reason_key: str, details: str = "", **extra: Any) -> Optional[Dict[str, Any]]:
    """Persist 300s-deduped blocker onset and emit HISTORY_EVENT only when recorded."""
    store, mode = _hist_ctx(coord)
    if store is None: return None
    kw = {"details": details, "mode": mode, **({"metadata": extra["metadata"]} if extra.get("metadata") else {})}
    try: rec = store.record_blocker_onset(reason_key, **kw)
    except Exception as exc: return _hist_err(coord, exc)
    if rec is not None: coord.emit_event("HISTORY_EVENT", rec)
    return rec


def clear_coord_blocker_latch(coord: Any) -> None:
    """Clear blocker cooldown latch on disarm, countdown arm, or cancel."""
    store = _hist_ctx(coord)[0]
    if store is not None:
        with suppress(Exception): store.clear_blocker_latch()


def record_coord_lifecycle(coord: Any, event_code: str, title: str, reason: str = "", **extra: Any) -> Optional[Dict[str, Any]]:
    """Build and persist a pause/snooze or session/blocker coordinator history event."""
    _, mode = _hist_ctx(coord)
    meta = dict(extra.get("metadata") or {})
    is_pause = event_code in ("countdown_paused", "countdown_resumed", "user_snooze", "timer_reset", "auto_pause", "countdown_armed")
    cat = "blockers" if event_code == "bypass_toggled" else "sessions"
    ev = build_pause_event(event_code, title, reason=reason, mode=mode, metadata=meta) if is_pause else build_session_event(event_code, title, reason=reason, mode=mode, category=cat, source="coordinator", metadata=meta)
    return record_coord_history(coord, ev)


def close_apps_with_history(coord: Any, app_closer_mod: Any) -> list:
    """Run graceful app & Antigravity closure passing history_store safely across test stubs."""
    targets, close_ag = getattr(coord.config, "app_closing_targets", None), getattr(coord.config, "close_antigravity", True)
    mode_val = _hist_ctx(coord)[1]
    try: closed = app_closer_mod.close_user_applications(dry_run=coord.dry_run, logger=coord.logger, app_targets=targets, close_antigravity=close_ag, config=coord.config, history_store=coord.history_store, mode=mode_val)
    except TypeError: closed = app_closer_mod.close_user_applications(dry_run=coord.dry_run, logger=coord.logger, app_targets=targets, close_antigravity=close_ag, config=coord.config)
    try: app_closer_mod.close_antigravity_cleanly(dry_run=coord.dry_run, logger=coord.logger, enabled=close_ag, history_store=coord.history_store, mode=mode_val)
    except TypeError: app_closer_mod.close_antigravity_cleanly(dry_run=coord.dry_run, logger=coord.logger, enabled=close_ag)
    return closed


def apply_update_config_cmd(coord: Any, payload: Dict[str, Any], settings_cls: Any) -> None:
    """Apply queued UPDATE_CONFIG payload and record changed settings keys."""
    old_cfg = coord.config.to_dict()
    coord.update_config(settings_cls.from_dict(payload))
    record_settings_change(coord.history_store, old_cfg, coord.config.to_dict(), source="coordinator", emit_fn=coord.emit_event, mode=_hist_ctx(coord)[1])


def prepare_power_action_history(coord: Any, trigger_label: str, force: bool = False, failed: bool = False) -> Optional[Dict[str, Any]]:
    """Synchronously persist power dispatch (or failure), checkpoint WAL, and emit HISTORY_EVENT."""
    store, mode = _hist_ctx(coord)
    if store is None: return None
    action, dry = getattr(getattr(coord, "config", None), "target_action", "Shutdown"), (False if failed else bool(getattr(coord, "dry_run", False)))
    opts = {"status": "failed", "trigger_code": "power_action_failed"} if failed else {}
    try: rec = store.record_power_dispatch(action, dry_run=dry, mode=mode, reason=trigger_label, force=force, **opts)
    except Exception as exc: return _hist_err(coord, exc)
    coord.emit_event("HISTORY_EVENT", rec)
    return rec


def flush_before_power_action(coord: Any, release_lock_fn: Any = None) -> None:
    """Checkpoint history WAL and flush log handlers prior to OS power action."""
    store = _hist_ctx(coord)[0]
    if store is not None:
        try: store.checkpoint_wal()
        except Exception as exc: _hist_err(coord, exc)
    if coord.dry_run: return
    for handler in list(getattr(coord.logger, "handlers", [])):
        with suppress(Exception): handler.flush()


__all__ = ["resolve_target_mode", "read_idle_seconds", "clamp_effective_grace_window", "compute_waiting_deadline_ts", "is_ai_recheck_due", "has_input_tick_advanced", "build_state_payload", "build_telemetry_payload", "evaluate_waiting_gates", "evaluate_system_blockers", "record_coord_history", "record_coord_blocker", "clear_coord_blocker_latch", "record_coord_lifecycle", "close_apps_with_history", "apply_update_config_cmd", "prepare_power_action_history", "flush_before_power_action"]
