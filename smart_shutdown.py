# -*- coding: utf-8 -*-
"""
Smart Shutdown Engine (Dispatcher & Unified CLI).
Department 13 (SRE & Backup) & Department 14 (Telemetry & Observability) Compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)

This lightweight root module delegates all business logic to the modular `core/` package
and provides a unified CLI interface with single-GUI default launcher.
"""

import os
import sys
import time
import atexit
import ctypes
import argparse
from typing import Optional, List
from pathlib import Path

from core import (
    DEFAULT_BRAIN_DIR,
    DEFAULT_LOG_FILE,
    DEFAULT_COUNTDOWN_SECONDS,
    DEFAULT_IDLE_BUFFER_SECONDS,
    DEFAULT_POLL_INTERVAL,
    DEFAULT_WINDOW_HOURS,
    LOCK_FILE,
    setup_logger,
    acquire_single_instance_lock,
    migrate_legacy_root_data,
    hide_console_window,
    force_close_all_apps,
    AntigravitySessionAnalyzer,
    CountdownWindow,
    is_startup_enabled,
    show_startup_status,
    enable_startup,
    disable_startup,
    toggle_startup,
    run_monitor_loop,
    load_settings_config,
    get_runtime_history_store,
)
from core.config import STARTUP_HUD_STYLES
from core.history import build_session_event, record_lock_event, record_startup_event
from core.instance_lock import get_last_terminated_pids
from core.startup import StartupShortcutOptions, resolve_launch_presentation
from gui import launch_unified_gui

_CONSOLE_CTRL_REFS: List[object] = []


def _add_mode_arguments(parser: argparse.ArgumentParser) -> None:
    """Register GUI, headless, and test/live execution mode CLI arguments."""
    parser.add_argument("--gui", action="store_true", help="Launch the Single Unified GUI Desktop Application (Default)")
    parser.add_argument("--mini-hud", "--mini", "--hud", action="store_true", dest="mini_hud", help="Launch directly in compact Topmost Mini HUD overlay mode on Windows startup")
    parser.add_argument("--no-mini-hud", "--full-gui", action="store_true", dest="no_mini_hud", help="Launch directly into the full desktop cockpit window instead of Mini HUD")
    parser.add_argument("--tray", "--minimized", action="store_true", dest="tray", help="Start minimized in the Windows System Tray (Default)")
    parser.add_argument("--no-tray", action="store_true", dest="no_tray", help="Do not start minimized to tray; open the desktop cockpit window")
    parser.add_argument("--hud-style", choices=STARTUP_HUD_STYLES, default=None, help="Mini HUD startup style")
    parser.add_argument("--silent-startup", action="store_true", dest="silent_startup", help="Suppress startup tray notification balloon")
    parser.add_argument("--notify-startup", action="store_true", dest="notify_startup", help="Show a tray balloon notification when starting in tray (Default)")
    parser.add_argument("--headless", action="store_true", help="Run in headless background monitoring mode without spawning a GUI window")
    parser.add_argument("--countdown", type=int, default=DEFAULT_COUNTDOWN_SECONDS, help=f"Countdown duration in seconds (default: {DEFAULT_COUNTDOWN_SECONDS}s)")
    parser.add_argument("--idle-buffer", type=int, default=DEFAULT_IDLE_BUFFER_SECONDS, help=f"Idle silence buffer in seconds (default: {DEFAULT_IDLE_BUFFER_SECONDS}s)")
    parser.add_argument("--poll-interval", type=int, default=DEFAULT_POLL_INTERVAL, help=f"Polling interval in seconds (default: {DEFAULT_POLL_INTERVAL}s)")
    parser.add_argument("--window-hours", type=float, default=DEFAULT_WINDOW_HOURS, help=f"Hours window to inspect active sessions (default: {DEFAULT_WINDOW_HOURS}h)")
    parser.add_argument("--dry-run", "--test", action="store_true", dest="dry_run", help="Safe testing mode: countdown and audio alert work, but PC will NOT shut down and apps will NOT close")
    parser.add_argument("--force-close", action="store_true", help="Directly launch countdown in LIVE mode: forcefully closes apps at T-10s and shuts down PC at T-0")
    parser.add_argument("--test-shutdown-skip", action="store_true", help="In live mode, forcefully close apps at T-10s but skip actual Windows shutdown at T-0")
    parser.add_argument("--test-gui", action="store_true", help="Directly open the Tkinter countdown window immediately in safe simulation mode")


