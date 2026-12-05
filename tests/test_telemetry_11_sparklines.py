# -*- coding: utf-8 -*-
"""tests.test_telemetry_11_sparklines: TelemetryView sparkline & cadence tests."""

import ast, tkinter as tk, unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, Tuple
from unittest.mock import patch

from core.config import SettingsConfig
from core.monitoring_registry import MONITORING_KEYS
from core.models import TargetMode
from gui.app_event_bridge import apply_mode_change, apply_save_settings
from gui.components.sparklines import CanvasSparkline
from gui.components.telemetry_sparklines import (
    SPARKLINE_FILL_MAP, SPARKLINE_SPECS, extract_sparkline_sample, resolve_sparkline_colors,
)
from gui.components.telemetry_specs import TELEMETRY_CARD_SPECS
from gui.components.telemetry_view import TelemetryView
from gui.theme import ACCENT_CYAN, ACCENT_PURPLE, STATUS_AMBER, STATUS_CRIMSON, STATUS_EMERALD, STATUS_SLATE
from gui.unified_app import UnifiedSentinelApp

ROOT_DIR = Path(__file__).resolve().parent.parent
_CTRL = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith)
_KEYS = ("cpu", "net", "ai", "audio", "tree", "inactivity", "ram", "disk", "gpu", "igpu", "battery", "mobo", "uptime")
_DUAL_KEYS = ("net", "cpu", "disk", "gpu", "igpu", "battery", "mobo")
_EXPECTED_KINDS = {
    "cpu": "spark_cpu", "net": "spark_net", "ai": "spark_state", "audio": "spark_state",
    "tree": "spark_state", "inactivity": "spark_pct", "ram": "spark_pct", "disk": "spark_pct",
    "gpu": "spark_pct", "igpu": "spark_pct", "battery": "spark_pct", "mobo": "spark_pct", "uptime": "spark_state",
}
_FULL = {
    "state": "AI_EVALUATION", "target_mode": "SIMULATION", "cpu_percent": 18.5, "cpu_threshold": 15.0,
    "cpu_temp_c": 62.0, "net_rx_kbps": 8.0, "net_tx_kbps": 4.0, "net_total_kb": 12.0, "net_threshold": 50.0,
    "subagent_count": 2, "active_sessions_count": 1, "ai_state": "WORKING",
    "audio_inhibit_enabled": True, "audio_active": True, "is_tree_busy": True, "worker_count": 2, "memory_mb": 512,
    "idle_sec": 30, "inactivity_threshold_sec": 60, "ram_percent": 82.0, "ram_used_gb": 13.1, "ram_total_gb": 16.0,
    "disk_percent": 94.0, "disk_used_gb": 470.0, "disk_total_gb": 500.0, "disk_temp_c": 41.0,
    "gpu_percent": 65.0, "gpu_temp_c": 70.0, "igpu_percent": 42.0, "igpu_temp_c": 57.0,
    "battery_percent": 75.0, "battery_plugged": True, "battery_temp_c": 34.0, "mobo_temp_c": 44.6, "uptime_sec": 3720,
}


def _ast_depth(node: ast.AST, d: int = 0) -> int:
    """Compute maximum control-flow nesting depth inside a function AST node."""
    best = d
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        best = max(best, _ast_depth(child, d + 1 if isinstance(child, _CTRL) else d))
    return best


def _check_ast(case: unittest.TestCase, rel: str, tree: ast.AST) -> None:
    """Assert every function/method stays <= 50 lines and depth <= 4 (params <= 4 on new modules)."""
    for n in ast.walk(tree):
        if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        case.assertLessEqual((n.end_lineno or n.lineno) - n.lineno + 1, 50, f"{rel}:{n.name}")
        case.assertLessEqual(_ast_depth(n), 4, f"{rel}:{n.name}")
        if rel != "gui/components/sparklines.py":
            case.assertLessEqual(len(n.args.args) + len(n.args.posonlyargs), 4, f"{rel}:{n.name}")


