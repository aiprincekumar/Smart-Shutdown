# Git Commander Architecture & VCS Governance (Rules 15 & 16)

> **Universal Version Control & Release SSOT (Rules 15 & 16):**
> - **8-Commander Suite:** **Skill Commander** [`skill_commander.md`](skill_commander.md) (`3A`) | **Slash Commander** [`slash_commander.md`](slash_commander.md) (`3B`) | **Prompt Commander** [`prompt_commander.md`](prompt_commander.md) (`3C`) | **Code Commander** [`code_commander.md`](code_commander.md) (`3D`) | **MCP Commander** [`mcp_commander.md`](mcp_commander.md) (`MCP`) | **QA Commander** [`qa_commander.md`](qa_commander.md) (`QA`) | **Agent Commander** [`agent_commander.md`](agent_commander.md) (`Runtime`)
> - **Core & Operations:** [`foundation_core.md`](foundation_core.md) | [`special_operations_guide.md`](special_operations_guide.md) | [`architecture_recommendation.md`](architecture_recommendation.md)
> - **Navigation & Depts:** [`master_rules_navigator.md`](master_rules_navigator.md) | [`universal_rules.md`](universal_rules.md) | [`departmental_rules.md`](departmental_rules.md) | [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md)
> - **Active Working Memory:** [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md)
> - **Developer Profile:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com` / [GitHub Profile](https://github.com/aiprincekumar))

---

## 🧭 1. Executive SSOT Mandate & Canonical Rules Repository

`git_commander.md` is the **Tier-1 Single Source of Truth (SSOT)** governing **Universal Rules 15 & 16**, `github_operations_specialist`, `git_sync.ps1`, pre-push `gitleaks` safety gates, branch and commit hygiene, and `git-cliff` Conventional Commit changelog generation across the Antigravity ecosystem. Sibling rules reference this document rather than duplicating Git CLI or push heuristics inline.

### 1.1 Canonical Rules Repository (`antigravity-universal-rules`)
- **Authoritative Source Path:** `C:\Users\Atul Verma\.gemini\config\rules\`
- **Upstream Remote URL:** `https://github.com/aiprincekumar/antigravity-universal-rules.git` (`origin/main`)
- **Mandatory Two-Step Global-to-Project Sync Contract (Rules 18 & 27):**
  1. **Step 1 (Canonical Upstream First):** Author, validate, commit locally, and push universal rule modifications to `antigravity-universal-rules` (`origin/main`) under Rule 15 governance before propagating downstream.
  2. **Step 2 (Project Mirror & Parity Check):** Mirror active project-facing rules into downstream `<project>/.agents/rules/` (excluding global-only `archive/skill_archive/` blueprints), verify **100% bit-for-bit MD5 parity**, and pass `npm run rules:check` (`task rules:check` or `node scripts/check-rules-health.js --fix`).
- **GitHub MCP vs Git CLI Boundary:** Remote GitHub API ops (`github` / `github_github` MCP issues, PRs, reviews, code search) route via [`mcp_commander.md`](mcp_commander.md); local Git CLI, `gitleaks`, and Rules 15–16 remain here.

---

## 👤 2. Developer Identity & Global Git Profile (Rule 16)

Every agent, Level 4 execution subagent ([`agent_commander.md`](agent_commander.md) — `github_operations_specialist`), release script, and local CLI transaction across all workspaces **MUST** bind exclusively to the verified developer identity and Windows NTFS resilience flags recorded in [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) (Section 2):

