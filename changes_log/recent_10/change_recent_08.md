# Detailed Change Entry: CHG-20261209-001

> **Change ID:** `CHG-20261209-001`  
> **Timestamp:** `2026-12-09 17:11:08`  
> **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)  
> **Task ID:** `TASK-TITLEBAR-CLICK-CRASH-FIX-001`  
> **Authorization Tokens:** `AUTH-MGR-20261209-TITLEBAR-QA1` (Independent QA `GRADE_A_PLUS`) | `AUTH-MGR-20261209-TITLEBAR-P1` (Diag), `AUTH-MGR-20261209-TITLEBAR-P2` (Fix), `AUTH-MGR-20261209-TITLEBAR-P3` (Tests) | `AUTH-MGR-20261209-TITLEBAR-SYNC1` (Post-QA Sync)  
> **Target Scope:** `core/win32_window.py` (`301` L, `10,723` B), `gui/window_chrome_bridge.py` (`381` L, `13,980` B), `tests/test_titlebar_drag_smooth.py` (`399` L, `20,435` B), `tests/test_titlebar_live_smoke.py` (`254` L, `8,931` B), `memory.md` (`S.No 055`), `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*` (`gui/unified_app.py` [`327` L, `24,441` B], `gui/components/title_bar.py` [`311` L, `15,601` B], `data/`, `logs/`, `output/`, `dist/`, `.agents/rules/` untouched; committed & pushed to origin/master)  
> **Governing Standards:** Universal Rules 1, 6, 8, 12, 13, 15, 16, 20, 21, 23, 27, 28

---

## 📋 1. Root Cause & Verified Implementation Deliverables

1. **Root Cause Diagnosed (`AUTH-MGR-20261209-TITLEBAR-P1`):**
   - `begin_native_drag()` in [`core/win32_window.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/core/win32_window.py) called `ReleaseCapture()` + synchronous `ctypes.windll.user32.SendMessageW(hwnd, WM_NCLBUTTONDOWN [0x00A1], HTCAPTION [2], packed)` inside Tk `<ButtonPress-1>`, releasing the GIL (`tstate=NULL`) while `DefWindowProcW` entered a modal `SC_MOVE` loop on the Tk thread; when `UnifiedSentinelApp.after(100, _process_events)` fired inside that modal loop, `_tkinter` aborted with `Fatal Python error: PyEval_RestoreThread: ... current Python thread state is NULL` (`-1073740791` / `0xC0000409`).
   - Additionally, [`gui/window_chrome_bridge.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/gui/window_chrome_bridge.py) invoked untyped 32-bit `ctypes.windll.user32` APIs (`GetParent`, `GetWindowLongW`, `SetWindowLongW`, `ShowWindow`, `SystemParametersInfoW`).
2. **64-Bit Win32 API Centralization & Non-Blocking Drag Net ([`core/win32_window.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/core/win32_window.py) — `301` L, `10,723` B, BOM+LF, max fn `31` L):**
   - Centralized 17 64-bit Win32 API signatures (`_configure_user32_window_apis()` with `_USER32_CONFIGURED_REF` identity tracking).
   - Added `_get_configured_user32()`, `_parse_hwnd()`, `_get_window_long()`, `_set_window_long()`, `resolve_top_level_hwnd()`, `apply_frameless_window_styles()`, `get_primary_work_area()`, and `show_window_minimized()`.
   - Hardened `begin_native_drag()` to non-blocking `PostMessageW`, preventing GIL-detached modal `SC_MOVE` reentry on the Tk thread.
3. **Coalesced 64-Bit Chrome Drag & Raw ctypes Removal ([`gui/window_chrome_bridge.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/gui/window_chrome_bridge.py) — `381` L, `13,980` B, BOM+LF, max fn `25` L):**
   - Eliminated synchronous `WM_NCLBUTTONDOWN` modal handoff (`_should_use_native_drag()` returns `False`), routing frameless drags via coalesced 64-bit Win32 `GetCursorPos` + `GetWindowRect` + `move_hwnd_pos` (`SetWindowPos` `0x0015`) + `after_idle`/`8ms` anti-starvation.
   - Removed raw `ctypes`/`windll.user32` calls and constants, delegating HWND resolution, frameless styles, work-area lookup, and minimize calls to `core/win32_window.py`.
