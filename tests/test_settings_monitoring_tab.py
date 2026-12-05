# -*- coding: utf-8 -*-
"""
tests.test_settings_monitoring_tab: Comprehensive UI, geometry, search, bulk-control,
and persistence test batteries for the SettingsView Monitoring sub-tab.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import ExitStack
import json
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch

from core.config import SettingsConfig, load_settings_config, save_settings_config
from core.monitoring_registry import (
    DEFAULT_MONITORING_FEATURES,
    MONITORING_KEYS,
    OPTIONAL_MONITOR_KEYS,
    REQUIRED_MONITOR_KEYS,
)
from gui.components.modern_checkbox import ModernCheckbox
from gui.components.settings_deck import SettingsDeck
from gui.components.settings_view import SettingsView
from gui.settings_window import SettingsWindow
from gui.theme import BORDER_CARD, STATUS_AMBER


def _enter_settings_patches(stack: ExitStack) -> None:
    """Patch startup and persistence side-effects for hermetic SettingsView tests."""
    for target, val in (
        ("gui.components.settings_config_binder.is_startup_enabled", False),
        ("core.startup.is_startup_enabled", False),
        ("gui.components.settings_startup_grid.enable_startup", True),
        ("gui.components.settings_startup_grid.disable_startup", True),
        ("gui.components.settings_startup_grid.save_settings_config", True),
        ("gui.components.settings_startup_grid.is_running_under_test", True),
    ):
        stack.enter_context(patch(target, return_value=val))


def _make_offscreen_settings(width: int = 780, height: int = 520, cfg: SettingsConfig | None = None) -> tuple:
    """Create a withdrawn offscreen Tk root and packed SettingsView settled at width x height."""
    root = tk.Tk()
    root.attributes("-alpha", 0.0)
    root.geometry(f"{width}x{height}+-2500+-2500")
    view = SettingsView(root, config=cfg or SettingsConfig())
    view.pack(fill="both", expand=True)
    root.update_idletasks()
    root.update()
    return root, view


def _iter_descendants(widget: tk.Widget) -> list:
    """Return a flat list of all descendant widgets under widget."""
    out = []
    stack = list(widget.winfo_children())
    while stack:
        curr = stack.pop(0)
        out.append(curr)
        stack.extend(curr.winfo_children())
    return out


def _find_button(parent: tk.Widget, substring: str) -> tk.Button:
    """Locate a tk.Button descendant whose label contains substring."""
    for w in _iter_descendants(parent):
        if isinstance(w, tk.Button) and substring in w.cget("text"):
            return w
    raise AssertionError(f"Button containing {substring!r} not found")


def _mon_entries_map(view: SettingsView, group_id: str) -> dict:
    """Return {key: (card, spec, badge_lbl, cb)} for the given monitoring section."""
    for gid, _sec, _grid, _cnt, entries in view._monitoring_sections:
        if gid == group_id:
            return {spec.key: (card, spec, badge, cb) for card, spec, badge, cb in entries}
    raise AssertionError(f"Monitoring section {group_id!r} not found")


def _section_by_id(view: SettingsView, group_id: str) -> tuple:
    """Return the raw _monitoring_sections tuple for group_id."""
    for sec in view._monitoring_sections:
        if sec[0] == group_id:
            return sec
    raise AssertionError(f"Monitoring section {group_id!r} not found")


def _assert_toolbar_geometry(case: unittest.TestCase, root: tk.Tk, view: SettingsView, include_clear: bool = False) -> None:
    """Assert all 7 subtab buttons + search controls fit toolbar with zero overlap or clipping."""
    root.update_idletasks()
    root.update()
    tb = view.toolbar
    tb_x, tb_y = tb.winfo_rootx(), tb.winfo_rooty()
    tb_r, tb_b = tb_x + tb.winfo_width(), tb_y + tb.winfo_height()
    items = [view._subtab_buttons[tid] for tid, _ in SettingsView.SUBTABS] + [view.entry_search]
    if include_clear:
        case.assertEqual(view.btn_clear_search.winfo_manager(), "pack")
        items.append(view.btn_clear_search)
    boxes = []
    for w in items:
        wx, wy, ww, wh = w.winfo_rootx(), w.winfo_rooty(), w.winfo_width(), w.winfo_height()
        case.assertGreater(ww, 0)
        case.assertGreater(wh, 0)
        case.assertGreaterEqual(wx, tb_x)
        case.assertLessEqual(wx + ww, tb_r)
        case.assertGreaterEqual(wy, tb_y)
        case.assertLessEqual(wy + wh, tb_b)
        boxes.append((wx, wx + ww, str(w)))
    boxes.sort(key=lambda item: item[0])
    for idx in range(len(boxes) - 1):
        case.assertLessEqual(boxes[idx][1], boxes[idx + 1][0], f"Overlap: {boxes[idx]} vs {boxes[idx + 1]}")


class TestSettingsSubtabsAndToolbarGeometry(unittest.TestCase):
    """Batteries 1 & 2: SUBTABS order, Limits 5-slider invariant, and 780x520 / 720x500 toolbar."""

    def test_subtabs_exact_order_and_limits_only_five_sliders(self) -> None:
        expected = [
            ("startup", "🚀 Startup"),
            ("general", "⚙️ General"),
            ("application", "📱 Apps"),
            ("monitoring", "📡 Monitor"),
            ("limits", "🎯 Limits"),
            ("actions", "⚡ Actions"),
            ("features", "🧩 Features"),
            ("interface", "🎨 Interface"),
        ]
        self.assertEqual(SettingsView.SUBTABS, expected)
        self.assertEqual(SettingsView.SUBTABS[3][0], "monitoring")

        with ExitStack() as stack:
            _enter_settings_patches(stack)
            root, view = _make_offscreen_settings(780, 520)
            try:
                self.assertEqual(view.active_subtab, "startup")
                limits_cards = [c for c in view._cards if c[1] == "limits"]
                self.assertEqual(len(limits_cards), 5)
                view.set_subtab("limits")
                root.update_idletasks()
                for card, _subtab, kw in limits_cards:
                    desc = _iter_descendants(card)
                    self.assertTrue(any(isinstance(w, tk.Scale) for w in desc))
                    self.assertFalse(any(isinstance(w, ModernCheckbox) for w in desc))
                    self.assertNotIn("wasapi", kw.lower())
                    self.assertNotIn("audio", kw.lower())
                    texts = " ".join(w.cget("text").lower() for w in desc if isinstance(w, tk.Label))
                    self.assertNotIn("wasapi", texts)
                    self.assertNotIn("audio stream", texts)
                    self.assertEqual(card.winfo_manager(), "pack")
            finally:
                root.destroy()

    def test_toolbar_zero_overlap_and_clipping_at_780x520_and_720x500(self) -> None:
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            for width, height in ((780, 520), (720, 500)):
                with self.subTest(size=f"{width}x{height}"):
                    root, view = _make_offscreen_settings(width, height)
                    try:
                        _assert_toolbar_geometry(self, root, view, include_clear=False)
                        view.search_var.set("tray")
                        _assert_toolbar_geometry(self, root, view, include_clear=True)
                        view.search_var.set("")
                    finally:
                        root.destroy()


class TestMonitoringTabLayoutAndToggle(unittest.TestCase):
    """Battery 3: Required/Optional categorization, 2-col grid, locked inactivity & inhibitors."""

    def test_required_and_optional_sections_and_two_column_grid(self) -> None:
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            root, view = _make_offscreen_settings(780, 520)
            try:
                view.set_subtab("monitoring")
                root.update_idletasks()
                root.update()
                req_gid, req_sec, _rg, req_cnt, req_entries = _section_by_id(view, "required")
                opt_gid, opt_sec, _og, opt_cnt, opt_entries = _section_by_id(view, "optional")
                self.assertEqual((req_gid, opt_gid), ("required", "optional"))
                self.assertEqual(tuple(e[1].key for e in req_entries), REQUIRED_MONITOR_KEYS)
                self.assertEqual(tuple(e[1].key for e in opt_entries), OPTIONAL_MONITOR_KEYS)
                self.assertEqual(req_cnt.cget("text"), "(6/6)")
                self.assertEqual(opt_cnt.cget("text"), "(0/8)")

                req_hdr_lbl = [w for w in _iter_descendants(req_sec) if isinstance(w, tk.Label)][0]
                opt_hdr_lbl = [w for w in _iter_descendants(opt_sec) if isinstance(w, tk.Label)][0]
                self.assertEqual(req_hdr_lbl.cget("text"), "🔒 Required — Core Triggers & Safety Inhibitors")
                self.assertEqual(opt_hdr_lbl.cget("text"), "🧩 Optional — Observability & Hardware Telemetry")

                for idx, (card, _spec, _badge, _cb) in enumerate(opt_entries):
                    info = card.grid_info()
                    self.assertEqual(int(info["row"]), idx // 2)
                    self.assertEqual(int(info["column"]), idx % 2)
            finally:
                root.destroy()

    def test_inactivity_locked_and_safety_inhibitor_badge_toggles(self) -> None:
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            root, view = _make_offscreen_settings(780, 520)
            try:
                view.set_subtab("monitoring")
                root.update_idletasks()
                root.update()
                req = _mon_entries_map(view, "required")
                _icard, _ispec, ibadge, icb = req["inactivity"]
                self.assertEqual(ibadge.cget("text"), "[🔒 Core Trigger]")
                icb.event_generate("<Button-1>")
                root.update_idletasks()
                self.assertTrue(icb.get())
                self.assertTrue(view.var_monitoring["inactivity"].get())
                self.assertEqual(ibadge.cget("text"), "[🔒 Core Trigger]")

                for key in ("ai", "tree", "cpu", "net", "audio"):
                    card, _spec, badge, cb = req[key]
                    self.assertEqual(badge.cget("text"), "[⚠️ Safety Inhibitor]")
                    cb.event_generate("<Button-1>")
                    root.update_idletasks()
                    self.assertFalse(view.var_monitoring[key].get())
                    self.assertEqual(badge.cget("text"), "[⚠️ Inhibitor Off]")
                    self.assertEqual(card.cget("highlightbackground"), STATUS_AMBER)
                    cb.event_generate("<Button-1>")
                    root.update_idletasks()
                    self.assertTrue(view.var_monitoring[key].get())
                    self.assertEqual(badge.cget("text"), "[⚠️ Safety Inhibitor]")
                    self.assertEqual(card.cget("highlightbackground"), BORDER_CARD)
            finally:
                root.destroy()


class TestMonitoringBulkSearchAndSync(unittest.TestCase):
    """Battery 4: Bulk buttons, live search filtering, get_config() sync, and Reset Defaults."""

    def test_bulk_enable_disable_optional_and_recommended(self) -> None:
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            root, view = _make_offscreen_settings(780, 520)
            try:
                view.set_subtab("monitoring")
                root.update_idletasks()
                btn_dis = _find_button(view.monitoring_toolbar, "Disable Optional")
                btn_ena = _find_button(view.monitoring_toolbar, "Enable Optional")
                btn_rec = _find_button(view.monitoring_toolbar, "Recommended")

                btn_dis.invoke()
                self.assertTrue(all(not view.var_monitoring[k].get() for k in OPTIONAL_MONITOR_KEYS))
                self.assertTrue(all(view.var_monitoring[k].get() for k in REQUIRED_MONITOR_KEYS))
                self.assertEqual(view.lbl_monitoring_counter.cget("text"), "[6 / 14 Monitors Active]")

                req = _mon_entries_map(view, "required")
                req["ai"][3].event_generate("<Button-1>")
                root.update_idletasks()
                btn_ena.invoke()
                self.assertTrue(all(view.var_monitoring[k].get() for k in OPTIONAL_MONITOR_KEYS))
                self.assertFalse(view.var_monitoring["ai"].get())
                self.assertEqual(view.lbl_monitoring_counter.cget("text"), "[13 / 14 Monitors Active]")

                btn_rec.invoke()
                self.assertTrue(all(view.var_monitoring[k].get() for k in MONITORING_KEYS))
                self.assertEqual(view.lbl_monitoring_counter.cget("text"), "[14 / 14 Monitors Active]")
            finally:
                root.destroy()

    def test_live_search_queries_filter_monitoring_cards_and_sections(self) -> None:
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            root, view = _make_offscreen_settings(780, 520)
            try:
                req = _mon_entries_map(view, "required")
                opt = _mon_entries_map(view, "optional")
                req_sec = _section_by_id(view, "required")[1]
                opt_sec = _section_by_id(view, "optional")[1]

                cases = [
                    ("thermals", opt["thermals"][0], opt_sec, req_sec, opt["gpu"][0]),
                    ("wasapi", req["audio"][0], req_sec, opt_sec, req["cpu"][0]),
                    ("gpu", opt["gpu"][0], opt_sec, req_sec, opt["ram"][0]),
                    ("igpu", opt["igpu"][0], opt_sec, req_sec, opt["gpu"][0]),
                ]
                for query, hit_card, hit_sec, hidden_sec, miss_card in cases:
                    with self.subTest(query=query):
                        view.search_var.set(query)
                        root.update_idletasks()
                        self.assertEqual(hit_sec.winfo_manager(), "pack")
                        self.assertEqual(hit_card.winfo_manager(), "grid")
                        self.assertEqual(hidden_sec.winfo_manager(), "")
                        self.assertEqual(miss_card.winfo_manager(), "")
            finally:
                root.destroy()

    def test_get_config_sync_and_reset_defaults(self) -> None:
        with ExitStack() as stack:
            _enter_settings_patches(stack)
            root, view = _make_offscreen_settings(780, 520)
            try:
                view.var_monitoring["audio"].set(False)
                view.var_monitoring["gpu"].set(False)
                view.var_monitoring["inactivity"].set(False)
                cfg = view.get_config()
                self.assertFalse(cfg.monitoring_features["audio"])
                self.assertFalse(cfg.audio_inhibit_enabled)
                self.assertFalse(cfg.monitoring_features["gpu"])
                self.assertTrue(cfg.monitoring_features["inactivity"])

                view.var_monitoring["audio"].set(True)
                self.assertTrue(view.get_config().audio_inhibit_enabled)

                view.var_monitoring["audio"].set(False)
                view.var_monitoring["thermals"].set(False)
                view._on_reset_clicked()
                self.assertTrue(all(view.var_monitoring[k].get() for k in REQUIRED_MONITOR_KEYS))
                self.assertTrue(all(not view.var_monitoring[k].get() for k in OPTIONAL_MONITOR_KEYS))
                self.assertEqual(view.lbl_monitoring_counter.cget("text"), "[6 / 14 Monitors Active]")
            finally:
                root.destroy()


class TestAtomicPersistenceAndLegacyWrappers(unittest.TestCase):
    """Battery 5: Atomic JSON round-trip, legacy hydration, and SettingsWindow/Deck preservation."""

    def test_atomic_save_load_roundtrip_and_legacy_hydration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            cfg_path = tmp_path / "settings.json"
            custom = {**{k: True for k in MONITORING_KEYS}, "gpu": False, "thermals": False, "audio": False, "inactivity": False}
            cfg = SettingsConfig(audio_inhibit_enabled=False, monitoring_features=custom)
            self.assertTrue(save_settings_config(cfg, cfg_path))

            loaded = load_settings_config(cfg_path)
            self.assertTrue(loaded.monitoring_features["inactivity"])
            self.assertFalse(loaded.monitoring_features["gpu"])
            self.assertFalse(loaded.monitoring_features["thermals"])
            self.assertFalse(loaded.monitoring_features["audio"])
            self.assertFalse(loaded.audio_inhibit_enabled)
            self.assertTrue(loaded.monitoring_features["ram"])

            legacy_path = tmp_path / "legacy_settings.json"
            legacy_path.write_text(
                json.dumps({"user_inactivity_sec": 90, "master_shutdown_timer_min": 10}),
                encoding="utf-8-sig",
            )
            hydrated = load_settings_config(legacy_path)
            self.assertEqual(len(hydrated.monitoring_features), 14)
            self.assertEqual(hydrated.monitoring_features, DEFAULT_MONITORING_FEATURES)

    def test_settings_window_and_deck_preserve_monitoring_features(self) -> None:
        custom = {**DEFAULT_MONITORING_FEATURES, "ai": False, "gpu": False, "mobo": False, "thermals": False}
        cfg = SettingsConfig(monitoring_features=custom)
        sw = SettingsWindow(config=cfg)
        try:
            sw.withdraw()
            sw_cfg = sw.get_config()
            self.assertEqual(sw_cfg.monitoring_features, cfg.monitoring_features)
        finally:
            sw.destroy()

        root = tk.Tk()
        try:
            root.withdraw()
            deck = SettingsDeck(root, config=cfg)
            deck_cfg = deck.get_config()
            self.assertEqual(deck_cfg.monitoring_features, cfg.monitoring_features)
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
