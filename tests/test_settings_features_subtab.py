# -*- coding: utf-8 -*-
"""
tests.test_settings_features_subtab: Offscreen Tk UI & config-sync tests for the
Settings > Features sub-tab, toolbar, search filtering, dirty state, and deck/window parity.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import ExitStack
import os
import tkinter as tk
from unittest.mock import MagicMock, patch

import pytest

os.environ.setdefault("ANTIGRAVITY_TEST_MODE", "1")

from core.config import SettingsConfig
from core.feature_registry import (
    DEFAULT_FEATURES_ENABLED,
    FEATURE_KEYS,
    FEATURE_SPECS,
    set_active_feature_config,
)
from gui.components import settings_features_grid as feat_grid
from gui.components.settings_deck import SettingsDeck
from gui.components.settings_view import SettingsView
from gui.settings_window import SettingsWindow


@pytest.fixture(autouse=True)
def _reset_active_feature_config():
    """Ensure module-level active feature config never leaks across tests."""
    set_active_feature_config(None)
    try:
        yield
    finally:
        set_active_feature_config(None)


def _enter_settings_patches(stack: ExitStack) -> None:
    """Patch OS startup and disk persistence side-effects for hermetic SettingsView tests."""
    for target, val in (
        ("gui.components.settings_config_binder.is_startup_enabled", False),
        ("core.startup.is_startup_enabled", False),
        ("gui.components.settings_startup_grid.enable_startup", True),
        ("gui.components.settings_startup_grid.disable_startup", True),
        ("gui.components.settings_startup_grid.save_settings_config", True),
        ("gui.components.settings_startup_grid.is_running_under_test", True),
    ):
        stack.enter_context(patch(target, return_value=val))


def _make_offscreen_view(cfg: SettingsConfig | None = None, on_save=None) -> tuple[tk.Tk, SettingsView]:
    root = tk.Tk()
    root.attributes("-alpha", 0.0)
    root.geometry("780x520+-2500+-2500")
    view = SettingsView(root, config=cfg or SettingsConfig(), on_save=on_save)
    view.pack(fill="both", expand=True)
    root.update_idletasks()
    root.update()
    return root, view


def _find_buttons_by_text(widget: tk.Widget, text: str) -> list[tk.Button]:
    found: list[tk.Button] = []
    if isinstance(widget, tk.Button) and widget.cget("text") == text:
        found.append(widget)
    for child in widget.winfo_children():
        found.extend(_find_buttons_by_text(child, text))
    return found


def test_settings_view_subtabs_includes_features_and_renders_all_nine_cards() -> None:
    assert len(SettingsView.SUBTABS) == 8
    assert ("features", "🧩 Features") in SettingsView.SUBTABS
    assert SettingsView.SUBTABS[6] == ("features", "🧩 Features")

    with ExitStack() as stack:
        _enter_settings_patches(stack)
        root, view = _make_offscreen_view()
        try:
            view.set_subtab("features")
            root.update_idletasks()
            root.update()

            assert len(view._features_sections) == 4
            assert set(view._features_badges.keys()) == set(FEATURE_KEYS)
            assert view.lbl_features_counter.cget("text") == "[9 / 9 Features Enabled]"
            assert view._features_badges["keep_awake"].cget("text") == "[Enabled]"
            assert view._features_badges["shutdown"].cget("text") == "[Enabled]"
        finally:
            root.destroy()


def test_features_toolbar_bulk_actions_and_live_search_filtering() -> None:
    with ExitStack() as stack:
        _enter_settings_patches(stack)
        root, view = _make_offscreen_view()
        try:
            view.set_subtab("features")
            root.update_idletasks()

            btn_enable = _find_buttons_by_text(view.features_toolbar, "☑️ Enable All")
            btn_disable = _find_buttons_by_text(view.features_toolbar, "⬜ Disable All")
            btn_reset = _find_buttons_by_text(view.features_toolbar, "↺ Reset Defaults")
            assert len(btn_enable) == 1
            assert len(btn_disable) == 1
            assert len(btn_reset) == 1

            btn_enable[0].invoke()
            root.update_idletasks()
            assert view.lbl_features_counter.cget("text") == "[9 / 9 Features Enabled]"
            assert all(view.var_features[k].get() is True for k in FEATURE_KEYS)

            btn_disable[0].invoke()
            root.update_idletasks()
            assert view.lbl_features_counter.cget("text") == "[0 / 9 Features Enabled]"
            assert all(view.var_features[k].get() is False for k in FEATURE_KEYS)

            btn_reset[0].invoke()
            root.update_idletasks()
            assert view.lbl_features_counter.cget("text") == "[9 / 9 Features Enabled]"
            assert view.var_features["keep_awake"].get() is True

            view.search_var.set("dpms")
            root.update_idletasks()
            matched = feat_grid.refresh_features_visibility(view, "dpms")
            assert matched == 1
            visible_cards = [
                spec.key
                for _cid, _sec, _grid, _cnt, entries in view._features_sections
                for card, spec, _badge, _cb in entries
                if card.winfo_manager() == "grid"
            ]
            assert visible_cards == ["toggle_monitor"]

            view.clear_search()
            root.update_idletasks()
            assert feat_grid.refresh_features_visibility(view, "") == len(FEATURE_SPECS)
        finally:
            root.destroy()


def test_features_dirty_state_save_cancel_and_reset_defaults() -> None:
    saved_configs: list[SettingsConfig] = []
    with ExitStack() as stack:
        _enter_settings_patches(stack)
        root, view = _make_offscreen_view(on_save=saved_configs.append)
        try:
            view.set_subtab("features")
            root.update_idletasks()
            assert view.has_unsaved_changes() is False

            view.var_features["snooze"].set(False)
            assert view.has_unsaved_changes() is True

            view._on_cancel_clicked()
            assert view.var_features["snooze"].get() is True
            assert view.has_unsaved_changes() is False

            view.var_features["keep_awake"].set(False)
            view.var_features["shutdown"].set(False)
            assert view.has_unsaved_changes() is True
            view._on_save_clicked()
            assert len(saved_configs) == 1
            assert saved_configs[0].features_enabled["keep_awake"] is False
            assert saved_configs[0].features_enabled["shutdown"] is False
            assert view.has_unsaved_changes() is False

            view._on_reset_clicked()
            assert view.get_config().features_enabled == DEFAULT_FEATURES_ENABLED
            assert view.var_features["keep_awake"].get() is True
            assert view.has_unsaved_changes() is True
        finally:
            root.destroy()


def test_settings_deck_and_window_preserve_features_enabled() -> None:
    custom_cfg = SettingsConfig()
    custom_cfg.features_enabled = {
        **DEFAULT_FEATURES_ENABLED,
        "keep_awake": True,
        "hibernate": False,
    }
    with ExitStack() as stack:
        _enter_settings_patches(stack)
        root = tk.Tk()
        root.attributes("-alpha", 0.0)
        root.geometry("780x520+-2500+-2500")
        try:
            deck = SettingsDeck(root, config=custom_cfg)
            deck_cfg = deck.get_config()
            assert deck_cfg.features_enabled["keep_awake"] is True
            assert deck_cfg.features_enabled["hibernate"] is False
            assert deck_cfg.features_enabled["shutdown"] is True
        finally:
            root.destroy()

        win = SettingsWindow(config=custom_cfg, on_save=MagicMock())
        try:
            win.withdraw()
            win_cfg = win.get_config()
            assert win_cfg.features_enabled["keep_awake"] is True
            assert win_cfg.features_enabled["hibernate"] is False
            assert win_cfg.features_enabled["timer_only"] is True
        finally:
            win.destroy()
