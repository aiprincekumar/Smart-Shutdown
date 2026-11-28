# Skill Commander Architecture & Level 3A Governance

> **Universal Skill Governance SSOT (Level 3A, Rules 3 & 4, Anti-Skip Pillar B):**
> - **Core & Hierarchy:** [`foundation_core.md`](foundation_core.md) | [`architecture_recommendation.md`](architecture_recommendation.md) | [`slash_commander.md`](slash_commander.md)
> - **Blueprints & Depts:** [`saas_skills_blueprint.md`](saas_skills_blueprint.md) | [`desktop_skills_blueprint.md`](desktop_skills_blueprint.md) | [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) | [`departmental_rules.md`](departmental_rules.md)
> - **Nav & Specialists:** [`master_rules_navigator.md`](master_rules_navigator.md) | [`universal_rules.md`](universal_rules.md) | [`prompt_commander.md`](prompt_commander.md) | [`code_commander.md`](code_commander.md) | [`git_commander.md`](git_commander.md) | [`special_operations_guide.md`](special_operations_guide.md)
> - **Memory & Dev:** [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) | Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com` / [GitHub](https://github.com/aiprincekumar))

---

## 🧭 1. Executive SSOT Mandate & Level 3A Authority (`skill_manager`)

`skill_commander.md` is the **Tier-1 Single Source of Truth (SSOT)** for **Level 3A: Skill Manager** (`skill_manager` / `ROLES.SKILL_MANAGER`), **Universal Rules 3 & 4**, and **Anti-Skip Pillar B (Mandatory Skill Manager Audit Gate / Zero-Blind-Coding)** across the 4-Level Command Hierarchy. Sibling rules link here without repeating inline skill governance.

```mermaid
flowchart TD
  CEO["L1 CEO (Zero Code)"] -->|Brief| MGR["L2 Manager (Zero Code)"]
  subgraph Gate ["Parallel Specialist Decision Gate"]
    MGR -->|Dispatch| L3A["3A: Skill Manager"]
    MGR -->|Dispatch| L3B["3B: Slash Commander"]
    MGR -->|Dispatch| L3C["3C: Prompt Commander"]
    MGR -->|Dispatch| L3D["3D: Code Commander"]
    L3A -->|Report 02| BAR{"Barrier"}
    L3B -->|Report 03| BAR
    L3C -->|Report| BAR
    L3D -->|Report| BAR
  end
  BAR -->|07 APPROVED + AUTH-MGR-*| L4["L4 Exec & QA"]
  BAR -->|Skip or Unvetted Skill| BLK["09 BLOCKED"]