4. **Aligned Unit Tests & Unmocked Live Smoke Suite (`AUTH-MGR-20261209-TITLEBAR-P3`):**
   - Updated [`tests/test_titlebar_drag_smooth.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/tests/test_titlebar_drag_smooth.py) (`399` L, `20,435` B, BOM+LF, max fn `41` L): aligned 3 native-drag unit tests (`PostMessageW` contract, `_should_use_native_drag == False` coalesced drag, `_assert_win32_window_64bit_apis()` + zero-motion click safety).
   - Added [`tests/test_titlebar_live_smoke.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/tests/test_titlebar_live_smoke.py) (`254` L, `8,931` B, BOM+LF, max fn `18` L): 4 unmocked `-X faulthandler` live child subprocess tests (`is_running_under_test() == False`, `HistoryStore(":memory:")`, active `after()` timers) covering cold-start clicks across all 6 titlebar surfaces, live Win32 drags/buttons, `tray`->`restore_master_window()`, and direct `begin_native_drag()` `PostMessageW` safety net.
5. **Post-QA Hygiene & Dual Memory / Audit Sync (`AUTH-MGR-20261209-TITLEBAR-SYNC1`):**
   - Pruned `temp_prompt/titlebar_click_crash_fix/` (preserving `temp_prompt/README.md` and pre-existing subdirs), `.pytest_cache/`, `__pycache__/`, and diagnostic probe scratch files; synced 5-tier `changes_log/` & dual `memory.md` (`S.No 055`) with `0` diff in `gui/unified_app.py` & `gui/components/title_bar.py` and committed & pushed to origin/master.

---

## 🛠️ 2. Diagnostic 7-Column Matrix (Rule 20)

| S.No | File / Scope | Root Cause | Proposed Fix | Post-Fix Impact | Phase # | Test Gate |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `core/win32_window.py` | Synchronous `SendMessageW(WM_NCLBUTTONDOWN)` entered modal `SC_MOVE` w/ GIL released (`tstate=NULL`) causing `_tkinter` `0xC0000409` abort on `after()` timer | Centralized 17 64-bit Win32 APIs (`_USER32_CONFIGURED_REF`), added `_get_configured_user32`/`_parse_hwnd`/`_get_window_long`/`_set_window_long`/`resolve_top_level_hwnd`/`apply_frameless_window_styles`/`get_primary_work_area`/`show_window_minimized`, hardened `begin_native_drag()` to `PostMessageW` | Safe 64-bit Win32 surface & non-blocking `PostMessageW` safety net | P1–P2 | `39/39` targeted, `340/340` `pytest` |
| 2 | `gui/window_chrome_bridge.py` | Triggered synchronous modal `WM_NCLBUTTONDOWN` handoff and called untyped 32-bit `ctypes.windll.user32` APIs directly | `_should_use_native_drag()` returns `False` routing via coalesced `GetCursorPos`/`GetWindowRect`/`move_hwnd_pos` + `after_idle`/`8ms`; removed raw `ctypes`/`windll.user32` calls | Crash-free, smooth frameless drag & typed 64-bit Win32 delegation | P2 | `340/340` `pytest`, `325/325` `unittest` |
| 3 | `tests/test_titlebar_drag_smooth.py` | 3 unit assertions expected old synchronous `SendMessageW` / `_should_use_native_drag == True` contract | Aligned 3 tests (`PostMessageW` contract, `_should_use_native_drag == False` coalesced drag, `_assert_win32_window_64bit_apis()` + zero-motion click safety) | Full unit coverage matching crash-free architecture (`399` L) | P3 | `39/39` targeted, `340/340` `pytest` |
| 4 | `tests/test_titlebar_live_smoke.py` | No unmocked `-X faulthandler` subprocess smoke test verifying live Win32 clicks/drags with active `after()` timers | Added 4 unmocked `-X faulthandler` child subprocess tests across all 6 titlebar surfaces, live Win32 drags/buttons, `tray`->`restore_master_window()`, & `begin_native_drag()` | Real-world Tk + Win32 crash immunity proven under `faulthandler` (`4/4`, `14.587s`) | P3–QA1 | `4/4` live smoke, `13/13` `rules:check`, `0` `gitleaks` |

---

## 🧪 3. Independent QA Grade A+ Proof (`AUTH-MGR-20261209-TITLEBAR-QA1`)

- **Targeted `pytest`:** `39/39` passed (`32.31s`, `exit 0`).
- **Full `pytest`:** `340/340` passed + `75` subtests (`127.80s`, `0` failed, `0` skipped, `exit 0`).
- **Full `unittest discover`:** `325/325` tests (`113.788s`, `OK`, `exit 0`).
- **Live Unmocked `-X faulthandler` Smoke:** `4/4` via `.local\bin\python.exe -X faulthandler` (`14.587s`, `exit 0`).
- **Static & Smoke Gates:** `py_compile` (`6` files) & `smart_shutdown.py --help` (`exit 0`).
- **Rules & Secrets Gate:** `npm run rules:check` **13/13 PASS** (`exit 0`); `gitleaks detect --redact` & `gitleaks detect --no-git --redact` **0 leaks** (`exit 0`).
