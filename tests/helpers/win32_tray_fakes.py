# -*- coding: utf-8 -*-
"""tests.helpers.win32_tray_fakes: Deterministic fake Win32 and Tk doubles."""

from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import MagicMock, patch


def unwrap_hwnd(val) -> int:
    """Unwrap ctypes handle or int into Python int."""
    raw = getattr(val, "value", val)
    return int(raw) if raw is not None else 0


def make_fake_user32(z_order: list[int], specs: dict[int, dict], fg_hwnd: int = 0):
    """Build fake user32 with Z-order walk, style tracking, and SetWindowPos log."""
    nxt = {z_order[i]: (z_order[i + 1] if i + 1 < len(z_order) else 0) for i in range(len(z_order))}
    ex_state = {k: int(v.get("ex_style", 0)) for k, v in specs.items()}
    swp_calls: list[tuple] = []

    def _rect(hwnd, ptr):
        l, t, r, b = specs.get(unwrap_hwnd(hwnd), {}).get("rect", (0, 0, 0, 0))
        ptr._obj.left, ptr._obj.top, ptr._obj.right, ptr._obj.bottom = l, t, r, b
        return 1 if unwrap_hwnd(hwnd) in specs else 0

    def _mon(hmon, ptr):
        l, t, r, b = specs.get(unwrap_hwnd(hmon), {}).get("mon_rect", (0, 0, 1920, 1080))
        rc = ptr._obj.rcMonitor; rc.left, rc.top, rc.right, rc.bottom = l, t, r, b
        return 1

    def _cls(hwnd, buf, _n):
        c = specs.get(unwrap_hwnd(hwnd), {}).get("cls", ""); buf.value = c
        return len(c)

    def _set_long(hwnd, idx, val):
        if int(idx) == -20: ex_state[unwrap_hwnd(hwnd)] = int(val)
        return 0

    u32 = SimpleNamespace(
        GetForegroundWindow=MagicMock(return_value=fg_hwnd),
        SetForegroundWindow=MagicMock(return_value=1),
        GetTopWindow=MagicMock(return_value=z_order[0] if z_order else 0),
        GetWindow=MagicMock(side_effect=lambda h, cmd: nxt.get(unwrap_hwnd(h), 0) if cmd == 2 else 0),
        IsWindowVisible=MagicMock(side_effect=lambda h: int(specs.get(unwrap_hwnd(h), {}).get("visible", True))),
        IsIconic=MagicMock(side_effect=lambda h: int(specs.get(unwrap_hwnd(h), {}).get("iconic", False))),
        GetClassNameW=MagicMock(side_effect=_cls),
        FindWindowW=MagicMock(side_effect=lambda c, _t: 9000 if c == "Shell_TrayWnd" else 0),
        GetWindowRect=MagicMock(side_effect=_rect),
        MonitorFromWindow=MagicMock(side_effect=lambda h, _f: unwrap_hwnd(h) if unwrap_hwnd(h) in specs else 1),
        GetMonitorInfoW=MagicMock(side_effect=_mon),
        GetWindowLongPtrW=MagicMock(side_effect=lambda h, i: specs.get(unwrap_hwnd(h), {}).get("style", 0x960A0008) if int(i) == -16 else ex_state.get(unwrap_hwnd(h), 0)),
        SetWindowLongPtrW=MagicMock(side_effect=_set_long),
        SetWindowPos=MagicMock(side_effect=lambda *args: swp_calls.append(args) or 1),
    )
    return u32, ex_state, swp_calls


def make_fake_dwmapi(specs: dict[int, dict]):
    """Build fake dwmapi DwmGetWindowAttribute respecting per-HWND 'cloaked' flag."""
    def _fn(hwnd, attr, ptr, _cb):
        if int(attr) != 14: return 1
        ptr._obj.value = int(bool(specs.get(unwrap_hwnd(hwnd), {}).get("cloaked"))); return 0
    return SimpleNamespace(DwmGetWindowAttribute=MagicMock(side_effect=_fn))


