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
> **Active Task ID:** `TASK-PROJECT-STRUCTURE-REORG-001` (Project Structure Reorganization & `data/` Runtime Migration)  
> **Authorization Token:** `AUTH-MGR-20261128-REORG-P4QA`  
> **Current Gate State:** `COMPLETED`  
> **Phase:** Phase 4 Independent QA, Daemon Restore & Release (`COMPLETED` — Certified Grade A+)  
> **Test Status:** `.venv` `pytest` **88/88** (+ 8 subtests) & `unittest` **88/88 PASSED** (`exit 0`), `rules:check` **9/9 PASS**, `gitleaks` **0** leaks, `py_compile` & `--help` **0**  
> **Status:** `COMPLETED` (Live daemon PID `10608` running in `data/smart_shutdown.lock`; `112` DB rows, `quick_check == ok`; `logs/smart_shutdown.log` at root; `temp_prompt/project_structure_reorg/` & temp backups pruned)  
> **Sub Manager Heartbeat:** HEALTHY (Live daemon PID `10608` in `data/smart_shutdown.lock`, `installer/RELEASE_v1.0.0.md` preserved, zero root runtime residue)

### 0.0 Completed Task: Project Structure Reorganization (`TASK-PROJECT-STRUCTURE-REORG-001`)
1. **Phases 1–4 (`AUTH-MGR-20261128-REORG-P1`..`P4QA`, `CHG-20261128-004`, Grade A+):**
   - Extracted `core/paths.py`, `core/instance_lock.py`, `core/data_migration.py` (`data/` runtime dir in source mode, `%LOCALAPPDATA%\Smart Shutdown` when compiled; `logs/` preserved at root); refactored `core/config.py`, `core/__init__.py`, `smart_shutdown.py`, `scripts/06_cancel_or_exit_monitor.py`, `launchers/06_Cancel_or_Exit_Monitor.bat`, `tests/test_history_store.py`, and added `tests/test_data_migration_and_paths.py`.
   - Moved `build_optimized.bat` -> `installer/build_optimized.bat` (removed `slim_dist.ps1`), removed `output/`, retained `installer/RELEASE_v1.0.0.md` & `.fc_2ee7a753.ico` + `desktop.ini`, and added PEP 621 `pyproject.toml`.
   - Updated `.gitignore` (`data/`, `.fc_*.ico`, `build/`, `*.egg-info/`), `README.md`, `memory.md` (`S.No 031`, `BOM=False`, `LF`), and 5-tier `changes_log/` (`CHG-20261128-004`); relaunched live daemon (`PID 10608` in `data/smart_shutdown.lock`, `112` DB rows), pruned ephemeral/temp backups, and certified **88/88** `pytest`/`unittest`, **9/9** `rules:check`, **0** `gitleaks`.

### 0.1 Historical Certified Milestones (Concise Archive)
1. **Rules Synchronization & Governance Hardening (`TASK-SMART-SHUTDOWN-RULES-SYNC-001` / `AUTH-MGR-20261128-SMART-SHUTDOWN-RULES-SYNC-001`, `CHG-20261128-003`):**
   - Mirrored `9` (`8+1`) canonical rules from global `config/rules/` into `.agents/rules/` (`100%` MD5 parity, single UTF-8 BOM), removed `dept_index.md` & `departments_archive/`, refactored `scripts/check-rules-health.js` (`214` L, CC `<= 7`), synced `memory.md` (`S.No 030`) & `changes_log/`; certified `rules:check` **9/9 PASS**, `node --check` 0, `gitleaks` 0.
2. **Lifetime History Persistence & History Tab UI/Bridge Integration (`TASK-LIFETIME-HISTORY-001` / `AUTH-MGR-20261127-HISTORY-P4REL`, `CHG-20261128-002`):**
   - Added SQLite WAL backend (`core/history/`), log backfill, paginated HistoryView (`gui/components/history_view.py`, `history_presenter.py`, `history_cards.py`), `smart_shutdown_history.db`, and 10 test suites (`tests/test_history_*.py`). Certified **78/78** pytest + 8 subtests, `rules:check` **22/22**, `gitleaks` **0**, Grade A+ sign-off (`815f86a1`).
