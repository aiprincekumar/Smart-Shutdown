# Smart Shutdown - Project Memory Dossier

> **Document Type:** Active Project Working Memory & Architectural State Manifest (Universal Rule 21 & 23)  
> **Project Scope:** Smart Shutdown (`smart-shutdown` / `smart_shutdown`) - Intelligent Windows Power & Inactivity Daemon  
> **Target Path:** [`memory.md`](file:///c:/Users/Atul%20Verma/Desktop/Smart%20Shutdown/memory.md)  
> **Primary Developer:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com`)  
> **Constitutional Anchors:** [`foundation_core.md`](file:///.agents/rules/foundation_core.md) | [`architecture_recommendation.md`](file:///.agents/rules/architecture_recommendation.md) | [`dynamic_departments_matrix.md`](file:///.agents/rules/dynamic_departments_matrix.md)

---

## 🚦 0. Live Agent State & Stateful Handoff Ledger (Decision Gate State Machine)

> **Document Type:** Live Dynamic Execution State Machine Ledger  
> **Active Project:** `Smart Shutdown` (Workspace path: `c:\Users\Atul Verma\Desktop\Smart Shutdown`)  
> **Active Task ID:** `TASK-TELEMETRY-11-SPARKLINES-001` (TelemetryView 11-Card Live CanvasSparklines & Anti-Double-Push Gating)  
> **Authorization Token:** `AUTH-MGR-20261126-TELEMETRY-11SPK-P4REL` (Grade A+ QA `AUTH-MGR-20261126-TELEMETRY-11SPK-P4QA` & Release Certified)  
> **Current Gate State:** `COMPLETED` (Phases 1–4 Certified & Released Locally)  
> **Phase:** Phase 4B Post-QA Ephemeral Cleanup, 5-Tier `changes_log/`, Memory Sync & Rule 15 Local Micro-Commit (`COMPLETED`)  
> **Test Status:** `pytest` & `unittest` **45/45 PASSED**; `rules:check` **22/22**, `gitleaks` **0**; 100% Rule 28 & UTF-8 BOM compliant  
> **Status:** `COMPLETED` (Live daemon active per `smart_shutdown.lock`: PID `4800`; `logs/smart_shutdown.log`, `smart_shutdown_settings.json`, and untracked `installer/RELEASE_v1.0.0.md` preserved)  
> **Sub Manager Heartbeat:** HEALTHY (Live daemon `smart_shutdown.lock` PID `4800` & untracked `installer/RELEASE_v1.0.0.md` preserved)

### 0.0 Current Active Task: TelemetryView 11-Card Live CanvasSparklines (`TASK-TELEMETRY-11-SPARKLINES-001`)
1. **11-Card Live Sparklines & Anti-Double-Push (`AUTH-MGR-20261126-TELEMETRY-11SPK-P1..P4REL`, `CHG-20261126-016`):**
   - **Widget & Zero-Tk Specs:** Added `CanvasSparkline.set_colors()` (`gui/components/sparklines.py`, `137` L), pure zero-Tk `gui/components/telemetry_sparklines.py` (`155` L; `SPARKLINE_SPECS`, `SPARKLINE_FILL_MAP`, `resolve_sparkline_colors`, trigger-guarded `extract_sparkline_sample`), and aligned `telemetry_specs.py` (`204` L).
   - **UI, Bridge & Tests:** Refactored `telemetry_view.py` (`225` L) to render live `CanvasSparkline` (`spark_<key>`) on all 11 cards (preserving `lbl_ai_sub`/`lbl_input_sub`, `card_l1..l4`, `card_input`, `spark_cpu`, `spark_net`) and gated `push_sparklines=False` across `app_event_handlers.py` (`131` L), `app_event_bridge.py` (`290` L), & `unified_app.py` (`285` L); extended `test_telemetry_view_11_cards.py` (`309` L) & added `test_telemetry_11_sparklines.py` (`317` L). Certified **45/45** `pytest`/`unittest`, `rules:check` **22/22**, `gitleaks` **0**.

### 0.1 Historical Certified Milestones (Concise Archive)
1. **Telemetry Tab 11 Metrics (`TASK-TELEMETRY-TAB-11-METRICS-001`):** Added `telemetry_specs.py` (`204` L), refactored `telemetry_view.py` inside `SlimScrollableFrame`, synced `unified_app.py`/`app_event_handlers.py`, added `test_telemetry_view_11_cards.py` (**36/36 PASS**, `CHG-20261126-015`).
2. **Live System Metrics & 5px Scrollbar (`TASK-DASHBOARD-LIVE-METRICS-SCROLLBAR-001`, `eeef488`):** Added `core/system_metrics.py` (`148` L), `health_system_cards.py` (`169` L), `slim_scrollbar.py` (`170` L), 11 health cards in `dashboard_view.py` (`343` L), and `tests/` (**28/28 PASS**, `CHG-20261126-014`).
3. **Action Pill Height 40px (`TASK-DASHBOARD-PILL-HEIGHT-40-001`, `1ec082f`):** Updated 6 action pills in `DashboardView._build_action_grid` (`height=38` -> `40`, `corner_radius=11`, `268x268` gauge intact, `CHG-20261126-013`).
4. **Dashboard Audio & Process Tree Cards (`TASK-DASHBOARD-HEALTH-CARDS-001`, `0a61fe3`):** Extracted `health_summary.py`, `coordinator_helpers.py`, `app_event_handlers.py`, `normalize_telemetry_defaults`, and `tests/` (**15/15 PASS**, `CHG-20261126-012`).
5. **Tactile 38px Pills & Left Layout (`9446380`, `06c4075`, `CHG-20261126-010`/`011`):** Upgraded `PillButton` (`corner_radius=11, height=38`) and `CircularCountdownGauge` (`268x268`).
6. **README, Direct GUI, Cleanup & History Reset (`b48839f`, `7c6733b`, `f590b64`, `631452b`, `CHG-20261126-005`..`009`):** Enhanced `README.md` (`< 22 KB`), rewrote `Smart_Shutdown.bat` (`--gui`), reset git history, pruned caches.
7. **Timing, 3-State, Persistence & Rename (`CHG-20261126-001`..`004`, `CHG-20261125-001`..`005`):** Live `15m`/`60s`, Sim `5m`/`60s`, `RUNNING` vs `Idle`/`Active`/`Away`, `core/settings_store.py` (`fsync`+`.bak`), Smart Shutdown rename & audit (**302..346 PASS**).

---

## ⚙️ 1. Project Identity, Mission & Runtime Environment

- **Project Name:** Smart Shutdown (`smart-shutdown`)
- **Core Mission:** Autonomous Windows inactivity detection, external Antigravity IDE/AI session analysis, graceful Tkinter countdown warning overlay & Mini HUD, and safe system power management (`shutdown`, `sleep`, `hibernate`, `lock`) for unattended workstations.
- **Runtime Environment:** Windows 10/11 x64 | Python 3.10+ (3.12+ active) | `tkinter`, `psutil>=5.9.0`, `pillow>=10.0.0`; primary Win32 APIs via stdlib `ctypes` (`pywin32>=306` optional fallback); optional `pycaw>=20240210` + `comtypes>=1.2.0` (WASAPI audio) & `pystray>=0.19.0` (tray)
- **Primary Entry Points:** `smart_shutdown.py`, `Smart_Shutdown.bat`
- **Runtime Artifacts:** `logs/smart_shutdown.log`, `smart_shutdown.lock`, `smart_shutdown_settings.json` (gitignored local config), Startup shortcut `Smart_Shutdown.lnk`

---

## 🗺️ 2. Pre-Mapped Directory Topology (Zero-Scan Bootstrap)

```
Smart Shutdown/ (Product: Smart Shutdown)
├── .agents/rules/                      # Mirrored canonical rules (8 core + 14 departments_archive/)
├── core/                               # Modular backend engine & legacy countdown dialog (27 files)
│   ├── __init__.py                     # Package exports & public API
│   ├── analyzer.py                     # External Antigravity session analyzer & idle evaluator
│   ├── app_closer.py                   # Safe multi-tier application closer
│   ├── app_targets.py                  # Critical OS whitelist & user app targets
│   ├── audio.py                        # WASAPI audio endpoint session poller
│   ├── config.py                       # Global paths, logger ("SmartShutdown"), settings persistence
│   ├── console.py                      # Windows console window hiding utility
│   ├── coordinator.py                  # Master state machine & background monitoring loop
│   ├── coordinator_helpers.py          # Extracted coordinator state/telemetry/blocker helpers
│   ├── gui.py                          # Legacy Tkinter countdown window (347 lines, < 24 KB)
│   ├── gui_widgets.py                  # Extracted legacy GUI widget builders (131 lines)
│   ├── input_hook.py                   # Real-time physical keyboard/mouse activity tracker
│   ├── killer.py                       # Graceful & force process termination routines
│   ├── models.py                       # LifecycleState, TargetMode, AntiGravityAIState, TelemetryEvent
│   ├── monitor.py                      # Headless polling & state machine loop
│   ├── monitor_power.py                # Win32 DPMS display power toggle
│   ├── process_tree.py                 # Process tree inspection & descendant safety
│   ├── settings_store.py               # Atomic JSON persistence, fsync, .json.bak recovery
│   ├── shutdown.py                     # Windows shutdown/abort wrapper
│   ├── shutdown_dispatcher.py          # Multi-action power dispatcher (shutdown/sleep/hibernate/lock)
│   ├── startup.py                      # Windows Startup shortcut manager (Smart_Shutdown.lnk)
│   ├── system_metrics.py               # Live RAM, SystemDrive Disk, cached GPU/Temp, Battery & Uptime (148 L)
│   ├── system_tray.py                  # Detached pystray system tray controller
│   ├── telemetry_collector.py          # Live CPU/Net/Disk/Audio/Process/System telemetry collector & defaults (166 L)
│   ├── transcript_sentinel.py          # External Antigravity transcript watcher
│   ├── waiting_gate.py                 # User prompt / subagent waiting gate evaluator
│   └── win32_window.py                 # Win32 window enumeration & graceful close helpers
├── gui/                                # Unified Fluent Dark Tkinter Desktop App & Mini HUD (31 files)
│   ├── __init__.py                     # PEP 562 lazy barrel exports
│   ├── app_event_bridge.py             # Extracted coordinator-to-GUI event bridge
│   ├── app_event_handlers.py           # Extracted coordinator event handlers & state sync
│   ├── countdown_overlay.py            # Pre-shutdown countdown overlay
│   ├── settings_window.py              # Standalone settings window wrapper
│   ├── theme.py                        # Fluent Dark color & font tokens
│   ├── unified_app.py                  # Master window orchestrator (UnifiedSentinelApp)
│   ├── components/                     # 24 UI components & resolvers (incl. health_summary.py, health_system_cards.py, slim_scrollbar.py, telemetry_specs.py, telemetry_sparklines.py)
│   └── dialogs/                        # __init__.py, close_confirm_dialog.py
├── tests/                              # Unit & offscreen Tk layout verification suite (7 files)
│   ├── __init__.py                     # Package marker
│   ├── test_dashboard_health_cards.py  # 11 health cards, pure formatters, bridge sync, Rule 28/BOM (396 L)
│   ├── test_dashboard_health_layout.py # Offscreen Tk 780x520 & 720x500: 11 cards + 40px pills + 5px scrollbar (193 L)
│   ├── test_slim_scrollbar_and_dashboard_cards.py # SlimScrollableFrame, mousewheel & 11-card viewport (210 L)
│   ├── test_system_metrics_and_cards.py # Live RAM/Disk/GPU/Battery/Uptime & system card formatters (292 L)
│   ├── test_telemetry_11_sparklines.py # 11 CanvasSparkline waveforms, trigger guards & anti-double-push (317 L)
│   └── test_telemetry_view_11_cards.py # Tab 2 TelemetryView 11 cards, scroll, aliases & bridge sync (309 L)
├── launchers/                          # 00..09 Windows batch presets (10 files, BOM=False, CRLF)
├── scripts/                            # 00..07 CLI scripts, preview_*.py, check-rules-health.js (11 files)
├── changes_log/                        # 5-Tier forensic audit tracking (daily/entries/master/recent_10/summary)
├── logs/                               # Runtime log outputs (smart_shutdown.log)
├── .gitattributes                      # Git EOL/binary normalization rules (BOM=False, LF)
├── .gitignore                          # Git ignore rules (BOM=False, LF)
├── .gitleaksignore                     # Secret scanner suppression rules (BOM=False, LF)
├── smart_shutdown.py                   # Unified CLI & GUI entrypoint
├── Smart_Shutdown.bat                  # Direct GUI batch launcher (BOM=False, CRLF)
├── smart_shutdown_settings.json        # Persisted runtime settings (gitignored local config)
├── requirements.txt                    # Python dependency manifest (BOM=False, LF)
├── LICENSE                             # MIT License (2026 Atul Verma, BOM=False, LF)
├── README.md                           # Public repository documentation (BOM=False, LF)
├── package.json                        # Node workspace metadata ("smart-shutdown", rules:check)
├── cliff.toml                          # git-cliff changelog configuration
├── CHANGELOG.md                        # Conventional Commits changelog
└── memory.md                           # Active working memory & ecosystem state
```

---

## 🩺 3. Diagnostic Tracking Matrix (Universal Rule 20)

| S.No | Defect / File | Root Cause | Proposed Fix | Post-Fix Impact | Phase # | Test Gate |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 001 | `.agents/rules/` | Governance rules only global | Mirrored 8 core + 14 playbooks | Zero-drift canonical rules | Phase 1 | Parity MD5 (Pass) |
| 002 | `scripts/check-rules-health.js` | No automated rule check | Modular health checker (< 280 lines) | Deterministic npm rule gate | Phase 1 | `npm run rules:check` |
| 003 | `memory.md` | Lacked zero-scan local anchor | Root `memory.md` with topology/state | Instant zero-scan bootstrap | Phase 2 | UTF-8 BOM & Size |
| 004 | `CHANGELOG.md` | Missing UTF-8 BOM | Prepend BOM + `cliff.toml` | Rule 5 & 8 compliance | Phase 3 | BOM Check (Pass) |
| 005 | Legacy `windows_idle_detector` | Unstaged relocated deletions | Cleanly staged deletions | Clean working tree | Phase 3 | `git status` clean |
| 006 | Boot Auto-Startup / Mini-HUD | Shortcut ran legacy CLI | Targeted `--mini-hud` + expand | Topmost Mini HUD on boot | Phases 1-4 | 95 tests PASS |
| 007 | Demo Mode Hang & Banner | 30s grace > 10s demo | 2s grace, 5s reset, decoupled AI | Clean demo completion/reset | Demo Fix | 195 tests PASS |
| 008 | Combined GUI & Core Audit | Monolithic views/closer | Decoupled 6 modules + lazy barrels | Modular architecture | Phases 1-5 | 302/302 PASS |
| 009 | Product Branding & `core/gui.py` | Legacy name & 25.3 KB file | Renamed to Smart Shutdown; split `gui_widgets.py` | Clear identity & Rule 28 | Phases 1-6 | 306/306 PASS |
| 010 | Post-Rename Shortcut & Sync | Stale `.lnk`, 11 Core/GUI drifts | Regenerated `.lnk`, synced 11 files | Lockstep Core/GUI sync | Phases 1-4 | 311/311 PASS |
| 011 | Mini HUD Persistence | Default `False`, non-atomic save | `core/settings_store.py` + `fsync` + `.bak` | Reboot-resilient settings | Phases 1-4 | 337/337 PASS |
| 012 | Active/Away Status Sync | 5s `Idle` flash, hardcoded Away | Unified 5 GUI surfaces, Bugs A-E | Deterministic status parity | Phases 1-4 | 338/338 PASS |
| 013 | Startup Idle Default 3-State | Startup defaulted to `Active` | Emitted `has_user_input`, 3-state sync | Deterministic `Idle` default | QA & Gov | 346/346 PASS |
| 014 | Simulation 1-Min Default | Inherited `15m` Live timer | `simulation_timer_sec` + scoped CLI | Isolated Simulation timer | Phases 1-3 | 346/346 PASS |
| 015 | 3-State & `RUNNING` Sync | `COUNTDOWN_ACTIVE` merged in `AWAY` | Split `RUNNING` vs `Idle`/`Active`/`Away` | Clear countdown vs presence | Phases 1-3 | 346/346 PASS |
| 016 | Live 15m/60s & Sim 5m/60s | Sim `60s` & forced `10s` idle | `DEFAULT_SIMULATION_SECONDS=300`, `60s` idle | Unified Live/Sim defaults | Phases 1-3 | 346/346 PASS |
| 017 | Pre-GitHub Cleanup (`TASK-PRE-GITHUB-CLEANUP-001`) | Tracked `tests/`, `temp_prompt/`, `archive/`, mocks, `.bak`, caches & old log | `git rm` targets, purge caches, harden `.gitignore`, compact `memory.md` | GitHub-ready clean tree; daemon untouched | Cleanup | `rules:check` 22/22, `py_compile`, `gitleaks` 0 |
| 018 | Git History Reset (`TASK-GIT-HISTORY-RESET-001`) | Multi-commit history held old objects | Orphan `clean_root` -> `master`, expire reflogs, `gc --prune=now --aggressive` | Clean single-commit offline `master` | Reset | `rev-list==1`, `rules:check` 22/22, `gitleaks` 0 |
| 019 | `Smart_Shutdown.bat` (`TASK-BAT-DIRECT-GUI-001`) | BOM prefix error, `:menu`/`0..7`, `:end` `pause` | Rewrite `BOM=False`/`CRLF`, `--gui`/`FORWARD_ARGS`, audit 10 launchers | Instant direct GUI & clean CLI exit | Direct GUI | `--help`/`--startup-status` 0, `rules:check` 22/22 |
| 020 | Public Repo Polish (`TASK-PUBLIC-GITHUB-POLISH-001`) | Stale README, missing packaging/EOL rules, tracked local config | Upgrade `README.md`, track `requirements`/`LICENSE`/`.gitattributes`, untrack settings, `LF` EOLs | Public GitHub-ready repo; PID `10280` kept | Polish | `ls-files --eol`, `rules:check` 22/22, `gitleaks` 0 |
| 021 | README Showcase & FAQ (`TASK-README-ENHANCE-002`) | Lacked ASCII UI layout preview, Troubleshooting FAQ, and Contributing guide | Verify code facts; add `UI Preview`, `Troubleshooting & FAQ`, `Contributing`; validate GitHub slugs & `< 22 KB`; log `CHG-20261126-009` | Self-service onboarding, exact anchors & clean docs | Docs | Anchors PASS, `< 22 KB`, `rules:check` 22/22, `gitleaks` 0 |
| 022 | Dashboard Left Layout (`TASK-DASHBOARD-LEFT-LAYOUT-001`) | `240px` gauge left vertical slack; `expand=True` & `tk.Button` pad ratcheted pills `36->42px`; uniform cols clipped `Shutdown Now` at `720x500` | `GaugeGeometry(268)`, `5/6/6` cols (`90/110`), `height=36`, `padx=0, pady=0`, `_on_configure` height-drift guard | Balanced `268x268` gauge + exact `36px` pills (`tw<bw`) at `780x520` & `720x500`; `right_col` untouched | Phases 1-2 & QA | Offscreen Tk PASS, Rule 28 PASS, `rules:check` 22/22, `gitleaks` 0 |
| 023 | Tactile 38px Pill Buttons (`TASK-DASHBOARD-PILL-TACTILE-38-001`) | Flat `36px` (`r=10`) pills lacked 3D depth & slate contrast | `_PillStyle`, `_apply_crescent_rim()`, `_render_pill_surface()`, `corner_radius=11, height=38`, sharpened `#1F2A3C`/`#3E5272` slate | Distinct 3D normal/hover/pressed surfaces at `38px` (`tw<bw`); `268x268` gauge & `right_col` untouched | Impl & QA | Offscreen Tk & pixel-diff PASS, Rule 28 PASS, `rules:check` 22/22, `gitleaks` 0 |
| 024 | Dashboard Audio & Process Tree Cards (`TASK-DASHBOARD-HEALTH-CARDS-001`) | `DashboardView` showed 4/6 cards; `audio_inhibit_enabled` & `is_tree_busy` resets drifted across bridge/coordinator; `720x500` width/height pressure | Extract `gui/components/health_summary.py`, `core/coordinator_helpers.py`, `gui/app_event_handlers.py`; add `Audio Stream` & `Process Tree` cards (`padx=10, pady=5`), `normalize_telemetry_defaults`, and `tests/` | 6 live health cards within `780x520` & `720x500` (`max_reqw=329<=335`, `reqh=306<=407`), decoupled AI vs Process Tree, synced resets | Phases 1-3 | `unittest` 15/15 PASS (`5.426s`), Offscreen Tk PASS, Rule 28 11/11 PASS, `rules:check` 22/22, `gitleaks` 0 |
| 025 | Action Pill Height 40px (`TASK-DASHBOARD-PILL-HEIGHT-40-001`) | 6 action pills in `DashboardView._build_action_grid` rendered at `height=38` instead of `40px` | Update `gui/components/dashboard_view.py` line 154 `height=38` -> `height=40` (`corner_radius=11`, `pill_button.py`, `268x268` gauge, `right_col` untouched) | Exact `40px` pill height (`winfo_height()==40`, `_curr_h==40`) with tactile 3D surface and zero clipping | Impl, QA & Rel | `py_compile`, `--help`, Offscreen Tk `780x520` & `720x500` PASS, `rules:check` 22/22, `gitleaks` 0 |
| 026 | Live System Metrics & 5px Slim Scrollbar (`TASK-DASHBOARD-LIVE-METRICS-SCROLLBAR-001`) | Dashboard `right_col` showed 6 cards without RAM/Disk/GPU/Battery/Uptime or custom slim scroll viewport | Add `core/system_metrics.py` (`148` L) + `telemetry_collector.py` (`166` L); add `health_system_cards.py` (`169` L) + `health_summary.py` (`216` L) for 11 specs; add `slim_scrollbar.py` (`170` L; `5px` `Canvas` scrollbar) + `SlimScrollableFrame` in `dashboard_view.py` (`343` L); expand `tests/` (4 suites) | 11 live cards inside `5px` auto-hide scrolled viewport with pinned header & bottom `eligibility_card`, `40px` pills & `268x268` gauge preserved | Cards 1-4 & Rel | `unittest` & `pytest` **28/28 PASS** (`6.776s`/`6.94s`), Offscreen Tk PASS, `rules:check` 22/22, `gitleaks` 0 |
| 027 | Telemetry Tab 11 Real-Time Metrics (`TASK-TELEMETRY-TAB-11-METRICS-001`) | Tab 2 `TelemetryView` showed 4 unscrollable cards, conflated AI/Tree & Audio/Input, and lacked bridge sync | Add zero-Tk `telemetry_specs.py` (`204` L, 11 `TELEMETRY_CARD_SPECS`); refactor `telemetry_view.py` (`240` L) in `SlimScrollableFrame` (`telemetry_cards.py` untouched); sync `unified_app.py` (`285` L) & `app_event_handlers.py` (`131` L); add `test_telemetry_view_11_cards.py` (`308` L) | All 11 live telemetry metrics scroll smoothly in Studio 2-col / Compact 1-col with decoupled AI/Tree & Audio/Input and bridge parity | Phases 1-4 | `pytest` & `unittest` **36/36 PASS**, `rules:check` 22/22, `gitleaks` 0, Rule 28 & BOM PASS |
| 028 | TelemetryView 11-Card Live Sparklines (`TASK-TELEMETRY-11-SPARKLINES-001`) | Only `cpu`/`net` had `CanvasSparkline`; 9 cards used static `44x10` indicators; secondary UI sync paths risked double-pushing samples | Add `CanvasSparkline.set_colors()` (`sparklines.py` `137` L) & zero-Tk `telemetry_sparklines.py` (`155` L); align `telemetry_specs.py` (`204` L); refactor `telemetry_view.py` (`225` L) to 11 sparklines + `push_sparklines=False` gating across `app_event_handlers.py`/`app_event_bridge.py`/`unified_app.py`; add `test_telemetry_11_sparklines.py` (`317` L) | All 11 cards render color-reactive live waveforms with single-push-per-tick cadence & full alias/scroll parity | Phases 1-4 | `pytest` & `unittest` **45/45 PASS**, `rules:check` 22/22, `gitleaks` 0, Rule 28 & BOM PASS |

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
