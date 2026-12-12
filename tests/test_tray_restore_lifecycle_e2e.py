# -*- coding: utf-8 -*-
"""tests.test_tray_restore_lifecycle_e2e: Phase 3/4 lifecycle, DPI cold-start, and live Win32 smoke tests."""

from contextlib import ExitStack
import os
from pathlib import Path
import subprocess
import sys
import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

os.environ.setdefault("ANTIGRAVITY_TEST_MODE", "1")

from core.config import SettingsConfig
from core.coordinator import SentinelCoordinator
from core.history import HistoryStore
import core.win32_dpi as win32_dpi
from gui.components.dashboard_action_grid import ACTION_BUTTON_GROUPS
from gui.tray_lifecycle import dock_app_to_tray, restore_master_window_from_tray
from gui.unified_app import UnifiedSentinelApp
from gui.window_chrome_bridge import toggle_maximize_restore
from gui.window_reveal_staging import begin_alpha_staging, end_alpha_staging, reveal_staged_window
from tests.helpers.smooth_render_fakes import (
    install_timer_only_reveal_spies,
    make_timer_only_test_host,
    trace_tray_restore,
)
from tests.helpers.win32_tray_fakes import enter_hermetic_app_patches

REPO_ROOT = Path(__file__).resolve().parent.parent


def _enter_dpi_patches(stack: ExitStack, dpi_scale: float = 1.0, work_area=(0, 0, 1920, 1040)) -> MagicMock:
    tray = SimpleNamespace(is_running=True, notify=MagicMock(return_value=True), stop=MagicMock())
    enter_hermetic_app_patches(stack, tray_icon=tray)
    aware = dpi_scale > 1.001
    stack.enter_context(patch("gui.unified_app.enable_app_dpi_awareness", return_value="per_monitor_v2"))
    stack.enter_context(patch("gui.responsive_controller.resolve_app_dpi_scale", return_value=dpi_scale))
    stack.enter_context(patch("gui.responsive_controller.is_dpi_awareness_active", return_value=aware))
    stack.enter_context(patch("gui.components.dashboard_view.is_dpi_awareness_active", return_value=aware))
    stack.enter_context(patch.object(win32_dpi, "is_dpi_awareness_active", return_value=aware))
    stack.enter_context(patch("gui.responsive_controller.get_primary_work_area", return_value=work_area))
    stack.enter_context(patch("gui.window_chrome_bridge.get_windows_work_area", return_value=work_area))
    stack.enter_context(patch("gui.unified_app.get_windows_work_area", return_value=work_area))
    return tray


