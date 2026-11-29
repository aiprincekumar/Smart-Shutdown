# Special Operations & SRE Engineering Guide

> **Universal Special Operations Reference:**
> - **Master Navigator:** [`master_rules_navigator.md`](master_rules_navigator.md)
> - **Foundation Core:** [`foundation_core.md`](foundation_core.md)
> - **Dynamic Routing Matrix:** [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md)
> - **Departmental Rules:** [`departmental_rules.md`](departmental_rules.md)
> - **8-Commander Suite:** [`skill_commander.md`](skill_commander.md) | [`slash_commander.md`](slash_commander.md) | [`prompt_commander.md`](prompt_commander.md) | [`code_commander.md`](code_commander.md) | [`git_commander.md`](git_commander.md) | [`mcp_commander.md`](mcp_commander.md) | [`qa_commander.md`](qa_commander.md) | [`agent_commander.md`](agent_commander.md)
> - **Active Working Memory:** [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md)
> - **Developer Profile:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com` / [GitHub Profile](https://github.com/aiprincekumar))

---

## 💾 1. Antigravity Backup & SRE Standard (Rule 5)

Antigravity operates a dedicated backup infrastructure to guarantee 100% preservation of all configurations, skills, rules, and manifests:

- **Master Container Path:** [`C:\Users\Atul Verma\Desktop\Antigravity Backup\`](file:///C:/Users/Atul%20Verma/Desktop/Antigravity%20Backup/)
- **Dual Sub-Folder Architecture:**
  1. **Manual Backup (`Manual_Backup/`):** Permanent indefinite protection. Created before major architectural mutations or refactoring operations. Standalone runners: `backup_manual.bat` and `backup_manual.ps1`.
  2. **Daily Backup (`Daily_Backup/`):** Automated routine snapshots with strict 10-day FIFO retention. On creation of the 11th daily snapshot, the oldest archive is automatically purged. Standalone runners: `backup_daily.bat` and `backup_daily.ps1`.
- **Automated Runner:** `scripts/backup/backup_manager.ps1` handles snapshot packaging, timestamping, and FIFO pruning.
- **1-Click Rule In Hindi Engine:** Standalone zero-token translation runner (`Run_Rule_In_Hindi.bat`) with incremental MD5 caching and 3-snapshot FIFO archiving in `Rule In Hindi/`.

---

## 📜 2. Project Changes Log Management & Token-Free Changelogs (Rule 6)

Every engineering change across the ecosystem is recorded in a standardized 5-tier audit architecture:

1. **`summary/changes_summary.md`:** Executive changelog overview with quick statistics.
2. **`master/master_changes_log.md`:** Comprehensive chronological master record.
3. **`daily/YYYY-MM-DD/`:** Daily consolidated activity snapshots.
4. **`entries/YYYY-MM-DD/change_<ID>_<Timestamp>.md`:** Granular forensic change entries.
5. **`recent_10/`:** Rolling 10 most recent change records for fast agent inspection.

- **Token-Free Changelog Pairing (`git-cliff`):** Conventional Commit changelog generation (`git-cliff`) is governed by [`git_commander.md`](git_commander.md) (Section 5.4) alongside Rule 6 operational audit trails.
- **Changes Log Engine:** Governed by `scripts/audit/changes_log_engine.py` for automated change recording, diff capture, and audit validation.

---

## 🔤 3. UTF-8 with BOM Standard & Windows Toolchain Resilience (Rule 5 & 8)

- **Byte Order Mark Requirement:** All rule documents, backup manifests, and system configurations must be encoded as UTF-8 with BOM (`0xEF, 0xBB, 0xBF`).
- **Rationale:** Windows PowerShell 5.1, cmd.exe, and native Windows APIs misinterpret UTF-8 files lacking BOM as Windows-1252 / ANSI, causing character corruption and mojibake.
- **Deterministic Application:** Automated self-healing via `node scripts/check-rules-health.js --fix` prepends missing BOM bytes automatically.

---

## 🔒 4. Secret Scanning & Credential Governance (Rules 10 & 12)

- **Git Pre-Commit & Pre-Push Gate:** Repository commit/push `gitleaks` enforcement (`0` leaks tolerated) is governed by Tier-1 SSOT [`git_commander.md`](git_commander.md) (Section 4).
- **Target Patterns:** GitHub tokens (`ghp_*`, `github_pat_*`), AWS access keys (`AKIA*`), private keys (`BEGIN PRIVATE KEY`), and provider API keys (`sk-*`, `AIzaSy*`).
- **Standalone Detector:** `scripts/security/secret_scanner.py` provides regex classification, non-Git SAST hygiene, and false-positive suppression across workspaces.

---

## 🧠 5. Feature Memory & Diagnostic Tracking (Rule 20)

Document defects, bugs, and architectural modifications using the standardized 7-column Diagnostic Matrix:

| S.No | File Path | Root Cause | Proposed Fix | Post-Fix Impact | Phase # | Test Gate |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **01** | `path/to/file` | Root cause description | Fix implementation details | Impact on ecosystem | Phase # | `npm test` exit code 0 |

Maintain active diagnostic records inside `project_feature_memory.md` and synchronize critical milestones into [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md).

---

## 🔄 6. Stage-by-Stage Memory Synchronization Protocol (Rule 23)

- **Live Dynamic State Ledger:** Persisted in `.agents/state/decision_gate_state.json`.
- **Synchronization Timing:** Section `0. Live Agent State & Stateful Handoff Ledger` in [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) must be updated in real time before and after every subagent dispatch or milestone transition.
- **Memory Sentinel:** `memory_sync_sentinel` audits cross-workspace state preservation.

---

## 🛠️ 7. Standalone Deterministic Automation Runners Manifest

- **Changes Log Automation:** `scripts/audit/changes_log_engine.py` (Rule 6 & Dept 12)
- **Antigravity Backup Automation:** `scripts/backup/backup_manager.ps1` (Rule 5 & Dept 13)
- **Pre-Commit Secret Scanner:** `scripts/security/secret_scanner.py` (Rule 10, 12, 15 [`git_commander.md`](git_commander.md) & Dept 10)
- **Rules Health Sentinel:** `scripts/check-rules-health.js` (Rule 27 & [`qa_commander.md`](qa_commander.md) Battery 7)
- **Decision Gate Validator:** `scripts/test_decision_gate.mjs` (Rule 1 & Architecture)

---

## 🔄 8. SRE Operational Runbook: Port Hygiene & Lockfile Cleanup (Rule 26)

OS-level host port defense and lockfile cleanup executed alongside runtime recovery:

- **Runtime Recovery SSOT:** Sub Manager (`sub_manager_monitor`) process states (`waiting`/`working`/`stopped`/`killed`), `manage_task` (`list`) diagnostics, zero-scan `memory.md` Sec 0 / `decision_gate_state.json` reconstruction, and the **5-Step Server Restart Resumption Protocol** are governed exclusively by [`agent_commander.md`](agent_commander.md) (Section 4).
- **OS Port Conflict Defense (`EADDRINUSE`):** Before re-binding any dev server or local service (e.g., Vite on port `5173`), verify whether target ports/sockets are occupied by orphaned host PIDs and gracefully terminate stale listeners to prevent `EADDRINUSE` failures.
- **Orphaned `.pid` & Lockfile Clearance:** Audit and remove dead `.pid` or `.lock` files left in `.agents/state/` or project runtime/temp directories only after confirming the recorded PID is no longer active.
