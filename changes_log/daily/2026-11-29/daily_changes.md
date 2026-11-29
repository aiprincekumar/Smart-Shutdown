# Daily Changes Log - 2026-11-29

> **Date:** 2026-11-29  
> **Project:** Smart Shutdown (`smart-shutdown`)  
> **Primary Developer:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)  

---

## [CHG-20261129-002] - 2026-11-30 00:25:00
- **Change ID:** `CHG-20261129-002`
- **Timestamp:** `2026-11-30 00:25:00`
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261129-002_00-25-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-29/change_CHG-20261129-002_00-25-00.md)
- **Target Files:** `core/windows_storage_thermals.py` (`161` L), `core/windows_board_battery_thermals.py` (`191` L), `core/thermal_sensors.py` (`152` L), `core/thermal_tier_readers.py` (`121` L), `core/igpu_probe.py` (`253` L), `tests/test_windows_native_thermals.py` (`386` L), `tests/test_multi_thermal_dual_sparklines.py` (`350` L), `.agents/rules/*` (`17/17`), `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary Reason:** Executed `TASK-PYLHM-THERMAL-SENSOR-FIX-001` (`AUTH-MGR-20261130-PYLHM-P4REL`): enabled `IsCpuEnabled+IsGpuEnabled` (`core/igpu_probe.py`) & recursive `SubHardware` (`core/thermal_tier_readers.py`), added non-admin NVMe IOCTL `pid=51` / Admin SATA fallback (`core/windows_storage_thermals.py`), ACPI board / Battery IOCTL / CLR `SubHardware` (`core/windows_board_battery_thermals.py`), `_query_native_win32` (`core/thermal_sensors.py`), `tests/test_windows_native_thermals.py` (`386` L) & aligned `test_multi_thermal_dual_sparklines.py` (`350` L), repaired `17/17` rules parity, cleaned caches, pruned `temp_prompt/pylhm_thermal_sensor_fix/`, and synced dual `memory.md` (`S.No 037`).
- **Verification Proof:** `.venv` `pytest` **138/138** (+ 21 subtests), `.local` `unittest` **138/138**, live NVMe `45-46°C` / CPU `29.9°C` / unsupported `None`, `py_compile` & `--help` `exit 0`, `npm run rules:check` **17/17 PASS**, `gitleaks` **0** leaks, `PID 12656` preserved.

## [CHG-20261129-001] - 2026-11-29 00:31:00
- **Change ID:** `CHG-20261129-001`
- **Timestamp:** `2026-11-29 00:31:00`
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261129-001_00-31-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-29/change_CHG-20261129-001_00-31-00.md)
- **Target Files:** `core/igpu_probe.py`, `core/igpu_win32_dxgi.py`, `core/{__init__,coordinator_monitoring,monitoring_registry,system_metrics,telemetry_collector}.py`, `gui/components/{dashboard_view,health_summary,health_system_cards,monitoring_visibility,settings_monitoring_grid,telemetry_sparklines,telemetry_specs,telemetry_thermal_specs,telemetry_view}.py`, `gui/unified_app.py`, `tests/conftest.py`, `tests/test_igpu_probe_and_cards.py`, 8 aligned `tests/test_*.py` suites, `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary Reason:** Executed `TASK-INTEGRATED-IGPU-CARD-001` (`AUTH-MGR-20261128-IGPU-P4REL`): added universal DXGI/D3DKMT/PDH/CIM `IGpuProbe` (`core/igpu_win32_dxgi.py` `190` L, `core/igpu_probe.py` `233` L; zero CPU temp leakage), expanded `core/monitoring_registry.py` (`127` L) to `14` monitors (`6+8`) & `6` thermal consumers, gated `core/coordinator_monitoring.py` (`163` L), `system_metrics.py`, `telemetry_collector.py`, & `__init__.py`, added 12th Dashboard card, 13th Telemetry card (7-row Studio reflow + dual-trace `spark_igpu`), & 8th Settings card, fixed `tcl86t.dll` `FDCapture` crashes in `tests/conftest.py` (`37` L), authored `tests/test_igpu_probe_and_cards.py` (`325` L) & aligned 8 suites, synced dual `memory.md` (`S.No 036`, `< 20 KB`), and pruned `temp_prompt/integrated_igpu_card/`.
- **Verification Proof:** `pytest` **130/130** (+ 21 subtests), `unittest` **130/130** (`26.499s`), Rule 28 AST (33 files) PASS, `npm run rules:check` **15/15 PASS**, `gitleaks` **0** leaks, live Intel UHD 630 `1.7%` / `igpu_temp_c: None`, `PID 13844` preserved.
