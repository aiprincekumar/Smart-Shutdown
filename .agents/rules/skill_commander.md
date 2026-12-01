# Skill Commander Architecture & Level 3A Governance

> **Universal Skill Governance SSOT (Level 3A, Rules 3 & 4, Anti-Skip Pillar B):**
> - **8-Commander Peers:** [`slash_commander.md`](slash_commander.md) (`3B`) | [`prompt_commander.md`](prompt_commander.md) (`3C`) | [`code_commander.md`](code_commander.md) (`3D`) | [`changes_commander.md`](changes_commander.md) (`VCS/Audit`) | [`mcp_commander.md`](mcp_commander.md) (`MCP`) | [`qa_commander.md`](qa_commander.md) (`QA`) | [`agent_commander.md`](agent_commander.md) (`Runtime`)
> - **Core & Nav:** [`foundation_core.md`](foundation_core.md) | [`rules_navigator.md`](rules_navigator.md) | [`universal_rules.md`](universal_rules.md)
> - **Blueprints (Archive) & Depts:** [`saas_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/saas_skills_blueprint.md) | [`desktop_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/desktop_skills_blueprint.md) | [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) | [`departmental_rules.md`](departmental_rules.md)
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
Skill discovery and sourcing **MUST ONLY** use the two embedded discovery skills:
1. **`skill-scout`** (`C:\Users\Atul Verma\.gemini\config\plugins\ecc-skills\skills\skill-scout\SKILL.md`): Audits local/marketplace (`search_marketplace`), runs GitHub fallback (`gh search repos`, `gh search code "name: <kw>" --filename SKILL.md`, `<= 3` web queries, cap 10), and enforces **Step 4 vetting** (frontmatter/body audit, maintenance, `Use existing` / `Fork or extend` / `Create fresh`, zero in-place marketplace edits).
2. **`find-skills`** (`C:\Users\Atul Verma\.gemini\config\skills\find-skills\SKILL.md`): Queries `npx skills find [query] [--owner <owner>]`, checks `skills.sh` leaderboard, vets quality (**`1K+` installs**, caution `< 100`, official orgs `vercel-labs`/`anthropics`/`microsoft`, **`>= 100` stars**), and installs via `npx skills add <owner/repo@skill> -g -y`.

