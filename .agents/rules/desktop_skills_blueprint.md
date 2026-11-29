# Desktop Application Skills Blueprint (Idea-to-Production)

> **Desktop Domain Skill Directory & Gap Routing Blueprint:**
> - **Parent SSOT:** [`skill_commander.md`](skill_commander.md) | **Sibling Blueprint:** [`saas_skills_blueprint.md`](saas_skills_blueprint.md)
> - **8-Commander Peers:** [`slash_commander.md`](slash_commander.md) | [`prompt_commander.md`](prompt_commander.md) | [`code_commander.md`](code_commander.md) | [`git_commander.md`](git_commander.md) | [`mcp_commander.md`](mcp_commander.md) | [`qa_commander.md`](qa_commander.md) | [`agent_commander.md`](agent_commander.md)
> - **Routing & Depts:** [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) | [`departmental_rules.md`](departmental_rules.md)
> - **Architecture & Core:** [`architecture_recommendation.md`](architecture_recommendation.md) | [`foundation_core.md`](foundation_core.md)
> - **Navigation & Index:** [`master_rules_navigator.md`](master_rules_navigator.md) | [`universal_rules.md`](universal_rules.md)
> - **Memory & Dev:** [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) | Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com` / [GitHub Profile](https://github.com/aiprincekumar))

---

## 🧭 1. Executive Scope & Stack Decision Flowchart

This blueprint is the canonical **Idea-to-Production Desktop Application Skill Directory** for **Level 3A Skill Manager** and **Level 4 Execution Subagents** under [`skill_commander.md`](skill_commander.md). It spans **Windows, macOS, and cross-platform desktop stacks**: **WPF**, **WinUI 3**, **Tauri**, **Electron**, **C#/.NET**, **Python (PySide6/PyQt6/Tkinter)**, **Flutter Desktop**, **C++/Win32/Qt**, and **Swift/macOS** (plus Kotlin Multiplatform Desktop).

**Non-Negotiable Routing Mandates:**
1. **Mandatory SDK Grounding:** **`context7-mcp`** MUST be bound in every coding, UI, IPC, packaging, testing, and security phase for live desktop SDK, Win32, Cocoa, WebView2, Qt, and Tauri/Electron API verification instead of stale memory.
2. **Zero-Hallucination Skill Discipline:** Only verified installed skill names listed below may be allocated directly by Level 3A. Every unstocked capability is tagged **`[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]`** and MUST be resolved exclusively through **`skill-scout`** and **`find-skills`** (`npx skills find <query>`) per [`skill_commander.md`](skill_commander.md) before implementation starts.
3. **Rule 28 & Dept Alignment:** All desktop code adheres to [`departmental_rules.md`](departmental_rules.md) (Dept 01–14) and Rule 28 modularity thresholds via [`code_commander.md`](code_commander.md) (`< 500 L` target, `> 700 L` hard split, functions `<= 50 L`).

```mermaid
flowchart TD
  Start["Desktop App Brief"] --> Ctx["Mandatory: bind context7-mcp"]
  Ctx --> Target{"Target OS & Stack?"}
  Target -->|Windows Native| Win["WPF / WinUI 3 / C# .NET / C++ Win32-Qt"]
  Target -->|macOS Native| Mac["SwiftUI / AppKit / Swift Actor Persistence"]
  Target -->|Python Desktop| Py["PySide6 / PyQt6 / Tkinter + Nuitka"]
  Target -->|Cross-Platform| Cross["Tauri / Electron / Flutter Desktop"]
  Win & Mac & Py & Cross --> Gate{"Skill in Installed Registry?"}
  Gate -->|Yes| Alloc["Allocate Verified Skill via Level 3A"]
  Gate -->|No - Gap Tag| Scout["Route via skill-scout + find-skills"]
  Scout --> Alloc
  Alloc --> E2E{"UI Automation Surface?"}
  E2E -->|WPF / WinForms / WinUI 3 / Qt / Win32| Pywin["windows-desktop-e2e (pywinauto UIA)"]
  E2E -->|Electron / WebView HTML| WebE2E["agent-browser + e2e-testing (Playwright)"]
  E2E -->|Flutter / Swift / Tauri| NativeQA["flutter-add-integration-test / Gap Driver"]
