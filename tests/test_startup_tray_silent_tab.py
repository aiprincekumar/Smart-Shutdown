# -*- coding: utf-8 -*-
"""tests.test_startup_tray_silent_tab: 4-battery suite for Silent Tray Startup & Startup Tab."""

from contextlib import ExitStack, contextmanager
import importlib.util
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

os.environ.setdefault("ANTIGRAVITY_TEST_MODE", "1")

from core import startup
from core.config import SettingsConfig
from core.coordinator import SentinelCoordinator
from core.history import HistoryStore
from core.win32_tray import NIIF_INFO, NIIF_NOSOUND, NIF_ICON, NIF_INFO, NIF_MESSAGE, NIF_TIP, NIM_MODIFY, Win32TrayIcon
from gui.components import settings_app_grid, settings_startup_grid
from gui.components.mini_overlay import FloatingMiniOverlay
from gui.components.modern_slider import ModernSlider
from gui.components.settings_deck import SettingsDeck
from gui.components.settings_view import SettingsView
from gui.components.timer_only_window import TimerOnlyWindow
from gui.settings_window import SettingsWindow
from gui.tray_lifecycle import apply_startup_tray_dock, dock_app_to_tray, minimize_app_to_background
from gui.unified_app import UnifiedSentinelApp, launch_unified_gui
import smart_shutdown

ROOT_DIR = Path(__file__).resolve().parent.parent


def _patch_all(stack: ExitStack, pairs: tuple) -> None:
    """Apply (target, return_value) patches onto stack."""
    for target, val in pairs:
        stack.enter_context(patch(target, return_value=val))


def _enter_settings_patches(stack: ExitStack) -> None:
    """Isolate startup OS calls and settings persistence for SettingsView tests."""
    g = "gui.components.settings_startup_grid"
    _patch_all(stack, (
        ("gui.components.settings_view.is_startup_enabled", False),
        ("core.startup.is_startup_enabled", False),
        (f"{g}.enable_startup", True), (f"{g}.disable_startup", True),
        (f"{g}.save_settings_config", True), (f"{g}.is_running_under_test", True),
    ))


