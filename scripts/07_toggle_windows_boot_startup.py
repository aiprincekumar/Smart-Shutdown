# -*- coding: utf-8 -*-
"""
Mode 7: Toggle Windows Auto-Startup on Boot.
Enables, disables, or inspects the Windows Startup folder shortcut for Smart Shutdown.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import sys
import argparse
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core import (
    DEFAULT_LOG_FILE,
    DEFAULT_COUNTDOWN_SECONDS,
    DEFAULT_IDLE_BUFFER_SECONDS,
    StartupShortcutOptions,
    setup_logger,
    is_startup_enabled,
    is_running_under_test,
    enable_startup,
    disable_startup,
    toggle_startup,
    show_startup_status,
)
from core.config import STARTUP_HUD_STYLES
from core.history import get_runtime_history_store, record_startup_event


def parse_args():
    parser = argparse.ArgumentParser(description="Mode 7: Toggle Windows Auto-Startup on Boot (Smart Shutdown Tray / Mini-HUD)")
    parser.add_argument("--countdown", type=int, default=DEFAULT_COUNTDOWN_SECONDS,
                        help=f"Countdown duration in seconds (default: {DEFAULT_COUNTDOWN_SECONDS}s)")
    parser.add_argument("--idle-buffer", type=int, default=DEFAULT_IDLE_BUFFER_SECONDS,
                        help=f"Idle silence buffer in seconds (default: {DEFAULT_IDLE_BUFFER_SECONDS}s)")
    parser.add_argument("--status", action="store_true",
                        help="Display current startup configuration status")
    parser.add_argument("--enable", action="store_true",
                        help="Enable Windows auto-startup shortcut (system tray with startup notification by default)")
    parser.add_argument("--disable", action="store_true",
                        help="Disable and remove Windows auto-startup shortcut")
    parser.add_argument("--toggle", action="store_true",
                        help="Toggle Windows auto-startup on/off (default)")
    parser.add_argument("--mini-hud", action="store_true",
                        help="Launch Mini HUD on boot instead of silent system tray")
    parser.add_argument("--no-mini-hud", action="store_true",
                        help="Launch full GUI cockpit instead of silent tray or mini-hud on boot")
    parser.add_argument("--hud-style", choices=STARTUP_HUD_STYLES, default="circle_mini",
                        help="Mini HUD startup style when --mini-hud is enabled")
    parser.add_argument("--silent-startup", action="store_true", dest="silent_startup",
                        help="Suppress startup tray notification balloon")
    parser.add_argument("--notify-startup", action="store_true", dest="notify_startup",
                        help="Show a tray notification when starting minimized in tray (Default)")
    parser.add_argument("--log-file", type=str, default=str(DEFAULT_LOG_FILE),
                        help="Path to log file")
    parser.add_argument("--debug", action="store_true",
                        help="Enable verbose debug logging")
    parser.add_argument("--no-hide", action="store_true",
                        help="Keep the console window visible")
    return parser.parse_args()


def _resolve_script_options(args: Any) -> StartupShortcutOptions:
    """Build StartupShortcutOptions from Script 07 parsed CLI arguments."""
    launch_mode = "mini_hud" if args.mini_hud else ("window" if args.no_mini_hud else "tray")
    silent = False if getattr(args, "notify_startup", False) else bool(getattr(args, "silent_startup", False))
    return StartupShortcutOptions(
        countdown=args.countdown, idle_buffer=args.idle_buffer,
        launch_mode=launch_mode, hud_style=args.hud_style, silent=silent,
    )


def _record_script_startup(enabled: bool, args: Any, logger: Any = None, history_store: Any = None) -> None:
    """Persist startup_toggled event from Script 07 with WAL checkpoint and safe close."""
    if history_store is None and is_running_under_test():
        return
    owns_store = history_store is None
    store = history_store or get_runtime_history_store(logger=logger)
    opts = _resolve_script_options(args)
    try:
        record_startup_event(
            store, enabled, (opts.launch_mode == "mini_hud"), source="script_07",
            countdown=args.countdown, idle_buffer=args.idle_buffer,
            launch_mode=opts.launch_mode, hud_style=opts.hud_style, silent_startup=opts.silent, checkpoint=True,
        )
    finally:
        if owns_store and store is not None:
            store.close()


def main(history_store: Any = None):
    args = parse_args()
    logger = setup_logger(Path(args.log_file), debug=args.debug)
    opts = _resolve_script_options(args)

    if args.status:
        show_startup_status(logger=logger)
        return 0

    if args.enable:
        success = enable_startup(opts, logger=logger)
        if success:
            _record_script_startup(True, args, logger=logger, history_store=history_store)
        return 0 if success else 1

    if args.disable:
        success = disable_startup(logger=logger)
        if success:
            _record_script_startup(False, args, logger=logger, history_store=history_store)
        return 0 if success else 1

    was_enabled = is_startup_enabled()
    success = toggle_startup(opts, logger=logger)
    if success:
        _record_script_startup(not was_enabled, args, logger=logger, history_store=history_store)
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
