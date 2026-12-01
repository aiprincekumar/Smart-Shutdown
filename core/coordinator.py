# -*- coding: utf-8 -*-
"""core.coordinator: 4-layer lifecycle coordinator for Smart Shutdown."""

import time, queue, logging, threading
from pathlib import Path
from typing import Optional, Dict, Any, List, Union

from core.config import SettingsConfig, release_single_instance_lock
from core.models import LifecycleState, TargetMode, AntiGravityAIState, TelemetryEvent, UserCommand, DEFAULT_SIMULATION_SECONDS, resolve_mode_duration_seconds
import core.input_hook as input_hook, core.process_tree as process_tree
import core.waiting_gate as waiting_gate, core.app_closer as app_closer, core.shutdown_dispatcher as shutdown_dispatcher
from core.coordinator_helpers import (
    resolve_target_mode as _resolve_target_mode, read_idle_seconds, build_state_payload,
    build_telemetry_payload, evaluate_waiting_gates, evaluate_system_blockers,
    clear_coord_blocker_latch, record_coord_lifecycle, close_apps_with_history,
    apply_update_config_cmd, prepare_power_action_history, flush_before_power_action,
    clamp_effective_grace_window, compute_waiting_deadline_ts, is_ai_recheck_due,
)
from core.coordinator_monitoring import clear_disabled_hw_telemetry, evaluate_ai_if_enabled
from core.history import HistoryStore, finalize_power_dispatch, get_runtime_history_store, record_grace_event
from core.monitoring_registry import resolve_enabled_monitors
from core.telemetry_collector import TelemetryCollector, evaluate_hardware_block
from core.transcript_sentinel import TranscriptSentinel

logger_instance = logging.getLogger("SmartShutdown")
_EXEC_MODE_MAP = {"Demo (30s)": TargetMode.DEMO_30S, "Demo (10s)": TargetMode.DEMO_10S, "Simulation": TargetMode.SIMULATION, "Live": TargetMode.LIVE}