```

### 1.1 Constitutional Boundaries & State Machine Integration
- **Strict Isolation:** Level 3A submits `Skill Allocation Report` payloads solely to Level 2 Manager via `submitSkillManagerReport({ report, status: "COMPLETED", error: null })`; never contacts CEO/User, never calls `ask_question`, never edits code, and never dispatches Level 4.
- **State Machine (`.agents/state/decision_gate_state.json`):** Parallel dispatch starts at `01 WAITING_FOR_SPECIALISTS`. Validating Level 3A transitions `02 SKILL_MANAGER_COMPLETED` -> `04 WAITING_FOR_BOTH_REPORTS` until `3B`–`3D` finish (`05 READY_FOR_MANAGER_DECISION`). Level 4 stays **PAUSED / UNASSIGNED** until `07 APPROVED_FOR_EXECUTION` (`AUTH-MGR-*`).
- **Anti-Skip Pillar B Lock:** Bypassing Level 3A, omitting `report`, or allocating unvetted skills trips `09 BLOCKED`.

---

## 🔒 2. Exclusive Discovery Lock & 3-Tier Discovery Cascade

### 2.1 Exclusive Discovery Lock (Hard Mandate)
Skill discovery and sourcing **MUST ONLY and EXCLUSIVELY** use the two pre-existing embedded discovery skills:
1. **`skill-scout`** (`C:\Users\Atul Verma\.gemini\config\plugins\ecc-skills\skills\skill-scout\SKILL.md`): Audits local/marketplace sources (`search_marketplace`), executes GitHub fallback (`gh search repos`, `gh search code "name: <kw>" --filename SKILL.md`, `<= 3` targeted web queries), caps results at 10, and enforces **Step 4 vetting** (`SKILL.md` frontmatter/body audit, maintenance check, `Use existing` / `Fork or extend` / `Create fresh` options, zero in-place marketplace edits).
2. **`find-skills`** (`C:\Users\Atul Verma\.gemini\config\skills\find-skills\SKILL.md`): Queries `npx skills find [query] [--owner <owner>]`, checks `skills.sh` leaderboard first, vets quality (**`1K+` installs**, caution `< 100`, official orgs like `vercel-labs`/`anthropics`/`microsoft`, **`>= 100` GitHub stars**), and installs vetted packages via `npx skills add <owner/repo@skill> -g -y` (`npx skills update`, `npx skills init`).

**Explicit Prohibitions:**
- **Ban Unauthorized Search:** Prohibit improvised discovery scripts, ad-hoc Python/PowerShell web scrapers, unvetted `curl`/`irm` installers, and arbitrary scraping outside `skill-scout` and `find-skills`.
- **Ban Blind Disk Scans (Rules 0 & 21):** Prohibit `dir /s`, `Get-ChildItem -Recurse`, `find`, `grep -r`, and recursive `glob`. Map `skill-scout` Step 2 to [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) anchoring, targeted skill dir checks (`config/skills/`, `config/plugins/*/skills/`), and `search_marketplace`.

### 2.2 3-Tier Discovery Cascade

```mermaid
flowchart TD
  REQ["Capability Need"] --> T1{"Tier 1: Local Registry?"}
  T1 -->|Yes| ALLOC["Verify & Allocate"]
  T1 -->|No| T2["Tier 2: skill-scout & find-skills"]
  T2 --> MKT{"Marketplace or skills.sh Match?"}
  MKT -->|Yes| SAST{"SAST Gate Pass?"}
  MKT -->|No| T3["Tier 3: skill-scout Step 3 GitHub"]
  T3 --> SAST
  SAST -->|Pass| INST["Install & Register"]
  SAST -->|Fail| REJ["Reject & Fallback"]
  INST --> ALLOC
```

| Tier | Sources | Authoritative Mechanism | Mandatory Gate |
| :--- | :--- | :--- | :--- |
| **Tier 1** | `.gemini/skills/`, `config/skills/`, `config/plugins/*/skills/`, `builtin/skills/` | Targeted check + `SKILL.md` frontmatter read | Verify name, SemVer & Rule 4 uniqueness. |
| **Tier 2** | Agent Marketplace & `skills.sh` | `skill-scout` (`search_marketplace`) + `find-skills` (`npx skills find`) | `1K+` installs / official org / `>= 100` stars + SAST. |
| **Tier 3** | Public GitHub repos & fallback | `skill-scout` Step 3 (`gh search repos`, `gh search code`, `<= 3` web) | Step 4 inspection + SAST; reject if risky. |

---

## 🧩 3. Mandatory Foundational Skills & `context7-mcp` Directive

### 3.1 Non-Negotiable `context7-mcp` Mandate
**`context7-mcp`** (`C:\Users\Atul Verma\.gemini\config\plugins\context7\skills\context7-mcp\SKILL.md`) is a **mandatory foundational skill** for **ALL** tasks involving libraries, frameworks, SDKs, API references, setup, or config. Zero stale training assumptions; follow Context7's pipeline strictly:
1. **`resolve-library-id`:** Supply `libraryName` + `query`; pick official match, high benchmark score, and exact version (e.g., React 19).
2. **`query-docs`:** Fetch live docs with **one focused concept per call** (split unrelated topics).
3. **`query-code`:** Inspect source (`grep`/`definition`/`read`, max 6 calls) for exact signatures, defaults, options, or errors; cite file and line.

### 3.2 Verified Core Agent Harness & Foundational Skills
Root `C:\Users\Atul Verma\.gemini\`: `config\skills\<name>\SKILL.md` (`config/skills`) or `config\plugins\<plugin>\skills\<name>\SKILL.md` (`plugins/<plugin>`):

| Plane | Skill Name | Verified Scope | Core Harness Responsibility |
| :--- | :--- | :--- | :--- |
| **Discovery** | `using-agent-skills` | `config/skills` | Phase-driven skill routing meta-skill & core behaviors |
| **Discovery** | `skill-scout` | `plugins/ecc-skills` | Exclusive local, marketplace & GitHub search + Step 4 vetting |
| **Discovery** | `find-skills` | `config/skills` | Exclusive `npx skills` & `skills.sh` search/install |
| **Docs/SDK** | `context7-mcp` | `plugins/context7` | **Mandatory** live library, framework & SDK docs/source lookup |
| **Docs/SDK** | `documentation-lookup` | `plugins/ecc-skills` | Framework/API reference lookup via Context7 MCP |
| **Docs/SDK** | `source-driven-development` | `config/skills` | Ground implementation in live official docs & source |
| **Governance** | `memory-sync-sentinel` | `config/skills` | Rule 23 real-time `memory.md` Sec 0 sync & handoffs |
| **Governance** | `phase-prompt-architect` | `config/skills` | Rule 22 / Level 3C `temp_prompt/` planning & pruning |
| **Governance** | `skill-stocktake` | `plugins/ecc-skills` | Quick/Full quality & duplicate audit (`Keep`/`Merge`/`Retire`) |
| **Governance** | `skill-comply` | `plugins/ecc-skills` | Automated 3-tier strictness behavioral compliance tests |
| **Governance** | `rules-distill` | `plugins/ecc-skills` | Extract cross-skill principles (`2+` skills) post-approval |
| **Audit** | `repo-scan` | `plugins/ecc-skills` | Pinned bootstrap pointer for cross-stack asset audits |
| **Orchestrate** | `team-agent-orchestration` | `plugins/ecc-skills` | Multi-agent roles, handoffs & parallel delegation |
| **Orchestrate** | `parallel-execution-optimizer` | `plugins/ecc-skills` | Parallel subagent scheduling & critical-path tuning |
| **Orchestrate** | `continuous-agent-loop` | `plugins/ecc-skills` | Eval-gated autonomous loops & failure recovery |
| **QA/Sec** | `test-driven-development` | `config/skills` | Red-Green-Refactor TDD test-first discipline |
| **QA/Sec** | `verification-loop` | `plugins/ecc-skills` | Anti-Skip Pillar D verification gates & `exit 0` proofs |
| **QA/Sec** | `security-review` | `plugins/ecc-skills` | Auth, input, secrets, SQLi, upload & API checklist |
| **QA/Sec** | `security-and-hardening` | `config/skills` | OWASP mitigation, validation & least-privilege hardening |

---

## 🗄️ 4. Central 3-Tier Registry, Rule 4 Guard & Security Gate

### 4.1 3-Tier Registry Precedence & Compact Schema
1. **Project-Local (`<workspace>/.gemini/skills/`):** Highest priority; workspace skills and local overrides.
2. **User Global (`C:\Users\Atul Verma\.gemini\config\skills\` & `C:\Users\Atul Verma\.gemini\config\plugins\*\skills\`):** Medium priority; shared user skills and plugin packs (`ecc-skills`, `agent-skills`, `context7`).
3. **Built-in System (`C:\Users\Atul Verma\.gemini\antigravity\builtin\skills\`):** Base fallback runtime capabilities (`agy-customizations`, `run-workflow`, `swarm_pane`, `swarm_monitor`).

```json
{"registryVersion":"1.1.0","skills":{"context7-mcp":{"name":"context7-mcp","version":"1.0.0","scope":"global-plugin","path":"config/plugins/context7/skills/context7-mcp/SKILL.md","verified":true},"skill-scout":{"name":"skill-scout","version":"1.2.0","scope":"global-plugin","path":"config/plugins/ecc-skills/skills/skill-scout/SKILL.md","verified":true},"find-skills":{"name":"find-skills","version":"1.0.0","scope":"global","path":"config/skills/find-skills/SKILL.md","verified":true}}}
```

### 4.2 Rule 4 Zero-Duplicate Creation Guard
Before creating any new skill (`npx skills init` or writing `SKILL.md`), Level 3A **MUST** check **both** `config/skills/` **and** `config/plugins/*/skills/` (plus `.gemini/skills/` and `builtin/skills/`) via `skill-scout` Step 2 and `skill-stocktake`:
- **Equivalent Exists:** Reject creation, log match in `duplicateCheck`, and allocate existing skill.
- **Partial Match Exists:** Extend/fork safely into `<workspace>/.gemini/skills/` (never edit installed plugin originals in place) or obtain Manager/User approval pre-creation.

### 4.3 SAST Security Gate, SemVer & Rollback Governance
- **SAST & Security Gate:** Audit `SKILL.md` and bundled files (`scripts/`, `resources/`, `references/`) pre-adoption: (1) reject unexpected shell execution (`curl | bash`, `iex`, encoded PowerShell) or unpinned downloads; (2) enforce zero hardcoded secrets/tokens (`gitleaks` per [`git_commander.md`](git_commander.md)) or unauthorized telemetry; (3) enforce least-privilege workspace bounds (Rule 0) and `security-review` / `security-and-hardening`; fail closed on anomalies.
- **SemVer & Lifecycle:** Track `MAJOR.MINOR.PATCH` in `SKILL.md`; breaking changes mandate a `MAJOR` bump + Manager review. Run `skill-stocktake` and `skill-comply` periodically.
- **Rollback Protocol:** On regression, Manager unloads the faulty skill, restores the verified snapshot from Antigravity Backup (`Manual_Backup/` or `Daily_Backup/`, Rule 5), logs a 7-column Diagnostic Matrix row to `project_feature_memory.md` (Rule 20) + `changes_log/` (Rule 6), and alerts CEO.

---

## ⚙️ 5. Rule 25 Allocation, Level 4 Injection & Domain Blueprints

### 5.1 Rule 25 Model-Tier Skill Allocation Matrix

| Complexity | Model | Mapped Skill Categories | Allocation Directives (`context7-mcp` Mandatory) |
| :--- | :--- | :--- | :--- |
| **Low / Routine** | `flash_lite` | Docs, ADRs, changelogs, git sync ([`git_commander.md`](git_commander.md)), SPDX | Deterministic runners (`documentation-and-adrs`, `git-commit`, `i18n-sync`) |
| **Medium / Feature** | `flash` | Product scope, UI tokens, React/E2E, `/browser`, CI | Domain packs (`spec-driven-development`, `react-patterns`, `e2e-testing`, `context7-mcp`) |
| **Standard Coding** | `inherit` | Multi-file feature coding, refactors, TDD | Build & TDD skills (`test-driven-development`, `code-simplification`, `context7-mcp`) |
| **High / Complex** | `pro` | HLD/RLS architecture, SAST, perf/leaks, root-cause | Architecture & security suites (`architecture-decision-records`, `security-review`, `context7-mcp`) |

### 5.2 Exact Level 4 Subagent Injection & Audit Contract
After `07 APPROVED_FOR_EXECUTION` (`AUTH-MGR-*`), Level 2 Manager injects allocated skill paths verbatim into Level 4 `invoke_subagent` prompts:
- **Directive:** `"Mandatory Skill Activated: Read and follow instructions in <SKILL.md path> before execution."`
- **Paths:** Global (`C:\Users\Atul Verma\.gemini\config\skills\<name>\SKILL.md`), Plugin (`C:\Users\Atul Verma\.gemini\config\plugins\<plugin>\skills\<name>\SKILL.md`), or Project-Local (`<workspace>\.gemini\skills\<name>\SKILL.md`).
- **Audit Sync (Rules 6 & 23):** Log skill name, version, source, and invoking Level 4 role in [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) Sec 0 and `changes_log/`.

### 5.3 Level 3A `Skill Allocation Report` JSON Contract

```json
{
  "taskId": "TASK-EXAMPLE-001",
  "specialist": "LEVEL_3A_SKILL_MANAGER",
  "status": "SKILL_MANAGER_COMPLETED",
  "duplicateCheck": {"checkedDirs": ["config/skills/", "config/plugins/*/skills/", ".gemini/skills/"], "duplicatesFound": false, "reusedExisting": ["context7-mcp", "security-review"]},
  "mandatoryFoundationalSkills": ["context7-mcp", "using-agent-skills", "verification-loop"],
  "allocatedSkills": [
    {"name": "context7-mcp", "scope": "global-plugin", "path": "C:\\Users\\Atul Verma\\.gemini\\config\\plugins\\context7\\skills\\context7-mcp\\SKILL.md", "modelTier": "flash", "sastVerified": true}
  ],
  "discoveryAudit": {"toolsUsed": ["skill-scout", "find-skills"], "unauthorizedScansUsed": false, "externalInstalls": []}
}
```

### 5.4 Domain Blueprint Router

| Workload Domain | Blueprint Document | Scope & Verification Coverage |
| :--- | :--- | :--- |
| **Web & Cloud SaaS** | [`saas_skills_blueprint.md`](saas_skills_blueprint.md) | 9-phase SaaS lifecycle, multi-tenant RLS, Next.js/React/Vite, Stripe/Auth, Playwright & `/browser` QA, Cloud Ops |
| **Desktop & Native Apps** | [`desktop_skills_blueprint.md`](desktop_skills_blueprint.md) | Windows/macOS/cross-platform desktop (WPF/WinUI 3, PySide6/Tkinter, Tauri/Electron, C#/C++, Swift), `windows-desktop-e2e`, installers, daemons |
| **General Enterprise** | [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) | Dept 01–14 role-based dynamic skill binding for cross-cutting or localized tasks |

### 5.5 Archived Domain Skill Blueprints (archive/skill_archive/)

> Global-only domain blueprints under `config/rules/archive/skill_archive/` (NOT mirrored into project `.agents/rules/`; all links below use `file:///`).

