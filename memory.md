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
> **Active Task ID:** `TASK-PYLHM-THERMAL-SENSOR-FIX-001` (PyLHM `SubHardware`/iGPU Flags & Native Windows NVMe/Board/Battery Thermal Probes)  
> **Authorization Token:** `AUTH-MGR-20261130-PYLHM-P4REL`  
> **Current Gate State:** `COMPLETED`  
> **Phase:** Independent 8-Battery QA (`Grade A+`), `17/17` Rules Parity, 5-Tier `changes_log/` (`CHG-20261129-002`) & Memory Sync, Ephemeral Pruning & Rule 15 Release (`COMPLETED`)  
> **Test Status:** `.venv` `pytest` **138/138** (+ `21` subtests), `.local` `unittest` **138/138**, `py_compile` & `--help` `exit 0`, `npm run rules:check` **17/17 PASS**, `gitleaks` **0** leaks (`--redact` & `--no-git`)  
> **Status:** `COMPLETED` (Live NVMe `disk_temp_c` `45-46°C`, `cpu_temp_c` `29.9°C`, `igpu_temp_c`/`battery_temp_c`/`mobo_temp_c` `None` zero fabrication, `temp_prompt/pylhm_thermal_sensor_fix/` pruned keeping `README.md`, live daemon `PID 12656` in `data/smart_shutdown.lock` & `data/`/`logs/`/`installer/` preserved)  
> **Sub Manager Heartbeat:** HEALTHY (Live daemon `PID 12656` active running `smart_shutdown.py --gui`, clean `memory.md` `< 20 KB`)

### 0.0 Completed Task: PyLHM `SubHardware`/iGPU Flags & Native Windows Thermal Probes (`TASK-PYLHM-THERMAL-SENSOR-FIX-001`)
1. **Native NVMe/SATA/Board/Battery Probes & PyLHM Upgrades (`AUTH-MGR-20261130-PYLHM-P4REL`, `CHG-20261129-002`):**
   - Core: Created `core/windows_storage_thermals.py` (`161` L; non-admin 64-bit `HANDLE` NVMe `IOCTL_STORAGE_QUERY_PROPERTY` `pid=51` + Admin SATA WMI/SMART) & `core/windows_board_battery_thermals.py` (`191` L; ACPI `is_verified_board_zone`, Battery `IOCTL_BATTERY_QUERY_INFORMATION` `BatteryTemperature=2`, CLR `SubHardware` bridge); updated `core/igpu_probe.py` (`253` L; `IsCpuEnabled=True, IsGpuEnabled=True` w/ mock fallback), `core/thermal_tier_readers.py` (`121` L; recursive `SubHardware`), & `core/thermal_sensors.py` (`152` L; `_query_native_win32` cooldowns).
   - Tests & Governance: Added `tests/test_windows_native_thermals.py` (`386` L) & aligned `tests/test_multi_thermal_dual_sparklines.py` (`350` L); repaired `.agents/rules/` to `17/17` parity (`agent_commander.md`, `qa_commander.md`), cleaned `__pycache__`/`.pytest_cache`, & pruned `temp_prompt/pylhm_thermal_sensor_fix/`.

