## [CHG-20261209-001] - 2026-12-09 17:11:08
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261209-001_2026-12-09_17-11-08.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-12-09/change_CHG-20261209-001_2026-12-09_17-11-08.md)
- **Target Scope:** `core/win32_window.py` (`301` L, `10,723` B), `gui/window_chrome_bridge.py` (`381` L, `13,980` B), `tests/test_titlebar_drag_smooth.py` (`399` L, `20,435` B), `tests/test_titlebar_live_smoke.py` (`254` L, `8,931` B), `memory.md` (`S.No 055`), `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Completed Title Bar Click Fatal `_tkinter` `0xC0000409` Crash Fix (`TASK-TITLEBAR-CLICK-CRASH-FIX-001` / `AUTH-MGR-20261209-TITLEBAR-P1..P3` / QA `AUTH-MGR-20261209-TITLEBAR-QA1` / Sync `AUTH-MGR-20261209-TITLEBAR-SYNC1`): diagnosed synchronous `SendMessageW(WM_NCLBUTTONDOWN)` modal `SC_MOVE` GIL release (`tstate=NULL`) crashing `_tkinter` on `UnifiedSentinelApp.after(100, _process_events)` and untyped 32-bit `windll.user32` calls in `gui/window_chrome_bridge.py`; centralized 17 64-bit Win32 APIs (`_USER32_CONFIGURED_REF`), added `_get_configured_user32()`, `_parse_hwnd()`, `_get_window_long()`, `_set_window_long()`, `resolve_top_level_hwnd()`, `apply_frameless_window_styles()`, `get_primary_work_area()`, & `show_window_minimized()`, and hardened `begin_native_drag()` to non-blocking `PostMessageW` in `core/win32_window.py` (`301` L); eliminated synchronous `WM_NCLBUTTONDOWN` modal handoff (`_should_use_native_drag()` returns `False`), removed raw `ctypes`/`windll.user32` calls, and routed drags via coalesced 64-bit `GetCursorPos` + `GetWindowRect` + `move_hwnd_pos` (`0x0015`) + `after_idle`/`8ms` anti-starvation in `gui/window_chrome_bridge.py` (`381` L); aligned 3 unit tests in `tests/test_titlebar_drag_smooth.py` (`399` L) and added 4 unmocked `-X faulthandler` live child subprocess tests in `tests/test_titlebar_live_smoke.py` (`254` L) with `0` diff in `gui/unified_app.py` & `gui/components/title_bar.py`; pruned `temp_prompt/titlebar_click_crash_fix/` & test caches; and synced 5-tier `changes_log/` + dual `memory.md` (`S.No 055`); committed & pushed to origin/master.
- **Verification:** `39/39` targeted `pytest` (`32.31s`), `340/340` full `pytest` + `75` subtests (`127.80s`, `0` skipped), `325/325` full `unittest discover` (`113.788s`, `OK`), `4/4` `.local\bin\python.exe -X faulthandler` live smoke (`14.587s`), `py_compile` (`6` files) & `smart_shutdown.py --help` `exit 0`, `npm run rules:check` **13/13 PASS**, `gitleaks` **0** leaks (`--redact` & `--no-git --redact`).

---
## [CHG-20261208-001] - 2026-12-08 03:32:54
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261208-001_2026-12-08_03-32-54.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-12-08/change_CHG-20261208-001_2026-12-08_03-32-54.md)
- **Target Scope:** `gui/components/title_bar.py` (`311` L, `15,601` B), `core/win32_window.py` (`194` L, `6,331` B), `gui/window_chrome_bridge.py` (`414` L, `15,297` B), `tests/test_titlebar_drag_smooth.py` (`364` L, `18,613` B), `memory.md` (`S.No 054`), `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Completed Smooth Title Bar Drag & Native Win32 DWM Handoff (`TASK-TITLEBAR-DRAG-SMOOTH-001` / `AUTH-MGR-20261208-TITLEBAR-001` / QA `AUTH-MGR-20261208-TITLEBAR-QA3` / Sync `AUTH-MGR-20261208-TITLEBAR-SYNC1`): persisted `left_cluster`/`right_cluster` (`fill="both", expand=True`) & added button-excluding `get_draggable_widgets()` in `gui/components/title_bar.py` (`311` L); extended `_configure_user32_window_apis()` with `hasattr`-guarded 64-bit signatures & added `get_cursor_pos()`, `get_window_rect()`, `move_hwnd_pos()`, `is_primary_mouse_down()`, and `begin_native_drag()` in `core/win32_window.py` (`194` L); implemented idempotent drag bindings, zero-lag native Win32 DWM handoff + `"break"`, coalesced `after_idle` + `8ms` anti-starvation fallback, and `_cancel_pending_drag()` in `gui/window_chrome_bridge.py` (`414` L); authored 10-test `tests/test_titlebar_drag_smooth.py` (`364` L, max fn `45` L) leaving `gui/unified_app.py` & `tests/test_titlebar_and_maximize.py` at `0` diff; pruned `temp_prompt/titlebar_drag_smooth_fix/` & test caches; and synced 5-tier `changes_log/` + dual `memory.md` (`S.No 054`) with no Git commit/push.
- **Verification:** `59 passed, 8 subtests passed in 21.76s` targeted `pytest` (`5` suites), `336 passed in 105.43s` full `pytest` (`0` failed, `0` skipped), `321` full `unittest discover` (`91.808s`, `OK`), `py_compile` (`6` files) & `smart_shutdown.py --help` `exit 0`, `npm run rules:check` **13/13 PASS**, `gitleaks` **0** leaks (`--redact` & `--no-git --redact`).

