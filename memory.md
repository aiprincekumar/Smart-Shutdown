# Smart Shutdown - Project Memory Dossier

> **Document Type:** Active Project Working Memory & Architectural State Manifest (Universal Rule 21 & 23)  
> **Project Scope:** Smart Shutdown (`smart-shutdown` / `smart_shutdown`) - Intelligent Windows Power & Inactivity Daemon  
> **Target Path:** [`memory.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/memory.md)  
> **Primary Developer:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)  
> **Constitutional Anchors:** [`foundation_core.md`](file:///.agents/rules/foundation_core.md) | [`architecture_recommendation.md`](file:///.agents/rules/architecture_recommendation.md) | [`dynamic_departments_matrix.md`](file:///.agents/rules/dynamic_departments_matrix.md)

---

## 🚦 0. Live Agent State & Stateful Handoff Ledger (Decision Gate State Machine)

> **Document Type:** Live Dynamic Execution State Machine Ledger  
> **Active Project:** `Smart Shutdown` (Workspace path: `c:\Users\Atul Verma\Desktop\Smart Shutdown`)  
> **Active Task ID:** `TASK-RUNTIME-CACHE-CLEANUP-001` (Runtime Cache Cleanup, Rules Parity & Memory Compaction)  
> **Authorization Token:** `AUTH-MGR-20261128-CLEANUP-REL-003`  
> **Current Gate State:** `COMPLETED`  
> **Phase:** Cache Cleanup, `slash_commander.md` Parity & Release (`COMPLETED` — Grade A+)  
> **Test Status:** `npm run rules:check` **10/10 PASS** (`exit 0`), `.venv` `pytest`/`unittest` **88/88 PASS** (+ 8 subtests), `gitleaks` **0** leaks, 8/8 `__pycache__` + `.pytest_cache` `False`  
> **Status:** `COMPLETED` (Live daemon `PID 9080` running in `data/smart_shutdown.lock`; `116` `history_events` DB rows; `logs/smart_shutdown.log`, `data/`, `tests/`, `temp_prompt/README.md`, & `installer/` preserved)  
> **Sub Manager Heartbeat:** HEALTHY (Live daemon `PID 9080` after `03:00:28` `Smart_Shutdown.bat` launch, zero bytecode caches, clean `memory.md` `< 20 KB`)

### 0.0 Completed Task: Runtime Cache Cleanup & Rules Parity (`TASK-RUNTIME-CACHE-CLEANUP-001`)
1. **Cleanup, Rules Sync & Governance (`AUTH-MGR-20261128-CLEANUP-001` / `-REL-003`, `CHG-20261128-005`):**
   - Removed 7 project `__pycache__` dirs (and re-cleaned 5 regenerated dirs—`core\`, `core\history\`, `gui\`, `gui\components\`, `gui\dialogs\`—after user's `03:00:28` `Smart_Shutdown.bat` launch), verifying all 8 explicit project `__pycache__` paths + `.pytest_cache` are `False`.
   - Verified `.gitignore` (`__pycache__/`, `.pytest_cache/`, `data/`, `logs/`, `.fc_*.ico`, `Desktop.ini`), `core/paths.py`, and `core/config.py:setup_logger()` (`target.parent.mkdir(parents=True, exist_ok=True)`); preserved `data/` (`smart_shutdown_history.db`, `116` `history_events` rows, settings, lock), `logs/smart_shutdown.log`, live daemon (`PID 10608` -> `PID 9080`), `tests/`, `temp_prompt/README.md`, `installer/`, `.fc_2ee7a753.ico`, & `desktop.ini`.
   - Ran `node scripts/check-rules-health.js --fix` mirroring `.agents/rules/slash_commander.md` (`10/10` `rules:check` PASS), compacted `memory.md` (`< 20,480` B, `S.No 032`), synced global `memory.md`, recorded 5-tier `changes_log/` (`CHG-20261128-005`), and ran `gitleaks` (`0` leaks).

### 0.1 Historical Certified Milestones (Concise Archive)
1. **Project Structure Reorganization (`TASK-PROJECT-STRUCTURE-REORG-001`, `CHG-20261128-004`):** Extracted `core/paths.py`, `core/instance_lock.py`, `core/data_migration.py` (`data/` runtime DB/settings/lock, `logs/` at root); moved `build_optimized.bat` -> `installer/`; dropped `slim_dist.ps1` & `output/`; added `pyproject.toml`; updated `.gitignore`, `README.md`, `memory.md` (`S.No 031`); certified **88/88** `pytest`/`unittest`, **9/9** `rules:check`, **0** `gitleaks`.
2. **Rules Sync & Governance Hardening (`TASK-SMART-SHUTDOWN-RULES-SYNC-001`, `CHG-20261128-003`):** Mirrored `9` (`8+1`) canonical rules into `.agents/rules/` (100% MD5 parity, single BOM), removed `dept_index.md` & `departments_archive/`, refactored `check-rules-health.js` (`214` L, CC `<= 7`), certified `rules:check` **9/9 PASS**, `gitleaks` 0.
3. **Lifetime History & HistoryView (`TASK-LIFETIME-HISTORY-001`, `CHG-20261128-002`):** Added SQLite WAL `core/history/`, log backfill, `HistoryView` UI, and 10 `test_history_*.py` suites; certified **78/78** `pytest` + 8 subtests, `rules:check` **22/22**, Grade A+ (`815f86a1`).
4. **Thermal Sensors, Sparklines & 11-Metric Telemetry (`CHG-20261128-001`, `CHG-20261126-015`/`016`):** Added `core/thermal_sensors.py`, `telemetry_thermal_specs.py`, 12th `mobo` card, dual-trace `telemetry_sparklines.py`, & `telemetry_specs.py` (**43/43**..**45/45** PASS).
5. **Dashboard Health Cards, Scrollbar & Tactile UI (`CHG-20261126-005`..`014`):** Added `core/system_metrics.py`, `health_summary.py`, `health_system_cards.py`, `slim_scrollbar.py`, 11 health cards, `40px` tactile pills, `268x268` gauge, `README.md`, `--gui` `.bat`, & orphan git reset.
6. **Timing, 3-State, Persistence & Rename (`CHG-20261125-001`..`005`, `CHG-20261126-001`..`004`):** Aligned Live `15m`/`60s` & Sim `5m`/`60s`, `RUNNING` vs `Idle`/`Active`/`Away`, atomic `core/settings_store.py`, Smart Shutdown rename & health audit (**302..346 PASS**).

---

## ⚙️ 1. Project Identity, Mission & Runtime Environment

- **Project Name:** Smart Shutdown (`smart-shutdown`)
- **Core Mission:** Autonomous Windows inactivity detection, external Antigravity IDE/AI session analysis, graceful Tkinter countdown warning overlay & Mini HUD, and safe system power management (`shutdown`, `sleep`, `hibernate`, `lock`) for unattended workstations.
- **Runtime Environment:** Windows 10/11 x64 | Python 3.10+ (3.12+ active) | `tkinter`, `psutil>=5.9.0`, `pillow>=10.0.0`; Win32 APIs via stdlib `ctypes` (`pywin32>=306` fallback); optional `pycaw>=20240210` + `comtypes>=1.2.0` (WASAPI) & `pystray>=0.19.0` (tray)
- **Primary Entry Points:** `smart_shutdown.py`, `Smart_Shutdown.bat`
- **Runtime Artifacts:** `logs/smart_shutdown.log`, `data/smart_shutdown.lock`, `data/smart_shutdown_settings.json` (+ `.bak`), `data/smart_shutdown_history.db` (+ `-wal`/`-shm`) in source mode (`%LOCALAPPDATA%\Smart Shutdown` when compiled), Startup shortcut `Smart_Shutdown.lnk`

---

## 🗺️ 2. Pre-Mapped Directory Topology (Zero-Scan Bootstrap)

```
Smart Shutdown/ (Product: Smart Shutdown)
├── .agents/rules/                      # Mirrored canonical rules (10 active: 9 core incl. slash_commander.md + universal_rules.md)
├── assets/                             # Application & installer icon (smart_shutdown.ico)
├── core/                               # Modular backend engine & legacy countdown dialog (36 .py files incl. history/)
│   ├── __init__.py                     # Package exports & public API (incl. DATA_DIR, APP_DIR, DEFAULT_HISTORY_FILE)
│   ├── analyzer.py                     # External Antigravity session analyzer & idle evaluator
│   ├── app_closer.py                   # Safe multi-tier application closer
│   ├── app_targets.py                  # Critical OS whitelist & user app targets
│   ├── audio.py                        # WASAPI audio endpoint session poller
│   ├── config.py                       # SettingsConfig & re-exports of core.paths / core.instance_lock
│   ├── console.py                      # Windows console window hiding utility
│   ├── coordinator.py                  # Master state machine & background monitoring loop
│   ├── coordinator_helpers.py          # Extracted coordinator state/telemetry/blocker helpers
│   ├── data_migration.py               # Lossless SQLite WAL & JSON settings migration into data/
│   ├── gui.py                          # Legacy Tkinter countdown window (347 lines, < 24 KB)
│   ├── gui_widgets.py                  # Extracted legacy GUI widget builders (131 lines)
│   ├── history/                        # SQLite WAL lifetime history store & log backfill package
│   ├── input_hook.py                   # Real-time physical keyboard/mouse activity tracker
│   ├── instance_lock.py                # Win32 Toolhelp32 hierarchy & single-instance lock (data/ + legacy root)
│   ├── killer.py                       # Graceful & force process termination routines
│   ├── models.py                       # LifecycleState, TargetMode, AntiGravityAIState, TelemetryEvent
│   ├── monitor.py                      # Headless polling & state machine loop
│   ├── monitor_power.py                # Win32 DPMS display power toggle
│   ├── paths.py                        # Source (data/, logs/) & compiled (%LOCALAPPDATA%) path constants
│   ├── process_tree.py                 # Process tree inspection & descendant safety
│   ├── settings_store.py               # Atomic JSON persistence, fsync, .json.bak recovery
│   ├── shutdown.py                     # Windows shutdown/abort wrapper
│   ├── shutdown_dispatcher.py          # Multi-action power dispatcher (shutdown/sleep/hibernate/lock)
│   ├── startup.py                      # Windows Startup shortcut manager (Smart_Shutdown.lnk)
│   ├── system_metrics.py               # Live RAM, SystemDrive Disk, cached GPU/Thermal, Battery & Uptime
│   ├── system_tray.py                  # Detached pystray system tray controller
│   ├── telemetry_collector.py          # Live CPU/Net/Disk/Audio/Process/System/Thermal collector
│   ├── thermal_sensors.py              # TTL-cached 5-component thermal probe (PyLHM/WMI/psutil)
│   ├── transcript_sentinel.py          # External Antigravity transcript watcher
│   ├── waiting_gate.py                 # User prompt / subagent waiting gate evaluator
│   └── win32_window.py                 # Win32 window enumeration & graceful close helpers
├── gui/                                # Unified Fluent Dark Tkinter App & Mini HUD (36 .py files; 27 in components/)
│   ├── __init__.py                     # PEP 562 lazy barrel exports
│   ├── app_event_bridge.py             # Extracted coordinator-to-GUI event bridge
│   ├── app_event_handlers.py           # Extracted coordinator event handlers & state sync
│   ├── countdown_overlay.py            # Pre-shutdown countdown overlay
│   ├── settings_window.py              # Standalone settings window wrapper
│   ├── theme.py                        # Fluent Dark color & font tokens
│   ├── unified_app.py                  # Master window orchestrator (UnifiedSentinelApp)
│   ├── components/                     # 27 UI components (health, telemetry, history, slim_scrollbar, sparklines)
│   └── dialogs/                        # __init__.py, close_confirm_dialog.py
├── tests/                              # Unit, migration, history & offscreen Tk suites (12 .py files)
├── installer/                          # Inno Setup (smart_shutdown.iss), build_optimized.bat, RELEASE_v1.0.0.md
├── launchers/                          # 00..09 Windows batch presets (10 files, BOM=False, CRLF)
├── scripts/                            # 00..07 CLI scripts, preview_*.py, check-rules-health.js (11 files)
├── changes_log/                        # 5-Tier forensic audit tracking (daily/entries/master/recent_10/summary)
├── data/                               # Gitignored runtime state (history DB, settings JSON, .lock)
├── logs/                               # Gitignored runtime log outputs (smart_shutdown.log)
├── .gitattributes / .gitignore / .gitleaksignore  # Git EOL, ignore & secret scanner configs (BOM=False, LF)
├── .fc_2ee7a753.ico + desktop.ini      # Local FolderFeather icon metadata (gitignored)
├── smart_shutdown.py / Smart_Shutdown.bat         # Unified CLI & GUI entrypoints
├── pyproject.toml / requirements.txt / LICENSE / README.md / package.json / cliff.toml / CHANGELOG.md / memory.md
```

---

## 🩺 3. Diagnostic Tracking Matrix (Universal Rule 20)

| S.No | Defect / File | Root Cause | Proposed Fix | Post-Fix Impact | Phase # | Test Gate |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 001 | `.agents/rules/` | Rules only global | Mirrored canonical rules | Zero-drift governance | Phase 1 | Parity MD5 (Pass) |
| 002 | `scripts/check-rules-health.js` | No automated rule check | Modular health checker (< 280 L) | Deterministic npm rule gate | Phase 1 | `npm run rules:check` |
| 003 | `memory.md` | Lacked zero-scan anchor | Root `memory.md` w/ topology | Instant zero-scan bootstrap | Phase 2 | UTF-8 & Size |
| 004 | `CHANGELOG.md` | Missing UTF-8 BOM | Prepend BOM + `cliff.toml` | Rule 5 & 8 compliance | Phase 3 | BOM Check (Pass) |
| 005 | Legacy `windows_idle_detector` | Unstaged deletions | Cleanly staged deletions | Clean working tree | Phase 3 | `git status` clean |
| 006 | Boot Auto-Startup / Mini-HUD | Legacy CLI shortcut | Targeted `--mini-hud` + expand | Topmost Mini HUD on boot | Phases 1-4 | 95 tests PASS |
| 007 | Demo Mode Hang & Banner | 30s grace > 10s demo | 2s grace, 5s reset, decoupled AI | Clean demo completion | Demo Fix | 195 tests PASS |
| 008 | Combined GUI & Core Audit | Monolithic views/closer | Decoupled 6 modules + lazy barrels | Modular architecture | Phases 1-5 | 302/302 PASS |
| 009 | Product Branding & `core/gui.py` | Legacy name & >24 KB file | Smart Shutdown rename; `gui_widgets.py` | Clear identity & Rule 28 | Phases 1-6 | 306/306 PASS |
| 010 | Post-Rename Shortcut & Sync | Stale `.lnk`, 11 drifts | Regenerated `.lnk`, synced 11 files | Lockstep Core/GUI sync | Phases 1-4 | 311/311 PASS |
| 011 | Mini HUD Persistence | Default `False`, raw write | `settings_store.py` + `fsync` + `.bak` | Reboot-resilient settings | Phases 1-4 | 337/337 PASS |
| 012 | Active/Away Status Sync | 5s `Idle` flash | Unified 5 GUI surfaces, Bugs A-E | Deterministic status parity | Phases 1-4 | 338/338 PASS |
| 013 | Startup Idle Default 3-State | Defaulted to `Active` | Emitted `has_user_input`, 3-state sync | Deterministic `Idle` default | QA & Gov | 346/346 PASS |
| 014 | Simulation 1-Min Default | Inherited `15m` Live timer | `simulation_timer_sec` + scoped CLI | Isolated Simulation timer | Phases 1-3 | 346/346 PASS |
| 015 | 3-State & `RUNNING` Sync | `COUNTDOWN_ACTIVE` in `AWAY` | Split `RUNNING` vs `Idle`/`Active`/`Away` | Clear countdown vs presence | Phases 1-3 | 346/346 PASS |
| 016 | Live 15m/60s & Sim 5m/60s | Sim `60s` & `10s` idle | `DEFAULT_SIMULATION_SECONDS=300`, `60s` | Unified Live/Sim defaults | Phases 1-3 | 346/346 PASS |
| 017 | Pre-GitHub Cleanup | Tracked caches/tests/logs | `git rm`, `.gitignore`, compact `memory.md` | GitHub-ready clean tree | Cleanup | `rules:check` 22/22, `gitleaks` 0 |
| 018 | Git History Reset | Multi-commit old objects | Orphan `clean_root` -> `master`, `gc` | Clean single-commit `master` | Reset | `rev-list==1`, `gitleaks` 0 |
| 019 | `Smart_Shutdown.bat` | BOM error, `:menu`/`pause` | Rewrite `BOM=False`/`CRLF`, `--gui` | Direct GUI & clean CLI exit | Direct GUI | `--help` 0, `rules:check` 22/22 |
| 020 | Public Repo Polish | Stale README, EOL/settings | `README`, `.gitattributes`, untrack `.json` | Public GitHub-ready repo | Polish | `ls-files --eol`, `gitleaks` 0 |
| 021 | README Showcase & FAQ | Missing preview/FAQ | Added UI preview, FAQ, Contributing | Self-service onboarding | Docs | Anchors PASS, `rules:check` 22/22 |
| 022 | Dashboard Left Layout | `240px` gauge, `42px` drift | `GaugeGeometry(268)`, `36px` pills | Balanced `268x268` + `36px` | Phases 1-2 | Offscreen Tk & Rule 28 PASS |
| 023 | Tactile 38px Pill Buttons | Flat `36px` lacked depth | `_PillStyle`, `_render_pill_surface()` | 3D normal/hover/pressed | Impl & QA | Offscreen Tk & pixel-diff PASS |
| 024 | Audio & Process Health Cards | 4/6 cards, drifted resets | `health_summary.py`, `coordinator_helpers.py` | 6 live cards + synced resets | Phases 1-3 | `unittest` 15/15 PASS |
| 025 | Action Pill Height 40px | Pills rendered at `38px` | `dashboard_view.py` `height=38` -> `40` | Exact `40px` height, zero clip | Impl & QA | Offscreen Tk PASS, `rules:check` 22/22 |
| 026 | Live Metrics & 5px Scrollbar | 6 cards, no RAM/GPU/scroll | `system_metrics.py`, `slim_scrollbar.py`, 11 cards | 11 cards in `5px` scroll viewport | Cards 1-4 | `pytest`/`unittest` 28/28 PASS |
| 027 | Telemetry Tab 11 Metrics | 4 static cards, no sync | `telemetry_specs.py`, `SlimScrollableFrame` | 11 scrollable cards | Phases 1-4 | `pytest`/`unittest` 36/36 PASS |
| 028 | TelemetryView 11 Sparklines | Static bars on 9/11 cards | `telemetry_sparklines.py`, `push_sparklines=False` | 11 color-reactive waveforms | Phases 1-4 | `pytest`/`unittest` 45/45 PASS |
| 029 | Multi-Thermal & Dual Sparklines (`TASK-TELEMETRY-MULTI-THERMAL-DUAL-001`) | Lacked component temps, `mobo` card, dual pills & Trace 2 | `core/thermal_sensors.py`, `telemetry_thermal_specs.py`, `mobo` card (`12`), `set_trace2_colors()`, `telemetry_temp_pills`, `_TV_SYNC_KEYS` | 5-component TTL thermal telemetry + 6x2 dual-pill/dual-trace Tab 2 | Cards 1-5 | Scoped **43/43 PASS**, `rules:check` **22/22**, `gitleaks` **0** |
| 030 | `.agents/rules/` & `check-rules-health.js` (`TASK-SMART-SHUTDOWN-RULES-SYNC-001`) | Stale `dept_index.md`, `22`-rule checker | Mirrored `9` (`8+1`) canonical rules & refactored `214` L `check-rules-health.js` (CC `<= 7`) | Zero-drift `9/9` governance & 5-tier `changes_log/` | Phases 1-4 | `npm run rules:check` **9/9 PASS**, `node --check` 0, `gitleaks` 0 |
| 031 | Runtime `data/`, Build & Docs (`TASK-PROJECT-STRUCTURE-REORG-001`) | Root DB/settings/lock, broken `build_optimized.bat`, `output/` bloat | Extracted `paths.py`/`instance_lock.py`/`data_migration.py`; moved `build_optimized.bat` -> `installer/`; added `pyproject.toml`; synced `.gitignore`/`README`/`memory` | Clean root, lossless `data/` migration (`112` rows), Grade A+ | Phases 1-4 | `pytest`/`unittest` **88/88 PASS**, `rules:check` **9/9**, `gitleaks` **0** |
| 032 | Runtime Cache Cleanup & `slash_commander.md` Parity (`TASK-RUNTIME-CACHE-CLEANUP-001`) | 7 `__pycache__` dirs + 5 re-emitted at `03:00:28` launch; missing `.agents/rules/slash_commander.md`; `memory.md` > 20 KB | Deleted all `__pycache__` (verified 8/8 + `.pytest_cache` `False`) preserving `PID 9080`, `data/` (`116` rows), & `logs/`; ran `check-rules-health.js --fix` (`10/10`); compacted `memory.md` `< 20 KB`; logged `CHG-20261128-005` | Clean tree, `10/10` canonical rules parity, `PID 9080` live, `memory.md` `< 20,480` B | Cleanup & Rel | `rules:check` **10/10 PASS**, `pytest`/`unittest` **88/88 PASS**, `gitleaks` **0** |

---

## 🎯 4. Deterministic Verification & Quality Gate Commands

```bash
# 1. Rules Health & Parity Gatekeeper (Universal Rule 27)
npm run rules:check

# 2. CLI Dispatcher Help & Bytecode-Free Syntax/Import Smoke (safe with live daemon)
python -B smart_shutdown.py --help
python -B -m py_compile smart_shutdown.py

# 3. Token-Free Conventional Changelog Generation
git-cliff --unreleased

# 4. Pre-Commit / Pre-Push Secret Leak Audit
gitleaks detect --redact
```