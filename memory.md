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
> **Active Task ID:** `TASK-THERMAL-UV-PDH-FALLBACK-001` (Decoupled PDH Thermal Fallback, COM Cleanup Guard, `uv` Daemon Reload & 15-Rule Parity)  
> **Authorization Token:** `AUTH-MGR-20261128-THERMAL-UV-PDH-REL`  
> **Current Gate State:** `COMPLETED`  
> **Phase:** Live Process Reload, 15-Rule Parity, Memory/Changes Sync & Isolated Local Micro-Commit (`COMPLETED` — Certified Grade A+)  
> **Test Status:** QA (`3e94b9ff`) functional, dual-interpreter E2E (`uv` + `.venv`), `gitleaks` (`0`), & Rule 28 AST checks PASS; `npm run rules:check` **15/15 PASS** (`exit 0`); `gitleaks` **0** leaks (`--redact` & `--no-git`)  
> **Status:** `COMPLETED` (Stale `PID 3988` replaced by live daemon `PID 13844` in `data/smart_shutdown.lock`; `data/`, `logs/`, `installer/`, & `temp_prompt/README.md` preserved)  
> **Sub Manager Heartbeat:** HEALTHY (Live daemon `PID 13844` active running `smart_shutdown.py --gui`, clean `memory.md` `< 20 KB`)

### 0.0 Completed Task: Decoupled PDH Thermal Fallback, COM Guard & 15-Rule Parity (`TASK-THERMAL-UV-PDH-FALLBACK-001`)
1. **PDH Decoupling, COM GC Cleanup, Live Daemon Reload & 15-Rule Parity (`AUTH-MGR-20261128-THERMAL-UV-PDH-REL`, `CHG-20261128-008`):**
   - Decoupled `_query_pdh()` from `wmi` import inside `core/thermal_sensors.py` (`129` L; added `_merge_thermal_src()`, narrowed `wmi` import inside `wmi_com_scope()`, and gated PDH skip when `cpu_temp_c` is already populated) and added `gc.collect()` before `CoUninitialize()` in `wmi_com_scope()` (`core/windows_thermal_fallback.py`, `149` L).
   - Updated `tests/test_windows_thermal_fallback.py` (`375` L) & `tests/test_multi_thermal_dual_sparklines.py` (`338` L; `_assert_zero_tk_and_self_ast()`); synced `.agents/rules/` to **15/15** canonical rules (incl. `mcp_commander.md`) via `check-rules-health.js --fix`.
   - Replaced stale daemon `PID 3988` with live `PID 13844` (`smart_shutdown.py --gui`), updated `memory.md` (`S.No 035`, `< 20 KB`), global `memory.md`, & 5-tier `changes_log/`, and committed locally via isolated `GIT_INDEX_FILE`.