def _check_no_tk(case: unittest.TestCase, rel: str, tree: ast.AST) -> None:
    """Assert parsed AST contains zero tkinter imports."""
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            case.assertFalse(any("tkinter" in a.name for a in n.names), rel)
        elif isinstance(n, ast.ImportFrom) and n.module:
            case.assertNotIn("tkinter", n.module, rel)


def _enter_patches(stack: ExitStack) -> None:
    """Apply strict hermetic patches preventing OS, tray, log, or settings mutations."""
    net = SimpleNamespace(bytes_recv=0, bytes_sent=0)
    sys_m = {
        "ram_percent": 40.0, "ram_used_gb": 6.4, "ram_total_gb": 16.0, "disk_percent": 50.0, "disk_used_gb": 250.0,
        "disk_total_gb": 500.0, "gpu_percent": None, "gpu_temp_c": None, "igpu_percent": None, "igpu_temp_c": None,
        "cpu_temp_c": None, "disk_temp_c": None, "battery_temp_c": None, "mobo_temp_c": None,
        "battery_percent": None, "battery_plugged": None, "uptime_sec": 300,
    }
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


def _make_app(w: int = 780, h: int = 520, audio: bool = True) -> UnifiedSentinelApp:
    """Instantiate offscreen UnifiedSentinelApp with settled geometry."""
    app = UnifiedSentinelApp(
        config=SettingsConfig(audio_inhibit_enabled=audio, execution_mode="Simulation", monitoring_features={k: True for k in MONITORING_KEYS}),
        dry_run=True, auto_start=False,
    )
    app.withdraw(); app.attributes("-alpha", 0.0); app.geometry(f"{w}x{h}+-2500+-2500")
    app.update_idletasks(); app.update()
    return app


def _buf_snap(tv: TelemetryView) -> Dict[str, Tuple[float, ...]]:
    """Capture immutable buffer snapshots for all 12 sparklines plus dual buffer2."""
    snap = {k: tuple(tv.telemetry_sparklines[k].buffer) for k in _KEYS}
    for dk in _DUAL_KEYS:
        snap[f"{dk}2"] = tuple(tv.telemetry_sparklines[dk].buffer2)
    return snap


def _assert_studio_geometry(case: unittest.TestCase, tv: TelemetryView) -> None:
    """Assert 13 Studio cards have positive size, zero overflow, and zero overlap."""
    cw, cont_w = tv.telemetry_canvas.winfo_width(), tv.cards_container.winfo_width()
    case.assertGreater(cw, 0)
    cards = [tv.telemetry_cards[k][0] for k in _KEYS]
    for c in cards:
        case.assertGreater(c.winfo_width(), 0); case.assertGreater(c.winfo_height(), 0)
        case.assertLessEqual(c.winfo_reqwidth(), cw); case.assertLessEqual(c.winfo_x() + c.winfo_width(), cont_w)
    for r in range(6):
        l_c, r_c = cards[2 * r], cards[2 * r + 1]
        case.assertLessEqual(l_c.winfo_x() + l_c.winfo_width(), r_c.winfo_x())
        nxt = cards[2 * r + 2]
        case.assertLessEqual(max(l_c.winfo_y() + l_c.winfo_height(), r_c.winfo_y() + r_c.winfo_height()), nxt.winfo_y())
    case.assertEqual(int(tv.card_uptime.grid_info()["columnspan"]), 2)


def _assert_compact_geometry(case: unittest.TestCase, tv: TelemetryView) -> None:
    """Assert 12 Compact cards stack cleanly with zero overflow and zero overlap."""
    cw = tv.telemetry_canvas.winfo_width()
    prev_bottom = 0
    for k in _KEYS:
        c = tv.telemetry_cards[k][0]
        case.assertEqual((c.winfo_manager(), c.winfo_width() > 0, c.winfo_height() > 0), ("pack", True, True))
        case.assertLessEqual(c.winfo_reqwidth(), cw)
        case.assertGreaterEqual(c.winfo_y(), prev_bottom)
        prev_bottom = c.winfo_y() + c.winfo_height()


