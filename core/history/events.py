# -*- coding: utf-8 -*-
"""
core.history.events: Event payload builders and 300s blocker cooldown tracker.
Zero tkinter dependencies; Rule 28 modularity compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from dataclasses import dataclass
import os
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

from core.history.models import BLOCKER_TITLES, HistoryEventInput, normalize_category

_ACTION_LABELS: Dict[str, str] = {
    "shutdown": "Shutdown",
    "hibernate": "Hibernate",
    "sleep": "Sleep",
    "lock screen": "Lock Screen",
    "lock": "Lock Screen",
}

_LIVE_POWER_SPEC: Dict[str, Tuple[str, str]] = {
    "Shutdown": ("shutdown_executed", "Clean Shutdown Executed"),
    "Hibernate": ("power_hibernate", "Hibernate Dispatched"),
    "Sleep": ("power_sleep", "Sleep Dispatched"),
    "Lock Screen": ("power_lock", "Lock Screen Dispatched"),
}

_POWER_SESSION_CODES = frozenset({
    "system_reboot", "pre_shutdown_grace", "wm_close_dispatched",
    "antigravity_terminated", "force_close_apps_executed", "monitor_power_off",
})


@dataclass(frozen=True)
class PowerEventOptions:
    """Optional overrides for build_power_event keeping signature <= 4 params."""

    trigger_code: str = ""
    status: str = "dispatched"
    source: str = "coordinator"
    force: bool = False


class BlockerCooldownTracker:
    """Thread-safe 300s onset deduplication tracker for inhibitor polling."""

    def __init__(self, cooldown_sec: float = 300.0) -> None:
        self.cooldown_sec = max(0.0, float(cooldown_sec))
        self._active_blockers: Dict[str, float] = {}
        self._lock = threading.Lock()

    def should_record(self, reason_key: str, now: Optional[float] = None) -> bool:
        """Return True if blocker onset should be recorded at timestamp `now`."""
        key = str(reason_key or "").strip().lower()
        if not key:
            return False
        ts = time.time() if now is None else float(now)
        with self._lock:
            last = self._active_blockers.get(key)
            if last is not None and (ts - last) < self.cooldown_sec:
                return False
            self._active_blockers[key] = ts
            return True

    def clear(self, reason_key: Optional[str] = None) -> None:
        """Clear latched blocker state globally or for a single blocker key."""
        with self._lock:
            if reason_key is None:
                self._active_blockers.clear()
            else:
                self._active_blockers.pop(str(reason_key).strip().lower(), None)

    def active_keys(self) -> Tuple[str, ...]:
        """Return tuple of currently latched blocker keys."""
        with self._lock:
            return tuple(self._active_blockers.keys())


def _normalize_power_action(action: str) -> str:
    """Normalize user/coordinator power action name."""
    raw = str(action or "Shutdown").strip()
    return _ACTION_LABELS.get(raw.lower(), raw or "Shutdown")


def _resolve_power_spec(norm_action: str, dry_run: bool, opts: PowerEventOptions) -> Tuple[str, str, str]:
    """Resolve (category, event_code, title) for a power dispatch event."""
    if dry_run:
        code = opts.trigger_code or "dry_run_power"
        return "dry_run", code, f"Dry-Run {norm_action} Simulated"
    if opts.status == "failed" or opts.trigger_code == "power_action_failed":
        return "power", "power_action_failed", f"{norm_action} Dispatch Failed"
    if norm_action == "Shutdown" and opts.force:
        code, title = "force_shutdown", "Force Shutdown Executed"
    else:
        code, title = _LIVE_POWER_SPEC.get(norm_action, ("shutdown_executed", f"{norm_action} Executed"))
    return "power", (opts.trigger_code or code), title


def build_power_event(
    action: str,
    dry_run: bool = False,
    mode: str = "",
    reason: str = "",
    **extra: Any,
) -> HistoryEventInput:
    """Build a HistoryEventInput for live or dry-run power actions."""
    base_opts = extra.get("options")
    opts = base_opts if isinstance(base_opts, PowerEventOptions) else PowerEventOptions(
        trigger_code=str(extra.get("trigger_code") or ""),
        status=str(extra.get("status") or "dispatched"),
        source=str(extra.get("source") or "coordinator"),
        force=bool(extra.get("force", False)),
    )
    norm_action = _normalize_power_action(action)
    category, event_code, title = _resolve_power_spec(norm_action, bool(dry_run), opts)
    return HistoryEventInput(
        category=category,
        event_code=event_code,
        title=title,
        reason=str(reason or "").strip(),
        mode=str(mode or "").strip(),
        target_action=norm_action,
        is_dry_run=bool(dry_run),
        status=opts.status,
        source=opts.source,
        pid=int(extra.get("pid", os.getpid())),
        timestamp_epoch=extra.get("timestamp_epoch"),
        event_uid=str(extra.get("event_uid") or ""),
        metadata=dict(extra.get("metadata") or {}),
    )


def build_blocker_event(
    reason_key: str,
    details: str = "",
    mode: str = "",
    source: str = "coordinator",
    **extra: Any,
) -> HistoryEventInput:
    """Build a HistoryEventInput for a system or waiting blocker onset."""
    key = str(reason_key or "unknown_blocker").strip().lower()
    title = BLOCKER_TITLES.get(key, f"Inhibitor Active ({key})")
    meta = dict(extra.get("metadata") or {})
    meta["blocker_key"] = key
    return HistoryEventInput(
        category="blockers",
        event_code="blocker_inhibitor",
        title=title,
        reason=str(details or key).strip(),
        mode=str(mode or "").strip(),
        status=str(extra.get("status") or ""),
        source=source,
        pid=int(extra.get("pid", os.getpid())),
        timestamp_epoch=extra.get("timestamp_epoch"),
        event_uid=str(extra.get("event_uid") or ""),
        metadata=meta,
    )


def build_session_event(
    event_code: str,
    title: str,
    reason: str = "",
    mode: str = "",
    **extra: Any,
) -> HistoryEventInput:
    """Build a HistoryEventInput for session, reboot, abort, or diagnostic events."""
    code = str(event_code or "session_event").strip().lower()
    is_dry = bool(extra.get("is_dry_run", False))
    default_cat = "power" if code in _POWER_SESSION_CODES else "sessions"
    cat = "dry_run" if is_dry else normalize_category(str(extra.get("category") or default_cat))
    return HistoryEventInput(
        category=cat,
        event_code=code,
        title=str(title),
        reason=str(reason or "").strip(),
        mode=str(mode or "").strip(),
        target_action=str(extra.get("target_action") or ""),
        is_dry_run=is_dry,
        status=str(extra.get("status") or ""),
        source=str(extra.get("source") or "lifecycle"),
        pid=int(extra.get("pid", os.getpid())),
        timestamp_epoch=extra.get("timestamp_epoch"),
        event_uid=str(extra.get("event_uid") or ""),
        metadata=dict(extra.get("metadata") or {}),
    )


def build_pause_event(
    event_code: str,
    title: str,
    reason: str = "",
    mode: str = "",
    **extra: Any,
) -> HistoryEventInput:
    """Build a HistoryEventInput for pause, snooze, arm, timer reset, or resume events."""
    code = str(event_code or "countdown_paused").strip().lower()
    is_dry = bool(extra.get("is_dry_run", False))
    cat = "dry_run" if is_dry else ("sessions" if code in ("countdown_resumed", "auto_resume") else "snoozes")
    meta = dict(extra.get("metadata") or {})
    for key in ("remaining_sec", "snooze_delta_sec", "trigger_kind"):
        if key in extra and extra[key] is not None:
            meta[key] = extra[key]
    meta.setdefault("trigger_kind", code)
    return HistoryEventInput(
        category=cat,
        event_code=code,
        title=str(title),
        reason=str(reason or "").strip(),
        mode=str(mode or "").strip(),
        is_dry_run=is_dry,
        status=str(extra.get("status") or ""),
        source=str(extra.get("source") or "coordinator"),
        pid=int(extra.get("pid", os.getpid())),
        timestamp_epoch=extra.get("timestamp_epoch"),
        event_uid=str(extra.get("event_uid") or ""),
        metadata=meta,
    )


def build_recovery_events(
    meta: Dict[str, Optional[str]],
    curr_boot: float,
    mode: str = "LIVE",
) -> List[HistoryEventInput]:
    """Build ordered [unexpected_exit?, system_reboot?] recovery events from session metadata."""
    events: List[HistoryEventInput] = []
    clean_exit = meta.get("active_session_clean_exit")
    last_action = meta.get("last_power_action") or ""
    if clean_exit == "0" and last_action not in ("Shutdown", "Hibernate"):
        prev_raw = meta.get("active_session_pid") or "0"
        try:
            prev_pid = int(prev_raw)
        except (TypeError, ValueError):
            prev_pid = 0
        events.append(build_session_event(
            "unexpected_exit", "Unexpected Termination Detected",
            reason=f"Prior session PID {prev_raw} did not exit cleanly",
            mode=mode, pid=prev_pid, source="lifecycle",
            metadata={"prev_session_id": str(meta.get("active_session_id") or ""), "prev_pid": prev_pid, "last_power_action": last_action},
        ))
    prev_boot_raw = meta.get("last_boot_time")
    try:
        prev_boot = float(prev_boot_raw) if prev_boot_raw is not None else None
    except (TypeError, ValueError):
        prev_boot = None
    if prev_boot is not None and curr_boot > prev_boot + 5.0:
        events.append(build_session_event(
            "system_reboot", "System Reboot Detected",
            reason=f"OS boot_time advanced (+{int(curr_boot - prev_boot)}s)",
            mode=mode, source="lifecycle",
            metadata={"boot_time_epoch": curr_boot, "prev_boot_time": prev_boot, "curr_boot_time": curr_boot},
        ))
    return events


def build_recovery_event(
    meta: Dict[str, Optional[str]],
    curr_boot: float,
    mode: str = "LIVE",
) -> Optional[HistoryEventInput]:
    """Legacy single-event wrapper returning first recovery event or None."""
    evs = build_recovery_events(meta, curr_boot, mode=mode)
    return evs[0] if evs else None


__all__ = [
    "PowerEventOptions",
    "BlockerCooldownTracker",
    "build_power_event",
    "build_blocker_event",
    "build_session_event",
    "build_pause_event",
    "build_recovery_events",
    "build_recovery_event",
]