### 0.1 Historical Certified Milestones (Concise Archive)
1. **Thermal Live Readings & 14-Rule Parity (`TASK-THERMAL-LIVE-READINGS-001`, `CHG-20261128-007`):** Enabled `PyLibreHardwareMonitor`/`wmi`, extracted `windows_thermal_fallback.py` & `thermal_tier_readers.py`, added PDH/COM/PyLHM guards; **27/27** + **16/16** `pytest`, **14/14** `rules:check`, **0** `gitleaks`.
2. **Settings Live Monitoring Sub-Tab (`TASK-SETTINGS-LIVE-MONITORING-001`, `CHG-20261128-006`):** Added `monitoring_registry.py` (13 monitors), `coordinator_monitoring.py`, 3rd `📡 Monitoring` sub-tab, & `monitoring_visibility.py`; **115/115** tests, **10/10** `rules:check`, **0** `gitleaks`.
3. **Runtime Cache & Structure Reorg (`CHG-20261128-003`..`005`):** Cleaned `__pycache__`, extracted `paths.py`/`instance_lock.py`/`data_migration.py` (`data/`), moved `build_optimized.bat` -> `installer/`, added `pyproject.toml`, refactored `check-rules-health.js`; **88/88** tests, **0** `gitleaks`.
4. **Lifetime History & HistoryView (`TASK-LIFETIME-HISTORY-001`, `CHG-20261128-002`):** Added SQLite WAL `core/history/`, log backfill, `HistoryView` UI, and 10 `test_history_*.py` suites; **78/78** tests, **22/22** `rules:check`, Grade A+.
5. **Thermal Sensors, Sparklines & 11-Metric Telemetry (`CHG-20261128-001`, `CHG-20261126-015`/`016`):** Added `thermal_sensors.py`, `telemetry_thermal_specs.py`, 12th `mobo` card, dual-trace `telemetry_sparklines.py`, & `telemetry_specs.py` (**43/43**..**45/45** PASS).
6. **Dashboard Health Cards, Scrollbar & Tactile UI (`CHG-20261126-005`..`014`):** Added `system_metrics.py`, `health_summary.py`, `health_system_cards.py`, `slim_scrollbar.py`, 11 health cards, `40px` pills, `268x268` gauge, `README.md`, & `--gui` `.bat`.
7. **Timing, 3-State, Persistence & Rename (`CHG-20261125-001`..`005`, `CHG-20261126-001`..`004`):** Aligned Live `15m`/`60s` & Sim `5m`/`60s`, `RUNNING` vs `Idle`/`Active`/`Away`, `settings_store.py`, Smart Shutdown rename & health audit (**302..346 PASS**).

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
├── .agents/rules/                      # Mirrored canonical rules (15 active: 6-Commander Suite, core/dept/matrix/ops, 2 blueprints + universal_rules.md)
├── assets/                             # Application & installer icon (smart_shutdown.ico)
├── core/                               # Modular backend engine & legacy countdown dialog (38 .py files incl. history/)
│   ├── __init__.py                     # Package exports & public API (DATA_DIR, APP_DIR, DEFAULT_HISTORY_FILE, monitoring SSOT)
│   ├── analyzer.py                     # External Antigravity session analyzer & idle evaluator
│   ├── app_closer.py                   # Safe multi-tier application closer
│   ├── app_targets.py                  # Critical OS whitelist & user app targets
│   ├── audio.py                        # WASAPI audio endpoint session poller
│   ├── config.py                       # SettingsConfig (incl. monitoring_features) & core.paths / core.instance_lock re-exports
│   ├── console.py                      # Windows console window hiding utility
│   ├── coordinator.py                  # Master state machine & background monitoring loop
│   ├── coordinator_helpers.py          # Extracted coordinator state/telemetry/blocker helpers
│   ├── coordinator_monitoring.py       # Zero-execution monitor gating & blocker/telemetry filter helpers (134 L)
│   ├── data_migration.py               # Lossless SQLite WAL & JSON settings migration into data/
│   ├── gui.py / gui_widgets.py         # Legacy Tkinter countdown window (347 L) & extracted widget builders (131 L)
│   ├── history/                        # SQLite WAL lifetime history store & log backfill package
│   ├── input_hook.py                   # Real-time physical keyboard/mouse activity tracker
│   ├── instance_lock.py                # Win32 Toolhelp32 hierarchy & single-instance lock (data/ + legacy root)
│   ├── killer.py                       # Graceful & force process termination routines
│   ├── models.py                       # LifecycleState, TargetMode, AntiGravityAIState, TelemetryEvent
│   ├── monitor.py / monitor_power.py   # Headless polling loop & Win32 DPMS display power toggle
│   ├── monitoring_registry.py          # SSOT 13-monitor registry (6 Required + 7 Optional) & normalization (124 L)
│   ├── paths.py                        # Source (data/, logs/) & compiled (%LOCALAPPDATA%) path constants
│   ├── process_tree.py                 # Process tree inspection & descendant safety
│   ├── settings_store.py               # Atomic JSON persistence, fsync, .json.bak recovery
│   ├── shutdown.py / shutdown_dispatcher.py # Windows shutdown/abort & multi-action power dispatcher
│   ├── startup.py                      # Windows Startup shortcut manager (Smart_Shutdown.lnk)
│   ├── system_metrics.py               # Gated RAM, SystemDrive Disk, cached GPU/Thermal, Battery & Uptime
│   ├── system_tray.py                  # Detached pystray system tray controller
│   ├── telemetry_collector.py          # Gated CPU/Net/Disk/Audio/Process/System/Thermal collector
│   ├── thermal_sensors.py              # TTL-cached 5-component thermal probe (PyLHM/WMI/PDH/psutil, 129 L)
│   ├── thermal_tier_readers.py         # Stateless thermal rules & WMI/PyLHM helpers (110 L)
│   ├── transcript_sentinel.py          # External Antigravity transcript watcher
│   ├── waiting_gate.py                 # User prompt / subagent waiting gate evaluator
│   ├── win32_window.py                 # Win32 window enumeration & graceful close helpers
│   └── windows_thermal_fallback.py     # Non-admin Windows PDH thermal fallback, COM GC scope & PyLHM guards (149 L)
├── gui/                                # Unified Fluent Dark Tkinter App & Mini HUD (39 .py files; 30 in components/)
│   ├── __init__.py                     # PEP 562 lazy barrel exports
│   ├── app_event_bridge.py             # Extracted coordinator-to-GUI event bridge
│   ├── app_event_handlers.py           # Extracted coordinator event handlers & state sync
│   ├── countdown_overlay.py            # Pre-shutdown countdown overlay
│   ├── settings_window.py              # Standalone settings window wrapper
│   ├── theme.py                        # Fluent Dark color & font tokens
│   ├── unified_app.py                  # Master window orchestrator (UnifiedSentinelApp)
│   ├── components/                     # 30 UI components (health, telemetry, history, monitoring_visibility, settings_card_builders, settings_monitoring_grid, slim_scrollbar, sparklines)
│   └── dialogs/                        # __init__.py, close_confirm_dialog.py
├── tests/                              # Unit, migration, history, monitoring & offscreen Tk suites (15 .py files; +test_monitoring_config_and_backend_gating.py, test_settings_monitoring_tab.py, test_monitoring_end_to_end_gating.py)
├── installer/                          # Inno Setup (smart_shutdown.iss), build_optimized.bat, RELEASE_v1.0.0.md
├── launchers/                          # 00..09 Windows batch presets (10 files, BOM=False, CRLF)
├── scripts/                            # 00..07 CLI scripts, preview_*.py, check-rules-health.js (11 files)
├── changes_log/                        # 5-Tier forensic audit tracking (daily/entries/master/recent_10/summary)
├── data/ / logs/                       # Gitignored runtime state (history DB, settings, .lock) & logs
├── .gitattributes / .gitignore / .gitleaksignore  # Git EOL, ignore & secret scanner configs (BOM=False, LF)
├── .fc_2ee7a753.ico + desktop.ini      # Local FolderFeather icon metadata (gitignored)
├── smart_shutdown.py / Smart_Shutdown.bat         # Unified CLI & GUI entrypoints
└── pyproject.toml / requirements.txt / LICENSE / README.md / package.json / cliff.toml / CHANGELOG.md / memory.md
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
| 029 | Multi-Thermal & Dual Sparklines | Lacked component temps, `mobo`, dual pills/Trace 2 | `thermal_sensors.py`, `telemetry_thermal_specs.py`, `mobo`, Trace-2 & temp pills | 5-component TTL thermals + 6x2 Tab 2 | Cards 1-5 | Scoped **43/43 PASS**, `rules:check` **22/22**, `gitleaks` **0** |
| 030 | Rules Sync & Health Script | Stale `dept_index.md`, `22`-rule check | Mirrored `9` (`8+1`) rules & refactored `check-rules-health.js` (`214` L) | Zero-drift `9/9` governance | Phases 1-4 | `rules:check` **9/9 PASS**, `node --check` 0, `gitleaks` 0 |
| 031 | Runtime `data/`, Build & Docs | Root DB/settings/lock, broken `.bat` | `paths.py`/`instance_lock.py`/`data_migration.py`; `installer/`; `pyproject.toml` | Clean root, lossless `data/` (`112` rows) | Phases 1-4 | `pytest`/`unittest` **88/88 PASS**, `rules:check` **9/9**, `gitleaks` **0** |
| 032 | Runtime Cache & `slash_commander` | `__pycache__` dirs, missing `slash_commander.md` | Cleaned `8/8` `__pycache__` + `.pytest_cache`; `check-rules-health.js --fix` (`10/10`) | Clean tree, `10/10` rules, `PID 9080` live | Cleanup & Rel | `rules:check` **10/10 PASS**, `pytest`/`unittest` **88/88**, `gitleaks` **0** |
| 033 | Live Monitoring Settings Sub-Tab (`TASK-SETTINGS-LIVE-MONITORING-001`) | Unconditional backend probes, no Monitoring sub-tab, static cards/AI pills | `monitoring_registry.py`, `coordinator_monitoring.py`, `monitoring_visibility.py`, `settings_{card_builders,monitoring_grid}.py`, gated collectors/views/AI pills | 13 categorized monitors, zero-exec bypass, dual-surface reflow, Grade A+ | Phases 1-4 | `pytest` **115/115** (+19 subtests), `unittest` **115/115**, `rules:check` **10/10**, `gitleaks` **0** |
| 034 | Thermal Live Readings & 14-Rule Parity (`CHG-20261128-007`) | Non-admin PyLHM ZLibNative crash, missing WMI COM/PDH fallback, stale 10-rule list | `requirements.txt`, `windows_thermal_fallback.py`, `thermal_tier_readers.py`, `thermal_sensors.py`, `test_windows_thermal_fallback.py`, `check-rules-health.js` | Live `29.9°C`/`'🌡 30°C'`, non-admin PDH + safe PyLHM, `14/14` rules parity | Phases 1-3 & Rel | `27/27` + `16/16` `pytest`, `14/14` `rules:check`, `gitleaks` **0** |
| 035 | Decoupled PDH Fallback, COM GC & 15-Rule Parity (`CHG-20261128-008`) | PDH coupled to `wmi` import, COM uninit w/o `gc.collect()`, stale `PID 3988` & missing `mcp_commander.md` | `_query_pdh()` & `_merge_thermal_src()`, `gc.collect()` in `wmi_com_scope()`, `check-rules-health.js --fix`, daemon reload `PID 13844` | `uv`/`.venv` PDH fallback without `wmi`, safe COM teardown, `15/15` rules | QA & Rel | QA (`3e94b9ff`) PASS, `15/15` `rules:check`, `gitleaks` **0** |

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