### 0.1 Historical Certified Milestones (Concise Archive)
1. **Universal Integrated GPU (`iGPU & Temp`) Probe (`TASK-INTEGRATED-IGPU-CARD-001`, `CHG-20261129-001`):** Added `core/igpu_win32_dxgi.py` (`190` L) & `core/igpu_probe.py` (`233` L), expanded `monitoring_registry.py` (`14` monitors, `6` thermal consumers), added 12th Dashboard/13th Telemetry (`spark_igpu`)/8th Settings cards, & `tests/conftest.py` (`sys` capture); **130/130** tests, **0** `gitleaks`.
2. **Decoupled PDH Fallback & 15-Rule Parity (`TASK-THERMAL-UV-PDH-FALLBACK-001`, `CHG-20261128-008`):** Decoupled `_query_pdh()` from `wmi` (`thermal_sensors.py` `129` L), added `gc.collect()` in `wmi_com_scope()` (`windows_thermal_fallback.py` `149` L), updated thermal tests (`375` L/`338` L), synced `15/15` rules (`mcp_commander.md`), reloaded live daemon `PID 13844`; QA & `gitleaks 0` PASS.
3. **Thermal Live Readings & 14-Rule Parity (`CHG-20261128-007`):** Enabled `PyLibreHardwareMonitor`/`wmi`, extracted `windows_thermal_fallback.py` & `thermal_tier_readers.py`, added PDH/COM/PyLHM guards; **27/27** + **16/16** `pytest`, **14/14** `rules:check`, **0** `gitleaks`.
4. **Settings Live Monitoring Sub-Tab (`CHG-20261128-006`):** Added `monitoring_registry.py`, `coordinator_monitoring.py`, 3rd `📡 Monitoring` sub-tab, & `monitoring_visibility.py`; **115/115** tests, **10/10** `rules:check`, **0** `gitleaks`.
5. **Runtime Cache & Structure Reorg (`CHG-20261128-003`..`005`):** Cleaned `__pycache__`, isolated `data/` (`paths.py`/`instance_lock.py`/`data_migration.py`), moved `build_optimized.bat` -> `installer/`, added `pyproject.toml`, refactored `check-rules-health.js`; **88/88** tests, **0** `gitleaks`.
6. **Lifetime History, Thermals, Dashboard & Rename (`CHG-20261125-001`..`CHG-20261128-002`):** Added SQLite WAL `core/history/` & `HistoryView` (**78/78**), `thermal_sensors.py` + `mobo` dual-trace sparklines (**43..45 PASS**), `system_metrics.py` + `slim_scrollbar.py` (**28..36 PASS**), Live `15m`/`60s` & Sim `5m`/`60s`, `settings_store.py`, and Smart Shutdown rename (**302..346 PASS**).

---

## ⚙️ 1. Project Identity, Mission & Runtime Environment

- **Project Name:** Smart Shutdown (`smart-shutdown`)
- **Core Mission:** Autonomous Windows inactivity detection, external Antigravity IDE/AI session analysis, graceful Tkinter countdown warning overlay & Mini HUD, and safe system power management (`shutdown`, `sleep`, `hibernate`, `lock`).
- **Runtime Environment:** Windows 10/11 x64 | Python 3.10+ (`3.12+` active) | `tkinter`, `psutil>=5.9.0`, `pillow>=10.0.0`, `PyLibreHardwareMonitor>=0.2.0`, `wmi>=1.5.1`; Win32 `ctypes` (`dxgi`/`gdi32`/`pdh`/`pywin32`); optional `pycaw`, `comtypes`, `pystray`
- **Primary Entry Points:** `smart_shutdown.py`, `Smart_Shutdown.bat`
- **Runtime Artifacts:** `logs/smart_shutdown.log`, `data/smart_shutdown.lock`, `data/smart_shutdown_settings.json` (+ `.bak`), `data/smart_shutdown_history.db` (`-wal`/`-shm`) (`%LOCALAPPDATA%\Smart Shutdown` when compiled), Startup `Smart_Shutdown.lnk`

---

## 🗺️ 2. Pre-Mapped Directory Topology (Zero-Scan Bootstrap)

