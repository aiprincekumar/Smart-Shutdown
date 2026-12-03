# Smart Shutdown - Project Memory Dossier

> **Document Type:** Active Project Working Memory & Architectural State Manifest (Universal Rule 21 & 23)  
> **Project Scope:** Smart Shutdown (`smart-shutdown` / `smart_shutdown`) - Intelligent Windows Power & Inactivity Daemon  
> **Target Path:** [`memory.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/memory.md)  
> **Primary Developer:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)  
> **Constitutional Anchors:** [`foundation_core.md`](file:///.agents/rules/foundation_core.md) | [`rules_navigator.md`](file:///.agents/rules/rules_navigator.md) | [`dynamic_departments_matrix.md`](file:///.agents/rules/dynamic_departments_matrix.md)

---

## 🚦 0. Live Agent State & Stateful Handoff Ledger (Decision Gate State Machine)

> **Document Type:** Live Dynamic Execution State Machine Ledger  
> **Active Project:** `Smart Shutdown` (`c:\Users\Atul Verma\Desktop\Smart Shutdown`)  
> **Active Task ID:** `TASK-BUILD-EXE-GITHUB-RELEASE-001` (`v1.1.0` Nuitka EXE, Inno Setup 6 & GitHub Release)  
> **Authorization Token:** `AUTH-MGR-20261204-REL110-QA`  
> **Current Gate State:** `COMPLETED`  
> **Phase:** Independent QA (`GRADE_A_PLUS`, `AUTH-MGR-20261204-REL110-QA`), `13/13` `rules:check`, 5-Tier `changes_log/` (`CHG-20261204-001`), Dual `memory.md` (`S.No 045`) & `temp_prompt/` Prune  
> **Test Status:** `211/211` `pytest` (+41 sub, `58.90s`), `211/211` `unittest` (`55.062s`, `0` skips/errors), `SmartShutdown.exe --help`/`py_compile`/`--help` `0`, `13/13` `rules:check`, `0` `gitleaks`  
> **Status:** `COMPLETED` (`v1.1.0` live on GitHub; `temp_prompt/build_exe_and_github_release/` pruned keeping `README.md`; `output/*.exe`/`dist/`/`data/`/`PID 2844` intact)  
> **Sub Manager Heartbeat:** HEALTHY (`SmartShutdown.exe` `55.38 MB`, `Setup_Smart_Shutdown_v1.1.0.exe` `24.71 MB` `SHA256:7CC6...D4923`, GitHub Release `v1.1.0` HTTP `200`, `211/211` PASS, `memory.md` `< 20 KB`)

### 0.0 Completed Task: `v1.1.0` EXE Build, Inno Setup & GitHub Release (`TASK-BUILD-EXE-GITHUB-RELEASE-001`)
1. **Packaging, Release Tag & Binaries (`c5f0a1c`, `v1.1.0`, `CHG-20261204-001`):**
   - Verified `1.1.0` metadata (`pyproject.toml`, `package.json`, `installer/smart_shutdown.iss`, `README.md` `30/30` links, `CHANGELOG.md` `BOM=True` via `git-cliff`, `installer/RELEASE_v1.1.0.md`, `.gitleaksignore`), hardened `build_optimized.bat` (`.venv` + `.ico` + `PyLibreHardwareMonitorLib\dll`), Nuitka `SmartShutdown.exe` (`58,074,624` B / `55.38 MB`, `--help` `0`), Inno `Setup_Smart_Shutdown_v1.1.0.exe` (`25,914,513` B / `24.71 MB`, SHA-256 `7CC63651E8A32BC98029BD58BA137D85054CC6DF37D681225E918061C87D4923`), & live [GitHub Release `v1.1.0`](https://github.com/aiprincekumar/Smart-Shutdown/releases/tag/v1.1.0) (`HTTP 200`, byte-matched).
2. **Independent 8-Battery QA, Pruning & Governance Sync (`AUTH-MGR-20261204-REL110-QA`):**
   - Certified `GRADE_A_PLUS` (`211/211` `pytest`/`unittest`, `13/13` `rules:check`, `0` `gitleaks`), pruned `temp_prompt/build_exe_and_github_release/` (keeping `README.md`) & test caches, and synced `CHG-20261204-001` + dual `memory.md` (`S.No 045`).

### 0.1 Historical Certified Milestones (Concise Archive)
1. **Dashboard Dynamic Action & `Interface` (`CHG-20261203-002`):** `dashboard_actions.py` (`162` L), `dashboard_action_bridge.py` (`139` L), `settings_interface_grid.py` (`105` L), `SUBTABS` `6`, Tray DPMS isolated, `SettingsDeck` synced; **211/211**, **0** `gitleaks`.
2. **ModernSlider Default Marker (`CHG-20261203-001`):** `SLIDER_DEFAULT_MARKER*` (`102` L), `SliderSpec.default_value`/`_draw_default_marker()`/`4px` guard (`459` L), 17-slider parity, `test_modern_slider_default_marker.py`; **201/201**, **0** `gitleaks`.
3. **Window Close & Win32 Tray (`CHG-20261202-005`):** `Win32TrayIcon` (`236` L), `_make_pystray_action`, `tray_lifecycle.py` (`133` L; clean exit on `False`), `set_close_tooltip`, `test_window_close_and_tray_regression.py`; **197/197**, **0** `gitleaks`.
4. **Settings Sliders UI/UX (`CHG-20261202-004`):** `SLIDER_*` tokens, `ModernSlider` + `_SyncedScale`, pill badges & dimming across 17 sliders, `test_settings_sliders_ux.py`; **184/184** (+32 sub), **0** `gitleaks`.
5. **Settings E2E Audit (`CHG-20261202-003`):** `match_app_target()`, `_ai_recheck_due()`, grace clamp, clone/rollback, `dock_to_tray()`, `"Hybrid ({m}m)"`, `3600s`/`10000` caps, `✕`/`<Escape>`, dirty `*`; **174/174** (+30 sub), **0** `gitleaks`.
6. **Settings Tab UX (`CHG-20261202-002`):** Surfaced 4 fields + `"Demo (10s)"`, `SlimScrollableFrame`, search/reset fixes, `test_settings_tab_ux.py`, `13/13` rules; **164/164** (+21 sub), **0** `gitleaks`.
7. **SQLite `v2` History (`CHG-20261202-001`):** 5 tables + `VIEW`, `368` rows `ok`, lossless `log_importer`/`parsers`, `dispatch.py` & `history_bridge.py`; **157/157**, **0** `gitleaks`.
8. **PyLHM & Native Thermals (`CHG-20261129-002`):** `windows_{storage,board_battery}_thermals.py`, `igpu_probe.py`, `thermal_tier_readers.py`, `test_windows_native_thermals.py`; **138/138**, **0** `gitleaks`.
9. **Integrated `iGPU & Temp` (`CHG-20261129-001`):** `igpu_win32_dxgi.py`, `igpu_probe.py`, `14`-mon SSOT, 12D/13T/8S cards, `conftest.py`; **130/130**, **0** `gitleaks`.
10. **Prior Foundation (`CHG-20261125-001`..`CHG-20261128-008`):** `data/`, `installer/`, `pyproject.toml`, SQLite `v1`, thermals/PDH/monitoring (`115/115`), `slim_scrollbar.py`, `settings_store.py`, rename; **78..346 PASS**, `gitleaks 0`.

---

## ⚙️ 1. Project Identity, Mission & Runtime Environment

- **Project Name:** Smart Shutdown (`smart-shutdown`)
- **Core Mission:** Autonomous Windows inactivity detection, external Antigravity IDE/AI session analysis, graceful Tkinter countdown warning overlay & Mini HUD, and safe system power management (`shutdown`, `sleep`, `hibernate`, `lock`).
- **Runtime Environment:** Windows 10/11 x64 | Python 3.10+ (`3.12+` active) | `tkinter`, `psutil>=5.9.0`, `pillow>=10.0.0`, `PyLibreHardwareMonitor>=0.2.0`, `wmi>=1.5.1`; Win32 `ctypes` (`dxgi`/`gdi32`/`pdh`/`pywin32`); optional `pycaw`, `comtypes`, `pystray`
- **Primary Entry Points:** `smart_shutdown.py`, `Smart_Shutdown.bat`
- **Runtime Artifacts:** `logs/smart_shutdown.log`, `data/smart_shutdown.lock`, `data/smart_shutdown_settings.json` (+ `.bak`), `data/smart_shutdown_history.db` (`-wal`/`-shm`, `.v1.bak`) (`%LOCALAPPDATA%\Smart Shutdown` when compiled), Startup `Smart_Shutdown.lnk`

---

## 🗺️ 2. Pre-Mapped Directory Topology (Zero-Scan Bootstrap)

```
Smart Shutdown/ (Product: Smart Shutdown)
├── .agents/rules/               # Mirrored canonical rules (13 active: 8-Commander Suite, core/dept/matrix/navigator + universal_rules.md)
├── assets/                      # Application & installer icon (smart_shutdown.ico)
├── core/                        # Modular backend engine & legacy dialog (51 .py files incl. 10 in history/)
│   ├── __init__.py              # Package facade & public API (DATA_DIR, APP_DIR, DEFAULT_HISTORY_FILE, IGpuProbe, monitoring SSOT)
│   ├── analyzer.py / app_closer.py / app_targets.py / audio.py / console.py / dashboard_actions.py / input_hook.py / killer.py / models.py / process_tree.py / transcript_sentinel.py / waiting_gate.py / win32_window.py
│   ├── config.py                # SettingsConfig (incl. monitoring_features) & core.paths / core.instance_lock re-exports
│   ├── coordinator.py / coordinator_helpers.py / coordinator_monitoring.py  # Lifecycle loop & zero-exec gating (193 L)
│   ├── data_migration.py / paths.py / instance_lock.py / settings_store.py  # Runtime data/ migration (v2 VIEW-aware), lock & atomic fsync store
│   ├── gui.py / gui_widgets.py  # Legacy Tkinter countdown window (384 L) & extracted widget builders (131 L)
│   ├── history/                 # 10 files: __init__.py, dispatch.py (244 L), events.py (279 L), log_importer.py (291 L), log_parsers.py (330 L), migration.py (230 L), models.py (235 L), queries.py (215 L), schema.py (255 L), store.py (306 L)
│   ├── igpu_probe.py / igpu_win32_dxgi.py  # Universal TTL-cached iGPU probe (253 L) & DXGI/D3DKMT/PDH bindings (190 L)
│   ├── monitor.py / monitor_power.py / shutdown.py / shutdown_dispatcher.py / startup.py / system_tray.py (230 L) / win32_tray.py (236 L)
│   ├── monitoring_registry.py   # SSOT 14-monitor registry (6 Required + 8 Optional) & 6 thermal consumers (127 L)
│   ├── system_metrics.py / telemetry_collector.py  # Gated system metrics (169 L) & telemetry collector (192 L)
│   └── thermal_sensors.py (152 L) / thermal_tier_readers.py (121 L) / windows_thermal_fallback.py / windows_storage_thermals.py (161 L) / windows_board_battery_thermals.py (191 L)
├── gui/                         # Unified Fluent Dark Tkinter App & Mini HUD (44 .py files: 10 root, 32 components/, 2 dialogs/)
│   ├── __init__.py / app_event_bridge.py (296 L) / app_event_handlers.py / countdown_overlay.py / dashboard_action_bridge.py (139 L) / history_bridge.py (103 L) / settings_window.py (353 L) / theme.py (102 L) / tray_lifecycle.py (133 L) / unified_app.py (298 L)
│   ├── components/              # 32 UI components (Dashboard 349 L, Telemetry, History, Settings+Interface, ModernSlider 459 L, MiniHUD)
│   └── dialogs/                 # __init__.py, close_confirm_dialog.py
├── tests/                       # 28 .py files: conftest.py, test_dashboard_dynamic_action.py, test_modern_slider_default_marker.py, test_settings_*.py, test_history_*.py (5), thermal/iGPU/tray/Tk suites
├── installer/ / launchers/ / scripts/ / changes_log/  # Inno Setup, 10 .bat presets, 11 scripts, 5-tier audit logs
├── data/ / logs/                # Gitignored runtime state (DB v2, settings, .lock) & logs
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
| 032 | Runtime Cache & `slash_commander` | `__pycache__` dirs, missing `slash_commander.md` | Cleaned `8/8` `__pycache__` + `.pytest_cache`; `check-rules-health.js --fix` (`10/10`) | Clean tree, `10/10` rules, `PID 9080` live | Cleanup & Rel | `rules:check` **10/10 PASS**, `pytest`/`unittest` **88/88**, `gitleaks` 0 |
| 033 | Live Monitoring Sub-Tab (`CHG-20261128-006`) | Unconditional probes, no sub-tab | `monitoring_registry`, `coordinator_monitoring`, `monitoring_visibility` | 13 monitors, zero-exec bypass | Phases 1-4 | `115/115`, `10/10` rules |
| 034 | Thermal Live & Rules (`CHG-20261128-007`) | PyLHM crash, no PDH/WMI fallback | `windows_thermal_fallback`, `thermal_tier_readers`, `thermal_sensors` | Live `29.9°C`, PDH, `14/14` rules | Phases 1-3 | `43` `pytest`, `14/14` rules |
| 035 | Decoupled PDH & COM GC (`CHG-20261128-008`) | PDH coupled to `wmi`, COM uninit | `_query_pdh()`, `_merge_thermal_src()`, `gc.collect()`, `15/15` rules | Safe COM & PDH, `15/15` rules | QA & Rel | QA PASS, `15/15` rules |
| 036 | Integrated `iGPU & Temp` (`CHG-20261129-001`) | Missed iGPUs, `tcl86t.dll` error | `igpu_win32_dxgi`, `igpu_probe`, `14`-mon SSOT, `conftest.py` | Vendor-agnostic iGPU, `0` TclError | Phases 1-4 | `130/130`, `15/15` rules |
| 037 | PyLHM & Native Thermals (`CHG-20261129-002`) | Missing NVMe/ACPI IOCTLs | `windows_{storage,board_battery}_thermals`, `SubHardware`, `17/17` rules | Live NVMe `45-46°C`, `17/17` rules | Phases 1-4 | `138/138`, `17/17` rules |
| 038 | SQLite `v2` History (`CHG-20261202-001`) | Monolithic `v1`, log truncation | 5 tables + `VIEW`, `dispatch.py`, `history_bridge.py`, lossless importer | Live DB `v2` (`368` rows `ok`) | Phases 1-6 | `157/157`, `15/15` rules |
| 039 | Settings Tab UX (`CHG-20261202-002`) | 4 hidden fields, `tk.Scrollbar` | 4 controls + `Demo (10s)`, `SlimScrollableFrame`, `test_settings_tab_ux.py` | Complete config UI, `13/13` rules | Phases 1-4 | `164/164`, `13/13` rules |
| 040 | Settings E2E Audit (`CHG-20261202-003`) | Unwired fields, `"word"` match, caps | `match_app_target()`, `_ai_recheck_due()`, clone/rollback, `test_settings_e2e_*` | E2E 18-field/33-app parity | Phases 1-4 | `174/174`, `13/13` rules |
| 041 | Settings Sliders UX (`CHG-20261202-004`) | Stock `tk.Scale` lacked Fluent Dark UX & wheel gating | `SLIDER_*` tokens, `ModernSlider` (`393` L), pill badges across 17 sliders, `test_settings_sliders_ux.py` | Fluent Dark 17-slider parity | Phases 1-3 & Rel | `184/184` (+32 sub), `13/13` rules |
| 042 | Close & Win32 Tray (`CHG-20261202-005`) | Silent tray fail, 0-arg `pystray`, close leaks | `Win32TrayIcon` (`236` L), `_make_pystray_action`, `tray_lifecycle.py` (`133` L), `set_close_tooltip`, `test_window_close_and_tray_regression.py` | Native Win32 + `pystray`, clean close routing | Phases 1-2 & Rel | `197/197` `pytest`/`unittest`, `0` leaks |
| 043 | Slider Default Tick (`CHG-20261203-001`) | Sliders lacked default tick & click-to-reset | `SLIDER_DEFAULT_MARKER*` (`102` L), `SliderSpec.default_value` & `4px` guard (`459` L), 17-slider parity, `test_modern_slider_default_marker.py` | Default tick + one-click reset (17 sliders) | Impl & QA | `201/201` `pytest`/`unittest`, `0` leaks |
| 044 | Dashboard Action (`CHG-20261203-002`) | Static `(0, 2)` button & no `Interface` tab | `dashboard_actions.py` (`162` L), `dashboard_action_bridge.py` (`139` L), `settings_interface_grid.py` (`105` L), `SUBTABS` `6`, Tray isolated | 7-action button & `Interface` tab | Impl & QA3 | `211/211` `pytest`/`unittest`, `13/13` rules |
| 045 | `v1.1.0` EXE & Release (`CHG-20261204-001`) | `1.0.0` metadata, bare `nuitka` missed extras/assets, no `v1.1.0` release | `1.1.0` metadata, `git-cliff` `CHANGELOG.md`, `build_optimized.bat` `.venv`/`.ico`/`PyLHM` DLLs, `SmartShutdown.exe` (`55.38 MB`), `Setup_Smart_Shutdown_v1.1.0.exe` (`24.71 MB`), GitHub Release `v1.1.0`, pruned & synced | Live `v1.1.0` Windows installer & Grade A+ QA | Phases 1-2 | `211/211` `pytest`/`unittest`, `HTTP 200`, `0` leaks |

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
