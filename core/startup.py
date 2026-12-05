# -*- coding: utf-8 -*-
"""
core.startup: Windows Auto-Startup Manager (Shortcut creation in Startup folder).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import inspect
import logging
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from core.config import (
    DEFAULT_COUNTDOWN_SECONDS,
    DEFAULT_IDLE_BUFFER_SECONDS,
    STARTUP_HUD_STYLES,
    STARTUP_LAUNCH_MODES,
    WORKSPACE_DIR,
    is_compiled_runtime,
    log_telemetry_event,
)


STARTUP_SHORTCUT_NAME = "Smart_Shutdown.lnk"
LEGACY_STARTUP_SHORTCUT_NAME = "Antigravity_Auto_Shutdown.lnk"


@dataclass(frozen=True)
class StartupShortcutOptions:
    """Immutable launch and timing options for the Windows Startup shortcut."""
    countdown: int = DEFAULT_COUNTDOWN_SECONDS
    idle_buffer: int = DEFAULT_IDLE_BUFFER_SECONDS
    launch_mode: str = "tray"
    hud_style: str = "compact"
    silent: bool = False
    target_script: Optional[Path] = None
    mini_hud: Optional[bool] = None


@dataclass(frozen=True)
class StartupShortcutHooks:
    """Injectable hooks for reconciling Windows Auto-Startup shortcuts."""
    is_enabled_fn: Optional[Callable[[], bool]] = None
    matches_fn: Optional[Callable[..., bool]] = None
    enable_fn: Optional[Callable[..., bool]] = None
    disable_fn: Optional[Callable[..., bool]] = None


def _get_startup_dir() -> Path:
    """Returns path to the Windows Startup folder."""
    appdata = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def get_startup_shortcut_path() -> Path:
    """Returns path to the shortcut inside Windows Startup folder."""
    return _get_startup_dir() / STARTUP_SHORTCUT_NAME


def is_startup_enabled() -> bool:
    """Checks whether the Auto-Shutdown shortcut exists in Windows Startup."""
    return get_startup_shortcut_path().exists()


def _normalize_mode_style(mode: str, style: str, mini_hud: Optional[bool] = None) -> Tuple[str, str]:
    """Clamp startup launch mode and HUD style while honoring mini_hud=True overrides."""
    resolved_mode = str(mode or "tray")
    if mini_hud is True and resolved_mode == "tray":
        resolved_mode = "mini_hud"
    if resolved_mode not in STARTUP_LAUNCH_MODES:
        resolved_mode = "tray"
    resolved_style = str(style or "circle_mini")
    if resolved_style not in STARTUP_HUD_STYLES:
        resolved_style = "circle_mini"
    return resolved_mode, resolved_style


def _coerce_shortcut_options(options: Optional[StartupShortcutOptions], legacy: Dict[str, Any]) -> StartupShortcutOptions:
    """Normalize StartupShortcutOptions or legacy kwargs into canonical options."""
    base = options if isinstance(options, StartupShortcutOptions) else StartupShortcutOptions()
    mh = legacy.get("mini_hud", base.mini_hud)
    raw_mode = legacy.get("launch_mode")
    if raw_mode is None:
        raw_mode = ("mini_hud" if bool(mh) else "window") if ("mini_hud" in legacy and mh is not None) else base.launch_mode
    check_mh = base.mini_hud if ("launch_mode" not in legacy and "mini_hud" not in legacy) else None
    mode, style = _normalize_mode_style(str(raw_mode), str(legacy.get("hud_style") or base.hud_style), check_mh)
    return StartupShortcutOptions(
        countdown=int(legacy.get("countdown", base.countdown)),
        idle_buffer=int(legacy.get("idle_buffer", base.idle_buffer)),
        launch_mode=mode, hud_style=style,
        silent=bool(legacy["silent"]) if "silent" in legacy else bool(base.silent),
        target_script=legacy.get("target_script", base.target_script),
        mini_hud=mh,
    )


def _resolve_cli_silent(args: Any, cfg: Any) -> bool:
    """Resolve startup notification silence from CLI overrides or persisted config."""
    if getattr(args, "notify_startup", False):
        return False
    if getattr(args, "silent_startup", False):
        return True
    return bool(getattr(cfg, "silent_startup", False))


def _resolve_cli_launch_mode(args: Any, cfg: Any) -> str:
    """Resolve startup launch mode from CLI overrides or persisted config."""
    if getattr(args, "mini_hud", False):
        return "mini_hud"
    if getattr(args, "full_gui", False) or getattr(args, "no_mini_hud", False) or getattr(args, "no_tray", False):
        return "window"
    if getattr(args, "tray", False):
        return "tray"
    raw = str(getattr(cfg, "startup_launch_mode", "tray") or "tray")
    return raw if raw in STARTUP_LAUNCH_MODES else "tray"


def resolve_launch_presentation(args: Any, cfg: Any) -> Tuple[str, str, bool]:
    """Resolve (launch_mode, hud_style, silent_startup) from CLI args and SettingsConfig."""
    raw_style = str(getattr(args, "hud_style", None) or getattr(cfg, "startup_hud_style", "circle_mini") or "circle_mini")
    hud_style = raw_style if raw_style in STARTUP_HUD_STYLES else "circle_mini"
    return _resolve_cli_launch_mode(args, cfg), hud_style, _resolve_cli_silent(args, cfg)


def build_startup_arguments(options: StartupShortcutOptions, compiled: bool) -> List[str]:
    """Build CLI argument tokens for the Windows Startup .lnk shortcut."""
    opts = _coerce_shortcut_options(options, {})
    parts: List[str] = []
    if not compiled:
        target = opts.target_script if opts.target_script is not None else (WORKSPACE_DIR / "smart_shutdown.py")
        parts.append(f'"{str(target)}"')
    if opts.launch_mode == "tray":
        parts.append("--tray")
    elif opts.launch_mode == "mini_hud":
        parts.extend(["--mini-hud", "--hud-style", opts.hud_style])
    else:
        parts.append("--full-gui")
    parts.append("--silent-startup" if opts.silent else "--notify-startup")
    parts.extend(["--countdown", str(int(opts.countdown)), "--idle-buffer", str(int(opts.idle_buffer))])
    return parts


def _has_cli_int_arg(tokens: List[str], flag: str, expected: int) -> bool:
    """Return True if tokenized CLI args include `flag <expected>` or `flag=<expected>`."""
    target = str(int(expected))
    if f"{flag}={target}" in tokens:
        return True
    return any(
        tokens[i] == flag and tokens[i + 1] == target
        for i in range(len(tokens) - 1)
    )


def _has_cli_str_arg(tokens: List[str], flag: str, expected: str) -> bool:
    """Return True if tokenized CLI args include `flag <expected>` or `flag=<expected>`."""
    if f"{flag}={expected}" in tokens:
        return True
    return any(tokens[i] == flag and tokens[i + 1] == expected for i in range(len(tokens) - 1))


def _mode_tokens_match(tokens: List[str], opts: StartupShortcutOptions) -> bool:
    """Verify launch-mode and HUD-style tokens inside shortcut arguments."""
    if opts.launch_mode == "tray":
        bad = ("--mini-hud", "--full-gui", "--no-mini-hud", "--no-tray")
        return ("--tray" in tokens) and not any(f in tokens for f in bad)
    if opts.launch_mode == "mini_hud":
        return ("--mini-hud" in tokens) and _has_cli_str_arg(tokens, "--hud-style", opts.hud_style)
    ok = any(f in tokens for f in ("--full-gui", "--no-mini-hud", "--no-tray"))
    return ok and ("--mini-hud" not in tokens) and ("--tray" not in tokens)


def _tokens_match_options(tokens: List[str], opts: StartupShortcutOptions) -> bool:
    """Return True when tokenized shortcut arguments match StartupShortcutOptions."""
    timing_ok = _has_cli_int_arg(tokens, "--countdown", opts.countdown) and _has_cli_int_arg(tokens, "--idle-buffer", opts.idle_buffer)
    if not timing_ok:
        return False
    silent_ok = ("--silent-startup" in tokens and "--notify-startup" not in tokens) if opts.silent else ("--notify-startup" in tokens)
    return silent_ok and _mode_tokens_match(tokens, opts)


def _coerce_matches_args(options: Any, pos: Tuple[Any, ...], legacy: Dict[str, Any]) -> StartupShortcutOptions:
    """Adapt either StartupShortcutOptions or legacy positional (cd, ib, mh) arguments."""
    if isinstance(options, StartupShortcutOptions):
        return _coerce_shortcut_options(options, legacy)
    if options is not None or pos:
        vals = (options, *pos)
        mapped = {
            "countdown": vals[0],
            "idle_buffer": vals[1] if len(vals) > 1 else DEFAULT_IDLE_BUFFER_SECONDS,
            "mini_hud": bool(vals[2]) if len(vals) > 2 else True,
            **legacy,
        }
        return _coerce_shortcut_options(None, mapped)
    return _coerce_shortcut_options(None, legacy)


def _ps_quote(value: object) -> str:
    """Wrap value in PowerShell single quotes with embedded single quotes doubled."""
    return "'" + str(value).replace("'", "''") + "'"


def _sys32_powershell() -> str:
    """Resolve Windows PowerShell executable path via SystemRoot."""
    root = os.environ.get("SystemRoot") or os.environ.get("WINDIR") or r"C:\Windows"
    return str(Path(root) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe")


def startup_matches_settings(options: Any = None, *args: Any, **legacy: Any) -> bool:
    """Return True if existing Smart_Shutdown.lnk already matches target CLI arguments."""
    opts = _coerce_matches_args(options, args, legacy)
    lnk_path = get_startup_shortcut_path()
    if not lnk_path.exists():
        return False
    try:
        ps_cmd = f"$w = New-Object -ComObject WScript.Shell; $s = $w.CreateShortcut({_ps_quote(lnk_path)}); Write-Output $s.Arguments"
        res = subprocess.run([_sys32_powershell(), "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True)
        if res.returncode != 0:
            return False
        return _tokens_match_options(res.stdout.strip().split(), opts)
    except Exception:
        return False


def _is_compiled() -> bool:
    """Return True when running from a frozen or Nuitka-compiled executable."""
    if is_compiled_runtime() or ("__compiled__" in globals()) or bool(getattr(sys, "frozen", False)):
        return True
    try:
        exe_name = Path(sys.executable).name.lower()
        if exe_name not in ("python.exe", "pythonw.exe", "python3.exe", "python", "python3"):
            return "smartshutdown" in exe_name
    except Exception:
        pass
    return False


def resolve_python_executable() -> str:
    """Returns sys.executable when compiled; otherwise prefers pythonw.exe to prevent console flashing."""
    if _is_compiled():
        return sys.executable
    try:
        current_exe = Path(sys.executable)
        if current_exe.name.lower() not in ("python.exe", "pythonw.exe", "python3.exe", "python", "python3"):
            return sys.executable
        pythonw = current_exe.with_name("pythonw.exe")
        if pythonw.exists():
            return str(pythonw)
    except Exception:
        pass
    return sys.executable


def _build_startup_ps_script(lnk_path: Path, py_exe: str, arguments: str) -> str:
    """Build PowerShell script for creating the Windows Startup .lnk shortcut."""
    compiled = _is_compiled()
    working_dir = str(Path(sys.executable).resolve().parent) if compiled else str(WORKSPACE_DIR)
    icon_location = f"{sys.executable},0" if compiled else "shell32.dll,27"
    return f"""
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut({_ps_quote(lnk_path)})
$Shortcut.TargetPath = {_ps_quote(py_exe)}
$Shortcut.Arguments = {_ps_quote(arguments)}
$Shortcut.WorkingDirectory = {_ps_quote(working_dir)}
$Shortcut.IconLocation = {_ps_quote(icon_location)}
$Shortcut.Description = 'Smart Shutdown'
$Shortcut.WindowStyle = 7
$Shortcut.Save()
"""


def _log_startup_enabled(lnk_path: Path, py_exe: str, arguments: str, logger: logging.Logger) -> None:
    """Log and print summary after enabling Windows Auto-Startup shortcut."""
    logger.info(f"[STARTUP] Windows Auto-Startup successfully ENABLED. Shortcut: {lnk_path}")
    print("\n" + "=" * 72)
    print("  ✅ WINDOWS AUTO-STARTUP SUCCESSFULLY ENABLED")
    print("=" * 72)
    print(f"  Shortcut Location : {lnk_path}")
    print(f"  Target Executable : {py_exe}")
    print(f"  Arguments         : {arguments}")
    print("  Startup Behavior  : Launches autonomously on Windows boot per configured")
    print("                      tray/HUD mode, monitoring inactivity and AI sessions.")
    print("=" * 72 + "\n")
    log_telemetry_event(logger, "STARTUP_ENABLED", {"shortcut": str(lnk_path), "target": py_exe, "arguments": arguments})


def _unlink_legacy_shortcut(startup_dir: Path, logger: logging.Logger) -> None:
    """Remove legacy startup shortcut if present after new shortcut creation."""
    legacy_path = startup_dir / LEGACY_STARTUP_SHORTCUT_NAME
    if legacy_path.exists():
        try:
            legacy_path.unlink(missing_ok=True)
            logger.info(f"[STARTUP] Migrated legacy startup shortcut: removed {legacy_path}")
        except OSError as exc:
            logger.warning(f"[STARTUP] Failed to remove legacy shortcut {legacy_path}: {exc}")


def enable_startup(
    options: Optional[StartupShortcutOptions] = None,
    logger: Optional[logging.Logger] = None,
    **legacy: Any,
) -> bool:
    """Creates a Windows Startup shortcut using StartupShortcutOptions or legacy kwargs."""
    log = logger or logging.getLogger("SmartShutdown")
    opts = _coerce_shortcut_options(options, legacy)
    lnk_path = get_startup_shortcut_path()
    lnk_path.parent.mkdir(parents=True, exist_ok=True)
    py_exe = resolve_python_executable()
    arguments = " ".join(build_startup_arguments(opts, _is_compiled()))
    ps_script = _build_startup_ps_script(lnk_path, py_exe, arguments)
    try:
        res = subprocess.run([_sys32_powershell(), "-NoProfile", "-Command", ps_script], capture_output=True, text=True)
        if res.returncode == 0 and lnk_path.exists():
            _unlink_legacy_shortcut(lnk_path.parent, log)
            _log_startup_enabled(lnk_path, py_exe, arguments, log)
            return True
        log.error(f"[STARTUP_ERROR] Failed to create shortcut: {res.stderr}")
        print(f"[ERROR] Could not create startup shortcut: {res.stderr}")
    except Exception as e:
        log.error(f"[STARTUP_ERROR] Failed to enable auto-startup: {e}")
        print(f"[ERROR] Failed to enable auto-startup: {e}")
    return False


def disable_startup(logger=None) -> bool:
    """Removes Smart Shutdown and legacy shortcuts from Windows Startup."""
    logger = logger or logging.getLogger("SmartShutdown")
    lnk_path = get_startup_shortcut_path()
    legacy_path = lnk_path.parent / LEGACY_STARTUP_SHORTCUT_NAME
    targets = [p for p in (lnk_path, legacy_path) if p.exists()]
    if not targets:
        print("\n" + "="*72)
        print("  ℹ️ Windows Auto-Startup is already DISABLED (no shortcut found).")
        print("="*72 + "\n")
        return True

    try:
        for target_path in targets:
            target_path.unlink(missing_ok=True)
            logger.info(f"[STARTUP] Windows Auto-Startup successfully DISABLED. Removed: {target_path}")
        print("\n" + "="*72)
        print("  ❌ WINDOWS AUTO-STARTUP SUCCESSFULLY DISABLED")
        print("="*72)
        for target_path in targets:
            print(f"  Removed Shortcut : {target_path}")
        print("="*72 + "\n")
        log_telemetry_event(logger, "STARTUP_DISABLED", {"shortcut": str(lnk_path), "shortcuts": [str(p) for p in targets]})
        return True
    except Exception as e:
        logger.error(f"[STARTUP_ERROR] Failed to remove shortcut: {e}")
        print(f"[ERROR] Failed to remove startup shortcut: {e}")
        return False


def toggle_startup(
    options: Optional[StartupShortcutOptions] = None,
    logger: Optional[logging.Logger] = None,
    **legacy: Any,
) -> bool:
    """Toggles Windows Auto-Startup state between enabled and disabled."""
    if is_startup_enabled():
        return disable_startup(logger=logger)
    return enable_startup(options=options, logger=logger, **legacy)


def _options_from_config(cfg: Any) -> StartupShortcutOptions:
    """Build StartupShortcutOptions from a SettingsConfig or mock config object."""
    raw_mode = str(getattr(cfg, "startup_launch_mode", "") or "")
    if raw_mode not in STARTUP_LAUNCH_MODES:
        if hasattr(cfg, "start_minimized_to_tray"):
            raw_mode = "tray" if cfg.start_minimized_to_tray else ("mini_hud" if getattr(cfg, "mini_hud_on_startup", False) else "window")
        else:
            raw_mode = "mini_hud" if getattr(cfg, "mini_hud_on_startup", False) else "tray"
    raw_style = str(getattr(cfg, "startup_hud_style", "circle_mini") or "circle_mini")
    hud_style = raw_style if raw_style in STARTUP_HUD_STYLES else "circle_mini"
    return StartupShortcutOptions(
        countdown=int(cfg.master_shutdown_timer_min * 60),
        idle_buffer=int(cfg.user_inactivity_sec),
        launch_mode=raw_mode, hud_style=hud_style,
        silent=bool(getattr(cfg, "silent_startup", False)),
    )


def _call_matches_hook(fn: Callable[..., bool], opts: StartupShortcutOptions) -> bool:
    """Invoke matches hook supporting both StartupShortcutOptions and legacy 3-arg mocks."""
    if fn is startup_matches_settings:
        return fn(opts)
    try:
        params = [p for p in inspect.signature(fn).parameters.values() if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
        if len(params) >= 3:
            return bool(fn(opts.countdown, opts.idle_buffer, opts.launch_mode == "mini_hud"))
    except (TypeError, ValueError):
        pass
    return bool(fn(opts))


def _call_enable_hook(fn: Callable[..., bool], opts: StartupShortcutOptions, logger: Optional[logging.Logger]) -> bool:
    """Invoke enable hook supporting both StartupShortcutOptions and legacy kwargs."""
    if fn is enable_startup:
        return fn(opts, logger=logger)
    try:
        params = inspect.signature(fn).parameters
        if "countdown" in params and "options" not in params:
            return bool(fn(countdown=opts.countdown, idle_buffer=opts.idle_buffer, mini_hud=(opts.launch_mode == "mini_hud"), logger=logger))
    except (TypeError, ValueError):
        pass
    return bool(fn(opts, logger=logger))


def _resolve_reconcile_hooks(hooks: Optional[StartupShortcutHooks], legacy: Dict[str, Any]) -> StartupShortcutHooks:
    """Coerce explicit StartupShortcutHooks or legacy keyword hook overrides."""
    if hooks is not None:
        return hooks
    keys = ("is_enabled_fn", "matches_fn", "enable_fn", "disable_fn")
    return StartupShortcutHooks(**{k: legacy[k] for k in keys if k in legacy})


def reconcile_startup_shortcut(
    cfg: Any,
    logger: Optional[logging.Logger] = None,
    hooks: Optional[StartupShortcutHooks] = None,
    **legacy_hooks: Any,
) -> None:
    """Align Windows Startup shortcut state and CLI flags with persisted SettingsConfig."""
    h = _resolve_reconcile_hooks(hooks, legacy_hooks)
    check_enabled = h.is_enabled_fn or is_startup_enabled
    if bool(getattr(cfg, "start_with_windows", False)):
        opts = _options_from_config(cfg)
        if not check_enabled() or not _call_matches_hook(h.matches_fn or startup_matches_settings, opts):
            _call_enable_hook(h.enable_fn or enable_startup, opts, logger)
    elif check_enabled():
        (h.disable_fn or disable_startup)(logger=logger)


def show_startup_status(logger=None):
    """Displays current Windows Auto-Startup status and shortcut metadata."""
    enabled = is_startup_enabled()
    lnk_path = get_startup_shortcut_path()
    print("\n" + "="*72)
    print("  WINDOWS AUTO-STARTUP CONFIGURATION STATUS")
    print("="*72)
    print(f"  Current Status : {'ENABLED ✅' if enabled else 'DISABLED ❌'}")
    print(f"  Shortcut Path  : {lnk_path}")
    print(f"  File Exists    : {enabled}")
    if enabled:
        try:
            ps_cmd = f"$w = New-Object -ComObject WScript.Shell; $s = $w.CreateShortcut({_ps_quote(lnk_path)}); Write-Output ('  Target Executable: ' + $s.TargetPath); Write-Output ('  Arguments        : ' + $s.Arguments); Write-Output ('  Working Directory: ' + $s.WorkingDirectory)"
            res = subprocess.run([_sys32_powershell(), "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True)
            if res.returncode == 0 and res.stdout.strip():
                print(res.stdout.strip())
        except Exception:
            pass
    print("="*72 + "\n")
