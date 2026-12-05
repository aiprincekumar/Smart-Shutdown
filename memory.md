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
> **Active Task ID:** `TASK-REENABLE-DPMS-KEEP-AWAKE-ON-001` (Re-enable Toggle Monitor DPMS & Keep Awake Enabled; alias: `TASK-REENABLE-MONITOR-DPMS-001`)  
> **Authorization Token:** `AUTH-MGR-20261205-REENABLE-DPMS-MEM1` (Impl `AUTH-MGR-20261205-REENABLE-DPMS-001`, QA `AUTH-MGR-20261205-REENABLE-DPMS-QA1`)  
> **Current Gate State:** `COMPLETED` (`GRADE_A_PLUS`)  
> **Phase:** Independent QA (`GRADE_A_PLUS`), Cache Prune, `CHG-20261206-001` & Dual `memory.md` Sync (`S.No 052`)  
> **Test Status:** `57/57` targeted `pytest` (`7` suites, `+13` subtests, `11.69s`), `36/36` targeted `unittest` (`4` suites, `5.870s`), `289/289` full `pytest` (`+75` subtests, `98.84s`, `0` failed, `0` skipped), `rules:check` `13/13` PASS, `0` `gitleaks` leaks (`--redact` & `--no-git --redact`), `py_compile` & `--help` `exit 0`  
> **Status:** `COMPLETED` (no Git commit/push; `core/dashboard_actions.py`, `core/feature_registry.py`, `gui/dashboard_action_bridge.py`, `data/`, `logs/`, `output/*.exe`, `dist/`, `.agents/rules/` untouched)  
> **Sub Manager Heartbeat:** HEALTHY (`MONITOR_DPMS_ENABLED=True`, `KEEP_AWAKE_ENABLED=True`, `keep_awake` & `toggle_monitor` `default_enabled=True`, `289/289` PASS, `13/13` `rules:check`, `0` leaks, `memory.md` `< 20 KB`)

### 0.0 Completed Task: Re-enable Toggle Monitor (DPMS) & Keep Awake Enabled (TASK-REENABLE-DPMS-KEEP-AWAKE-ON-001)
1. **DPMS Re-Enablement & Untouched Boundaries (`core/monitor_power.py`):**
   - Updated [`core/monitor_power.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/core/monitor_power.py) (`77` L, `2,714` B) line 22: `MONITOR_DPMS_ENABLED: bool = False` -> `MONITOR_DPMS_ENABLED: bool = True`.
   - Kept untouched: [`core/dashboard_actions.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/core/dashboard_actions.py) (`KEEP_AWAKE_ENABLED=True`, `190` L), [`core/feature_registry.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/core/feature_registry.py) (`keep_awake` & `toggle_monitor` `default_enabled=True`, `188` L), [`gui/dashboard_action_bridge.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/gui/dashboard_action_bridge.py) (`234` L), `data/`, `logs/`, `output/*.exe`, `dist/`, `.agents/rules/`.
2. **Test Suite Alignment & Certification (`tests/test_temp_disable_keep_awake_dpms.py`):**
   - Updated docstring & renamed `TestDpmsDefaultDisabledAndReversible` -> `TestDpmsDefaultEnabledAndReversible` (`393` L, `20,866` B; 5 mocked tests verifying default-on dispatch/history/logs, `toggle_monitor=False` gating, bridge/tray/`DashboardView` fallback, & reversible `False` patching) while preserving 7 `TestKeepAwakeDefaultAndReversible` tests. Certified `GRADE_A_PLUS` (`57/57` targeted & `289/289` full `pytest`, `36/36` `unittest`, `13/13` `rules:check`, `0` `gitleaks`, `py_compile` & `--help` `exit 0`).

