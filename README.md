<div align="center">

# Smart Shutdown

**Intelligent Windows 10/11 inactivity daemon, Antigravity AI session sentinel, hardware/audio inhibitor engine, and Fluent Dark power cockpit.**

[![Download Windows Installer](https://img.shields.io/badge/Download-Windows%20Installer%20v2.0.2-06B6D4?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/aiprincekumar/Smart-Shutdown/releases/download/v2.0.2/Setup_Smart_Shutdown_v2.0.2.exe)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Platform Windows 10/11](https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-0078D4?style=for-the-badge&logo=windows&logoColor=white)](#prerequisites)
[![UI Tkinter Fluent Dark](https://img.shields.io/badge/UI-Tkinter%20Fluent%20Dark-06B6D4?style=for-the-badge)](#gui-tabs--controls-guide)
[![License: MIT](https://img.shields.io/badge/License-MIT-10B981?style=for-the-badge)](LICENSE)

</div>

---

## Table of Contents

- [Features](#features)
- [Architecture & Lifecycle](#architecture--lifecycle)
- [Quick Start & Installation](#quick-start--installation)
- [Launchers & CLI Reference](#launchers--cli-reference)
- [GUI Tabs & Controls Guide](#gui-tabs--controls-guide)
- [UI Preview & Visual Layout](#ui-preview--visual-layout)
- [Configuration, Safety & Project Layout](#configuration-safety--project-layout)
- [Troubleshooting & FAQ](#troubleshooting--faq)
- [Contributing Guidelines](#contributing-guidelines)
- [Release History & Version Comparison](#release-history--version-comparison)
- [License & Author](#license--author)

---

## Features

- **Unified Fluent Dark Desktop Cockpit (`780x520`):** Built in `tkinter` (`minsize 720x500`) with Studio dual-column (`>= 600px`) and Compact stacked layouts across `Dashboard`, `Telemetry`, `Logs`, `History`, and `Settings` tabs.
- **Floating Mini HUD (`220x65` px):** Draggable `HWND_TOPMOST` overlay (optional on startup; System Tray minimized is default) with a `20px` triple-status header, `16pt` countdown clock, `9pt` inactivity chip, 4-button cluster (`⏸`, `🔄`, `📥`, `🪟`), and `4px` dual-tier progress bar.
- **Smart Inactivity & Dual-Ring Gauge:** Polls Win32 `GetLastInputInfo` (`ctypes`) and `GetTickCount64` (49.7-day rollover safe), driving a `240x240` dual concentric gauge (outer countdown ring + inner inactivity ring).
- **Antigravity AI Session Awareness:** `TranscriptSentinel` inspects `~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl`, child worker trees (`core/process_tree.py`), and tri-modal waiting gates (`core/waiting_gate.py`: `Hybrid` 10m default, `Fixed Timer`, `Unlimited`), updating `[ 💬 Waiting ]`, `[ ⚙️ Working ]`, and `[ ✨ Ready ]` pills.
- **Hardware & Media Inhibitors:** Pauses arming when limits trigger: `CPU >= 15.0%` (`1`–`100%`), `Network >= 50.0 KB/s` RX+TX (`0`–`1000 KB/s` slider, clamped `0`–`10000 KB/s`), and `WASAPI` audio playback (`pycaw`/`comtypes`, peak `> 0.001`, enabled by default).
- **Power Actions & Modes:** Executes `Shutdown` (`shutdown.exe /s /t 0`), `Hibernate`, `Sleep`, or `Lock Screen` after `WM_CLOSE` + targeted app closure (`33` apps). Modes: `Live` (`15m`/`900s`, `60s` idle), `Simulation` (`5m`/`300s` dry-run, `60s` idle), `Demo (30s)` (`30s` real, `10s` idle/grace), and `Demo (10s)` (`10s` dry-run, `10s` idle, `2s` grace).
- **Atomic Persistence & Boot Auto-Startup:** `core/settings_store.py` saves atomically (`tempfile` + `flush` + `os.fsync` + `.json.bak` rotation + `os.replace`) with `.bak` self-healing; `core/startup.py` manages `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\Smart_Shutdown.lnk` (`pythonw.exe --tray --notify-startup` by default, reconciled on Save).

---

## Architecture & Lifecycle

```text
  ┌──────────────────────────────────────────────────────────────────────┐
  │ 1. Monitor Physical Input (Win32 GetLastInputInfo)                   │
  └───────────────────┬──────────────────────────────────▲───────────────┘
                      │ Idle >= Threshold (Default 60s)  │ Physical Input
                      ▼                                  │ Detected
  ┌──────────────────────────────────────────────────┐   │
  │ 2. Evaluate AI Sessions & System Inhibitors      │◄──┼───────┐
  └──┬──────────────────┬─────────────────────────┬──┘   │       │
     │ AI Working /     │ CPU >= 15.0%            │      │       │
     │ Waiting Prompt   │ Net >= 50.0 KB/s        │      │       │
     ▼                  │ WASAPI Audio            │      │       │
  ┌─────────────────┐   ▼                         │      │       │
  │ Hold Countdown  │ ┌────────────────────────┐  │      │       │
  │ Transcript +    │ │ Inhibited              │  │      │       │
  │ WaitingGate     │ │ (Unless Bypassed)      │  │      │       │
  └────────┬────────┘ └───────────┬────────────┘  │      │       │
           └──────────────────────┴───────────────┼──────┼───────┘
                                                  │      │
     Eligible (AI Ready + No Inhibitors)          │      │
     ┌────────────────────────────────────────────┘      │
     ▼                                                   │
  ┌──────────────────────────────────────────────────┐   │
  │ 3. Countdown Active (Cockpit & 220x65 Mini HUD)  ├───┘
  └───────────────────┬──────────────────────────────┘
                      │ Remaining <= Grace Window (Default 30s)
                      ▼
  ┌──────────────────────────────────────────────────────────────────────┐
  │ 4. Pre-Shutdown App Close (WM_CLOSE + Target Filter)                 │
  └───────────────────┬──────────────────────────────────────────────────┘
                      │ Timer Reaches 00:00
                      ▼
  ┌──────────────────────────────────────────────────────────────────────┐
  │ 5. Execution Mode?                                                   │
  ├─────────────────────────────────┬────────────────────────────────────┤
  │ Live / Demo 30s                 │ Simulation / Demo 10s              │
  ▼                                 ▼
  ┌───────────────────────────────┐ ┌────────────────────────────────────┐
  │ Dispatch Power Action         │ │ Dry-Run Log Only                   │
  │ Shutdown/Hibernate/Sleep/Lock │ │ & Auto-Reset to Idle               │
  └───────────────────────────────┘ └────────────────────────────────────┘
```

---

## Quick Start & Installation

### Windows Installer (Recommended)

- **Download:** [`Setup_Smart_Shutdown_v2.0.2.exe`](https://github.com/aiprincekumar/Smart-Shutdown/releases/download/v2.0.2/Setup_Smart_Shutdown_v2.0.2.exe) (`25.16 MB`, 64-bit Windows 10/11 — no Python required).
- **Install:** Run the installer to set up `SmartShutdown.exe` with Start Menu shortcuts, optional Desktop icon, and optional Windows Startup (`--tray --notify-startup` by default).
- **Uninstall:** Clean, residue-free removal via **Windows Settings → Apps** or `unins000.exe`.

### Prerequisites

- **OS:** Windows 10 or Windows 11 (x64)
- **Python:** Python 3.10+ with `tkinter` enabled (included in standard Windows Python installers)

### Setup & First Launch

```powershell
git clone <repository-url>
cd "Smart Shutdown"
pip install -r requirements.txt
```

> **Dependencies:** `psutil>=5.9.0` and `pillow>=10.0.0` are core; `pycaw>=20240210`, `comtypes>=1.2.0`, and `pystray>=0.19.0` enable WASAPI audio inhibition and system tray docking (degrading gracefully if absent). Primary Win32 APIs use built-in `ctypes`, with `pywin32>=306` optional.

Double-click **`Smart_Shutdown.bat`** for direct GUI launch (`smart_shutdown.py --gui` with 5-path Python lookup), or run from PowerShell:

```powershell
.\Smart_Shutdown.bat
python smart_shutdown.py --gui --no-mini-hud
```

---

## Launchers & CLI Reference

### Batch Launchers (`Smart_Shutdown.bat` & `launchers/`)

All batch files pass through CLI flags and accept `--no-pause` to skip pause prompts.

| Launcher | Underlying Target | Mode & Behavior |
| :--- | :--- | :--- |
| [Smart_Shutdown.bat](Smart_Shutdown.bat) | [smart_shutdown.py](smart_shutdown.py) (`--gui`) | Unified GUI (default) |
| [00_Quick_30s_Real_Test_Mode.bat](launchers/00_Quick_30s_Real_Test_Mode.bat) | [00_quick_30s_real_test_mode.py](scripts/00_quick_30s_real_test_mode.py) | 30s real shutdown |
| [01_Production_Monitor_5Min.bat](launchers/01_Production_Monitor_5Min.bat) | [01_production_monitor_5min.py](scripts/01_production_monitor_5min.py) | 5m prod countdown |
| [02_Production_Monitor_10Min.bat](launchers/02_Production_Monitor_10Min.bat) | [02_production_monitor_10min.py](scripts/02_production_monitor_10min.py) | 10m prod countdown |
| [03_Safe_Test_Dry_Run.bat](launchers/03_Safe_Test_Dry_Run.bat) | [03_safe_test_dry_run.py](scripts/03_safe_test_dry_run.py) | 30s safe dry-run |
| [04_Immediate_GUI_Preview_Test.bat](launchers/04_Immediate_GUI_Preview_Test.bat) | [04_immediate_gui_preview_test.py](scripts/04_immediate_gui_preview_test.py) | 20s GUI chime preview |
| [05_Single_Detection_Status_Check.bat](launchers/05_Single_Detection_Status_Check.bat) | [05_single_detection_status_check.py](scripts/05_single_detection_status_check.py) | One-shot AI status |
| [06_Cancel_or_Exit_Monitor.bat](launchers/06_Cancel_or_Exit_Monitor.bat) | [06_cancel_or_exit_monitor.py](scripts/06_cancel_or_exit_monitor.py) | Abort & stop monitor |
| [07_Toggle_Windows_Boot_Startup.bat](launchers/07_Toggle_Windows_Boot_Startup.bat) | [07_toggle_windows_boot_startup.py](scripts/07_toggle_windows_boot_startup.py) | Toggle boot startup |
| [08_Preview_Settings_GUI.bat](launchers/08_Preview_Settings_GUI.bat) | [preview_settings_gui.py](scripts/preview_settings_gui.py) | Settings GUI preview |
| [09_Preview_Countdown_Overlay.bat](launchers/09_Preview_Countdown_Overlay.bat) | [preview_countdown_overlay.py](scripts/preview_countdown_overlay.py) | 20s overlay preview |

### Key CLI Flags (`smart_shutdown.py`)

| Flag | Description |
| :--- | :--- |
| `--tray` / `--minimized` | Start minimized in the Windows System Tray (Default) |
| `--no-tray` | Do not start minimized to tray; open the desktop cockpit window |
| `--mini-hud` / `--mini` / `--hud` | Launch directly in compact Topmost Mini HUD overlay mode |
| `--no-mini-hud` / `--full-gui` | Open full `780x520` cockpit, ignoring `mini_hud_on_startup` |
| `--silent-startup` | Suppress startup tray notification balloon |
| `--notify-startup` | Show a tray balloon notification when starting in tray (Default) |
| `--enable-startup` | Create `Smart_Shutdown.lnk` in Windows Startup folder (`--tray --notify-startup` by default) |
| `--disable-startup` | Remove `Smart_Shutdown.lnk` (and legacy shortcut) from Startup |
| `--force-close-test` | Print processes/windows targeted at `T-10s` without terminating |
| `--help` | Print full CLI options, defaults, and usage examples |

> Additional flags: `--toggle-startup`, `--poll-interval`, `--window-hours`, `--since-start`, `--wait-for-task`, `--log-file`, `--debug`, `--no-hide`, `--force-close`, `--test-shutdown-skip`, and `--test-gui`.

---

## GUI Tabs & Controls Guide

- **Title Bar Cluster:** `🛡️ Smart Shutdown` branding, **AI Pill** (`[ ✨ Ready ]`, `[ ⚙️ Working ]`, `[ 💬 Waiting ]`), **Sentinel Pill** (`[ 💤 Idle ]`, `[ 🟢 Active ]`, `[ 👤 Away ]`, `[ ⏱️ Running ]`, `[ ⏸️ Paused ]`, `[ 🚪 Closing ]`, `[ 🛑 Blocked ]`), **Mode Switcher** (`Live` -> `Demo (30s)` -> `Simulation`), and window controls (`📌` Mini HUD, `︿` Tray, `—` Minimize, `✕` Close).
- **Tab 1 — `🎛️ Dashboard`:** `240x240` Dual Concentric Circular Gauge, 4 Informative Live Health Summary cards (`CPU Activity`, `Network Transfer`, `Antigravity Task`, `User Inactivity`), dynamic Eligibility Banner with hover tooltip, and 2x3 action pills (`Pause`/`Resume`, `+15m Snooze`, `Toggle Monitor`, `Abort`, `Bypass Blocks`, `Shutdown Now`).
- **Tab 2 — `📊 Telemetry`:** 2x2 grid showing `CPU Activity & Load` sparkline, `Network Throughput & I/O` RX/TX sparkline, `Antigravity AI Monitor` (PIDs, Workers, RAM), and `Input & WASAPI Audio` (`IDLE`, `ACTIVE`, `AWAY`, `AUDIO`).
- **Tab 3 — `📝 Logs`:** `Diagnostics` and `Errors` sub-tabs, live search, severity dropdown (`All`, `Info`, `Health`, `AI Gate`, `Warn`, `Crit`), 2,000-entry color console, `Copy All`, `Clear Console`, `Export`, and `Auto-Scroll`.
- **Tab 4 — `📜 History`:** 5 event sub-tabs (`Power`, `Blockers`, `Snoozes`, `Dry-Run`, `Sessions`), search, date filter, 3 KPI chips, `Clear History`, and `Export CSV`.
- **Tab 5 — `⚙️ Settings`:** Search bar + 7 sub-tabs with `Reset Defaults` and `Save Changes`:
  - `Startup`: 3 grouped sections (`Windows Boot & Auto-Startup`, `Startup Launch Mode & HUD Style` [System Tray, Mini HUD, Full Cockpit], `Startup Notifications` [Silent Startup / No Notification]).
  - `General`: Minimize to System Tray on close, Native Title Bar, AI Re-Check Interval, Prompt Waiting Mode (`Hybrid`, `Fixed Timer`, `Unlimited`).
  - `Application`: Master toolbar (`Select All`, `Deselect All`, `Restore Saved`, `Expand All`, `Collapse All`, counter) + 6 collapsible categories (`33` app targets with tri-state checkboxes).
  - `Monitor`: 14 fine-grained monitoring switches (`CPU Activity`, `Network`, `Antigravity Tasks`, `Audio`, `Storage`, `Board`, `Battery`, `iGPU`, etc.).
  - `Limits`: Sliders for `Inactivity Timeout` (`1`–`120m`), `Master Countdown Timer` (`1`–`60m`), `Simulation Duration` (`10`–`900s`), `CPU Activity Threshold` (`1`–`100%`), `Network Throughput Threshold` (`0`–`1000 KB/s`), and `WASAPI Audio Stream Inhibit`.
  - `Actions`: Radios for `Target Power Action` (`Shutdown`, `Hibernate`, `Sleep`, `Lock Screen`) and `Coordinator Execution Mode` (`Live`, `Demo (30s)`, `Simulation`), plus `Dashboard Custom Button Action`.
  - `Interface`: Two-Mode Timer Only Window transparent background toggles (`Timer Only Full-Screen Transparent` and `Timer Only Mini HUD Transparent` using chroma key `#010203`).
- **Mini HUD & System Tray:** Drag the `220x65` Mini HUD or double-click to expand; click its mode badge (`⚡ Live` / `🧪 Demo` / `🛡️ Sim`) or `⏸`, `🔄`, `📥`, `🪟`. Right-click the `pystray` tray icon for `Show Cockpit`, `Show / Hide Mini HUD`, `Pause / Resume`, `+15m Snooze`, `Toggle Monitor`, or `Exit Smart Shutdown`.

---

## UI Preview & Visual Layout

### 780x520 Unified Desktop Cockpit (`Dashboard` View)

```text
+------------------------------------------------------------------------------+
| 🛡️ Smart Shutdown  [ ✨ Ready ] [ 💤 Idle ] [ ⚡ Live ]      📌  ︿  —  ✕   |
+--------------+--------------+--------------+---------------+-----------------+
| 🎛️ Dashboard | 📊 Telemetry |   📝 Logs    |  📜 History   |   ⚙️ Settings   |
+--------------+--------------+--------------+---------------+-----------------+
|  +----------------------------------+  Informative Live Health Summary       |
|  |         .--------------.         |  +----------------------------------+  |
|  |       /   240x240 Dual   \       |  | ✔ CPU Activity    0.0% [Safe] [=]|  |
|  |      |       15:00        |      |  +----------------------------------+  |
|  |      | MINUTES REMAINING  |      |  +----------------------------------+  |
|  |       \    USER IDLE     /       |  | ✔ Network Transfer 0.0 KB/s  [=]|  |
|  |         '--------------'         |  +----------------------------------+  |
|  +----------------------------------+  +----------------------------------+  |
|  +----------+----------+----------+    | ✔ Antigravity Task [✨ Ready] ●  |  |
|  | || Pause |zᶻ+15m Snz|🖥 Monitor|    +----------------------------------+  |
|  +----------+----------+----------+    +----------------------------------+  |
|  +----------+----------+----------+    | ✔ User Inactivity 0s / 60s    [=]|  |
|  | ✕ Abort  |🛡 Bypass |⚡Shutdown|    +----------------------------------+  |
|  +----------+----------+----------+    +----------------------------------+  |
|                                        | ✔ System Eligible — No Inhibitors|  |
|                                        +----------------------------------+  |
+------------------------------------------------------------------------------+
```

### 220x65 Floating Mini HUD (`HWND_TOPMOST`)

```text
+---------------------------------------------+
| ⚡ HUD         [✨ Ready] [💤 Idle] [⚡ Live]|  20px Triple-Status Header
+---------------------------------------------+
|  15:00  [0:00]     [⏸]  [🔄]  [📥]  [🪟]   |  41px Clock, Idle Chip & Actions
+=============================================+  4px Dual-Tier Progress Bar
```

- **Non-Destructive UI Previews:** Test windows safely with [`launchers/04_Immediate_GUI_Preview_Test.bat`](launchers/04_Immediate_GUI_Preview_Test.bat) (`20s` dry-run countdown + alert chime), [`launchers/08_Preview_Settings_GUI.bat`](launchers/08_Preview_Settings_GUI.bat) (Settings window), or [`launchers/09_Preview_Countdown_Overlay.bat`](launchers/09_Preview_Countdown_Overlay.bat) (`20s` `HWND_TOPMOST` overlay).
- **Application Icon & Assets:** [`assets/`](assets/) stores `smart_shutdown.ico` (app and installer icon) and optional local release media.

---

## Configuration, Safety & Project Layout

### Configuration & Recovery

- In source mode, `smart_shutdown_settings.json`, `smart_shutdown_history.db` (SQLite WAL), and `smart_shutdown.lock` are stored in `data/` (gitignored; compiled builds use `%LOCALAPPDATA%\Smart Shutdown`), while `logs/smart_shutdown.log` stays in `logs/`. Legacy root runtime files are migrated into `data/` on startup via `core/data_migration.py`.
- Every save uses atomic `tempfile` + `flush` + `os.fsync` + `os.replace` with `smart_shutdown_settings.json.bak` rotation and automatic self-healing on primary file corruption.

### Safety Guarantees

- **Critical OS & Tree Protection:** `CRITICAL_OS_WHITELIST` (46 system executables), shell desktop classes (`Progman`, `WorkerW`, `Shell_TrayWnd`), all Python processes, and ancestor launcher PIDs (`get_ancestor_process_ids`) are immune from termination.
- **Single-Instance Lock & Graceful Shutdown Prep:** `data/smart_shutdown.lock` (`%LOCALAPPDATA%\Smart Shutdown\smart_shutdown.lock` when compiled) stores the active PID with identity validation (`_is_smart_shutdown_pid`) via `core/instance_lock.py` before replacing stale instances, and live power actions flush logs and release the lock pre-dispatch.
- **Dry-Run Isolation:** `Simulation` (`300s`) and `Demo (10s)` modes never close apps or call OS power commands, auto-resetting to `IDLE_MONITORING`.

### Project Structure

```text
Smart Shutdown/
├── smart_shutdown.py              # Unified CLI & GUI entrypoint dispatcher
├── Smart_Shutdown.bat             # Direct GUI batch launcher with flag pass-through
├── core/                          # Paths, lock, migration, coordinator, inhibitors, tray, history & power
├── gui/                           # Fluent Dark 5-tab Tkinter cockpit, Mini HUD, overlays & dialogs
├── launchers/                     # 10 preset Windows .bat launchers (Modes 0–9)
├── scripts/                       # Preset Python runners, UI previews & rules health check
├── tests/                         # Unit, migration, history & offscreen Tkinter test suites
├── assets/                        # Application icon (smart_shutdown.ico) & visual assets
├── installer/                     # Inno Setup (smart_shutdown.iss), build_optimized.bat & RELEASE_v1.1.0.md
├── data/                          # Gitignored runtime state (settings JSON, history SQLite DB, .lock)
├── logs/                          # Gitignored runtime logs (smart_shutdown.log)
├── changes_log/                   # 5-tier project change history & audit trail
├── .agents/rules/                 # Project engineering governance rules
├── pyproject.toml                 # PEP 621 package metadata & pytest configuration
├── requirements.txt               # Core and optional Windows Python dependencies
├── package.json                   # Node metadata & rules:check script
├── cliff.toml                     # git-cliff changelog configuration
├── CHANGELOG.md                   # Conventional Commits changelog
├── memory.md                      # Project architecture & working memory dossier
└── LICENSE                        # MIT License
```

---

## Troubleshooting & FAQ

- **Python not found / `Smart_Shutdown.bat` fails:**
  - All batch launchers probe 5 paths in order: `%USERPROFILE%\.local\bin\python.exe`, `python` in `PATH`, `%USERPROFILE%\.venv\Scripts\python.exe`, `%LOCALAPPDATA%\Programs\Python\Python*\python.exe`, and `%ProgramFiles%\Python*\python.exe`.
  - Verify Python `3.10+` has `tkinter` enabled and run `pip install -r requirements.txt`. Pass `--no-pause` to skip batch pause prompts in scripted runs.
- **Windows Boot Auto-Startup toggle (`Smart_Shutdown.lnk`):**
  - Creates `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\Smart_Shutdown.lnk` targeting `pythonw.exe --tray --notify-startup` (`sys.executable` fallback), managed via `launchers/07_Toggle_Windows_Boot_Startup.bat` or `--startup-status` / `--enable-startup` / `--disable-startup` / `--toggle-startup`. Saving `Settings` runs `reconcile_startup_shortcut` to sync `.lnk` flags.
- **Countdown blocked or paused by inhibitors:**
  - Triggered when `WASAPI` audio peak `> 0.001`, `CPU >= 15.0%`, `Network >= 50.0 KB/s`, or Antigravity AI is `WORKING` / `WAITING_USER_PROMPT` (`Hybrid` `10m` default gate). Adjust thresholds in `Settings -> Limits` or use **`Bypass Blocks`** on the `Dashboard`.
- **Stuck background monitor, `data/smart_shutdown.lock`, or pending OS shutdown:**
  - Run [`launchers/06_Cancel_or_Exit_Monitor.bat`](launchers/06_Cancel_or_Exit_Monitor.bat) (or `python scripts/06_cancel_or_exit_monitor.py --force`): calls `shutdown /a`, stops the non-ancestor PID, and removes `data/smart_shutdown.lock` (plus legacy root lock files), with an offline batch fallback.
- **Corrupted or missing `data/smart_shutdown_settings.json` (or history DB):**
  - `core/settings_store.py` uses atomic `fsync` saves in `data/` (`%LOCALAPPDATA%\Smart Shutdown` when compiled) with `.json.bak` rotation and `_recover_from_backup` self-healing; if both fail, clamped `SettingsConfig` defaults load (`logs/smart_shutdown.log` stays in `logs/`).

---

## Contributing Guidelines

1. **Workflow & Commits:** Fork and branch from `master`; use Conventional Commits (`feat`, `fix`, `docs`, `chore`) compatible with [`cliff.toml`](cliff.toml).
2. **Code Standards & Security:** Follow Python `3.10+` style, Rule 28 modularity (`< 500` lines / `< 24 KB`), avoid hardcoded secrets or PII, and avoid unverified dependencies outside [`requirements.txt`](requirements.txt).
3. **Encoding & `.gitattributes`:** Keep `*.bat` as `CRLF` (`BOM=False`), `pyproject.toml`/`.md`/`.json`/`.js`/`.txt`/`LICENSE`/dotfiles as `LF` (`BOM=False`), and Python modules (`.py`), `.agents/rules/`, and `changes_log/` with UTF-8 BOM + `LF`.
4. **Pre-PR Checklist:**
   - Syntax & CLI smoke (pass `-B` beside a running daemon): `python -B -m py_compile smart_shutdown.py` and `python -B smart_shutdown.py --help`
   - Safe non-destructive previews: `launchers/03_Safe_Test_Dry_Run.bat`, `launchers/08_Preview_Settings_GUI.bat`, `launchers/09_Preview_Countdown_Overlay.bat`
   - Governance & secrets: `npm run rules:check` and `gitleaks detect --redact --no-banner`
   - Confirm `git status --short` is clean (`data/` runtime files — `smart_shutdown_settings.json`, `smart_shutdown_history.db*`, `smart_shutdown.lock` — plus `logs/` and `.fc_*.ico` remain gitignored).

---

## Release History & Version Comparison

| Version | Release | Installer | Key Highlights & Changes |
| :--- | :--- | :--- | :--- |
| **`v2.0.2`** *(Latest)* | [`v2.0.2`](https://github.com/aiprincekumar/Smart-Shutdown/releases/tag/v2.0.2) | [`Setup_Smart_Shutdown_v2.0.2.exe`](https://github.com/aiprincekumar/Smart-Shutdown/releases/download/v2.0.2/Setup_Smart_Shutdown_v2.0.2.exe) (`25.16 MB`) | - Interactive installer upgrade prompt to reset stale `v1.x`/`v2.0.0` settings to `v2.0.2` defaults or preserve existing config.<br>- One-time `migrate_v2_defaults_if_needed()` in `core/settings_store.py` + `Settings -> Monitor` UI variable defaults fixed (`Optional` monitors `False` by default, `Show default windows title bar` unchecked). |
| **`v2.0.1`** | [`v2.0.1`](https://github.com/aiprincekumar/Smart-Shutdown/releases/tag/v2.0.1) | [`Setup_Smart_Shutdown_v2.0.1.exe`](https://github.com/aiprincekumar/Smart-Shutdown/releases/download/v2.0.1/Setup_Smart_Shutdown_v2.0.1.exe) (`25.16 MB`) | - Enforced `v2.0` default-settings contract: custom title bar ON (`show_native_titlebar=False`), Mini HUD style **Dial** (`circle_mini`), optional monitors disabled by default, and transparent Mini Timer HUD ON (`timer_only_mini_transparent=True`). |
| **`v2.0.0`** | [`v2.0.0`](https://github.com/aiprincekumar/Smart-Shutdown/releases/tag/v2.0.0) | [`Setup_Smart_Shutdown_v2.0.0.exe`](https://github.com/aiprincekumar/Smart-Shutdown/releases/download/v2.0.0/Setup_Smart_Shutdown_v2.0.0.exe) (`25.15 MB`) | - Deep security & reliability overhaul: `RLock` state protection, live-only lock release after power dispatch, 49.7-day tick rollover & `GetTickCount64` 64-bit `restype`, Win32 `SendMessageTimeoutW` DPMS, PID-reuse TOCTOU hardening, and startup/minimize-to-tray notification readiness fix (`_wait_pystray_ready`). |
| **`v1.1.0`** | [`v1.1.0`](https://github.com/aiprincekumar/Smart-Shutdown/releases/tag/v1.1.0) | [`Setup_Smart_Shutdown_v1.1.0.exe`](https://github.com/aiprincekumar/Smart-Shutdown/releases/download/v1.1.0/Setup_Smart_Shutdown_v1.1.0.exe) (`24.71 MB`) | - Baseline public Nuitka + Inno Setup 6 release with Fluent Dark cockpit, SQLite v2 history, 14-monitor registry, and thermal/iGPU telemetry. |

---

## License & Author

- **Author:** Atul Verma ([`aiprincekumar`](https://github.com/aiprincekumar) · `aiprincekumar010100@gmail.com`)
- **License:** Distributed under the [MIT License](LICENSE).