class TestTelemetrySparklineSpecsAndRule28(unittest.TestCase):
    """Rule 28 AST/BOM checks, sparkline specs, extractors, and colors."""

    def test_rule28_bom_ast_and_zero_tkinter(self) -> None:
        budgets = (
            ("tests/test_telemetry_11_sparklines.py", 360, 20480),
            ("gui/components/telemetry_sparklines.py", 160, 8192),
            ("gui/components/sparklines.py", 200, 12288),
        )
        for rel, max_l, max_b in budgets:
            raw = (ROOT_DIR / rel).read_bytes()
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"), rel); self.assertLess(len(raw), max_b, rel)
            src = raw.decode("utf-8-sig"); self.assertLess(len(src.splitlines()), max_l, rel)
            tree = ast.parse(src); _check_ast(self, rel, tree)
            if rel.endswith("telemetry_sparklines.py"):
                _check_no_tk(self, rel, tree)

    def test_11_sparkline_specs_kinds_and_colors(self) -> None:
        self.assertEqual(len(SPARKLINE_SPECS), 13)
        self.assertEqual(tuple(SPARKLINE_SPECS.keys()), _KEYS)
        self.assertEqual(tuple(s.key for s in TELEMETRY_CARD_SPECS), _KEYS)
        self.assertEqual({s.key: s.kind for s in TELEMETRY_CARD_SPECS}, _EXPECTED_KINDS)
        for k in _KEYS:
            self.assertEqual(SPARKLINE_SPECS[k].is_dual, k in _DUAL_KEYS, k)
        for col, fill in SPARKLINE_FILL_MAP.items():
            self.assertEqual(resolve_sparkline_colors(col, SPARKLINE_SPECS["ram"]), (col, fill))
        self.assertEqual(resolve_sparkline_colors("#123456", SPARKLINE_SPECS["ram"]), (ACCENT_PURPLE, "#1e1633"))

    def test_extract_sparkline_sample_all_11_cards(self) -> None:
        eq, ex = self.assertEqual, extract_sparkline_sample
        eq(ex("cpu", {"cpu_pct": 22.5, "cpu_temp_c": 58.0}, {"cpu_pct": 22.5}), ((22.5, 58.0), 100.0))
        eq(ex("net", {"net_rx_kbps": 8.0, "net_tx_kbps": 4.0}, {"net_rx_kbps": 8.0}), ((8.0, 4.0), 100.0))
        eq(ex("net", {"download_kb": 180.0, "upload_kb": 40.0}, {"upload_kb": 40.0}), ((180.0, 40.0), 180.0))
        self.assertIsNone(ex("net", {"net_total_kb": 99.0}, {"net_total_kb": 99.0}))
        eq(ex("audio", {"audio_inhibit_enabled": True, "audio_active": False}, {"audio_active": False}), ((0.0,), 100.0))
        eq(ex("audio", {"audio_inhibit_enabled": False, "audio_active": True}, {"audio_inhibit_enabled": False}), ((0.0,), 100.0))
        eq(ex("audio", {"audio_inhibit_enabled": True, "audio_active": True}, {"audio_active": True}), ((100.0,), 100.0))
        eq(ex("inactivity", {"idle_sec": 30.0, "idle_threshold": 60.0}, {"idle_sec": 30.0}), ((50.0,), 100.0))
        eq(ex("ram", {"ram_percent": 62.0}, {"ram_percent": 62.0}), ((62.0,), 100.0))
        eq(ex("disk", {"disk_percent": 94.0, "disk_temp_c": 41.0}, {"disk_percent": 94.0}), ((94.0, 41.0), 100.0))
        eq(ex("gpu", {"gpu_percent": 65.0, "gpu_temp_c": 70.0}, {"gpu_percent": 65.0}), ((65.0, 70.0), 100.0))
        eq(ex("gpu", {"gpu_percent": None, "gpu_temp_c": 72.0}, {"gpu_temp_c": 72.0}), ((0.0, 72.0), 100.0))
        eq(ex("gpu", {"gpu_percent": None, "gpu_temp_c": None}, {"gpu_percent": None}), ((0.0, 0.0), 100.0))
        eq(ex("igpu", {"igpu_percent": 42.0, "igpu_temp_c": 57.0}, {"igpu_percent": 42.0}), ((42.0, 57.0), 100.0))
        eq(ex("igpu", {"igpu_percent": 42.0, "igpu_temp_c": None}, {"igpu_percent": 42.0}), ((42.0, 0.0), 100.0))
        eq(ex("battery", {"battery_percent": None}, {"battery_percent": None}), ((0.0, 0.0), 100.0))
        eq(ex("battery", {"battery_percent": 75.0, "battery_temp_c": 34.0}, {"battery_percent": 75.0}), ((75.0, 34.0), 100.0))
        eq(ex("mobo", {"mobo_temp_c": 45.0}, {"mobo_temp_c": 45.0}), ((0.0, 45.0), 100.0))
        eq(ex("mobo", {"mobo_temp_c": None}, {"mobo_temp_c": None}), ((0.0, 0.0), 100.0))
        eq(ex("uptime", {"uptime_sec": 0}, {"uptime_sec": 0}), ((0.0,), 100.0))
        eq(ex("uptime", {"uptime_sec": 3720}, {"uptime_sec": 3720}), ((100.0,), 100.0))

    def test_extract_sparkline_ai_tree_and_edge_cases(self) -> None:
        eq = self.assertEqual
        eq(extract_sparkline_sample("ai", {"ai_state": "READY", "worker_count": 4, "is_tree_busy": True}, {"ai_state": "READY"}), ((0.0,), 100.0))
        eq(extract_sparkline_sample("ai", {"ai_state": "WAITING_USER_PROMPT", "subagent_count": 1}, {"ai_state": "WAITING_USER_PROMPT"}), ((50.0,), 100.0))
        eq(extract_sparkline_sample("ai", {"ai_state": "INPUT_REQUIRED"}, {"ai_state": "INPUT_REQUIRED"}), ((50.0,), 100.0))
        eq(extract_sparkline_sample("ai", {"ai_state": "WORKING", "subagent_count": 2}, {"ai_state": "WORKING"}), ((100.0,), 100.0))
        eq(extract_sparkline_sample("ai", {"ai_state": "READY", "subagent_count": 2}, {"subagent_count": 2}), ((100.0,), 100.0))
        self.assertIsNone(extract_sparkline_sample("ai", {"is_tree_busy": True, "worker_count": 3}, {"is_tree_busy": True, "worker_count": 3}))
        eq(extract_sparkline_sample("tree", {"is_tree_busy": False, "subagent_count": 3}, {"is_tree_busy": False}), ((0.0,), 100.0))
        eq(extract_sparkline_sample("tree", {"is_tree_busy": True, "worker_count": 2}, {"worker_count": 2}), ((100.0,), 100.0))
        eq(extract_sparkline_sample("tree", {"active_pids": [101, 102]}, {"active_pids": [101, 102]}), ((100.0,), 100.0))
        self.assertIsNone(extract_sparkline_sample("tree", {"subagent_count": 3}, {"subagent_count": 3}))
        self.assertIsNone(extract_sparkline_sample("unknown", {"cpu_percent": 10.0}, {"cpu_percent": 10.0}))
        self.assertIsNone(extract_sparkline_sample("ram", {"ram_percent": 50.0}, {}))