3. **Multi-Component Thermal Sensors, Dual Pills & Dual-Trace Sparklines (`TASK-TELEMETRY-MULTI-THERMAL-DUAL-001` / `AUTH-MGR-20261128-THERMAL-DUAL-001-C1..C5`, `CHG-20261128-001`):**
   - Added `core/thermal_sensors.py` (`174` L, 3-tier TTL `ThermalProbe`), `telemetry_thermal_specs.py`, 12th `mobo` card, dual-trace `telemetry_sparklines.py`, and `telemetry_view.py` 6x2 grid + temp pills. Certified **43/43** scoped tests, `rules:check` **22/22**, `gitleaks` **0**.
4. **TelemetryView 11-Card Live Sparklines (`TASK-TELEMETRY-11-SPARKLINES-001`, `82c7063`):** Added `CanvasSparkline.set_colors()`, `telemetry_sparklines.py`, 11-card sparklines, `push_sparklines=False` gating, & `test_telemetry_11_sparklines.py` (**45/45 PASS**, `CHG-20261126-016`).
5. **Telemetry Tab 11 Metrics (`TASK-TELEMETRY-TAB-11-METRICS-001`):** Added `telemetry_specs.py`, `SlimScrollableFrame` in `telemetry_view.py`, & `test_telemetry_view_11_cards.py` (**36/36 PASS**, `CHG-20261126-015`).
6. **Live System Metrics & 5px Scrollbar (`TASK-DASHBOARD-LIVE-METRICS-SCROLLBAR-001`, `eeef488`):** Added `core/system_metrics.py`, `health_system_cards.py`, `slim_scrollbar.py`, 11 health cards in `dashboard_view.py` (**28/28 PASS**, `CHG-20261126-014`).
7. **Action Pill Height 40px & Audio/Process Cards (`1ec082f`, `0a61fe3`, `CHG-20261126-012`/`013`):** Set 6 action pills `height=40`, extracted `health_summary.py`, `coordinator_helpers.py`, `app_event_handlers.py` (**15/15 PASS**).
8. **Tactile 38px Pills, Left Layout & Repo Polish (`9446380`, `06c4075`, `b48839f`, `7c6733b`, `f590b64`, `631452b`):** `PillButton` 3D bevel, `268x268` gauge, `README.md`, `Smart_Shutdown.bat` `--gui`, clean history reset (`CHG-20261126-005`..`011`).
9. **Timing, 3-State, Persistence & Rename (`CHG-20261126-001`..`004`, `CHG-20261125-001`..`005`):** Live `15m`/`60s`, Sim `5m`/`60s`, `RUNNING` vs `Idle`/`Active`/`Away`, `core/settings_store.py`, Smart Shutdown rename & audit (**302..346 PASS**).
---

---

## ⚙️ 1. Project Identity, Mission & Runtime Environment

- **Project Name:** Smart Shutdown (`smart-shutdown`)
- **Core Mission:** Autonomous Windows inactivity detection, external Antigravity IDE/AI session analysis, graceful Tkinter countdown warning overlay & Mini HUD, and safe system power management (`shutdown`, `sleep`, `hibernate`, `lock`) for unattended workstations.
- **Runtime Environment:** Windows 10/11 x64 | Python 3.10+ (3.12+ active) | `tkinter`, `psutil>=5.9.0`, `pillow>=10.0.0`; primary Win32 APIs via stdlib `ctypes` (`pywin32>=306` optional fallback); optional `pycaw>=20240210` + `comtypes>=1.2.0` (WASAPI audio) & `pystray>=0.19.0` (tray)
- **Primary Entry Points:** `smart_shutdown.py`, `Smart_Shutdown.bat`
- **Runtime Artifacts:** `logs/smart_shutdown.log`, `data/smart_shutdown.lock`, `data/smart_shutdown_settings.json` (+ `.bak`), `data/smart_shutdown_history.db` (+ `-wal`/`-shm`) in source mode (`%LOCALAPPDATA%\Smart Shutdown` when compiled), Startup shortcut `Smart_Shutdown.lnk`

