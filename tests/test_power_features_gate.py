# -*- coding: utf-8 -*-
"""
tests.test_power_features_gate: Comprehensive unit & integration tests for Power & Features
registry, persistence, active-config fallback, and hard-gating across core and GUI bridges.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from contextlib import ExitStack
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

os.environ.setdefault("ANTIGRAVITY_TEST_MODE", "1")

from core import dashboard_actions, monitor_power, shutdown, shutdown_dispatcher, system_tray
from core.config import SettingsConfig, load_settings_config, save_settings_config
from core.feature_registry import (
    DEFAULT_FEATURES_ENABLED,
    FEATURE_BY_KEY,
    FEATURE_KEYS,
    FEATURE_SPECS,
    gate_feature_action,
    get_active_feature_config,
    is_feature_enabled,
    normalize_features_enabled,
    set_active_feature_config,
)
from core.models import TargetMode
from gui import app_event_bridge, dashboard_action_bridge, timer_only_bridge


@pytest.fixture(autouse=True)
def _reset_active_feature_config():
    """Ensure module-level active feature config never leaks across tests."""
    set_active_feature_config(None)
    try:
        yield
    finally:
        set_active_feature_config(None)


def _cfg_with(**overrides: bool) -> SettingsConfig:
    cfg = SettingsConfig()
    cfg.features_enabled = {**DEFAULT_FEATURES_ENABLED, **overrides}
    return cfg


def _make_bridge_app(action_key: str = "timer_only", **feature_overrides: bool) -> SimpleNamespace:
    cfg = _cfg_with(**feature_overrides)
    cfg.dashboard_custom_button_action = action_key
    coord = SimpleNamespace(
        target_mode=TargetMode.SIMULATION,
        is_paused=False,
        remaining_countdown_seconds=600,
        set_paused=MagicMock(),
        reset_countdown=MagicMock(),
        snooze_countdown=MagicMock(return_value=900),
        force_shutdown_now=MagicMock(),
        update_config=MagicMock(),
        effective_user_inactivity_threshold=MagicMock(return_value=60),
    )
    dash = SimpleNamespace(set_custom_action=MagicMock(), update_health=MagicMock())
    terminal = SimpleNamespace(append_log=MagicMock())
    return SimpleNamespace(
        config=cfg,
        coordinator=coord,
        dashboard_view=dash,
        telemetry_view=SimpleNamespace(update_telemetry=MagicMock()),
        title_bar=SimpleNamespace(set_close_tooltip=MagicMock(), set_ai_visible=MagicMock(), set_ai_state=MagicMock()),
        mini_hud=None,
        settings_view=SimpleNamespace(sync_mode_buttons=MagicMock()),
        terminal=terminal,
        history_store=None,
        logger=MagicMock(),
        dry_run=True,
        total_countdown_seconds=900,
        _keep_awake_active=False,
        _last_telemetry_snapshot={},
        _last_saved_config_dict=None,
        _is_running=True,
        _rem=MagicMock(return_value=900),
        _coord_state_name=MagicMock(return_value="ACTIVE"),
        _merged_context=MagicMock(return_value={"remaining": 900}),
        _update_state_display=MagicMock(),
        _update_title_bar_ai=MagicMock(),
        update_countdown_display=MagicMock(),
        show_timer_only=MagicMock(),
        timer_only_win=None,
        winfo_exists=MagicMock(return_value=True),
    )


def test_feature_specs_defaults_and_normalize_backward_compatibility() -> None:
    expected_keys = (
        "shutdown", "sleep", "hibernate", "lock_screen",
        "toggle_monitor", "keep_awake", "timer_reset", "snooze", "timer_only",
    )
    assert len(FEATURE_SPECS) == 9
    assert FEATURE_KEYS == expected_keys
    assert set(FEATURE_BY_KEY.keys()) == set(expected_keys)
    assert DEFAULT_FEATURES_ENABLED["keep_awake"] is True
    for k in expected_keys:
        assert DEFAULT_FEATURES_ENABLED[k] is True

    assert normalize_features_enabled(None) == DEFAULT_FEATURES_ENABLED
    assert normalize_features_enabled({}) == DEFAULT_FEATURES_ENABLED
    partial = normalize_features_enabled({"shutdown": False, "keep_awake": False, "unknown_key": False})
    assert partial["shutdown"] is False
    assert partial["keep_awake"] is False
    assert partial["sleep"] is True
    assert "unknown_key" not in partial
    none_val = normalize_features_enabled({"sleep": None, "keep_awake": None})
    assert none_val["sleep"] is True
    assert none_val["keep_awake"] is True


def test_settings_config_persistence_roundtrip_with_tmp_path(tmp_path: Path) -> None:
    cfg = SettingsConfig.from_dict({"features_enabled": {"shutdown": False, "keep_awake": False}})
    assert cfg.features_enabled["shutdown"] is False
    assert cfg.features_enabled["keep_awake"] is False
    assert cfg.features_enabled["snooze"] is True

    cfg.features_enabled = {"timer_only": False}  # type: ignore[assignment]
    cfg.clamp()
    assert cfg.features_enabled["timer_only"] is False
    assert cfg.features_enabled["keep_awake"] is True
    assert cfg.to_dict()["features_enabled"]["timer_only"] is False

    settings_file = tmp_path / "smart_shutdown_settings.json"
    assert save_settings_config(cfg, settings_path=settings_file) is True
    loaded = load_settings_config(settings_path=settings_file)
    assert loaded.features_enabled["timer_only"] is False
    assert loaded.features_enabled["shutdown"] is True
    assert get_active_feature_config() is loaded


def test_is_feature_enabled_and_gate_feature_action_fallback() -> None:
    assert is_feature_enabled("keep_awake") is True
    assert is_feature_enabled("shutdown") is True

    active_cfg = _cfg_with(shutdown=False, keep_awake=True)
    set_active_feature_config(active_cfg)
    assert is_feature_enabled("shutdown") is False
    assert is_feature_enabled("keep_awake") is True
    assert gate_feature_action("shutdown", context="unit_test") is False
    assert gate_feature_action("keep_awake", context="unit_test") is True

    explicit_cfg = _cfg_with(shutdown=True, keep_awake=False)
    assert is_feature_enabled("shutdown", config=explicit_cfg) is True
    assert is_feature_enabled("keep_awake", config=explicit_cfg) is False
    assert gate_feature_action("shutdown", config=explicit_cfg) is True
    assert gate_feature_action("keep_awake", config=explicit_cfg) is False


@pytest.mark.parametrize("action,feature_key", [
    ("Shutdown", "shutdown"),
    ("Sleep", "sleep"),
    ("Hibernate", "hibernate"),
    ("Lock Screen", "lock_screen"),
])
def test_shutdown_dispatcher_and_shutdown_hard_gating(action: str, feature_key: str) -> None:
    disabled_cfg = _cfg_with(**{feature_key: False})
    with patch("core.shutdown_dispatcher._dispatch_power_action") as mock_dispatch:
        assert shutdown_dispatcher.execute_shutdown(dry_run=True, target_action=action, config=disabled_cfg) is False
        mock_dispatch.assert_not_called()

    enabled_cfg = _cfg_with(**{feature_key: True})
    assert shutdown_dispatcher.execute_shutdown(dry_run=True, target_action=action, config=enabled_cfg) is True

    with patch("core.shutdown.subprocess.run") as mock_run:
        assert shutdown.execute_system_shutdown(dry_run=True, config=_cfg_with(shutdown=False)) is False
        mock_run.assert_not_called()
        assert shutdown.execute_system_shutdown(dry_run=True, config=_cfg_with(shutdown=True)) is True


def test_monitor_power_and_keep_awake_preserve_testing_guards() -> None:
    with ExitStack() as stack:
        mock_ctypes = stack.enter_context(patch("core.monitor_power.ctypes"))
        stack.enter_context(patch("core.monitor_power.time.sleep"))
        stack.enter_context(patch.object(monitor_power, "MONITOR_DPMS_ENABLED", False))
        assert monitor_power.toggle_monitor_power_off(config=_cfg_with(toggle_monitor=True)) is False
        mock_ctypes.windll.user32.SendMessageW.assert_not_called()

    with ExitStack() as stack:
        mock_ctypes = stack.enter_context(patch("core.monitor_power.ctypes"))
        stack.enter_context(patch("core.monitor_power.time.sleep"))
        stack.enter_context(patch.object(monitor_power, "MONITOR_DPMS_ENABLED", True))
        assert monitor_power.toggle_monitor_power_off(config=_cfg_with(toggle_monitor=False)) is False
        mock_ctypes.windll.user32.SendMessageW.assert_not_called()
        assert monitor_power.toggle_monitor_power_off(config=_cfg_with(toggle_monitor=True)) is True
        mock_ctypes.windll.user32.SendMessageW.assert_called_once()

    with ExitStack() as stack:
        mock_ctypes = stack.enter_context(patch("core.dashboard_actions.ctypes"))
        stack.enter_context(patch("core.dashboard_actions.sys.platform", "win32"))
        stack.enter_context(patch("core.dashboard_actions._is_running_under_test", return_value=False))
        stack.enter_context(patch.object(dashboard_actions, "KEEP_AWAKE_ENABLED", False))
        assert dashboard_actions.set_keep_awake_execution_state(True, config=_cfg_with(keep_awake=True)) is False
        mock_ctypes.windll.kernel32.SetThreadExecutionState.assert_not_called()

    with ExitStack() as stack:
        mock_ctypes = stack.enter_context(patch("core.dashboard_actions.ctypes"))
        stack.enter_context(patch("core.dashboard_actions.sys.platform", "win32"))
        stack.enter_context(patch("core.dashboard_actions._is_running_under_test", return_value=False))
        stack.enter_context(patch.object(dashboard_actions, "KEEP_AWAKE_ENABLED", True))
        assert dashboard_actions.set_keep_awake_execution_state(True, config=_cfg_with(keep_awake=False)) is False
        mock_ctypes.windll.kernel32.SetThreadExecutionState.assert_not_called()
        assert dashboard_actions.set_keep_awake_execution_state(False, config=_cfg_with(keep_awake=False)) is True
        mock_ctypes.windll.kernel32.SetThreadExecutionState.assert_called_once_with(
            dashboard_actions.ES_CONTINUOUS
        )
        mock_ctypes.windll.kernel32.SetThreadExecutionState.reset_mock()
        assert dashboard_actions.set_keep_awake_execution_state(True, config=_cfg_with(keep_awake=True)) is True
        mock_ctypes.windll.kernel32.SetThreadExecutionState.assert_called_once()


def test_system_tray_gates_toggle_monitor_snooze_and_timer_only() -> None:
    app = SimpleNamespace(
        _is_running=True,
        config=_cfg_with(toggle_monitor=False, snooze=False, timer_only=False),
        toggle_timer_only_fullscreen=MagicMock(),
        toggle_timer_only_mini=MagicMock(),
        _on_snooze_clicked=MagicMock(),
        _on_toggle_monitor_clicked=MagicMock(),
    )
    entries = {e.item_id: e.callback for e in system_tray._build_tray_menu_entries(app)}
    entries[1007]()
    entries[1008]()
    entries[1004]()
    entries[1005]()
    app.toggle_timer_only_fullscreen.assert_not_called()
    app.toggle_timer_only_mini.assert_not_called()
    app._on_snooze_clicked.assert_not_called()
    app._on_toggle_monitor_clicked.assert_not_called()

    app.config = _cfg_with(toggle_monitor=True, snooze=True, timer_only=True)
    entries[1007]()
    entries[1008]()
    entries[1004]()
    entries[1005]()
    app.toggle_timer_only_fullscreen.assert_called_once()
    app.toggle_timer_only_mini.assert_called_once()
    app._on_snooze_clicked.assert_called_once_with(900)
    app._on_toggle_monitor_clicked.assert_called_once()


def test_dashboard_action_bridge_gates_all_actions() -> None:
    for key in ("toggle_monitor", "keep_awake", "timer_reset", "snooze", "timer_only", "sleep", "hibernate", "lock_screen"):
        app = _make_bridge_app(key, **{key: False})
        with ExitStack() as stack:
            stack.enter_context(patch.object(dashboard_actions, "KEEP_AWAKE_ENABLED", True))
            stack.enter_context(patch.object(monitor_power, "MONITOR_DPMS_ENABLED", True))
            m_dpms = stack.enter_context(patch("gui.dashboard_action_bridge.toggle_monitor_power_off"))
            m_wake = stack.enter_context(patch("gui.dashboard_action_bridge.set_keep_awake_execution_state"))
            m_exec = stack.enter_context(patch("gui.dashboard_action_bridge.execute_shutdown"))
            m_snooze = stack.enter_context(patch("gui.app_event_bridge.handle_snooze_action"))
            dashboard_action_bridge.execute_custom_dashboard_action(app)
            m_dpms.assert_not_called()
            m_wake.assert_not_called()
            m_exec.assert_not_called()
            m_snooze.assert_not_called()
            app.coordinator.reset_countdown.assert_not_called()
            app.show_timer_only.assert_not_called()
            app.terminal.append_log.assert_called()

    app_awake = _make_bridge_app("keep_awake", keep_awake=True)
    with (
        patch.object(dashboard_actions, "KEEP_AWAKE_ENABLED", True),
        patch("gui.dashboard_action_bridge.set_keep_awake_execution_state") as m_wake,
    ):
        dashboard_action_bridge.execute_custom_dashboard_action(app_awake)
        assert app_awake._keep_awake_active is True
        m_wake.assert_called_once_with(True)

    app_stale = _make_bridge_app("keep_awake", keep_awake=False)
    app_stale._keep_awake_active = True
    with (
        patch.object(dashboard_actions, "KEEP_AWAKE_ENABLED", True),
        patch("gui.dashboard_action_bridge.set_keep_awake_execution_state") as m_wake,
    ):
        dashboard_action_bridge.execute_custom_dashboard_action(app_stale)
        assert app_stale._keep_awake_active is False
        m_wake.assert_called_once_with(False)


def test_timer_only_bridge_and_app_event_bridge_gates() -> None:
    app_blocked = _make_bridge_app(timer_only=False, snooze=False, shutdown=False)
    app_blocked.config.target_action = "Shutdown"
    with patch("gui.timer_only_bridge.TimerOnlyWindow") as mock_win:
        timer_only_bridge.show_timer_only_window(app_blocked, mode="fullscreen")
        timer_only_bridge.toggle_timer_only_window(app_blocked, mode="mini")
        mock_win.assert_not_called()

    app_event_bridge.handle_snooze_action(app_blocked, 300)
    app_blocked.coordinator.snooze_countdown.assert_not_called()

    app_event_bridge.handle_force_shutdown_action(app_blocked)
    app_blocked.coordinator.force_shutdown_now.assert_not_called()

    new_cfg = _cfg_with(timer_only=True, snooze=True, shutdown=True)
    new_cfg.execution_mode = "Simulation"
    with (
        patch("gui.app_event_bridge.is_running_under_test", return_value=True),
        patch("gui.app_event_bridge.sync_monitoring_surfaces"),
        patch("gui.app_event_bridge.record_saved_settings_history"),
    ):
        app_event_bridge.apply_save_settings(app_blocked, new_cfg)
    assert get_active_feature_config() is new_cfg
    app_event_bridge.handle_snooze_action(app_blocked, 300)
    app_blocked.coordinator.snooze_countdown.assert_called_once_with(300)
    app_event_bridge.handle_force_shutdown_action(app_blocked)
    app_blocked.coordinator.force_shutdown_now.assert_called_once()