def _enter_app_patches(stack: ExitStack, tray_icon=None) -> None:
    """Isolate hardware telemetry, OS tray, and persistence for UnifiedSentinelApp."""
    _enter_settings_patches(stack)
    net = SimpleNamespace(bytes_recv=0, bytes_sent=0)
    sys_m = {
        "ram_percent": 30.0, "ram_used_gb": 4.0, "ram_total_gb": 16.0, "disk_percent": 40.0,
        "disk_used_gb": 100.0, "disk_total_gb": 250.0, "gpu_percent": None, "gpu_temp_c": None,
        "igpu_percent": None, "igpu_temp_c": None, "battery_percent": None, "battery_plugged": None, "uptime_sec": 120,
    }
    tree = {"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}
    _patch_all(stack, (
        ("gui.app_event_bridge.save_settings_config", True), ("gui.app_event_bridge.sync_windows_startup", None),
        ("core.audio.is_audio_stream_active", False), ("core.process_tree.get_process_tree_telemetry", tree),
        ("core.process_tree.is_process_tree_busy", False), ("psutil.cpu_percent", 2.0), ("psutil.net_io_counters", net),
        ("core.telemetry_collector.collect_system_metrics", sys_m), ("core.input_hook.get_last_input_tick", 1000),
        ("core.input_hook.get_user_idle_seconds", 0.0), ("core.input_hook.get_idle_seconds", 0.0),
        ("gui.unified_app.create_system_tray_icon", tray_icon), ("gui.unified_app.start_tray_icon", tray_icon is not None),
    ))


def _assert_notified(case: unittest.TestCase, spy, tray_mock, count: int) -> None:
    """Assert tray notification spy and mock call counts match count."""
    case.assertEqual((spy.call_count, tray_mock.notify.call_count), (count, count))


def _make_app(cfg: SettingsConfig, store: HistoryStore, mode: str) -> UnifiedSentinelApp:
    """Build an isolated UnifiedSentinelApp with dry-run coordinator."""
    coord = SentinelCoordinator(config=cfg, dry_run=True, history_store=store)
    return UnifiedSentinelApp(coordinator=coord, config=cfg, dry_run=True, auto_start=False, startup_launch_mode=mode)


@contextmanager
def _open_tray_notify_app(launch_mode: str = "tray", under_test: bool = False, **cfg_kw):
    """Yield (app, notify_spy, tray_mock) with tray notification spies."""
    store = HistoryStore(db_path=None)
    cfg = SettingsConfig(execution_mode="Simulation", startup_launch_mode=launch_mode, **cfg_kw)
    tray_mock = SimpleNamespace(is_running=True, notify=MagicMock(return_value=True), stop=MagicMock())
    with ExitStack() as stack:
        _enter_app_patches(stack, tray_icon=tray_mock)
        stack.enter_context(patch("gui.tray_lifecycle.is_running_under_test", return_value=under_test))
        stack.enter_context(patch("core.system_tray.is_running_under_test", return_value=under_test))
        notify_spy = stack.enter_context(patch("gui.tray_lifecycle.notify_tray_icon", wraps=sys.modules["gui.tray_lifecycle"].notify_tray_icon))
        app = _make_app(cfg, store, launch_mode)
        try:
            yield app, notify_spy, tray_mock
        finally:
            app.destroy(); store.close()


def _make_offscreen_settings(width: int = 780, height: int = 520, cfg: SettingsConfig | None = None) -> tuple:
    """Create a withdrawn/alpha-0.0 Tk root and packed SettingsView."""
    root = tk.Tk()
    root.attributes("-alpha", 0.0)
    root.geometry(f"{width}x{height}+-2500+-2500")
    view = SettingsView(root, config=cfg or SettingsConfig())
    view.pack(fill="both", expand=True)
    root.update_idletasks(); root.update()
    return root, view


def _iter_descendants(widget: tk.Widget) -> list:
    """Return all descendant widgets under widget."""
    return [c for ch in widget.winfo_children() for c in (ch, *_iter_descendants(ch))]


def _assert_row_fits(case: unittest.TestCase, container: tk.Widget, widgets: list) -> None:
    """Assert widgets have positive geometry inside container without horizontal overlap."""
    cx, cy = container.winfo_rootx(), container.winfo_rooty()
    cr, cb = cx + container.winfo_width(), cy + container.winfo_height()
    boxes = []
    for w in widgets:
        wx, wy, ww, wh = w.winfo_rootx(), w.winfo_rooty(), w.winfo_width(), w.winfo_height()
        case.assertGreater(ww, 0); case.assertGreater(wh, 0)
        case.assertGreaterEqual(wx, cx); case.assertLessEqual(wx + ww, cr)
        case.assertGreaterEqual(wy, cy); case.assertLessEqual(wy + wh, cb)
        boxes.append((wx, wx + ww, str(w)))
    boxes.sort(key=lambda item: item[0])
    for idx in range(len(boxes) - 1):
        case.assertLessEqual(boxes[idx][1], boxes[idx + 1][0], f"Overlap: {boxes[idx]} vs {boxes[idx + 1]}")


class TestBattery1ConfigDataclassesAndCli(unittest.TestCase):
    """Battery 1: Defaults, legacy migration, CLI overrides, StartupShortcutOptions & Script 07."""

    def test_defaults_and_legacy_json_migration(self) -> None:
        f = SettingsConfig()
        self.assertEqual((f.startup_launch_mode, f.startup_hud_style, f.silent_startup), ("tray", "circle_mini", False))
        self.assertEqual((f.start_minimized_to_tray, f.mini_hud_on_startup, f.start_with_windows), (True, False, False))

        up = SettingsConfig.from_dict({"mini_hud_on_startup": True})
        self.assertEqual((up.startup_launch_mode, up.silent_startup, up.start_minimized_to_tray, up.mini_hud_on_startup), ("tray", False, True, False))
        self.assertTrue(SettingsConfig.from_dict({"mini_hud_on_startup": True, "silent_startup": True}).silent_startup)

        dh = SettingsConfig.from_dict({"start_minimized_to_tray": False, "mini_hud_on_startup": True})
        self.assertEqual((dh.startup_launch_mode, dh.start_minimized_to_tray, dh.mini_hud_on_startup), ("mini_hud", False, True))
        self.assertEqual(SettingsConfig(start_minimized_to_tray=False, mini_hud_on_startup=True).startup_launch_mode, "mini_hud")
        bad = SettingsConfig(startup_launch_mode="bad", startup_hud_style="bad")
        self.assertEqual((bad.startup_launch_mode, bad.startup_hud_style), ("tray", "circle_mini"))

    def test_resolve_launch_presentation_cli_matrix(self) -> None:
        cfg = SettingsConfig()
        cases = (
            ([], ("tray", "circle_mini", False)),
            (["--tray"], ("tray", "circle_mini", False)),
            (["--mini-hud", "--hud-style", "circle_mini"], ("mini_hud", "circle_mini", False)),
            (["--no-mini-hud"], ("window", "circle_mini", False)),
            (["--full-gui"], ("window", "circle_mini", False)),
            (["--no-tray"], ("window", "circle_mini", False)),
            (["--silent-startup"], ("tray", "circle_mini", True)),
            (["--notify-startup"], ("tray", "circle_mini", False)),
            (["--silent-startup", "--notify-startup"], ("tray", "circle_mini", False)),
        )
        for argv, expected in cases:
            with self.subTest(argv=argv):
                args = smart_shutdown.parse_arguments(argv)
                self.assertEqual(startup.resolve_launch_presentation(args, cfg), expected)

    def test_shortcut_options_matches_reconcile_and_script_07(self) -> None:
        Opts, build_args = startup.StartupShortcutOptions, startup.build_startup_arguments
        self.assertEqual(build_args(Opts(), compiled=True), ["--tray", "--notify-startup", "--countdown", "900", "--idle-buffer", "60"])
        self.assertEqual(build_args(Opts(silent=True), compiled=True)[:2], ["--tray", "--silent-startup"])
        self.assertEqual(build_args(Opts(launch_mode="mini_hud", hud_style="circle_mini", silent=False), compiled=True)[:4], ["--mini-hud", "--hud-style", "circle_mini", "--notify-startup"])
        self.assertEqual(build_args(Opts(launch_mode="mini_hud", hud_style="circle_fullscreen", silent=False), compiled=True)[:4], ["--mini-hud", "--hud-style", "circle_mini", "--notify-startup"])
        with self.assertRaises(SystemExit):
            smart_shutdown.parse_arguments(["--hud-style", "circle_fullscreen"])
        self.assertEqual(build_args(Opts(launch_mode="window"), compiled=True)[:2], ["--full-gui", "--notify-startup"])

        with TemporaryDirectory() as tmp:
            lnk = Path(tmp) / "Smart_Shutdown.lnk"
            def _fake_run(_cmd, **_kw):
                lnk.write_text("stub", encoding="utf-8")
                return SimpleNamespace(returncode=0, stdout="--tray --notify-startup --countdown 900 --idle-buffer 60\n", stderr="")
            with patch("core.startup.get_startup_shortcut_path", return_value=lnk), patch("core.startup.subprocess.run", side_effect=_fake_run) as run_mock:
                self.assertTrue(startup.enable_startup(Opts()))
                self.assertIn("--tray --notify-startup", run_mock.call_args.args[0][-1])
                self.assertTrue(startup.startup_matches_settings(Opts()))
                self.assertFalse(startup.startup_matches_settings(Opts(launch_mode="mini_hud")))

        seen, dis = [], []
        hooks = startup.StartupShortcutHooks(is_enabled_fn=lambda: False, matches_fn=lambda _o: False, enable_fn=lambda o, logger=None: seen.append(o) or True, disable_fn=lambda logger=None: dis.append(True) or True)
        startup.reconcile_startup_shortcut(SettingsConfig(start_with_windows=True), hooks=hooks)
        self.assertEqual((seen[0].launch_mode, seen[0].hud_style, seen[0].silent), ("tray", "circle_mini", False))
        startup.reconcile_startup_shortcut(SettingsConfig(start_with_windows=False), hooks=startup.StartupShortcutHooks(is_enabled_fn=lambda: True, disable_fn=hooks.disable_fn))
        self.assertEqual(dis, [True])

        spec = importlib.util.spec_from_file_location("test_s07_mod", ROOT_DIR / "scripts" / "07_toggle_windows_boot_startup.py")
        s07 = importlib.util.module_from_spec(spec); spec.loader.exec_module(s07)
        for argv, exp_silent in ((["--status"], False), (["--enable", "--silent-startup"], True), (["--enable", "--notify-startup"], False), (["--enable", "--silent-startup", "--notify-startup"], False)):
            with patch.object(sys, "argv", ["07.py", *argv]):
                opts07 = s07._resolve_script_options(s07.parse_args())
            self.assertEqual((opts07.launch_mode, opts07.hud_style, opts07.silent), ("tray", "circle_mini", exp_silent))


class TestBattery2SilentTrayAndHudDispatch(unittest.TestCase):
    """Battery 2: Win32 NIM_ADD/notify flags, silent tray boot, fallback, and 3 HUD styles."""

    def test_win32_tray_add_and_notify_flags(self) -> None:
        icon = Win32TrayIcon("SmartShutdown", "Smart Shutdown Cockpit", [])
        icon._hwnd = 12345
        captured = []
        fake_sh32 = SimpleNamespace(Shell_NotifyIconW=lambda msg, ptr: captured.append((msg, ptr._obj.uFlags, ptr._obj.dwInfoFlags)) or 1)
        self.assertTrue(icon._add_tray_icon(fake_sh32))
        self.assertEqual(captured[0], (0, NIF_MESSAGE | NIF_ICON | NIF_TIP, 0))
        self.assertEqual(captured[0][1] & NIF_INFO, 0)

        with patch("core.win32_tray._get_win32_libs", return_value=(None, fake_sh32, None)):
            self.assertTrue(icon.notify("Monitoring silently"))
        self.assertEqual(captured[1], (NIM_MODIFY, NIF_INFO, NIIF_INFO | NIIF_NOSOUND))

    def test_launch_unified_gui_defaults_to_tray_and_notifies_unless_silent(self) -> None:
        with ExitStack() as stack:
            tray_mock = SimpleNamespace(is_running=True, notify=MagicMock(return_value=True), stop=MagicMock())
            _enter_app_patches(stack, tray_icon=tray_mock)
            stack.enter_context(patch.object(UnifiedSentinelApp, "mainloop", lambda self: None))
            app = launch_unified_gui(config=SettingsConfig(), dry_run=True, auto_start=False)
            try:
                self.assertEqual((app.startup_launch_mode, app.wm_state(), app.config.silent_startup), ("tray", "withdrawn", False))
                self.assertIsNone(app.mini_hud); self.assertIsNone(app.timer_only_win)
            finally:
                app.destroy()

        with _open_tray_notify_app() as (app, notify_spy, tray_mock):
            self.assertEqual(app.wm_state(), "withdrawn")
            _assert_notified(self, notify_spy, tray_mock, 1)

        with _open_tray_notify_app(silent_startup=True) as (app, notify_spy, tray_mock):
            self.assertEqual(app.wm_state(), "withdrawn")
            _assert_notified(self, notify_spy, tray_mock, 0)

    def test_default_notify_taskbar_fallback_and_restore(self) -> None:
        with _open_tray_notify_app() as (app, notify_spy, tray_mock):
            _assert_notified(self, notify_spy, tray_mock, 1)
            app.restore_master_window(); self.assertEqual(app.wm_state(), "normal")
            self.assertTrue(apply_startup_tray_dock(app)); _assert_notified(self, notify_spy, tray_mock, 2)
            self.assertTrue(apply_startup_tray_dock(app, silent=True)); _assert_notified(self, notify_spy, tray_mock, 2)

        store = HistoryStore(db_path=None)
        with ExitStack() as stack:
            _enter_app_patches(stack, tray_icon=None)
            app_fb = _make_app(SettingsConfig(execution_mode="Simulation", startup_launch_mode="tray"), store, "tray")
            try:
                self.assertEqual(app_fb.wm_state(), "iconic")
                app_fb.restore_master_window(); self.assertEqual(app_fb.wm_state(), "normal")
            finally:
                app_fb.destroy(); store.close()

    def test_minimize_and_hide_to_tray_notify_when_not_silent(self) -> None:
        with _open_tray_notify_app("window", minimize_to_tray=True) as (app, notify_spy, tray_mock):
            app.attributes("-alpha", 0.0); app._on_window_close_request(); app.update()
            self.assertEqual(app.wm_state(), "withdrawn"); _assert_notified(self, notify_spy, tray_mock, 1)
            app.restore_master_window(); app.attributes("-alpha", 0.0); minimize_app_to_background(app); app.update()
            self.assertEqual(app.wm_state(), "withdrawn"); _assert_notified(self, notify_spy, tray_mock, 2)
            app.restore_master_window(); app.attributes("-alpha", 0.0); dock_app_to_tray(app); app.update()
            self.assertEqual(app.wm_state(), "withdrawn"); _assert_notified(self, notify_spy, tray_mock, 3)

        with _open_tray_notify_app("window", minimize_to_tray=True, silent_startup=True) as (app_s, notify_spy, tray_mock):
            app_s.attributes("-alpha", 0.0); app_s._on_window_close_request(); minimize_app_to_background(app_s)
            self.assertEqual(app_s.wm_state(), "withdrawn"); _assert_notified(self, notify_spy, tray_mock, 0)

        with _open_tray_notify_app("window", under_test=True, minimize_to_tray=True, silent_startup=False) as (app_t, notify_spy, tray_mock):
            app_t.attributes("-alpha", 0.0); dock_app_to_tray(app_t); _assert_notified(self, notify_spy, tray_mock, 0)

    def test_mini_hud_startup_dispatches_valid_styles_and_clamps_legacy(self) -> None:
        for style in ("compact", "circle_mini", "circle_fullscreen"):
            store = HistoryStore(db_path=None)
            with self.subTest(style=style), ExitStack() as stack:
                _enter_app_patches(stack, tray_icon=None)
                app = _make_app(SettingsConfig(execution_mode="Simulation", startup_launch_mode="mini_hud", startup_hud_style=style), store, "mini_hud")
                try:
                    self.assertEqual(app.wm_state(), "withdrawn")
                    if style in ("circle_mini", "circle_fullscreen"):
                        self.assertIsInstance(app.timer_only_win, TimerOnlyWindow)
                        self.assertEqual(app.timer_only_win.mode, "mini")
                        self.assertIsNone(app.mini_hud)
                    else:
                        self.assertIsInstance(app.mini_hud, FloatingMiniOverlay)
                        self.assertIsNone(app.timer_only_win)
                finally:
                    app.destroy(); store.close()


class TestBattery3StartupTabSearchAndParity(unittest.TestCase):
    """Battery 3: 3-group Startup tab, preserved General, search, and Deck/Window parity."""

    def test_startup_tab_groups_conditional_states_and_general_preserved(self) -> None:
        self.assertTrue(hasattr(settings_startup_grid, "handle_startup_toggle"))
        self.assertFalse(hasattr(settings_app_grid, "handle_startup_toggle"))
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            root, view = _make_offscreen_settings(780, 520)
            try:
                self.assertEqual(len(SettingsView.SUBTABS), 8)
                self.assertEqual(SettingsView.SUBTABS[0], ("startup", "🚀 Startup"))
                self.assertEqual(SettingsView.SUBTABS[1], ("general", "⚙️ General"))
                self.assertEqual(view.active_subtab, "startup")
                self.assertEqual([gid for gid, _, _ in view._startup_sections], ["boot", "launch", "silent"])
                self.assertTrue(all(sec.winfo_manager() == "pack" for _, sec, _ in view._startup_sections))
                self.assertFalse(view.var_silent_startup.get())
                self.assertEqual(view._startup_badges["silent"].cget("text"), "[Notify: ON]")
                for val, badge in ((True, "[Silent: ON]"), (False, "[Notify: ON]")):
                    view.var_silent_startup.set(val); root.update_idletasks()
                    self.assertEqual(view._startup_badges["silent"].cget("text"), badge)

                gen_s = [w for c, tab, _ in view._cards if tab == "general" for w in _iter_descendants(c) if isinstance(w, ModernSlider)]
                lim_s = [w for c, tab, _ in view._cards if tab == "limits" for w in _iter_descendants(c) if isinstance(w, ModernSlider)]
                self.assertEqual((len([c for c in view._cards if c[1] == "general"]), len(gen_s), len(lim_s)), (5, 2, 5))

                radios = view._startup_hud_style_widgets["radios"]
                self.assertEqual(list(radios.keys()), ["compact", "circle_mini"])
                self.assertTrue(all(str(b.cget("state")) == "normal" for b in radios.values()))
                self.assertEqual(view._startup_silent_widgets["note"].winfo_manager(), "")
                for mode in ("mini_hud", "window"):
                    view.var_startup_launch_mode.set(mode); root.update_idletasks()
                    self.assertTrue(all(str(b.cget("state")) == "normal" for b in radios.values()))
                    self.assertEqual(view._startup_silent_widgets["note"].winfo_manager(), "pack")
            finally:
                root.destroy()

    def test_startup_search_filtering_and_deck_window_preservation(self) -> None:
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            root, view = _make_offscreen_settings(780, 520)
            try:
                view.search_var.set("balloon"); root.update_idletasks()
                vis = {gid: sec.winfo_manager() for gid, sec, _ in view._startup_sections}
                self.assertEqual(vis, {"boot": "", "launch": "", "silent": "pack"})
                view.search_var.set("cpu"); root.update_idletasks()
                self.assertTrue(all(sec.winfo_manager() == "" for _, sec, _ in view._startup_sections))
            finally:
                root.destroy()

        root2 = tk.Tk(); root2.withdraw()
        try:
            for exp_sil, cfg_kw in ((False, {}), (True, {"silent_startup": True})):
                cfg = SettingsConfig(startup_launch_mode="mini_hud", startup_hud_style="circle_mini", **cfg_kw)
                deck = SettingsDeck(root2, config=cfg); d_out = deck.get_config(); deck.destroy()
                self.assertEqual((d_out.startup_launch_mode, d_out.startup_hud_style, d_out.silent_startup), ("mini_hud", "circle_mini", exp_sil))
                win = SettingsWindow(config=cfg); win.withdraw(); w_out = win.get_config(); win.destroy()
                self.assertEqual((w_out.startup_launch_mode, w_out.startup_hud_style, w_out.silent_startup), ("mini_hud", "circle_mini", exp_sil))
        finally:
            root2.destroy()


class TestBattery4StartupGeometry720x500(unittest.TestCase):
    """Battery 4: 720x500 & 780x520 7-tab toolbar, clear button, Startup cards & footer fit."""

    def _assert_size_fit(self, width: int, height: int) -> None:
        root, view = _make_offscreen_settings(width, height)
        try:
            btns = [view._subtab_buttons[tid] for tid, _ in SettingsView.SUBTABS]
            _assert_row_fits(self, view.toolbar, btns + [view.entry_search])
            view.search_var.set("tray"); root.update_idletasks(); root.update()
            _assert_row_fits(self, view.toolbar, btns + [view.entry_search, view.btn_clear_search])
            view.clear_search(); root.update_idletasks(); root.update()
            _assert_row_fits(self, view.footer, [view.btn_reset, view.lbl_status, view.btn_save])
            c_x = view.canvas_container.winfo_rootx()
            c_r = c_x + view.canvas_container.winfo_width()
            cards = [c for _gid, sec, sec_cards in view._startup_sections if sec.winfo_width() > 0 for c, _kw in sec_cards]
            self.assertEqual(len(cards), 4)
            for card in cards:
                self.assertGreaterEqual(card.winfo_rootx(), c_x)
                self.assertLessEqual(card.winfo_rootx() + card.winfo_width(), c_r)
        finally:
            root.destroy()

    def test_720x500_and_780x520_startup_tab_and_toolbar_fit(self) -> None:
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            for width, height in ((720, 500), (780, 520)):
                with self.subTest(size=f"{width}x{height}"):
                    self._assert_size_fit(width, height)


if __name__ == "__main__":
    unittest.main()