---

## 🗺️ 2. Pre-Mapped Directory Topology (Zero-Scan Bootstrap)

```
Smart Shutdown/ (Product: Smart Shutdown)
├── .agents/rules/                      # Mirrored canonical rules (9 active: 8 core + universal_rules.md)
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
│   ├── __init__.py                     # Package marker
│   ├── test_data_migration_and_paths.py # Path resolution, lock takeover & lossless root->data/ migration
│   ├── test_history_lifecycle_wiring.py # History persistence lifecycle & CLI wiring
│   ├── test_history_store.py           # SQLite WAL history store & log backfill
│   ├── test_history_view_ui.py         # HistoryView pagination, filtering & CSV export
│   └── test_*_cards/layout/metrics/sparklines/scrollbar.py # Dashboard & TelemetryView suites (7 files)
├── installer/                          # Inno Setup (smart_shutdown.iss), build_optimized.bat, RELEASE_v1.0.0.md
├── launchers/                          # 00..09 Windows batch presets (10 files, BOM=False, CRLF)
├── scripts/                            # 00..07 CLI scripts, preview_*.py, check-rules-health.js (11 files)
├── changes_log/                        # 5-Tier forensic audit tracking (daily/entries/master/recent_10/summary)
├── data/                               # Gitignored runtime state (history DB, settings JSON, .lock)
├── logs/                               # Gitignored runtime log outputs (smart_shutdown.log)
├── .gitattributes                      # Git EOL/binary normalization rules (BOM=False, LF)
├── .gitignore                          # Git ignore rules (data/, logs/, .fc_*.ico, build/, BOM=False, LF)
├── .gitleaksignore                     # Secret scanner suppression rules (BOM=False, LF)
├── .fc_2ee7a753.ico + desktop.ini      # Local FolderFeather icon metadata (gitignored)
├── smart_shutdown.py                   # Unified CLI & GUI entrypoint
├── Smart_Shutdown.bat                  # Direct GUI batch launcher (BOM=False, CRLF)
├── pyproject.toml                      # PEP 621 package metadata & pytest config (BOM=False, LF)
├── requirements.txt                    # Python dependency manifest (BOM=False, LF)
├── LICENSE                             # MIT License (2026 Atul Verma, BOM=False, LF)
├── README.md                           # Public repository documentation (BOM=False, LF)
├── package.json                        # Node workspace metadata ("smart-shutdown", rules:check)
├── cliff.toml                          # git-cliff changelog configuration
├── CHANGELOG.md                        # Conventional Commits changelog
└── memory.md                           # Active working memory & ecosystem state (BOM=False, LF)
```

---

## 🩺 3. Diagnostic Tracking Matrix (Universal Rule 20)