class TestStagedStartupTrayRestoreAndLazyTabs(unittest.TestCase):
    """Batteries 2 & 4: Staged cold startup (100/125/150% DPI), tray restore order, and lazy tab sync."""

    def test_cold_window_startup_withdraws_during_build_and_zero_pill_timers(self) -> None:
        for dpi, exp_size in ((1.0, (780, 520)), (1.25, (975, 650)), (1.5, (1170, 780))):
            with self.subTest(dpi=dpi), ExitStack() as stack:
                _enter_dpi_patches(stack, dpi_scale=dpi)
                order: list[str] = []
                orig_wd, orig_build = UnifiedSentinelApp.withdraw, UnifiedSentinelApp._build_ui

                def _wd_spy(app_self):
                    order.append("withdraw")
                    return orig_wd(app_self)

                def _build_spy(app_self):
                    order.append("build_ui")
                    return orig_build(app_self)

                stack.enter_context(patch.object(UnifiedSentinelApp, "withdraw", _wd_spy))
                stack.enter_context(patch.object(UnifiedSentinelApp, "_build_ui", _build_spy))
                with patch("gui.unified_app.reveal_staged_window", side_effect=lambda a, sz=None: order.append("reveal") or reveal_staged_window(a, sz)):
                    store = HistoryStore(db_path=None)
                    cfg = SettingsConfig(execution_mode="Simulation", show_native_titlebar=False)
                    app = UnifiedSentinelApp(
                        coordinator=SentinelCoordinator(config=cfg, dry_run=True, history_store=store),
                        config=cfg, dry_run=True, auto_start=False, startup_launch_mode="window",
                    )
                try:
                    app.attributes("-alpha", 0.0)
                    self.assertEqual(order[:3], ["withdraw", "build_ui", "reveal"])
                    self.assertEqual(app.wm_state(), "normal")
                    self.assertTrue(bool(app.overrideredirect()))
                    self.assertEqual((app.winfo_width(), app.winfo_height()), exp_size)
                    pending = [a for a in ACTION_BUTTON_GROUPS if getattr(app.dashboard_view, a)._resize_after_id is not None]
                    self.assertEqual(pending, [], f"100/125/150% cold-start left timers: {pending}")
                finally:
                    app._shutdown_and_exit()
                    store.close()

    def test_tray_startup_preoverrides_and_restore_flushes_while_withdrawn(self) -> None:
        for dpi, exp_size in ((1.0, (780, 520)), (1.25, (975, 650))):
            with self.subTest(dpi=dpi), ExitStack() as stack:
                _enter_dpi_patches(stack, dpi_scale=dpi)
                stack.enter_context(patch("gui.tray_lifecycle.is_running_under_test", return_value=False))
                stack.enter_context(patch("core.system_tray.is_running_under_test", return_value=False))
                notify_spy = stack.enter_context(patch("gui.tray_lifecycle.notify_tray_icon", return_value=True))
                style_spy = stack.enter_context(patch("gui.window_chrome_bridge._apply_frameless_win32_styles"))
                store = HistoryStore(db_path=None)
                cfg = SettingsConfig(execution_mode="Simulation", startup_launch_mode="tray", silent_startup=False)
                app = UnifiedSentinelApp(
                    coordinator=SentinelCoordinator(config=cfg, dry_run=True, history_store=store),
                    config=cfg, dry_run=True, auto_start=False, startup_launch_mode="tray",
                )
                try:
                    app.attributes("-alpha", 0.0)
                    self.assertEqual(app.wm_state(), "withdrawn")
                    self.assertTrue(bool(app.overrideredirect()))
                    style_spy.assert_not_called()
                    notify_spy.assert_called_once()

                    trace, idle_spy = trace_tray_restore(app, restore_master_window_from_tray)
                    idle_spy.assert_not_called()

                    self.assertEqual(trace[0], ("flush", ("withdrawn", exp_size)))
                    self.assertEqual(trace[1], ("deiconify", "withdrawn"))
                    self.assertEqual(app.wm_state(), "normal")
                    style_spy.assert_called_once()
                    pending = [a for a in ACTION_BUTTON_GROUPS if getattr(app.dashboard_view, a)._resize_after_id is not None]
                    self.assertEqual(pending, [], f"Tray restore left 55ms pill timers: {pending}")
                finally:
                    app._shutdown_and_exit()
                    store.close()

    def test_maximize_dock_restore_honors_work_area_and_syncs_lazy_tabs_on_switch(self) -> None:
        with ExitStack() as stack:
            _enter_dpi_patches(stack, dpi_scale=1.0, work_area=(0, 0, 1280, 720))
            store = HistoryStore(db_path=None)
            cfg = SettingsConfig(execution_mode="Simulation", minimize_to_tray=True)
            app = UnifiedSentinelApp(
                coordinator=SentinelCoordinator(config=cfg, dry_run=True, history_store=store),
                config=cfg, dry_run=True, auto_start=False, startup_launch_mode="window",
            )
            try:
                app.attributes("-alpha", 0.0)
                with (
                    patch.object(app.telemetry_view, "apply_responsive_metrics", wraps=app.telemetry_view.apply_responsive_metrics) as tv_spy,
                    patch.object(app.settings_view, "apply_responsive_metrics", wraps=app.settings_view.apply_responsive_metrics) as sv_spy,
                ):
                    toggle_maximize_restore(app)
                    self.assertTrue(app._is_maximized)
                    tv_spy.assert_not_called()
                    sv_spy.assert_not_called()

                    app.geometry("780x520+0+0")
                    app.update()
                    dock_app_to_tray(app, silent=True)
                    self.assertEqual(app.wm_state(), "withdrawn")
                    restore_master_window_from_tray(app)
                    self.assertEqual(app.wm_state(), "normal")
                    self.assertTrue(app.geometry().startswith("1280x720+"))
                    app.update()
                    self.assertEqual((app.winfo_width(), app.winfo_height()), (1280, 720))
                    self.assertEqual(app.dashboard_view.btn_pause._curr_h, 44)
                    tv_spy.assert_not_called()

                    app.switch_tab("telemetry")
                    tv_spy.assert_called_once()
                    self.assertEqual(app.telemetry_view.spark_cpu.canvas_height, 40)
            finally:
                app._shutdown_and_exit()
                store.close()


