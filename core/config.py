# -*- coding: utf-8 -*-
"""
core.config: Global constants facade, telemetry logger, and settings persistence.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import json, logging, os, sys
from contextlib import suppress
from dataclasses import asdict, dataclass, field, fields
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from core.app_targets import (
    APP_PROCESS_MAPPING, CRITICAL_OS_WHITELIST, DEFAULT_APP_CLOSING_TARGETS,
    TARGETED_USER_APPS, match_app_target as _match_app_target, should_close_process,
)
from core.dashboard_actions import DEFAULT_DASHBOARD_ACTION, normalize_dashboard_action
from core.feature_registry import (
    DEFAULT_FEATURES_ENABLED, normalize_features_enabled, set_active_feature_config,
)
from core.instance_lock import (
    PROCESSENTRY32, _is_smart_shutdown_pid, _read_lock_pid, _terminate_stale_instance,
    _wait_for_pid_exit, acquire_single_instance_lock, get_ancestor_process_ids,
    get_parent_process_id, release_single_instance_lock,
)
from core.models import DEFAULT_SIMULATION_SECONDS
from core.monitoring_registry import DEFAULT_MONITORING_FEATURES, normalize_monitoring_features
from core.paths import (
    APP_DIR, DATA_DIR, DEFAULT_BRAIN_DIR, DEFAULT_HISTORY_FILE, DEFAULT_LOG_DIR,
    DEFAULT_LOG_FILE, DEFAULT_SETTINGS_FILE, IS_COMPILED, LEGACY_ROOT_AUTO_LOCK_FILE,
    LEGACY_ROOT_HISTORY_FILE, LEGACY_ROOT_LEGACY_SETTINGS_FILE, LEGACY_ROOT_LOCK_FILE,
    LEGACY_ROOT_SETTINGS_FILE, LEGACY_SETTINGS_FILE, LOCAL_APP_DATA_DIR, LOCK_FILE,
    WORKSPACE_DIR, is_compiled_runtime,
)
from core.settings_store import (
    apply_startup_migration, load_settings_dict, save_json_dict_atomic, sync_startup_presentation,
)

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

DEFAULT_COUNTDOWN_SECONDS = 900
DEFAULT_IDLE_BUFFER_SECONDS = 60
DEFAULT_POLL_INTERVAL = 5
DEFAULT_WINDOW_HOURS = 2.0
STARTUP_LAUNCH_MODES = ("tray", "mini_hud", "window")
STARTUP_HUD_STYLES = ("compact", "circle_mini")


def setup_logger(log_file: Path = DEFAULT_LOG_FILE, debug: bool = False) -> logging.Logger:
    """Initializes and returns the standardized UTF-8 logger."""
    target, logger = Path(log_file), logging.getLogger("SmartShutdown")
    level = logging.DEBUG if debug else logging.INFO
    logger.setLevel(level)
    for h in list(logger.handlers):
        with suppress(Exception):
            h.close()
    logger.handlers.clear()
    try:
        from core.app_closer import is_running_under_test
        under_test = bool(is_running_under_test())
    except Exception:
        under_test = bool(os.environ.get("ANTIGRAVITY_TEST_MODE") == "1" or os.environ.get("PYTEST_CURRENT_TEST") or "pytest" in sys.modules)
    is_default = os.path.normcase(os.path.abspath(str(target))) == os.path.normcase(os.path.abspath(str(DEFAULT_LOG_FILE)))
    if is_default and under_test:
        handlers = [logging.NullHandler(), logging.StreamHandler(sys.stdout)]
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        handlers = [logging.FileHandler(str(target), encoding="utf-8"), logging.StreamHandler(sys.stdout)]
    fmt = logging.Formatter("[%(asctime)s] [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    for handler in handlers:
        handler.setLevel(level); handler.setFormatter(fmt); logger.addHandler(handler)
    return logger


def log_telemetry_event(logger: logging.Logger, event_name: str, payload: dict) -> None:
    """Logs structured JSON event payload per Dept 14 specification."""
    record = {"timestamp": datetime.now().isoformat(), "event": event_name, "service": "smart-shutdown", "payload": payload}
    logger.info(f"[TELEMETRY] {json.dumps(record, ensure_ascii=False)}")


@dataclass
class SettingsConfig:
    """Holds configuration parameters for Smart Shutdown."""
    user_inactivity_sec: int = 60
    ai_recheck_interval_min: int = 5
    master_shutdown_timer_min: int = 15
    simulation_timer_sec: int = DEFAULT_SIMULATION_SECONDS
    pre_shutdown_close_window_sec: int = 30
    waiting_mode: str = "Hybrid"
    waiting_hybrid_timeout_min: int = 10
    cpu_threshold_pct: float = 15.0
    network_threshold_kb: float = 50.0
    audio_inhibit_enabled: bool = True
    start_with_windows: bool = False
    startup_launch_mode: str = "tray"
    startup_hud_style: str = "circle_mini"
    silent_startup: bool = False
    start_minimized_to_tray: bool = True
    minimize_to_tray: bool = True
    mini_hud_on_startup: bool = False
    show_native_titlebar: bool = False
    target_action: str = "Shutdown"
    execution_mode: str = "Live"
    dashboard_custom_button_action: str = DEFAULT_DASHBOARD_ACTION
    timer_only_fullscreen_transparent: bool = False
    timer_only_mini_transparent: bool = True
    close_antigravity: bool = True
    app_closing_targets: Dict[str, bool] = field(default_factory=lambda: dict(DEFAULT_APP_CLOSING_TARGETS))
    monitoring_features: Dict[str, bool] = field(default_factory=lambda: dict(DEFAULT_MONITORING_FEATURES))
    features_enabled: Dict[str, bool] = field(default_factory=lambda: dict(DEFAULT_FEATURES_ENABLED))

    def _sync_startup_flags(self) -> None:
        sync_startup_presentation(self, STARTUP_LAUNCH_MODES, STARTUP_HUD_STYLES)

    def __post_init__(self) -> None:
        """Normalize custom action and derive startup launch mode from legacy flags."""
        self.dashboard_custom_button_action = normalize_dashboard_action(self.dashboard_custom_button_action)
        self.features_enabled = normalize_features_enabled(self.features_enabled)
        if self.startup_launch_mode == "tray" and not bool(self.start_minimized_to_tray):
            self.startup_launch_mode = "mini_hud" if bool(self.mini_hud_on_startup) else "window"
        self._sync_startup_flags()

    def _sync_monitoring_features(self) -> None:
        """Normalize monitoring_features across 14 keys and enforce DEC-01/DEC-03 invariants."""
        self.monitoring_features = normalize_monitoring_features(self.monitoring_features, enforce_locked=True)
        self.audio_inhibit_enabled = bool(self.audio_inhibit_enabled) and self.monitoring_features.get("audio") is not False

    def _sync_app_targets(self) -> None:
        """Validate app_closing_targets keys and keep AntiGravity flags synchronized."""
        if not isinstance(self.app_closing_targets, dict):
            self.app_closing_targets = dict(DEFAULT_APP_CLOSING_TARGETS)
        for k, v in DEFAULT_APP_CLOSING_TARGETS.items():
            self.app_closing_targets[k] = bool(self.app_closing_targets[k]) if k in self.app_closing_targets else v
        self.close_antigravity = bool(self.close_antigravity)
        if "AntiGravity" not in self.app_closing_targets:
            return
        if not self.close_antigravity:
            self.app_closing_targets["AntiGravity"] = False
        else:
            self.close_antigravity = bool(self.app_closing_targets["AntiGravity"])

    def clamp(self) -> None:
        """Clamp parameters within valid ranges."""
        self.user_inactivity_sec = max(10, min(7200, int(self.user_inactivity_sec)))
        self.ai_recheck_interval_min = max(1, min(30, int(self.ai_recheck_interval_min)))
        self.master_shutdown_timer_min = max(1, min(60, int(self.master_shutdown_timer_min)))
        self.simulation_timer_sec = max(10, min(3600, int(self.simulation_timer_sec)))
        self.pre_shutdown_close_window_sec = max(10, min(120, int(self.pre_shutdown_close_window_sec)))
        if self.waiting_mode not in ("Unlimited", "Timer", "Hybrid"):
            self.waiting_mode = "Hybrid"
        self.waiting_hybrid_timeout_min = max(1, min(60, int(self.waiting_hybrid_timeout_min)))
        self.cpu_threshold_pct = max(1.0, min(100.0, float(self.cpu_threshold_pct)))
        self.network_threshold_kb = max(0.0, min(10000.0, float(self.network_threshold_kb)))
        if self.target_action not in ("Shutdown", "Hibernate", "Sleep", "Lock Screen"):
            self.target_action = "Shutdown"
        if self.execution_mode not in ("Live", "Demo (30s)", "Demo (10s)", "Simulation"):
            self.execution_mode = "Live"
        self.dashboard_custom_button_action = normalize_dashboard_action(self.dashboard_custom_button_action)
        self.timer_only_fullscreen_transparent = bool(self.timer_only_fullscreen_transparent)
        self.timer_only_mini_transparent = bool(self.timer_only_mini_transparent)
        self._sync_startup_flags()
        self._sync_app_targets()
        self._sync_monitoring_features()
        self.features_enabled = normalize_features_enabled(self.features_enabled)

    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SettingsConfig":
        """Instantiate configuration from dictionary with clamped values."""
        d, defaults = data or {}, cls()
        close_ag, raw_targets = d.get("close_antigravity"), d.get("app_closing_targets")
        targets = dict(DEFAULT_APP_CLOSING_TARGETS)
        if isinstance(raw_targets, dict):
            targets.update({k: bool(v) for k, v in raw_targets.items()})
        close_antigravity = bool(close_ag) if close_ag is not None else bool(targets.get("AntiGravity", True))
        targets["AntiGravity"] = close_antigravity
        kwargs: Dict[str, Any] = {
            "close_antigravity": close_antigravity,
            "app_closing_targets": targets,
            "monitoring_features": normalize_monitoring_features(d.get("monitoring_features"), enforce_locked=True),
            "features_enabled": normalize_features_enabled(d.get("features_enabled")),
        }
        apply_startup_migration(d, kwargs, STARTUP_LAUNCH_MODES)
        for f in fields(cls):
            k = f.name
            if k not in kwargs and k in d:
                kwargs[k] = type(getattr(defaults, k))(d[k])
        cfg = cls(**kwargs)
        cfg.clamp()
        return cfg


def load_settings_config(settings_path: Optional[Path] = None) -> SettingsConfig:
    """Load SettingsConfig from atomic UTF-8 BOM store with backup and legacy fallback."""
    path = Path(settings_path) if settings_path is not None else DEFAULT_SETTINGS_FILE
    log = logging.getLogger("SmartShutdown")
    data = load_settings_dict(path, legacy=LEGACY_SETTINGS_FILE, allow_legacy=(settings_path is None), logger=log)
    if data is not None:
        cfg = SettingsConfig.from_dict(data)
        set_active_feature_config(cfg)
        return cfg
    cfg = SettingsConfig()
    cfg.clamp()
    set_active_feature_config(cfg)
    return cfg


def save_settings_config(config: SettingsConfig, settings_path: Optional[Path] = None) -> bool:
    """Persist clamped SettingsConfig atomically with UTF-8 BOM and .bak rotation."""
    path = Path(settings_path) if settings_path is not None else DEFAULT_SETTINGS_FILE
    config.clamp()
    set_active_feature_config(config)
    return save_json_dict_atomic(path, config.to_dict(), logger=logging.getLogger("SmartShutdown"))