class SentinelCoordinator:
    """Coordinates redundant tracking lifecycle and executes application closing & shutdown."""

    def __init__(self, config: Optional[SettingsConfig] = None, brain_dir: Optional[Path] = None, dry_run: bool = False, logger: Optional[logging.Logger] = None, **kwargs: Any):
        history_store: Optional[HistoryStore] = kwargs.pop("history_store", None)
        self.config = config or SettingsConfig(); self.config.clamp()
        self.brain_dir, self.logger = brain_dir, logger or logger_instance
        self.history_store = history_store or get_runtime_history_store(logger=self.logger)
        if dry_run:
            self.target_mode, self.dry_run = TargetMode.SIMULATION, True
        else:
            self.target_mode = _EXEC_MODE_MAP.get(getattr(self.config, "execution_mode", "Live"), TargetMode.LIVE)
            self.dry_run = self.target_mode in (TargetMode.SIMULATION, TargetMode.DEMO_10S)

        self.state, self.ai_state = LifecycleState.IDLE_MONITORING, AntiGravityAIState.READY.value
        self._loop_counter = 0
        self._reset_ai_schedule()
        self.remaining_countdown_seconds = self._default_mode_seconds()
        self.baseline_input_tick = input_hook.get_last_input_tick()
        self.apps_closed = self.shutdown_dispatched = False
        self.closed_apps_list: List[Dict[str, Any]] = []
        self._last_active_count, self._last_subagent_count, self._last_summary = 0, 0, ""
        self._telemetry_collector, self._last_hw_telemetry = TelemetryCollector(), {}
        self.event_queue, self.command_queue = queue.Queue(), queue.Queue()
        self.is_paused, self.bypass_inhibitors = False, False
        self._worker_thread: Optional[threading.Thread] = None
        self._stop_event, self._demo_timer, self._state_lock = threading.Event(), None, threading.RLock()

    def _reset_ai_schedule(self) -> None:
        self._last_ai_eval_ts, self._waiting_deadline_ts = 0.0, None

    def _default_mode_seconds(self) -> int: return resolve_mode_duration_seconds(self.target_mode, self.config.master_shutdown_timer_min, getattr(self.config, "simulation_timer_sec", DEFAULT_SIMULATION_SECONDS))
    def _effective_grace_window(self) -> int: return clamp_effective_grace_window(self.target_mode, self.config.pre_shutdown_close_window_sec, self._default_mode_seconds())
    def effective_user_inactivity_threshold(self) -> float: return 10.0 if self.target_mode in (TargetMode.DEMO_30S, TargetMode.DEMO_10S) else float(self.config.user_inactivity_sec)

    def set_target_mode(self, mode: Union[TargetMode, str]) -> TargetMode:
        """Switch between LIVE, DEMO_30S, DEMO_10S, and SIMULATION modes."""
        prev_mode = self.target_mode.value
        self.target_mode = _resolve_target_mode(mode)
        if self._demo_timer and self._demo_timer.is_alive():
            self._demo_timer.cancel(); self._demo_timer = None
        if self.apps_closed:
            shutdown_dispatcher.abort_shutdown(dry_run=self.dry_run, logger=self.logger); self.apps_closed = False
        self.dry_run = self.target_mode in (TargetMode.SIMULATION, TargetMode.DEMO_10S)
        clear_coord_blocker_latch(self); self._reset_ai_schedule()
        self.state = LifecycleState.IDLE_MONITORING
        self.is_paused = self.shutdown_dispatched = False
        self.remaining_countdown_seconds = self._default_mode_seconds()
        self.baseline_input_tick = input_hook.get_last_input_tick()
        payload = self._state_payload(remaining=self.remaining_countdown_seconds, is_paused=self.is_paused, mode=self.target_mode.value)
        for ev in ("STATE_CHANGE", "TELEMETRY", "MODE_CHANGE"): self.emit_event(ev, payload)
        self.logger.info(f"[COORDINATOR] Mode -> {self.target_mode.value} (dry_run={self.dry_run})")
        if prev_mode != self.target_mode.value:
            record_coord_lifecycle(self, "mode_changed", "Execution Mode Changed", f"{prev_mode} -> {self.target_mode.value}", metadata={"prev_mode": prev_mode, "new_mode": self.target_mode.value, "dry_run": self.dry_run, "countdown_sec": self.remaining_countdown_seconds})
        return self.target_mode

    def toggle_bypass_inhibitors(self) -> bool:
        self.bypass_inhibitors = not self.bypass_inhibitors
        self.emit_event("TELEMETRY", self._state_payload(bypass_inhibitors=self.bypass_inhibitors))
        record_coord_lifecycle(self, "bypass_toggled", "Blocker Bypass Toggled", "ACTIVE (Blockers Bypassed)" if self.bypass_inhibitors else "OFF (Normal Thresholds)", metadata={"bypass_active": self.bypass_inhibitors})
        return self.bypass_inhibitors

    def attach_event_queue(self, event_q: queue.Queue) -> None: self.event_queue = event_q
    def post_command(self, cmd: UserCommand) -> None: self.command_queue.put_nowait(cmd)

    def emit_event(self, event_type: str, data: Dict[str, Any]) -> None:
        try: self.event_queue.put_nowait(TelemetryEvent(event_type=event_type, timestamp=time.time(), data=data))
        except Exception: pass

    def _emit_state(self, **kwargs: Any) -> None: self.emit_event("STATE_CHANGE", self._state_payload(**kwargs))
    def _emit_ai(self, **kwargs: Any) -> None: self.emit_event("AI_STATE_CHANGE", {"ai_state": self.ai_state, "workers": self._last_subagent_count, **kwargs})

    def _read_idle_seconds(self) -> float: return read_idle_seconds(input_hook)
    def _state_payload(self, **kwargs: Any) -> Dict[str, Any]: return build_state_payload(self, input_hook, kwargs)
    def _build_telemetry_payload(self, hw: Optional[Dict[str, Any]] = None) -> Dict[str, Any]: return build_telemetry_payload(self, hw=hw)

    def _get_waiting_mode_enum(self) -> waiting_gate.WaitingMode:
        m = (self.config.waiting_mode or "").strip().lower()
        if "unlimited" in m: return waiting_gate.WaitingMode.UNLIMITED
        return waiting_gate.WaitingMode.FIXED_TIMER if "timer" in m else waiting_gate.WaitingMode.HYBRID

    def step_user_inactivity_check(self) -> bool:
        """Step 1: Check physical inactivity. Transitions to AI_EVALUATION when idle."""
        if self.target_mode in (TargetMode.DEMO_30S, TargetMode.DEMO_10S) and self.state in (LifecycleState.COUNTDOWN_ACTIVE, LifecycleState.PRE_SHUTDOWN_GRACE):
            return True
        thresh = self.effective_user_inactivity_threshold()
        if input_hook.is_user_idle(threshold_seconds=thresh):
            if self.state == LifecycleState.IDLE_MONITORING: self._reset_ai_schedule()
            self.state = LifecycleState.AI_EVALUATION
            self.logger.info(f"[COORDINATOR] User idle (>= {thresh}s) -> {self.state.value}.")
            self._emit_state(reason="user_idle"); return True
        if self.state != LifecycleState.IDLE_MONITORING:
            self._reset_ai_schedule(); self.state = LifecycleState.IDLE_MONITORING; self._emit_state(reason="user_active")
        return False

    def _evaluate_waiting_gates(self, eval_res: Dict[str, Any]) -> Optional[Dict[str, Any]]: return evaluate_waiting_gates(self, eval_res, waiting_gate)
    def _evaluate_system_blockers(self, eval_res: Dict[str, Any]) -> Optional[Dict[str, Any]]: return evaluate_system_blockers(self, eval_res, process_tree, evaluate_hardware_block)

    def _update_ai_snapshot(self, eval_res: Dict[str, Any], emit: bool = True) -> None:
        self._last_active_count, self._last_subagent_count, self._last_summary = eval_res.get("active_count", 0), eval_res.get("subagent_count", 0), eval_res.get("summary", "")
        active_ai = self._last_active_count > 0 or self._last_subagent_count > 0
        new_ai = AntiGravityAIState.INPUT_PENDING.value if eval_res.get("waiting_count", 0) > 0 else (AntiGravityAIState.WORKING.value if active_ai else AntiGravityAIState.READY.value)
        if emit or new_ai != self.ai_state:
            self.ai_state = new_ai
            self._emit_ai(summary=self._last_summary, active_count=self._last_active_count, subagent_count=self._last_subagent_count)

    def _ai_recheck_due(self, now: Optional[float] = None) -> bool: return is_ai_recheck_due(self, now=now)

    def step_ai_evaluation(self, idle_buffer: int = 30) -> Dict[str, Any]:
        """Step 2: Inspect transcripts, process tree, waiting gates, and hardware limits."""
        self._last_ai_eval_ts = time.monotonic()
        eval_res = evaluate_ai_if_enabled(self, idle_buffer=idle_buffer, emit=True, sentinel_cls=TranscriptSentinel)
        for check in (self._evaluate_waiting_gates, self._evaluate_system_blockers):
            blocked = check(eval_res)
            if blocked:
                self._waiting_deadline_ts = compute_waiting_deadline_ts(self, blocked, waiting_gate.WaitingMode.UNLIMITED)
                return blocked
        self._waiting_deadline_ts = None
        self.state, self.ai_state = LifecycleState.COUNTDOWN_ACTIVE, AntiGravityAIState.READY.value
        clear_coord_blocker_latch(self)
        self.remaining_countdown_seconds, self.baseline_input_tick = self._default_mode_seconds(), input_hook.get_last_input_tick()
        self.logger.info(f"[COORDINATOR] Armed countdown: {self.remaining_countdown_seconds}s.")
        self._emit_ai(reason="all_tasks_complete", active_count=0, subagent_count=0)
        self._emit_state(remaining=self.remaining_countdown_seconds)
        record_coord_lifecycle(self, "countdown_armed", "Countdown Armed", f"{self.remaining_countdown_seconds}s remaining", metadata={"trigger_kind": "countdown_armed", "remaining_sec": self.remaining_countdown_seconds})
        return {"status": "READY_COUNTDOWN", "eval_res": eval_res}

    def check_physical_interrupt(self, current_tick: Optional[int] = None) -> bool:
        """Check for physical mouse/keyboard activity during countdown."""
        if self.is_paused: return False
        curr = current_tick if current_tick is not None else input_hook.get_last_input_tick()
        if self.baseline_input_tick > 0 and curr > self.baseline_input_tick:
            self.logger.warning(f"[COORDINATOR] Physical input detected ({curr} > {self.baseline_input_tick}).")
            if self.apps_closed: shutdown_dispatcher.abort_shutdown(dry_run=self.dry_run, logger=self.logger)
            self.remaining_countdown_seconds, self.apps_closed = self._default_mode_seconds(), False
            self.state, self.baseline_input_tick = LifecycleState.IDLE_MONITORING, curr
            clear_coord_blocker_latch(self); self._emit_state(reason="physical_interrupt")
            record_coord_lifecycle(self, "physical_interrupt", "Physical Input Interrupt", f"Input tick {curr}"); return True
        return False

    def _close_apps_for_shutdown(self) -> None:
        self.closed_apps_list = close_apps_with_history(self, app_closer)
        self.apps_closed = True

    def _dispatch_power_action(self) -> bool:
        action = getattr(self.config, "target_action", "Shutdown")
        kw = {"dry_run": self.dry_run, "delay_seconds": 0, "logger": self.logger, "history_store": self.history_store, "recorded_by_caller": True}
        return shutdown_dispatcher.execute_shutdown(**kw) if action == "Shutdown" else shutdown_dispatcher.execute_shutdown(target_action=action, **kw)

    def _handle_grace_closing(self, grace_window: int) -> None:
        self.state = LifecycleState.PRE_SHUTDOWN_GRACE
        self.logger.warning(f"[COORDINATOR] Grace window ({self.remaining_countdown_seconds}s <= {grace_window}s). Broadcasting WM_CLOSE.")
        self._close_apps_for_shutdown(); self._emit_state(apps_closed=True)
        record_grace_event(self.history_store, self.emit_event, {"mode": self.target_mode.value, "dry_run": self.dry_run, "grace_sec": grace_window, "remaining_sec": self.remaining_countdown_seconds, "target_action": getattr(self.config, "target_action", "Shutdown"), "apps_closed_count": len(self.closed_apps_list)})

    def _flush_before_power_action(self) -> None: flush_before_power_action(self, release_single_instance_lock)

    def _execute_power_sequence(self, trigger_label: str, force: bool = False) -> None:
        pre_rec = prepare_power_action_history(self, trigger_label, force=force)
        self._flush_before_power_action()
        self.shutdown_dispatched = self._dispatch_power_action()
        if not self.shutdown_dispatched and not self.dry_run:
            finalize_power_dispatch(self.history_store, pre_rec, False, emit_fn=self.emit_event, reason=f"{trigger_label} failed", force=force, mode=self.target_mode.value, action=getattr(self.config, "target_action", "Shutdown"))
        self._emit_state(shutdown_dispatched=self.shutdown_dispatched)
        if self.target_mode in (TargetMode.SIMULATION, TargetMode.DEMO_30S, TargetMode.DEMO_10S) or self.dry_run:
            self._schedule_demo_reset()

    def _handle_countdown_zero(self) -> None:
        self.state = LifecycleState.SHUTDOWN_EXECUTED
        self.logger.critical("[COORDINATOR] Countdown 00:00! Dispatching power action.")
        self._execute_power_sequence("Countdown 00:00 reached", force=False)

    def tick_countdown(self, step_seconds: int = 1) -> Dict[str, Any]:
        """Advance the countdown timer unless paused."""
        if self.state not in (LifecycleState.COUNTDOWN_ACTIVE, LifecycleState.PRE_SHUTDOWN_GRACE):
            return {"state": self.state, "remaining": self.remaining_countdown_seconds}
        if not self.is_paused: self.remaining_countdown_seconds = max(0, self.remaining_countdown_seconds - step_seconds)
        grace = self._effective_grace_window()
        if self.remaining_countdown_seconds <= grace and not self.apps_closed and not self.is_paused: self._handle_grace_closing(grace)
        if self.remaining_countdown_seconds <= 0 and not self.shutdown_dispatched and not self.is_paused: self._handle_countdown_zero()
        res = self._state_payload(remaining=self.remaining_countdown_seconds, apps_closed=self.apps_closed, shutdown_dispatched=self.shutdown_dispatched, is_paused=self.is_paused, grace=grace)
        self.emit_event("TICK", res); return res

    def start_countdown(self, seconds: Optional[int] = None) -> None:
        if seconds is not None: self.remaining_countdown_seconds = int(seconds)
        self.state, self.is_paused, self.baseline_input_tick = LifecycleState.COUNTDOWN_ACTIVE, False, input_hook.get_last_input_tick()
        self.logger.info(f"[COORDINATOR] Countdown started: {self.remaining_countdown_seconds}s.")
        self._emit_state(remaining=self.remaining_countdown_seconds, is_paused=False)
        record_coord_lifecycle(self, "countdown_armed", "Countdown Armed", f"{self.remaining_countdown_seconds}s remaining", metadata={"trigger_kind": "countdown_armed", "remaining_sec": self.remaining_countdown_seconds})

    def pause_countdown(self) -> None:
        with self._state_lock:
            was_paused = self.is_paused; self.is_paused = True
            self.baseline_input_tick = input_hook.get_last_input_tick()
            self._emit_state(remaining=self.remaining_countdown_seconds, is_paused=True)
            if not was_paused: record_coord_lifecycle(self, "countdown_paused", "Countdown Paused", f"Remaining: {self.remaining_countdown_seconds}s", metadata={"remaining_sec": self.remaining_countdown_seconds})

    def resume_countdown(self) -> None:
        with self._state_lock:
            was_paused = self.is_paused; self.is_paused = False
            self.baseline_input_tick = input_hook.get_last_input_tick()
            if self.state == LifecycleState.IDLE_MONITORING: self.state = LifecycleState.COUNTDOWN_ACTIVE
            self._emit_state(remaining=self.remaining_countdown_seconds, is_paused=False)
            if was_paused: record_coord_lifecycle(self, "countdown_resumed", "Countdown Resumed", f"Remaining: {self.remaining_countdown_seconds}s", metadata={"remaining_sec": self.remaining_countdown_seconds})

    def snooze_countdown(self, seconds: int = 300) -> int:
        with self._state_lock:
            self.remaining_countdown_seconds += int(seconds)
            self.baseline_input_tick = input_hook.get_last_input_tick()
            if self.state == LifecycleState.PRE_SHUTDOWN_GRACE and self.remaining_countdown_seconds > self._effective_grace_window():
                if self.apps_closed:
                    shutdown_dispatcher.abort_shutdown(dry_run=self.dry_run, logger=self.logger); self.apps_closed = False
                self.state = LifecycleState.COUNTDOWN_ACTIVE
                self._emit_state(reason="snoozed", remaining=self.remaining_countdown_seconds, is_paused=self.is_paused)
            self.emit_event("TICK", self._state_payload(remaining=self.remaining_countdown_seconds, is_paused=self.is_paused))
            record_coord_lifecycle(self, "user_snooze", "User Snooze Activated", f"+{int(seconds) // 60}m ({int(seconds)}s)", metadata={"snooze_delta_sec": int(seconds), "remaining_sec": self.remaining_countdown_seconds})
            return self.remaining_countdown_seconds

    def _schedule_demo_reset(self, delay_sec: float = 5.0) -> None:
        if self._demo_timer and self._demo_timer.is_alive(): self._demo_timer.cancel()
        self._demo_timer = threading.Timer(delay_sec, self.reset_to_idle, kwargs={"reason": "demo_completed"})
        self._demo_timer.daemon = True; self._demo_timer.start()

    def reset_to_idle(self, reason: str = "demo_completed") -> None:
        self.is_paused = self.apps_closed = self.shutdown_dispatched = False; self._reset_ai_schedule()
        self.state, self.remaining_countdown_seconds, self.baseline_input_tick = LifecycleState.IDLE_MONITORING, self._default_mode_seconds(), input_hook.get_last_input_tick()
        self._emit_state(reason=reason, remaining=self.remaining_countdown_seconds)

    def cancel_and_reset(self) -> None:
        if self.apps_closed: shutdown_dispatcher.abort_shutdown(dry_run=self.dry_run, logger=self.logger)
        clear_coord_blocker_latch(self); self.reset_to_idle(reason="user_cancelled")
        record_coord_lifecycle(self, "user_abort", "Countdown Aborted by User", "User cancelled countdown")

    def force_shutdown_now(self) -> None:
        self.logger.warning("[COORDINATOR] Force shutdown requested.")
        if not self.apps_closed: self._close_apps_for_shutdown()
        self.remaining_countdown_seconds, self.state = 0, LifecycleState.SHUTDOWN_EXECUTED
        self._execute_power_sequence("Manual force shutdown", force=True)

    def update_config(self, new_config: SettingsConfig) -> None:
        self.config = new_config; self.config.clamp(); self._reset_ai_schedule()
        enabled = resolve_enabled_monitors(self.config)
        self._last_hw_telemetry = clear_disabled_hw_telemetry(self._last_hw_telemetry, enabled)
        if not enabled.get("ai", True):
            self._last_active_count = self._last_subagent_count = 0; self._last_summary = ""; self.ai_state = AntiGravityAIState.READY.value
            if self.state == LifecycleState.WAITING_USER_PROMPT: self.state = LifecycleState.AI_EVALUATION
        if self.state == LifecycleState.IDLE_MONITORING: self.remaining_countdown_seconds = self._default_mode_seconds()
        self.emit_event("CONFIG_UPDATED", self.config.to_dict())
        self.emit_event("TELEMETRY", self._build_telemetry_payload())

    def start_background_loop(self, poll_interval: float = 1.0) -> None:
        if self._worker_thread is not None and self._worker_thread.is_alive(): return
        self._stop_event.clear()
        self._worker_thread = threading.Thread(target=self._background_run_loop, args=(poll_interval,), daemon=True, name="SentinelCoordinatorWorker")
        self._worker_thread.start()

    def stop_background_loop(self, timeout: float = 2.0) -> None:
        self._stop_event.set()
        if self._worker_thread is not None and self._worker_thread.is_alive():
            self._worker_thread.join(timeout=timeout); self._worker_thread = None

    def _execute_command(self, cmd: UserCommand) -> None:
        t, payload = cmd.command_type, cmd.payload or {}
        dispatch = {"PAUSE": self.pause_countdown, "RESUME": self.resume_countdown, "CANCEL": self.cancel_and_reset, "FORCE_SHUTDOWN": self.force_shutdown_now}
        if t in dispatch: dispatch[t](); return
        if t == "SNOOZE": self.snooze_countdown(payload.get("seconds", 300))
        elif t == "UPDATE_CONFIG" and cmd.payload: apply_update_config_cmd(self, payload, SettingsConfig)
        elif t == "SET_MODE" and cmd.payload: self.set_target_mode(payload.get("mode", "LIVE"))

    def _process_pending_commands(self) -> None:
        while not self.command_queue.empty():
            try: self._execute_command(self.command_queue.get_nowait())
            except Exception as e: self.logger.error(f"[COORDINATOR] Command error: {e}")

    def _poll_ai_state(self) -> None:
        try: evaluate_ai_if_enabled(self, idle_buffer=30, emit=False, sentinel_cls=TranscriptSentinel)
        except Exception: pass

    def _step_background_state(self) -> None:
        if self.is_paused: return
        if self.state in (LifecycleState.COUNTDOWN_ACTIVE, LifecycleState.PRE_SHUTDOWN_GRACE):
            self.check_physical_interrupt(); self.tick_countdown(1); return
        if self.state == LifecycleState.IDLE_MONITORING:
            self.step_user_inactivity_check(); return
        if self.state in (LifecycleState.AI_EVALUATION, LifecycleState.WAITING_USER_PROMPT):
            if not input_hook.is_user_idle(threshold_seconds=self.effective_user_inactivity_threshold()):
                self.step_user_inactivity_check()
            elif self._ai_recheck_due():
                self.step_ai_evaluation()

    def _interruptible_sleep(self, duration: float, step: float = 0.2) -> None:
        for _ in range(max(1, int(duration / step))):
            if self._stop_event.is_set(): break
            time.sleep(step)

    def _background_run_loop(self, poll_interval: float) -> None:
        while not self._stop_event.is_set():
            try:
                self._process_pending_commands()
                self._last_hw_telemetry = self._telemetry_collector.sample(self.config)
                with self._state_lock:
                    self._step_background_state()
                    if self._loop_counter % 2 == 0 and self.state not in (LifecycleState.AI_EVALUATION, LifecycleState.WAITING_USER_PROMPT):
                        self._poll_ai_state()
                    self._loop_counter += 1
                    self.emit_event("TELEMETRY", self._build_telemetry_payload(self._last_hw_telemetry))
            except Exception as exc:
                self.logger.error(f"[COORDINATOR] Worker loop error: {exc}")
            self._interruptible_sleep(poll_interval, 0.2)


__all__ = ["LifecycleState", "TargetMode", "AntiGravityAIState", "TelemetryEvent", "UserCommand", "SentinelCoordinator"]
