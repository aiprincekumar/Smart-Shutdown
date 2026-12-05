# -*- coding: utf-8 -*-
"""
core.history.dispatch: Thin Rule 28 history persistence dispatchers for backend,
closer, killer, DPMS, settings, tray/HUD, instance lock, and CLI scripts.
Zero tkinter dependencies; Rule 28 modularity compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import os
from typing import Any, Dict, Iterable, Optional

from core.history.events import build_session_event


def _emit_safe(emit_fn: Any, rec: Optional[Dict[str, Any]]) -> None:
    """Emit HISTORY_EVENT safely without propagating callback failures."""
    if emit_fn is not None and rec is not None:
        try:
            emit_fn("HISTORY_EVENT", rec)
        except Exception:
            pass


def record_store_event(store: Any, ev_input: Any, emit_fn: Any = None, checkpoint: bool = False) -> Optional[Dict[str, Any]]:
    """Persist one HistoryEventInput safely and optionally emit HISTORY_EVENT."""
    if store is None or ev_input is None:
        return None
    try:
        rec = store.record_event(ev_input, checkpoint=checkpoint)
    except Exception:
        return None
    _emit_safe(emit_fn, rec)
    return rec


def record_grace_event(store: Any, emit_fn: Any, ctx: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Record pre_shutdown_grace to power_events or dry_run_events when dry_run=True."""
    dry_run = bool(ctx.get("dry_run", False))
    action = str(ctx.get("target_action") or "Shutdown")
    grace_sec, rem_sec = int(ctx.get("grace_sec", 0) or 0), int(ctx.get("remaining_sec", 0) or 0)
    closed_cnt = int(ctx.get("apps_closed_count", 0) or 0)
    meta: Dict[str, Any] = {"grace_sec": grace_sec, "remaining_sec": rem_sec, "apps_closed_count": closed_cnt, "action_type": "Pre-Shutdown Grace"}
    if dry_run:
        meta.update({"original_category": "power", "simulated_action": action, "simulated_count": closed_cnt})
    ev = build_session_event(
        "pre_shutdown_grace", "Pre-Shutdown Grace (Dry-Run)" if dry_run else "Pre-Shutdown Grace Window",
        reason=str(ctx.get("reason") or f"Remaining {rem_sec}s <= {grace_sec}s ({closed_cnt} app(s))"),
        mode=str(ctx.get("mode") or ""), category="dry_run" if dry_run else "power", is_dry_run=dry_run,
        target_action=action, status="simulated" if dry_run else "dispatched",
        source=str(ctx.get("source") or "coordinator"), metadata=meta,
    )
    return record_store_event(store, ev, emit_fn=emit_fn)


def _norm_closed_items(kind: str, items: Optional[Iterable[Any]]) -> tuple:
    """Normalize app-closer items into (event_title, action_type, metadata, count)."""
    seq = list(items or ())
    if kind == "antigravity_terminated":
        pids = [int(x["pid"]) if isinstance(x, dict) else int(x) for x in seq]
        names = [str(x.get("name") or "") for x in seq if isinstance(x, dict)]
        return "Antigravity Terminated", "Terminate Antigravity", {"pids": pids, "names": names}, len(pids)
    wins = [{"pid": int(w.get("pid", 0)), "process_name": str(w.get("process_name") or ""), "title": str(w.get("title") or "")} for w in seq if isinstance(w, dict)]
    return "Grace WM_CLOSE Dispatched", "Grace WM_CLOSE", {"windows": wins}, len(wins)


def record_app_close_event(store: Any, kind: str, items: Optional[Iterable[Any]], dry_run: bool = False, **extra: Any) -> Optional[Dict[str, Any]]:
    """Record wm_close_dispatched or antigravity_terminated to power/dry_run tables."""
    if store is None:
        return None
    title, act_type, meta, cnt = _norm_closed_items(kind, items)
    meta.update({"apps_closed_count": cnt, "action_type": act_type})
    if dry_run:
        title = f"{act_type} Simulated"
        meta.update({"original_category": "power", "simulated_action": act_type, "simulated_count": cnt})
    ev = build_session_event(
        kind, title, reason=str(extra.get("reason") or f"{'Simulated' if dry_run else 'Dispatched'} {act_type} ({cnt})"),
        mode=str(extra.get("mode") or ""), category="dry_run" if dry_run else "power", is_dry_run=bool(dry_run),
        target_action=act_type, status="simulated" if dry_run else "dispatched",
        source=str(extra.get("source") or "app_closer"), metadata=meta,
    )
    return record_store_event(store, ev, emit_fn=extra.get("emit_fn"))