```

---

## 🛠️ 2. Complete 8-Phase Desktop Skill Directory

### Phase 1: Product Definition & Desktop Architecture
- **Scope:** Problem framing, tray/daemon vs windowed lifecycle, single-instance vs multi-window UX, offline-first data contracts, localization strategy, and MADR decision records before writing UI or OS hooks.
- **Verified Installed Skills:**
  - `interview-me`, `idea-refine`, `spec-driven-development`, `constraint-driven-development`, `planning-and-task-breakdown`, `product-lens`, `product-capability`, `blueprint`, `search-first`, `architecture-decision-records`, `documentation-and-adrs`, `i18n-sync`, **`context7-mcp`**.
- **Gaps `[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]`:**
  - Desktop stack trade-off analysis (binary footprint, RAM budget, WebView2 vs native) and background tray-daemon PRD patterns:
    - `npx skills find tauri`
    - `npx skills find electron`
    - `npx skills find desktop app`

### Phase 2: Native UI & OS Shell Integration
- **Scope:** Window chrome, DPI-aware layouts, dark/light theme tokens, system tray icons, global hotkeys, native menus, OS toast notifications, and multi-monitor positioning across Windows, macOS, and cross-platform shells.
- **Verified Installed Skills (by Stack):**
  - **C# / .NET:** `dotnet-patterns`
  - **Python:** `python-patterns`
  - **Flutter Desktop:** `dart-flutter-patterns`, `flutter-dart-code-review`, `flutter-apply-architecture-best-practices`, `flutter-build-responsive-layout`, `flutter-fix-layout-issues`, `flutter-setup-declarative-routing`, `flutter-setup-localization`
  - **Swift / macOS:** `swiftui-patterns`, `liquid-glass-design`, `ios-icon-gen`
  - **Kotlin Multiplatform (KMP):** `compose-multiplatform-patterns`, `kotlin-patterns`
  - **Tauri / Electron WebView:** `react-patterns`, `vite-patterns`, `frontend-patterns`, `shadcn-ui`, `vue-patterns`, `make-interfaces-feel-better`, `design-system`, `design-md`
  - **All Stacks (Mandatory):** **`context7-mcp`**
- **Gaps `[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]`:**
  - WPF / WinUI 3 / XAML MVVM data-binding & Mica/Acrylic materials (`npx skills find wpf`, `npx skills find winui`)
  - Tauri v2 windowing, tray, and shell plugins (`npx skills find tauri`)
  - Electron BrowserWindow, Tray, and native Menu APIs (`npx skills find electron`)
  - Python PySide6 / PyQt6 / Tkinter widgets & QSS styling (`npx skills find pyside6`, `npx skills find pyqt`)
  - macOS AppKit NSStatusItem & Windows Shell tray/hotkeys/toast APIs (`npx skills find macos app`, `npx skills find windows desktop`)

### Phase 3: Local Database & Offline Storage
- **Scope:** Local embedded persistence, zero-corruption atomic settings/state storage, schema migrations, full-text search, encrypted local vaults, and optional server sync reconciliation.
- **Verified Installed Skills:**
  - `swift-actor-persistence`, `flutter-implement-json-serialization`, `dart-use-path-package`, `database-migrations`, `postgres-patterns`, `mysql-patterns`, `dotnet-patterns`, `rust-patterns`, `python-patterns`, **`context7-mcp`**.
- **Gaps `[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]`:**
  - SQLite WAL mode, FTS5 full-text search, and SQLCipher encryption (`npx skills find sqlite`)
  - Local-first CRDTs and offline-to-cloud sync engines (`npx skills find local-first`)
  - SwiftData / CoreData desktop persistence (`npx skills find swiftdata`)

### Phase 4: System APIs, Native Bridges & IPC
- **Scope:** Safe UI-to-core IPC boundaries, FFI bindings to C/C++/Rust native libraries, OS hardware/sensor polling, WMI/COM automation, and macOS XPC services without blocking the main thread.
- **Verified Installed Skills:**
  - `rust-patterns`, `cpp-coding-standards`, `dotnet-patterns`, `python-patterns`, `swift-concurrency-6-2`, `dart-setup-ffi-assets`, `dart-use-ffigen`, `api-and-interface-design`, `error-handling`, **`context7-mcp`**.
- **Gaps `[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]`:**
  - Tauri `invoke` commands, typed channels, and sidecar binaries (`npx skills find tauri ipc`)
  - Electron `contextBridge`, `ipcMain`, and `ipcRenderer` preload contracts (`npx skills find electron ipc`)
  - Win32 P/Invoke, Python `ctypes`, WMI/COM, and macOS XPC (`npx skills find win32`, `npx skills find pinvoke`)

### Phase 5: Installers, Packaging & Auto-Updates
- **Scope:** Lean commercial compilation, DLL/asset slimming, unattended install/uninstall hygiene, code signing, notarization, GitHub Releases, and differential auto-update channels.
- **Verified Installed Skills:**
  - `generating-python-installer` (commercial Windows Python builds via **Nuitka `--standalone` folder mode + dist slimming + Inno Setup LZMA2**; enforces `--windows-console-mode=disable`, `--lto=yes`, VC++ redistributable bundling, and avoids UPX compression due to AV false positives), `ci-cd-and-automation`, `github-release`, `github-actions-hardening`, `shipping-and-launch`, `docker-patterns`, **`context7-mcp`**.
- **Gaps `[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]`:**
  - Inno Setup `.iss`, WiX Toolset, MSI/MSIX, and NSIS Windows installers (`npx skills find inno setup`, `npx skills find msix`, `npx skills find wix`)
  - Electron Builder / Electron Forge / `electron-updater` (`npx skills find electron-builder`)
  - Tauri Bundler & `tauri-plugin-updater` (`npx skills find tauri updater`)
  - macOS `.dmg` / `.pkg` notarization & Sparkle framework (`npx skills find macos notarization`)
  - Windows Authenticode / EV certificate signing in CI (`npx skills find code signing`)

### Phase 6: Hardware, Memory & Performance Optimization
- **Scope:** Cold-start latency, idle RAM/CPU footprint for background daemons, WebView heap leak elimination, GPU/NPU local inference, and deterministic micro-benchmarks.
- **Verified Installed Skills:**
  - `performance-optimization`, `latency-critical-systems`, `memory-leak-debugging` (3-snapshot heap diagnostics for Electron/Tauri WebView layers), `benchmark`, `benchmark-methodology`, `benchmark-optimization-loop`, `rust-patterns`, `cpp-coding-standards`, `swift-concurrency-6-2`, `foundation-models-on-device`, **`context7-mcp`**.
- **Gaps `[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]`:**
  - Native desktop profilers: Windows ETW / PerfView, Xcode Instruments, and Rust `cargo-flamegraph` (`npx skills find desktop performance`, `npx skills find rust profiling`)

### Phase 7: Desktop E2E, UIA & Unit Testing ([`qa_commander.md`](qa_commander.md))
- **Scope:** Red-Green-Refactor unit/integration suites, UI Automation (UIA) Page Object Models, WebView/Electron browser-layer E2E, and independent Level 4 QA signoff (Pillar D, 8-Battery QA per [`qa_commander.md`](qa_commander.md)).
- **Verified Installed Skills:**
  - **`windows-desktop-e2e`** (pywinauto + Windows UI Automation for **WPF, WinForms, WinUI 3, Qt 5/6, and Win32/MFC**; **explicitly NOT for Electron, CEF, or WebView2**, which require HTML/browser-layer automation)
  - **`agent-browser`** (Electron desktop automation via Chromium/DevTools layer)
  - **`e2e-testing`** (Playwright Page Object Model for WebView HTML layers)
  - `flutter-add-integration-test`, `flutter-add-widget-test`, `csharp-testing`, `python-testing`, `rust-testing`, `cpp-testing`, `swift-protocol-di-testing`, `test-driven-development`, `verification-loop`, **`context7-mcp`**.
- **Gaps `[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]`:**
  - `tauri-driver` WebDriver automation (`npx skills find tauri testing`)
  - Playwright `_electron` and WebView2 CDP attachment (`npx skills find playwright electron`)
  - macOS XCUITest desktop suites (`npx skills find xcuitest macos`)
  - C# FlaUI UIA3 native testing (`npx skills find flaui`)

### Phase 8: Desktop Security, Hardening & Sandboxing
- **Scope:** Preload isolation, capability ACLs, OS credential vaults, secret/dependency scanning, and supply-chain hardening for signed desktop binaries.
- **Verified Installed Skills:**
  - `security-review`, `security-and-hardening`, `secret-scanning`, `dependency-scanning`, `security-scan`, `dependabot`, `github-actions-hardening`, **`context7-mcp`**.
- **Gaps `[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]`:**
  - Electron hardening (`contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`, ASAR integrity) (`npx skills find electron security`)
  - Tauri v2 Capabilities & scoped ACL permissions (`npx skills find tauri security`)
  - macOS App Sandbox, Hardened Runtime, & Keychain (`npx skills find macos sandbox`)
  - Windows DPAPI credential encryption & AppContainer (`npx skills find windows dpapi`)

---

## 🛡️ 3. Windows & Native Runtime Guardrails

All Windows and native desktop implementations MUST enforce these production reliability invariants:
1. **Non-Blocking UI Threads:** Offload WMI, LibreHardwareMonitor, `nvidia-smi`, and `psutil` probes to background workers with TTL sensor caches; spawn child processes with `CREATE_NO_WINDOW` (`0x08000000`) to prevent console flashes.
2. **Atomic JSON & State Persistence:** Write configs and state via `temp file -> flush() -> os.fsync() -> .bak rotation -> os.replace()`, with automatic `.bak` self-healing on startup if primary JSON is truncated during forced OS shutdowns.
3. **Single-Instance PID Lock & Rule 26 Hygiene:** Acquire an explicit PID lock file (e.g., `data/<app>.lock`) with stale-PID verification before task termination; clean up orphaned child processes, test ports, and temp handles post-run per [`agent_commander.md`](agent_commander.md).
4. **Runtime vs Build Directory Separation:** Isolate mutable runtime state inside `data/` (DB, settings JSON, lock) and `logs/` in source mode (or `%LOCALAPPDATA%\<AppName>` when compiled), keeping `installer/` and `dist/` artifacts strictly separate from source root.
5. **UTF-8 BOM & Windows Launcher Encoding:** Save all `.bat`, `.ps1`, and governance files with single UTF-8 BOM (`0xEF, 0xBB, 0xBF`, `DoubleBOM=False`), and start Windows `.bat` launchers with `@echo off` + `chcp 65001 >nul` for clean Unicode output.

---

## ⚡ 4. Rule 25 Model-Tier Packs & Verification Checklist ([`agent_commander.md`](agent_commander.md))

### Rule 25 Pre-Bundled Desktop Skill Packs
| Model Tier | Desktop Role Scope | Default Allocated Skill Pack |
| :--- | :--- | :--- |
| **`flash_lite`** | Release notes, packaging configs, docs, static hygiene checks ([`git_commander.md`](git_commander.md)) | `documentation-and-adrs`, `github-release`, `ci-cd-and-automation`, `secret-scanning`, `code-simplification` |
| **`flash`** | Native/WebView UI components, IPC wiring, unit & UIA/E2E test authoring | `using-agent-skills`, `context7-mcp`, `dotnet-patterns` / `python-patterns` / `react-patterns`, `windows-desktop-e2e`, `e2e-testing`, `generating-python-installer` |
| **`pro`** | Multi-OS architecture, FFI/IPC security boundaries, heap/latency profiling, QA gate | `architecture-decision-records`, `context7-mcp`, `rust-patterns`, `cpp-coding-standards`, `swift-concurrency-6-2`, `memory-leak-debugging`, `security-review`, `verification-loop` |

### Desktop Release Verification Checklist
- [ ] **SDK & Gap Audit:** `context7-mcp` consulted for target desktop APIs; all `[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]` gaps resolved via `skill-scout` / `find-skills`.
- [ ] **Runtime Hygiene:** Non-blocking UI thread (`CREATE_NO_WINDOW` + TTL cache), atomic `fsync`+`.bak`+`os.replace` persistence, PID lock active, `data/`/`logs/` isolated from `installer/`.
- [ ] **Installer & Encoding:** Nuitka `--standalone` + `--windows-console-mode=disable` + Inno Setup (no UPX) or signed native bundle; `.bat`/`.ps1` saved as single UTF-8 BOM + `chcp 65001`.
- [ ] **Independent QA (Pillar D):** Unit + UIA (`windows-desktop-e2e`) / WebView (`agent-browser`, `e2e-testing`) suites pass with exit code `0` (8-Battery QA via [`qa_commander.md`](qa_commander.md)), `gitleaks` reports `0` leaks ([`git_commander.md`](git_commander.md)), Rule 26 processes/ports cleared ([`agent_commander.md`](agent_commander.md)), and `npm run rules:check` passes cleanly.
