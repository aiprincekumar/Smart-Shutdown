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
> **Active Task ID:** `TASK-LIFETIME-HISTORY-001` (Lifetime History Persistence & History Tab UI/Bridge Integration)
> **Authorization Token:** `AUTH-MGR-20261127-HISTORY-P4REL`
> **Current Gate State:** `COMPLETED`
> **Phase:** Phase 4B Post-QA Release, 5-Tier changes_log, Memory Sync & Rule 15 Commit (COMPLETED)
> **Test Status:** `pytest` 78/78 + 8 subtests and unittest PASSED | `rules:check` 22/22 | `gitleaks` 0
> **Status:** COMPLETED (Live daemon PID 2840, smart_shutdown_history.db, and installer/RELEASE_v1.0.0.md preserved)
> **Status:** COMPLETED (Live daemon PID 2840, smart_shutdown_history.db, and installer/RELEASE_v1.0.0.md preserved)

## 🚦 0. Live Agent State & Stateful Handoff Ledger (Decision Gate State Machine)

> **Document Type:** Live Dynamic Execution State Machine Ledger  
> **Active Project:** `Smart Shutdown` (Workspace path: `c:\Users\Atul Verma\Desktop\Smart Shutdown`)  
> **Active Task ID:** `TASK-LIFETIME-HISTORY-001` (Lifetime History Persistence & History Tab UI/Bridge Integration)  
> **Authorization Token:** `AUTH-MGR-20261127-HISTORY-P4REL`  
> **Current Gate State:** `COMPLETED`  
> **Phase:** Phase 4B Post-QA Release, 5-Tier changes_log, Memory Sync & Rule 15 Commit (`COMPLETED`)  
> **Test Status:** `pytest` 78/78 + 8 subtests and `unittest` PASSED | `rules:check` 22/22 | `gitleaks` 0  
> **Status:** `COMPLETED` (Live daemon `PID 2840`, `smart_shutdown_history.db`, and `installer/RELEASE_v1.0.0.md` preserved)  
> **Sub Manager Heartbeat:** HEALTHY (Live daemon `PID 2840` & `installer/RELEASE_v1.0.0.md` preserved)

### 0.0 Current Active Task: Lifetime History Persistence & History Tab UI/Bridge Integration (`TASK-LIFETIME-HISTORY-001`)
1. **SQLite WAL Lifetime History Persistence, Automatic Log Backfill & Paginated HistoryView (`AUTH-MGR-20261127-HISTORY-P4REL`, `CHG-20261128-002`):**
   - **Backend Core:** Added `core/history/` (`__init__.py`, `models.py`, `events.py`, `store.py`, `log_importer.py`) with SQLite WAL journaling, thread-safe connection pool, automated log parsing & backfill from `logs/smart_shutdown.log`.
   - **UI & Bridge Integration:** Added `gui/components/history_cards.py`, `history_presenter.py`, and refactored `history_view.py` with pagination controls, filter buttons, event stream rendering, and real-time bridge sync in `gui/app_event_bridge.py` & `gui/unified_app.py`.
   - **Test Suites & Certification:** Added 10 robust test suites (`tests/test_history_store.py`, `test_history_view_ui.py`, `test_history_lifecycle_wiring.py`). Certified Grade A+ by Independent Level 4 QA (`815f86a1`, `78/78` pytest + 8 subtests, `78/78` unittest, `22/22` rules:check, `0` gitleaks).

### 0.1 Historical Certified Milestones (Concise Archive)
1. **Smart Shutdown TelemetryView Multi-Component Thermal Sensors, Dual Pills & Dual-Trace Sparklines (`TASK-TELEMETRY-MULTI-THERMAL-DUAL-001` / `AUTH-MGR-20261128-THERMAL-DUAL-001-C1..C5`, `CHG-20261128-001`):**
   - Added `core/thermal_sensors.py` (`174` L; `THERMAL_KEYS`, 3-tier `PyLibreHardwareMonitor` -> `WMI` -> `psutil` TTL-cached `ThermalProbe`), merged into `core/system_metrics.py` & `core/telemetry_collector.py`.
   - Added zero-Tk `gui/components/telemetry_thermal_specs.py`, 12th `mobo` card in `telemetry_specs.py`, dual-trace `telemetry_sparklines.py`, and `telemetry_view.py` 6x2 grid + temp pills.
   - Certified **43/43** scoped tests, `rules:check` **22/22**, `gitleaks` **0**.
