# Changes Commander Architecture: Git VCS & Forensic Tracking SSOT

> **Universal Git VCS, Changes Log & Forensic Audit SSOT (8-Commander Tier-1 SSOT Suite):**
> - **8-Commander Peers:** **Skill** [`skill_commander.md`](skill_commander.md) (`3A`) | **Slash** [`slash_commander.md`](slash_commander.md) (`3B`) | **Prompt** [`prompt_commander.md`](prompt_commander.md) (`3C`) | **Code** [`code_commander.md`](code_commander.md) (`3D`) | **MCP** [`mcp_commander.md`](mcp_commander.md) (`MCP`) | **QA** [`qa_commander.md`](qa_commander.md) (`QA`) | **Agent** [`agent_commander.md`](agent_commander.md) (`Runtime`)
> - **Core & Nav:** [`foundation_core.md`](foundation_core.md) | [`rules_navigator.md`](rules_navigator.md) | [`universal_rules.md`](universal_rules.md) | [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md)
> - **Lead Depts:** [`departmental_rules.md#dept-10-appsec-infosec`](departmental_rules.md#dept-10-appsec-infosec) | [`departmental_rules.md#dept-12-devops-build-release`](departmental_rules.md#dept-12-devops-build-release) | [`departmental_rules.md#dept-13-sre-continuity-ops`](departmental_rules.md#dept-13-sre-continuity-ops)
> - **Active Working Memory:** [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md)
> - **Developer Profile:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com` / [GitHub Profile](https://github.com/aiprincekumar))

---

## 🧭 1. Executive SSOT Mandate & Dual-Group Boundary

`changes_commander.md` is the **Tier-1 Single Source of Truth (SSOT)** unifying version control and project forensic audit into two cleanly separated domains: **Group A** (**Git Engine & VCS Governance** — Rules 15 & 16, pre-push `gitleaks`, Rule 12 non-git `secret_scanner.py`, `git-cliff`) and **Group B** (**Project Changes Log & Forensic Tracking** — Rule 6 5-tier `changes_log/`, Rule 8 UTF-8 BOM & timestamps, Rule 20 Feature Memory & 7-column matrix). Sibling rules link here without duplicating Git or audit heuristics inline.

```mermaid
flowchart LR
    CMD["Changes Commander SSOT"] --> GA["GROUP A: Git Engine and VCS (Rules 15 and 16)"]
    CMD --> GB["GROUP B: Changes Log and Forensics (Rules 6, 8 and 20)"]
    GA --> GAD["Identity, Micro-Commits, Push, gitleaks, secret_scanner.py, git-cliff"]
    GB --> GBD["5-Tier changes_log, CHG IDs, UTF-8 BOM and LF, 7-Col Matrix"]
```

### 1.1 Canonical Rules Repository (`antigravity-universal-rules`) & MCP Boundary
- **Authoritative Source Path:** `C:\Users\Atul Verma\.gemini\config\rules\`
- **Upstream Remote URL:** `https://github.com/aiprincekumar/antigravity-universal-rules.git` (`origin/main`)
- **Mandatory Two-Step Global-to-Project Sync Contract (Rules 18 & 27):**
  1. **Step 1 (Canonical Upstream First):** Author, validate, commit locally, and push universal rule edits to `antigravity-universal-rules` (`origin/main`) under Group A Rule 15 governance before propagating downstream.
  2. **Step 2 (Project Mirror & Parity Check):** Mirror active project-facing rules into `<project>/.agents/rules/` (excluding global-only `archive/skill_archive/` blueprints), verify **100% MD5 parity**, and pass `npm run rules:check` (`task rules:check` or `node scripts/check-rules-health.js --fix`).
- **GitHub MCP vs Git CLI Boundary:** Remote GitHub API ops (`github` / `github_github` MCP issues, PRs, reviews, code search) route via [`mcp_commander.md`](mcp_commander.md); local Git CLI, `gitleaks`, and Rules 6/8/15/16/20 remain here.

---

## 🚀 GROUP A: Git Engine & VCS Governance (Rules 15 & 16)

### A.1 Developer Identity & Global Git Profile (Rule 16)
Every agent, `github_operations_specialist` ([`agent_commander.md`](agent_commander.md)), release script, and local CLI transaction across all workspaces **MUST** bind exclusively to the verified developer identity and Windows NTFS resilience flags in [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) (Sec 2):

- **Developer Full Name:** Atul Verma | **GitHub Handle:** `aiprincekumar` | **Email:** `aiprincekumar010100@gmail.com` | **Profile:** [https://github.com/aiprincekumar](https://github.com/aiprincekumar)

```bash
# Mandatory Author Identity (Rule 16)
git config --global user.name "Atul Verma"          # Active host profile also binds user.name = "aiprincekumar"
git config --global user.email "aiprincekumar010100@gmail.com"

# Mandatory Windows NTFS & Transfer Resilience Flags
git config --global core.longpaths true             # Prevent >260-char MAX_PATH checkout/diff failures
git config --global http.postbuffer 157286400       # 150 MiB HTTP pack upload buffer
git config --global http.version HTTP/1.1           # Deterministic HTTP/1.1 transport on Windows
git config --global windows.appendatomically false  # NTFS compatibility for index/reflog writes
```

- **Identity Guardrail:** Ban placeholder names (`root`, `user`, `bot`, `example@example.com`). Verify repo-local `git config user.name` and `git config user.email` on init/clone.

### A.2 Autonomous Micro-Commit Cadence & Push Decision Engine (Rule 15)

```mermaid
flowchart TD
    CHG["Verified Logical Change"] --> STAGE["Stage Scoped Files"]
    STAGE --> SEC1["Run Pre-Commit gitleaks and secret_scanner"]
    SEC1 -->|0 Leaks| COMMIT["Execute Local git commit"]
    SEC1 -->|Leak Detected| BLOCK["Abort and Rotate Credentials"]
    COMMIT --> NOTICE["Emit: Haan, local me commit ho chuka hai"]
    NOTICE --> UPSTREAM{"git ls-remote --exit-code origin"}
    UPSTREAM -->|Exit != 0 or No Remote| LOCALONLY["Keep Offline Local Only"]
    UPSTREAM -->|Exit == 0 Online Repo| MAG{"Changed Files Count?"}
    MAG -->|"<= 2 Files (Minor / Fix)"| STAYLOCAL["Keep Offline Local Commit"]
    MAG -->|">= 3 Files (Feature / Milestone)"| SEC2["Pre-Push gitleaks --redact Gate"]
    SEC2 -->|0 Leaks| PUSH["Autonomous git push origin"]
    SEC2 -->|Leak Detected| BLOCK
    PUSH --> PROOF["Emit 3-Point Terminal Proof"]
```

- **Autonomous Local Micro-Commits:** Immediately after verifying a discrete logical change, execute an atomic local `git commit` without asking permission and emit:
  > `"Haan, local me commit ho chuka hai [hash/message]"`
- **Upstream Pre-Check & Magnitude Rules:** Always run `git ls-remote --exit-code origin` first. Keep commits strictly offline when no remote exists or upstream fails. On verified online repos: hold `<= 2` changed files (minor fixes/tweaks) offline unless directed otherwise; autonomously `git push` `>= 3` changed files (features, rule updates, multi-file refactors, milestones) after passing Sec A.3.
- **Zero-Interruption Guarantee:** Cross-linked with [`slash_commander.md`](slash_commander.md) (Sec 3.4) and Rule 7 ([`foundation_core.md`](foundation_core.md)). NEVER call `ask_question` for routine commits or deterministic single-remote pushes; escalate via Level 2 -> Level 1 CEO (`ask_question`) **ONLY** on ambiguous remote/branch targets or failed security gates.

### A.3 Pre-Push `gitleaks` Gate, Non-Git Secret Scanner & 3-Point Proof (Rules 10, 12 & 15)
- **Fail-Closed `gitleaks` (`v8.30.1`):** Zero commits or pushes without `exit 0` (**0 leaks tolerated**):
  ```powershell
  gitleaks detect --redact           # Scan commit history & staged blobs (redacted)
  gitleaks detect --no-git --redact  # Scan untracked & working-tree files prior to staging
  ```
- **Non-Git Secret Scanner (`Rules 10 & 12`):** Run `scripts/security/secret_scanner.py` (`task audit`) for regex classification and false-positive suppression on non-git/untracked assets. Any detected pattern (`ghp_*`, `github_pat_*`, `AKIA*`, `sk-*`, `AIzaSy*`, `BEGIN PRIVATE KEY`, DB URIs with embedded passwords) halts execution (`exit 1`) per [`departmental_rules.md#dept-10-appsec-infosec`](departmental_rules.md#dept-10-appsec-infosec) (`Gate 10-B`) until scrubbed and rotated.
- **Mandatory 3-Point Terminal Proof (`Gate 12-B`, [`qa_commander.md`](qa_commander.md)):** Before declaring any online push complete, capture raw terminal output for: (1) `git log -1` (SHA, Rule 16 author, Conventional Commit header), (2) `git push` (`<old>..<new> main -> main`), and (3) `git status` (`working tree clean` or accounted sibling paths).

### A.4 Branching, Conventional Commits, Isolation & `git-cliff`
- **Conventional Commits & `SemVer 2.0.0`:** Format `<type>(<scope>): <imperative subject>` (`feat`, `fix`, `refactor`, `docs`, `chore`, `test`, `perf`, `ci`, `style`, `revert`). Tag immutable releases `git tag -a vX.Y.Z -m "Release vX.Y.Z"` (`MAJOR.MINOR.PATCH`).
- **Branch Hygiene & Verified Git Skills:** Keep branches short-lived (`feature/<slug>`, `fix/<slug>`, `refactor/<slug>`, `chore/<slug>`, `hotfix/<slug>`, `release/<semver>`), separate refactors from features, and load verified skills:

| Workflow Need | Verified Skill Name | Canonical Skill Path (`SKILL.md`) |
| :--- | :--- | :--- |
| **Commits, SemVer & Changelogs** | `git-workflow-and-versioning` | `C:\Users\Atul Verma\.gemini\config\skills\git-workflow-and-versioning\SKILL.md` |
| **Branching, PRs & Conflicts** | `git-workflow` | `C:\Users\Atul Verma\.gemini\config\plugins\ecc-skills\skills\git-workflow\SKILL.md` |
| **Atomic Commit Authoring** | `git-commit` | `C:\Users\Atul Verma\.gemini\config\skills\git-commit\SKILL.md` |
| **Git Flow Branch Creation** | `git-flow-branch-creator` | `C:\Users\Atul Verma\.gemini\config\skills\git-flow-branch-creator\SKILL.md` |
| **Safe Current-Branch Rebase** | `rebase-current-branch` | `C:\Users\Atul Verma\.gemini\config\skills\rebase-current-branch\SKILL.md` |
| **GitHub Remotes, Issues & PRs** | `github-ops` | `C:\Users\Atul Verma\.gemini\config\plugins\ecc-skills\skills\github-ops\SKILL.md` |
| **SemVer Library Releases** | `github-release` | `C:\Users\Atul Verma\.gemini\config\skills\github-release\SKILL.md` |

- **Concurrent Dirty-Tree Isolation (`GIT_INDEX_FILE`) & Destructive Bans:** Isolate parallel Level 4 commits ([`agent_commander.md`](agent_commander.md)) with a temporary index instead of `git add -A`:
  ```powershell
  Copy-Item .git\index .git\index.task.tmp -Force
  $env:GIT_INDEX_FILE = ".git\index.task.tmp"
  git add -- <scoped_file_1> <scoped_file_2>
  git commit -m "feat(scope): isolated task commit"
  Remove-Item Env:GIT_INDEX_FILE
  Remove-Item .git\index.task.tmp -Force
  ```
  NEVER run `git push --force`, `git reset --hard`, `git clean -fd`, or `git rebase` on shared/protected branches (`main`, `master`, `develop`); revert safely via `git revert <sha>`.
- **`git-cliff` Token-Free Changelogs (`v2.14.2`):** Run `git-cliff --output CHANGELOG.md` (`0.02s`, `0` LLM tokens) on releases — strictly complementary to Group B Rule 6 `changes_log/`.

---

## 📜 GROUP B: Project Changes Log & Forensic Tracking (Rules 6, 8 & 20)

### B.1 Rule 6 5-Tier `changes_log/` Architecture & Deterministic Runner
Every completed task or code mutation records an operational audit trail across 5 standardized tiers under `changes_log/`:
1. **`summary/changes_summary.md`:** Executive overview, counters, and active milestone rollup.
2. **`master/master_changes_log.md`:** Chronological master audit ledger across all project tasks.
3. **`daily/YYYY-MM-DD/`:** Daily consolidated change snapshots.
4. **`entries/YYYY-MM-DD/change_<ID>_<Timestamp>.md`:** Granular per-change forensic records.
5. **`recent_10/`:** Rolling window of the latest `10` entries with strict FIFO pruning on the 11th entry.

- **Automation Runner & Skills:** Execute `scripts/audit/changes_log_engine.py` (`Gate 12-C` in [`departmental_rules.md#dept-12-devops-build-release`](departmental_rules.md#dept-12-devops-build-release)), paired with `documentation-and-adrs`, `living-docs-governance`, and `memory-sync-sentinel` ([`foundation_core.md`](foundation_core.md) Rule 23).

### B.2 Standardized Change IDs & Forensic Entry Schema
- **Canonical Change ID:** `CHG-YYYYMMDD-XXX` (zero-padded 3-digit daily sequence, e.g., `CHG-20261129-002`).
- **Mandatory Forensic Schema Fields:** Every `entries/` record MUST capture: `Change ID`, `Timestamp` (`YYYY-MM-DD HH:mm:ss [TZ]`), `Task ID` & `Auth Token` (`AUTH-MGR-*`), `Git Commit SHA` & `Files Modified`, `Root Cause / Scope Summary`, and `Verification & QA Proof` (test counts, `exit 0`, `gitleaks` `0` leaks).

### B.3 Rule 8 UTF-8 with BOM, Timestamp Standard & Windows Resilience
- **Canonical Timestamps:** Filename timestamps use filesystem-safe `YYYY-MM-DD_HH-mm-ss` (e.g., `change_CHG-20261129-002_2026-11-29_14-30-00.md`); document metadata uses `YYYY-MM-DD HH:mm:ss [TZ]` (e.g., `2026-11-29 14:30:00 IST`).
- **UTF-8 with BOM & LF Invariant:** Save all universal rule docs, audit logs, and Windows scripts (`.bat` with `chcp 65001 >nul`, `.ps1`) with **exact single UTF-8 BOM** (`0xEF, 0xBB, 0xBF`, `DoubleBOM=False`) and **pure LF** (`CRLF=0`) on `.md` rules so Windows PowerShell 5.1, `cmd.exe`, and native APIs avoid Windows-1252 mojibake.
- **Self-Healing & Edit Safety:** Repair missing BOMs/mirrors via `node scripts/check-rules-health.js --fix` (`npm run rules:check` / `task rules:check` per [`qa_commander.md`](qa_commander.md)); obey Rule 10 minimal-invasive edits ([`foundation_core.md`](foundation_core.md)).

### B.4 Rule 20 Feature Memory & 7-Column Diagnostic Impact Matrix
Log architectural fixes, root causes, and verification gates in append-only `project_feature_memory.md` at project roots and sync milestones to [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) Sec 0 using the exact 7-column Diagnostic Impact Matrix:

| S.No | File Path | Root Cause | Proposed Fix | Post-Fix Impact | Phase # | Test Gate |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **01** | `path/to/file` | Root cause description | Fix implementation details | Ecosystem impact | Phase # | `npm test` (`exit 0`) |

---

## ✅ Verification & Compliance Checklist

- [ ] **Encoding & Size (Rule 8 & 27):** Single UTF-8 BOM (`0xEF, 0xBB, 0xBF`, `DoubleBOM=False`), pure LF (`CRLF=0`), `< 500` lines, `< 20,480 B` Rule 27 ceiling (`<= 18,500 B` target).
- [ ] **Syntax & Purity:** Pure English (`0` Devanagari `\u0900-\u097F`; Roman Hindi commit string only), balanced fences, quoted Mermaid `id["..."]` (`0` HTML tags), valid links.
- [ ] **Group A (Rules 12, 15 & 16):** Verified `Atul Verma` / `aiprincekumar` / `aiprincekumar010100@gmail.com` + NTFS flags, `git ls-remote`, `gitleaks` (`0` leaks) + `secret_scanner.py`, `GIT_INDEX_FILE` isolation when dirty, `git-cliff`, and 3-point terminal proof (`git log -1`, `git push`, `git status`).
- [ ] **Group B (Rules 6, 8 & 20):** Verified 5-tier `changes_log/` (`recent_10/` FIFO), `CHG-YYYYMMDD-XXX` schema, `changes_log_engine.py`, `YYYY-MM-DD_HH-mm-ss` / `YYYY-MM-DD HH:mm:ss [TZ]` timestamps, `project_feature_memory.md` + 7-column matrix, and [`qa_commander.md`](qa_commander.md) `npm run rules:check`.