---
## [CHG-20261206-001] - 2026-12-06 00:12:40
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261206-001_2026-12-06_00-12-40.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-12-06/change_CHG-20261206-001_2026-12-06_00-12-40.md)
- **Target Scope:** `core/monitor_power.py` (`77` L, `2,714` B), `tests/test_temp_disable_keep_awake_dpms.py` (`393` L, `20,866` B), `memory.md` (`S.No 052`), `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Completed Re-enable Toggle Monitor (DPMS) While Keeping Keep Awake Enabled (`TASK-REENABLE-DPMS-KEEP-AWAKE-ON-001` / `AUTH-MGR-20261205-REENABLE-DPMS-QA1` / Impl `AUTH-MGR-20261205-REENABLE-DPMS-001`): updated `core/monitor_power.py` line 22 `MONITOR_DPMS_ENABLED: bool = False` -> `True` (`77` L, `2,714` B) while leaving `core/dashboard_actions.py` (`KEEP_AWAKE_ENABLED=True`, `190` L), `core/feature_registry.py` (`default_enabled=True`, `188` L), `gui/dashboard_action_bridge.py` (`234` L), `data/`, `logs/`, `output/*.exe`, `dist/`, and `.agents/rules/` untouched; updated `tests/test_temp_disable_keep_awake_dpms.py` (`393` L, `20,866` B; renamed `TestDpmsDefaultDisabledAndReversible` -> `TestDpmsDefaultEnabledAndReversible` with 5 mocked tests + 7 preserved `TestKeepAwakeDefaultAndReversible` tests), pruned test caches, and synced 5-tier `changes_log/` + dual `memory.md` (`S.No 052`) with no Git commit/push.
- **Verification:** `57/57` targeted `pytest` (`7` suites, +13 subtests, `11.69s`), `36/36` targeted `unittest` (`4` suites, `5.870s`), `289/289` full `pytest` (+75 subtests, `98.84s`, `0` failed, `0` skipped), `py_compile` & `--help` `exit 0`, `npm run rules:check` **13/13 PASS**, `gitleaks` **0** leaks (`--redact` & `--no-git --redact`).

---
## [CHG-20261205-003] - 2026-12-05 22:45:41
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261205-003_2026-12-05_22-45-41.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-12-05/change_CHG-20261205-003_2026-12-05_22-45-41.md)
- **Target Scope:** `core/{monitor_power,dashboard_actions,feature_registry}.py`, `gui/dashboard_action_bridge.py`, `data/smart_shutdown_settings.json`, `tests/test_{temp_disable_keep_awake_dpms,bugfixes_dpms_thermal_startup,history_all_events_wiring,power_features_gate,settings_features_subtab,dashboard_dynamic_action}.py`, `memory.md` (`S.No 051`), `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Completed Disable DPMS Monitor-Off & Enable Keep Awake Defaults (`TASK-TOGGLE-DPMS-OFF-KEEP-AWAKE-ON-001` / `AUTH-MGR-20261205-DPMS-KA-QA1` / Impl `AUTH-MGR-20261205-DPMS-KA-001`): kept `MONITOR_DPMS_ENABLED=False` (`core/monitor_power.py` `77` L), enabled `KEEP_AWAKE_ENABLED=True` & unblocked `enabled=False` `ES_CONTINUOUS` release + `_invoke_thread_execution_state` (`core/dashboard_actions.py` `190` L), set `keep_awake` `default_enabled=True` (`core/feature_registry.py` `188` L) & `"keep_awake": true` (`data/smart_shutdown_settings.json` `88` L), added `_resolve_keep_awake_button_state` & `ES_CONTINUOUS` release (`gui/dashboard_action_bridge.py` `234` L), aligned 6 test suites (`348`/`88`/`316`/`315`/`207`/`307` L), pruned test caches, and synced 5-tier `changes_log/` + dual `memory.md` (`S.No 051`) leaving `output/*.exe`, `dist/`, `logs/`, and `.agents/rules/` untouched.
- **Verification:** `51/51` targeted `pytest` (+8 subtests, `9.29s`), `289/289` full `pytest` (+75 subtests, `97.02s`), `36/36` targeted `unittest` (`5.859s`), `py_compile` & `--help` `exit 0`, `npm run rules:check` **13/13 PASS**, `gitleaks` **0** leaks (`--no-git` & git history).

---
## [CHG-20261205-001] - 2026-12-05 00:54:11
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261205-001_2026-12-05_00-54-11.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-12-05/change_CHG-20261205-001_2026-12-05_00-54-11.md)
- **Target Scope:** `core/config.py` (`226` L), `gui/{app_event_bridge,settings_window,theme,timer_only_bridge}.py`, `gui/components/{circular_gauge,settings_deck,settings_interface_grid,settings_view}.py`, `gui/components/timer_only/{__init__,contracts,fullscreen_view,mini_hud_view,window}.py`, `tests/test_{timer_only_window,timer_only_transparent_bg}.py`, `temp_prompt/timer_only_transparent_bg/` (pruned), `memory.md` (`S.No 047`), `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*` (`gui/components/mini_overlay.py`, `gui/unified_app.py`, & `core/system_tray.py` untouched)
- **Summary:** Completed Toggleable Transparent Background for Two-Mode `Timer Only` Window (`TASK-TIMER-ONLY-TRANSPARENT-BG-001` / `AUTH-MGR-20261204-TO-TRANSP-QA3` / `AUTH-MGR-20261204-TO-TRANSP-REL`): added `TRANSPARENT_KEY_COLOR = "#010203"` (`gui/theme.py` `105` L), persisted `timer_only_fullscreen_transparent` & `timer_only_mini_transparent` (`core/config.py` `226` L), added `set_transparent_background()` circular backing disc (`circular_gauge.py` `278` L), implemented Windows `-transparentcolor` toggling across `TimerOnlyWindow` (`contracts.py` `112` L, `fullscreen_view.py` `182` L toggle pill & floating hint, `mini_hud_view.py` `188` L right-click menu & cyan rim, `window.py` `226` L, `__init__.py` `33` L) and `gui/timer_only_bridge.py` (`180` L) with bidirectional `Settings > Interface` sync (`settings_interface_grid.py` `149` L, `settings_view.py` `427` L, `settings_deck.py` `244` L, `settings_window.py` `357` L, `app_event_bridge.py` `328` L), authored `test_timer_only_transparent_bg.py` (`317` L) & aligned `test_timer_only_window.py` (`287` L), pruned `temp_prompt/timer_only_transparent_bg/` (keeping `README.md`) & caches, and synced 5-tier `changes_log/` + dual `memory.md` (`S.No 047`) leaving `mini_overlay.py`, `unified_app.py`, & `system_tray.py` untouched.
- **Verification:** `pytest -v` **229 passed, 48 subtests passed** (`62.00s`), `unittest discover` **229/229** (`55.832s`), `--help` `exit code 0`, live Tk `-transparentcolor` cycle (`'' -> '#010203' -> ''`, `0` `TclError`), `py_compile` `16/16` & Rule 28 `54/54` fn PASS, `npm run rules:check` **13/13 PASS**, `gitleaks` **0** leaks (`--redact` & `--no-git --redact`).

---

## [CHG-20261204-002] - 2026-12-04 03:52:28
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261204-002_2026-12-04_03-52-28.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-12-04/change_CHG-20261204-002_2026-12-04_03-52-28.md)
- **Target Scope:** `core/{dashboard_actions,system_tray}.py`, `gui/{app_event_bridge,app_event_handlers,dashboard_action_bridge,settings_window,timer_only_bridge,tray_lifecycle,unified_app}.py`, `gui/components/{__init__,circular_gauge,settings_deck,settings_interface_grid,timer_only_window}.py`, `gui/components/timer_only/*`, `tests/test_{dashboard_dynamic_action,timer_only_window,window_close_and_tray_regression}.py`, `memory.md` (`S.No 046`), `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Completed Dedicated Two-Mode `"Timer Only"` Window, `Settings > Interface` Default & Tray Toggles (`TASK-TIMER-ONLY-WINDOW-001` / `AUTH-MGR-20261204-TIMER-QA1`): added `compact=False` `< 200px` scaling to `CircularCountdownGauge` (`249` L; `>= 240px` unchanged), built modular `gui/components/timer_only/` (`contracts.py` `70` L `156x156`/`148`, `fullscreen_view.py` `115` L, `mini_hud_view.py` `103` L, `window.py` `151` L, `__init__.py` `25` L) + `timer_only_window.py` (`26` L), created `gui/timer_only_bridge.py` (`106` L), added 8th `"timer_only"` spec & `DEFAULT_DASHBOARD_ACTION = "timer_only"` (`dashboard_actions.py` `172` L; aligned `settings_interface_grid.py`, `settings_deck.py`, `settings_window.py`, `dashboard_action_bridge.py`), exposed tray `1007`/`1008` (`system_tray.py` `232` L), wired live sync + `update_title_bar_ai` + restore/teardown (`unified_app.py`, `app_event_bridge.py`, `app_event_handlers.py`, `tray_lifecycle.py`), authored `test_timer_only_window.py` (`276` L) & aligned 2 suites, pruned `temp_prompt/timer_only_window/` (keeping `README.md`) & caches, and synced 5-tier `changes_log/` + dual `memory.md` (`S.No 046`).
- **Verification:** `unittest discover` **221/221** (`52.551s`, `0` skips), `pytest` **221/221** (+ `46` subtests, `59.54s`), `--help` `exit code 0`, `npm run rules:check` **13/13 PASS**, `gitleaks` **0** leaks (`--redact` & `--no-git --redact`).

---

## [CHG-20261204-001] - 2026-12-04 02:46:40
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261204-001_2026-12-04_02-46-40.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-12-04/change_CHG-20261204-001_2026-12-04_02-46-40.md)
- **Target Scope:** `pyproject.toml`, `package.json`, `installer/{build_optimized.bat,smart_shutdown.iss,RELEASE_v1.1.0.md}`, `README.md`, `CHANGELOG.md`, `.gitleaksignore`, `output/Setup_Smart_Shutdown_v1.1.0.exe`, `dist/smart_shutdown.dist/SmartShutdown.exe`, GitHub Release `v1.1.0`, `memory.md` (`S.No 045`), `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Independent Level 4 QA & Post-Release Governance Sync for `Smart Shutdown v1.1.0` (`TASK-BUILD-EXE-GITHUB-RELEASE-001` / `AUTH-MGR-20261204-REL110-QA`): verified release commit `c5f0a1c` & tag `v1.1.0` (`542fc78`), Nuitka standalone `SmartShutdown.exe` (`58,074,624` B / `55.38 MB`, SHA-256 `0A17D0A297F10384C365CB047237550235F18E5F4ADD4826411E722003D978EB`, bundled `.ico` + `PyLibreHardwareMonitorLib\dll`, `--help` `exit 0`), Inno Setup 6 `Setup_Smart_Shutdown_v1.1.0.exe` (`25,914,513` B / `24.71 MB`, SHA-256 `7CC63651E8A32BC98029BD58BA137D85054CC6DF37D681225E918061C87D4923`), live GitHub Release [`v1.1.0`](https://github.com/aiprincekumar/Smart-Shutdown/releases/tag/v1.1.0) (`isDraft=false`, `HTTP/1.1 200 OK`, `Content-Length: 25914513` byte-matched), pruned `temp_prompt/build_exe_and_github_release/` (keeping `temp_prompt/README.md`) & test caches while preserving `output/*.exe`/`dist/`/`data/`/`PID 2844`, and synced 5-tier `changes_log/` + dual `memory.md` (`S.No 045`).
- **Verification:** `pytest` **211/211** (+ 41 subtests, `58.90s`), `unittest discover` **211/211** (`55.062s`, `0` skips, `0` errors), `SmartShutdown.exe --help` / `py_compile` / `smart_shutdown.py --help` `exit code 0`, `npm run rules:check` **13/13 PASS**, `gitleaks` **0** leaks (`--redact` & `--no-git --redact`), `README` `30/30` relative links PASS.

---

## [CHG-20261203-002] - 2026-12-04 00:04:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261203-002_2026-12-04_00-04-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-12-03/change_CHG-20261203-002_2026-12-04_00-04-00.md)
- **Target Scope:** `core/dashboard_actions.py` (`162` L), `core/config.py` (`228` L), `gui/dashboard_action_bridge.py` (`139` L), `gui/app_event_bridge.py` (`296` L), `gui/unified_app.py` (`298` L), `gui/components/dashboard_view.py` (`349` L), `gui/components/settings_interface_grid.py` (`105` L), `gui/components/settings_view.py` (`400` L), `gui/components/settings_deck.py` (`241` L), `tests/test_dashboard_dynamic_action.py` (`246` L), `tests/test_settings_monitoring_tab.py` (`362` L), `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Completed Dashboard Dynamic Action Button & Settings `Interface` Sub-Tab (`TASK-DASHBOARD-DYNAMIC-ACTION-INTERFACE-001` / QA `AUTH-MGR-20261203-DYNBTN-QA3`): added 7-action `DASHBOARD_ACTION_SPECS` SSOT (`core/dashboard_actions.py` `162` L) and persisted `dashboard_custom_button_action` (`core/config.py` `228` L); added `gui/dashboard_action_bridge.py` (`139` L; `_ACTION_HANDLERS`, `execute_shutdown()`, `is_running_under_test()` guard, Keep-Awake cleanup) and upgraded `DashboardView` slot `(0, 2)` (`349` L, `set_custom_action()`, `btn_monitor` alias), keeping `UnifiedSentinelApp._on_toggle_monitor_clicked()` isolated for Tray DPMS (`298` L) and syncing on Save (`296` L); built 6th `Interface` sub-tab (`settings_interface_grid.py` `105` L, `settings_view.py` `400` L) and updated `SettingsDeck.get_config()` (`241` L); authored `tests/test_dashboard_dynamic_action.py` (`246` L) & aligned `test_settings_monitoring_tab.py` (`362` L), pruned `temp_prompt/dashboard_dynamic_action_button/`, and synced dual `memory.md` (`S.No 044`).
- **Verification:** `pytest` **211/211** (+ 41 subtests, `55.06s`), `unittest discover` **211/211** (`49.131s`, 0 skips, 0 errors), `py_compile` & `--help` `exit code 0`, `npm run rules:check` **13/13 PASS**, `gitleaks` **0** leaks (`--redact` & `--no-git --redact`), `exit code 0`.

---

## [CHG-20261203-001] - 2026-12-03 01:28:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261203-001_2026-12-03_01-28-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-12-03/change_CHG-20261203-001_2026-12-03_01-28-00.md)
- **Target Scope:** `gui/theme.py` (`102` L), `gui/components/modern_slider.py` (`459` L), `gui/components/settings_card_builders.py` (`420` L), `gui/components/settings_deck.py` (`240` L), `gui/settings_window.py` (`353` L), `tests/test_modern_slider_default_marker.py` (`145` L), `tests/test_settings_sliders_ux.py` (`360` L), `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Completed ModernSlider Default Value Marker & Click-to-Reset (`TASK-MODERN-SLIDER-DEFAULT-MARKER-001` / `AUTH-MGR-20261203-SLIDER-REL-001`, QA `AUTH-MGR-20261203-SLIDER-QA-002`): added `SLIDER_DEFAULT_MARKER*` tokens in `gui/theme.py` (`102` L) and extended `ModernSlider` (`gui/components/modern_slider.py` `459` L) with `SliderSpec.default_value`, `_draw_default_marker()` (`default_marker` tick + center dot), `_is_default_marker_hit()` (`7x11px`), hover highlight, `reset_to_default()`, and `4px` drag-guard click-to-reset; wired `SettingsConfig` defaults across all 8 `SettingsView` (`settings_card_builders.py` `420` L), 5 `SettingsDeck` (`240` L), and 4 `SettingsWindow` (`353` L) sliders; authored `tests/test_modern_slider_default_marker.py` (`145` L) & aligned `tests/test_settings_sliders_ux.py` (`360` L), cleaned caches, and synced dual `memory.md` (`S.No 043`).
- **Verification:** `pytest` **201/201** (`58.89s`), `unittest discover` **201/201** (`53.927s`, 0 skips, 0 `Tcl_AsyncDelete`), `py_compile` & `--help` `exit code 0`, `npm run rules:check` **13/13 PASS**, `gitleaks` **0** leaks (`--redact` & `--no-git --redact`), `exit code 0`.

---

## [CHG-20261202-005] - 2026-12-02 05:45:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261202-005_2026-12-02_05-45-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-12-02/change_CHG-20261202-005_2026-12-02_05-45-00.md)
- **Target Scope:** `core/system_tray.py` (`230` L), `core/win32_tray.py` (`236` L), `gui/tray_lifecycle.py` (`133` L), `gui/unified_app.py` (`297` L), `gui/components/title_bar.py` (`268` L), `gui/app_event_bridge.py` (`294` L), `gui/components/settings_card_builders.py` (`418` L), `gui/settings_window.py` (`351` L), `gui/history_bridge.py` (`103` L), `tests/test_window_close_and_tray_regression.py` (`337` L), `tests/test_history_all_events_wiring.py` (`306` L), `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Completed Window Close Routing & Native Win32 Tray Fix (`TASK-WINDOW-CLOSE-TRAY-FIX-002` / `AUTH-MGR-20261202-CLOSE-TRAY-REL`, QA `AUTH-MGR-20261202-CLOSE-TRAY-QA2`): added pure-`ctypes` `Win32TrayIcon` (`core/win32_tray.py` `236` L; single-click `WM_LBUTTONUP`, `_cleanup_lock`, `TaskbarCreated`, `TrackPopupMenu`) and wired `_make_pystray_action` (`co_argcount=2`) + `default=e.is_default`, Win32 fallback, & `bool(False)` `start_tray_icon()` handling in `core/system_tray.py` (`230` L); extracted `gui/tray_lifecycle.py` (`133` L) with `init_app_tray_icon`, immediate clean exit when `minimize_to_tray=False` (zero `CloseConfirmDialog`, zero Mini HUD), `restore_master_window_from_tray` wording, and idempotent `_cleanup_done` teardown; wired `TitleBarComponent.set_close_tooltip` (`268` L), `SettingsWindow._on_close_requested` (`351` L), `settings_card_builders.py` (`418` L), `unified_app.py` (`297` L), `app_event_bridge.py` (`294` L), & `history_bridge.py` (`103` L); authored `tests/test_window_close_and_tray_regression.py` (`337` L) & aligned `test_history_all_events_wiring.py` (`306` L), pruned caches, and synced dual `memory.md` (`S.No 042`).
- **Verification:** `.venv` `pytest` **197/197** (`51.19s`) + real `pystray.Icon` (`6` items, `default=True`, `argcount=2`), `.local` `unittest` **197/197** (`44.056s`), `py_compile` & `--help` `exit code 0`, `npm run rules:check` **13/13 PASS**, `gitleaks` **0** leaks (`--redact` & `--no-git --redact`), `exit code 0`.

---

## [CHG-20261202-004] - 2026-12-02 05:20:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261202-004_2026-12-02_05-20-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-12-02/change_CHG-20261202-004_2026-12-02_05-20-00.md)
- **Target Scope:** `gui/theme.py` (`99` L), `gui/components/modern_slider.py` (`393` L), `gui/components/settings_card_builders.py` (`418` L), `gui/components/settings_deck.py` (`239` L), `gui/settings_window.py` (`353` L), `tests/test_settings_sliders_ux.py` (`366` L), `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Completed Settings Sliders UI/UX Overhaul (`TASK-SETTINGS-SLIDERS-UX-001` / `AUTH-MGR-20261202-SLIDERS-REL`): added `SLIDER_*` Fluent Dark tokens in `gui/theme.py` (`99` L) and built `ModernSlider` (`gui/components/modern_slider.py` `393` L) with rounded track, active cyan fill, `14px` thumb + `18px` halo, `-`/`+` nudge buttons, keyboard navigation, focus-gated mousewheel, and unmapped `_SyncedScale`; upgraded `add_slider_card()` with accent value pills across all 8 `SettingsView` sliders (`settings_card_builders.py` `418` L), plus 5 `SettingsDeck` (`239` L, `_DECK_SLIDER_SPECS` + `Unlimited` dimming) and 4 `SettingsWindow` (`353` L, `_WindowSliderSpec`) sliders; authored 4-battery `tests/test_settings_sliders_ux.py` (`366` L), pruned `temp_prompt/settings_sliders_ux/` & caches, and synced dual `memory.md` (`S.No 041`).
- **Verification:** `pytest` **184/184** (+ 32 subtests), `unittest` **184/184**, `npm run rules:check` **13/13 PASS**, `gitleaks` **0** leaks (`--redact` & `--no-git --redact`), `exit code 0`.

---

## [CHG-20261202-003] - 2026-12-02 04:18:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261202-003_2026-12-02_04-18-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-12-02/change_CHG-20261202-003_2026-12-02_04-18-00.md)
- **Target Scope:** `core/app_targets.py` (`120` L), `core/config.py` (`220` L), `core/coordinator.py` (`340` L), `core/coordinator_helpers.py` (`195` L), `gui/app_event_bridge.py` (`341` L), `gui/unified_app.py` (`310` L), `gui/components/status_formatter.py` (`226` L), `gui/components/settings_app_grid.py` (`283` L), `gui/components/settings_card_builders.py` (`391` L), `gui/components/settings_deck.py` (`205` L), `gui/components/settings_monitoring_grid.py` (`226` L), `gui/components/settings_view.py` (`395` L), `tests/test_settings_e2e_full.py` (`332` L), `tests/test_settings_e2e_ui.py` (`188` L), `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Completed Settings E2E Audit & Refinement (`TASK-SETTINGS-E2E-AUDIT-001` / `AUTH-MGR-20261202-SETTINGS-E2E-REL`): wired `ai_recheck_interval_min`, `gate_blocked`, grace clamping & `"grace"` banner, exact-process-first `match_app_target()`, `SettingsView` config isolation, atomic startup rollback & `sync_os_startup`, `_last_saved_config_dict` `execution_mode` diffs, `minimize_to_tray` `dock_to_tray()` fallback, and `SettingsDeck` `"Timer"` alignment; added dynamic `"Hybrid ({m}m)"` & disabled timeout slider in `"Unlimited"` mode, `3600s`/`10000` slider caps, active sub-tab border, search `✕`/`<Escape>`, responsive `wraplength`, collapse scroll sync, and dirty `*` indicator; authored `tests/test_settings_e2e_full.py` & `tests/test_settings_e2e_ui.py`, pruned `temp_prompt/settings_e2e_audit_refinement/`, and synced dual `memory.md` (`S.No 040`).
- **Verification:** `pytest` **174/174** (+ 30 subtests), `unittest` **174/174**, `npm run rules:check` **13/13 PASS**, `gitleaks` **0** leaks (`--redact` & `--no-git --redact`), `exit code 0`.

---

## [CHG-20261202-002] - 2026-12-02 02:56:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261202-002_2026-12-02_02-56-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-12-02/change_CHG-20261202-002_2026-12-02_02-56-00.md)
- **Target Scope:** `gui/components/settings_view.py` (`353` L), `gui/components/settings_card_builders.py` (`292` L), `gui/components/settings_app_grid.py` (`273` L), `gui/components/settings_monitoring_grid.py` (`223` L), `gui/unified_app.py` (`309` L), `tests/test_settings_tab_ux.py` (`332` L), `scripts/check-rules-health.js` (`230` L), `.agents/rules/*` (`13/13`), `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Completed Settings Tab UX Updates, `"Demo (10s)"` Mode, `SlimScrollableFrame` Viewport & 13-Rule Parity (`TASK-SETTINGS-TAB-UX-001` / `AUTH-MGR-20261202-SETTINGS-UX-REL`): surfaced `ai_recheck_interval_min`, `waiting_mode`, `waiting_hybrid_timeout_min`, `pre_shutdown_close_window_sec`, and `"Demo (10s)"` across General/Actions while preserving solely 5 sliders in Limits; replaced legacy `tk.Scrollbar` with `SlimScrollableFrame` and wired `UnifiedSentinelApp.switch_tab()` `refresh_scroll_region()`; fixed `set_subtab()` search/scroll reset, `_on_reset_clicked()` saved-target preservation & `mode=` logging, footer status feedback (`lbl_status`), `720x500` `wraplength`, toolbar `before=` ordering, and `"No matching settings found"` (`lbl_empty_search`); authored `tests/test_settings_tab_ux.py`, synced `13/13` rules parity, pruned `temp_prompt/settings_tab_ux_updates/`, and synced dual `memory.md` (`S.No 039`).
- **Verification:** `pytest` **164/164** (+ 21 subtests), `unittest` **164/164**, `npm run rules:check` **13/13 PASS**, `gitleaks` **0** leaks (`--redact` & `--no-git --redact`), `exit code 0`, live daemon `PID 14956` intact.

---

## [CHG-20261202-001] - 2026-12-02 01:45:30
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261202-001_01-45-30.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-12-02/change_CHG-20261202-001_01-45-30.md)
- **Target Scope:** `core/history/*` (`10` files), `core/*` (`13` files), `gui/history_bridge.py`, `gui/{app_event_bridge,unified_app}.py`, `gui/components/{history_presenter,history_view,settings_app_grid,settings_view}.py`, `smart_shutdown.py`, `scripts/{06_cancel_or_exit_monitor,07_toggle_windows_boot_startup,check-rules-health}.py/.js`, `.agents/rules/*` (`15/15`), `tests/test_history_*.py` (`5` suites), `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Completed History Storage & Multi-Table SQLite `v2` Restructuring (`TASK-HISTORY-MULTITABLE-RESTRUCTURING-001` / `AUTH-MGR-20261202-HIST-P6REL`): split monolithic `v1` table into 5 normalized category tables (`power_events`, `blocker_events`, `session_events`, `snooze_events`, `dry_run_events`) + unified `history_events` SQLite `VIEW` (`UNION ALL` + `INSTEAD OF` triggers) via `core/history/{schema,migration,queries}.py`, migrated live `data/smart_shutdown_history.db` (`v1 -> v2`, `368` rows `quick_check='ok'`), fixed `mark_power_dispatch_failed` in-place failure rollback, `Hibernate` clean exit, `build_recovery_events()`, `end_session()` duration/mode, & `sync_active_session_mode()`, overhauled `log_importer.py` + `log_parsers.py` (zero truncation, full `[TELEMETRY]` JSON, diagnostic dedup, `3s` interrupt guard), wired all missing runtime/GUI/tray/lock/script events (`core/history/dispatch.py`, `gui/history_bridge.py`), fixed `build_history_input` (`pid` + `metadata`), expanded `build_history_csv`, added UID upsert in `HistoryView`, authored `test_history_all_events_wiring.py` & `test_history_multitable_and_events.py` + aligned 3 suites, synced `.agents/rules/` (`15/15`), pruned `temp_prompt/history_storage_restructuring/`, started live daemon `PID 14956`, and synced dual `memory.md` (`S.No 038`).
- **Verification:** `pytest` **157/157** (+ 21 subtests), `unittest` **157/157**, live `data/smart_shutdown_history.db` `schema_version='2'` (`368` rows, `PRAGMA quick_check(1)=='ok'`), `smart_shutdown.py --help` `exit 0`, `npm run rules:check` **15/15 PASS**, `gitleaks` **0** leaks, live daemon `PID 14956` active.

---

## [CHG-20261129-002] - 2026-11-30 00:25:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261129-002_00-25-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-29/change_CHG-20261129-002_00-25-00.md)
- **Target Scope:** `core/windows_storage_thermals.py`, `core/windows_board_battery_thermals.py`, `core/thermal_sensors.py`, `core/thermal_tier_readers.py`, `core/igpu_probe.py`, `tests/test_windows_native_thermals.py`, `tests/test_multi_thermal_dual_sparklines.py`, `.agents/rules/*` (`17/17`), `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Resolved PyLHM `SubHardware`/Intel iGPU enablement flags and added native Windows NVMe/SATA/Board/Battery thermal probes (`TASK-PYLHM-THERMAL-SENSOR-FIX-001` / `AUTH-MGR-20261130-PYLHM-P4REL`): updated `core/igpu_probe.py` (`253` L, `IsCpuEnabled=True, IsGpuEnabled=True` w/ mock fallback) and `core/thermal_tier_readers.py` (`121` L, recursive `SubHardware`); added `core/windows_storage_thermals.py` (`161` L; non-admin 64-bit `HANDLE` NVMe IOCTL `pid=51` + Admin SATA WMI), `core/windows_board_battery_thermals.py` (`191` L; ACPI `is_verified_board_zone`, Battery `0x294044` `BatteryTemperature=2`, CLR `SubHardware` bridge), and `_query_native_win32` in `core/thermal_sensors.py` (`152` L); authored `tests/test_windows_native_thermals.py` (`386` L) & aligned `test_multi_thermal_dual_sparklines.py` (`350` L); repaired `.agents/rules/` to `17/17` parity, cleaned caches, pruned `temp_prompt/pylhm_thermal_sensor_fix/`, and synced dual `memory.md` (`S.No 037`, `< 20 KB`).
- **Verification:** `.venv` `pytest` **138/138** (+ 21 subtests), `.local` `unittest` **138/138**, live NVMe `disk_temp_c` `45-46°C`, `cpu_temp_c` `29.9°C`, `igpu_temp_c`/`battery_temp_c`/`mobo_temp_c` `None` (zero fabrication), `py_compile` & `--help` `exit 0`, `npm run rules:check` **17/17 PASS**, `gitleaks` **0** leaks, live daemon `PID 12656` active.

---

## [CHG-20261129-001] - 2026-11-29 00:31:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261129-001_00-31-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-29/change_CHG-20261129-001_00-31-00.md)
- **Target Scope:** `core/igpu_probe.py`, `core/igpu_win32_dxgi.py`, `core/{__init__,coordinator_monitoring,monitoring_registry,system_metrics,telemetry_collector}.py`, `gui/components/{dashboard_view,health_summary,health_system_cards,monitoring_visibility,settings_monitoring_grid,telemetry_sparklines,telemetry_specs,telemetry_thermal_specs,telemetry_view}.py`, `gui/unified_app.py`, `tests/conftest.py`, `tests/test_igpu_probe_and_cards.py`, 8 aligned `tests/test_*.py` suites, `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Implemented universal vendor-agnostic integrated GPU (`iGPU & Temp`) telemetry, 14-monitor SSOT gating, dual-surface UI cards, dual-trace sparkline, and Windows `tcl86t.dll` `FDCapture` fix (`TASK-INTEGRATED-IGPU-CARD-001` / `AUTH-MGR-20261128-IGPU-P4REL`): created `core/igpu_win32_dxgi.py` (`190` L) & `core/igpu_probe.py` (`233` L; DXGI/D3DKMT/PDH/CIM + WMI fallback, dedicated-only `igpu_temp_c` returning `None` if absent); expanded `core/monitoring_registry.py` (`127` L) to `14` monitors (`6` Required + `8` Optional) & `6` `THERMAL_CONSUMER_KEYS`; gated `core/coordinator_monitoring.py` (`163` L; `_sample_accelerator()`), `core/system_metrics.py` (`169` L), `core/telemetry_collector.py` (`194` L), & `core/__init__.py` (`184` L); added 12th Dashboard card (`_format_accel_card()`, `health_summary.py` `225` L), 13th Telemetry card (`telemetry_specs.py` `202` L, `telemetry_thermal_specs.py` `143` L, `telemetry_sparklines.py` `152` L, 7-row Studio `telemetry_view.py` `230` L w/ odd-tail `columnspan=2` on `System Uptime`), 8th Optional Settings card (`settings_monitoring_grid.py` `213` L), & `_TV_SYNC_KEYS` (`unified_app.py` `304` L); added `tests/conftest.py` (`37` L; `win32` `sys` capture fixing `tcl86t.dll` `TclError`) & `tests/test_igpu_probe_and_cards.py` (`325` L), aligned 8 test suites, synced dual `memory.md` (`S.No 036`, `< 20 KB`), & pruned `temp_prompt/integrated_igpu_card/`.
- **Verification:** `.venv` `pytest -p no:cacheprovider` **130 passed, 21 subtests passed** (`exit 0`, 0 `TclError`); `.local` `unittest discover` **130 tests OK** (`26.499s`, `exit 0`); `py_compile` & `--help` `exit 0`; Rule 28 AST/BOM/Zero-Tk (33 files) **100% PASS**; `npm run rules:check` **15/15 PASS** (`exit 0`); `gitleaks detect --redact` & `--no-git --redact` **0** leaks; live `IGpuProbe()` Intel UHD 630 (`luid_0x00000000_0x00011b3f`, `1.7%`, `igpu_temp_c: None`); live daemon `PID 13844` active.

---

## [CHG-20261128-008] - 2026-11-29 00:15:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261128-008_00-15-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-28/change_CHG-20261128-008_00-15-00.md)
- **Target Scope:** `core/thermal_sensors.py`, `core/windows_thermal_fallback.py`, `tests/test_windows_thermal_fallback.py`, `tests/test_multi_thermal_dual_sparklines.py`, `.agents/rules/*`, `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Decoupled PDH thermal fallback from `wmi` import, hardened COM apartment cleanup, synced 15-rule parity, and reloaded live daemon (`TASK-THERMAL-UV-PDH-FALLBACK-001` / `AUTH-MGR-20261128-THERMAL-UV-PDH-REL`): extracted `_merge_thermal_src()` & `_query_pdh()` in `core/thermal_sensors.py` (`129` L, narrowing `wmi` import inside `wmi_com_scope()` and skipping PDH when `cpu_temp_c` is already populated), added `gc.collect()` before `CoUninitialize()` in `core/windows_thermal_fallback.py` (`149` L), expanded `tests/test_windows_thermal_fallback.py` (`375` L) & `tests/test_multi_thermal_dual_sparklines.py` (`338` L), repaired `.agents/rules/` (`15/15` incl. `mcp_commander.md`) via `node scripts/check-rules-health.js --fix`, restarted stale daemon `PID 3988` -> live `PID 13844` (`smart_shutdown.py --gui`), synced `memory.md` (`S.No 035`, `< 20 KB`), global `memory.md`, & 5-tier `changes_log/`, and executed isolated `GIT_INDEX_FILE` local micro-commit preserving concurrent iGPU edits.
- **Verification:** QA (`3e94b9ff`) functional, dual-interpreter E2E (`uv` + `.venv`), `gitleaks`, & Rule 28 AST checks PASS; `npm run rules:check` **15/15 PASSED** (`exit 0`); `gitleaks detect --redact` & `--no-git --redact` **0** leaks; live daemon `PID 13844` active in `data/smart_shutdown.lock`.

---

## [CHG-20261128-007] - 2026-11-28 23:00:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261128-007_23-00-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-28/change_CHG-20261128-007_23-00-00.md)
- **Target Scope:** `requirements.txt`, `core/windows_thermal_fallback.py`, `core/thermal_tier_readers.py`, `core/thermal_sensors.py`, `tests/test_windows_thermal_fallback.py`, `scripts/check-rules-health.js`, `.agents/rules/*`, `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Resolved missing live thermal readings with PyLHM/WMI deps, non-admin Windows PDH fallback, PyLHM crash guard, and 14-rule parity (`TASK-THERMAL-LIVE-READINGS-001` / `AUTH-MGR-20261128-THERMAL-LIVE-P3QA-FINAL` / `-P4REL`): enabled `PyLibreHardwareMonitor>=0.2.0` & `wmi>=1.5.1` in `requirements.txt` (`18` L), extracted `core/windows_thermal_fallback.py` (`147` L) & `core/thermal_tier_readers.py` (`110` L), compacted `core/thermal_sensors.py` (`116` L), added non-admin Windows PDH thermal zone fallback, COM apartment `wmi_com_scope()`, `can_init_pylhm_computer()` admin gate, `sanitize_pylhm_atexit()` ZLibNative crash guard, and per-subtier negative TTL cooldowns; authored `tests/test_windows_thermal_fallback.py` (`345` L), updated `scripts/check-rules-health.js` (`225` L) & `.agents/rules/` to `14/14` canonical parity, and synced `memory.md` (`S.No 034`, `< 20 KB`), global `memory.md`, & 5-tier `changes_log/` preserving live daemon `PID 14060`.
- **Verification:** Telemetry `pytest` **27/27 PASSED**, fallback/system `pytest` **16/16 PASSED**, `npm run rules:check` **14/14 PASSED** (`exit 0`), `gitleaks` **0** leaks, live `ThermalProbe`/`collect_system_metrics()` `29.9°C` & `TelemetryView` `'🌡 30°C'`, `memory.md` `BOM=False` + `LF` (`< 20,480` B).

---

## [CHG-20261128-006] - 2026-11-28 07:48:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261128-006_07-48-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-28/change_CHG-20261128-006_07-48-00.md)
- **Target Scope:** `core/monitoring_registry.py`, `core/coordinator_monitoring.py`, `core/{__init__,config,coordinator,coordinator_helpers,system_metrics,telemetry_collector}.py`, `gui/components/{monitoring_visibility,settings_card_builders,settings_monitoring_grid}.py`, `gui/{app_event_bridge,app_event_handlers,settings_window,unified_app}.py`, `gui/components/{dashboard_view,health_summary,mini_overlay,settings_app_grid,settings_deck,settings_view,status_formatter,telemetry_sparklines,telemetry_specs,telemetry_view,title_bar}.py`, `tests/test_{monitoring_config_and_backend_gating,settings_monitoring_tab,monitoring_end_to_end_gating}.py`, `.agents/rules/*`, `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Implemented dedicated Live Monitoring Configuration Sub-Tab in Settings with Required/Optional categorization, zero-execution backend gating, and dual-surface UI reflow (`TASK-SETTINGS-LIVE-MONITORING-001` / `AUTH-MGR-20261128-MONITORING-P4QA` / `-P4REL`): added `core/monitoring_registry.py` (`124` L; 13 canonical monitors: 6 Required w/ locked `inactivity` + 5 toggleable `⚠️ Safety Inhibitor` probes, 7 Optional incl. `thermals`), persisted `monitoring_features` in `SettingsConfig` (`core/config.py`, `settings_window.py`, `settings_deck.py`), extracted `core/coordinator_monitoring.py` (`134` L) to short-circuit disabled `ThermalProbe`/`GpuProbe`/`process_tree`/`TranscriptSentinel`/`WASAPI`/`psutil` calls & shutdown inhibitions; inserted 3rd Settings sub-tab `("monitoring", "📡 Monitoring")` (`settings_view.py`, `settings_monitoring_grid.py` `213` L, `settings_card_builders.py` `209` L) moving `WASAPI Audio` out of `Limits`; added zero-Tk `gui/components/monitoring_visibility.py` (`91` L) driving `DashboardView` & `TelemetryView` card hide/reflow, `thermals=False` `temp_pill_*` & Trace-2 suppression, and `TitleBarComponent.set_ai_visible()` / `FloatingMiniOverlay.set_ai_visible()` slot-preserving toggle; authored 3 new test suites (`381` L, `360` L, `299` L), repaired 6 `.agents/rules/` parity files via `check-rules-health.js --fix`, updated `memory.md` (`S.No 033`, `< 20 KB`), global `memory.md`, & 5-tier `changes_log/`, and pruned `temp_prompt/settings_live_monitoring_tab/` while preserving `PID 11972` & `data/`/`logs/`.
- **Verification:** `.venv` `pytest` **115/115 PASSED** (+ 19 subtests, `25.87s`, `exit 0`), `unittest` **115/115 PASSED** (`30.719s`, `exit 0`), `npm run rules:check` **10/10 PASSED** (`exit 0`), `gitleaks` **0** leaks (`--redact` & `--no-git`), `py_compile` & `--help` Exit **0**, `30/30` Rule 28 BOM/AST/purity PASS.

---

## [CHG-20261128-005] - 2026-11-28 03:03:40
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261128-005_03-03-40.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-28/change_CHG-20261128-005_03-03-40.md)
- **Target Scope:** `.agents/rules/slash_commander.md`, `.agents/rules/*`, `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Executed runtime cache cleanup, `slash_commander.md` rules parity sync, and governance memory compaction (`TASK-RUNTIME-CACHE-CLEANUP-001` / `AUTH-MGR-20261128-CLEANUP-001` / `-REL-003`): removed 7 project `__pycache__` dirs (and re-cleaned 5 regenerated dirs after `03:00:28` `Smart_Shutdown.bat` launch) with all 8 explicit project `__pycache__` paths + `.pytest_cache` verified `False`; verified `.gitignore`, `core/paths.py`, and `core/config.py:setup_logger()` (`mkdir(parents=True, exist_ok=True)`); preserved `data/` (`smart_shutdown_history.db`, `116` `history_events` rows, settings, lock), `logs/smart_shutdown.log`, live daemon per user choice (`PID 10608` -> `PID 9080` after user launched `Smart_Shutdown.bat`), `tests/`, `temp_prompt/README.md`, `installer/`, `.fc_2ee7a753.ico`, and `desktop.ini`; mirrored `.agents/rules/slash_commander.md` and synced `10/10` rules via `check-rules-health.js --fix`, compacted `memory.md` (`< 20,480` B, `S.No 032`), and updated global `memory.md` + 5-tier `changes_log/`.
- **Verification:** `npm run rules:check` **10/10 PASSED** (`exit 0`), 8/8 `__pycache__` + `.pytest_cache` `False`, live daemon `PID 9080` running undisturbed, `pytest`/`unittest` **88/88 PASSED**, `gitleaks` **0** leaks, `changes_log/**/*.md` UTF-8 BOM + `LF`, `memory.md` `BOM=False` + `LF` (`< 20,480` B).

---

## [CHG-20261128-004] - 2026-11-28 02:32:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261128-004_02-32-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-28/change_CHG-20261128-004_02-32-00.md)
- **Target Scope:** `core/paths.py`, `core/instance_lock.py`, `core/data_migration.py`, `core/config.py`, `core/__init__.py`, `smart_shutdown.py`, `scripts/06_cancel_or_exit_monitor.py`, `launchers/06_Cancel_or_Exit_Monitor.bat`, `tests/test_history_store.py`, `tests/test_data_migration_and_paths.py`, `installer/build_optimized.bat`, `installer/RELEASE_v1.0.0.md`, `pyproject.toml`, `.gitignore`, `README.md`, `memory.md`, `changes_log/*`
- **Summary:** Reorganized Smart Shutdown runtime storage, build packaging, `.gitignore`, documentation, and working memory (`TASK-PROJECT-STRUCTURE-REORG-001` / Phases 1–3, `AUTH-MGR-20261128-REORG-P3`): extracted `core/paths.py`, `core/instance_lock.py`, and `core/data_migration.py` (moving source runtime DB/settings/lock into `data/` while keeping `logs/` at root), updated `core/config.py`, `core/__init__.py`, `smart_shutdown.py`, `scripts/06_*`, `launchers/06_*`, and `tests/test_history_store.py`, added `tests/test_data_migration_and_paths.py`, moved `build_optimized.bat` into `installer/` (removing broken `slim_dist.ps1` and `output/`), kept `installer/RELEASE_v1.0.0.md` & `.fc_2ee7a753.ico`, added PEP 621 `pyproject.toml`, updated `.gitignore` (`data/`, `.fc_*.ico`, `build/`, `*.egg-info/`), synchronized `README.md` & `memory.md` (`S.No 031`), and recorded `CHG-20261128-004` across all 5 tiers.
- **Verification:** `.venv` `pytest` **88/88 PASSED** (+ 8 subtests) & `unittest` **88/88 PASSED**, `npm run rules:check` **9/9 PASSED**, `gitleaks` **0** leaks, `py_compile` & `--help` Exit **0**, live daemon `PID 10608` in `data/smart_shutdown.lock` (`112` DB rows), `BOM=False`/`LF` on `.gitignore`/`README.md`/`memory.md` (`< 24 KB`), UTF-8 BOM + `LF` on `changes_log/**/*.md`, clean `git status` (`AUTH-MGR-20261128-REORG-P4QA` Grade A+).

---

## [CHG-20261128-003] - 2026-11-28 02:25:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261128-003_02-25-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-28/change_CHG-20261128-003_02-25-00.md)
- **Target Scope:** `.agents/rules/*` (9 canonical rules), `scripts/check-rules-health.js`, `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary:** Synchronized all 9 (`8+1`) canonical rules from global `C:\Users\Atul Verma\.gemini\config\rules\` into `Smart Shutdown\.agents\rules\` with 100% MD5 binary parity and single UTF-8 BOM (`DBLBOM=False`), removing legacy `dept_index.md` and `departments_archive/` (`TASK-SMART-SHUTDOWN-RULES-SYNC-001` / `AUTH-MGR-20261128-SMART-SHUTDOWN-RULES-SYNC-001`). Refactored `scripts/check-rules-health.js` (`214` L, 13 functions `<= 25` L, nesting `<= 2`, CC `<= 7`) to validate all 9 active rules, rejecting double BOM, non-English prose, `> 24 KB`, unbalanced fences, and legacy structures; synchronized workspace `memory.md` (`S.No 030`), global `memory.md`, and 5-tier `changes_log/`.
- **Verification:** `npm run rules:check` **9/9 PASSED** (Exit Code `0`), `node --check scripts/check-rules-health.js` Exit **0**, `gitleaks` **0** leaks, 100% single UTF-8 BOM & LF compliant.

---

## [CHG-20261128-002] - 2026-11-28 01:46:23
- **Author:** Atul Verma (iprincekumar / iprincekumar010100@gmail.com)
- **Entry File:** [change_CHG-20261128-002_01-46-23.md](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-28/change_CHG-20261128-002_01-46-23.md)
- **Target Scope:** core/history/, gui/components/history_presenter.py, gui/components/history_cards.py, gui/components/history_view.py, smart_shutdown_history.db, 	ests/test_history_*.py
- **Summary:** SQLite WAL lifetime history persistence, automatic log backfill, and paginated HistoryView tab (TASK-LIFETIME-HISTORY-001 / AUTH-MGR-20261127-HISTORY-P4REL): added SQLite WAL backend (core/history/), log backfill, paginated HistoryView (gui/components/history_view.py, history_presenter.py, history_cards.py), smart_shutdown_history.db, and 10 test suites (	ests/test_history_*.py); certified **78/78** pytest + 8 subtests, **78/78** unittest, **22/22** rules:check, **0** gitleaks, Independent Level 4 QA Grade A+ sign-off (815f86a1).
- **Verification:** pytest tests/test_history_*.py **78/78 PASSED**, 
ules:check **22/22 PASSED**, gitleaks **0** leaks, 100% Rule 28 & UTF-8 BOM compliant.

---

## [CHG-20261128-001] - 2026-11-28 01:35:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261128-001_01-35-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-28/change_CHG-20261128-001_01-35-00.md)
- **Target Scope:** `core/thermal_sensors.py`, `core/system_metrics.py`, `core/telemetry_collector.py`, `requirements.txt`, `gui/components/telemetry_thermal_specs.py`, `gui/components/telemetry_specs.py`, `gui/components/telemetry_sparklines.py`, `gui/components/sparklines.py`, `gui/components/telemetry_view.py`, `gui/unified_app.py` (`_TV_SYNC_KEYS`), `tests/test_telemetry_view_11_cards.py`, `tests/test_telemetry_11_sparklines.py`, `tests/test_multi_thermal_dual_sparklines.py`
- **Summary:** Added 5-component thermal sensor telemetry, dual status/temperature pills, and dual-trace `CanvasSparkline` waveforms across a symmetric 6x2 (12-card) Tab 2 (`TelemetryView`) (`TASK-TELEMETRY-MULTI-THERMAL-DUAL-001` / `AUTH-MGR-20261128-THERMAL-DUAL-001-C1..C5`): added `core/thermal_sensors.py` (`174` L; 3-tier `PyLibreHardwareMonitor` -> `WMI` -> `psutil` TTL `ThermalProbe`) wired via `core/system_metrics.py` (`158` L) & `core/telemetry_collector.py` (`172` L); added zero-Tk `gui/components/telemetry_thermal_specs.py` (`135` L), 12th `mobo` card in `telemetry_specs.py` (`207` L), dual-trace `telemetry_sparklines.py` (`146` L) & `set_trace2_colors()` (`sparklines.py` `143` L), 6x2 `telemetry_view.py` (`248` L) with `telemetry_temp_pills`, and `_TV_SYNC_KEYS` in `unified_app.py`; added `test_multi_thermal_dual_sparklines.py` (`329` L) & updated telemetry suites; pruned `temp_prompt/multi_thermal_dual_sparklines/`, synced `memory.md` (`S.No 029`) & global `memory.md`, and committed locally offline via isolated `GIT_INDEX_FILE` preserving concurrent `TASK-LIFETIME-HISTORY-001` & live daemon.
- **Verification:** Scoped `pytest` & `unittest` **43/43 PASSED** (`76/78` full `pytest` due solely to concurrent unfinished `TASK-LIFETIME-HISTORY-001` files), `rules:check` **22/22**, `gitleaks` **0** leaks, `smart_shutdown.py --help` Exit **0**, 100% Rule 28 & UTF-8 BOM compliant.

---

## [CHG-20261126-016] - 2026-11-26 19:45:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261126-016_19-45-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-26/change_CHG-20261126-016_19-45-00.md)
- **Target Scope:** `gui/components/sparklines.py`, `gui/components/telemetry_sparklines.py`, `gui/components/telemetry_specs.py`, `gui/components/telemetry_view.py`, `gui/app_event_handlers.py`, `gui/app_event_bridge.py`, `gui/unified_app.py`, `tests/test_telemetry_view_11_cards.py`, `tests/test_telemetry_11_sparklines.py`
- **Summary:** Upgraded all 11 live telemetry cards in Tab 2 (`TelemetryView`) to live `CanvasSparkline` waveforms with strict anti-double-push gating (`TASK-TELEMETRY-11-SPARKLINES-001` / `AUTH-MGR-20261126-TELEMETRY-11SPK-P1..P4REL`): added `CanvasSparkline.set_colors()` (`sparklines.py`, `137` L) and pure zero-Tk `gui/components/telemetry_sparklines.py` (`155` L) defining `SPARKLINE_SPECS`, `SPARKLINE_FILL_MAP`, `resolve_sparkline_colors()`, and trigger-guarded `extract_sparkline_sample()`; aligned `telemetry_specs.py` (`204` L); refactored `telemetry_view.py` (`225` L) so all 11 cards embed `CanvasSparkline` (`spark_<key>`) with preserved legacy aliases (`card_l1..l4`, `card_input`, `lbl_ai_sub`/`lbl_input_sub`); gated `push_sparklines=False` across all non-telemetry sync paths (`app_event_handlers.py` `131` L, `app_event_bridge.py` `290` L, `unified_app.py` `285` L); updated `tests/test_telemetry_view_11_cards.py` (`309` L) and added `tests/test_telemetry_11_sparklines.py` (`317` L); pruned `temp_prompt/telemetry_11_sparklines/`, synced `memory.md` (`S.No 028`) & global `memory.md`, and committed locally offline on `master`.
- **Verification:** `pytest tests -v` **45/45 PASSED**, `unittest` **45/45 PASSED**, `rules:check` **22/22**, `gitleaks` **0** leaks, 100% Rule 28 & UTF-8 BOM compliant.

---

## [CHG-20261126-015] - 2026-11-26 19:32:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261126-015_19-32-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-26/change_CHG-20261126-015_19-32-00.md)
- **Target Scope:** `gui/components/telemetry_specs.py`, `gui/components/telemetry_view.py`, `gui/unified_app.py`, `gui/app_event_handlers.py`, `tests/test_telemetry_view_11_cards.py`
- **Summary:** Expanded Tab 2 (`TelemetryView`) from 4 static unscrollable cards to all 11 live telemetry metrics inside `SlimScrollableFrame` (`TASK-TELEMETRY-TAB-11-METRICS-001` / `AUTH-MGR-20261126-TELEMETRY-11M-P4QA` & `-P4REL`): added pure zero-Tk `gui/components/telemetry_specs.py` (`204` L) with `TELEMETRY_CARD_SPECS` & decoupled `merge_telemetry_snapshot`; refactored `gui/components/telemetry_view.py` (`240` L) with Studio 2-col / Compact 1-col responsiveness, `CanvasSparkline` (`spark_cpu`/`spark_net`), and legacy aliases (`card_l1..l4`, `card_input`; `telemetry_cards.py` untouched); synced `gui/unified_app.py` (`285` L) & `gui/app_event_handlers.py` (`131` L); added `tests/test_telemetry_view_11_cards.py` (`308` L); pruned `temp_prompt/telemetry_tab_11_metrics/`, synced `memory.md` (`S.No 027`) & global `memory.md`, and committed locally offline on `master`.
- **Verification:** `pytest tests -v` **36/36 PASSED**, `unittest` **36/36 PASSED**, `rules:check` **22/22**, `gitleaks` **0** leaks, 100% Rule 28 & UTF-8 BOM compliant.

---

## [CHG-20261126-014] - 2026-11-26 09:22:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261126-014_09-22-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-26/change_CHG-20261126-014_09-22-00.md)
- **Target Scope:** `core/system_metrics.py`, `core/telemetry_collector.py`, `gui/components/health_system_cards.py`, `gui/components/health_summary.py`, `gui/components/slim_scrollbar.py`, `gui/components/dashboard_view.py`, `tests/test_dashboard_health_cards.py`, `tests/test_dashboard_health_layout.py`, `tests/test_system_metrics_and_cards.py`, `tests/test_slim_scrollbar_and_dashboard_cards.py`
- **Summary:** Expanded dashboard health column to 11 live system health cards inside a custom `5px` `Canvas` scrollbar viewport (`TASK-DASHBOARD-LIVE-METRICS-SCROLLBAR-001` / `AUTH-MGR-20261126-DASHBOARD-METRICS-001-C1..C4` & `-REL`): added `core/system_metrics.py` (`148` L) & extended `core/telemetry_collector.py` (`166` L) for RAM, `SystemDrive` Disk, non-blocking cached GPU/Temp (`GPUtil` / `nvidia-smi` `CREATE_NO_WINDOW` + negative TTL), Battery/Power, & Uptime (`evaluate_hardware_block()` unchanged); added `gui/components/health_system_cards.py` (`169` L, zero `tkinter`) & updated `gui/components/health_summary.py` (`216` L) with 11 `HEALTH_CARD_SPECS`, 5 pure formatters, `SYSTEM_CARD_FORMATTERS`, `merge_health_telemetry`, & enriched `format_health_tooltip`; added `gui/components/slim_scrollbar.py` (`170` L; `5px` auto-hide `Canvas` scrollbar, `#475B7A` hover, `#06B6D4` drag, recursive local `<MouseWheel>`) & updated `gui/components/dashboard_view.py` (`343` L) hosting all 11 cards in `SlimScrollableFrame` (`health_viewport`) with pinned header & bottom `eligibility_card`; updated `tests/test_dashboard_health_cards.py` (`396` L) & `tests/test_dashboard_health_layout.py` (`193` L) and added `tests/test_system_metrics_and_cards.py` (`292` L) & `tests/test_slim_scrollbar_and_dashboard_cards.py` (`210` L); pruned `temp_prompt/dashboard_live_metrics_scrollbar/`, synced `memory.md` (`S.No 026`) & global `memory.md`.
- **Verification:** `unittest` **28/28 PASSED** (`6.776s`, Exit 0), `pytest` **28/28 PASSED** (`6.94s`, Exit 0), offscreen Tk (`780x520` & `720x500`: 11 cards + `40px` pills + `5px` scrollbar) PASS, `rules:check` **22/22**, `gitleaks` **0** leaks.

---

## [CHG-20261126-013] - 2026-11-26 08:19:40
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261126-013_08-19-40.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-26/change_CHG-20261126-013_08-19-40.md)
- **Target Scope:** `gui/components/dashboard_view.py`
- **Summary:** Updated 6 action pill buttons in `DashboardView._build_action_grid` (`gui/components/dashboard_view.py`, line 154) from `height=38` to `height=40` while keeping `corner_radius=11`, tactile 3D surface (`pill_button.py`), `268x268` `circular_gauge.py`, and `right_col` untouched (`TASK-DASHBOARD-PILL-HEIGHT-40-001` / `AUTH-MGR-20261126-PILL-HEIGHT-40-001` / `QA-002` / `REL-003`); synced `memory.md` (`S.No 025`), 5-tier logs, and committed locally on `master` (offline).
- **Verification:** `py_compile`/`--help` PASS, offscreen Tk (`780x520` & `720x500`, `winfo_height()==40`, `_curr_h==40`, `corner_radius=11`, tactile 3D RGB diff, `268x268` gauge, zero clipping) PASS, `rules:check` 22/22, `gitleaks` 0 leaks.

---

## [CHG-20261126-012] - 2026-11-26 08:11:44
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261126-012_08-11-44.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-26/change_CHG-20261126-012_08-11-44.md)
- **Target Scope:** `core/coordinator.py`, `core/coordinator_helpers.py`, `core/telemetry_collector.py`, `gui/app_event_bridge.py`, `gui/app_event_handlers.py`, `gui/components/dashboard_view.py`, `gui/components/health_summary.py`, `gui/unified_app.py`, `tests/*`
- **Summary:** Added `Audio Stream` and `Process Tree` floating health cards to `DashboardView` (`TASK-DASHBOARD-HEALTH-CARDS-001` / `AUTH-MGR-20261126-DASHBOARD-HEALTH-QA-001`): extracted pure 6-card formatters (`gui/components/health_summary.py`, `234` L / `9,815` B), `core/coordinator_helpers.py` (`133` L), and `gui/app_event_handlers.py` (`126` L); tightened card padding (`padx=10, pady=5`, outer `pady=2`) while preserving `268x268` gauge and `38px` (`r=11`) pills; added `normalize_telemetry_defaults` and end-to-end 5-field audio/tree sync & resets; authored `tests/` (`3` files), synced `memory.md` (`S.No 024`) + 5-tier logs, and pruned `temp_prompt/`.
- **Verification:** `python -B -m unittest discover -s tests -v` **15/15 PASSED** (`5.426s`, Exit 0), offscreen Tk `780x520` & `720x500` PASS (`max_reqw=329<=335`, `reqh=306<=407/427`, `268x268` gauge, `38px` pills, `tw<bw`), Rule 28 & BOM **11/11 PASS**, `--help` Exit 0, `rules:check` 22/22, `gitleaks` 0 leaks.

---

## [CHG-20261126-011] - 2026-11-26 08:03:37
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261126-011_08-03-37.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-26/change_CHG-20261126-011_08-03-37.md)
- **Target Scope:** `gui/components/pill_button.py`, `gui/components/dashboard_view.py`
- **Summary:** Upgraded 2x3 action `PillButton` grid to `38px` tactile 3D surface (`_PillStyle`, `_apply_crescent_rim()`, `_render_pill_surface()`; `281` lines / `12,439` B) with `corner_radius=11, height=38` and sharpened slate contrast (`#1F2A3C`/`#2A3950`/`#151D2B`, `#3E5272`/`#5B78A3`/`#344663`), `0` edits to `circular_gauge.py`, `theme.py`, or `right_col`; synced `memory.md` (`S.No 023`), 5-tier logs, and committed locally via isolated `GIT_INDEX_FILE` on `master` (offline, `<= 2` source files).
- **Verification:** `py_compile`/`--help` PASS, offscreen Tk (`780x520` & `720x500`, tactile pixel-diff, `268x268` gauge, state toggles) PASS, Rule 28 PASS, `rules:check` 22/22, `gitleaks` 0 leaks.

---

## [CHG-20261126-010] - 2026-11-26 06:58:36
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261126-010_06-58-36.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-26/change_CHG-20261126-010_06-58-36.md)
- **Target Scope:** `gui/components/circular_gauge.py`, `gui/components/dashboard_view.py`, `gui/components/pill_button.py`
- **Summary:** Enlarged left-column `CircularCountdownGauge` to `268x268` (`GaugeGeometry`, `36pt`/`9pt` fonts) and locked 2x3 `PillButton` grid to `36px` height (`5/6/6` columns, `padx=0, pady=0`, height-drift guard, `0` edits to `right_col`); synced `memory.md` (`S.No 022`), 5-tier logs, and committed locally on `master` [`origin/master: ahead 1`], remote push blocked (`exit 128`: interactive GitHub credential prompt disabled); `PID 10280` undisturbed until server restart at `07:40:54`.
- **Verification:** `py_compile`/`--help` PASS, offscreen Tk (`780x520` & `720x500`) PASS, Rule 28 PASS, `rules:check` 22/22, `gitleaks` 0 leaks.

---

## [CHG-20261126-009] - 2026-11-26 03:43:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261126-009_03-43-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-26/change_CHG-20261126-009_03-43-00.md)
- **Target Scope:** `readme-ui-preview-troubleshooting-contributing-sync`
- **Summary:** Enhanced `README.md` (`BOM=False`, `LF`, `< 500` lines, `< 22 KB`) after code verification: added `UI Preview & Visual Layout` (`780x520` cockpit + `220x65` Mini HUD ASCII boxes, `04`/`08`/`09` previews), `Troubleshooting & FAQ`, and `Contributing Guidelines`; synced `memory.md` (`< 16 KB`, `S.No 021`), 5-tier logs, and local offline `master` commit (`PID 10280` preserved).
- **Verification:** Anchors/EOL PASS, `py_compile`/`--help` PASS, `rules:check` 22/22, `gitleaks` 0 leaks.

---

## [CHG-20261126-008] - 2026-11-26 03:24:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261126-008_03-24-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-26/change_CHG-20261126-008_03-24-00.md)
- **Target Scope:** `public-github-polish-readme-eol-and-governance`
- **Summary:** Upgraded `README.md` (`BOM=False`, `LF`, `< 500` lines, `< 16 KB`) with badges, ToC, Mermaid `flowchart TD`, Quick Start, launchers/CLI tables, 5-tab/HUD/Tray guide, and safety docs; finalized `requirements.txt`, `LICENSE`, `.gitattributes`, `.gitignore`, `.gitleaksignore`, un-BOMmed `launchers/*.bat`, untracked `smart_shutdown_settings.json` (`1,412` B kept on disk), normalized `LF` EOLs, updated `memory.md` (`< 16 KB`, `S.No 020`) & 5-tier logs, renormalized Git index, and committed locally (`PID 10280` preserved).
- **Verification:** `git ls-files --eol`, `rules:check` 22/22, `gitleaks` 0 leaks (repo + `--no-git`), `git status` clean.
- **Rollback:** Restore from git.

---

## [CHG-20261126-007] - 2026-11-26 03:07:36
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261126-007_03-07-36.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-26/change_CHG-20261126-007_03-07-36.md)
- **Target Scope:** `smart-shutdown-bat-direct-gui-and-launchers-audit`
- **Summary:** Verified 10/10 `launchers/*.bat`; rewrote `Smart_Shutdown.bat` (`BOM=False`, `CRLF`, `BareLF=0`) for direct `--gui` or `FORWARD_ARGS`; synced `memory.md` & 5-tier logs; kept `CHANGELOG.md` & `PID 8736`.
- **Verification:** `--help`/`--startup-status` Exit `0`, `rules:check` 22/22, `gitleaks` 0 leaks.
- **Rollback:** Restore from git.

---
## [CHG-20261126-006] - 2026-11-26 02:57:15
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261126-006_02-57-15.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-26/change_CHG-20261126-006_02-57-15.md)
- **Target Scope:** `git-history-reset-clean-orphan-baseline`
- **Summary:** Orphan git reset on `master` (`clean_root`), purged `ORIG_HEAD`/reflogs/objects (`git gc --prune=now --aggressive`), synced `memory.md` & 5-tier logs, preserved PID `8736`, zero remote push.
- **Verification:** `rev-list --count HEAD == 1`, `show-ref` master-only, `rules:check` 22/22, `gitleaks` 0 leaks.
- **Rollback:** N/A (orphan reset).

---

## [CHG-20261126-005] - 2026-11-26 02:45:20
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261126-005_2026-11-26_02-45-20.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-26/change_CHG-20261126-005_2026-11-26_02-45-20.md)
- **Target Scope:** `pre-github-cleanup-hygiene-and-governance-sync`
- **Summary:** Pre-GitHub cleanup (`TASK-PRE-GITHUB-CLEANUP-001`): `git rm` `tests/` (36), `temp_prompt/` (110), `archive/` (3), `ui_mockup_prompt.md`, `smart_shutdown_settings.json.bak`; deleted `.pytest_cache/`, 7 `__pycache__/`, `logs/auto_shutdown.log`; updated `.gitignore` (`BOM=False`); compacted `memory.md` (`< 20 KB`), archived older master entries, synced global `memory.md`, preserved live daemon `PID 8736`.
- **Verification:** `npm run rules:check` **22/22 PASS**, `python -B smart_shutdown.py --help` & `py_compile`/import smoke **PASS**, **0** `gitleaks` leaks.
- **Rollback:** Restore from git or backup.

---

## [CHG-20261126-004] - 2026-11-26 02:23:47
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261126-004_2026-11-26_02-23-47.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-26/change_CHG-20261126-004_2026-11-26_02-23-47.md)
- **Target Scope:** `live-15m-sim-5m-60s-timers-phases-1-to-3`
- **Summary:** Enforce Live Mode `15m` (`900s`) / `60s` inactivity and Simulation Mode `5m` (`300s`) / `60s` inactivity defaults across Smart Shutdown (`TASK-LIVE-15M-SIM-5M-60S-001`): set `DEFAULT_SIMULATION_SECONDS = 300` (`core/models.py`), enforced Live `15m`/`60s` defaults (`core/config.py`), scoped `10.0s` inactivity strictly to `DEMO_30S`/`DEMO_10S` and consumed `DEFAULT_SIMULATION_SECONDS` (`core/coordinator.py`), updated GUI fallbacks & copy (`gui/app_event_bridge.py`, `gui/components/{settings_view,settings_deck,mini_overlay}.py`, `gui/settings_window.py`), healed `smart_shutdown_settings.json` + `.bak` (`15`/`60`/`300`) and reconciled `Smart_Shutdown.lnk` (`--mini-hud --countdown 900 --idle-buffer 60`), and aligned 11 regression test suites (`test_combined_gui_health_audit.py`, `test_config.py`, `test_coordinator.py`, `test_core_gui_sync_contracts.py`, `test_demo_mode_lifecycle_parity.py`, `test_input_hook_coordinator.py`, `test_integration.py`, `test_mini_hud_cancel_behavior.py`, `test_mode_switching_parity.py`, `test_settings_view.py`, `test_unified_gui.py`). Updated `CHANGELOG.md`, synced workspace & global `memory.md`, and pruned `temp_prompt/live_15m_sim_5m_60s_timers/`.
- **Verification:** Independent QA Grade A+ PASS (`AUTH-MGR-20261126-TIMING-QA-001`): **346/346** tests PASSED (`python -m unittest discover -s tests -v`, `44.509s`, Exit Code 0), **21/21** Rule 28 & UTF-8 BOM PASS, **22/22** `npm run rules:check`, **0** `gitleaks` leaks (`201` commits).
- **Rollback:** Restore from git or backup.

---

## [CHG-20261126-003] - 2026-11-26 01:55:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261126-003_2026-11-26_01-55-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-26/change_CHG-20261126-003_2026-11-26_01-55-00.md)
- **Target Scope:** `status-3state-running-sync-phases-1-to-3`
- **Summary:** Restore `RUNNING` (`[ ⏱️ Running ]` / `⏱️ Running` / `Countdown Running`) for shutdown countdown (`COUNTDOWN_ACTIVE`) and synchronize 3-state physical presence (`Idle`, `Active`, `Away`) across Smart Shutdown (`TASK-STATUS-3STATE-AND-RUNNING-SYNC-001`): added `_PILL_RUNNING` and 3-state `resolve_sentinel_pill_state`/`resolve_presence_phase` (`gui/components/status_resolver.py`), restored `SentinelState.RUNNING` and split `_SENTINEL_RULES` (`gui/components/title_bar.py`), updated `_toggle_pause` fallback and `_update_sentinel_badge` (`gui/components/mini_overlay.py`), updated countdown banner copy (`gui/components/status_formatter.py`), preserved `DISARMED` across `("IDLE", "ACTIVE", "AWAY")` (`gui/app_event_bridge.py`), and aligned 10 regression test suites (`test_compact_ui_redesign.py`, `test_core_gui_sync_contracts.py`, `test_dashboard_view.py`, `test_dual_timers.py`, `test_dynamic_status_pills.py`, `test_mini_hud_controls.py`, `test_status_display_sync.py`, `test_telemetry_sparklines.py`, `test_title_bar_cluster.py`, `test_unified_gui.py`). Updated `CHANGELOG.md`, synced workspace & global `memory.md`, and pruned `temp_prompt/status_3state_running_sync/`.
- **Verification:** Independent QA Grade A+ PASS (`AUTH-MGR-20261126-3STATE-RUN-QA-001`): **346/346** tests PASSED (`python -m unittest discover -s tests -v`, `42.871s`, Exit Code 0), **15/15** Rule 28 & UTF-8 BOM PASS, **22/22** `npm run rules:check`, **0** `gitleaks` leaks.
- **Rollback:** Restore from git or backup.

---

## [CHG-20261126-002] - 2026-11-26 01:40:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261126-002_2026-11-26_01-40-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-26/change_CHG-20261126-002_2026-11-26_01-40-00.md)
- **Target Scope:** `simulation-mode-1min-default-phases-1-to-3`
- **Summary:** Set default Simulation Mode timer to 1 minute (`60s`) with fast-test `10s` Demo inactivity/grace timings (`TASK-SIMULATION-1MIN-DEFAULT-001`): added `DEFAULT_SIMULATION_SECONDS = 60` and `resolve_mode_duration_seconds()` (`core/models.py`), `SettingsConfig.simulation_timer_sec` clamped `10..3600` (`core/config.py`), scoped `--countdown` CLI override (`smart_shutdown.py`), `Simulation Duration (seconds)` slider and `'1m simulation'` subtitle (`gui/components/settings_view.py`), `simulation_timer_sec` forwarding (`gui/components/settings_deck.py`, `gui/settings_window.py`), and aligned 10 test suites (`test_combined_gui_health_audit.py`, `test_coordinator.py`, `test_core_gui_sync_contracts.py`, `test_demo_mode_lifecycle_parity.py`, `test_input_hook_coordinator.py`, `test_integration.py`, `test_mini_hud_cancel_behavior.py`, `test_mode_switching_parity.py`, `test_settings_view.py`, `test_unified_gui.py`). Updated `CHANGELOG.md`, synced workspace & global `memory.md`, and pruned `temp_prompt/simulation_mode_1min_default/`.
- **Verification:** Independent QA Grade A+ PASS (`AUTH-MGR-20261126-SIM60-QA-001`): **346/346** tests PASSED (`python -m unittest discover -s tests -v`, `44.506s`, Exit Code 0), **19/19** Rule 28 & UTF-8 BOM PASS, **22/22** `npm run rules:check`, **0** `gitleaks` leaks.
- **Rollback:** Restore from git or backup.

---

## [CHG-20261126-001] - 2026-11-26 01:24:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261126-001_2026-11-26_01-24-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-26/change_CHG-20261126-001_2026-11-26_01-24-00.md)
- **Target Scope:** `status-idle-default-fix-qa-and-governance`
- **Summary:** Default startup and no-timer status to `Idle` with 3-state `Idle` / `Active` / `Away` synchronization (`TASK-STATUS-IDLE-DEFAULT-FIX-001`): emitted `has_user_input` in `core/coordinator.py`, updated `gui/components/status_resolver.py`, `gui/app_event_bridge.py`, `gui/unified_app.py`, `gui/components/{title_bar,mini_overlay,circular_gauge,dashboard_view,telemetry_view}.py`, and aligned 5 regression test suites (`test_status_display_sync.py`, `test_dynamic_status_pills.py`, `test_dual_timers.py`, `test_telemetry_sparklines.py`, `test_title_bar_cluster.py`). Synced workspace & global `memory.md` and pruned `temp_prompt/status_idle_default_fix/`.
- **Verification:** Independent QA Grade A+ PASS (`AUTH-MGR-20261126-SIDF-QA-001`): **346/346** tests PASSED (`python -m unittest discover -s tests -v`, `40.468s`, Exit Code 0), **14/14** Rule 28 & UTF-8 BOM PASS, **22/22** `npm run rules:check`, **0** `gitleaks` leaks.
- **Rollback:** Restore from git or backup.

---

## [CHG-20261125-005] - 2026-11-25 23:05:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261125-005_2026-11-25_23-05-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-25/change_CHG-20261125-005_2026-11-25_23-05-00.md)
- **Target Scope:** `status-display-sync-fix-phases-1-to-4`
- **Summary:** Unify Active/Away Status Display (`TASK-STATUS-DISPLAY-SYNC-FIX-001`): simplified state model to `Active (0s..threshold) -> Away (Countdown Active)` removing the 5s `Idle` state (Q1), unified status labels across `CircularCountdownGauge`, `TelemetryView`, `TitleBarComponent`, `FloatingMiniOverlay`, and `UnifiedSentinelApp.pill_status` (Q2), and resolved all 5 root-cause bugs — Bug A (startup `idle_sec=None` `Idle` flash), Bug B (Mini HUD `_toggle_pause` hardcoded `"Away"`), Bug C (`SentinelCoordinator.resume_countdown`/`snooze_countdown` stale `baseline_input_tick`), Bug D (`COUNTDOWN_ACTIVE` `< 5s` `Active` flicker), and Bug E (stale `idle_sec` on Cancel/Mode Switch & raw `state_name` on `pill_status`). Added `tests/test_status_display_sync.py`, synced workspace & global `memory.md` + `CHANGELOG.md`, and pruned `temp_prompt/status_display_sync_fix/`.
- **Verification:** Independent QA Grade A+ PASS: **338/338** tests PASSED (`python -m unittest discover -s tests -v`, `40.523s`, Exit Code 0), **22/22** `npm run rules:check`, **0** `gitleaks` leaks.
- **Rollback:** Restore from git or backup.

---

## [CHG-20261125-004] - 2026-11-25 22:50:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261125-004_2026-11-25_22-50-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-25/change_CHG-20261125-004_2026-11-25_22-50-00.md)
- **Target Scope:** `mini-hud-shutdown-persistence-phases-1-to-4`
- **Commits:** `e8cfbc9` + Phase 4 closure commit
- **Summary:** Complete Mini HUD Default Startup & Shutdown-Resilient Persistence Fix (`TASK-MINI-HUD-SHUTDOWN-PERSISTENCE-001`): extracted atomic `core/settings_store.py` (`temp` + `flush` + `os.fsync` + `.json.bak` rotation + `os.replace` & recovery), flipped `SettingsConfig.mini_hud_on_startup` default to `True`, guarded stale PID `taskkill`, added `--no-mini-hud`/`--full-gui` CLI opt-out in `smart_shutdown.py`, flushed logs & released lock before live shutdown in `core/coordinator.py`, added `reconcile_startup_shortcut` & tokenized `--mini-hud` matching in `core/startup.py`, aligned `settings_view.py`, `settings_app_grid.py`, `settings_deck.py`, `settings_window.py`, and `app_event_bridge.py`, healed live `smart_shutdown_settings.json` + `.json.bak` + `Smart_Shutdown.lnk`, added `tests/test_mini_hud_shutdown_persistence.py`, synced workspace & global `memory.md` + `CHANGELOG.md`, and pruned `temp_prompt/mini_hud_shutdown_persistence_fix/`.
- **Verification:** Independent QA Grade A+ PASS: **337/337** tests PASSED (`python -m unittest discover -s tests -v`, `49.680s`, Exit Code 0), **22/22** `npm run rules:check`, **0** `gitleaks` leaks, live `Smart_Shutdown.lnk` & `smart_shutdown_settings.json` COM/JSON verified.
- **Rollback:** Restore from git or `.json.bak` / backup.

---

## [CHG-20261125-003] - 2026-11-25 04:08:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261125-003_2026-11-25_04-08-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-25/change_CHG-20261125-003_2026-11-25_04-08-00.md)
- **Target Scope:** `post-rename-verification-phases-1-to-4`
- **Commits:** `e3e7de0`, `d8af850`
- **Summary:** Complete Post-Rename Verification & Core/GUI Sync Audit (`TASK-POST-RENAME-VERIFICATION-001`) following the outer folder rename to `Desktop\Smart Shutdown`: regenerated `Smart_Shutdown.lnk`, prepended UTF-8 BOM to `tests/conftest.py` (`e3e7de0`), fixed 11 `core/` & `gui/` sync defects (dual-timer retention, Demo scaling, snooze/grace pills, slider labels, WASAPI audio & network threshold alignment, bidirectional tray `toggle_mini_hud`, `startup_matches_settings`) + added `tests/test_core_gui_sync_contracts.py` (`d8af850`), synced workspace & global `memory.md` + `CHANGELOG.md`, and pruned `temp_prompt/post_rename_verification/`.
- **Verification:** Independent QA Grade A+ PASS: **311/311** tests PASSED (`python -m unittest discover -s tests -v`, `30.706s`, Exit Code 0), **22/22** `npm run rules:check`, **0** `gitleaks` leaks, `Smart_Shutdown.lnk` COM verified on `Desktop\Smart Shutdown`.
- **Rollback:** Restore from git or backup.

---

## [CHG-20261125-002] - 2026-11-25 03:25:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261125-001_smart_shutdown_rename.md`](file:///c:/Users/Atul%20Verma/Desktop/AntiGravity%20Auto%20Shutdown/changes_log/entries/2026-11-25/change_CHG-20261125-001_smart_shutdown_rename.md)
- **Target Scope:** `smart-shutdown-rename-phases-1-to-6a`
- **Summary:** Execute Smart Shutdown Full Product & Application Rename (`TASK-SMART-SHUTDOWN-RENAME-001`): rename package/CLI/launcher/startup/tray/GUI branding to Smart Shutdown (`smart-shutdown`, `smart_shutdown.py`, `Smart_Shutdown.bat`, `Smart_Shutdown.lnk`), split `core/gui_widgets.py` (`131` lines) & compact `core/gui.py` (`347` lines), preserve external Antigravity IDE/AI monitoring targets, align tests, compact `memory.md` `< 24 KB`, update `CHANGELOG.md` & 5-tier logs, and verify outer folder CWD lock.
- **Verification:** Step 6A governance complete (`READY_FOR_QA_CERTIFICATION`); pending Step 6B Independent QA Certification (`unittest`, `smart_shutdown.py --help`, `npm run rules:check`, `gitleaks`).
- **Rollback:** Restore from git or backup.

---

## [CHG-20261125-001] - 2026-11-25 03:20:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261125-001_2026-11-25_03-20-00.md`](file:///c:/Users/Atul%20Verma/Desktop/AntiGravity%20Auto%20Shutdown/changes_log/entries/2026-11-25/change_CHG-20261125-001_2026-11-25_03-20-00.md)
- **Target Scope:** `combined-gui-health-audit-phases-1-to-5`
- **Commits:** `a47b9a5`, `2c40068`, `c6532c7`, `4b7a9c4`, `03899fd`, `412f0c8`
- **Summary:** Complete Combined GUI & Core Health Audit (`TASK-COMBINED-GUI-HEALTH-AUDIT-001`) across Phases 1–5: backend decoupling & multi-action power (`a47b9a5`), live telemetry collector & tray safety (`2c40068`), GUI component fixes & PEP 562 lazy barrels (`c6532c7`), `app_event_bridge.py` extraction & `unified_app.py` compaction (`4b7a9c4`), and Phase 5 QA suites & assertion alignment (`03899fd`, `412f0c8`).
- **Verification:** 302/302 tests PASSED (`python -m unittest discover -s tests -v`, 32.219s, Exit Code 0), 37/37 Rule 28 & UTF-8 BOM, 22/22 `npm run rules:check`, 0 `gitleaks` leaks
- **Rollback:** Restore from git or backup.

---

## [CHG-20261124-006 .. CHG-20261101-001] - Archived
> Historical entries (`2026-11-01` to `2026-11-24`) are archived in [`master_changes_log_archive_2026-11.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/master/master_changes_log_archive_2026-11.md).

## [CHG-20261128-003] - 2026-11-28 02:25:00
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [change_CHG-20261128-003_02-25-00.md](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-28/change_CHG-20261128-003_02-25-00.md)
- **Target Scope:** .agents/rules/, scripts/check-rules-health.js, changes_log/, memory.md, C:\Users\Atul Verma\.gemini\memory.md
- **Summary:** Smart Shutdown Rules Synchronization & Governance Hardening (TASK-SMART-SHUTDOWN-RULES-SYNC-001 / AUTH-MGR-20261128-SMART-SHUTDOWN-RULES-SYNC-001): synchronized all 9 canonical rules from global config/rules/ into Smart Shutdown .agents/rules/ with 100% MD5 binary parity and single UTF-8 BOM, removing legacy dept_index.md and departments_archive/; refactored scripts/check-rules-health.js (214 L) to validate all 9 files; updated 5-tier changes_log/, memory.md (< 20 KB), global memory.md, and certified 9/9 rules:check (exit 0).
- **Verification:** npm run rules:check 9/9 PASSED, node --check scripts/check-rules-health.js Exit 0, gitleaks 0 leaks.

---

