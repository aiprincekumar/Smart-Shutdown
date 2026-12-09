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
> **Active Task ID:** `TASK-TITLEBAR-CLICK-CRASH-FIX-001` (Title Bar Click Fatal `_tkinter` `0xC0000409` Crash Fix)  
> **Authorization Token:** `AUTH-MGR-20261209-TITLEBAR-SYNC1` (Gate `AUTH-MGR-20261209-TITLEBAR-P1..P3`, QA `AUTH-MGR-20261209-TITLEBAR-QA1`)  
> **Current Gate State:** `COMPLETED` (`GRADE_A_PLUS`)  
> **Phase:** Independent QA (`GRADE_A_PLUS`), Ephemeral/Cache Prune, `CHG-20261209-001` & Dual `memory.md` Sync (`S.No 055`)  
> **Test Status:** `39/39` targeted `pytest` (`32.31s`), `340/340` full `pytest` + `75` subtests (`127.80s`, `0` skipped), `325/325` full `unittest discover` (`113.788s`, `OK`), `4/4` `.local\bin\python.exe -X faulthandler` live smoke (`14.587s`), `py_compile` (`6` files) & `--help` `exit 0`, `rules:check` `13/13` PASS, `0` `gitleaks` leaks (`--redact` & `--no-git --redact`)  
> **Status:** `COMPLETED` (committed & pushed to origin/master; `gui/unified_app.py` [`327` L], `gui/components/title_bar.py` [`311` L], `data/`, `logs/`, `output/`, `dist/`, `.agents/rules/` untouched)  
> **Sub Manager Heartbeat:** HEALTHY (`temp_prompt/titlebar_click_crash_fix/` & test caches pruned, `340/340` PASS, `13/13` `rules:check`, `0` leaks, `memory.md` `< 20 KB`)

### 0.0 Completed Task: Title Bar Click Fatal `_tkinter` `0xC0000409` Crash Fix (TASK-TITLEBAR-CLICK-CRASH-FIX-001)
1. **Root Cause Diagnosed (`AUTH-MGR-20261209-TITLEBAR-P1`):** `begin_native_drag()` in `core/win32_window.py` called `ReleaseCapture()` + synchronous `SendMessageW(hwnd, WM_NCLBUTTONDOWN [0x00A1], HTCAPTION [2], packed)` inside Tk `<ButtonPress-1>`, releasing the GIL (`tstate=NULL`) while `DefWindowProcW` entered a modal `SC_MOVE` loop on the Tk thread; when `UnifiedSentinelApp.after(100, _process_events)` fired inside that modal loop, `_tkinter` aborted with `Fatal Python error: PyEval_RestoreThread: ... current Python thread state is NULL` (`-1073740791` / `0xC0000409`). `gui/window_chrome_bridge.py` also invoked untyped 32-bit `ctypes.windll.user32` APIs.
2. **64-Bit Win32 APIs & Non-Blocking `PostMessageW` ([`core/win32_window.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/core/win32_window.py) — `301` L, `10,723` B, max fn `31` L):** Centralized 17 64-bit Win32 API signatures (`_configure_user32_window_apis()` with `_USER32_CONFIGURED_REF` identity tracking); added `_get_configured_user32()`, `_parse_hwnd()`, `_get_window_long()`, `_set_window_long()`, `resolve_top_level_hwnd()`, `apply_frameless_window_styles()`, `get_primary_work_area()`, `show_window_minimized()`; hardened `begin_native_drag()` to non-blocking `PostMessageW`.
3. **Coalesced Drag & Raw `ctypes` Removal ([`gui/window_chrome_bridge.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/gui/window_chrome_bridge.py) — `381` L, `13,980` B, max fn `25` L):** Eliminated synchronous `WM_NCLBUTTONDOWN` modal handoff (`_should_use_native_drag()` returns `False`), routing frameless drags via coalesced 64-bit `GetCursorPos` + `GetWindowRect` + `move_hwnd_pos` (`0x0015`) + `after_idle`/`8ms` anti-starvation; removed raw `ctypes`/`windll.user32` calls/constants, delegating HWND/styles/work-area/minimize to `core/win32_window.py`.
4. **Unit & Unmocked Live Smoke Coverage ([`tests/test_titlebar_drag_smooth.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/tests/test_titlebar_drag_smooth.py) — `399` L, `20,435` B; [`tests/test_titlebar_live_smoke.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/tests/test_titlebar_live_smoke.py) — `254` L, `8,931` B):** Aligned 3 native-drag unit tests (`PostMessageW`, `_should_use_native_drag == False`, `_assert_win32_window_64bit_apis()`); added 4 unmocked `-X faulthandler` child subprocess tests across all 6 titlebar surfaces, live drags/buttons, `tray`->`restore_master_window()`, & `begin_native_drag()`.

