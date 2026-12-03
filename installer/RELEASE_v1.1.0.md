# Smart Shutdown v1.1.0

Standalone Windows release of **Smart Shutdown** — an intelligent Antigravity AI session monitor, hardware/thermal/audio inhibitor engine, and Fluent Dark desktop cockpit with a floating Mini HUD overlay.

---

## Installer Download

- **File:** `Setup_Smart_Shutdown_v1.1.0.exe`
- **Size:** 24.71 MB (25,914,513 bytes)
- **SHA-256:** `7CC63651E8A32BC98029BD58BA137D85054CC6DF37D681225E918061C87D4923`
- **Platform:** Windows 10 / 11 (64-bit `x64compatible`)

---

## What's New Since v1.0.0

- **Dynamic Dashboard Action Button & `Interface` Settings Sub-Tab:** Configurable 7-action `(0, 2)` Dashboard slot (`toggle_monitor`, `keep_awake`, `lock_screen`, `sleep`, `hibernate`, `shutdown_now`, `demo_30s`) with live Save synchronization and isolated Tray DPMS toggle.
- **Fluent Dark `ModernSlider` & Default Value Markers:** Redesigned all 17 sliders across `SettingsView`, `SettingsDeck`, and `SettingsWindow` with rounded troughs, cyan active fills, `-`/`+` nudge buttons, focus-gated mouse wheel, and click-to-reset default markers.
- **Live Monitoring Sub-Tab & Hardware/Thermal Probes:** Added `📡 Monitoring` sub-tab (`14` Required/Optional monitors with zero-call gating), universal integrated GPU (`iGPU & Temp`) DXGI/D3DKMT/PDH probe, PyLibreHardwareMonitor `SubHardware` + native Win32 NVMe/Battery/Board thermal readers, and decoupled PDH fallback.
- **Multi-Table SQLite `v2` History Engine:** Partitioned `history_events` into 5 normalized tables (`power_events`, `blocker_events`, `session_events`, `snooze_events`, `dry_run_events`) behind a unified SQLite `VIEW`, with lossless log import and full event wiring.
- **Native Win32 Tray & Window Close Routing:** Added pure-`ctypes` `Win32TrayIcon` fallback alongside `pystray` and clean window-close routing (`minimize_to_tray=False` exits cleanly without spawning Mini HUD).
- **Dashboard & Telemetry Expansion:** Expanded live system health cards, 11 `CanvasSparkline` waveforms (including dual thermal traces/pills) inside `SlimScrollableFrame`, and `Demo (10s)` fast test mode.
- **Packaging Hardening:** Updated `build_optimized.bat` to resolve `.venv\Scripts\python.exe`, bundle `assets/smart_shutdown.ico`, and retain `PyLibreHardwareMonitorLib` hardware DLLs inside `SmartShutdown.exe`.

---

## Quick Start

1. Download and run `Setup_Smart_Shutdown_v1.1.0.exe`.
2. Follow the setup wizard and choose optional Desktop or Windows Startup (`--mini-hud`) shortcuts.
3. Launch **Smart Shutdown** from the Start Menu or Desktop.
