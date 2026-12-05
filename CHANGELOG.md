## [2.0.2] - 2026-12-06

### 🐛 Bug Fixes

- *(settings)* Migrate stale `%LOCALAPPDATA%\Smart Shutdown\smart_shutdown_settings.json` defaults once on upgrade and fix `settings_config_binder` required/optional monitor fallback
- *(installer)* Prompt during interactive setup to reset existing user settings to `v2.0.2` defaults or keep existing configuration

## [2.0.1] - 2026-12-06

### 🐛 Bug Fixes

- *(defaults)* Disable native Windows title bar by default (`show_native_titlebar=False`, custom title bar ON)
- *(defaults)* Set Mini HUD style default to Dial (`startup_hud_style="circle_mini"`) across config, tray, and startup grid
- *(defaults)* Disable optional monitoring features by default while keeping required monitors enabled
- *(defaults)* Enable Mini Timer HUD transparency by default (`timer_only_mini_transparent=True`)

## [2.0.0] - 2026-12-06

### 🚀 Features

- *(gui)* Add dedicated two-mode Timer Only window, Interface option, and tray toggles
- *(gui)* Add toggleable transparent background for Timer Only window
- *(settings)* Add Power Features registry and Settings Features sub-tab
- *(gui)* Add custom Win32 title bar, maximize/restore chrome bridge, and Mini HUD style wiring
- *(startup)* Add silent system tray startup sub-tab and --notify-startup default

### 🐛 Bug Fixes

- *(power)* Re-enable Toggle Monitor (DPMS) and Keep Awake defaults with reversible gating
- *(tray)* Wait for `pystray` HWND readiness and sync `silent_startup` on save so startup & minimize-to-tray notifications fire reliably
- *(security)* Harden core, GUI, and security audit findings across runtime paths

## [1.1.0] - 2026-12-03

### 🚀 Features

- *(gui)* Add Audio Stream and Process Tree health cards to DashboardView
- *(dashboard)* Add 5 live system health cards and 5px custom canvas scrollbar
- *(telemetry)* Expand TelemetryView to 11 live metrics inside SlimScrollableFrame
- *(telemetry)* Display live CanvasSparkline waveforms across all 11 telemetry cards
- *(telemetry)* Add multi-component thermal sensors, dual sparklines, and dual status pills
- *(history)* Implement SQLite WAL lifetime history, log backfill, and paginated HistoryView
- *(settings)* Add Monitoring sub-tab with Required/Optional gating and dual-surface reflow
- *(monitoring)* Add universal integrated iGPU (iGPU & Temp) probe, dual-surface cards, and tests
- *(history)* Restructure SQLite v2 multi-table storage, lossless log import, and full event wiring
- *(settings)* Complete Settings tab UX updates, Demo (10s), SlimScrollableFrame, and 13-rule parity
- *(settings)* Complete E2E audit, runtime wiring fixes, UI refinement, and tests
- *(gui)* Overhaul Settings sliders with Fluent Dark ModernSlider & UX suite
- *(gui)* Add default value marker and click-to-reset on ModernSlider
- *(gui)* Add dynamic Dashboard action button and Settings Interface sub-tab

### 🐛 Bug Fixes

- *(thermals)* Enable PyLHM/WMI deps, non-admin PDH fallback, PyLHM crash guard, and rules parity
- *(thermals)* Decouple PDH thermal fallback from wmi import, harden COM scope, and sync 15 rules
- *(thermals)* Resolve PyLHM SubHardware/iGPU flags and add native Windows NVMe/Battery/Board probes
- *(tray)* Route close to system tray or clean exit without Mini HUD

### 📚 Documentation

- *(readme)* Add v1.0.0 Windows installer download badge and section
- *(memory)* Record live daemon PID 13844 in memory and changes_log
- *(memory)* Record CHG-20261129-001 and TASK-INTEGRATED-IGPU-CARD-001 in memory and changes_log

### 🎨 Styling

- *(gui)* Enlarge left countdown gauge proportionally and lock 36px action pills
- *(gui)* Upgrade action pill buttons to 38px tactile 3D surface with corner_radius 11
- *(gui)* Increase dashboard action pill height to 40px

### ⚙️ Miscellaneous Tasks

- *(history)* Wire core lifecycle, GUI bridge, and gitignore for lifetime history
- *(rules)* Sync .agents/rules with consolidated 8+1 universal rules and align check-rules-health.js
- *(rules)* Remove legacy dept_index.md and departments_archive from .agents/rules
- *(structure)* Reorganize runtime data/, installer packaging, pyproject.toml, and docs
- *(cleanup)* Clean runtime pycache, sync rules parity, and compact memory
## [1.0.0] - 2026-11-26

### 🚀 Features

- *(installer)* Add Nuitka + Inno Setup 6 Windows installer and frozen runtime compatibility

### 📚 Documentation

- *(readme)* Replace mermaid diagram with ascii flowchart and add wbr word-wrap to Batch Launchers
- *(readme)* Simplify Batch Launchers table for clean 3-column fit

### ⚙️ Miscellaneous Tasks

- *(init)* Initialize Smart Shutdown repository