class TestAll11CanvasSparklinesAndLayout(unittest.TestCase):
    def test_11_canvas_widgets_aliases_and_partial_isolation(self) -> None:
        root = tk.Tk(); root.withdraw(); root.attributes("-alpha", 0.0); root.geometry("780x520+-2500+-2500")
        try:
            tv = TelemetryView(root); tv.apply_monitoring_visibility({k: True for k in MONITORING_KEYS}); root.update_idletasks(); root.update()
            self.assertEqual(len(tv.telemetry_sparklines), 13)
            for k in _KEYS:
                sp = getattr(tv, f"spark_{k}")
                self.assertIsInstance(sp, CanvasSparkline, k)
                self.assertIs(sp, tv.telemetry_sparklines[k], k)
                self.assertGreater(sp.winfo_width(), 0, k); self.assertGreater(sp.winfo_height(), 0, k)
            self.assertIs(tv.spark_input, tv.spark_inactivity)
            self.assertIs(tv.card_input, tv.card_inactivity)
            self.assertTrue(all(hasattr(tv, a) for a in ("lbl_ai_sub", "lbl_input_sub", "card_l1", "card_l2", "card_l3", "card_l4")))
            before = _buf_snap(tv)
            tv.update_telemetry({"ram_percent": 62.0})
            after = _buf_snap(tv)
            self.assertEqual(after["ram"], (0.0,) * 29 + (62.0,))
            for k in _KEYS:
                if k != "ram":
                    self.assertEqual(after[k], before[k], k)
            self.assertEqual(after["net2"], before["net2"])
        finally:
            root.destroy()

    def test_push_false_semantic_recolor_without_mutation(self) -> None:
        root = tk.Tk(); root.withdraw(); root.attributes("-alpha", 0.0); root.geometry("780x520+-2500+-2500")
        try:
            tv = TelemetryView(root); tv.apply_monitoring_visibility({k: True for k in MONITORING_KEYS}); root.update_idletasks(); root.update()
            tv.update_telemetry({"ram_percent": 40.0, "audio_inhibit_enabled": True, "audio_active": False})
            snap = _buf_snap(tv)
            self.assertEqual(tv.spark_ram.line_color, STATUS_EMERALD)
            self.assertEqual(tv.spark_audio.line_color, STATUS_EMERALD)
            tv.update_telemetry({"ram_percent": 95.0}, push_sparklines=False)
            self.assertEqual((tv.spark_ram.line_color, _buf_snap(tv)), (STATUS_CRIMSON, snap))
            tv.update_telemetry({"audio_inhibit_enabled": True, "audio_active": True}, push_sparklines=False)
            self.assertEqual((tv.spark_audio.line_color, _buf_snap(tv)), (STATUS_AMBER, snap))
            tv.update_telemetry({"ai_state": "WAITING_USER_PROMPT"}, push_sparklines=False)
            self.assertEqual((tv.spark_ai.line_color, _buf_snap(tv)), (ACCENT_PURPLE, snap))
        finally:
            root.destroy()

    def test_720x500_sparkline_mousewheel_and_layout(self) -> None:
        with ExitStack() as stack:
            _enter_patches(stack); app = _make_app(720, 500, audio=True); stack.callback(app.destroy)
            app.switch_tab("telemetry"); app.update_idletasks(); app.update(); tv = app.telemetry_view
            yv = tv.telemetry_canvas.yview
            self.assertEqual(yv()[0], 0.0); self.assertLess(yv()[1], 1.0)
            tv.spark_ram.event_generate("<MouseWheel>", delta=-120); app.update_idletasks()
            self.assertGreater(yv()[0], 0.0)
            tv.spark_uptime.event_generate("<MouseWheel>", delta=-120); app.update_idletasks()
            mid = yv()[0]
            self.assertGreater(mid, 0.0)
            tv.spark_uptime.event_generate("<MouseWheel>", delta=240); app.update_idletasks()
            self.assertEqual(yv()[0], 0.0)
            _assert_studio_geometry(self, tv)
            tv.set_compact_view(); app.update_idletasks(); app.update()
            _assert_compact_geometry(self, tv)