def record_force_close_event(store: Any, items: Optional[Iterable[Any]], dry_run: bool = False, **extra: Any) -> Optional[Dict[str, Any]]:
    """Record force_close_apps_simulated (dry_run) or force_close_apps_executed (power)."""
    if store is None:
        return None
    procs = [{"pid": int(c.get("pid", 0)), "name": str(c.get("name") or ""), **({"reason": str(c["reason"])} if c.get("reason") else {})} for c in (items or ()) if isinstance(c, dict)]
    cnt = len(procs)
    code = "force_close_apps_simulated" if dry_run else "force_close_apps_executed"
    meta: Dict[str, Any] = {"apps_closed_count": cnt, "action_type": "Force Close Apps", "processes": procs}
    if dry_run:
        meta.update({"dry_run": True, "original_category": "power", "simulated_action": "Force Close Apps", "simulated_count": cnt})
    else:
        meta["is_forced"] = 1
    ev = build_session_event(
        code, "Force Close Apps Simulated" if dry_run else "Force Close Apps Executed",
        reason=str(extra.get("reason") or f"{'Simulated' if dry_run else 'Force closed'} {cnt} process(es)"),
        mode=str(extra.get("mode") or ""), category="dry_run" if dry_run else "power", is_dry_run=bool(dry_run),
        target_action="Force Close Apps", status="simulated" if dry_run else "dispatched",
        source=str(extra.get("source") or "killer"), metadata=meta,
    )
    return record_store_event(store, ev, emit_fn=extra.get("emit_fn"))


def record_dpms_event(store: Any, ok: bool, method: str, source: str = "dpms", **extra: Any) -> Optional[Dict[str, Any]]:
    """Record monitor_power_off to power_events with dispatch status and method."""
    if store is None:
        return None
    ev = build_session_event(
        "monitor_power_off", "Monitor Display Sleep Dispatched" if ok else "Monitor Display Sleep Failed",
        reason=f"DPMS off via {method}" if ok else f"DPMS off failed ({method})",
        mode=str(extra.get("mode") or ""), category="power", target_action="Monitor DPMS Off",
        status="dispatched" if ok else "failed", source=str(source or "dpms"),
        metadata={"method": str(method or ""), "action_type": "Monitor DPMS Off"},
    )
    return record_store_event(store, ev, emit_fn=extra.get("emit_fn"))


def _compute_settings_diff(old_dict: Dict[str, Any], new_dict: Dict[str, Any]) -> Dict[str, Any]:
    """Compute compact field-level diff across old and new SettingsConfig dicts."""
    changed: Dict[str, Any] = {}
    for key in sorted(set(old_dict) | set(new_dict)):
        old_v, new_v = old_dict.get(key), new_dict.get(key)
        if old_v == new_v:
            continue
        if isinstance(old_v, dict) and isinstance(new_v, dict):
            changed[key] = {sk: {"old": old_v.get(sk), "new": new_v.get(sk)} for sk in sorted(set(old_v) | set(new_v)) if old_v.get(sk) != new_v.get(sk)}
        else:
            changed[key] = {"old": old_v, "new": new_v}
    return changed


def record_settings_change(store: Any, old_dict: Dict[str, Any], new_dict: Dict[str, Any], source: str = "gui", **extra: Any) -> Optional[Dict[str, Any]]:
    """Record settings_saved diff when config fields actually changed."""
    if store is None:
        return None
    changed = _compute_settings_diff(old_dict or {}, new_dict or {})
    if not changed:
        return None
    keys = sorted(changed.keys())
    ev = build_session_event(
        "settings_saved", "Settings Saved", reason=str(extra.get("reason") or f"Updated: {', '.join(keys)}"),
        mode=str(extra.get("mode") or ""), category="sessions", source=str(source or "gui"),
        metadata={"config_changed_keys": keys, "changed": changed},
    )
    return record_store_event(store, ev, emit_fn=extra.get("emit_fn"), checkpoint=bool(extra.get("checkpoint", False)))


def record_startup_event(store: Any, enabled: bool, mini_hud: bool, source: str = "gui", **extra: Any) -> Optional[Dict[str, Any]]:
    """Record startup_toggled into session_events."""
    if store is None:
        return None
    is_en = bool(enabled)
    meta: Dict[str, Any] = {"startup_enabled": 1 if is_en else 0, "mini_hud": bool(mini_hud)}
    for k in ("countdown", "idle_buffer", "launch_mode", "hud_style", "silent_startup"):
        if k in extra and extra[k] is not None:
            meta[k] = extra[k]
    ev = build_session_event(
        "startup_toggled", f"Windows Startup {'Enabled' if is_en else 'Disabled'}",
        reason=str(extra.get("reason") or f"Mini-HUD={bool(mini_hud)}"),
        mode=str(extra.get("mode") or ""), category="sessions", source=str(source or "gui"), metadata=meta,
    )
    return record_store_event(store, ev, emit_fn=extra.get("emit_fn"), checkpoint=bool(extra.get("checkpoint", False)))