def _add_utility_arguments(parser: argparse.ArgumentParser) -> None:
    """Register diagnostic, logging, and Windows startup management arguments."""
    parser.add_argument("--check-once", action="store_true", help="Inspect sessions once, output detailed status report, and exit")
    parser.add_argument("--since-start", action="store_true", help="Only inspect sessions modified since this script was started")
    parser.add_argument("--wait-for-task", action="store_true", help="Wait until at least one task starts before arming completion trigger")
    parser.add_argument("--log-file", type=str, default=str(DEFAULT_LOG_FILE), help=f"Path to log file (default: {DEFAULT_LOG_FILE})")
    parser.add_argument("--debug", action="store_true", help="Enable verbose debug logging")
    parser.add_argument("--no-hide", action="store_true", help="Keep the Windows command prompt console visible (do not hide with SW_HIDE)")
    parser.add_argument("--force-close-test", action="store_true", help="Simulate and print all processes targeted for termination at T-10s without killing them")
    parser.add_argument("--startup-status", action="store_true", help="Check whether Auto-Startup is enabled or disabled in Windows Startup")
    parser.add_argument("--enable-startup", action="store_true", help="Enable Auto-Startup by creating shortcut in Windows Startup folder")
    parser.add_argument("--disable-startup", action="store_true", help="Disable Auto-Startup by removing shortcut from Windows Startup folder")
    parser.add_argument("--toggle-startup", action="store_true", help="Toggle Windows Auto-Startup state between enabled and disabled")


def _build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser with examples and grouped flags."""
    parser = argparse.ArgumentParser(
        description="Smart Shutdown (Unified Cockpit & Dispatcher)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python smart_shutdown.py
  python smart_shutdown.py --gui
  python smart_shutdown.py --headless --countdown 300
  python smart_shutdown.py --countdown 30 --force-close
  python smart_shutdown.py --test --countdown 30
  python smart_shutdown.py --check-once --no-hide
        """,
    )
    _add_mode_arguments(parser)
    _add_utility_arguments(parser)
    return parser


def parse_arguments(argv: Optional[List[str]] = None):
    """Parse CLI arguments while preserving standard default values for parity."""
    return _build_parser().parse_args(argv)


def _record_startup_history(store, enabled: bool, flag_name: str, opts: StartupShortcutOptions) -> None:
    """Record startup shortcut mutation when an explicit CLI startup toggle runs."""
    if store is None:
        return
    record_startup_event(
        store, enabled, bool(enabled and opts.launch_mode == "mini_hud"), source="cli", reason=flag_name,
        countdown=opts.countdown, idle_buffer=opts.idle_buffer, launch_mode=opts.launch_mode,
        hud_style=opts.hud_style, silent_startup=opts.silent, checkpoint=True,
    )


def _startup_options_from_cli(args) -> StartupShortcutOptions:
    """Build StartupShortcutOptions from persisted config plus CLI overrides."""
    mode, hud_style, silent = resolve_launch_presentation(args, load_settings_config())
    return StartupShortcutOptions(countdown=args.countdown, idle_buffer=args.idle_buffer, launch_mode=mode, hud_style=hud_style, silent=silent)


def _apply_startup_mutation(args, logger, store) -> int:
    """Execute --enable-startup, --disable-startup, or --toggle-startup and record history."""
    if args.disable_startup:
        ok = disable_startup(logger=logger)
        if ok: _record_startup_history(store, False, "--disable-startup", StartupShortcutOptions(countdown=args.countdown, idle_buffer=args.idle_buffer))
        return 0 if ok else 1
    opts = _startup_options_from_cli(args)
    if args.enable_startup:
        ok = enable_startup(opts, logger=logger)
        if ok: _record_startup_history(store, True, "--enable-startup", opts)
        return 0 if ok else 1
    was_enabled = is_startup_enabled()
    ok = toggle_startup(opts, logger=logger)
    if ok: _record_startup_history(store, not was_enabled, "--toggle-startup", opts)
    return 0 if ok else 1


def handle_startup_commands(args, logger, history_store=None) -> Optional[int]:
    """Process Windows startup commands if specified."""
    if args.startup_status:
        show_startup_status(logger=logger)
        return 0
    if not (args.enable_startup or args.disable_startup or args.toggle_startup):
        return None
    store = history_store or get_runtime_history_store(logger=logger)
    return _apply_startup_mutation(args, logger, store)