- **Developer Full Name:** Atul Verma
- **GitHub Handle / Username:** `aiprincekumar`
- **Primary Git Email:** `aiprincekumar010100@gmail.com`
- **GitHub Profile:** [https://github.com/aiprincekumar](https://github.com/aiprincekumar)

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

- **Identity Guardrail:** Never author commits under generic placeholder names (`root`, `user`, `bot`, `example@example.com`). Verify `git config user.name` and `git config user.email` when initializing or cloning repositories.

---

## 🚀 3. Autonomous Micro-Commit Cadence & Push Decision Engine (Rule 15)

### 3.1 Rule 15 Decision Workflow

```mermaid
flowchart TD
    CHG["Verified Logical Change"] --> STAGE["Stage Scoped Files"]
    STAGE --> SEC1["Run Pre-Commit gitleaks Check"]
    SEC1 -->|0 Leaks| COMMIT["Execute Local git commit"]
    SEC1 -->|Leak Detected| BLOCK["Abort & Rotate Credentials"]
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

### 3.2 Autonomous Local Micro-Commit Cadence
- **Every Logical Increment:** Immediately after verifying a discrete logical change, execute an atomic local `git commit` without asking the user for permission.
- **Mandatory Confirmation Notice:** Emit the exact ASCII/Roman status string immediately upon commit completion:
  > `"Haan, local me commit ho chuka hai [hash/message]"`

### 3.3 Upstream Pre-Check & Autonomous Push Intelligence
1. **Upstream Existence Verification:** Always execute `git ls-remote --exit-code origin` before evaluating remote sync. If the repository is local-only, lacks an `origin` remote, or fails upstream reachability, keep all commits strictly offline local with zero push attempts.
2. **Magnitude Classification on Verified Online Repositories:**
   - **Minor / Incremental (`<= 2` changed files, localized bug fixes, config tweaks):** Keep strictly as an offline local commit unless the user explicitly instructs a push.
   - **Significant / Architectural (`>= 3` changed files, new features, rule updates, multi-file refactors, phase milestones):** Autonomously push to the verified upstream remote (`git push`) after passing the Section 4 `gitleaks` safety gate.
3. **Zero-Interruption Guarantee:** Cross-linked with [`slash_commander.md`](slash_commander.md) (Section 3.4) and Rule 7 (`auto_confirmation_manager`). NEVER pause to call `ask_question` for routine local commits or deterministic single-remote pushes; escalate via Level 2 -> Level 1 CEO (`ask_question`) **ONLY** when the target remote/branch is ambiguous or a security gate fails.

---

## 🔒 4. Pre-Push `gitleaks` Safety Gate & 3-Point Terminal Proof

### 4.1 Fail-Closed Secret Audit (`gitleaks` v8.30.1)
No commit or remote push is permitted without passing zero-leak verification (`exit 0`, **0 leaks tolerated**):

```powershell
# Scan repository commit history and staged blobs (redacted output)
gitleaks detect --redact

# Scan untracked and working-directory files prior to staging
gitleaks detect --no-git --redact
```

- **Fail-Closed Policy:** Any non-zero exit code or detected pattern (`ghp_*`, `github_pat_*`, `AKIA*`, `sk-*`, `AIzaSy*`, `BEGIN PRIVATE KEY`, database URIs with embedded passwords) immediately halts commit/push execution until the secret is removed from working files and history and rotated.
- **Cross-Cutting AppSec Boundary:** Deep regex classification, false-positive suppression (`scripts/security/secret_scanner.py`), and Rules 10 & 12 credential hygiene are governed by [`special_operations_guide.md`](special_operations_guide.md) (Section 4) and [`departmental_rules.md#dept-10-appsec-infosec`](departmental_rules.md#dept-10-appsec-infosec) (`Gate 10-B`).

### 4.2 Mandatory 3-Point Terminal Proof & Clean Tree Check
Before declaring any online push complete (Rule 15, [`qa_commander.md`](qa_commander.md) Grade A+ / `npm run rules:check`, and [`departmental_rules.md#dept-12-devops-build-release`](departmental_rules.md#dept-12-devops-build-release) `Gate 12-B`), inspect and preserve raw terminal output for all three proofs:
1. **Commit Record (`git log -1`):** Exact short/full commit SHA, Rule 16 author metadata, and Conventional Commit header.
2. **Remote Transfer (`git push`):** Explicit upstream push confirmation showing pushed ref range (`<old>..<new> main -> main`).
3. **Post-Push Tree State (`git status`):** Clean working tree confirmation (`nothing to commit, working tree clean`) or explicitly accounted sibling dirty paths.

---

## 🌿 5. Branch Hygiene, Conventional Commits, Isolation & `git-cliff`

### 5.1 Conventional Commits & Semantic Versioning (`SemVer 2.0.0`)
- **Commit Format:** `<type>(<scope>): <imperative subject>` with optional body explaining *why* and breaking-change footer.
- **Standard Types:** `feat:` (new capability), `fix:` (bug fix), `refactor:` (behavior-preserving restructure), `docs:` (documentation/rules), `chore:` (tooling/dependencies/config), `test:` (test additions/updates), `perf:`, `ci:`, `style:`, `revert:`.
- **SemVer 2.0.0 Tags:** `MAJOR.MINOR.PATCH` (`MAJOR` breaking API/contract changes, `MINOR` backward-compatible additions, `PATCH` backward-compatible fixes). Tag releases immutably (`git tag -a vX.Y.Z -m "Release vX.Y.Z"`) and derive package/release versions from the tag.

### 5.2 Branching Hygiene & Verified Git Skills
Keep feature/fix branches short-lived (`feature/<slug>`, `fix/<slug>`, `refactor/<slug>`, `chore/<slug>`, `hotfix/<slug>`, `release/<semver>`), separate refactoring commits from feature commits, and load the verified domain skills when performing specialized Git workflows:

| Workflow Need | Verified Skill Name | Canonical Skill Path (`SKILL.md`) |
| :--- | :--- | :--- |
| **Commits, SemVer & Changelogs** | `git-workflow-and-versioning` | `C:\Users\Atul Verma\.gemini\config\skills\git-workflow-and-versioning\SKILL.md` |
| **Branching, PRs & Conflicts** | `git-workflow` | `C:\Users\Atul Verma\.gemini\config\plugins\ecc-skills\skills\git-workflow\SKILL.md` |
| **Atomic Commit Authoring** | `git-commit` | `C:\Users\Atul Verma\.gemini\config\skills\git-commit\SKILL.md` |
| **Git Flow Branch Creation** | `git-flow-branch-creator` | `C:\Users\Atul Verma\.gemini\config\skills\git-flow-branch-creator\SKILL.md` |
| **Safe Current-Branch Rebase** | `rebase-current-branch` | `C:\Users\Atul Verma\.gemini\config\skills\rebase-current-branch\SKILL.md` |
| **GitHub Remotes, Issues & PRs** | `github-ops` | `C:\Users\Atul Verma\.gemini\config\plugins\ecc-skills\skills\github-ops\SKILL.md` |
| **SemVer Library Releases** | `github-release` | `C:\Users\Atul Verma\.gemini\config\skills\github-release\SKILL.md` |

### 5.3 Concurrent Dirty-Tree Isolation (`GIT_INDEX_FILE`) & Destructive Action Bans
- **Isolated Staging for Concurrent Workspaces:** When unrelated uncommitted work from parallel Level 4 subagents ([`agent_commander.md`](agent_commander.md)) exists in the same working tree, isolate task commits using a temporary index file rather than `git add -A`:
  ```powershell
  Copy-Item .git\index .git\index.task.tmp -Force
  $env:GIT_INDEX_FILE = ".git\index.task.tmp"
  git add -- <scoped_file_1> <scoped_file_2>
  git commit -m "feat(scope): isolated task commit"
  Remove-Item Env:GIT_INDEX_FILE
  Remove-Item .git\index.task.tmp -Force
  ```
- **Prohibited Destructive Operations:** NEVER execute `git push --force`, `git reset --hard`, `git clean -fd`, or `git rebase` across shared or protected branches (`main`, `master`, `develop`) without explicit user instruction. Revert faulty shared commits safely with `git revert <sha>`.

### 5.4 `git-cliff` Token-Free Changelog Integration (`v2.14.2`)
- **Automated Changelog Command:** Execute `git-cliff --output CHANGELOG.md` (`0.02s` execution, zero LLM token cost) whenever cutting milestones or releases from Conventional Commits.
- **Orthogonal Rule 6 Boundary:** `git-cliff` generates release-ready `CHANGELOG.md` files from Git commit history, while [`special_operations_guide.md`](special_operations_guide.md) (Section 2) governs the 5-tier operational audit tree (`changes_log/` via `scripts/audit/changes_log_engine.py`).

---

## ✅ 6. Verification & Compliance Checklist

- [ ] **Encoding & Size:** Single UTF-8 BOM (`0xEF, 0xBB, 0xBF`, `DoubleBOM=False`), pure LF (`CRLF=0`), `< 500` lines, `< 16 KB` optimal (`< 20,480 B` Rule 27 ceiling).
- [ ] **Syntax & Purity:** Pure English (`0` Devanagari `\u0900-\u097F`; Roman Hindi commit notice string only), balanced triple-backtick code fences, quoted Mermaid nodes `id["..."]` (`0` HTML tags), valid Markdown links.
- [ ] **Identity & Resilience (Rule 16):** Verified `Atul Verma` / `aiprincekumar` / `aiprincekumar010100@gmail.com` and Windows NTFS Git flags configured cleanly.
- [ ] **Safety & Proof (Rule 15):** Verified `git ls-remote --exit-code origin`, `gitleaks detect --redact` + `--no-git --redact` (`0` leaks), `npm run rules:check` & Grade A+ QA ([`qa_commander.md`](qa_commander.md)), and 3-point terminal proof (`git log -1`, `git push`, `git status`).
