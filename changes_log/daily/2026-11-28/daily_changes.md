# Daily Changes Log - 2026-11-28

> **Date:** 2026-11-28  
> **Project:** Smart Shutdown (`smart-shutdown`)  
> **Primary Developer:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)  

---

## [CHG-20261128-008] - 2026-11-29 00:15:00
- **Change ID:** `CHG-20261128-008`
- **Timestamp:** `2026-11-29 00:15:00`
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261128-008_00-15-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-28/change_CHG-20261128-008_00-15-00.md)
- **Target Files:** `core/thermal_sensors.py`, `core/windows_thermal_fallback.py`, `tests/test_windows_thermal_fallback.py`, `tests/test_multi_thermal_dual_sparklines.py`, `.agents/rules/*`, `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary Reason:** Executed `TASK-THERMAL-UV-PDH-FALLBACK-001` (`AUTH-MGR-20261128-THERMAL-UV-PDH-REL`): decoupled `_query_pdh()` from `wmi` import in `core/thermal_sensors.py` (`129` L), added `gc.collect()` before `CoUninitialize()` in `core/windows_thermal_fallback.py` (`149` L), updated `tests/test_windows_thermal_fallback.py` (`375` L) & `tests/test_multi_thermal_dual_sparklines.py` (`338` L), synced `.agents/rules/` (`15/15` incl. `mcp_commander.md`) via `check-rules-health.js --fix`, restarted stale daemon `PID 3988` -> live `PID 13844` (`smart_shutdown.py --gui`), and synced `memory.md` (`S.No 035`, `< 20 KB`), global `memory.md`, & 5-tier `changes_log/`.
- **Verification Proof:** QA (`3e94b9ff`) dual-interpreter E2E (`uv` + `.venv`) & Rule 28 PASS, `npm run rules:check` **15/15 PASSED** (`exit 0`), `gitleaks` **0** leaks, live daemon `PID 13844` active.

---

## [CHG-20261128-007] - 2026-11-28 23:00:00
- **Change ID:** `CHG-20261128-007`
- **Timestamp:** `2026-11-28 23:00:00`
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261128-007_23-00-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-28/change_CHG-20261128-007_23-00-00.md)
- **Target Files:** `requirements.txt`, `core/windows_thermal_fallback.py`, `core/thermal_tier_readers.py`, `core/thermal_sensors.py`, `tests/test_windows_thermal_fallback.py`, `scripts/check-rules-health.js`, `.agents/rules/*`, `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary Reason:** Executed `TASK-THERMAL-LIVE-READINGS-001` (`AUTH-MGR-20261128-THERMAL-LIVE-P3QA-FINAL` / `-P4REL`): enabled `PyLibreHardwareMonitor>=0.2.0` & `wmi>=1.5.1` in `requirements.txt`, extracted `core/windows_thermal_fallback.py` (`147` L) & `core/thermal_tier_readers.py` (`110` L), compacted `core/thermal_sensors.py` (`116` L), added non-admin Windows PDH thermal fallback, COM `wmi_com_scope()`, `can_init_pylhm_computer()` admin guard, and `sanitize_pylhm_atexit()` ZLibNative guard, added `tests/test_windows_thermal_fallback.py` (`345` L), updated `scripts/check-rules-health.js` (`225` L) & `.agents/rules/` to `14/14` parity, and synced `memory.md` (`S.No 034`, `< 20 KB`), global `memory.md`, & 5-tier `changes_log/`.
- **Verification Proof:** Telemetry `pytest` **27/27 PASSED**, fallback/system `pytest` **16/16 PASSED**, `npm run rules:check` **14/14 PASSED** (`exit 0`), `gitleaks` **0** leaks, live `ThermalProbe`/`collect_system_metrics()` `29.9°C` & `TelemetryView` `'🌡 30°C'`, `PID 14060` preserved.

---

## [CHG-20261128-006] - 2026-11-28 07:48:00
- **Change ID:** `CHG-20261128-006`
- **Timestamp:** `2026-11-28 07:48:00`
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261128-006_07-48-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-28/change_CHG-20261128-006_07-48-00.md)
- **Target Files:** `core/monitoring_registry.py`, `core/coordinator_monitoring.py`, `core/{__init__,config,coordinator,coordinator_helpers,system_metrics,telemetry_collector}.py`, `gui/components/{monitoring_visibility,settings_card_builders,settings_monitoring_grid}.py`, `gui/{app_event_bridge,app_event_handlers,settings_window,unified_app}.py`, `gui/components/{dashboard_view,health_summary,mini_overlay,settings_app_grid,settings_deck,settings_view,status_formatter,telemetry_sparklines,telemetry_specs,telemetry_view,title_bar}.py`, `tests/test_{monitoring_config_and_backend_gating,settings_monitoring_tab,monitoring_end_to_end_gating}.py`, `.agents/rules/*`, `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary Reason:** Executed `TASK-SETTINGS-LIVE-MONITORING-001` (`AUTH-MGR-20261128-MONITORING-P4QA` / `-P4REL`): added 13-monitor SSOT (`core/monitoring_registry.py`), zero-exec backend gating (`core/coordinator_monitoring.py`), 3rd Settings `📡 Monitoring` sub-tab (`settings_monitoring_grid.py`, `settings_card_builders.py`; moved `WASAPI` out of `Limits`), dual-surface reflow & AI/thermal visibility (`monitoring_visibility.py`), and 3 test suites; repaired `.agents/rules/` parity (`10/10`), synced `memory.md` (`S.No 033`, `< 20 KB`), global `memory.md`, & 5-tier `changes_log/`, and pruned `temp_prompt/settings_live_monitoring_tab/`.
- **Verification Proof:** `pytest` **115/115** (+ 19 subtests), `unittest` **115/115**, `npm run rules:check` **10/10 PASSED** (`exit 0`), `gitleaks` **0** leaks, `PID 11972` preserved.

---

## [CHG-20261128-005] - 2026-11-28 03:03:40
- **Change ID:** `CHG-20261128-005`
- **Timestamp:** `2026-11-28 03:03:40`
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261128-005_03-03-40.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-28/change_CHG-20261128-005_03-03-40.md)
- **Target Files:** `.agents/rules/slash_commander.md`, `.agents/rules/*`, `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary Reason:** Executed `TASK-RUNTIME-CACHE-CLEANUP-001` (`AUTH-MGR-20261128-CLEANUP-001` / `-REL-003`): removed 7 project `__pycache__` dirs (and 5 re-emitted on `03:00:28` launch), verified `.gitignore` & `core/paths.py`/`core/config.py:setup_logger()` (`mkdir(parents=True, exist_ok=True)`), preserved `data/` (`smart_shutdown_history.db`, `116` rows, settings, lock), `logs/smart_shutdown.log`, live daemon (`PID 10608` -> `PID 9080`), `tests/`, `temp_prompt/README.md`, & `installer/`; synced `.agents/rules/slash_commander.md` (`10/10` `rules:check`), compacted `memory.md` (`< 20,480` B, `S.No 032`), & synced global `memory.md`.
- **Verification Proof:** `npm run rules:check` **10/10 PASSED** (`exit 0`), 8/8 explicit `__pycache__` + `.pytest_cache` `False`, `PID 9080` running undisturbed, `pytest`/`unittest` **88/88 PASS**, `gitleaks` **0** leaks.

---

## [CHG-20261128-004] - 2026-11-28 02:32:00
- **Change ID:** `CHG-20261128-004`
- **Timestamp:** `2026-11-28 02:32:00`
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261128-004_02-32-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-28/change_CHG-20261128-004_02-32-00.md)
- **Target Files:** `core/paths.py`, `core/instance_lock.py`, `core/data_migration.py`, `core/config.py`, `core/__init__.py`, `smart_shutdown.py`, `scripts/06_cancel_or_exit_monitor.py`, `launchers/06_Cancel_or_Exit_Monitor.bat`, `tests/test_history_store.py`, `tests/test_data_migration_and_paths.py`, `installer/build_optimized.bat`, `installer/RELEASE_v1.0.0.md`, `pyproject.toml`, `.gitignore`, `README.md`, `memory.md`, `changes_log/*`
- **Summary Reason:** Reorganized Smart Shutdown runtime storage, build packaging, `.gitignore`, documentation, and working memory (`TASK-PROJECT-STRUCTURE-REORG-001` / Phases 1–3, `AUTH-MGR-20261128-REORG-P3`): isolated source runtime DB/settings/lock into `data/` (keeping `logs/` at root), migrated live SQLite WAL & JSON settings, moved `build_optimized.bat` to `installer/` (dropping `slim_dist.ps1` and `output/`), added PEP 621 `pyproject.toml`, updated `.gitignore` (`data/`, `.fc_*.ico`, `build/`, `*.egg-info/`), synchronized `README.md` & `memory.md` (`S.No 031`), and logged `CHG-20261128-004` across all 5 tiers.
- **Verification Proof:** `.venv` `pytest` **88/88 PASSED** (+ 8 subtests) & `unittest` **88/88 PASSED**, `npm run rules:check` **9/9 PASSED**, `gitleaks` **0** leaks, `py_compile` & `--help` Exit **0**, live daemon `PID 10608` in `data/smart_shutdown.lock` (`112` DB rows), `BOM=False`/`LF` on `.gitignore`/`README.md`/`memory.md` (`< 24 KB`), UTF-8 BOM + `LF` on `changes_log/**/*.md`, clean `git status` (`AUTH-MGR-20261128-REORG-P4QA` Grade A+).

---

## [CHG-20261128-003] - 2026-11-28 02:25:00
- **Change ID:** `CHG-20261128-003`
- **Timestamp:** `2026-11-28 02:25:00`
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261128-003_02-25-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-28/change_CHG-20261128-003_02-25-00.md)
- **Target Files:** `.agents/rules/*` (9 canonical rules), `scripts/check-rules-health.js`, `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary Reason:** Synchronized all 9 (`8+1`) canonical rules from global `config/rules/` into `Smart Shutdown\.agents\rules\` with 100% MD5 binary parity and single UTF-8 BOM, removed legacy `dept_index.md` and `departments_archive/`, refactored `scripts/check-rules-health.js` (`214` L, 13 functions `<= 25` L, nesting `<= 2`, CC `<= 7`), and synchronized workspace `memory.md` (`S.No 030`), global `memory.md`, and 5-tier `changes_log/` (`TASK-SMART-SHUTDOWN-RULES-SYNC-001` / `AUTH-MGR-20261128-SMART-SHUTDOWN-RULES-SYNC-001`).
- **Verification Proof:** `npm run rules:check` **9/9 PASSED** (Exit Code `0`), `node --check scripts/check-rules-health.js` Exit **0**, `gitleaks` **0** leaks.

---

## [CHG-20261128-002] - 2026-11-28 01:46:23
- **Change ID:** `CHG-20261128-002`
- **Timestamp:** `2026-11-28 01:46:23`
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Target Files:** `core/history/`, `gui/components/history_presenter.py`, `gui/components/history_cards.py`, `gui/components/history_view.py`, `smart_shutdown_history.db`, `tests/test_history_*.py`, `memory.md`, `changes_log/`
- **Summary Reason:** SQLite WAL lifetime history persistence, automatic log backfill, paginated HistoryView tab, and comprehensive test suite (`TASK-LIFETIME-HISTORY-001` / `AUTH-MGR-20261127-HISTORY-P4REL`). Certified Grade A+ by Independent Level 4 QA (`815f86a1`, `78/78` pytest + 8 subtests, `78/78` unittest, `22/22` rules:check, `0` gitleaks).
- **Verification Proof:** `pytest tests/test_history_*.py` **78/78 PASSED**, `rules:check` **22/22 PASSED**, `gitleaks` **0** leaks.