def _has_cli_flag(flag: str, argv: Optional[List[str]] = None) -> bool:
    """Return True if an explicit CLI flag was supplied on the command line."""
    tokens = sys.argv[1:] if argv is None else argv
    prefix = f"{flag}="
    return any(tok == flag or tok.startswith(prefix) for tok in tokens)


def _dispatch_combined_gui(args, logger) -> int:
    """Launch UnifiedSentinelApp using persisted settings plus explicit CLI overrides."""
    logger.info("[LAUNCHER] Initializing Single Unified Sentinel Desktop GUI...")
    cfg = load_settings_config()
    if _has_cli_flag("--countdown"):
        if args.dry_run or getattr(cfg, "execution_mode", "Live") == "Simulation":
            cfg.simulation_timer_sec = args.countdown
        else:
            cfg.master_shutdown_timer_min = max(1, args.countdown // 60)
    if _has_cli_flag("--idle-buffer"):
        cfg.user_inactivity_sec = args.idle_buffer
    mode, hud_style, silent = resolve_launch_presentation(args, cfg)
    cfg.startup_launch_mode, cfg.startup_hud_style, cfg.silent_startup = mode, hud_style, silent
    cfg.clamp()
    launch_unified_gui(config=cfg, dry_run=args.dry_run, startup_launch_mode=mode, logger=logger)
    return 0


def _print_check_once_report(res: dict, idle_buffer: int) -> None:
    """Print formatted session inspection summary for --check-once mode."""
    print("\n" + "=" * 70)
    print(" SMART SHUTDOWN — ANTIGRAVITY SESSION REPORT")
    print("=" * 70)
    print(f" All Tasks Complete: {'YES ✅' if res['all_completed'] else 'NO ⏳'}")
    print(f" Summary: {res['summary']}")
    print(f" Idle Buffer Required: {idle_buffer}s")
    print(f" Monitored Sessions Count: {len(res.get('sessions', []))}")
    print("-" * 70)
    for s in res.get("sessions", [])[:10]:
        print(f"  [{s.get('status', 'UNKNOWN'):12}] {s.get('conversation_id', 'unknown')[:8]}... | silence={s.get('silence', 0):5.1f}s | {s.get('reason', '')}")
    print("=" * 70 + "\n")


def _resolve_session_mode(args) -> str:
    """Resolve lifecycle session mode label from parsed CLI arguments."""
    if args.headless:
        return "HEADLESS"
    if args.force_close:
        return "LIVE_FORCE_CLOSE"
    if args.test_gui:
        return "TEST_GUI"
    if args.mini_hud:
        return "MINI_HUD"
    if args.dry_run:
        return "SIMULATION"
    return "LIVE"


def _register_console_exit_handlers(history_store):
    """Register atexit and Windows console close/logoff/shutdown session cleanup."""
    if history_store is None:
        return None
    atexit.register(history_store.end_session, "Process exit")
    if os.name != "nt":
        return None
    try:
        from ctypes import wintypes
        handler_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.DWORD)
        ctrl_names = {0: "CTRL_C_EVENT", 1: "CTRL_BREAK_EVENT", 2: "CTRL_CLOSE_EVENT", 5: "CTRL_LOGOFF_EVENT", 6: "CTRL_SHUTDOWN_EVENT"}

        def _ctrl_callback(ctrl_type: int) -> bool:
            if ctrl_type in ctrl_names:
                try:
                    history_store.end_session(f"Console {ctrl_names[ctrl_type]}")
                except Exception:
                    pass
            return False

        cb = handler_type(_ctrl_callback)
        if ctypes.windll.kernel32.SetConsoleCtrlHandler(cb, True):
            _CONSOLE_CTRL_REFS.append(cb)
            return cb
    except Exception:
        pass
    return None


def _unregister_console_exit_handler(cb) -> None:
    """Detach registered Win32 console control handler cleanly on normal exit."""
    if cb is None or os.name != "nt":
        return
    try:
        ctypes.windll.kernel32.SetConsoleCtrlHandler(cb, False)
        if cb in _CONSOLE_CTRL_REFS:
            _CONSOLE_CTRL_REFS.remove(cb)
    except Exception:
        pass


