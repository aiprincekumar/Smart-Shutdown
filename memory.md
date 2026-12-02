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
> **Active Task ID:** `TASK-WINDOW-CLOSE-TRAY-FIX-002` (Window Close Routing & Native Win32 Tray Backend)  
> **Authorization Token:** `AUTH-MGR-20261202-CLOSE-TRAY-REL`  
> **Current Gate State:** `COMPLETED`  
> **Phase:** Independent Level 4 QA (`GRADE_A_PLUS`, `AUTH-MGR-20261202-CLOSE-TRAY-QA2`), `13/13` `rules:check`, 5-Tier `changes_log/` (`CHG-20261202-005`), Dual `memory.md` Sync, Pruning & Local Commit (`COMPLETED`)  
> **Test Status:** `197/197` `pytest` (`51.19s`) + real `pystray.Icon` (`6` items, `default=True`, `argcount=2`), `197/197` `.local` `unittest` (`44.056s`), `py_compile`/`--help` `exit 0`, `13/13` `rules:check`, `0` `gitleaks`, `exit code 0`  
> **Status:** `COMPLETED` (`temp_prompt/window_close_tray_fix/` & caches pruned keeping `README.md`, `data/`/`logs/`/`installer/`/`tests/` preserved)  
> **Sub Manager Heartbeat:** HEALTHY (Native Win32 `Shell_NotifyIconW` fallback, `_make_pystray_action` 2-arg binding, immediate close-exit when `minimize_to_tray=False`, and `197`-test suite verified; `memory.md` `< 20 KB`)

### 0.0 Completed Task: Window Close Routing & Native Win32 Tray (`TASK-WINDOW-CLOSE-TRAY-FIX-002`)
1. **Native Win32 & `pystray` Tray Backend (`AUTH-MGR-20261202-CLOSE-TRAY-REL`, `CHG-20261202-005`):**
   - Created [`core/win32_tray.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/core/win32_tray.py) (`236` L; `Win32TrayIcon` single-click `WM_LBUTTONUP`, `_cleanup_lock`, `TaskbarCreated`, `TrackPopupMenu`) & updated [`core/system_tray.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/core/system_tray.py) (`230` L; `_make_pystray_action` `co_argcount=2` + `default=e.is_default`, Win32 fallback, `bool(False)` guard).
2. **Immediate Close Routing & Tray Lifecycle:**
   - Extracted [`gui/tray_lifecycle.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/gui/tray_lifecycle.py) (`133` L; `init_app_tray_icon`, immediate exit when `minimize_to_tray=False` w/ zero `CloseConfirmDialog` & zero Mini HUD, `restore_master_window_from_tray` wording, `_cleanup_done`); wired `TitleBarComponent.set_close_tooltip` (`268` L), `SettingsWindow._on_close_requested` (`351` L), `settings_card_builders.py` (`418` L), `unified_app.py` (`297` L), `app_event_bridge.py` (`294` L), & `history_bridge.py` (`103` L); authored [`tests/test_window_close_and_tray_regression.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/tests/test_window_close_and_tray_regression.py) (`337` L) & aligned `test_history_all_events_wiring.py` (`306` L).

