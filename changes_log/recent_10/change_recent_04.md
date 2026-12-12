# Detailed Change Entry: CHG-20261210-001

> **Change ID:** `CHG-20261210-001`  
> **Timestamp:** `2026-12-10 15:47:27`  
> **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)  
> **Task ID:** `TASK-TRAY-CLOSE-DND-FIX-001`  
> **Verification Gates:** `AUTH-MGR-20261209-DND-P1`, `AUTH-MGR-20261209-DND-P2`, Independent QA `AUTH-MGR-20261209-DND-QA1` (`GRADE_A_PLUS`), Sync `AUTH-MGR-20261209-DND-SYNC1`  
> **Target Scope:** Close-to-Tray Windows DND `"Alarms only"` Fix (`core/win32_tray_hide.py`, `core/win32_window.py`, `gui/tray_lifecycle.py`, `gui/components/timer_only/window.py`, `tests/test_tray_close_dnd_regression.py`), Post-QA cache/temp pruning, and 5-tier `changes_log/` + Rule 23 dual `memory.md` sync.  
> **Governing Standards:** Universal Rules 1, 6, 8, 12, 13, 16, 20, 21, 22, 23, 27, 28

---

## 📋 1. Root Cause & Verified Implementation Deliverables

1. **Confirmed Root Cause (`AUTH-MGR-20261209-DND-P1`):**
   - On Windows 10 Pro `22H2` (`19045.6466`), CloudStore `quietmomentfullscreen` (`AlarmsOnly`) activates when a frameless (`~WS_CAPTION`, `~WS_THICKFRAME`) or fullscreen `HWND_TOPMOST` window withdraws without safe foreground handoff or stays visible after tray dock.
   - `dock_app_to_tray()` (`gui/tray_lifecycle.py`) withdrew `mini_hud` and `app` without calling `hide_fullscreen_timer_only(app)`, leaving fullscreen `TimerOnlyWindow` (`1920x1080`, `HWND_TOPMOST`) visible; additionally, `dock_app_to_tray()` and `TimerOnlyWindow.hide_window()` directly called `withdraw()` (`SW_HIDE`) on an active foreground `WS_POPUP | WS_EX_APPWINDOW` (`0x00040000`) / `HWND_TOPMOST` window without handing off foreground or stripping `WS_EX_APPWINDOW`, risking `NULL`/`Progman`/`WorkerW` focus drops. `Win32TrayIcon.notify()` (`Shell_NotifyIconW(NIM_MODIFY, NIF_INFO)` with `NIIF_INFO | NIIF_NOSOUND`) was verified non-trigger and preserved unchanged; synchronous `ShowWindow(SW_MINIMIZE)` inside Tk callbacks causes `PyEval_RestoreThread` (`tstate=NULL`) and `overrideredirect(False)` causes HWND recreation / native frame flash.

2. **Zero-Tk Win32 Handoff & Style Preparation:**
   - [`core/win32_tray_hide.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/core/win32_tray_hide.py) (`256` L, `10,201` B, zero-Tk, BOM+LF): added `_MONITORINFO`, `_is_hwnd_cloaked`, `_is_hwnd_fullscreen_on_monitor`, `_is_eligible_handoff_window`, `find_safe_foreground_handoff_with_user32` (walks Z-order skipping invisible/iconic/cloaked/tool/excluded/`Progman`/`WorkerW`/`Shell_TrayWnd`, preserves intentional user fullscreen apps, falls back to `Shell_TrayWnd` only to prevent bare desktop focus), and `prepare_hwnd_for_tray_hide_with_user32` (foreground handoff, strips `WS_EX_APPWINDOW` only when frameless `not (style & _WS_CAPTION)`, non-blocking `SetWindowPos(..., SWP_ASYNCWINDOWPOS | SWP_NOACTIVATE | SWP_FRAMECHANGED)`, optional `HWND_NOTOPMOST`).
   - [`core/win32_window.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/core/win32_window.py) (`359` L, `12,705` B, zero-Tk, BOM+LF): bound 10 64-bit Win32 APIs and re-exported `find_safe_foreground_handoff_hwnd` & `prepare_hwnd_for_tray_hide`.

