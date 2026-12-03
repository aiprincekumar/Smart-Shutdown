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