| Domain | Archived Blueprint | Scope & Mandatory Gates |
| :--- | :--- | :--- |
| **Planning** | [`planning_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/planning_skills_blueprint.md) | PRDs, scope decomposition, idea refinement, task breakdown & Phase 3C specs |
| **Research** | [`research_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/research_skills_blueprint.md) | Deep web/codebase/academic research, Exa search, `context7-mcp` & verification |
| **Marketing** | [`marketing_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/marketing_skills_blueprint.md) | Brand voice, multi-platform content, SEO, email ops & launch campaigns |
| **Advertising** | [`advertising_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/advertising_skills_blueprint.md) | Paid acquisition creatives, Canva/Remotion/media, ad analytics & `find-skills` gaps |
| **Security & Compliance** | [`security_compliance_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/security_compliance_blueprint.md) | AppSec OWASP, `gitleaks`, secret/dependency scans, HIPAA & license compliance |
| **DevOps & Infra** | [`devops_infra_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/devops_infra_blueprint.md) | CI/CD hardening, Docker/K8s/Uncloud, canary watch, telemetry & SRE backups |
| **QA & Testing** | [`qa_testing_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/qa_testing_blueprint.md) | Anti-Skip Pillar D, unit/TDD, Playwright E2E, `windows-desktop-e2e` & evals |
| **Data & AI** | [`data_ai_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/data_ai_blueprint.md) | SQL/BigQuery/ClickHouse, ML/PyTorch, Gemini/AGY SDK, `context7-mcp` & evals |