_LIVE_E2E_SCRIPT = """
import ctypes, logging, tkinter as tk
from unittest.mock import patch
from core.app_closer import is_running_under_test
from core.config import SettingsConfig
from core.coordinator import SentinelCoordinator
from core.history import HistoryStore
from core.win32_window import resolve_top_level_hwnd
from gui.components.dashboard_action_grid import ACTION_BUTTON_GROUPS
from gui.tray_lifecycle import dock_app_to_tray, restore_master_window_from_tray
from gui.unified_app import UnifiedSentinelApp
from gui.window_chrome_bridge import toggle_maximize_restore

assert not is_running_under_test(), "Live smoke must run with is_running_under_test() == False"

class _DummyTray:
    is_running = True
    def run_detached(self): return True
    def stop(self): return None
    def notify(self, *_a, **_kw): return True

def _assert_zero_pill_timers(app, label):
    pending = [a for a in ACTION_BUTTON_GROUPS if getattr(app.dashboard_view, a)._resize_after_id is not None]
    assert not pending, f"{label} left PillButton 55ms timers: {pending}"
    for a in ACTION_BUTTON_GROUPS:
        btn = getattr(app.dashboard_view, a)
        assert btn._curr_w >= btn.get_min_required_width(), f"{label} {a} width clipped"

log = logging.getLogger("LiveLifecycleSmoke")
log.handlers = [logging.NullHandler()]
log.propagate = False

# 1. Cold window startup at 100% / live DPI
store1 = HistoryStore(db_path=":memory:", logger=log)
cfg1 = SettingsConfig(execution_mode="Simulation", show_native_titlebar=False, minimize_to_tray=True, silent_startup=True)
coord1 = SentinelCoordinator(config=cfg1, dry_run=True, history_store=store1, logger=log)
with patch("gui.unified_app.create_system_tray_icon", return_value=_DummyTray()):
    app1 = UnifiedSentinelApp(coordinator=coord1, config=cfg1, dry_run=True, auto_start=False, startup_launch_mode="window", logger=log)
try:
    app1.attributes("-alpha", 0.0)
    app1.update()
    assert app1.wm_state() == "normal" and bool(app1.overrideredirect()) is True
    hwnd = resolve_top_level_hwnd(app1.winfo_id())
    assert hwnd > 0
    style = ctypes.windll.user32.GetWindowLongW(hwnd, -16)
    ex_style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
    assert (style & 0x00020000) and (style & 0x00080000) and (ex_style & 0x00040000)
    _assert_zero_pill_timers(app1, "cold_window")
finally:
    app1._shutdown_and_exit()
    store1.close()

# 2. Tray startup -> restore normal -> maximize -> restore normal -> dock -> restore maximized -> lazy tab -> TimerOnly
store2 = HistoryStore(db_path=":memory:", logger=log)
cfg2 = SettingsConfig(execution_mode="Simulation", show_native_titlebar=False, minimize_to_tray=True, silent_startup=True)
coord2 = SentinelCoordinator(config=cfg2, dry_run=True, history_store=store2, logger=log)
with patch("gui.unified_app.create_system_tray_icon", return_value=_DummyTray()):
    app2 = UnifiedSentinelApp(coordinator=coord2, config=cfg2, dry_run=True, auto_start=False, startup_launch_mode="tray", logger=log)
try:
    assert app2.wm_state() == "withdrawn" and bool(app2.overrideredirect()) is True
    restore_master_window_from_tray(app2)
    app2.attributes("-alpha", 0.0)
    app2.update()
    assert app2.wm_state() == "normal"
    _assert_zero_pill_timers(app2, "tray_restore_normal")

    toggle_maximize_restore(app2)
    app2.update()
    assert app2._is_maximized is True
    _assert_zero_pill_timers(app2, "maximize")

    toggle_maximize_restore(app2)
    app2.update()
    assert app2._is_maximized is False
    _assert_zero_pill_timers(app2, "unmaximize")

    toggle_maximize_restore(app2)
    app2.update()
    dock_app_to_tray(app2, silent=True)
    assert app2.wm_state() == "withdrawn"
    restore_master_window_from_tray(app2)
    app2.attributes("-alpha", 0.0)
    app2.update()
    assert app2.wm_state() == "normal" and app2._is_maximized is True
    hwnd2 = resolve_top_level_hwnd(app2.winfo_id())
    assert ctypes.windll.user32.GetWindowLongW(hwnd2, -20) & 0x00040000
    _assert_zero_pill_timers(app2, "tray_restore_maximized")

    app2.switch_tab("telemetry")
    app2.update()
    assert app2.telemetry_view.spark_cpu.canvas_height >= 40
    assert app2.telemetry_view.winfo_width() > 0

    app2.coordinator.remaining_countdown_seconds = 420
    app2._last_telemetry_snapshot["remaining"] = 420
    app2.show_timer_only("fullscreen")
    to_win = app2.timer_only_win
    to_win.attributes("-alpha", 0.0)
    app2.update()
    assert to_win.is_visible() and to_win.gauge.lbl_clock.cget("text") == "07:00"
    to_win.show_mode("mini")
    app2.update()
    assert to_win.mode == "mini" and to_win.gauge.lbl_clock.cget("text") == "07:00"
    to_win.hide_window()
    assert not to_win.is_visible()
finally:
    app2._shutdown_and_exit()
    store2.close()
"""