def _dispatch_cli_modes(args, logger, start_time: float, history_store=None) -> int:
    """Execute legacy headless, force-close, test-gui, and check-once CLI modes."""
    store = history_store or get_runtime_history_store(logger=logger)
    analyzer = AntigravitySessionAnalyzer(
        brain_dir=DEFAULT_BRAIN_DIR, window_hours=args.window_hours,
        start_timestamp=start_time, filter_since_start=args.since_start, logger=logger,
    )
    if args.force_close:
        status = "SKIPPED" if args.test_shutdown_skip else "ACTIVE"
        logger.warning(f"[FORCE_CLOSE_LIVE] Launching direct LIVE countdown (countdown: {args.countdown}s, real app closure at T-10s, shutdown: {status})...")
        CountdownWindow(
            countdown_seconds=args.countdown, dry_run=False, skip_shutdown=args.test_shutdown_skip,
            summary_info=f"Quick Test Mode ({args.countdown}s · Real App Close at T-10s)",
            analyzer=analyzer, idle_buffer=args.idle_buffer, logger=logger, history_store=store,
        ).mainloop()
        logger.info("[FORCE_CLOSE_LIVE] Force-close live countdown session closed.")
        return 0
    if args.test_gui:
        logger.info(f"[TEST_GUI] Launching direct GUI test (countdown: {args.countdown}s, dry_run: True)...")
        CountdownWindow(
            countdown_seconds=args.countdown, dry_run=True,
            summary_info=f"Direct GUI Preview Test ({args.countdown}s Countdown)",
            analyzer=None, idle_buffer=args.idle_buffer, logger=logger, history_store=store,
        ).mainloop()
        logger.info("[TEST_GUI] GUI preview test closed.")
        return 0
    if args.check_once:
        logger.info("[CHECK_ONCE] Performing single inspection of Antigravity sessions...")
        res = analyzer.evaluate_all(idle_buffer=args.idle_buffer)
        _print_check_once_report(res, args.idle_buffer)
        store.record_event(
            build_session_event(
                "cli_diagnostic", "CLI Session Check-Once",
                reason=f"--check-once (all_completed={res['all_completed']})", source="cli",
            ),
            checkpoint=True,
        )
        return 0 if res["all_completed"] else 1
    run_monitor_loop(
        analyzer=analyzer, countdown_seconds=args.countdown, idle_buffer=args.idle_buffer,
        poll_interval=args.poll_interval, dry_run=args.dry_run, wait_for_task=args.wait_for_task,
        hide_console=(not args.no_hide), logger=logger, history_store=store,
    )
    return 0


def _handle_quick_cli(args, logger, start_time: float) -> Optional[int]:
    """Handle non-daemon startup and diagnostic CLI flags without daemon lock."""
    startup_ret = handle_startup_commands(args, logger)
    if startup_ret is not None:
        return startup_ret
    if args.force_close_test:
        logger.info("[FORCE_CLOSE_TEST] Diagnostic check of processes targeted at T-10s...")
        closed = force_close_all_apps(dry_run=True, logger=logger)
        get_runtime_history_store(logger=logger).record_event(
            build_session_event(
                "cli_diagnostic", "Force-Close Diagnostic Test",
                reason=f"--force-close-test ({len(closed or [])} targets)", is_dry_run=True, source="cli",
            ),
            checkpoint=True,
        )
        return 0
    if args.check_once:
        return _dispatch_cli_modes(args, logger, start_time)
    return None


def main() -> int:
    """CLI entrypoint routing startup utilities, Combined GUI, and legacy CLI modes."""
    args = parse_arguments()
    logger = setup_logger(Path(args.log_file), debug=args.debug)
    start_time = time.time()

    quick_ret = _handle_quick_cli(args, logger, start_time)
    if quick_ret is not None:
        return quick_ret

    acquire_single_instance_lock(logger=logger)
    migrate_legacy_root_data(logger=logger)
    history_store = get_runtime_history_store(logger=logger)
    if not args.no_hide:
        hide_console_window(logger=logger)

    ctrl_cb = _register_console_exit_handlers(history_store)
    session_mode = _resolve_session_mode(args)
    history_store.begin_session(mode=session_mode)
    killed_pids = get_last_terminated_pids()
    if killed_pids:
        record_lock_event(history_store, killed_pids, lock_file=str(LOCK_FILE), mode=session_mode, source="smart_shutdown", checkpoint=True)
    try:
        is_explicit_cli = args.headless or args.force_close or args.test_gui
        if args.gui or args.mini_hud or not is_explicit_cli:
            return _dispatch_combined_gui(args, logger)
        return _dispatch_cli_modes(args, logger, start_time, history_store=history_store)
    finally:
        history_store.end_session("Process exit")
        _unregister_console_exit_handler(ctrl_cb)


if __name__ == "__main__":
    sys.exit(main())
