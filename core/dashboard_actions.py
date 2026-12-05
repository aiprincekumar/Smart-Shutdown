# -*- coding: utf-8 -*-
"""
core.dashboard_actions: Pure-Python Dashboard Dynamic Button action registry & Win32 keep-awake helper.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import ctypes
import logging
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

from core.feature_registry import gate_feature_action, get_active_feature_config

logger = logging.getLogger("SmartShutdown")

ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002
KEEP_AWAKE_ENABLED: bool = True
_EXEC_STATE_EXECUTOR: Optional[ThreadPoolExecutor] = None

DEFAULT_DASHBOARD_ACTION = "timer_only"


@dataclass(frozen=True)
class DashboardActionSpec:
    """Immutable metadata describing a configurable Dashboard quick-action button."""

    key: str
    label: str
    button_text: str
    icon: str
    description: str
    tooltip: str
    style_token: str
    keywords: Tuple[str, ...] = ()


DASHBOARD_ACTION_SPECS: Tuple[DashboardActionSpec, ...] = (
    DashboardActionSpec(
        key="toggle_monitor",
        label="Toggle Monitor",
        button_text="🖥 Toggle Monitor",
        icon="🖥",
        description="Turn off connected displays immediately via DPMS.",
        tooltip="Turn off displays immediately",
        style_token="accent",
        keywords=("monitor", "dpms", "display", "screen", "off", "toggle"),
    ),
    DashboardActionSpec(
        key="timer_reset",
        label="Timer Reset",
        button_text="🔄 Timer Reset",
        icon="🔄",
        description="Reset the active inactivity and countdown timers to full duration.",
        tooltip="Reset active countdown and idle timers",
        style_token="neutral",
        keywords=("timer", "reset", "restart", "countdown", "refresh"),
    ),
    DashboardActionSpec(
        key="lock_screen",
        label="Lock Screen",
        button_text="🔒 Lock Screen",
        icon="🔒",
        description="Immediately lock the Windows workstation.",
        tooltip="Lock Windows session immediately",
        style_token="warning",
        keywords=("lock", "screen", "workstation", "security"),
    ),
    DashboardActionSpec(
        key="sleep",
        label="Sleep",
        button_text="💤 Sleep",
        icon="💤",
        description="Put the PC into low-power Sleep mode immediately.",
        tooltip="Put PC to Sleep now",
        style_token="warning",
        keywords=("sleep", "suspend", "standby", "power"),
    ),
    DashboardActionSpec(
        key="hibernate",
        label="Hibernate",
        icon="🧊",
        button_text="🧊 Hibernate",
        description="Save session state to disk and hibernate the PC.",
        tooltip="Hibernate PC now",
        style_token="danger",
        keywords=("hibernate", "disk", "power", "suspend"),
    ),
    DashboardActionSpec(
        key="keep_awake",
        label="Keep Awake",
        button_text="☕ Keep Awake",
        icon="☕",
        description="Toggle Windows Keep-Awake state to prevent display and system sleep.",
        tooltip="Toggle Keep Awake (prevent sleep & display off)",
        style_token="success",
        keywords=("awake", "caffeine", "insomnia", "prevent", "sleep", "display"),
    ),
    DashboardActionSpec(
        key="snooze",
        label="Snooze",
        button_text="⏰ Snooze",
        icon="⏰",
        description="Temporarily snooze automated shutdown enforcement.",
        tooltip="Snooze Smart Shutdown enforcement",
        style_token="info",
        keywords=("snooze", "delay", "defer", "postpone", "later"),
    ),
    DashboardActionSpec(
        key="timer_only",
        label="Timer Only",
        button_text="⏱ Timer Only",
        icon="⏱",
        description="Open the dedicated Timer Only window.",
        tooltip="Open dedicated Timer Only window",
        style_token="accent",
        keywords=("timer", "only", "countdown", "hud", "fullscreen", "window"),
    ),
)

DASHBOARD_ACTION_BY_KEY: Dict[str, DashboardActionSpec] = {
    spec.key: spec for spec in DASHBOARD_ACTION_SPECS
}


def normalize_dashboard_action(value: object) -> str:
    """Return a valid dashboard action key or DEFAULT_DASHBOARD_ACTION."""
    if not isinstance(value, str):
        return DEFAULT_DASHBOARD_ACTION
    cleaned = value.strip().lower()
    if cleaned in DASHBOARD_ACTION_BY_KEY:
        return cleaned
    return DEFAULT_DASHBOARD_ACTION


def get_dashboard_action_spec(key: str) -> DashboardActionSpec:
    """Return the DashboardActionSpec for a key, falling back to DEFAULT_DASHBOARD_ACTION."""
    normalized = normalize_dashboard_action(key)
    return DASHBOARD_ACTION_BY_KEY[normalized]


def _is_running_under_test() -> bool:
    """Return True when executing inside pytest/unittest or explicit test mode."""
    try:
        from core.app_closer import is_running_under_test
        if is_running_under_test():
            return True
    except Exception:
        pass
    return bool(
        os.environ.get("ANTIGRAVITY_TEST_MODE") == "1"
        or os.environ.get("PYTEST_CURRENT_TEST")
        or "pytest" in sys.modules
    )


def _invoke_thread_execution_state(flags: int) -> bool:
    """Invoke kernel32.SetThreadExecutionState safely, returning False on failure."""
    try:
        windll = getattr(ctypes, "windll", None)
        if windll is None:
            return False
        fn = windll.kernel32.SetThreadExecutionState
        try:
            fn.argtypes = [ctypes.c_uint32]
            fn.restype = ctypes.c_uint32
        except Exception:
            pass
        return bool(fn(flags))
    except Exception:
        return False


def _run_on_keep_awake_thread(flags: int) -> bool:
    """Run SetThreadExecutionState on a single dedicated worker thread so ES_CONTINUOUS can be cleared."""
    global _EXEC_STATE_EXECUTOR
    if _EXEC_STATE_EXECUTOR is None:
        _EXEC_STATE_EXECUTOR = ThreadPoolExecutor(max_workers=1, thread_name_prefix="SmartShutdownKeepAwake")
    return _EXEC_STATE_EXECUTOR.submit(_invoke_thread_execution_state, flags).result(timeout=2.0)


def set_keep_awake_execution_state(enabled: bool, config: Optional[Any] = None) -> bool:
    """
    Set or clear Windows thread execution state to keep system and display awake.
    Safe no-op returning False on non-Windows platforms or under automated tests.
    """
    if not KEEP_AWAKE_ENABLED:
        logger.info(
            "[KEEP_AWAKE] SetThreadExecutionState is temporarily disabled for testing (requested enabled=%s).",
            bool(enabled),
        )
        return False
    resolved_cfg = config if config is not None else get_active_feature_config()
    if bool(enabled) and resolved_cfg is not None:
        if not gate_feature_action(
            "keep_awake", config=resolved_cfg, logger=logger, context="SetThreadExecutionState"
        ):
            return False
    if sys.platform != "win32" or _is_running_under_test():
        return False
    flags = ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED if enabled else ES_CONTINUOUS
    return _run_on_keep_awake_thread(flags)
