# Daily Changes Log - 2026-11-29

> **Date:** 2026-11-29  
> **Project:** Smart Shutdown (`smart-shutdown`)  
> **Primary Developer:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)  

---

## [CHG-20261129-001] - 2026-11-29 00:31:00
- **Change ID:** `CHG-20261129-001`
- **Timestamp:** `2026-11-29 00:31:00`
- **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)
- **Entry File:** [`change_CHG-20261129-001_00-31-00.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/changes_log/entries/2026-11-29/change_CHG-20261129-001_00-31-00.md)
- **Target Files:** `core/igpu_probe.py`, `core/igpu_win32_dxgi.py`, `core/{__init__,coordinator_monitoring,monitoring_registry,system_metrics,telemetry_collector}.py`, `gui/components/{dashboard_view,health_summary,health_system_cards,monitoring_visibility,settings_monitoring_grid,telemetry_sparklines,telemetry_specs,telemetry_thermal_specs,telemetry_view}.py`, `gui/unified_app.py`, `tests/conftest.py`, `tests/test_igpu_probe_and_cards.py`, 8 aligned `tests/test_*.py` suites, `memory.md`, `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*`
- **Summary Reason:** Executed `TASK-INTEGRATED-IGPU-CARD-001` (`AUTH-MGR-20261128-IGPU-P4REL`): added universal DXGI/D3DKMT/PDH/CIM `IGpuProbe` (`core/igpu_win32_dxgi.py` `190` L, `core/igpu_probe.py` `233` L; zero CPU temp leakage), expanded `core/monitoring_registry.py` (`127` L) to `14` monitors (`6+8`) & `6` thermal consumers, gated `core/coordinator_monitoring.py` (`163` L), `system_metrics.py`, `telemetry_collector.py`, & `__init__.py`, added 12th Dashboard card, 13th Telemetry card (7-row Studio reflow + dual-trace `spark_igpu`), & 8th Settings card, fixed `tcl86t.dll` `FDCapture` crashes in `tests/conftest.py` (`37` L), authored `tests/test_igpu_probe_and_cards.py` (`325` L) & aligned 8 suites, synced dual `memory.md` (`S.No 036`, `< 20 KB`), and pruned `temp_prompt/integrated_igpu_card/`.
- **Verification Proof:** `pytest` **130/130** (+ 21 subtests), `unittest` **130/130** (`26.499s`), Rule 28 AST (33 files) PASS, `npm run rules:check` **15/15 PASS**, `gitleaks` **0** leaks, live Intel UHD 630 `1.7%` / `igpu_temp_c: None`, `PID 13844` preserved.
