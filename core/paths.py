# -*- coding: utf-8 -*-
"""
core.paths: Runtime path resolution and legacy root path constants for Smart Shutdown.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import os
import sys
from pathlib import Path


def is_compiled_runtime() -> bool:
    """Return True when running from a frozen or Nuitka-compiled executable."""
    return bool(getattr(sys, "frozen", False) or "__compiled__" in globals())


IS_COMPILED: bool = is_compiled_runtime()
WORKSPACE_DIR: Path = Path(__file__).resolve().parent.parent
APP_DIR: Path = Path(sys.executable).resolve().parent if IS_COMPILED else WORKSPACE_DIR
LOCAL_APP_DATA_DIR: Path = (
    Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")) / "Smart Shutdown"
)
DATA_DIR: Path = LOCAL_APP_DATA_DIR if IS_COMPILED else (WORKSPACE_DIR / "data")
DEFAULT_BRAIN_DIR: Path = Path.home() / ".gemini" / "antigravity" / "brain"
DEFAULT_LOG_DIR: Path = (DATA_DIR / "logs") if IS_COMPILED else (WORKSPACE_DIR / "logs")
DEFAULT_LOG_FILE: Path = DEFAULT_LOG_DIR / "smart_shutdown.log"
LOCK_FILE: Path = DATA_DIR / "smart_shutdown.lock"
DEFAULT_SETTINGS_FILE: Path = DATA_DIR / "smart_shutdown_settings.json"
LEGACY_SETTINGS_FILE: Path = DATA_DIR / "sentinel_settings.json"
DEFAULT_HISTORY_FILE: Path = DATA_DIR / "smart_shutdown_history.db"

LEGACY_ROOT_LOCK_FILE: Path = WORKSPACE_DIR / "smart_shutdown.lock"
LEGACY_ROOT_AUTO_LOCK_FILE: Path = WORKSPACE_DIR / "auto_shutdown.lock"
LEGACY_ROOT_SETTINGS_FILE: Path = WORKSPACE_DIR / "smart_shutdown_settings.json"
LEGACY_ROOT_LEGACY_SETTINGS_FILE: Path = WORKSPACE_DIR / "sentinel_settings.json"
LEGACY_ROOT_HISTORY_FILE: Path = WORKSPACE_DIR / "smart_shutdown_history.db"

__all__ = [
    "is_compiled_runtime",
    "IS_COMPILED",
    "WORKSPACE_DIR",
    "APP_DIR",
    "LOCAL_APP_DATA_DIR",
    "DATA_DIR",
    "DEFAULT_BRAIN_DIR",
    "DEFAULT_LOG_DIR",
    "DEFAULT_LOG_FILE",
    "LOCK_FILE",
    "DEFAULT_SETTINGS_FILE",
    "LEGACY_SETTINGS_FILE",
    "DEFAULT_HISTORY_FILE",
    "LEGACY_ROOT_LOCK_FILE",
    "LEGACY_ROOT_AUTO_LOCK_FILE",
    "LEGACY_ROOT_SETTINGS_FILE",
    "LEGACY_ROOT_LEGACY_SETTINGS_FILE",
    "LEGACY_ROOT_HISTORY_FILE",
]