def _snapshot_tree_mtimes(rel_dir: str) -> dict[str, int]:
    base = REPO_ROOT / rel_dir
    if not base.exists():
        return {}
    return {str(p): p.stat().st_mtime_ns for p in base.rglob("*") if p.is_file()}


class TestTrayRestoreLiveWin32Smoke(unittest.TestCase):
    """Battery 5: Unmocked live Win32 subprocess lifecycle & zero-pollution verification."""

    def test_live_win32_startup_tray_restore_maximize_tabs_and_timer_only(self) -> None:
        data_before = _snapshot_tree_mtimes("data")
        logs_before = _snapshot_tree_mtimes("logs")
        env = os.environ.copy()
        env.pop("PYTEST_CURRENT_TEST", None)
        env.pop("ANTIGRAVITY_TEST_MODE", None)
        env["PYTHONUTF8"] = "1"
        proc = subprocess.run(
            [sys.executable, "-X", "faulthandler", "-c", _LIVE_E2E_SCRIPT],
            cwd=str(REPO_ROOT),
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0, f"Live E2E failed rc={proc.returncode}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
        self.assertEqual(_snapshot_tree_mtimes("data"), data_before)
        self.assertEqual(_snapshot_tree_mtimes("logs"), logs_before)


class TestTimerOnlyAtomicReveal(unittest.TestCase):
    """Battery 4 (Unit): Verify TimerOnlyWindow withdraws during init/rebuild and pre-hydrates snapshot."""

    def test_show_timer_only_window_hydrates_snapshot_before_deiconify(self) -> None:
        from gui.components.timer_only import window as to_mod
        import gui.timer_only_bridge as bridge

        root = tk.Tk()
        root.withdraw()
        events: list[tuple[str, object]] = []
        make_timer_only_test_host(root)
        try:
            with ExitStack() as stack:
                install_timer_only_reveal_spies(stack, to_mod, events)
                b_spy = stack.enter_context(patch("gui.components.timer_only.window.begin_alpha_staging", wraps=begin_alpha_staging))
                e_spy = stack.enter_context(patch("gui.components.timer_only.window.end_alpha_staging", wraps=end_alpha_staging))
                bridge.show_timer_only_window(root, "fullscreen")
                win = root.timer_only_win
                win.attributes("-alpha", 0.0)
                self.assertGreater(events.index(("rebuild", "fullscreen")), events.index(("withdraw", True)))
                self.assertIn(("deiconify", ("withdrawn", "07:00")), events)
                self.assertEqual((b_spy.call_count, e_spy.call_count), (1, 1))
                events.clear()
                root._merged_context = lambda: {"remaining": 300, "idle_sec": 10.0, "idle_threshold": 60.0, "state": "COUNTDOWN_ACTIVE"}
                bridge.show_timer_only_window(root, "mini")
                self.assertIn(("deiconify", ("withdrawn", "05:00")), events)
                self.assertEqual(float(win.attributes("-alpha")), 0.0)
                win.destroy()
        finally:
            if root.winfo_exists():
                root.destroy()


if __name__ == "__main__":
    unittest.main()
