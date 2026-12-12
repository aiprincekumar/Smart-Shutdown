# Detailed Change Entry: CHG-20261208-001

> **Change ID:** `CHG-20261208-001`  
> **Timestamp:** `2026-12-08 03:32:54`  
> **Author:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)  
> **Task ID:** `TASK-TITLEBAR-DRAG-SMOOTH-001`  
> **Authorization Tokens:** `AUTH-MGR-20261208-TITLEBAR-001` (Decision Gate / `P1`, `P2`, `P2B`, `NATIVEDRAG`, `P2B-NATIVE`) | `AUTH-MGR-20261208-TITLEBAR-QA3` (Independent QA `GRADE_A_PLUS`) | `AUTH-MGR-20261208-TITLEBAR-SYNC1` (Post-QA Sync)  
> **Target Scope:** `gui/components/title_bar.py` (`311` L, `15,601` B), `core/win32_window.py` (`194` L, `6,331` B), `gui/window_chrome_bridge.py` (`414` L, `15,297` B), `tests/test_titlebar_drag_smooth.py` (`364` L, `18,613` B), `memory.md` (`S.No 054`), `C:\Users\Atul Verma\.gemini\memory.md`, `changes_log/*` (`gui/unified_app.py`, `tests/test_titlebar_and_maximize.py`, `data/`, `logs/`, `output/`, `dist/`, `.agents/rules/` untouched; no Git commit/push)  
> **Governing Standards:** Universal Rules 1, 6, 8, 12, 13, 15, 16, 20, 21, 23, 27, 28

---

## 📋 1. Scope & Verified Implementation Deliverables

1. **Full-Surface Draggable Title Bar & Button Exclusions ([`gui/components/title_bar.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/gui/components/title_bar.py) — `311` L, `15,601` B):**
   - Persisted `self.right_cluster` & `self.left_cluster` (`fill="both", expand=True`) without altering `right_cluster.pack_slaves()` (`(btn_hud, btn_min, btn_max, btn_close)`).
   - Added `get_draggable_widgets()` returning deduplicated `(self, left_cluster, right_cluster, lbl_branding, pill_ai, pill_sentinel)` plus non-button descendants while excluding `tk.Button` widgets and `(btn_mode, btn_hud, btn_min, btn_max, btn_close)`.
2. **64-Bit Win32 Window Drag & Mouse Helpers ([`core/win32_window.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/core/win32_window.py) — `194` L, `6,331` B):**
   - Extended `_configure_user32_window_apis()` with `hasattr`-guarded 64-bit `argtypes`/`restype` for `GetCursorPos`, `GetWindowRect`, `ReleaseCapture`, `SendMessageW` (`c_ssize_t`), `GetAsyncKeyState`, `GetKeyState`, and `GetSystemMetrics`.
   - Added `get_cursor_pos()`, `get_window_rect()`, `move_hwnd_pos()` (`SetWindowPos` `0x0015` = `SWP_NOSIZE|SWP_NOZORDER|SWP_NOACTIVATE`), `is_primary_mouse_down()` (`SM_SWAPBUTTON` + `0x8000` check), and `begin_native_drag()` (`ReleaseCapture()` + `SendMessageW(hwnd, WM_NCLBUTTONDOWN [0x00A1], HTCAPTION [2], signed POINTS LPARAM)`).