### 0.1 Historical Certified Milestones (Concise Archive)
1. **Settings Sliders UI/UX (`TASK-SETTINGS-SLIDERS-UX-001`, `CHG-20261202-004`):** `SLIDER_*` tokens (`theme.py` `99` L), `ModernSlider` + `_SyncedScale` (`modern_slider.py` `393` L), pill badges & dimming across 17 sliders (`settings_card_builders`/`settings_deck`/`settings_window`), `test_settings_sliders_ux.py` (`366` L); **184/184** (+32 sub), **0** `gitleaks`.
2. **Settings E2E Audit & Refinement (`TASK-SETTINGS-E2E-AUDIT-001`, `CHG-20261202-003`):** `match_app_target()`, `_ai_recheck_due()`, grace clamp/`"grace"`, `gate_blocked`, `SettingsView` clone, startup rollback, `_last_saved_config_dict`, `dock_to_tray()`, `"Timer"`, `"Hybrid ({m}m)"`, `3600s`/`10000` caps, `✕`/`<Escape>`, dirty `*`, `test_settings_e2e_{full,ui}.py`, `13/13` rules; **174/174** (+30 sub), **0** `gitleaks`.
3. **Settings Tab UX (`TASK-SETTINGS-TAB-UX-001`, `CHG-20261202-002`):** Surfaced 4 fields + `"Demo (10s)"`, `SlimScrollableFrame`, `set_subtab()`/`_on_reset_clicked()` fixes, `test_settings_tab_ux.py`, `13/13` rules; **164/164** (+21 sub), **0** `gitleaks`.
4. **SQLite `v2` History (`TASK-HISTORY-MULTITABLE-RESTRUCTURING-001`, `CHG-20261202-001`):** 5 tables + `VIEW`, `368` rows `ok`, lossless `log_importer`/`parsers`, `dispatch.py` & `history_bridge.py`; **157/157**, **0** `gitleaks`.
5. **PyLHM & Native Thermals (`CHG-20261129-002`):** `windows_{storage,board_battery}_thermals.py`, `igpu_probe.py`, `thermal_tier_readers.py`, `test_windows_native_thermals.py`; **138/138**, **0** `gitleaks`.
6. **Integrated `iGPU & Temp` (`CHG-20261129-001`):** `igpu_win32_dxgi.py`, `igpu_probe.py`, `14`-monitor SSOT, 12th Dash/13th Tel/8th Settings cards, `conftest.py`; **130/130**, **0** `gitleaks`.
7. **PDH, Live Monitoring & 15-Rule Parity (`CHG-20261128-006`..`008`):** `_query_pdh()`, `wmi_com_scope()` GC, `monitoring_registry.py`, `coordinator_monitoring.py`, `📡 Monitoring` sub-tab; **115/115**, **0** `gitleaks`.
8. **Reorg, History v1, Thermals, Dashboard & Rename (`CHG-20261125-001`..`CHG-20261128-005`):** `data/`, `installer/`, `pyproject.toml`, SQLite `v1`, `thermal_sensors.py`, `slim_scrollbar.py`, `settings_store.py`; **78..346 PASS**, `gitleaks 0`.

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
├── core/                        # Modular backend engine & legacy dialog (50 .py files incl. 10 in history/)
│   ├── __init__.py              # Package facade & public API (DATA_DIR, APP_DIR, DEFAULT_HISTORY_FILE, IGpuProbe, monitoring SSOT)
│   ├── analyzer.py / app_closer.py / app_targets.py / audio.py / console.py / input_hook.py / killer.py / models.py / process_tree.py / transcript_sentinel.py / waiting_gate.py / win32_window.py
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
├── gui/                         # Unified Fluent Dark Tkinter App & Mini HUD (42 .py files: 9 root, 31 components/, 2 dialogs/)
│   ├── __init__.py / app_event_bridge.py (294 L) / app_event_handlers.py / countdown_overlay.py / history_bridge.py (103 L) / settings_window.py (351 L) / theme.py (99 L) / tray_lifecycle.py (133 L) / unified_app.py (297 L)
│   ├── components/              # 31 UI components (Dashboard, Telemetry, History, Settings w/ ModernSlider 393 L & SlimScrollableFrame, MiniHUD)
│   └── dialogs/                 # __init__.py, close_confirm_dialog.py
├── tests/                       # 25 .py files: conftest.py, test_settings_sliders_ux.py, test_settings_e2e_{full,ui}.py, test_settings_tab_ux.py, test_history_*.py (5), thermal/iGPU/monitoring/Tk suites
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
| 033 | Live Monitoring Sub-Tab (`CHG-20261128-006`) | Unconditional probes, no Monitoring sub-tab | `monitoring_registry.py`, `coordinator_monitoring.py`, `monitoring_visibility.py`, gated UI/AI pills | 13 monitors, zero-exec bypass, reflow | Phases 1-4 | `115/115` (+19 sub), `10/10` rules |
| 034 | Thermal Live & 14-Rule Parity (`CHG-20261128-007`) | PyLHM ZLib crash, no PDH/WMI fallback | `windows_thermal_fallback.py`, `thermal_tier_readers.py`, `thermal_sensors.py`, `check-rules-health.js` | Live `29.9°C`, non-admin PDH, `14/14` rules | Phases 1-3 | `43` `pytest`, `14/14` rules, `0` leaks |
| 035 | Decoupled PDH & COM GC (`CHG-20261128-008`) | PDH coupled to `wmi`, COM uninit w/o GC | `_query_pdh()`, `_merge_thermal_src()`, `gc.collect()`, `15/15` rules, `PID 13844` | `uv`/`.venv` PDH fallback, safe COM, `15/15` rules | QA & Rel | QA PASS, `15/15` rules, `0` leaks |
| 036 | Integrated `iGPU & Temp` (`CHG-20261129-001`) | Missed iGPUs, `tcl86t.dll` `FDCapture` | `igpu_win32_dxgi.py`, `igpu_probe.py`, `14`-mon SSOT, 12D/13T/8S cards, `conftest.py` | Vendor-agnostic iGPU, 7-row Studio, `0` TclError | Phases 1-4 | `130/130` (+21 sub), `15/15` rules |
| 037 | PyLHM `SubHardware` & Native (`CHG-20261129-002`) | Missing `IsCpuEnabled`/NVMe/ACPI IOCTLs | `windows_{storage,board_battery}_thermals.py`, `SubHardware`, `_query_native_win32`, `17/17` rules | Live NVMe `45-46°C`, CPU `29.9°C`, `17/17` rules | Phases 1-4 | `138/138` (+21 sub), `17/17` rules |
| 038 | SQLite `v2` Multi-Table History (`CHG-20261202-001`) | Monolithic `v1`, dropped meta, log truncation | 5 tables + `VIEW` (`schema,migration,queries.py`), `dispatch.py`, `history_bridge.py`, lossless importer | Live DB `v2` (`368` rows `ok`), 100% event parity | Phases 1-6 | `157/157` (+21 sub), `15/15` rules |
| 039 | Settings Tab UX & `13/13` Rules (`CHG-20261202-002`) | 4 hidden fields, no `Demo (10s)`, `tk.Scrollbar` | 4 controls + `Demo (10s)`, `SlimScrollableFrame`, search/reset/`wraplength`, `test_settings_tab_ux.py` | Complete config UI, 5px scroll, `13/13` rules | Phases 1-4 | `164/164` (+21 sub), `13/13` rules |
| 040 | Settings E2E Audit (`CHG-20261202-003`) | Unwired fields, aliasing, `"word"` match, caps | `match_app_target()`, `_ai_recheck_due()`, clone/rollback, `"Hybrid ({m}m)"`, `3600`/`10000`, `test_settings_e2e_*` | E2E 18-field/33-app/14-mon parity, Grade A+ | Phases 1-4 | `174/174` (+30 sub), `13/13` rules |
| 041 | Settings Sliders UI/UX (`CHG-20261202-004`) | Stock `tk.Scale` lacked Fluent Dark UX, pills, `-`/`+` nudge & wheel gating | `SLIDER_*` tokens (`theme.py`), `ModernSlider` + `_SyncedScale` (`modern_slider.py` `393` L), pill badges & `Unlimited` dimming across `SettingsView`/`Deck`/`Window`, `test_settings_sliders_ux.py` (`366` L) | Fluent Dark 17-slider parity, `720x500`/`380x480` clean, Grade A+ | Phases 1-3 & Rel | `184/184` (+32 sub), `13/13` rules, `0` leaks |
| 042 | Window Close & Native Win32 Tray (`CHG-20261202-005`) | Silent tray fail, 0-arg `pystray` callback, close/dialog/Mini-HUD leaks | `Win32TrayIcon` (`236` L; single-click, `_cleanup_lock`), `_make_pystray_action` (`co_argcount=2`) + `default=e.is_default` (`230` L); `tray_lifecycle.py` (`133` L; `init_app_tray_icon`, immediate exit on `False`, `restore_master_window_from_tray`), `set_close_tooltip` (`268` L), `SettingsWindow._on_close_requested` (`351` L), `test_window_close_and_tray_regression.py` (`337` L) | Native Win32 + `pystray` tray, immediate close exit (`minimize_to_tray=False`), Grade A+ (`QA2`) | Phases 1-2 & Rel | `197/197` `pytest` + `.local` `unittest`, `13/13` rules, `0` leaks |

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