---

## 🔮 6. Roadmap & Level 3A Verification Compliance Checklist

### 6.1 Future Skill Architecture Roadmap
1. **Semantic Vector Indexing:** SQLite-vector embeddings over `SKILL.md` frontmatter for fast intent matching.
2. **Automated Eval Harnesses:** Synthetic eval suites (`eval-harness` + `skill-comply`) verifying new skills pre-promotion.
3. **Autonomous Garbage Collection:** 30-day LRU pruner (`skill-stocktake`) archiving stale experimental skills.
4. **Agent Compatibility Contracts:** JSON Schema tool input/output contracts per Level 4 role.

### 6.2 Compliance Checklist
- [ ] **Hygiene & Size:** Single UTF-8 BOM (`0xEF, 0xBB, 0xBF`, `DoubleBOM=False`), LF (`CRLF=0`), pure English (`0` Devanagari), even triple-backtick fences, `< 20 KB` (`npm run rules:check`), quoted Mermaid `id["..."]` (0 HTML).
- [ ] **Exclusive Discovery & Zero-Scan:** Used `skill-scout` and `find-skills` exclusively; zero unauthorized scrapers and zero blind recursive disk scans (`dir /s`, `find`, `grep -r`).
- [ ] **Mandatory `context7-mcp` & Rule 4:** `context7-mcp` bound for all library/SDK work; both `config/skills/` and `config/plugins/*/skills/` audited pre-creation.
- [ ] **SAST, Injection & Gate:** External skills SAST-verified; exact `SKILL.md` paths injected into Level 4 prompts; `submitSkillManagerReport` (`02 SKILL_MANAGER_COMPLETED`) synced to `memory.md` Sec 0.
