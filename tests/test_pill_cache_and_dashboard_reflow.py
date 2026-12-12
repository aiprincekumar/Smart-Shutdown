# -*- coding: utf-8 -*-
"""tests.test_pill_cache_and_dashboard_reflow: Phase 2 TDD tests for PillButton caching and single-pass reflow."""

from contextlib import ExitStack
import pathlib
import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from core.config import SettingsConfig
import core.win32_dpi as win32_dpi
from gui.components import dashboard_action_grid as dag
from gui.components import dashboard_layout as dl
from gui.components.pill_button import PillButton
from gui.components import pill_renderer as pr
from gui.responsive import compute_dpi_compensated_metrics, compute_responsive_metrics
from gui.responsive_fonts import rescale_named_fonts
from gui.theme import BG_BASE, BG_SUBSURFACE, BORDER_MUTED
from gui.unified_app import UnifiedSentinelApp
from gui.window_reveal_staging import reveal_staged_window

_ACTION_ATTRS = dag.ACTION_BUTTON_GROUPS


def _enter_app_patches(stack: ExitStack, dpi_scale: float = 1.0, work_area=(0, 0, 1920, 1040)) -> None:
    """Isolate hardware, tray, and Win32 DPI state for deterministic offscreen app tests."""
    net = SimpleNamespace(bytes_recv=0, bytes_sent=0)
    tree = {"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}
    aware = dpi_scale > 1.001
    for tgt, val in (
        ("gui.app_event_bridge.save_settings_config", True),
        ("gui.app_event_bridge.sync_windows_startup", None),
        ("gui.components.settings_view.is_startup_enabled", False),
        ("core.audio.is_audio_stream_active", False),
        ("core.process_tree.get_process_tree_telemetry", tree),
        ("core.process_tree.is_process_tree_busy", False),
        ("psutil.cpu_percent", 2.0),
        ("psutil.net_io_counters", net),
        ("core.input_hook.get_last_input_tick", 1000),
        ("core.input_hook.get_user_idle_seconds", 0.0),
        ("core.input_hook.get_idle_seconds", 0.0),
    ):
        stack.enter_context(patch(tgt, return_value=val))
    stack.enter_context(patch("gui.unified_app.create_system_tray_icon", return_value=MagicMock()))
    stack.enter_context(patch("gui.unified_app.start_tray_icon", return_value=True))
    stack.enter_context(patch("gui.unified_app.enable_app_dpi_awareness", return_value="per_monitor_v2"))
    stack.enter_context(patch("gui.responsive_controller.resolve_app_dpi_scale", return_value=dpi_scale))
    stack.enter_context(patch("gui.responsive_controller.is_dpi_awareness_active", return_value=aware))
    stack.enter_context(patch("gui.components.dashboard_view.is_dpi_awareness_active", return_value=aware))
    stack.enter_context(patch.object(win32_dpi, "is_dpi_awareness_active", return_value=aware))
    stack.enter_context(patch("gui.responsive_controller.get_primary_work_area", return_value=work_area))
    stack.enter_context(patch("gui.window_chrome_bridge.get_windows_work_area", return_value=work_area))


class TestPillRendererSurfaceCache(unittest.TestCase):
    """Verify root-safe LRU PIL surface caching and mocked Tk/ImageTk fallback."""

    def test_lru_cache_hits_across_distinct_tk_roots_without_leaking(self) -> None:
        pr._render_pill_rgb_cached.cache_clear()
        style = pr.PillStyle(BG_SUBSURFACE, BORDER_MUTED)
        r1, r2 = tk.Tk(), tk.Tk()
        r1.withdraw(); r2.withdraw()
        try:
            with patch.object(pr, "_render_pill_surface", wraps=pr._render_pill_surface) as spy:
                p1a = pr.render_pill_photo(r1, (120, 40), BG_BASE, 11, style)
                p1b = pr.render_pill_photo(r1, (120, 40), BG_BASE, 11, style)
                p2 = pr.render_pill_photo(r2, (120, 40), BG_BASE, 11, style)
                self.assertEqual(spy.call_count, 1)
            self.assertIsNotNone(p1a); self.assertIsNotNone(p1b); self.assertIsNotNone(p2)
            self.assertIsNot(p1a, p2)
            info = pr._render_pill_rgb_cached.cache_info()
            self.assertEqual(info.maxsize, 96)
            self.assertGreaterEqual(info.hits, 2)
            r1.destroy()
            lbl = tk.Label(r2, image=p2)
            lbl.pack()
            r2.update_idletasks()
            self.assertEqual(int(lbl.cget("image") != ""), 1)
        finally:
            for root in (r1, r2):
                try:
                    root.destroy()
                except tk.TclError:
                    pass

    def test_render_pill_photo_fallback_when_imagetk_or_master_mocked(self) -> None:
        style = pr.PillStyle(BG_SUBSURFACE, BORDER_MUTED)
        self.assertIsNone(pr.render_pill_photo(object(), (120, 40), BG_BASE, 11, style))
        root = tk.Tk(); root.withdraw()
        try:
            with patch.object(pr.ImageTk, "PhotoImage", side_effect=RuntimeError("mock fail")):
                self.assertIsNone(pr.render_pill_photo(root, (120, 40), BG_BASE, 11, style))
            with patch.object(pr.ImageTk, "PhotoImage", return_value="mock_photo"):
                self.assertEqual(pr.render_pill_photo(root, (120, 40), BG_BASE, 11, style), "mock_photo")
        finally:
            root.destroy()


class TestPillButtonLazyStatesAndTargetWidth(unittest.TestCase):
    """Verify _render_sig memoization, lazy hover/pressed states, target_width, and configure cancel."""

    def test_lazy_hover_pressed_states_and_render_sig_memoization(self) -> None:
        pr._render_pill_rgb_cached.cache_clear()
        root = tk.Tk(); root.withdraw()
        try:
            with patch("gui.components.pill_button.render_pill_photo", wraps=pr.render_pill_photo) as spy:
                btn = PillButton(root, text="|| Pause", width=110, height=40, parent_bg=BG_BASE)
                self.assertEqual(spy.call_count, 1)
                self.assertIsNotNone(btn._normal_photo)
                self.assertIsNone(btn._hover_photo)
                self.assertIsNone(btn._pressed_photo)
                self.assertIsNotNone(btn._render_sig)

                btn._render_pills(btn._curr_w, btn._curr_h)
                self.assertEqual(spy.call_count, 1)

                btn._on_enter(); btn._on_leave(); btn._on_enter()
                self.assertIsNotNone(btn._hover_photo)
                self.assertEqual(spy.call_count, 2)

                btn._on_press(); btn._on_release(); btn._on_press()
                self.assertIsNotNone(btn._pressed_photo)
                self.assertEqual(spy.call_count, 3)

                btn._render_pills(160, 44)
                self.assertIsNotNone(btn._hover_photo)
                self.assertIsNotNone(btn._pressed_photo)
        finally:
            root.destroy()

    def test_set_pill_metrics_target_width_and_configure_within_2px_cancels_timer(self) -> None:
        root = tk.Tk(); root.withdraw()
        try:
            btn = PillButton(root, text="|| Pause", width=90, height=40, parent_bg=BG_BASE)
            btn.pack()
            root.update_idletasks()
            btn._on_configure(SimpleNamespace(widget=btn, width=220, height=40))
            self.assertIsNotNone(btn._resize_after_id)

            btn.set_pill_metrics(44, corner_radius=12, target_width=175)
            self.assertEqual((btn._curr_w, btn._curr_h), (175, 44))
            self.assertIsNone(btn._resize_after_id)

            btn.set_pill_metrics(44, corner_radius=12, target_width=10)
            self.assertEqual(btn._curr_w, btn.get_min_required_width())

            btn._on_configure(SimpleNamespace(widget=btn, width=260, height=44))
            self.assertIsNotNone(btn._resize_after_id)
            btn._on_configure(SimpleNamespace(widget=btn, width=btn._curr_w + 1, height=44))
            self.assertIsNone(btn._resize_after_id)
            self.assertIsNone(btn._pending_resize)
        finally:
            root.destroy()


class TestDashboardGridPlanAndIdempotentLayout(unittest.TestCase):
    """Verify exact grid width estimation, idempotent column mode, and zero intermediate flushes."""

    def test_estimate_action_button_widths_and_compute_plan(self) -> None:
        mins = (90, 110, 110, 90, 110, 122)
        self.assertEqual(dag.estimate_action_button_widths(20, 3, mins), mins)

        w3 = dag.estimate_action_button_widths(369, 3, mins)
        self.assertEqual(len(w3), 6)
        self.assertEqual(w3[:3], w3[3:])
        self.assertEqual(sum(w3[:3]), 369 - 16)
        self.assertTrue(all(w >= m for w, m in zip(w3, mins)))

        w2 = dag.estimate_action_button_widths(309, 2, mins)
        self.assertEqual(len(w2), 6)
        self.assertTrue(all(w >= max(mins) for w in w2))
        self.assertLessEqual(w2[0] + w2[1] + 12, 309)

        partial_view = SimpleNamespace(btn_pause=None, grid_frame=None)
        self.assertEqual(dag.compute_action_grid_plan(partial_view, 369), (3, (), None, None))

        full_view = SimpleNamespace(grid_frame=MagicMock())
        for attr, m in zip(_ACTION_ATTRS, mins):
            setattr(full_view, attr, SimpleNamespace(_base_w=m, get_min_required_width=lambda v=m: v, grid=MagicMock()))
        cols, got_mins, tws, sig = dag.compute_action_grid_plan(full_view, 369)
        self.assertEqual((cols, got_mins, tws), (3, mins, w3))
        self.assertEqual(sig, (3, 90, 110, 122))
        with patch.object(dag, "unlock_oversized_action_pills") as unlock_spy:
            dag.sync_action_grid_layout(full_view, available_width=369, skip_unlock=True)
        unlock_spy.assert_not_called()

    def test_configure_columns_skips_repack_and_sync_skips_idletasks(self) -> None:
        with ExitStack() as stack:
            _enter_app_patches(stack)
            app = UnifiedSentinelApp(config=SettingsConfig(), dry_run=True, auto_start=False)
            try:
                app.attributes("-alpha", 0.0)
                dv = app.dashboard_view
                with patch.object(dl, "_clear_dashboard_bindings", wraps=dl._clear_dashboard_bindings) as clear_spy:
                    dl.configure_dashboard_columns(dv, True, tier="studio")
                    self.assertEqual(clear_spy.call_count, 0)
                    dl.configure_dashboard_columns(dv, True, tier="wide")
                    self.assertEqual(clear_spy.call_count, 1)
                    dl.configure_dashboard_columns(dv, True, tier="wide")
                    self.assertEqual(clear_spy.call_count, 1)

                mock_view = SimpleNamespace(
                    left_col=MagicMock(),
                    right_col=MagicMock(), gauge_card=MagicMock(), grid_frame=MagicMock(),
                    health_header=MagicMock(), health_viewport=MagicMock(),
                    grid_columnconfigure=MagicMock(), grid_rowconfigure=MagicMock(),
                )
                mock_view.left_col.winfo_manager.return_value = MagicMock()
                dl.configure_dashboard_columns(mock_view, True, tier="studio")
                mock_view.left_col.grid.assert_called_once()

                self.assertTrue(callable(dl._flush_view_idletasks))
                m = compute_responsive_metrics(1280, 800, dpi_scale=1.0)
                with patch.object(dl, "_flush_view_idletasks") as flush_spy:
                    dl.sync_dashboard_responsive_widgets(dv, m, dv.btn_pause.cget("font"), dpi_aware=False)
                flush_spy.assert_not_called()
            finally:
                app._shutdown_and_exit()


class TestEndToEndZeroPostRevealTimers(unittest.TestCase):
    """Verify real Tk Dashboard reflow emits 0 post-reveal 55ms timers across DPI and maximize."""

    def test_reveal_staged_window_zero_pending_timers(self) -> None:
        scenarios = (
            (1.0, (780, 520)),
            (1.25, (975, 650)),
            (1.5, (1170, 780)),
        )
        for dpi, (w, h) in scenarios:
            with self.subTest(dpi=dpi, size=(w, h)), ExitStack() as stack:
                _enter_app_patches(stack, dpi_scale=dpi)
                app = UnifiedSentinelApp(
                    config=SettingsConfig(minimize_to_tray=True),
                    dry_run=True, auto_start=False, startup_launch_mode="tray",
                )
                orig_scale = float(app.tk.call("tk", "scaling"))
                try:
                    app.attributes("-alpha", 0.0)
                    if dpi > 1.001:
                        app.tk.call("tk", "scaling", dpi)
                    app.geometry(f"{w}x{h}+-2500+-2500")
                    reveal_staged_window(app, target_size=(w, h))
                    app.attributes("-alpha", 0.0)
                    dv = app.dashboard_view
                    pending = [a for a in _ACTION_ATTRS if getattr(dv, a)._resize_after_id is not None]
                    self.assertEqual(pending, [], f"Post-reveal 55ms timers active: {pending}")
                    app.update()
                    for a in _ACTION_ATTRS:
                        btn = getattr(dv, a)
                        self.assertLessEqual(abs(int(btn.winfo_width()) - btn._curr_w), 2)
                        self.assertGreaterEqual(btn._curr_w, btn.get_min_required_width())
                finally:
                    if dpi > 1.001 and app.winfo_exists():
                        app.tk.call("tk", "scaling", orig_scale)
                    app._shutdown_and_exit()

    def _verify_single_pass_sizes(self, app: UnifiedSentinelApp, sizes: tuple, dpi: float) -> None:
        dv = app.dashboard_view
        for w, h in sizes:
            m = compute_dpi_compensated_metrics(w, h, dpi, dpi > 1.001)
            app.geometry(f"{w}x{h}+-2500+-2500")
            rescale_named_fonts(app, m.font_scale)
            dv.apply_responsive_metrics(m)
            app.update_idletasks(); app.update()
            pending = [a for a in _ACTION_ATTRS if getattr(dv, a)._resize_after_id is not None]
            self.assertEqual(pending, [], f"Single-pass 55ms timers at {w}x{h}: {pending}")
            for a in _ACTION_ATTRS:
                btn = getattr(dv, a)
                self.assertLessEqual(abs(int(btn.winfo_width()) - btn._curr_w), 2)
                self.assertGreaterEqual(btn._curr_w, btn.get_min_required_width())

    def test_single_pass_reflow_zero_timers_across_breakpoints(self) -> None:
        for dpi, sizes in (
            (1.0, ((1920, 1040), (780, 520), (660, 480), (600, 480), (1280, 800), (780, 520))),
            (1.25, ((975, 650), (1920, 1040), (975, 650))),
            (1.5, ((1170, 780), (1920, 1040), (1170, 780))),
        ):
            with self.subTest(single_pass_dpi=dpi), ExitStack() as stack:
                _enter_app_patches(stack, dpi_scale=dpi)
                app = UnifiedSentinelApp(config=SettingsConfig(), dry_run=True, auto_start=False)
                orig_scale = float(app.tk.call("tk", "scaling"))
                try:
                    app.attributes("-alpha", 0.0)
                    if dpi > 1.001:
                        app.tk.call("tk", "scaling", dpi)
                    app.update_idletasks(); app.update()
                    self._verify_single_pass_sizes(app, sizes, dpi)
                finally:
                    if dpi > 1.001 and app.winfo_exists():
                        app.tk.call("tk", "scaling", orig_scale)
                    app._shutdown_and_exit()


if __name__ == "__main__":
    unittest.main()