3. **Tray Lifecycle & Fullscreen `TimerOnlyWindow` Integration:**
   - [`gui/tray_lifecycle.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/gui/tray_lifecycle.py) (`376` L, `16,818` B, BOM+LF): added `_resolve_widget_top_hwnd`, `_collect_app_overlay_hwnds`, and `_prepare_app_window_for_tray_hide` (`sys.platform == "win32" and not is_running_under_test()`); `dock_app_to_tray()` now calls `hide_fullscreen_timer_only(app)` + `_prepare_app_window_for_tray_hide(app)` before `app.withdraw()`; `apply_startup_tray_dock()` calls `_prepare_app_window_for_tray_hide(app)`.
   - [`gui/components/timer_only/window.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/gui/components/timer_only/window.py) (`247` L, `9,977` B, BOM+LF): `hide_window()` in `"fullscreen"` clears `-topmost` and calls `prepare_hwnd_for_tray_hide(hwnd, clear_topmost=True)` before `self.withdraw()`; `show_mode()` re-enforces `attributes("-topmost", True)` before `_enforce_topmost()`.

4. **Regression Tests & Certified Independent QA (`AUTH-MGR-20261209-DND-QA1`):**
   - Authored [`tests/test_tray_close_dnd_regression.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/tests/test_tray_close_dnd_regression.py) (`343` L, `20,174` B, BOM+LF, hermetic `ANTIGRAVITY_TEST_MODE=1`).
   - Certified `GRADE_A_PLUS`: `py_compile` (`5` files) & `smart_shutdown.py --help` `exit 0`; targeted `pytest` `71/71` + `22` subtests (`56.82s`); full `pytest` `399/399` (`230.71s`, `0` skipped); full `.venv` `unittest` `384/384` (`201.079s`, `OK`); live `-X faulthandler` smoke `LIVE_SMOKE_OK` (`exit 0`, `wnf_stamp=17230, wnf_profile=0, quns=2`, `WS_EX_APPWINDOW` `0x40000->0x0->0x40000`, `HWND_TOPMOST` `0x88->0x80->0x8->0x0`; note `WinSta0\exebox-*` isolation means live interactive `WinSta0\Default` confirmation is flagged); Rule 28 AST/BOM/LF `5/5` pass; `npm run rules:check` `13/13` `exit 0`; `gitleaks` git & no-git `0` leaks.

---

## 🛠️ 2. Diagnostic 7-Column Matrix (Rule 20)

| S.No | File / Scope | Root Cause | Proposed Fix | Post-Fix Impact | Phase # | Test Gate |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `core/win32_tray_hide.py`, `core/win32_window.py` | Direct `SW_HIDE` on frameless `WS_POPUP \| WS_EX_APPWINDOW` lacked safe non-desktop foreground handoff & async style cleanup | Added `core/win32_tray_hide.py` (`256` L, zero-Tk) Z-order handoff & non-blocking `SetWindowPos`, bound 10 64-bit Win32 APIs & re-exports in `win32_window.py` (`359` L) | Prevents `NULL`/`Progman`/`WorkerW` focus drops & stale `WS_EX_APPWINDOW` without `PyEval_RestoreThread` crash or frame flash | P1–P2 | `71/71` targeted & `399/399` `pytest` |
| 2 | `gui/tray_lifecycle.py`, `gui/components/timer_only/window.py` | `dock_app_to_tray()` omitted `hide_fullscreen_timer_only(app)`, and `TimerOnlyWindow.hide_window()` left `HWND_TOPMOST` on fullscreen hide | Added `_resolve_widget_top_hwnd`, `_collect_app_overlay_hwnds`, `_prepare_app_window_for_tray_hide`, wired `hide_fullscreen_timer_only` & `clear_topmost=True` + `show_mode()` `-topmost` restore | Clean tray dock & `Esc`/Close withdrawal across normal, maximized, and fullscreen modes; preserves `Win32TrayIcon` toast flags | P2 | `384/384` `unittest` & `LIVE_SMOKE_OK` |
| 3 | `tests/test_tray_close_dnd_regression.py` | Lacked automated regression coverage for Z-order handoff, async `SetWindowPos`, fullscreen hide, and dock/restore parity | Authored hermetic `test_tray_close_dnd_regression.py` (`343` L, `20,174` B, BOM+LF, `ANTIGRAVITY_TEST_MODE=1`) | Deterministic CI regression gate with `5/5` AST/BOM/LF, `13/13` `rules:check`, and `0` `gitleaks` leaks | QA1 | `npm run rules:check` & `gitleaks` |