```
Smart Shutdown/ (Product: Smart Shutdown)
├── .agents/rules/               # Mirrored canonical rules (17 active: 8-Commander Suite, core/dept/matrix/ops, 2 blueprints + universal_rules.md)
├── assets/                      # Application & installer icon (smart_shutdown.ico)
├── core/                        # Modular backend engine & legacy dialog (44 .py files incl. history/)
│   ├── __init__.py              # Package facade & public API (DATA_DIR, APP_DIR, DEFAULT_HISTORY_FILE, IGpuProbe, monitoring SSOT)
│   ├── analyzer.py / app_closer.py / app_targets.py / audio.py / console.py / input_hook.py / killer.py / models.py / process_tree.py / transcript_sentinel.py / waiting_gate.py / win32_window.py
│   ├── config.py                # SettingsConfig (incl. monitoring_features) & core.paths / core.instance_lock re-exports
│   ├── coordinator.py / coordinator_helpers.py / coordinator_monitoring.py  # Lifecycle loop & zero-exec gating (163 L)
│   ├── data_migration.py / paths.py / instance_lock.py / settings_store.py  # Runtime data/ migration, lock & atomic fsync store
│   ├── gui.py / gui_widgets.py  # Legacy Tkinter countdown window (347 L) & extracted widget builders (131 L)
│   ├── history/                 # SQLite WAL lifetime history store & log backfill package
│   ├── igpu_probe.py / igpu_win32_dxgi.py  # Universal TTL-cached iGPU probe (253 L, IsCpuEnabled+IsGpuEnabled) & DXGI/D3DKMT/PDH bindings (190 L)
│   ├── monitor.py / monitor_power.py / shutdown.py / shutdown_dispatcher.py / startup.py / system_tray.py
│   ├── monitoring_registry.py   # SSOT 14-monitor registry (6 Required + 8 Optional) & 6 thermal consumers (127 L)
│   ├── system_metrics.py        # Gated RAM, Disk, GPU, iGPU, Thermal, Battery & Uptime (169 L)
│   ├── telemetry_collector.py   # Gated CPU/Net/Disk/Audio/Tree/System/GPU/iGPU/Thermal collector (194 L)
│   └── thermal_sensors.py (152 L) / thermal_tier_readers.py (121 L) / windows_thermal_fallback.py / windows_storage_thermals.py (161 L) / windows_board_battery_thermals.py (191 L)  # PyLHM SubHardware + native NVMe/SATA/ACPI/Battery probes
├── gui/                         # Unified Fluent Dark Tkinter App & Mini HUD (39 .py files; 30 in components/)
│   ├── __init__.py / app_event_bridge.py / app_event_handlers.py / countdown_overlay.py / settings_window.py / theme.py / unified_app.py (304 L)
│   ├── components/              # 30 UI components (12 Dashboard health cards, 13 Telemetry cards + spark_igpu, 4x2 Optional Settings, visibility reflow)
│   └── dialogs/                 # __init__.py, close_confirm_dialog.py
├── tests/                       # 19 .py files: conftest.py, test_igpu_probe_and_cards.py, test_windows_native_thermals.py (386 L), history/monitoring/Tk suites
├── installer/ / launchers/ / scripts/ / changes_log/  # Inno Setup + build_optimized.bat, 10 .bat presets, 11 scripts, 5-tier audit logs
├── data/ / logs/                # Gitignored runtime state (DB, settings, .lock) & logs
├── .gitattributes / .gitignore / .gitleaksignore / .fc_2ee7a753.ico + desktop.ini
└── smart_shutdown.py / Smart_Shutdown.bat / pyproject.toml / requirements.txt / LICENSE / README.md / package.json / cliff.toml / CHANGELOG.md / memory.md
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
| 036 | Integrated iGPU (`iGPU & Temp`) & `conftest` (`CHG-20261129-001`) | Dedicated `GpuProbe` missed iGPUs, CPU-temp leak risk, `FDCapture` `tcl86t.dll` crash | `igpu_win32_dxgi.py`, `igpu_probe.py`, `14`-monitor registry (`6+8`), `12` Dash/`13` Tel cards, `conftest.py` (`sys` cap) | Live vendor-agnostic iGPU (`0` CPU-temp leak), 7-row Studio, `0` `TclError` | Phases 1–4 | `pytest` **130/130** (+21 sub), `unittest` **130/130**, `15/15` `rules:check`, `gitleaks` **0** |
| 037 | PyLHM `SubHardware`/iGPU & Native Windows Thermals (`CHG-20261129-002`) | Missing `IsCpuEnabled` for Intel iGPU, skipped `SubHardware`, no non-admin NVMe/Board/Battery IOCTLs | `windows_storage_thermals.py`, `windows_board_battery_thermals.py`, `IsCpuEnabled+IsGpuEnabled`, recursive `SubHardware`, `_query_native_win32`, `test_windows_native_thermals.py`, `17/17` rules parity | Live NVMe `45-46°C`, CPU `29.9°C`, unsupported `None` (zero fabrication), `17/17` rules | Phases 1–4 | `pytest` **138/138** (+21 sub), `unittest` **138/138**, `17/17` `rules:check`, `gitleaks` **0** |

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