def finalize_power_dispatch(store: Any, pre_rec: Optional[Dict[str, Any]], ok: bool, emit_fn: Any = None, **extra: Any) -> Optional[Dict[str, Any]]:
    """Mark pre-logged power dispatch failed in-place, or insert failed row when pre_rec is None."""
    if store is None or ok or bool(extra.get("dry_run", False)):
        return pre_rec
    reason, checkpoint = str(extra.get("reason") or "OS power dispatch failed"), bool(extra.get("checkpoint", True))
    uid = pre_rec.get("event_uid") if isinstance(pre_rec, dict) else None
    if uid:
        try:
            updated = store.mark_power_dispatch_failed(str(uid), reason, checkpoint=checkpoint)
            if updated is not None:
                _emit_safe(emit_fn, updated)
                return updated
        except Exception:
            pass
    try:
        rec = store.record_power_dispatch(
            str(extra.get("action") or "Shutdown"), dry_run=False, mode=str(extra.get("mode") or ""),
            reason=reason, force=bool(extra.get("force", False)), status="failed",
            trigger_code="power_action_failed", source=str(extra.get("source") or "coordinator"), checkpoint=checkpoint,
        )
    except Exception:
        return None
    _emit_safe(emit_fn, rec)
    return rec


def record_tray_or_hud_event(store: Any, event_code: str, title: str, **extra: Any) -> Optional[Dict[str, Any]]:
    """Record tray_docked, mini_hud_toggled, window_restored, or settings_reset."""
    if store is None:
        return None
    ev = build_session_event(
        event_code, title, reason=str(extra.get("reason") or ""), mode=str(extra.get("mode") or ""),
        category="sessions", source=str(extra.get("source") or "gui"), metadata=dict(extra.get("metadata") or {}),
    )
    return record_store_event(store, ev, emit_fn=extra.get("emit_fn"), checkpoint=bool(extra.get("checkpoint", False)))


def record_lock_event(store: Any, terminated_pids: Optional[Iterable[int]], lock_file: str = "", **extra: Any) -> Optional[Dict[str, Any]]:
    """Record instance_lock_acquired or stale_instance_terminated."""
    if store is None:
        return None
    pids = [int(p) for p in (terminated_pids or ())]
    code = "stale_instance_terminated" if pids else "instance_lock_acquired"
    title = "Stale Instance Terminated" if pids else "Single Instance Lock Acquired"
    default_reason = f"Terminated stale PID(s): {', '.join(str(p) for p in pids)}" if pids else f"Lock acquired by PID {os.getpid()}"
    ev = build_session_event(
        code, title, reason=str(extra.get("reason") or default_reason), mode=str(extra.get("mode") or ""),
        category="sessions", source=str(extra.get("source") or "instance_lock"), pid=pids[0] if pids else os.getpid(),
        metadata={"terminated_pids": pids, "my_pid": os.getpid(), "lock_file": str(lock_file or "")},
    )
    return record_store_event(store, ev, emit_fn=extra.get("emit_fn"), checkpoint=bool(extra.get("checkpoint", False)))


def record_abort_script_event(store: Any, killed_pids: Optional[Iterable[int]], shutdown_abort_rc: int, **extra: Any) -> Optional[Dict[str, Any]]:
    """Record user_abort / monitor_terminated emitted by scripts/06."""
    if store is None:
        return None
    pids, cleaned = [int(p) for p in (killed_pids or ())], list(extra.get("cleaned_locks") or ())
    aborted_os = shutdown_abort_rc == 0
    if not aborted_os and not pids and not cleaned:
        return None
    parts = (["shutdown.exe /a succeeded"] if aborted_os else []) + ([f"Killed PID(s): {', '.join(str(p) for p in pids)}"] if pids else []) + ([f"Cleaned locks: {len(cleaned)}"] if cleaned else [])
    ev = build_session_event(
        "user_abort" if aborted_os else "monitor_terminated",
        "Shutdown Aborted & Monitor Exited" if aborted_os else "Background Monitor Terminated",
        reason=str(extra.get("reason") or "; ".join(parts)), mode=str(extra.get("mode") or ""),
        category="sessions", source=str(extra.get("source") or "script_06"), pid=pids[0] if pids else os.getpid(),
        metadata={"shutdown_abort_rc": shutdown_abort_rc, "killed_pids": pids, "cleaned_locks": cleaned},
    )
    return record_store_event(store, ev, emit_fn=extra.get("emit_fn"), checkpoint=bool(extra.get("checkpoint", True)))


__all__ = [
    "record_store_event", "record_grace_event", "record_app_close_event",
    "record_force_close_event", "record_dpms_event", "record_settings_change",
    "record_startup_event", "finalize_power_dispatch", "record_tray_or_hud_event",
    "record_lock_event", "record_abort_script_event",
]
