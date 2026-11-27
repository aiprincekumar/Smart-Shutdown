# Smart Shutdown v1.0.0

First official standalone Windows release of **Smart Shutdown** — an intelligent Antigravity session monitor and automated shutdown utility with a Fluent Dark desktop cockpit and Mini HUD overlay.

---

## Installer Download

- **File:** `Setup_Smart_Shutdown_v1.0.0.exe`
- **Size:** 23.58 MB (24,722,746 bytes)
- **Platform:** Windows 10 / 11 (64-bit `x64compatible`)

---

## Highlights & Packaging Architecture

- **Console-Free Native Binary:** Compiled with **Nuitka** (`--standalone --lto=yes --windows-console-mode=disable`) into `SmartShutdown.exe` with embedded multi-size Fluent Dark icon (`assets/smart_shutdown.ico`).
- **Inno Setup 6 Installer (`lzma2/ultra64`):**
  - Installs cleanly into `Program Files\Smart Shutdown` (with per-user override support).
  - Creates **Start Menu** application and uninstaller shortcuts.
  - Optional **Desktop** shortcut and optional **Windows Startup** shortcut (`SmartShutdown.exe --mini-hud`).
- **Program Files Compatibility:** Automatically routes writable logs, lock files, and settings to `%LOCALAPPDATA%\Smart Shutdown` when running as a compiled executable.
- **Clean Uninstallation:** `unins000.exe` gracefully terminates any running `SmartShutdown.exe` instance and removes all application files and startup shortcuts with zero residue.

---

## Quick Start

1. Download and run `Setup_Smart_Shutdown_v1.0.0.exe`.
2. Follow the setup wizard and choose optional Desktop or Windows Startup (`--mini-hud`) shortcuts.
3. Launch **Smart Shutdown** from the Start Menu or Desktop.
