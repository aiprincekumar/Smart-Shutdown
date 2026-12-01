# -*- coding: utf-8 -*-
"""
tests.test_history_view_ui: Phase 3 tests for HistoryPresenter, HistoryCards,
HistoryView pagination/scroll/KPI/export/clear, and UnifiedSentinelApp bridge sync.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import ast
from contextlib import ExitStack
import csv
from datetime import datetime
import io
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
import tkinter as tk
import unittest
from unittest.mock import patch

from core.config import SettingsConfig
from core.history import HistoryEventInput, HistoryStore, build_pause_event, build_power_event, build_session_event
from gui.app_event_bridge import drain_coordinator_events, handle_snooze_action
from gui.components.history_presenter import (
    CSV_COLUMNS, PAGE_SIZE, SUBTAB_DEFS, build_history_csv, build_history_input,
    format_display_timestamp, matches_date_filter, matches_history_filter,
    resolve_card_visuals, slice_history_page, write_history_csv_file,
)
from gui.components.history_view import HistoryView
from gui.components.slim_scrollbar import SlimCanvasScrollbar, SlimScrollableFrame
from gui.unified_app import UnifiedSentinelApp

ROOT_DIR = Path(__file__).resolve().parent.parent
_CTRL = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith)


def _ast_depth(node: ast.AST, cur: int = 0) -> int:
    """Compute maximum control-flow nesting depth inside a function AST node."""
    best = cur
    for ch in ast.iter_child_nodes(node):
        if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        best = max(best, _ast_depth(ch, cur + 1 if isinstance(ch, _CTRL) else cur))
    return best


def _enter_patches(stack: ExitStack) -> None:
    """Apply strict hermetic patches preventing OS, tray, log, or settings mutations."""
    net = SimpleNamespace(bytes_recv=0, bytes_sent=0)
    sys_m = {"ram_percent": 40.0, "ram_used_gb": 6.4, "ram_total_gb": 16.0, "disk_percent": 50.0, "disk_used_gb": 250.0, "disk_total_gb": 500.0, "gpu_percent": None, "gpu_temp_c": None, "battery_percent": None, "battery_plugged": None, "uptime_sec": 300}
    tree = {"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}
    for tgt, val in (
        ("gui.app_event_bridge.save_settings_config", True), ("gui.app_event_bridge.sync_windows_startup", None),
        ("gui.components.settings_view.is_startup_enabled", False), ("core.audio.is_audio_stream_active", False),
        ("core.process_tree.get_process_tree_telemetry", tree), ("core.process_tree.is_process_tree_busy", False),
        ("psutil.cpu_percent", 2.0), ("psutil.net_io_counters", net), ("core.telemetry_collector.collect_system_metrics", sys_m),
        ("core.input_hook.get_last_input_tick", 1000), ("core.input_hook.get_user_idle_seconds", 0.0), ("core.input_hook.get_idle_seconds", 0.0),
    ):
        stack.enter_context(patch(tgt, return_value=val))
    stack.enter_context(patch("gui.unified_app.create_system_tray_icon", side_effect=lambda *a, **k: None))


def _seed_kpis(store: HistoryStore) -> None:
    """Seed mixed power, pause, resume, dry-run, and reboot events for A3 KPI checks."""
    store.record_event(build_session_event("system_reboot", "System Reboot Detected", reason="Boot delta"))
    store.record_event(build_pause_event("countdown_paused", "Countdown Paused", reason="User clicked pause"))
    store.record_event(build_pause_event("user_snooze", "User Snooze Activated", reason="+5m"))
    store.record_event(build_pause_event("countdown_resumed", "Countdown Resumed", reason="Resumed"))
    store.record_event(build_pause_event("auto_pause", "Auto-Paused", reason="AI busy"))
    store.record_power_dispatch("Shutdown", dry_run=False, mode="LIVE", reason="Countdown 00:00", checkpoint=False)
    store.record_power_dispatch("Hibernate", dry_run=False, mode="LIVE", reason="Hibernated", checkpoint=False)
    store.record_power_dispatch("Sleep", dry_run=False, mode="LIVE", reason="Slept", checkpoint=False)
    store.record_power_dispatch("Shutdown", dry_run=True, mode="SIMULATION", reason="Sim", checkpoint=False)


def _assert_ast_rules(case: unittest.TestCase, rel: str, tree: ast.AST, check_no_tk: bool) -> None:
    """Assert function line/depth/param budgets and optional zero-tkinter constraint."""
    param_targets = {
        "gui/components/history_presenter.py",
        "gui/components/history_cards.py",
        "gui/components/history_view.py",
        "gui/app_event_bridge.py",
        "gui/app_event_handlers.py",
        "gui/history_bridge.py",
        "tests/test_history_view_ui.py",
    }
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            case.assertLessEqual((n.end_lineno or n.lineno) - n.lineno + 1, 50, f"{rel}:{n.name}")
            case.assertLessEqual(_ast_depth(n), 4, f"{rel}:{n.name}")
            if rel in param_targets:
                params = [a for a in (*n.args.posonlyargs, *n.args.args, *n.args.kwonlyargs) if a.arg not in ("self", "cls")]
                case.assertLessEqual(len(params), 4, f"{rel}:{n.name} params={len(params)}")
        if check_no_tk and isinstance(n, ast.Import):
            case.assertFalse(any("tkinter" in a.name for a in n.names), rel)
        elif check_no_tk and isinstance(n, ast.ImportFrom) and n.module:
            case.assertNotIn("tkinter", n.module, rel)


class TestHistoryPresenterAndRule28(unittest.TestCase):
    """Rule 28 BOM/AST budgets, zero-Tk presenter, local-midnight filters, and CSV export."""

    def test_rule28_bom_ast_budgets_zero_tk_and_sparkline_preservation(self) -> None:
        budgets = (
            ("gui/components/history_presenter.py", 240, 14336),
            ("gui/components/history_cards.py", 180, 10240),
            ("gui/components/history_view.py", 231, 14336),
            ("gui/app_event_bridge.py", 350, 24576),
            ("gui/app_event_handlers.py", 150, 8192),
            ("gui/unified_app.py", 350, 24576),
            ("tests/test_history_view_ui.py", 380, 20480),
        )
        for rel, max_l, max_b in budgets:
            raw = (ROOT_DIR / rel).read_bytes()
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"), f"Missing BOM: {rel}")
            self.assertLess(len(raw), max_b, f"{rel} bytes={len(raw)}")
            src = raw.decode("utf-8-sig")
            self.assertLess(len(src.splitlines()), max_l, f"{rel} lines={len(src.splitlines())}")
            _assert_ast_rules(self, rel, ast.parse(src), rel.endswith("history_presenter.py"))
        for rel in ("gui/app_event_bridge.py", "gui/app_event_handlers.py", "gui/unified_app.py"):
            self.assertIn("push_sparklines=False", (ROOT_DIR / rel).read_text(encoding="utf-8-sig"), rel)

    def test_presenter_timestamps_date_filters_pagination_and_csv(self) -> None:
        self.assertEqual(SUBTAB_DEFS[0], ("all", "📋 All"))
        self.assertEqual(len(SUBTAB_DEFS), 6)
        ts = format_display_timestamp({"timestamp": "Just now", "timestamp_epoch": 1764244800.0})
        self.assertNotIn("just now", ts.lower())
        self.assertRegex(ts, r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")

        now_dt = datetime(2026, 11, 27, 10, 30, 0)
        now_ep = now_dt.timestamp()
        midnight = now_dt.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
        self.assertTrue(matches_date_filter({"timestamp_epoch": midnight + 60}, "Today", now_epoch=now_ep))
        self.assertFalse(matches_date_filter({"timestamp_epoch": midnight - 60}, "Today", now_epoch=now_ep))
        self.assertTrue(matches_date_filter({"timestamp_epoch": now_ep - 6 * 86400}, "Past 7 Days", now_epoch=now_ep))
        self.assertFalse(matches_date_filter({"timestamp_epoch": now_ep - 8 * 86400}, "Past 7 Days", now_epoch=now_ep))
        self.assertTrue(matches_date_filter({"timestamp_epoch": now_ep - 29 * 86400}, "Past 30 Days", now_epoch=now_ep))
        self.assertFalse(matches_date_filter({"timestamp_epoch": now_ep - 31 * 86400}, "Past 30 Days", now_epoch=now_ep))

        items = [{"title": f"Ev {i}", "timestamp_epoch": float(i), "category": "sessions"} for i in range(150)]
        page1, rem1 = slice_history_page(items, PAGE_SIZE)
        self.assertEqual((len(page1), rem1, page1[0]["title"], page1[-1]["title"]), (50, 100, "Ev 149", "Ev 100"))
        self.assertTrue(matches_history_filter({"category": "power", "title": "Shutdown"}, "all", "shut", "All Dates"))
        self.assertEqual(resolve_card_visuals({"category": "power", "event_code": "system_reboot", "mode": "LIVE"})[0], "🔄")

        with tempfile.TemporaryDirectory() as tmp:
            out_csv = Path(tmp) / "export.csv"
            write_history_csv_file(str(out_csv), build_history_csv(items[:2]))
            raw_bytes = out_csv.read_bytes()
            self.assertTrue(raw_bytes.startswith(b"\xef\xbb\xbf"))
            self.assertIn("Ev 1", raw_bytes.decode("utf-8-sig"))

    def test_build_history_input_csv_39_columns_and_bridge_rule28(self) -> None:
        norm, ev_in = build_history_input({
            "category": "power", "event_code": "shutdown_executed", "title": "Clean Shutdown",
            "source": "coordinator", "pid": 4321, "metadata": {"action_type": "Shutdown", "apps_closed_count": 3},
        })
        self.assertEqual((ev_in.pid, norm["pid"], ev_in.metadata["apps_closed_count"]), (4321, 4321, 3))
        rows = list(csv.reader(io.StringIO(build_history_csv([norm]))))
        self.assertEqual(len(CSV_COLUMNS), 39)
        self.assertEqual(tuple(rows[0]), CSV_COLUMNS)
        for col in ("id", "event_uid", "timestamp_epoch", "timestamp_iso", "source", "pid", "metadata_json", "action_type", "apps_closed_count"):
            self.assertIn(col, rows[0])
        self.assertEqual(rows[1][rows[0].index("pid")], "4321")
        self.assertIn('"apps_closed_count":3', rows[1][rows[0].index("metadata_json")])

        bridge = ROOT_DIR / "gui" / "history_bridge.py"
        raw = bridge.read_bytes()
        self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
        self.assertLess(len(raw), 8192)
        src = raw.decode("utf-8-sig")
        self.assertLess(len(src.splitlines()), 120)
        _assert_ast_rules(self, "gui/history_bridge.py", ast.parse(src), True)


class TestHistoryViewWidgetsAndPagination(unittest.TestCase):
    """HistoryView SlimScrollableFrame, zero bind_all, 150-event Load More, KPIs, and guards."""

    def test_slim_scrollbar_zero_bind_all_pagination_wheel_and_kpis(self) -> None:
        for rel in ("gui/components/history_view.py", "gui/components/history_cards.py"):
            self.assertNotIn("bind_all", (ROOT_DIR / rel).read_text(encoding="utf-8-sig"), rel)
        store = HistoryStore(db_path=":memory:")
        root = tk.Tk()
        root.withdraw(); root.attributes("-alpha", 0.0); root.geometry("760x500+-2500+-2500")
        try:
            _seed_kpis(store)
            for idx in range(141):
                store.record_event(HistoryEventInput(category="blockers", event_code="blocker_inhibitor", title=f"Blocker #{idx}", reason="audio_active", timestamp_epoch=1700000000.0 + idx))
            hv = HistoryView(root, history_store=store)
            hv.pack(fill="both", expand=True)
            root.update_idletasks(); root.update()

            self.assertEqual(hv.active_subtab, "all")
            self.assertIsInstance(hv.history_viewport, SlimScrollableFrame)
            self.assertIsInstance(hv.scrollbar, SlimCanvasScrollbar)
            self.assertEqual(int(hv.scrollbar.cget("width")), 5)
            self.assertEqual(hv.lbl_kpi_reboots.cget("text"), "Total Reboots: 1")
            self.assertEqual(hv.lbl_kpi_pauses.cget("text"), "User Pauses: 2")
            self.assertEqual(hv.lbl_kpi_shutdowns.cget("text"), "Clean Shutdowns: 1")
            self.assertEqual(hv.lbl_count.cget("text"), "Showing 50 of 150")
            self.assertIsNotNone(hv.btn_load_more)

            first_child = hv.cards_frame.winfo_children()[0]
            first_child.event_generate("<MouseWheel>", delta=-120)
            root.update_idletasks()
            self.assertGreater(hv.canvas.yview()[0], 0.0)

            hv.btn_load_more.invoke(); root.update_idletasks()
            self.assertEqual(hv.lbl_count.cget("text"), "Showing 100 of 150")
            hv.btn_load_more.invoke(); root.update_idletasks()
            self.assertEqual(hv.lbl_count.cget("text"), "Showing 150 of 150")
            self.assertIsNone(hv.btn_load_more)

            hv.set_subtab("power"); root.update_idletasks()
            self.assertEqual(hv.lbl_count.cget("text"), "Showing 4 of 4")
            hv.filter_history("Hibernate"); root.update_idletasks()
            self.assertEqual(hv.lbl_count.cget("text"), "Showing 1 of 1")
        finally:
            store.close(); root.destroy()

    def test_clear_and_export_prompt_free_vs_interactive_guards(self) -> None:
        store = HistoryStore(db_path=":memory:")
        root = tk.Tk()
        root.withdraw(); root.attributes("-alpha", 0.0)
        try:
            store.record_event(build_power_event("Shutdown", dry_run=False, mode="LIVE", reason="Clean"))
            hv = HistoryView(root, history_store=store, confirm_clear=True, page_size=25)
            self.assertEqual(hv.page_size, 25)
            hv.pack(fill="both", expand=True); root.update_idletasks()

            with tempfile.TemporaryDirectory() as tmp:
                direct_path = Path(tmp) / "direct.csv"
                save_path = Path(tmp) / "dialog.csv"
                with patch("gui.components.history_view.messagebox.askyesno") as ask_mock, patch(
                    "gui.components.history_view.filedialog.asksaveasfilename", return_value=str(save_path)
                ) as save_mock:
                    csv_str = hv.export_csv(str(direct_path))
                    self.assertIn("Clean Shutdown Executed", csv_str)
                    self.assertTrue(direct_path.read_bytes().startswith(b"\xef\xbb\xbf"))
                    save_mock.assert_not_called()

                    chosen = hv._on_export_click()
                    self.assertEqual(chosen, str(save_path))
                    self.assertTrue(save_path.read_bytes().startswith(b"\xef\xbb\xbf"))
                    save_mock.assert_called_once()

                    ask_mock.return_value = False
                    hv._on_clear_clicked()
                    self.assertEqual(store.count_events(), 1)

                    ask_mock.return_value = True
                    hv._on_clear_clicked()
                    self.assertEqual(store.count_events(), 0)
                    self.assertEqual(hv.lbl_count.cget("text"), "Showing 0 of 0")

            hv.add_event("power", "Clean Shutdown", "Just now", "Manual")
            self.assertEqual(hv.lbl_kpi_shutdowns.cget("text"), "Clean Shutdowns: 1")
            self.assertNotIn("just now", hv._events[0]["timestamp"].lower())
            with patch("gui.components.history_view.messagebox.askyesno") as ask_mock:
                hv.clear_history()
                ask_mock.assert_not_called()
                self.assertEqual(store.count_events(), 0)
        finally:
            store.close(); root.destroy()

    def test_append_persisted_event_upserts_in_place_by_uid(self) -> None:
        store = HistoryStore(db_path=":memory:")
        root = tk.Tk()
        root.withdraw(); root.attributes("-alpha", 0.0)
        try:
            hv = HistoryView(root, history_store=store)
            hv.pack(fill="both", expand=True); root.update_idletasks()
            pre = store.record_power_dispatch("Shutdown", dry_run=False, mode="LIVE", reason="T=0", checkpoint=False)
            self.assertTrue(hv.append_persisted_event(pre))
            self.assertEqual((len(hv._events), hv.lbl_kpi_shutdowns.cget("text")), (1, "Clean Shutdowns: 1"))
            self.assertFalse(hv.append_persisted_event(pre))
            failed = store.mark_power_dispatch_failed(pre["event_uid"], "Access denied", checkpoint=False)
            self.assertIsNotNone(failed)
            self.assertTrue(hv.append_persisted_event(failed))
            self.assertEqual(len(hv._events), 1)
            self.assertEqual((hv._events[0]["event_code"], hv._events[0]["status"]), ("power_action_failed", "failed"))
            self.assertEqual(hv.lbl_kpi_shutdowns.cget("text"), "Clean Shutdowns: 0")
            self.assertEqual(hv.lbl_count.cget("text"), "Showing 1 of 1")
        finally:
            store.close(); root.destroy()


class TestUnifiedAppHistoryBridgeIntegration(unittest.TestCase):
    """Offscreen UnifiedSentinelApp layout, hydration, HISTORY_EVENT, and zero duplicates."""

    def test_offscreen_720x500_hydration_live_events_and_zero_duplicates(self) -> None:
        with ExitStack() as stack:
            _enter_patches(stack)
            store = HistoryStore(db_path=":memory:")
            store.record_power_dispatch("Shutdown", dry_run=False, mode="LIVE", reason="Prior run", checkpoint=False)
            store.record_event(build_session_event("system_reboot", "System Reboot Detected", reason="Boot +60s"))
            cfg = SettingsConfig(execution_mode="Simulation")
            app = UnifiedSentinelApp(config=cfg, dry_run=True, auto_start=False)
            app.coordinator.history_store = store
            app.history_store = store
            store.begin_session(mode="SIMULATION", details="Test boot")
            app.history_view.history_store = store
            app.history_view.load_events(store.get_events())
            stack.callback(app.destroy)
            stack.callback(store.close)

            app.withdraw(); app.attributes("-alpha", 0.0); app.geometry("720x500+-2500+-2500")
            app.switch_tab("history"); app.update_idletasks(); app.update()

            hv = app.history_view
            self.assertEqual(hv.active_subtab, "all")
            self.assertLessEqual(hv.toolbar.winfo_reqwidth(), 695)
            self.assertGreater(hv.toolbar.winfo_width(), 0)
            self.assertGreater(hv.cards_frame.winfo_width(), 0)
            self.assertEqual(hv.lbl_kpi_reboots.cget("text"), "Total Reboots: 1")
            self.assertEqual(hv.lbl_kpi_shutdowns.cget("text"), "Clean Shutdowns: 1")

            before_cnt = len(hv._events)
            with patch.object(app.coordinator, "_close_apps_for_shutdown"), patch.object(app.coordinator, "_schedule_demo_reset"), patch(
                "core.coordinator.shutdown_dispatcher.execute_shutdown", return_value=True
            ):
                app._on_force_shutdown_clicked()
            handle_snooze_action(app, 300)
            drain_coordinator_events(app)
            app.update_idletasks()

            self.assertEqual(len(hv._events), before_cnt + 2)
            self.assertEqual(sum(1 for e in hv._events if e.get("event_code") == "dry_run_power"), 1)
            self.assertEqual(sum(1 for e in hv._events if e.get("event_code") == "user_snooze"), 1)
            self.assertFalse(any("just now" in str(e.get("timestamp", "")).lower() for e in hv._events))
            self.assertEqual(hv.lbl_kpi_pauses.cget("text"), "User Pauses: 1")

            app.geometry("780x520+-2500+-2500"); app.update_idletasks(); app.update()
            self.assertGreater(hv.toolbar.winfo_width(), 700)


if __name__ == "__main__":
    unittest.main()