def make_dock_mock_app(withdrawn: bool = False, overrideredirect: bool = True, native_tb: bool = False):
    """Build deterministic Tk-like app double recording alpha, withdraw, after, and restore."""
    events, scheduled = [], {}
    state = {"wm": "withdrawn" if withdrawn else "normal", "alpha": 1.0, "seq": 0, "ovr": overrideredirect, "geo": "960x680+100+80"}

    def _ovr(val=None):
        if val is None: return state["ovr"]
        state["ovr"] = bool(val); events.append(("overrideredirect", bool(val)))
        return None

    def _geo(val=None):
        if val is None: return state["geo"]
        state["geo"] = str(val); events.append(("geometry", str(val)))
        return None

    def _attributes(opt, val=None):
        if opt == "-alpha" and val is None: return state["alpha"]
        if opt == "-alpha": state["alpha"] = float(val); events.append(("alpha", float(val)))
        return None

    def _after(ms, fn=None):
        state["seq"] += 1; tid = f"after#{state['seq']}"
        scheduled[tid] = (int(ms), fn); events.append(("after", int(ms), tid)); return tid

    def _after_cancel(tid):
        scheduled.pop(tid, None); events.append(("after_cancel", tid))

    app = SimpleNamespace(
        _is_running=True, _cleanup_done=False,
        config=SimpleNamespace(show_native_titlebar=native_tb, silent_startup=False),
        tray_icon=SimpleNamespace(is_running=True, notify=MagicMock(return_value=True)),
        mini_hud=None, timer_only_win=None,
        terminal=SimpleNamespace(append_log=MagicMock()), logger=MagicMock(),
        btn_hud=SimpleNamespace(config=MagicMock()), title_bar=SimpleNamespace(btn_hud=SimpleNamespace(tooltip="")),
        winfo_exists=lambda: True, winfo_id=lambda: 1111, wm_state=lambda: state["wm"],
        overrideredirect=_ovr, geometry=_geo, attributes=_attributes,
        update_idletasks=lambda: events.append(("update_idletasks",)),
        update=lambda: events.append(("update",)), after=_after, after_cancel=_after_cancel,
        withdraw=lambda: (state.__setitem__("wm", "withdrawn"), events.append(("withdraw",)))[1],
        deiconify=lambda: (state.__setitem__("wm", "normal"), events.append(("deiconify",)))[1],
        state=lambda s: (state.__setitem__("wm", s), events.append(("state", s)))[1],
        lift=lambda: events.append(("lift",)), focus_force=lambda: events.append(("focus_force",)),
        apply_titlebar_mode=lambda: events.append(("apply_titlebar_mode",)),
    )
    return app, events, scheduled, state


def enter_hermetic_app_patches(stack: ExitStack, tray_icon=None) -> None:
    """Apply hermetic GUI patches isolating OS tray, telemetry, and disk config."""
    net = SimpleNamespace(bytes_recv=0, bytes_sent=0)
    sys_m = {
        "ram_percent": 30.0, "ram_used_gb": 4.0, "ram_total_gb": 16.0, "disk_percent": 40.0,
        "disk_used_gb": 100.0, "disk_total_gb": 250.0, "gpu_percent": None, "gpu_temp_c": None,
        "igpu_percent": None, "igpu_temp_c": None, "battery_percent": None, "battery_plugged": None, "uptime_sec": 120,
    }
    tree = {"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}
    for tgt, val in (
        ("gui.app_event_bridge.save_settings_config", True), ("gui.app_event_bridge.sync_windows_startup", None),
        ("gui.components.settings_view.is_startup_enabled", False), ("core.audio.is_audio_stream_active", False),
        ("core.process_tree.get_process_tree_telemetry", tree), ("core.process_tree.is_process_tree_busy", False),
        ("psutil.cpu_percent", 2.0), ("psutil.net_io_counters", net), ("core.telemetry_collector.collect_system_metrics", sys_m),
        ("core.input_hook.get_last_input_tick", 1000), ("core.input_hook.get_user_idle_seconds", 0.0),
        ("core.input_hook.get_idle_seconds", 0.0), ("gui.unified_app.create_system_tray_icon", tray_icon),
        ("gui.unified_app.start_tray_icon", tray_icon is not None),
    ):
        stack.enter_context(patch(tgt, return_value=val))


def enter_dock_transition_patches(stack: ExitStack, events: list) -> dict:
    """Install shared non-test tray-dock patches recording notification order."""
    spies = {
        "notify": stack.enter_context(patch("gui.tray_lifecycle.notify_tray_icon", side_effect=lambda *_a, **_k: events.append(("notify",)) or True)),
    }
    stack.enter_context(patch("gui.tray_lifecycle.is_running_under_test", return_value=False))
    stack.enter_context(patch("gui.tray_lifecycle.record_tray_dock_history"))
    stack.enter_context(patch("gui.tray_lifecycle.record_window_restore_history"))
    return spies