class TestAntiDoublePushBridgeCadence(unittest.TestCase):
    def test_startup_single_and_multi_push_cadence(self) -> None:
        with ExitStack() as stack:
            _enter_patches(stack); app = _make_app(780, 520, audio=True); stack.callback(app.destroy)
            app.switch_tab("telemetry"); tv = app.telemetry_view
            zeros = (0.0,) * 30
            for k in _KEYS:
                self.assertEqual(tuple(tv.telemetry_sparklines[k].buffer), zeros, k)
            for dk in _DUAL_KEYS:
                self.assertEqual((tuple(tv.telemetry_sparklines[dk].buffer2), tv.telemetry_sparklines[dk].is_dual), (zeros, False), dk)

            app._handle_telemetry_data_event(_FULL)
            exp1 = {
                "cpu": 18.5, "net": 8.0, "ai": 100.0, "audio": 100.0, "tree": 100.0,
                "inactivity": 50.0, "ram": 82.0, "disk": 94.0, "gpu": 65.0, "igpu": 42.0,
                "battery": 75.0, "mobo": 0.0, "uptime": 100.0,
            }
            for k, val in exp1.items():
                self.assertEqual(tuple(tv.telemetry_sparklines[k].buffer), (0.0,) * 29 + (val,), k)
            exp2 = {"net": 4.0, "cpu": 62.0, "disk": 41.0, "gpu": 70.0, "igpu": 57.0, "battery": 34.0, "mobo": 44.6}
            for dk, val2 in exp2.items():
                self.assertEqual(tuple(tv.telemetry_sparklines[dk].buffer2), (0.0,) * 29 + (val2,), dk)

            second = {**_FULL, "cpu_percent": 22.0, "ai_state": "WAITING_USER_PROMPT", "ram_percent": 85.0}
            app._handle_telemetry_data_event(second)
            self.assertEqual(tuple(tv.spark_cpu.buffer), (0.0,) * 28 + (18.5, 22.0))
            self.assertEqual(tuple(tv.spark_ai.buffer), (0.0,) * 28 + (100.0, 50.0))
            self.assertEqual(tuple(tv.spark_ram.buffer), (0.0,) * 28 + (82.0, 85.0))
            self.assertEqual(tuple(tv.spark_net.buffer2), (0.0,) * 28 + (4.0, 4.0))

            third = {**_FULL, "ai_state": "READY", "subagent_count": 0}
            app._handle_telemetry_data_event(third)
            self.assertEqual(tuple(tv.spark_ai.buffer), (0.0,) * 27 + (100.0, 50.0, 0.0))

    def test_non_push_events_and_actions_zero_spurious_pushes(self) -> None:
        with ExitStack() as stack:
            _enter_patches(stack); app = _make_app(780, 520, audio=True); stack.callback(app.destroy)
            app.switch_tab("telemetry"); tv = app.telemetry_view
            app._handle_telemetry_data_event(_FULL)
            snap = _buf_snap(tv)
            app._handle_tick_event({"state": "AI_EVALUATION", "remaining": 240, "idle_sec": 35})
            self.assertEqual(_buf_snap(tv), snap)
            app._handle_state_change_event({"state": "IDLE_MONITORING", "reason": "user_active"})
            self.assertEqual(_buf_snap(tv), snap)
            app._handle_mode_change_event({"mode": "DEMO_30S"})
            self.assertEqual(_buf_snap(tv), snap)
            app._handle_ai_state_change_event({"ai_state": "WAITING_USER_PROMPT", "subagent_count": 1})
            self.assertEqual(_buf_snap(tv), snap)
            apply_save_settings(app, SettingsConfig(audio_inhibit_enabled=True, execution_mode="Simulation", monitoring_features={k: True for k in MONITORING_KEYS}))
            self.assertEqual(_buf_snap(tv), snap)
            apply_mode_change(app, TargetMode.DEMO_30S)
            self.assertEqual(_buf_snap(tv), snap)
            app._on_cancel_clicked()
            self.assertEqual(_buf_snap(tv), snap)


if __name__ == "__main__":
    unittest.main()