2. **TelemetryView 11-Card Live Sparklines (`TASK-TELEMETRY-11-SPARKLINES-001`, `82c7063`):** Added `CanvasSparkline.set_colors()`, `telemetry_sparklines.py`, 11-card sparklines, `push_sparklines=False` gating, & `test_telemetry_11_sparklines.py` (**45/45 PASS**, `CHG-20261126-016`).
3. **Telemetry Tab 11 Metrics (`TASK-TELEMETRY-TAB-11-METRICS-001`):** Added `telemetry_specs.py`, `SlimScrollableFrame` in `telemetry_view.py`, & `test_telemetry_view_11_cards.py` (**36/36 PASS**, `CHG-20261126-015`).
4. **Live System Metrics & 5px Scrollbar (`TASK-DASHBOARD-LIVE-METRICS-SCROLLBAR-001`, `eeef488`):** Added `core/system_metrics.py`, `health_system_cards.py`, `slim_scrollbar.py`, 11 health cards in `dashboard_view.py` (**28/28 PASS**, `CHG-20261126-014`).
5. **Action Pill Height 40px & Audio/Process Cards (`1ec082f`, `0a61fe3`, `CHG-20261126-012`/`013`):** Set 6 action pills `height=40`, extracted `health_summary.py`, `coordinator_helpers.py`, `app_event_handlers.py` (**15/15 PASS**).
6. **Tactile 38px Pills, Left Layout & Repo Polish (`9446380`, `06c4075`, `b48839f`, `7c6733b`, `f590b64`, `631452b`):** `PillButton` 3D bevel, `268x268` gauge, `README.md`, `Smart_Shutdown.bat` `--gui`, clean history reset (`CHG-20261126-005`..`011`).
7. **Timing, 3-State, Persistence & Rename (`CHG-20261126-001`..`004`, `CHG-20261125-001`..`005`):** Live `15m`/`60s`, Sim `5m`/`60s`, `RUNNING` vs `Idle`/`Active`/`Away`, `core/settings_store.py`, Smart Shutdown rename & audit (**302..346 PASS**).
---

---

## ⚙️ 1. Project Identity, Mission & Runtime Environment

- **Project Name:** Smart Shutdown (`smart-shutdown`)
- **Core Mission:** Autonomous Windows inactivity detection, external Antigravity IDE/AI session analysis, graceful Tkinter countdown warning overlay & Mini HUD, and safe system power management (`shutdown`, `sleep`, `hibernate`, `lock`) for unattended workstations.
- **Runtime Environment:** Windows 10/11 x64 | Python 3.10+ (3.12+ active) | `tkinter`, `psutil>=5.9.0`, `pillow>=10.0.0`; primary Win32 APIs via stdlib `ctypes` (`pywin32>=306` optional fallback); optional `pycaw>=20240210` + `comtypes>=1.2.0` (WASAPI audio) & `pystray>=0.19.0` (tray)
- **Primary Entry Points:** `smart_shutdown.py`, `Smart_Shutdown.bat`
- **Runtime Artifacts:** `logs/smart_shutdown.log`, `smart_shutdown.lock`, `smart_shutdown_settings.json` (gitignored local config), Startup shortcut `Smart_Shutdown.lnk`

---

## 🗺️ 2. Pre-Mapped Directory Topology (Zero-Scan Bootstrap)