### 0.1 Historical Certified Milestones (Concise Archive)
1. **DPMS Off & Keep Awake On Defaults (`CHG-20261205-003`):** `MONITOR_DPMS_ENABLED=False`, `KEEP_AWAKE_ENABLED=True` + unblocked `ES_CONTINUOUS` release (`dashboard_actions.py`), `keep_awake` `default_enabled=True` (`feature_registry.py`, `settings.json`), `_resolve_keep_awake_button_state` (`dashboard_action_bridge.py`), 6 suites aligned; **289/289** `pytest`, **0** leaks.
2. **Settings `Features` Label Rename (`TASK-SETTINGS-FEATURES-LABEL-001`):** `SUBTABS[6]=("features", "🧩 Features")` (`settings_view.py` `39`), aligned `test_settings_features_subtab.py` (`206` L) & `test_settings_monitoring_tab.py` (`371` L); **289/289** `pytest`, **0** leaks.
3. **Temp Disable Keep-Awake & DPMS (`CHG-20261205-002`):** `KEEP_AWAKE_ENABLED=False` (`dashboard_actions.py`), `MONITOR_DPMS_ENABLED=False` (`monitor_power.py`), `system_tray.py`, dynamic `dashboard_action_bridge.py`, `test_temp_disable_keep_awake_dpms.py`; **257/257**, **0** leaks.
4. **Toggleable Transparent Background for Two-Mode Timer Only Window (`CHG-20261205-001`):** `TRANSPARENT_KEY_COLOR="#010203"`, `timer_only_{fullscreen,mini}_transparent`, `set_transparent_background()`, full-screen pill & mini HUD right-click checkbutton, bidirectional Settings `Interface` sync, `test_timer_only_transparent_bg.py`; **229/229**, **0** leaks.
5. **Timer Only Window (`CHG-20261204-002`):** `TimerOnlyWindow` (`fullscreen` + `156x156`/`148` `mini`), `compact=False` gauge, `timer_only_bridge.py`, `DEFAULT_DASHBOARD_ACTION="timer_only"`, tray `1007`/`1008`; **221/221**, **0** leaks.
6. **`v1.1.0` EXE & Release (`CHG-20261204-001`):** `c5f0a1c`, tag `v1.1.0`, `SmartShutdown.exe` (`55.38 MB`), `Setup_Smart_Shutdown_v1.1.0.exe` (`24.71 MB`), GitHub Release `v1.1.0` (`HTTP 200`); **211/211**, **0** leaks.
7. **Dashboard Action & Slider Marker (`CHG-20261203-001..002`):** `dashboard_actions.py`, `dashboard_action_bridge.py`, `settings_interface_grid.py` (`SUBTABS` `6`), `SLIDER_DEFAULT_MARKER*`, `SliderSpec.default_value` (`4px` guard, 17 sliders); **201–211 PASS**, **0** leaks.
8. **Close/Tray & Settings UX (`CHG-20261202-002..005`):** `Win32TrayIcon` (`236` L), `_make_pystray_action`, `tray_lifecycle.py`, `ModernSlider` + `_SyncedScale` (17 sliders), `match_app_target()`, `SlimScrollableFrame`, `"Demo (10s)"`; **164–197 PASS**, **0** leaks.
9. **SQLite `v2` History & Thermals/`iGPU` (`CHG-20261129-001..20261202-001`):** 5 tables + `VIEW` (`368` rows `ok`), `igpu_win32_dxgi.py`/`igpu_probe.py`, `windows_{storage,board_battery}_thermals.py`, `14`-mon SSOT; **130–157 PASS**, **0** leaks.
10. **Prior Foundation (`CHG-20261125-001..20261128-008`):** `data/`, `installer/`, `pyproject.toml`, SQLite `v1`, PDH/monitoring (`115/115`), `slim_scrollbar.py`, `settings_store.py`, rename; **78–346 PASS**, **0** leaks.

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
├── core/                        # Modular backend engine & legacy dialog (51 .py files: 41 root + 10 in history/)
│   ├── __init__.py              # Package facade & public API (DATA_DIR, APP_DIR, DEFAULT_HISTORY_FILE, IGpuProbe, monitoring SSOT)
│   ├── analyzer.py / app_closer.py / app_targets.py / audio.py / console.py / dashboard_actions.py (190 L) / feature_registry.py (188 L) / input_hook.py / killer.py / models.py / process_tree.py / transcript_sentinel.py / waiting_gate.py / win32_window.py
│   ├── config.py                # SettingsConfig (226 L; monitoring_features, timer_only_*_transparent) & paths/instance_lock re-exports
│   ├── coordinator.py / coordinator_helpers.py / coordinator_monitoring.py  # Lifecycle loop & zero-exec gating (193 L)
│   ├── data_migration.py / paths.py / instance_lock.py / settings_store.py  # Runtime data/ migration (v2 VIEW-aware), lock & atomic fsync store
│   ├── gui.py / gui_widgets.py  # Legacy Tkinter countdown window (384 L) & extracted widget builders (131 L)
│   ├── history/                 # 10 files: __init__.py, dispatch.py (244 L), events.py (279 L), log_importer.py (291 L), log_parsers.py (330 L), migration.py (230 L), models.py (235 L), queries.py (215 L), schema.py (255 L), store.py (306 L)
│   ├── igpu_probe.py / igpu_win32_dxgi.py  # Universal TTL-cached iGPU probe (253 L) & DXGI/D3DKMT/PDH bindings (190 L)
│   ├── monitor.py / monitor_power.py (77 L) / shutdown.py / shutdown_dispatcher.py / startup.py / system_tray.py (232 L) / win32_tray.py (236 L)
│   ├── monitoring_registry.py   # SSOT 14-monitor registry (6 Required + 8 Optional) & 6 thermal consumers (127 L)
│   ├── system_metrics.py / telemetry_collector.py  # Gated system metrics (169 L) & telemetry collector (192 L)
│   └── thermal_sensors.py (152 L) / thermal_tier_readers.py (121 L) / windows_thermal_fallback.py / windows_storage_thermals.py (161 L) / windows_board_battery_thermals.py (191 L)
├── gui/                         # Unified Fluent Dark Tkinter App & Mini HUD (51 .py files: 11 root, 33 components/ + 5 timer_only/, 2 dialogs/)
│   ├── __init__.py / app_event_bridge.py (328 L) / app_event_handlers.py (145 L) / countdown_overlay.py / dashboard_action_bridge.py (234 L) / history_bridge.py (103 L) / settings_window.py (357 L) / theme.py (105 L) / timer_only_bridge.py (180 L) / tray_lifecycle.py (136 L) / unified_app.py (301 L)
│   ├── components/              # 33 root + timer_only/ (5: __init__ 33 L, contracts 112 L, fullscreen_view 182 L, mini_hud_view 188 L, window 226 L) + timer_only_window.py (26 L), CircularGauge 278 L, Dashboard, Telemetry, History, Settings+Interface (149 L / 427 L / 244 L), ModernSlider, MiniHUD
│   └── dialogs/                 # __init__.py, close_confirm_dialog.py
├── tests/                       # 31 .py files: conftest.py, test_timer_only_{window,transparent_bg}.py, test_dashboard_dynamic_action.py, test_modern_slider_default_marker.py, test_settings_*.py, test_history_*.py (5), thermal/iGPU/tray/Tk suites
├── installer/ / launchers/ / scripts/ / changes_log/  # Inno Setup, 10 .bat presets, 11 scripts, 5-tier audit logs
├── data/ / logs/                # Gitignored runtime state (DB v2, settings, .lock) & logs
├── .gitattributes / .gitignore / .gitleaksignore / .fc_2ee7a753.ico + desktop.ini
└── smart_shutdown.py / Smart_Shutdown.bat / pyproject.toml / requirements.txt / LICENSE / README.md / package.json / cliff.toml / CHANGELOG.md / memory.md
```

---

## 🩺 3. Diagnostic Tracking Matrix (Universal Rule 20)

| S.No | Defect / File | Root Cause | Proposed Fix | Post-Fix Impact | Phase # | Test Gate |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 001–005 | Bootstrap & Rules (`CHG-20261120..22`) | Lacked `.agents/rules/`, `rules:check`, `memory.md`, BOM `CHANGELOG`, clean tree | Mirrored rules, added `check-rules-health.js`, `memory.md`, `cliff.toml`, staged deletions | Deterministic governance baseline | Phases 1–3 | MD5 Parity, `rules:check` |
| 006–010 | Boot HUD, Demo, Audit & Rename | Legacy shortcut, >30s grace, monolithic files, legacy name | `--mini-hud`, `2s` grace, decoupled modules, Smart Shutdown rename + `gui_widgets.py` | Reboot-safe HUD & Rule 28 modularity | Phases 1–6 | `95–311/311` PASS |
| 011–016 | Persistence, Statuses & Timers | `False` default, 5s `Idle` flash, `1m` sim drift | `settings_store.py` `fsync`, 3-state `Idle`/`Active`/`Away` + `RUNNING`, `15m`/`5m`/`60s` | Unified status & deterministic timers | Phases 1–4 | `337–346/346` PASS |
| 017–021 | GitHub Polish & `Smart_Shutdown.bat` | Tracked caches, BOM `.bat`, stale `README`/EOL | Cleaned history, direct GUI `.bat`, `README` showcase/FAQ, `.gitattributes` | Public GitHub-ready repo | Cleanup/Docs | `rules:check`, `gitleaks` 0 |
| 022–028 | Dashboard & Telemetry Cards | Static 4 cards, flat pills, lacked live metrics/sparklines | `268x268` gauge, `40px` 3D pills, `11` cards + `5px` scroll + `11` sparklines | Full live Cockpit & Telemetry tab | Phases 1–4 | `15–45/45` PASS |
| 029–032 | Thermals, Reorg & Rules Sync | Lacked `mobo`/thermals, root DB, `__pycache__`, stale rules | `thermal_sensors.py`, `data/`/`installer/`, `check-rules-health.js`, cache prune | Clean root, `5`-sensor TTL, parity | Phases 1–4 | `43–88` PASS, `0` leaks |
| 033 | Live Monitoring Sub-Tab (`CHG-20261128-006`) | Unconditional probes, no sub-tab | `monitoring_registry`, `coordinator_monitoring`, `monitoring_visibility` | 13 monitors, zero-exec bypass | Phases 1–4 | `115/115`, `10/10` rules |
| 034 | Thermal Live & Rules (`CHG-20261128-007`) | PyLHM crash, no PDH/WMI fallback | `windows_thermal_fallback`, `thermal_tier_readers`, `thermal_sensors` | Live `29.9°C`, PDH, `14/14` rules | Phases 1–3 | `43` `pytest`, `14/14` rules |
| 035 | Decoupled PDH & COM GC (`CHG-20261128-008`) | PDH coupled to `wmi`, COM uninit | `_query_pdh()`, `_merge_thermal_src()`, `gc.collect()`, `15/15` rules | Safe COM & PDH, `15/15` rules | QA & Rel | QA PASS, `15/15` rules |
| 036 | Integrated `iGPU & Temp` (`CHG-20261129-001`) | Missed iGPUs, `tcl86t.dll` error | `igpu_win32_dxgi`, `igpu_probe`, `14`-mon SSOT, `conftest.py` | Vendor-agnostic iGPU, `0` TclError | Phases 1–4 | `130/130`, `15/15` rules |
| 037 | PyLHM & Native Thermals (`CHG-20261129-002`) | Missing NVMe/ACPI IOCTLs | `windows_{storage,board_battery}_thermals`, `SubHardware`, `17/17` rules | Live NVMe `45-46°C`, `17/17` rules | Phases 1–4 | `138/138`, `17/17` rules |
| 038 | SQLite `v2` History (`CHG-20261202-001`) | Monolithic `v1`, log truncation | 5 tables + `VIEW`, `dispatch.py`, `history_bridge.py`, lossless importer | Live DB `v2` (`368` rows `ok`) | Phases 1–6 | `157/157`, `15/15` rules |
| 039 | Settings Tab UX (`CHG-20261202-002`) | 4 hidden fields, `tk.Scrollbar` | 4 controls + `Demo (10s)`, `SlimScrollableFrame`, `test_settings_tab_ux.py` | Complete config UI, `13/13` rules | Phases 1–4 | `164/164`, `13/13` rules |
| 040 | Settings E2E Audit (`CHG-20261202-003`) | Unwired fields, `"word"` match, caps | `match_app_target()`, `_ai_recheck_due()`, clone/rollback, `test_settings_e2e_*` | E2E 18-field/33-app parity | Phases 1–4 | `174/174`, `13/13` rules |
| 041 | Settings Sliders UX (`CHG-20261202-004`) | Stock `tk.Scale` lacked Fluent Dark UX | `SLIDER_*`, `ModernSlider` (`393` L), pill badges across 17 sliders | Fluent Dark 17-slider parity | Phases 1–3 | `184/184` (+32 sub), `13/13` rules |
| 042 | Close & Win32 Tray (`CHG-20261202-005`) | Silent tray fail, 0-arg `pystray`, close leaks | `Win32TrayIcon` (`236` L), `_make_pystray_action`, `tray_lifecycle.py` (`133` L) | Native Win32 + `pystray`, clean close | Phases 1–2 | `197/197` `pytest`/`unittest`, `0` leaks |
| 043 | Slider Default Tick (`CHG-20261203-001`) | Sliders lacked default tick & reset | `SLIDER_DEFAULT_MARKER*` (`102` L), `SliderSpec.default_value` & `4px` guard | Default tick + 1-click reset (17) | Impl & QA | `201/201` `pytest`/`unittest`, `0` leaks |
| 044 | Dashboard Action (`CHG-20261203-002`) | Static `(0, 2)` button & no `Interface` tab | `dashboard_actions.py` (`162` L), `dashboard_action_bridge.py` (`139` L), `SUBTABS` `6` | 7-action button & `Interface` tab | Impl & QA3 | `211/211` `pytest`/`unittest`, `13/13` rules |
| 045 | `v1.1.0` EXE & Release (`CHG-20261204-001`) | `1.0.0` metadata, bare `nuitka` missed assets | `1.1.0` metadata, `git-cliff`, `build_optimized.bat`, `SmartShutdown.exe` (`55.38 MB`), `v1.1.0` | Live `v1.1.0` installer & Grade A+ QA | Phases 1–2 | `211/211`, `HTTP 200`, `0` leaks |
| 046 | Timer Only Window (`CHG-20261204-002`) | Lacked 2-mode `TimerOnlyWindow`, `"timer_only"` default, & tray toggles | `compact=False` gauge, `timer_only/` (`156x156` Mini HUD + Fullscreen), `timer_only_bridge.py`, tray `1007`/`1008` | Full-Screen & `156x156` Mini HUD, `0` `mini_overlay` drift | Phases 1–4 & QA1 | `221/221` (+46 sub), `13/13` rules |
| 047 | Timer Only Transparent BG (`CHG-20261205-001`) | `TimerOnlyWindow` lacked chroma-key transparent mode & `Interface` toggles | `TRANSPARENT_KEY_COLOR="#010203"`, `timer_only_{fullscreen,mini}_transparent`, `set_transparent_background()`, pill & right-click checkbutton, `timer_only_bridge.py` + `Settings > Interface` bidirectional sync, `test_timer_only_transparent_bg.py` (`317` L) | Live `'' <-> '#010203'` toggle across both modes, `0` `mini_overlay`/`unified_app`/`system_tray` drift | Phases 1–3 & QA3 | `229/229` `pytest` (+48 sub) & `unittest`, live Tk PASS, `13/13` rules, `0` leaks |
| 048 | Temp Keep-Awake & DPMS (`CHG-20261205-002`) | Unconditional `SetThreadExecutionState` & DPMS `SC_MONITORPOWER` lacked disable flags | `KEEP_AWAKE_ENABLED=False`, `MONITOR_DPMS_ENABLED=False`, `system_tray.py`, dynamic bridge, `test_temp_disable_keep_awake_dpms.py` | Reversible safe-off defaults, `0` unintended power/DPMS calls | Phases 1–3 & QA2 | `40/40` & `257/257` `pytest`/`unittest`, `13/13` rules, `0` leaks |
| 050 | Settings Features Label Rename (`TASK-SETTINGS-FEATURES-LABEL-001`) | `SUBTABS[6]` had duplicate `⚡` emoji & non-descriptive label | Renamed `SUBTABS[6]` to `("features", "🧩 Features")`, aligned `tests/test_settings_features_subtab.py` & `test_settings_monitoring_tab.py` | Unique 🧩 icon, clean settings navigation | Impl & QA | `289/289` `pytest`, `13/13` rules, `0` leaks |
| 051 | DPMS Off & Keep Awake On Defaults (`TASK-TOGGLE-DPMS-OFF-KEEP-AWAKE-ON-001` / `CHG-20261205-003`) | Keep Awake gated off while DPMS power-off needed safe-off default & `ES_CONTINUOUS` release | Kept `MONITOR_DPMS_ENABLED=False` (`monitor_power.py`), enabled `KEEP_AWAKE_ENABLED=True` + unblocked `ES_CONTINUOUS` release (`dashboard_actions.py`), set `keep_awake` `default_enabled=True` (`feature_registry.py`) & `settings.json`, added `_resolve_keep_awake_button_state` (`dashboard_action_bridge.py`), aligned 6 test suites | DPMS safely off; Keep Awake enabled by default with clean `ES_CONTINUOUS` release | Impl & QA | `51/51` & `289/289` `pytest`, `36/36` `unittest`, `13/13` rules, `0` leaks |
| 052 | Re-enable DPMS & Keep Awake On (`TASK-REENABLE-DPMS-KEEP-AWAKE-ON-001` / `CHG-20261206-001`) | `MONITOR_DPMS_ENABLED=False` kept Toggle Monitor (DPMS) disabled by default | Set `MONITOR_DPMS_ENABLED: bool = True` (`core/monitor_power.py:22`); updated `tests/test_temp_disable_keep_awake_dpms.py` (`393` L; `TestDpmsDefaultEnabledAndReversible` 5 mocked tests + 7 Keep-Awake tests); kept `dashboard_actions.py`, `feature_registry.py`, `dashboard_action_bridge.py`, `data/` untouched | DPMS & Keep Awake both enabled by default with reversible patching & feature gating | Impl & QA | `57/57` & `289/289` `pytest`, `36/36` `unittest`, `13/13` rules, `0` leaks |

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

---

## 🛡️ 5. Project-Local Safety Rules

- **DPMS Monitor-Off Test Guard:** Live hardware DPMS monitor-off calls (`core/monitor_power.py:toggle_monitor_power_off` / `SC_MONITORPOWER` `0xF170`) MUST remain mocked/intercepted during routine `pytest` runs (`tests/conftest.py` enforces an `autouse` `SC_MONITORPOWER` guard). Real hardware DPMS dispatch may only run when explicitly requested for a final release via `SMART_SHUTDOWN_LIVE_DPMS=1`.
