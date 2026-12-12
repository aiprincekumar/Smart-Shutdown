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
> **Active Task ID:** `TASK-SMART-SHUTDOWN-HYGIENE-GIT-PUSH-001` (Repo Hygiene Cleanup, `.gitignore` Update, `gitleaks` Scan & GitHub Push)  
> **Verification Gates:** `AUTH-MGR-20261212-GITPUSH-001` (`CHG-20261212-002`, `S.No 062`), prior `AUTH-MGR-20261212-SMOOTH-QA2` (`GRADE_A_PLUS`)  
> **Current Gate State:** `READY_FOR_COMMIT_AND_PUSH`  
> **Phase:** Step 3 Pre-Commit Sync (`CHG-20261212-002` / `S.No 062`) -> Scoped Commits & `git push origin master`  
> **Test Status:** `gitleaks (--no-git & git) 0 leaks (exit 0), 13/13 rules:check (exit 0); prior QA: 431/431 pytest, 416/416 unittest, live 1/1`  
> **Status:** `PRE_PUSH_SYNC` (`=` & `changes_log/daily/2026-12-09.md` removed; `.gitignore` updated; `core/`/`gui/`/`tests/`/`scripts/`/`.agents/rules/`/`scratch/`/`data/`/`logs/`/`output/`/`dist/`/`temp_prompt/` preserved)  
> **Sub Manager Heartbeat:** HEALTHY (`0` leaks, `13/13` `rules:check`, `origin/master == d6bb296`, `memory.md` `< 20 KB`)