3. **Native Win32 DWM Drag Handoff & Coalesced Fallback ([`gui/window_chrome_bridge.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/gui/window_chrome_bridge.py) — `414` L, `15,297` B):**
   - Updated `bind_titlebar_drag()` to bind `<ButtonPress-1>`, `<B1-Motion>`, and `<ButtonRelease-1>` idempotently (`_titlebar_drag_bound`) across `_resolve_draggable_targets(tb)`.
   - Implemented zero-lag native Win32 DWM drag handoff (`_should_use_native_drag` -> `begin_native_drag` + single `app.update_idletasks()` sync + `"break"`) for live Windows interactive drags (`~WS_CAPTION & ~WS_THICKFRAME & ~WS_MAXIMIZEBOX` prevents Aero-Snap desync), plus coalesced `after_idle` + `8ms` (`_DRAG_ANTI_STARVATION_SEC = 0.008`) `move_hwnd_pos`/`app.geometry` fallback for synthetic/mock/non-Win32 paths.
   - Added `_cancel_pending_drag()` in `toggle_maximize_restore()` and `apply_titlebar_mode()`.
4. **Deterministic Regression Suite ([`tests/test_titlebar_drag_smooth.py`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/tests/test_titlebar_drag_smooth.py) — `364` L `< 400`, `18,613` B, single UTF-8 BOM, pure LF, max fn `45` L):**
   - Authored 10 deterministic tests covering full-surface drag, button exclusion, left/right cluster drag + release sync, motion coalescing/anti-starvation/duplicate-skip, 64-bit Win32 helpers & guards, `is_primary_mouse_down()`/`begin_native_drag()`, native live drag `"break"` path, and maximize/native guards (`gui/unified_app.py` and `tests/test_titlebar_and_maximize.py` `0` diff).
5. **Post-QA Hygiene & Dual Memory / Audit Sync:**
   - Pruned `temp_prompt/titlebar_drag_smooth_fix/` (preserving `temp_prompt/README.md` and the 4 other `temp_prompt/` subdirs) and test/bytecode caches (`.pytest_cache`, `__pycache__`), keeping `PID 12272`, `data/`, `logs/`, `output/`, `dist/`, and `.agents/rules/` untouched; synced 5-tier `changes_log/` & dual `memory.md` (`S.No 054`).

---

## 🛠️ 2. Diagnostic 7-Column Matrix (Rule 20)

| S.No | File / Scope | Root Cause | Proposed Fix | Post-Fix Impact | Phase # | Test Gate |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `gui/components/title_bar.py` | Title bar lacked full-surface cluster references & draggable widget filtering | Persisted `left_cluster`/`right_cluster` (`fill="both", expand=True`) & added `get_draggable_widgets()` excluding buttons | Entire non-button title bar surface drags smoothly while preserving button order | P1–P2B | `59/59` targeted, `336/336` full `pytest` |
| 2 | `core/win32_window.py` | Missing 64-bit Win32 cursor, rect, capture-release, & `WM_NCLBUTTONDOWN` drag APIs | Extended `_configure_user32_window_apis()` and added `get_cursor_pos()`, `get_window_rect()`, `move_hwnd_pos()`, `is_primary_mouse_down()`, `begin_native_drag()` | Safe 64-bit Win32 native drag initiation & non-activating `SetWindowPos` moves | P2–P2B-NATIVE | `59/59` targeted, `321` `unittest` |
| 3 | `gui/window_chrome_bridge.py` | Naive Tkinter `app.geometry` drag lagged under rapid motion & lacked DWM handoff | Added native DWM handoff + `"break"`, coalesced `after_idle` + `8ms` anti-starvation fallback, & `_cancel_pending_drag()` | Zero-lag native Windows drags & smooth coalesced fallback on synthetic/mock paths | P1–P2B-NATIVE | `336/336` `pytest`, `321` `unittest` |
| 4 | `tests/test_titlebar_drag_smooth.py` | No dedicated regression suite for smooth/native title bar dragging & Win32 guards | Authored 10 deterministic tests (`364` L, max fn `45` L) covering clusters, coalescing, 64-bit APIs, & maximize guards | Full regression coverage with `0` diff to `unified_app.py` & `test_titlebar_and_maximize.py` | QA3 & Sync | `13/13` `rules:check`, `0` `gitleaks` |

---

## 🧪 3. Independent QA Grade A+ Proof (`AUTH-MGR-20261208-TITLEBAR-QA3`)

- **Targeted `pytest` (`5` suites):** `59 passed, 8 subtests passed in 21.76s` (`exit 0`).
- **Full `pytest`:** `336 passed in 105.43s` (`0` failed, `0` skipped, `exit 0`).
- **Full `unittest discover`:** `321` tests in `91.808s` — `OK` (`exit 0`).
- **Static & Smoke Gates:** `py_compile` (`6` files) & `smart_shutdown.py --help` (`exit 0`).
- **Rules & Secrets Gate:** `npm run rules:check` **13/13 PASS** (`exit 0`); `gitleaks detect --redact` **0 leaks** & `gitleaks detect --no-git --redact` **0 leaks** (`exit 0`).