```
Smart Shutdown/ (Product: Smart Shutdown)
├── .agents/rules/                      # Mirrored canonical rules (8 core + 14 departments_archive/)
├── core/                               # Modular backend engine & legacy countdown dialog (28 files)
│   ├── __init__.py                     # Package exports & public API
│   ├── analyzer.py                     # External Antigravity session analyzer & idle evaluator
│   ├── app_closer.py                   # Safe multi-tier application closer
│   ├── app_targets.py                  # Critical OS whitelist & user app targets
│   ├── audio.py                        # WASAPI audio endpoint session poller
│   ├── config.py                       # Global paths, logger ("SmartShutdown"), settings persistence
│   ├── console.py                      # Windows console window hiding utility
│   ├── coordinator.py                  # Master state machine & background monitoring loop
│   ├── coordinator_helpers.py          # Extracted coordinator state/telemetry/blocker helpers
│   ├── gui.py                          # Legacy Tkinter countdown window (347 lines, < 24 KB)
│   ├── gui_widgets.py                  # Extracted legacy GUI widget builders (131 lines)
│   ├── input_hook.py                   # Real-time physical keyboard/mouse activity tracker
│   ├── killer.py                       # Graceful & force process termination routines
│   ├── models.py                       # LifecycleState, TargetMode, AntiGravityAIState, TelemetryEvent
│   ├── monitor.py                      # Headless polling & state machine loop
│   ├── monitor_power.py                # Win32 DPMS display power toggle
│   ├── process_tree.py                 # Process tree inspection & descendant safety
│   ├── settings_store.py               # Atomic JSON persistence, fsync, .json.bak recovery
│   ├── shutdown.py                     # Windows shutdown/abort wrapper
│   ├── shutdown_dispatcher.py          # Multi-action power dispatcher (shutdown/sleep/hibernate/lock)
│   ├── startup.py                      # Windows Startup shortcut manager (Smart_Shutdown.lnk)
│   ├── system_metrics.py               # Live RAM, SystemDrive Disk, cached GPU/Thermal, Battery & Uptime (158 L)
│   ├── system_tray.py                  # Detached pystray system tray controller
│   ├── telemetry_collector.py          # Live CPU/Net/Disk/Audio/Process/System/Thermal collector (172 L)
│   ├── thermal_sensors.py              # TTL-cached 5-component thermal probe (PyLHM/WMI/psutil, 174 L)
│   ├── transcript_sentinel.py          # External Antigravity transcript watcher
│   ├── waiting_gate.py                 # User prompt / subagent waiting gate evaluator
│   └── win32_window.py                 # Win32 window enumeration & graceful close helpers
├── gui/                                # Unified Fluent Dark Tkinter Desktop App & Mini HUD (32 files)
│   ├── __init__.py                     # PEP 562 lazy barrel exports
│   ├── app_event_bridge.py             # Extracted coordinator-to-GUI event bridge
│   ├── app_event_handlers.py           # Extracted coordinator event handlers & state sync
│   ├── countdown_overlay.py            # Pre-shutdown countdown overlay
│   ├── settings_window.py              # Standalone settings window wrapper
│   ├── theme.py                        # Fluent Dark color & font tokens
│   ├── unified_app.py                  # Master window orchestrator (UnifiedSentinelApp)
│   ├── components/                     # 25 UI components (incl. health_summary.py, health_system_cards.py, slim_scrollbar.py, telemetry_specs.py, telemetry_sparklines.py, telemetry_thermal_specs.py)
│   └── dialogs/                        # __init__.py, close_confirm_dialog.py
├── tests/                              # Unit & offscreen Tk layout verification suite (incl. 7 telemetry/dashboard suites)
│   ├── __init__.py                     # Package marker
│   ├── test_dashboard_health_cards.py  # 11 health cards, pure formatters, bridge sync, Rule 28/BOM (396 L)
│   ├── test_dashboard_health_layout.py # Offscreen Tk 780x520 & 720x500: 11 cards + 40px pills + 5px scrollbar (193 L)
│   ├── test_multi_thermal_dual_sparklines.py # 5-component thermals, dual pills, dual-trace sparklines & 6x2 TelemetryView (329 L)
│   ├── test_slim_scrollbar_and_dashboard_cards.py # SlimScrollableFrame, mousewheel & 11-card viewport (210 L)
│   ├── test_system_metrics_and_cards.py # Live RAM/Disk/GPU/Battery/Uptime & system card formatters (292 L)
│   ├── test_telemetry_11_sparklines.py # 11/12 CanvasSparkline waveforms, trigger guards & anti-double-push (329 L)
│   └── test_telemetry_view_11_cards.py # Tab 2 TelemetryView 12 cards, scroll, aliases & bridge sync (331 L)
├── launchers/                          # 00..09 Windows batch presets (10 files, BOM=False, CRLF)
├── scripts/                            # 00..07 CLI scripts, preview_*.py, check-rules-health.js (11 files)
├── changes_log/                        # 5-Tier forensic audit tracking (daily/entries/master/recent_10/summary)
├── logs/                               # Runtime log outputs (smart_shutdown.log)
├── .gitattributes                      # Git EOL/binary normalization rules (BOM=False, LF)
├── .gitignore                          # Git ignore rules (BOM=False, LF)
├── .gitleaksignore                     # Secret scanner suppression rules (BOM=False, LF)
├── smart_shutdown.py                   # Unified CLI & GUI entrypoint
├── Smart_Shutdown.bat                  # Direct GUI batch launcher (BOM=False, CRLF)
├── smart_shutdown_settings.json        # Persisted runtime settings (gitignored local config)
├── requirements.txt                    # Python dependency manifest (BOM=False, LF)
├── LICENSE                             # MIT License (2026 Atul Verma, BOM=False, LF)
├── README.md                           # Public repository documentation (BOM=False, LF)
├── package.json                        # Node workspace metadata ("smart-shutdown", rules:check)
├── cliff.toml                          # git-cliff changelog configuration
├── CHANGELOG.md                        # Conventional Commits changelog
└── memory.md                           # Active working memory & ecosystem state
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