### 0.0 Completed Task: Smooth Atomic Reveal & Single-Pass Render (`TASK-TRAY-RESTORE-SMOOTH-RENDER-001`)
1. **Win32 Redraw & Atomic Reveal (`P1`):** Added `RedrawWindow`/`freeze_window_redraw` ([`win32_window.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/core/win32_window.py) `414` L); extracted [`window_reveal_staging.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/gui/window_reveal_staging.py) (`114` L: withdrawn flush -> `alpha=0.0` -> `deiconify` -> `apply_titlebar_mode` -> `redraw_window_now` -> alpha restore); froze `toggle_maximize_restore` + idempotent `apply_titlebar_mode` ([`window_chrome_bridge.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/gui/window_chrome_bridge.py) `432` L).
2. **Pill Cache & Single-Pass Dashboard (`P2`):** Added `lru_cache(96)` `_render_pill_rgb_cached` ([`pill_renderer.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/gui/components/pill_renderer.py) `101` L), lazy hover/pressed & `target_width` ([`pill_button.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/gui/components/pill_button.py) `322` L), width plan ([`dashboard_action_grid.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/gui/components/dashboard_action_grid.py) `196` L), `_applied_column_mode` guard & single pass (`dashboard_layout.py` `344` L, `dashboard_view.py` `319` L).
3. **Lazy Tabs, Lifecycle & Tests (`P3A–QA2`):** Added `flush(target_size=...)` + lazy `sync_active_tab` (`responsive_controller.py` `320` L), withdrawn startup/restore via `reveal_staged_window` (`unified_app.py` `309` L, `tray_lifecycle.py` `365` L), alpha-staged snapshot-first `TimerOnlyWindow` (`window.py` `264` L, `timer_only_bridge.py` `204` L), & 5 suites (`smooth_render_fakes.py` `160` L, `test_tray_restore_smooth_render.py` `289` L, `test_pill_cache_and_dashboard_reflow.py` `297` L, `test_tray_restore_lifecycle_e2e.py` `338` L, `test_responsive_lazy_tabs.py` `77` L).

### 0.1 Historical Certified Milestones (Concise Archive)
1. **Close-to-Tray DND P1–2 (`CHG-20261210-001..1211-001`):** `win32_tray_hide.py` (`248` L), `tray_dock_transition.py` (`49` L), `win32_tray_fakes.py`, DND suites (`S.No 059–060`); **407/407** `pytest`, **392/392** `unittest`, `WinSta0\Default` `s1-s5`.
2. **Maximized Gauge & HiDPI (`CHG-20261209-003..004`):** `MAX_GAUGE_SIZE=2000`, `_compute_wide_regime`, `fit_center_font_sizes`, `dashboard_action_grid.py`, `Per-Monitor V2` (`win32_dpi.py` `124` L), `975x650` @120 DPI; **384–392** `pytest`.
3. **Responsive Hybrid UI & TitleBar (`CHG-20261208-001..1209-002`):** `BreakpointTier`, `FontRegistry`, `ResponsiveLayoutController`, `PostMessageW` + 17 Win32 APIs (`d6bb296`); **336–378** `pytest`.
4. **DPMS, Keep Awake & Timer Only (`CHG-20261204-002..1206-001`):** `MONITOR_DPMS_ENABLED=True`, `KEEP_AWAKE_ENABLED=True`, `SUBTABS[6]`, `TRANSPARENT_KEY_COLOR="#010203"`, `TimerOnlyWindow`; **221–289** `pytest`.
5. **Release `v1.1.0`, SQLite `v2` & Thermals (`CHG-20261125-001..1204-001`):** `c5f0a1c` (`SmartShutdown.exe` `55.38 MB`, `v1.1.0`), 5 tables + `VIEW`, `igpu_probe`, `windows_*_thermals`, `14`-mon SSOT, `data/`, `installer/`; **78–346** PASS.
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
├── core/                        # Modular backend engine & legacy dialog (55 .py files: 45 root + 10 in history/)
│   ├── __init__.py              # Package facade & public API (DATA_DIR, APP_DIR, DEFAULT_HISTORY_FILE, IGpuProbe, monitoring SSOT)
│   ├── analyzer.py / app_closer.py / app_targets.py / audio.py / console.py / dashboard_actions.py (190 L) / feature_registry.py (188 L) / input_hook.py / killer.py / models.py / process_tree.py / transcript_sentinel.py / waiting_gate.py / win32_dnd_state.py (122 L) / win32_dpi.py (124 L) / win32_tray_hide.py (248 L) / win32_window.py (414 L)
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
│   ├── __init__.py / app_event_bridge.py (328 L) / app_event_handlers.py (145 L) / countdown_overlay.py / dashboard_action_bridge.py (234 L) / history_bridge.py (103 L) / responsive.py (251 L) / responsive_controller.py (320 L) / responsive_fonts.py (139 L) / settings_window.py (357 L) / theme.py (121 L) / timer_only_bridge.py (204 L) / tray_dock_transition.py (49 L) / tray_lifecycle.py (365 L) / unified_app.py (309 L) / window_chrome_bridge.py (432 L) / window_reveal_staging.py (114 L)
│   ├── components/              # 43 root (incl. 10 helpers) + timer_only/ (5; window.py 264 L) + timer_only_window.py (26 L), title_bar.py (315 L), gauge_geometry.py 152 L, CircularGauge 227 L, pill_renderer.py 101 L, PillButton 322 L, dashboard_action_grid.py 196 L, dashboard_layout.py 344 L, Dashboard 319 L, Telemetry 197 L, History 215 L, Settings 344 L, ModernSlider 297 L, MiniHUD
│   └── dialogs/                 # __init__.py, close_confirm_dialog.py
├── tests/                       # conftest.py, helpers/{win32_tray_fakes,smooth_render_fakes}.py (166/160 L), test_responsive_{foundation,widgets,views,normal_mode_regression,maximized_gauge,lazy_tabs}.py (387/322/272/233/291/77 L), test_tray_restore_{smooth_render,lifecycle_e2e}.py (289/338 L), test_pill_cache_and_dashboard_reflow.py (297 L), test_titlebar_{drag_smooth,live_smoke}.py, test_timer_only_*.py, test_tray_{notification_dnd_safety,close_dnd_regression}.py, test_startup_tray_silent_tab.py, test_settings/history/thermal/iGPU suites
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
| 046–048 | Timer Only, Transparent BG & Safe Flags (`CHG-20261204-002..05-002`) | Lacked 2-mode `TimerOnlyWindow`, chroma-key BG, & reversible DPMS/KeepAwake flags | `compact=False` gauge, `timer_only/` (`156x156` Mini+Fullscreen), `TRANSPARENT_KEY_COLOR="#010203"`, `KEEP_AWAKE_ENABLED`/`MONITOR_DPMS_ENABLED` flags | Fullscreen/Mini transparent HUD & safe flags | Phases 1–3 & QA | `221–257` PASS, `0` leaks |
| 050–052 | Features Tab, Keep Awake & DPMS On (`CHG-20261205-003..06-001`) | Duplicate `⚡` on `SUBTABS[6]`; DPMS/KeepAwake defaults misaligned | `("features", "🧩 Features")`, `KEEP_AWAKE_ENABLED=True` + `ES_CONTINUOUS`, `MONITOR_DPMS_ENABLED=True`, `TestDpmsDefaultEnabledAndReversible` | Unique tab & both safety defaults enabled | Impl & QA | `289/289` `pytest`, `13/13` rules |
| 054 | Smooth Title Bar Drag (`CHG-20261208-001`) | Lacked full-surface targets, 64-bit DWM handoff, & coalescing | `get_draggable_widgets()` (`title_bar.py`), 64-bit drag helpers (`win32_window.py`), `after_idle`/`8ms` fallback + `_cancel_pending_drag()` (`window_chrome_bridge.py`), `test_titlebar_drag_smooth.py` | Smooth frameless drag; `0` diff in `unified_app.py` | Gate..QA3 & Sync | `336/336` `pytest`, `321` `unittest`, `0` leaks |
| 055 | Title Bar `0xC0000409` Crash Fix (`CHG-20261209-001`) | Synchronous `SendMessageW(WM_NCLBUTTONDOWN)` modal `SC_MOVE` GIL release (`tstate=NULL`) aborted `after()` timer; untyped `windll.user32` | 17 64-bit Win32 APIs + `PostMessageW` (`win32_window.py` `301` L); `_should_use_native_drag()==False` coalesced drag (`window_chrome_bridge.py` `381` L); `test_titlebar_{drag_smooth,live_smoke}.py` | Crash-free title bar clicks/drags & typed 64-bit Win32 calls | P1–P3, QA1 & Sync | `340/340` `pytest`, `325/325` `unittest`, `4/4` smoke, `0` leaks |
| 056 | DPI-Aware 3-Tier Responsive UI (`CHG-20261209-002`) | Fixed geometry, raw fonts & static widgets lacked `<760`/`>=1200` scaling | Zero-Tk `win32_dpi`/`responsive`, `FontRegistry`, `80ms` controller, `minsize(580,480)`, 9 helpers + 20 views/widgets, 3 responsive suites | DPI-aware 3-tier UI (`600x480`..`1440x900`) w/ `780x520` parity | Wave 1–2 | `378/378` `pytest`, `363/363` `unittest`, `82/82` Rule 28 |
| 057 | HiDPI Normal Mode & Action Pills (`CHG-20261209-003`) | `Per-Monitor V2` shrank window; pills lacked floors & 2x3 `minsize`/Maximize flush | `is_dpi_awareness_active`, `compute_dpi_window_bounds`, `compute_dpi_compensated_metrics`, pill floors (`pill_button.py`), `sync_action_grid_layout`, Maximize flush, `test_responsive_normal_mode_regression.py` | `975x650`, `335` gauge, `50` pill @120 DPI (`1.25x`), `0` overlap | P1–P2, QA1 | `384/384` `pytest`, `369/369` `unittest`, `13/13` rules |
| 058 | Maximized Gauge Scaling (`TASK-MAXIMIZED-GAUGE-SCALING-001` / `CHG-20261209-004`) | Hard `420px` cap, width-only math & bottom grid blocked wide/HiDPI gauge growth | `MAX_GAUGE_SIZE=2000`, `_compute_wide_regime(w,h)`, `fit_center_font_sizes`, `_fit_center_labels_to_inner_ring`, `dashboard_action_grid.py` (`149` L), `side="bottom"` clamping, `test_responsive_maximized_gauge.py` | Proportional scaling (`685px`@1x, `639px`@1.25x, `0` overlap) & `<=420` parity | P1–P3, QA1 | `392/392` `pytest`, `377/377` `unittest`, `4` smoke, `0` leaks |
| 059 | Close-to-Tray DND P1 (`CHG-20261210-001`) | Fullscreen `TimerOnlyWindow` visible; direct `SW_HIDE` on `WS_EX_APPWINDOW`/`TOPMOST` | `win32_tray_hide.py` Z-order handoff & `SWP_ASYNCWINDOWPOS`; 10 Win32 APIs; `hide_fullscreen_timer_only`; `test_tray_close_dnd_regression.py` | P1 tray hide hardening (`WinSta0\Default` flagged; `S.No 060`) | P1–P2, QA1 | `399/399` `pytest`, `384/384` `unittest`, `0` leaks |
| 060 | Reopened Tray DND (`CHG-20261211-001`) | `Shell_TrayWnd` fallback, `WS_EX_TOOLWINDOW`, async `~25-32ms` race, `WS_POPUP` `WNF=2` | Sync `set_window_tool_stealth`, `tray_dock_transition.py`, `hide_fullscreen_timer_only -> bool`, `win32_tray_fakes.py` + DND suites | Visible `ShellExperienceHost` toasts (`WNF=0, QUNS=5`) `s1-s5` | P1–P4, QA1 | `407/407` `pytest`, `392/392` `unittest`, `WinSta0\Default` |
| 061 | Smooth Atomic Reveal (`CHG-20261212-001`) | Unwithdrawn startup/TimerOnly, post-map reveal, unfrozen max/restore, 4-tab/36x pill storm | `WM_SETREDRAW`/`freeze_window_redraw`, `window_reveal_staging.py`, sync max/restore, LRU pill cache, `sync_active_tab`, 5 test suites | Atomic cold start, tray restore, max/restore & fullscreen `TimerOnly` | P1–QA2 | `431/431` `pytest`, `416/416` `unittest`, live `1/1`, `0` leaks |
| 062 | Repo Hygiene, `.gitignore` & Push (`CHG-20261212-002`) | Stray `=` & dup `daily/2026-12-09.md`; unignored `scratch/`, `.coverage`, tool caches; unpushed milestones | Removed `=` & `daily/2026-12-09.md`, updated `.gitignore`, 5-tier `CHG-20261212-002`, scoped commits + `git push origin master` | Clean working tree synced to `origin/master` w/ `0` leaks | Step 1–4 | `gitleaks` `0`, `13/13` `rules:check`, 3-pt proof |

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