| S.No | Defect / File | Root Cause | Proposed Fix | Post-Fix Impact | Phase # | Test Gate |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 001 | `.agents/rules/` | Governance rules only global | Mirrored 8 core + 14 playbooks | Zero-drift canonical rules | Phase 1 | Parity MD5 (Pass) |
| 002 | `scripts/check-rules-health.js` | No automated rule check | Modular health checker (< 280 lines) | Deterministic npm rule gate | Phase 1 | `npm run rules:check` |
| 003 | `memory.md` | Lacked zero-scan local anchor | Root `memory.md` with topology/state | Instant zero-scan bootstrap | Phase 2 | UTF-8 BOM & Size |
| 004 | `CHANGELOG.md` | Missing UTF-8 BOM | Prepend BOM + `cliff.toml` | Rule 5 & 8 compliance | Phase 3 | BOM Check (Pass) |
| 005 | Legacy `windows_idle_detector` | Unstaged relocated deletions | Cleanly staged deletions | Clean working tree | Phase 3 | `git status` clean |
| 006 | Boot Auto-Startup / Mini-HUD | Shortcut ran legacy CLI | Targeted `--mini-hud` + expand | Topmost Mini HUD on boot | Phases 1-4 | 95 tests PASS |
| 007 | Demo Mode Hang & Banner | 30s grace > 10s demo | 2s grace, 5s reset, decoupled AI | Clean demo completion/reset | Demo Fix | 195 tests PASS |
| 008 | Combined GUI & Core Audit | Monolithic views/closer | Decoupled 6 modules + lazy barrels | Modular architecture | Phases 1-5 | 302/302 PASS |
| 009 | Product Branding & `core/gui.py` | Legacy name & 25.3 KB file | Renamed to Smart Shutdown; split `gui_widgets.py` | Clear identity & Rule 28 | Phases 1-6 | 306/306 PASS |
| 010 | Post-Rename Shortcut & Sync | Stale `.lnk`, 11 Core/GUI drifts | Regenerated `.lnk`, synced 11 files | Lockstep Core/GUI sync | Phases 1-4 | 311/311 PASS |
| 011 | Mini HUD Persistence | Default `False`, non-atomic save | `core/settings_store.py` + `fsync` + `.bak` | Reboot-resilient settings | Phases 1-4 | 337/337 PASS |
| 012 | Active/Away Status Sync | 5s `Idle` flash, hardcoded Away | Unified 5 GUI surfaces, Bugs A-E | Deterministic status parity | Phases 1-4 | 338/338 PASS |
| 013 | Startup Idle Default 3-State | Startup defaulted to `Active` | Emitted `has_user_input`, 3-state sync | Deterministic `Idle` default | QA & Gov | 346/346 PASS |
| 014 | Simulation 1-Min Default | Inherited `15m` Live timer | `simulation_timer_sec` + scoped CLI | Isolated Simulation timer | Phases 1-3 | 346/346 PASS |
| 015 | 3-State & `RUNNING` Sync | `COUNTDOWN_ACTIVE` merged in `AWAY` | Split `RUNNING` vs `Idle`/`Active`/`Away` | Clear countdown vs presence | Phases 1-3 | 346/346 PASS |
| 016 | Live 15m/60s & Sim 5m/60s | Sim `60s` & forced `10s` idle | `DEFAULT_SIMULATION_SECONDS=300`, `60s` idle | Unified Live/Sim defaults | Phases 1-3 | 346/346 PASS |
| 017 | Pre-GitHub Cleanup | Tracked caches/tests/old logs | `git rm`, `.gitignore`, compact `memory.md` | GitHub-ready clean tree | Cleanup | `rules:check` 22/22, `gitleaks` 0 |
| 018 | Git History Reset | Multi-commit old objects | Orphan `clean_root` -> `master`, `gc` | Clean single-commit `master` | Reset | `rev-list==1`, `gitleaks` 0 |
| 019 | `Smart_Shutdown.bat` | BOM error, `:menu`/`pause` | Rewrite `BOM=False`/`CRLF`, `--gui` | Direct GUI & clean CLI exit | Direct GUI | `--help` 0, `rules:check` 22/22 |
| 020 | Public Repo Polish | Stale README, EOL/settings | `README`, `.gitattributes`, untrack `.json` | Public GitHub-ready repo | Polish | `ls-files --eol`, `gitleaks` 0 |
| 021 | README Showcase & FAQ | Missing preview/FAQ/contrib | Added UI preview, FAQ, Contributing | Self-service onboarding (< 22 KB) | Docs | Anchors PASS, `rules:check` 22/22 |
| 022 | Dashboard Left Layout | `240px` gauge, `42px` pad drift | `GaugeGeometry(268)`, `36px` pills, drift guard | Balanced `268x268` + `36px` pills | Phases 1-2 | Offscreen Tk & Rule 28 PASS |
| 023 | Tactile 38px Pill Buttons | Flat `36px` lacked 3D depth | `_PillStyle`, `_render_pill_surface()`, `38px` | 3D normal/hover/pressed surfaces | Impl & QA | Offscreen Tk & pixel-diff PASS |
| 024 | Audio & Process Health Cards | 4/6 cards, drifted resets | `health_summary.py`, `coordinator_helpers.py` | 6 live health cards + synced resets | Phases 1-3 | `unittest` 15/15 PASS |
| 025 | Action Pill Height 40px | Pills rendered at `38px` | `dashboard_view.py` `height=38` -> `40` | Exact `40px` height, zero clip | Impl & QA | Offscreen Tk PASS, `rules:check` 22/22 |
| 026 | Live Metrics & 5px Scrollbar | 6 cards, no RAM/GPU/scroll | `system_metrics.py`, `slim_scrollbar.py`, 11 cards | 11 cards in `5px` scroll viewport | Cards 1-4 | `pytest`/`unittest` 28/28 PASS |
| 027 | Telemetry Tab 11 Metrics | 4 static cards, no bridge sync | `telemetry_specs.py`, `SlimScrollableFrame` | 11 scrollable cards Studio/Compact | Phases 1-4 | `pytest`/`unittest` 36/36 PASS |
| 028 | TelemetryView 11 Sparklines | Static bars on 9/11 cards | `telemetry_sparklines.py`, `push_sparklines=False` | 11 color-reactive live waveforms | Phases 1-4 | `pytest`/`unittest` 45/45 PASS |
| 029 | Multi-Thermal & Dual Sparklines (`TASK-TELEMETRY-MULTI-THERMAL-DUAL-001`) | Lacked CPU/Disk/Battery/Mobo temps, 12th Mobo card, dual pills & Trace 2 sparklines | `core/thermal_sensors.py` (`174` L), `telemetry_thermal_specs.py` (`135` L), `mobo` card (`12` total), `set_trace2_colors()`, `telemetry_temp_pills`, `_TV_SYNC_KEYS`, `test_multi_thermal_dual_sparklines.py` (`329` L) | 5-component TTL thermal telemetry + 6x2 dual-pill/dual-trace Tab 2 preserving concurrent `TASK-LIFETIME-HISTORY-001` | Cards 1-5 | Scoped `pytest`/`unittest` **43/43 PASS** (`76/78` full due to sibling), `rules:check` **22/22**, `gitleaks` **0**, `--help` **0** |
| 030 | `.agents/rules/` & `check-rules-health.js` (`TASK-SMART-SHUTDOWN-RULES-SYNC-001`) | Stale `departments_archive/`/`dept_index.md`, `22`-rule checker | Mirrored `9` (`8+1`) canonical rules (100% MD5 parity) & refactored `214` L `check-rules-health.js` (CC `<= 7`) | Zero-drift `9/9` active rules governance & 5-tier `changes_log/` sync | Phases 1-4 | `npm run rules:check` **9/9 PASS**, `node --check` 0, `gitleaks` 0 |
| 031 | Runtime `data/`, Build, Docs & Memory (`TASK-PROJECT-STRUCTURE-REORG-001`) | Root runtime DB/settings/lock pollution, broken root `build_optimized.bat` (`slim_dist.ps1`), `output/` EXE bloat, missing `pyproject.toml`, stale `.gitignore`/`README`/`memory` | Extracted `core/paths.py`, `core/instance_lock.py`, `core/data_migration.py` (`data/` runtime, `logs/` at root); moved `build_optimized.bat` -> `installer/`; dropped `output/`; added `pyproject.toml`; synced `.gitignore`, `README.md`, `memory.md`, `changes_log/` (`CHG-20261128-004`); restored `PID 10608` | Clean root, zero-loss `data/` migration (`112` DB rows), PEP 621 & Grade A+ | Phases 1-4 | `pytest`/`unittest` **88/88 PASS**, `rules:check` **9/9**, `gitleaks` **0** |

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
