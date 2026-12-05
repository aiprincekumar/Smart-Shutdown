# -*- coding: utf-8 -*-
"""
tests.test_telemetry_view_11_cards: Phase 3 unit, offscreen Tk layout/scroll,
and bridge-sync tests for Tab 2 TelemetryView's 11 cards.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import ast, sys, tkinter as tk, unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from core.config import SettingsConfig
from core.monitoring_registry import MONITORING_KEYS
from core.models import TargetMode
from gui.app_event_bridge import apply_mode_change, apply_save_settings
import gui.components as gui_components
from gui.components.slim_scrollbar import SlimCanvasScrollbar, SlimScrollableFrame
from gui.components.telemetry_specs import (
    TELEMETRY_CARD_FORMATTERS as _FMTS, TELEMETRY_CARD_SPECS, format_telemetry_ai,
    format_telemetry_audio, format_telemetry_cpu, format_telemetry_inactivity,
    format_telemetry_net, format_telemetry_tree, merge_telemetry_snapshot,
)
from gui.components.telemetry_view import TelemetryView
from gui.theme import ACCENT_CYAN, ACCENT_PURPLE, STATUS_AMBER as _A, STATUS_CRIMSON as _C, STATUS_EMERALD as _E, STATUS_SLATE as _S
from gui.unified_app import UnifiedSentinelApp

ROOT_DIR = Path(__file__).resolve().parent.parent
_CTRL = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith)
_KEYS = ("cpu", "net", "ai", "audio", "tree", "inactivity", "ram", "disk", "gpu", "igpu", "battery", "mobo", "uptime")
_FULL = {
    "state": "AI_EVALUATION", "target_mode": "SIMULATION", "cpu_percent": 18.5, "cpu_threshold": 15.0,
    "cpu_temp_c": 62.0, "net_rx_kbps": 8.0, "net_tx_kbps": 4.0, "net_total_kb": 12.0, "net_threshold": 50.0,
    "subagent_count": 2, "active_sessions_count": 1, "ai_state": "WORKING",
    "audio_inhibit_enabled": True, "audio_active": True, "is_tree_busy": True, "worker_count": 2, "memory_mb": 512,
    "idle_sec": 30, "inactivity_threshold_sec": 60, "ram_percent": 82.0, "ram_used_gb": 13.1, "ram_total_gb": 16.0,
    "disk_percent": 94.0, "disk_used_gb": 470.0, "disk_total_gb": 500.0, "disk_temp_c": 41.0,
    "gpu_percent": 65.0, "gpu_temp_c": 70.0, "igpu_percent": 18.0, "igpu_temp_c": 54.0,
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
    """Assert every function/method in AST stays <= 50 lines and depth <= 4."""
    for n in ast.walk(tree):
        if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        case.assertLessEqual((n.end_lineno or n.lineno) - n.lineno + 1, 50, f"{rel}:{n.name}")
        case.assertLessEqual(_ast_depth(n), 4, f"{rel}:{n.name}")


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


def _make_app(w: int = 780, h: int = 520, audio: bool = False) -> UnifiedSentinelApp:
    """Instantiate offscreen UnifiedSentinelApp with settled geometry."""
    app = UnifiedSentinelApp(
        config=SettingsConfig(audio_inhibit_enabled=audio, execution_mode="Simulation", monitoring_features={k: True for k in MONITORING_KEYS}),
        dry_run=True, auto_start=False,
    )
    app.withdraw(); app.attributes("-alpha", 0.0); app.geometry(f"{w}x{h}+-2500+-2500")
    app.update_idletasks(); app.update()
    return app


def _pill(tv: TelemetryView, key: str) -> str:
    return tv.telemetry_cards[key][2].cget("text").strip()


def _metric(tv: TelemetryView, key: str) -> str:
    return tv.telemetry_cards[key][1].cget("text")


def _assert_studio_grid(case: unittest.TestCase, tv: TelemetryView) -> None:
    """Assert 13 Studio cards (6 rows + odd-tail span-2) have zero overflow and overlap."""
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


def _assert_11_parity(case: unittest.TestCase, tv: TelemetryView, dv) -> None:
    """Verify all 13 TelemetryView cards and 12 DashboardView chips update in lockstep."""
    rows = (
        ("cpu", "Current: 18.5% | Peak: 18.5% | Limit: 15.0%", "HIGH", "18.5% [Spike]"),
        ("net", "↓ 8.0 KB/s  ↑ 4.0 KB/s", "IDLE", "12.0 KB/s [Idle]"),
        ("ai", "Active AI Work (2 Active)", "WORKING", None), ("audio", "[ 🔊 Playing ]", "PLAYING", None),
        ("tree", "Busy (2 workers / 512 MB)", "BUSY", None), ("inactivity", "30.0s / 60s", "AUDIO", "30s [Threshold: 60s]"),
        ("ram", "13.1/16.0 GB (82%)", "WARN", None), ("disk", "470/500 GB (94%)", "CRIT", None),
        ("gpu", "65% · 70°C", "OK", None), ("igpu", "18% · 54°C", "OK", None), ("battery", "75% (Charging)", "OK", None),
        ("mobo", "Board Temp: 44.6°C", "LIVE", False), ("uptime", "1h 02m", "LIVE", None),
    )
    for k, m, p, dv_m in rows:
        case.assertEqual((_metric(tv, k), _pill(tv, k)), (m, p), k)
        if dv_m is not False:
            case.assertEqual(getattr(dv, f"chip_{k}").cget("text"), dv_m or m, k)
    for k, tp in (("cpu", "🌡 62°C"), ("disk", "🌡 41°C"), ("gpu", "🌡 70°C"), ("igpu", "🌡 54°C"), ("battery", "🌡 34°C"), ("mobo", "🌡 45°C")):
        case.assertEqual(getattr(tv, f"temp_pill_{k}").cget("text").strip(), tp, k)
    case.assertEqual(tv.lbl_ai_sub.cget("text"), "Active Sessions: 1 | Subagents")


def _verify_lazy_deck(case: unittest.TestCase) -> None:
    """Assert PEP 562 lazy isolation of gui.components.telemetry_cards before/on access."""
    mod = "gui.components.telemetry_cards"
    case.assertNotIn(mod, sys.modules)
    case.assertIn("TelemetryCardsDeck", gui_components._LAZY_EXPORTS)
    case.assertEqual(getattr(gui_components, "TelemetryCardsDeck").__name__, "TelemetryCardsDeck")
    case.assertIn(mod, sys.modules)
    sys.modules.pop(mod, None); gui_components.__dict__.pop("TelemetryCardsDeck", None)


class TestTelemetrySpecsAndRule28(unittest.TestCase):
    """Rule 28 BOM/AST checks, canonical ordering, and all 12 pure formatters."""

    def test_rule28_bom_ast_and_zero_tkinter(self) -> None:
        budgets = (
            ("core/thermal_sensors.py", 175, 12288), ("gui/components/telemetry_thermal_specs.py", 180, 12288),
            ("gui/components/sparklines.py", 200, 12288), ("gui/components/telemetry_sparklines.py", 160, 8192),
            ("gui/components/telemetry_specs.py", 220, 12288), ("gui/components/telemetry_view.py", 280, 14336),
            ("gui/unified_app.py", 350, 24576), ("gui/app_event_handlers.py", 150, 8192),
        )
        for rel, max_l, max_b in budgets:
            raw = (ROOT_DIR / rel).read_bytes()
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"), rel); self.assertLess(len(raw), max_b, rel)
            src = raw.decode("utf-8-sig"); self.assertLess(len(src.splitlines()), max_l, rel)
            tree = ast.parse(src); _check_ast(self, rel, tree)
            if rel.endswith(("telemetry_specs.py", "telemetry_sparklines.py", "telemetry_thermal_specs.py")):
                _check_no_tk(self, rel, tree)

    def test_specs_cpu_net_ai_and_merge(self) -> None:
        eq = self.assertEqual
        eq(len(TELEMETRY_CARD_SPECS), 13); eq(tuple(s.key for s in TELEMETRY_CARD_SPECS), _KEYS)
        c0, p0 = format_telemetry_cpu({"cpu_percent": 5.2, "cpu_threshold": 15.0}, peak=0.0)
        c1, p1 = format_telemetry_cpu({"cpu_percent": 25.0, "cpu_threshold": 15.0}, peak=p0)
        c2, p2 = format_telemetry_cpu({"cpu_percent": 4.0, "cpu_threshold": 15.0}, peak=p1)
        eq((c0.pill_text, c0.pill_color, p0, c1.pill_text, c1.pill_color, p1), ("SAFE", _E, 5.2, "HIGH", _A, 25.0))
        eq((c2.pill_text, p2, c2.metric_text), ("SAFE", 25.0, "Current: 4.0% | Peak: 25.0% | Limit: 15.0%"))
        n0 = format_telemetry_net({"net_rx_kbps": 1.5, "net_tx_kbps": 2.5, "net_total_kb": 4.0, "net_threshold": 50.0})
        n1 = format_telemetry_net({"net_rx_kbps": 40.0, "net_tx_kbps": 25.0, "net_total_kb": 65.0, "net_threshold": 50.0})
        eq((n0.metric_text, n0.pill_text, n0.pill_color, n1.pill_text, n1.pill_color), ("↓ 1.5 KB/s  ↑ 2.5 KB/s", "IDLE", _S, "ACTIVE", ACCENT_CYAN))
        a0 = format_telemetry_ai({"ai_state": "READY", "worker_count": 4, "is_tree_busy": True})
        a1 = format_telemetry_ai({"ai_state": "WORKING", "subagent_count": 2, "active_sessions_count": 1})
        a2 = format_telemetry_ai({"ai_state": "WAITING_USER_PROMPT", "subagent_count": 1})
        eq((a0.pill_text, a0.pill_color, a1.pill_text, a1.metric_text, a1.sub_text, a2.pill_text, a2.pill_color),
           ("READY", _E, "WORKING", "Active AI Work (2 Active)", "Active Sessions: 1 | Subagents", "WAITING", ACCENT_PURPLE))
        eq(merge_telemetry_snapshot({}, {"active_sessions_count": 3})["active_count"], 3)

    def test_audio_tree_and_inactivity_formatters(self) -> None:
        aud = lambda en, act: {"audio_inhibit_enabled": en, "audio_active": act}
        for p, exp in (
            (aud(False, True), ("[ Disabled ]", "DISABLED", _S, False)),
            (aud(True, True), ("[ 🔊 Playing ]", "PLAYING", _A, True)),
            (aud(True, False), ("[ 🔇 Silent ]", "SILENT", _E, False)),
        ):
            r = format_telemetry_audio(p)
            self.assertEqual((r.metric_text, r.pill_text, r.pill_color, r.indicator_val), exp)
        for p, exp in (
            ({"subagent_count": 4, "workers": 4, "ai_state": "WORKING"}, ("Idle", "IDLE", _E)),
            ({"is_tree_busy": True, "worker_count": 2, "memory_mb": 512}, ("Busy (2 workers / 512 MB)", "BUSY", _A)),
            ({"is_tree_busy": True, "worker_count": 12, "memory_mb": 2048}, ("Busy (12W / 2048 MB)", "BUSY", _A)),
        ):
            r = format_telemetry_tree(p)
            self.assertEqual((r.metric_text, r.pill_text, r.pill_color), exp)
        in_p = lambda s, **kw: {"state": "IDLE_MONITORING", "inactivity_threshold_sec": 60, "idle_sec": s, **kw}
        for p, exp in (
            (in_p(0.0, has_user_input=False), ("IDLE", _S, "0.0s / 60s")), (in_p(2.0, has_user_input=True), ("ACTIVE", _E, "2.0s / 60s")),
            (in_p(10.0, audio_active=False), ("AWAY", _E, "10.0s / 60s")), (in_p(10.0, audio_inhibit_enabled=True, audio_active=True), ("AUDIO", _A, "10.0s / 60s")),
        ):
            r = format_telemetry_inactivity(p)
            self.assertEqual((r.pill_text, r.pill_color, r.metric_text), exp)

    def test_system_card_formatters_and_fallbacks(self) -> None:
        ram = lambda p, u=0.0, t=0.0: {"ram_percent": p, "ram_used_gb": u, "ram_total_gb": t}
        dsk = lambda p, u=0.0, t=0.0: {"disk_percent": p, "disk_used_gb": u, "disk_total_gb": t}
        gpu = lambda p=None, t=None: {"gpu_percent": p, "gpu_temp_c": t}
        igpu = lambda p=None, t=None: {"igpu_percent": p, "igpu_temp_c": t}
        bat = lambda p=None, pl=None: {"battery_percent": p, "battery_plugged": pl}
        cases = (
            ("ram", ram(None), "0.0/0.0 GB (0%)", "N/A", _S), ("ram", ram(80.0, 12.8, 16.0), "12.8/16.0 GB (80%)", "WARN", _A),
            ("ram", ram(92.0, 14.7, 16.0), "14.7/16.0 GB (92%)", "CRIT", _C), ("disk", dsk(None), "0/0 GB (0%)", "N/A", _S),
            ("disk", dsk(50.0, 250.0, 500.0), "250/500 GB (50%)", "OK", _E), ("disk", dsk(95.0, 475.0, 500.0), "475/500 GB (95%)", "CRIT", _C),
            ("gpu", gpu(), "Unavailable", "N/A", _S), ("gpu", gpu(p=75.0), "75%", "WARN", _A), ("gpu", gpu(t=88.0), "88°C", "N/A", _S),
            ("igpu", igpu(), "Unavailable", "N/A", _S), ("igpu", igpu(p=18.0), "18%", "OK", _E), ("igpu", igpu(18.0, 54.0), "18% · 54°C", "OK", _E),
            ("battery", bat(), "AC (No Battery)", "AC", _S), ("battery", bat(65.0, True), "65% (Charging)", "OK", _E),
            ("battery", bat(10.0, False), "10% (Battery)", "LOW", _C),
            ("mobo", {"mobo_temp_c": None}, "Board Temp: Unavailable", "N/A", _S),
            ("mobo", {"mobo_temp_c": 44.6}, "Board Temp: 44.6°C", "LIVE", _E),
            ("uptime", {"uptime_sec": 0}, "0m 00s", "INIT", _S),
            ("uptime", {"uptime_sec": 125}, "2m 05s", "LIVE", _E), ("uptime", {"uptime_sec": 90061}, "1d 01h 01m", "LIVE", _E),
        )
        for k, p, m, pill, col in cases:
            r = _FMTS[k](p)
            self.assertEqual((r.metric_text, r.pill_text, r.pill_color), (m, pill, col), k)
        for k, p, tp, tc in (
            ("gpu", gpu(t=88.0), "🌡 88°C", _C),
            ("igpu", igpu(p=18.0), "🌡 --°C", _S),
            ("igpu", igpu(18.0, 54.0), "🌡 54°C", _E),
            ("mobo", {"mobo_temp_c": None}, "🌡 --°C", _S),
            ("mobo", {"mobo_temp_c": 44.6}, "🌡 45°C", _E),
        ):
            r = _FMTS[k](p)
            self.assertEqual((r.temp_pill_text, r.temp_pill_color), (tp, tc), k)


class TestTelemetryViewWidgetsAndScroll(unittest.TestCase):
    """Offscreen Tk widgets, aliases, sparkline guards, scrollbar, and Studio/Compact layout."""

    def test_cards_aliases_scroll_and_sparklines(self) -> None:
        root = tk.Tk(); root.withdraw(); root.attributes("-alpha", 0.0); root.geometry("780x520+-2500+-2500")
        try:
            tv, g = TelemetryView(root), getattr
            self.assertEqual(tuple(tv.telemetry_cards.keys()), _KEYS)
            self.assertIsInstance(tv.telemetry_viewport, SlimScrollableFrame)
            self.assertIsInstance(tv.telemetry_scrollbar, SlimCanvasScrollbar)
            self.assertTrue(4 <= int(tv.telemetry_scrollbar.cget("width")) <= 6)
            for a in ("card_input", "lbl_input_metrics", "pill_input", "lbl_input_sub"):
                self.assertIs(g(tv, a), g(tv, a.replace("input", "inactivity")))
            for i, k in enumerate(("input", "ai", "cpu", "net"), 1):
                self.assertEqual((g(tv, f"card_l{i}"), g(tv, f"lbl_l{i}_val"), g(tv, f"pill_l{i}")),
                                 (g(tv, f"card_{k}"), g(tv, f"lbl_{k}_metrics"), g(tv, f"pill_{k}")))
            tv.update_telemetry({"ram_percent": 50.0, "net_total_kb": 99.0})
            self.assertTrue(all(v == 0.0 for v in tv.spark_cpu.buffer) and not tv.spark_net.is_dual)
            tv.update_telemetry({"cpu_percent": 42.0}); snap = list(tv.spark_cpu.buffer)
            tv.update_telemetry({"ram_percent": 55.0, "net_total_kb": 120.0})
            self.assertEqual((snap[-1], list(tv.spark_cpu.buffer), tv.spark_net.is_dual), (42.0, snap, False))
            tv.update_telemetry({"net_rx_kbps": 18.0, "net_tx_kbps": 6.0})
            self.assertEqual((tv.spark_net.is_dual, tv.spark_net.buffer[-1], tv.spark_net.buffer2[-1], list(tv.spark_cpu.buffer)), (True, 18.0, 6.0, snap))
        finally:
            root.destroy()

    def test_720x500_scroll_and_view_toggle(self) -> None:
        with ExitStack() as stack:
            _enter_patches(stack); app = _make_app(720, 500, audio=True); stack.callback(app.destroy)
            app.switch_tab("telemetry"); app.update_idletasks(); app.update(); tv = app.telemetry_view
            yv = tv.telemetry_canvas.yview
            self.assertTrue(tv.telemetry_scrollbar.find_withtag("thumb"))
            self.assertEqual(yv()[0], 0.0); self.assertLess(yv()[1], 1.0)
            tv.lbl_ram_metrics.event_generate("<MouseWheel>", delta=-120); app.update_idletasks()
            self.assertGreater(yv()[0], 0.0)
            tv.lbl_ram_metrics.event_generate("<MouseWheel>", delta=120); app.update_idletasks()
            self.assertEqual(yv()[0], 0.0); _assert_studio_grid(self, tv)
            tv.set_compact_view(); app.update_idletasks(); app.update()
            self.assertFalse(tv.is_studio_view); cw = tv.telemetry_canvas.winfo_width()
            for k in _KEYS:
                c = tv.telemetry_cards[k][0]
                self.assertEqual((c.winfo_manager(), c.winfo_width() > 0, c.winfo_height() > 0), ("pack", True, True))
                self.assertLessEqual(c.winfo_reqwidth(), cw)
            tv.set_studio_view(True); app.update_idletasks(); app.update()
            self.assertTrue(tv.is_studio_view); _assert_studio_grid(self, tv)


class TestTelemetryBridgeAndTabSync(unittest.TestCase):
    """Hermetic UnifiedSentinelApp sync, 11-card parity, sparklines, decoupling, and PEP 562."""

    def test_startup_parity_sparklines_and_fallbacks(self) -> None:
        with ExitStack() as stack:
            _enter_patches(stack); app = _make_app(780, 520, audio=False); stack.callback(app.destroy)
            app.switch_tab("telemetry"); tv, dv = app.telemetry_view, app.dashboard_view
            bufs = lambda: (list(tv.spark_cpu.buffer), list(tv.spark_net.buffer), list(tv.spark_net.buffer2))
            self.assertNotIn("gui.components.telemetry_cards", sys.modules)
            self.assertEqual((_metric(tv, "audio"), _pill(tv, "audio")), ("[ Disabled ]", "DISABLED"))
            app._handle_telemetry_data_event(_FULL); _assert_11_parity(self, tv, dv)
            snap = ([0.0] * 29 + [18.5], [0.0] * 29 + [8.0], [0.0] * 29 + [4.0])
            self.assertEqual(bufs(), snap)
            app._handle_tick_event({"state": "AI_EVALUATION", "remaining": 250, "idle_sec": 30})
            self.assertEqual(bufs(), snap)
            app._handle_telemetry_data_event({"gpu_percent": None, "gpu_temp_c": None, "igpu_percent": None, "igpu_temp_c": None, "battery_percent": None, "battery_plugged": None})
            self.assertEqual((_metric(tv, "gpu"), _pill(tv, "gpu"), dv.chip_gpu.cget("text")), ("Unavailable", "N/A", "Unavailable"))
            self.assertEqual((_metric(tv, "igpu"), _pill(tv, "igpu"), dv.chip_igpu.cget("text")), ("Unavailable", "N/A", "Unavailable"))
            self.assertEqual((_metric(tv, "battery"), _pill(tv, "battery"), dv.chip_battery.cget("text")), ("AC (No Battery)", "AC", "AC (No Battery)"))

    def test_decoupling_reset_settings_mode_and_lazy_deck(self) -> None:
        with ExitStack() as stack:
            _enter_patches(stack); app = _make_app(780, 520, audio=False); stack.callback(app.destroy)
            tv, ev = app.telemetry_view, app._handle_telemetry_data_event
            app._handle_ai_state_change_event({"ai_state": "WAITING_USER_PROMPT", "subagent_count": 1})
            self.assertEqual((_pill(tv, "ai"), _pill(tv, "tree")), ("WAITING", "IDLE"))
            ev({"is_tree_busy": True, "worker_count": 2, "memory_mb": 256}); self.assertEqual(_pill(tv, "tree"), "BUSY")
            app._handle_state_change_event({"state": "IDLE_MONITORING", "reason": "user_active"})
            self.assertEqual((tv._last_telemetry["is_tree_busy"], _pill(tv, "tree")), (False, "IDLE"))
            ev({"is_tree_busy": True, "worker_count": 3, "memory_mb": 256}); app._on_cancel_clicked()
            self.assertEqual((tv._last_telemetry["is_tree_busy"], _pill(tv, "tree")), (False, "IDLE"))
            app._last_telemetry_snapshot["audio_active"] = True
            apply_save_settings(app, SettingsConfig(audio_inhibit_enabled=True, execution_mode="Simulation", monitoring_features={k: True for k in MONITORING_KEYS}))
            self.assertEqual(_pill(tv, "audio"), "PLAYING")
            apply_save_settings(app, SettingsConfig(audio_inhibit_enabled=False, execution_mode="Simulation", monitoring_features={k: True for k in MONITORING_KEYS}))
            self.assertEqual(_pill(tv, "audio"), "DISABLED")
            ev({"is_tree_busy": True, "worker_count": 3, "memory_mb": 512}); apply_mode_change(app, TargetMode.DEMO_30S)
            self.assertEqual((_pill(tv, "tree"), _pill(tv, "audio")), ("IDLE", "DISABLED"))
            _verify_lazy_deck(self)


if __name__ == "__main__":
    unittest.main()
