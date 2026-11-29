# QA Commander Architecture & Independent Verification Governance (Rule 13 & Pillar D)

> **Universal QA, Testing & Verification SSOT (8-Commander Tier-1 SSOT Suite):**
> - **8-Commander Peers:** **Skill** [`skill_commander.md`](skill_commander.md) (`3A`) | **Slash** [`slash_commander.md`](slash_commander.md) (`3B`) | **Prompt** [`prompt_commander.md`](prompt_commander.md) (`3C`) | **Code** [`code_commander.md`](code_commander.md) (`3D`) | **Git** [`git_commander.md`](git_commander.md) (`VCS`) | **MCP** [`mcp_commander.md`](mcp_commander.md) (`MCP`) | **Agent** [`agent_commander.md`](agent_commander.md) (`Runtime`)
> - **Core & Nav:** [`foundation_core.md`](foundation_core.md) | [`architecture_recommendation.md`](architecture_recommendation.md) | [`master_rules_navigator.md`](master_rules_navigator.md) | [`universal_rules.md`](universal_rules.md) | [`special_operations_guide.md`](special_operations_guide.md)
> - **Lead Depts & Skill Directory:** [`departmental_rules.md`](departmental_rules.md) ([Dept 08](departmental_rules.md#dept-08-quality-assurance-testing) | [Dept 09](departmental_rules.md#dept-09-performance-web-vitals) | [Dept 10](departmental_rules.md#dept-10-appsec-infosec) | [Dept 12](departmental_rules.md#dept-12-devops-build-release)) | [`qa_testing_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/qa_testing_blueprint.md)
> - **Active Working Memory:** [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md)
> - **Developer Profile:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com` / [GitHub Profile](https://github.com/aiprincekumar))

---

## 🧪 1. Executive SSOT Mandate, Rule 13 & Anti-Skip Pillar D

`qa_commander.md` is the **Tier-1 Single Source of Truth (SSOT)** governing **Universal Rule 13**, **Anti-Skip Pillar D (Mandatory Independent QA Verification Gate / Zero-Unverified-Completion)**, TDD & Anti-Relaxation rules, the **8-Battery Independent QA Compliance Framework**, Exit Code `0` raw terminal proof, and `npm run rules:check` enforcement across the **8-Commander Tier-1 SSOT Suite**. Sibling rules link here rather than repeating QA workflows inline.

```mermaid
flowchart TD
    L4A["Level 4 Authoring Subagent"] -->|Impl and Local TDD| MGR["Level 2 Tactical Manager (Zero Code)"]
    MGR -->|Dispatch Independent QA + AUTH-MGR-*| L4QA["Independent Level 4 QA (qa_verification_tester)"]
    L4QA --> BAT["Execute 8-Battery QA Audit"]
    BAT -->|Exit 0 + Raw Terminal Proof| PASS["State 10: COMPLETED (GRADE_A_PLUS)"]
    BAT -->|Battery Fails or Skip Detected| FAIL["State 09: BLOCKED (Return Raw Error)"]
    FAIL --> MGR
    MGR -->|Dispatch L4 Fix + Re-Verify| L4A
```

### 1.1 Independent vs. Authoring Subagent Separation Hard Lock
- **Strict Separation:** The Level 4 QA Subagent (`qa_verification_tester`, Dept 08) certifying completion **MUST** be distinct from every Level 4 authoring subagent that edited deliverables.
- **Zero Self-Certification:** Authors run local TDD during coding, yet their output never satisfies Pillar D. Only an independent Level 4 QA pass unlocks `GRADE_A_PLUS` and State `10 COMPLETED`.
- **CEO & Manager Prohibition:** Level 1 CEO and Level 2 Manager obey Zero-Code Hard Locks ([`foundation_core.md`](foundation_core.md)) and never run test suites directly or skip QA; bypassing QA trips State `09 BLOCKED`.
- **Zero-Scan Discipline (Rules 0 & 21):** QA anchors to [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) and explicit task manifests; blind recursive scans (`dir /s`, `Get-ChildItem -Recurse`, `find`, `grep -r`) are strictly prohibited.

### 1.2 Cross-SSOT QA Responsibility Boundaries

| Document | Authoritative Ownership (What Lives Here) | Delegated Boundary (Link Instead) |
| :--- | :--- | :--- |
| **`qa_commander.md`** (Tier-1 SSOT) | Rule 13, Pillar D Hard Lock, independent QA separation, TDD/anti-relaxation laws, 8-Battery framework, `exit 0` proof, `npm run rules:check` QA gate, and JSON contract. | Stack SLAs live in Dept 08; installed QA skill catalogs live in `qa_testing_blueprint.md`. |
| [`departmental_rules.md#dept-08-quality-assurance-testing`](departmental_rules.md#dept-08-quality-assurance-testing) | Engineering thresholds (`70/20/10` pyramid, `>= 80–85%` coverage, Playwright `getByRole`/`data-testid`, k6/Artillery, OWASP ZAP) and `Gate 8-A..8-C`. | 8-Battery sequence and Pillar D state rules stay here. |
| [`qa_testing_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/qa_testing_blueprint.md) | Level 3A QA skill inventory (`test-driven-development`, `verification-loop`, `e2e-testing`, `windows-desktop-e2e`, `eval-harness`) and gap queries. | Tier-1 governance and separation locks stay here. |
| [`foundation_core.md`](foundation_core.md) (Rule 27) | Constitutional precedence of `antigravity-universal-rules` and dual-directory MD5 parity mandate. | `check-rules-health.js` QA gates and post-QA pruning order stay here. |
| [`code_commander.md`](code_commander.md) & [`git_commander.md`](git_commander.md) | Rule 28 modularity (`< 500 L`, fn `<= 50 L`) and Rule 15 `gitleaks` / 3-point Git push proof. | QA Battery 3 & Battery 6 verification executes here. |

---

## 🔺 2. Test Pyramid, TDD Discipline & Anti-Relaxation Standards

### 2.1 Red-Green-Refactor TDD & Pyramid Targets
1. **Red-Green-Refactor (`test-driven-development` / `tdd-workflow`):** Reproduce every bug or spec with a failing test *before* production edits, implement the minimal fix to green, and refactor cleanly under [`code_commander.md`](code_commander.md).
2. **Test Pyramid (Dept 08):** Target **`70%` Unit** (`npx vitest run`, `pytest`, `unittest`), **`20%` Integration** (Supertest, Testcontainers), and **`10%` E2E** (`npx playwright test`, native UIA), enforcing **`>= 80–85%` branch coverage**.
3. **Surface E2E Tooling Boundaries:**
   - **Web, SaaS & WebView2/Electron HTML:** Playwright POM (`e2e-testing`, `npx playwright test`) with `getByRole` / `data-testid` and auto-waiting assertions (ban `sleep` / `waitForTimeout`). Route live UI checks via `/browser` (`invoke_subagent` `TypeName="browser"`, `Model="flash"`, verified solely against `BROWSER_HOST_FACTS` per [`slash_commander.md`](slash_commander.md)).
   - **Windows Native (`WPF`, `WinForms`, `WinUI 3`, `Qt`, `Win32/MFC`):** Use `windows-desktop-e2e` (`pywinauto` + Windows UIA `AutomationId`); never target Electron/WebView DOMs with UIA.
   - **Android & Compose:** Use `compose-preview` and Android Device Hub (`config/plugins/android-cli-plugin/skills/device-hub/SKILL.md`, folder `device-hub` with frontmatter `name: android-device-hub`) via `android emulator` / `adb`.
   - **Agent Harnesses:** Pair `eval-harness`, `ai-regression-testing`, and `agent-architecture-audit` for agentic pipelines.

### 2.2 Zero-Relaxation & Raw Exit Code 0 Mandate
- **Ban Assertion Pruning & Skipping:** Never delete, comment out, weaken, or mark failing tests `.skip` / `xfail` to force green runs. Update specs only when authorized requirements change.
- **No Extrapolation:** Run suites **after the final edit**. Report exact command, filter/mock scope, `passed/total/skipped` counts, timings, and **`exit code 0` raw terminal output**; never present a filtered or mocked subset as a full pass.

---

## 🛡️ 3. Standardized 8-Battery Independent QA Compliance Framework

Independent Level 4 QA (`verification-loop`, `production-audit`) executes all applicable **8 Compliance Batteries** before issuing `GRADE_A_PLUS`:

| Battery # & Name | Deterministic Checks & Pass Bar | Tools / Commands | SSOT Link |
| :--- | :--- | :--- | :--- |
| **1: Structural & Links** | `100%` resolving relative & `file:///` links (`Broken=0`, matching `#heading` anchors); even fences; quoted Mermaid `id["..."]` (`0` HTML tags); non-empty headings. | Node AST/regex verifier | `qa_commander.md`, [`prompt_commander.md`](prompt_commander.md) |
| **2: Encoding & Purity** | Exact single UTF-8 BOM (`0xEF, 0xBB, 0xBF`, `DoubleBOM=False`); pure LF (`CRLF=0`) on rules/scripts; `0` Devanagari (`[\u0900-\u097F]`) outside `Rule In Hindi`. | Byte check, `check-rules-health.js` | [`special_operations_guide.md`](special_operations_guide.md) |
| **3: Capacity & Rule 28** | Rule docs `< 20 KB` (`< 20,480 B`) target / `< 24 KB` max; `GEMINI.md < 24 KB` + lines `1–65` SHA-256 intact; code `< 500 L` (`> 700 L` / `> 24 KB` split, fn `<= 50 L`, depth `<= 4`, CC `<= 10`). | Byte counter, AST checks | [`code_commander.md`](code_commander.md) |
| **4: Functional & E2E** | `100%` passing suites (`exit 0`, `0` skips); Red-Green regression tests; `/browser` checks citing `BROWSER_HOST_FACTS` only. | `pytest`, `unittest`, `npm test`, `npx vitest run`, `npx playwright test` | Dept 08, [`slash_commander.md`](slash_commander.md) |
| **5: Static & Lint** | `0` compiler, type, syntax, or linter errors/warnings across modified languages. | `npx tsc --noEmit`, `pyright`, `npm run lint`, `npm run build`, `ruff check`, `py_compile`, `node --check` | Dept 05, Dept 08 |
| **6: Security & Secrets** | `0` secret leaks in git history or working tree (`exit 0`); `0` High/Crit prod CVEs; OWASP Top 10 & input/auth safety verified. | `gitleaks detect --redact`, `gitleaks detect --no-git --redact`, `secret_scanner.py`, `security-review` | [`git_commander.md`](git_commander.md), Dept 10 |
| **7: Rules Sentinel & Scope** | `npm run rules:check` / `task rules:check` `exit 0`; `.agents/rules/` MD5 parity; `npm run test:decision-gate` `exit 0`; `0` out-of-scope workspace edits. | `npm run rules:check`, `npm run test:decision-gate`, `git status --short` | `qa_commander.md`, [`foundation_core.md`](foundation_core.md) |
| **8: Hygiene, Prune & Sync** | `manage_task` (`list`) & `manage_subagents` (`list`) show `0` dangling tasks/ports; `temp_prompt/<task>/` ready to prune; Rule 6 `changes_log/` + Rule 23 `memory.md` Sec 0 synced. | `manage_task`, `manage_subagents`, `changes_log_engine.py`, `memory-sync-sentinel` | [`agent_commander.md`](agent_commander.md), [`prompt_commander.md`](prompt_commander.md) |

---

## 🧬 4. Rules Health Sentinel (`npm run rules:check`), Decision Gate & Lifecycle Order

### 4.1 `check-rules-health.js` Enforcement Contract
Whenever any rule, governance doc, configuration file, or architectural structure changes, QA Battery 7 enforces all `check-rules-health.js` invariants (`npm run rules:check` / `task rules:check`):
- **`CANONICAL_RULES` Inventory & Parity:** Verifies all canonical active project rules exist inside `<project>/.agents/rules/` with **100% bit-for-bit MD5 parity** against `C:\Users\Atul Verma\.gemini\config\rules\` (`antigravity-universal-rules`).
- **`LEGACY_ENTRIES` Rejection:** Blocks retired artifacts (`dept_index.*`, `departments_archive/`, legacy `PHASE_WISE_PROMPT_*.md` or `CODE_MODULARITY_*.md`) from surviving or returning.
- **Threshold & Hygiene Gates:** Enforces `RECOM_LIMIT` (`20 KB` / `20,480 B`) target headroom, `HARD_LIMIT` (`24 KB` / `24,576 B`) hard failure ceiling, exact single UTF-8 BOM (`0xEF, 0xBB, 0xBF`, zero double BOM), balanced triple-backtick code fences, and `DEVANAGARI_RE` (`[\u0900-\u097F]` = `0`).
- **Deterministic Mirror Repair:** When mirroring intentional upstream `antigravity-universal-rules` updates into a target repository, run `node scripts/check-rules-health.js --fix` followed by clean `npm run rules:check` (`exit 0`).

### 4.2 Decision Gate (`decision_gate_state.json`) & Non-Reversible Ordering Contract
Verified via `npm run test:decision-gate` (`scripts/gate-state-validator.js`). Level 2 Manager may transition State `08 EXECUTING` -> State `10 COMPLETED` **only** after Independent Level 4 QA returns `GRADE_A_PLUS`:

1. **Step 1 — Independent 8-Battery QA (`GRADE_A_PLUS`) Runs FIRST:** Execute Batteries 1–8 while `temp_prompt/<task>/` artifacts remain inspectable on disk.
2. **Step 2 — Ephemeral Pruning (`temp_prompt/<task>/`):** ONLY after `GRADE_A_PLUS` signoff, remove the task's `temp_prompt/<task>/` dossier per [`prompt_commander.md`](prompt_commander.md) (preserving permanent `temp_prompt/README.md` only where a repo explicitly uses one).
3. **Step 3 — Post-Prune `gitleaks` & Rule 15 Release:** Execute final `gitleaks` scans and commit/push via [`git_commander.md`](git_commander.md) with 3-point terminal proof (`git log -1`, `git push`, `git status`).
4. **Step 4 — Final Rule 6 & Rule 23 Sync:** Finalize 5-tier `changes_log/` (`scripts/audit/changes_log_engine.py`) and [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) Sec 0 (`COMPLETED`).

---

## 📋 5. QA Signoff Report Schema & Failure Escalation Protocol

### 5.1 Structured QA Signoff Contract (`send_message` -> Level 2 Manager)
Independent Level 4 QA delivers results exclusively to its parent Level 2 Manager (`conversationId`) via `send_message`:

```json
{
  "taskId": "TASK-QA-001",
  "authToken": "AUTH-MGR-001",
  "qaSubagent": "qa_verification_tester",
  "independentFromAuthor": true,
  "status": "GRADE_A_PLUS",
  "batteriesPassed": [1, 2, 3, 4, 5, 6, 7, 8],
  "rawExitCodes": { "tests": 0, "lint": 0, "build": 0, "rulesCheck": 0, "gitleaks": 0 },
  "counts": { "total": 130, "passed": 130, "failed": 0, "skipped": 0 },
  "gitleaksLeaks": 0,
  "rulesCheckPassed": true,
  "outOfScopeClean": true
}
```

### 5.2 Escalation & Remediation Protocol
- **Fail Closed on Any Defect:** Any failing battery, nonzero exit code, skipped/relaxed assertion, secret leak, or out-of-scope mutation forces `"status": "BLOCKED"`.
- **Actionable Root-Cause Payload:** Include the failing Battery `#`, exact command executed, raw stderr/stdout excerpt, and failing `file:line` in `send_message` to Level 2 Manager.
- **Fresh Re-Verification Rule:** Level 2 Manager dispatches a dedicated Level 4 fix subagent (`AUTH-MGR-*`), then dispatches a **fresh QA verification pass** (`qa_verification_tester`) running affected and full regression suites *after* the final edit before `GRADE_A_PLUS` can be issued.
- **No Unprompted `/swarm` Escalation:** Standard Level 4 QA always runs via `invoke_subagent`; `/swarm` workers (`swarm_pane`, `swarm_monitor`) are strictly excluded unless the user explicitly invoked `/swarm`.

---

## ✅ 6. Verification & Compliance Checklist

- [ ] **Encoding & Size Ceiling:** `<= 16,384 B` optimal (`< 20,480 B` Rule 27 limit), `< 500` lines, single UTF-8 BOM (`0xEF, 0xBB, 0xBF`, `DoubleBOM=False`), pure LF (`CRLF=0`), pure English (`0` Devanagari `[\u0900-\u097F]`).
- [ ] **Structure & Link Integrity:** Balanced triple-backtick fences, quoted Mermaid nodes `id["..."]` (`0` HTML tags), non-empty headings, and `100%` resolving relative / `file:///` links + `#heading` anchors.
- [ ] **Rule 13 & Pillar D Separation:** Independent Level 4 QA distinct from implementation authors; zero CEO/Manager test execution; zero test skipping or assertion relaxation; `exit code 0` raw terminal proof captured post-final edit.
- [ ] **8-Battery & Sentinel Compliance:** Batteries 1–8 verified, `npm run rules:check` & `npm run test:decision-gate` pass (`exit 0`), `gitleaks` `0` leaks, out-of-scope repos untouched, and QA precedes `temp_prompt/` pruning.