**Explicit Prohibitions:**
- **Ban Unauthorized Search:** No improvised discovery scripts, web scrapers, or unvetted `curl`/`irm` installers outside `skill-scout` and `find-skills`.
- **Ban Blind Disk Scans (Rules 0 & 21):** Prohibit `dir /s`, `Get-ChildItem -Recurse`, `find`, `grep -r`, and recursive `glob`. Map `skill-scout` Step 2 to [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md), `config/skills/`, `config/plugins/*/skills/`, and `search_marketplace`.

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
**`context7-mcp`** (`C:\Users\Atul Verma\.gemini\config\plugins\context7\skills\context7-mcp\SKILL.md`) is **mandatory** for **ALL** library, framework, SDK, API, setup, or config tasks (zero stale assumptions):
1. **`resolve-library-id`:** Pass `libraryName` + `query`; pick official match, high score, and exact version.
2. **`query-docs`:** Fetch live docs with **one focused concept per call**.
3. **`query-code`:** Inspect source (`grep`/`definition`/`read`, max 6 calls) for signatures, defaults, or errors; cite file/line.
4. **MCP Transport Boundary:** `context7_context7` schema reads (`<appDataDir>\mcp\`), `call_mcp_tool` rules, plugin accounts, and read-only `mcp_config.json` auth governance belong to [`mcp_commander.md`](mcp_commander.md).

### 3.2 Verified Core Agent Harness & Foundational Skills
Root `C:\Users\Atul Verma\.gemini\`: `config\skills\<name>\SKILL.md` (`config/skills`) or `config\plugins\<plugin>\skills\<name>\SKILL.md` (`plugins/<plugin>`):

| Plane | Skill Name | Verified Scope | Core Harness Responsibility |
| :--- | :--- | :--- | :--- |
| **Discovery** | `using-agent-skills` | `config/skills` | Phase-driven skill router & core behaviors |
| **Discovery** | `skill-scout` | `plugins/ecc-skills` | Local/marketplace/GitHub search + Step 4 vetting |
| **Discovery** | `find-skills` | `config/skills` | `npx skills` & `skills.sh` search/install |
| **Docs/SDK** | `context7-mcp` | `plugins/context7` | **Mandatory** live library/SDK docs & source lookup |
| **Docs/SDK** | `documentation-lookup` | `plugins/ecc-skills` | Framework/API reference lookup via Context7 MCP |
| **Docs/SDK** | `source-driven-development` | `config/skills` | Ground code in live official docs & source |
| **Governance** | `memory-sync-sentinel` | `config/skills` | Rule 23 real-time `memory.md` Sec 0 sync |
| **Governance** | `phase-prompt-architect` | `config/skills` | Rule 22 / Level 3C `temp_prompt/` planning |
| **Governance** | `skill-stocktake` | `plugins/ecc-skills` | Quality & duplicate audit (`Keep`/`Merge`/`Retire`) |
| **Governance** | `skill-comply` | `plugins/ecc-skills` | Automated 3-tier behavioral compliance tests |
| **Governance** | `rules-distill` | `plugins/ecc-skills` | Distill cross-skill principles (`2+` skills) |
| **Audit** | `repo-scan` | `plugins/ecc-skills` | Pinned cross-stack asset audit bootstrap |
| **Orchestrate** | `team-agent-orchestration` | `plugins/ecc-skills` | Multi-agent roles, handoffs & parallel dispatch |
| **Orchestrate** | `parallel-execution-optimizer` | `plugins/ecc-skills` | Parallel scheduling & critical-path tuning |
| **Orchestrate** | `continuous-agent-loop` | `plugins/ecc-skills` | Eval-gated autonomous loops & recovery |
| **QA/Sec** | `test-driven-development` | `config/skills` | Red-Green-Refactor TDD discipline |
| **QA/Sec** | `verification-loop` | `plugins/ecc-skills` | Anti-Skip Pillar D gates & `exit 0` proofs ([`qa_commander.md`](qa_commander.md)) |
| **QA/Sec** | `security-review` | `plugins/ecc-skills` | Auth, input, secrets, SQLi & API checklist |
| **QA/Sec** | `security-and-hardening` | `config/skills` | OWASP mitigation & least-privilege hardening |

---

## 🗄️ 4. Central 3-Tier Registry, Rule 4 Guard & Security Gate

### 4.1 3-Tier Registry Precedence & Compact Schema
1. **Project-Local (`<workspace>/.gemini/skills/`):** Highest priority; workspace overrides.
2. **User Global (`config/skills/` & `config/plugins/*/skills/` under `C:\Users\Atul Verma\.gemini\`):** Shared user skills and plugins (`ecc-skills`, `agent-skills`, `context7`).
3. **Built-in (`C:\Users\Atul Verma\.gemini\antigravity\builtin\skills\`):** Base runtime fallbacks (`agy-customizations`, `run-workflow`, `swarm_pane`, `swarm_monitor`).

```json
{"registryVersion":"1.1.0","skills":{"context7-mcp":{"scope":"global-plugin","path":"config/plugins/context7/skills/context7-mcp/SKILL.md","verified":true},"skill-scout":{"scope":"global-plugin","path":"config/plugins/ecc-skills/skills/skill-scout/SKILL.md","verified":true},"find-skills":{"scope":"global","path":"config/skills/find-skills/SKILL.md","verified":true}}}
```

### 4.2 Rule 4 Zero-Duplicate Creation Guard
Before creating any skill (`npx skills init` / `SKILL.md`), Level 3A **MUST** check `config/skills/`, `config/plugins/*/skills/`, `.gemini/skills/`, and `builtin/skills/` via `skill-scout` Step 2 and `skill-stocktake`:
- **Equivalent Exists:** Reject creation, log in `duplicateCheck`, and reuse existing skill.
- **Partial Match Exists:** Fork into `<workspace>/.gemini/skills/` (never edit plugin originals) or seek Manager/User approval.

### 4.3 SAST Security Gate, SemVer & Rollback Governance
- **SAST Gate:** Audit `SKILL.md` and `scripts/`/`resources/`/`references/`: reject unexpected shell (`curl | bash`, `iex`, encoded PowerShell) or unpinned downloads; enforce zero secrets (`gitleaks` via [`changes_commander.md`](changes_commander.md)), least privilege (Rule 0), `security-review`, and [`qa_commander.md`](qa_commander.md) QA gating; fail closed.
- **SemVer & Lifecycle:** Track `MAJOR.MINOR.PATCH` in `SKILL.md` (`MAJOR` needs Manager review); run `skill-stocktake`/`skill-comply`.
- **Rollback:** Revert faulty skill via Git ([`changes_commander.md`](changes_commander.md)) / unload cleanly, log Rule 20 7-col row + Rule 6 `changes_log/`, and alert CEO.

---

## ⚙️ 5. Rule 25 Allocation, Level 4 Injection & Domain Blueprints

### 5.1 Rule 25 Model-Tier Skill Allocation Matrix ([`agent_commander.md`](agent_commander.md))

| Complexity | Model | Mapped Skill Categories | Allocation Directives (`context7-mcp` Mandatory) |
| :--- | :--- | :--- | :--- |
| **Low / Routine** | `flash_lite` | Docs, ADRs, changelogs, git sync ([`changes_commander.md`](changes_commander.md)), SPDX | Deterministic runners (`documentation-and-adrs`, `git-commit`, `i18n-sync`) |
| **Medium / Feature** | `flash` | Product scope, UI tokens, React/E2E, `/browser`, CI | Domain packs (`spec-driven-development`, `react-patterns`, `e2e-testing`, `context7-mcp`) |
| **Standard Coding** | `inherit` | Multi-file feature coding, refactors, TDD | Build & TDD skills (`test-driven-development`, `code-simplification`, `context7-mcp`) |
| **High / Complex** | `pro` | HLD/RLS architecture, SAST, perf/leaks, root-cause | Architecture & security suites (`architecture-decision-records`, `security-review`, `context7-mcp`) |

### 5.2 Exact Level 4 Subagent Injection & Audit Contract
After `07 APPROVED_FOR_EXECUTION` (`AUTH-MGR-*`) per [`agent_commander.md`](agent_commander.md), Level 2 Manager injects allocated skill paths verbatim into Level 4 `invoke_subagent` prompts:
- **Directive:** `"Mandatory Skill Activated: Read and follow instructions in <SKILL.md path> before execution."`
- **Paths:** Global (`C:\Users\Atul Verma\.gemini\config\skills\<name>\SKILL.md`), Plugin (`C:\Users\Atul Verma\.gemini\config\plugins\<plugin>\skills\<name>\SKILL.md`), or Project-Local (`<workspace>\.gemini\skills\<name>\SKILL.md`).
- **Audit Sync (Rules 6 & 23):** Log skill name, version, source, and invoking Level 4 role in [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) Sec 0 and `changes_log/`.

### 5.3 Level 3A `Skill Allocation Report` JSON Contract

```json
{"taskId":"TASK-EXAMPLE-001","specialist":"LEVEL_3A_SKILL_MANAGER","status":"SKILL_MANAGER_COMPLETED","duplicateCheck":{"checkedDirs":["config/skills/","config/plugins/*/skills/",".gemini/skills/"],"duplicatesFound":false,"reusedExisting":["context7-mcp","security-review"]},"mandatoryFoundationalSkills":["context7-mcp","using-agent-skills","verification-loop"],"allocatedSkills":[{"name":"context7-mcp","scope":"global-plugin","path":"C:\\Users\\Atul Verma\\.gemini\\config\\plugins\\context7\\skills\\context7-mcp\\SKILL.md","modelTier":"flash","sastVerified":true}],"discoveryAudit":{"toolsUsed":["skill-scout","find-skills"],"unauthorizedScansUsed":false,"externalInstalls":[]}}
```

### 5.4 Domain Blueprint Router

- **General Enterprise (Active Matrix):** Route Dept 01–14 role-based dynamic skill binding for cross-cutting or localized tasks via [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md).
- **Domain Skill Blueprints (Global-Only Archive):** All 10 specialized domain blueprints (including **Web & Cloud SaaS** and **Desktop & Native Apps**) reside in `config/rules/archive/skill_archive/` — see **Section 5.5** below.

### 5.5 Archived Domain Skill Blueprints (archive/skill_archive/)

> All 10 global-only domain blueprints under `config/rules/archive/skill_archive/` (NOT mirrored into project `.agents/rules/`; all links below use `file:///`).

| Domain | Archived Blueprint | Scope & Mandatory Gates |
| :--- | :--- | :--- |
| **Web & Cloud SaaS** | [`saas_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/saas_skills_blueprint.md) | 9-phase SaaS lifecycle, multi-tenant RLS, Next.js/React/Vite, Stripe/Auth, Playwright & `/browser` QA, Cloud Ops |
| **Desktop & Native Apps** | [`desktop_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/desktop_skills_blueprint.md) | Windows/macOS/cross-platform desktop (WPF/WinUI 3, PySide6/Tkinter, Tauri/Electron, C#/C++, Swift), `windows-desktop-e2e`, installers, daemons |
| **Planning** | [`planning_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/planning_skills_blueprint.md) | PRDs, scope decomposition, idea refinement, task breakdown & Phase 3C specs |
| **Research** | [`research_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/research_skills_blueprint.md) | Deep web/codebase/academic research, Exa search, `context7-mcp` & verification |
| **Marketing** | [`marketing_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/marketing_skills_blueprint.md) | Brand voice, multi-platform content, SEO, email ops & launch campaigns |
| **Advertising** | [`advertising_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/advertising_skills_blueprint.md) | Paid acquisition creatives, Canva/Remotion/media, ad analytics & `find-skills` gaps |
| **Security & Compliance** | [`security_compliance_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/security_compliance_blueprint.md) | AppSec OWASP, `gitleaks`, secret/dependency scans, HIPAA & license compliance |
| **DevOps & Infra** | [`devops_infra_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/devops_infra_blueprint.md) | CI/CD hardening, Docker/K8s/Uncloud, canary watch, telemetry & SRE continuity |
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
- [ ] **SAST, Injection & Gate:** External skills SAST-verified; exact `SKILL.md` paths injected into Level 4 prompts ([`agent_commander.md`](agent_commander.md)); `submitSkillManagerReport` (`02 SKILL_MANAGER_COMPLETED`) synced to `memory.md` Sec 0 and verified via [`qa_commander.md`](qa_commander.md).