### 0.1 Historical Certified Milestones (Concise Archive)
1. **Smooth Title Bar Drag (`CHG-20261208-001`):** `get_draggable_widgets()` (`title_bar.py` `311` L), 64-bit drag/mouse helpers (`win32_window.py`), coalesced `after_idle`/`8ms` drag & `_cancel_pending_drag()` (`window_chrome_bridge.py`), `test_titlebar_drag_smooth.py`; **59** & **336/336** `pytest`, **321** `unittest`, **0** leaks.
2. **Re-enable DPMS & Keep Awake Defaults (`CHG-20261206-001` / `CHG-20261205-003`):** `MONITOR_DPMS_ENABLED=True` (`monitor_power.py` `77` L), `KEEP_AWAKE_ENABLED=True` + `ES_CONTINUOUS` release (`dashboard_actions.py`), `default_enabled=True` (`feature_registry.py`), `_resolve_keep_awake_button_state` (`dashboard_action_bridge.py`), `TestDpmsDefaultEnabledAndReversible` (`393` L); **57/57** & **289/289** `pytest`, **36/36** `unittest`, **0** leaks.
3. **Settings `Features` Label & Temp Disable (`CHG-20261205-002`):** `SUBTABS[6]=("features", "🧩 Features")` (`settings_view.py` `39`), `KEEP_AWAKE_ENABLED`/`MONITOR_DPMS_ENABLED` flags, dynamic bridge, `test_temp_disable_keep_awake_dpms.py`; **257–289** `pytest`, **0** leaks.
4. **Timer Only Transparent BG & Window (`CHG-20261205-001` / `CHG-20261204-002`):** `TRANSPARENT_KEY_COLOR="#010203"`, `timer_only_{fullscreen,mini}_transparent`, `set_transparent_background()`, `TimerOnlyWindow` (`fullscreen` + `156x156`/`148` `mini`), `timer_only_bridge.py`, tray `1007`/`1008`; **221–229** `pytest`, **0** leaks.
5. **`v1.1.0` & UX (`CHG-20261202-002..04-001`):** `c5f0a1c` (`SmartShutdown.exe` `55.38 MB`, `Setup` `24.71 MB`, GitHub `v1.1.0`), `Win32TrayIcon`, `ModernSlider` (17), `dashboard_actions.py`, `Interface` tab; **164–211** PASS.
6. **SQLite `v2`, Thermals/`iGPU` & Core (`CHG-20261125-001..1202-001`):** 5 tables + `VIEW` (`368` rows), `igpu_probe.py`, `windows_*_thermals.py`, `14`-mon SSOT, `data/`, `installer/`, `settings_store.py`; **78–346** PASS.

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
│   ├── analyzer.py / app_closer.py / app_targets.py / audio.py / console.py / dashboard_actions.py (190 L) / feature_registry.py (188 L) / input_hook.py / killer.py / models.py / process_tree.py / transcript_sentinel.py / waiting_gate.py / win32_window.py (301 L)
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
├── gui/                         # Unified Fluent Dark Tkinter App & Mini HUD
│   ├── __init__.py / app_event_bridge.py (328 L) / app_event_handlers.py (145 L) / countdown_overlay.py / dashboard_action_bridge.py (234 L) / history_bridge.py (103 L) / settings_window.py (357 L) / theme.py (105 L) / timer_only_bridge.py (180 L) / tray_lifecycle.py (136 L) / unified_app.py (327 L) / window_chrome_bridge.py (381 L)
│   ├── components/              # 33 root + timer_only/ (5: __init__ 33 L, contracts 112 L, fullscreen_view 182 L, mini_hud_view 188 L, window 226 L) + timer_only_window.py (26 L), title_bar.py (311 L), CircularGauge 278 L, Dashboard, Telemetry, History, Settings+Interface (149 L / 427 L / 244 L), ModernSlider, MiniHUD
│   └── dialogs/                 # __init__.py, close_confirm_dialog.py
├── tests/                       # conftest.py, test_titlebar_drag_smooth.py (399 L), test_titlebar_live_smoke.py (254 L), test_timer_only_{window,transparent_bg}.py, test_dashboard_dynamic_action.py, test_modern_slider_default_marker.py, test_settings_*.py, test_history_*.py (5), thermal/iGPU/tray/Tk suites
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
| 033–037 | Monitoring, Thermals & iGPU (`CHG-20261128-006..29-002`) | Unconditional probes, PyLHM crash, missing iGPU/NVMe/ACPI IOCTLs | `monitoring_registry` (`14`-mon SSOT), `igpu_probe`, `windows_*_thermals`, `wmi_com_scope` | Live thermal/iGPU & zero-exec gating | Phases 1–4 | `43–138` PASS, `14–17` rules |
| 038–041 | SQLite `v2` & Settings UX/Sliders (`CHG-20261202-001..004`) | Monolithic `v1`, hidden fields, unwired rules, stock `tk.Scale` | 5 tables + `VIEW` (`368` rows), `match_app_target`, `SlimScrollableFrame`, `ModernSlider` (17) | Normalized DB `v2` & Fluent Dark UI | Phases 1–6 | `157–184` PASS, `13–15` rules |
| 042–045 | Close/Tray, Slider Tick, DynBtn & `v1.1.0` (`CHG-20261202-005..04-001`) | Silent tray fail, no tick reset, static `(0,2)`, `1.0.0` metadata | `Win32TrayIcon`, `SLIDER_DEFAULT_MARKER*`, `dashboard_actions.py`, `SmartShutdown.exe` + `v1.1.0` | Live `v1.1.0` release & Grade A+ UX | Impl & QA | `197–211` PASS, `0` leaks |
| 046 | Timer Only Window (`CHG-20261204-002`) | Lacked 2-mode `TimerOnlyWindow`, `"timer_only"` default, & tray toggles | `compact=False` gauge, `timer_only/` (`156x156` Mini HUD + Fullscreen), `timer_only_bridge.py`, tray `1007`/`1008` | Fullscreen & `156x156` Mini HUD | Phases 1–4 | `221/221` (+46 sub), `13/13` rules |
| 047 | Timer Only Transparent BG (`CHG-20261205-001`) | `TimerOnlyWindow` lacked chroma-key transparent mode & `Interface` toggles | `TRANSPARENT_KEY_COLOR="#010203"`, `timer_only_{fullscreen,mini}_transparent`, `set_transparent_background()`, pill/menu + `Interface` sync | Live `'' <-> '#010203'` toggle, `0` drift | Phases 1–3 & QA3 | `229/229` (+48 sub), `13/13` rules |
| 048 | Temp Keep-Awake & DPMS (`CHG-20261205-002`) | Unconditional `SetThreadExecutionState` & DPMS lacked disable flags | `KEEP_AWAKE_ENABLED=False`, `MONITOR_DPMS_ENABLED=False`, `system_tray.py`, dynamic bridge | Reversible safe-off defaults | Phases 1–3 & QA2 | `40/40` & `257/257`, `0` leaks |
| 050 | Settings Features Label (`TASK-SETTINGS-FEATURES-LABEL-001`) | `SUBTABS[6]` had duplicate `⚡` emoji | Renamed `SUBTABS[6]` to `("features", "🧩 Features")`, aligned 2 test suites | Unique 🧩 icon, clean navigation | Impl & QA | `289/289` `pytest`, `13/13` rules |
| 051 | DPMS Off & Keep Awake On (`CHG-20261205-003`) | Keep Awake gated off while DPMS needed safe-off & `ES_CONTINUOUS` release | Kept `MONITOR_DPMS_ENABLED=False`, set `KEEP_AWAKE_ENABLED=True` + `ES_CONTINUOUS`, `default_enabled=True`, `_resolve_keep_awake_button_state` | DPMS safely off; Keep Awake default on | Impl & QA | `51/51` & `289/289`, `36/36` `unittest` |
| 052 | Re-enable DPMS & Keep Awake (`CHG-20261206-001`) | `MONITOR_DPMS_ENABLED=False` kept DPMS disabled by default | Set `MONITOR_DPMS_ENABLED=True` (`core/monitor_power.py:22`), `TestDpmsDefaultEnabledAndReversible` (`393` L) | DPMS & Keep Awake both default enabled | Impl & QA | `57/57` & `289/289`, `36/36` `unittest` |
| 054 | Smooth Title Bar Drag & Native DWM (`TASK-TITLEBAR-DRAG-SMOOTH-001` / `CHG-20261208-001`) | Title bar drag lacked full-surface targets, 64-bit Win32 DWM handoff, & motion coalescing | Persisted `left_cluster`/`right_cluster` & `get_draggable_widgets()` (`title_bar.py` `311` L); added 64-bit `get_cursor_pos`/`get_window_rect`/`move_hwnd_pos`/`is_primary_mouse_down`/`begin_native_drag` (`win32_window.py` `194` L); added native DWM handoff (`"break"`) + `after_idle`/`8ms` coalesced fallback + `_cancel_pending_drag()` (`window_chrome_bridge.py` `414` L); authored `test_titlebar_drag_smooth.py` (`364` L) | Zero-lag native Windows title bar drag + smooth fallback; `0` diff in `unified_app.py` | Gate..QA3 & Sync | `59` (`+8` sub) & `336/336` `pytest`, `321` `unittest`, `13/13` rules, `0` leaks |
| 055 | Title Bar Click `_tkinter` `0xC0000409` Crash Fix (`TASK-TITLEBAR-CLICK-CRASH-FIX-001` / `CHG-20261209-001`) | `begin_native_drag()` synchronous `SendMessageW(WM_NCLBUTTONDOWN)` released GIL (`tstate=NULL`) inside modal `SC_MOVE` causing `0xC0000409` abort on `after()` timer; untyped 32-bit `windll.user32` calls in bridge | Centralized 17 64-bit Win32 APIs + HWND/style/work-area/minimize helpers & `PostMessageW` (`win32_window.py` `301` L); set `_should_use_native_drag() == False`, removed raw `ctypes`, & routed coalesced drag (`window_chrome_bridge.py` `381` L); aligned `test_titlebar_drag_smooth.py` (`399` L) & added `-X faulthandler` `test_titlebar_live_smoke.py` (`254` L) | Crash-free frameless title bar clicks/drags & typed 64-bit Win32 calls; `0` diff in `unified_app.py`/`title_bar.py` | P1–P3, QA1 & Sync | `39/39` & `340/340` `pytest`, `325/325` `unittest`, `4/4` live smoke, `13/13` rules, `0` leaks |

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