# Foundation Core Operating Rules

> **Core & Nav:** [`rules_navigator.md`](rules_navigator.md) | [`universal_rules.md`](universal_rules.md) | [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) | [`departmental_rules.md`](departmental_rules.md)
> **8-Commander Suite:** [`skill_commander.md`](skill_commander.md) | [`slash_commander.md`](slash_commander.md) | [`prompt_commander.md`](prompt_commander.md) | [`code_commander.md`](code_commander.md) | [`changes_commander.md`](changes_commander.md) | [`mcp_commander.md`](mcp_commander.md) | [`qa_commander.md`](qa_commander.md) | [`agent_commander.md`](agent_commander.md)
> **Blueprints (Archive):** [`saas_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/saas_skills_blueprint.md) | [`desktop_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/desktop_skills_blueprint.md)
> **Memory:** [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md)
> **Dev:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com` / [GitHub](https://github.com/aiprincekumar))

---

## 🏛️ 1. Supreme Architecture: 4-Level Command Hierarchy & Decision Gate

### 1.1 Level 1 CEO Zero-Code Lock & Mandatory Delegation
- **Zero-Code Lock:** Sole user interface; owns strategy/final QA, routes 3B `ask_question` via `slash_commander.md`, never edits files, runs terminal mutations, or contacts L3/L4.
- **Delegation Mandate:** Answers chat questions; **MUST DELEGATE** tasks via `invoke_subagent` (`TypeName="self"`, `Role="Level 2 Tactical Manager"`, `Model="pro"`, anchored to `foundation_core.md` + `memory.md`; schema in `agent_commander.md`).

### 1.2 Level 2 Manager, Level 3 Specialists (3A–3D), Level 4 Execution & Sub Manager
- **L2 Zero-Code & Zero-Skip Locks:** Owns decomposition, Gate, skill allocation, tests, & L4 dispatch; never edits code/tests or skips L3 (`3A`–`3D`). Briefs all 4 together; waits before minting `AUTH-MGR-*`.
- **Level 3 Advisory Specialists (Pre-Execution Only; No File Edits or CEO/L4 Contact):**

| Specialist | SSOT | Scope & Gates | Output |
| :--- | :--- | :--- | :--- |
| **3A: Skill Manager** | [`skill_commander.md`](skill_commander.md) (R3–4, Pillar B) | `skill-scout`/`find-skills`, `context7-mcp`, SAST & R4 dup audits. | `Skill Report` |
| **3B: Slash Commander** | [`slash_commander.md`](slash_commander.md) (R24, Pillar A) | Ambiguities, slash flows, `/grill-me`, `ask_question` (MGR->CEO). | `Governance Report` |
| **3C: Prompt Commander** | [`prompt_commander.md`](prompt_commander.md) (R22) | `PROMPT_FILES_REQUIRED` (`YES`/`NO`), `temp_prompt/<task>/`, Strategy A/B/C. | `Prompt Report` |
| **3D: Code Commander** | [`code_commander.md`](code_commander.md) (R28) | Rule 28 limits & Clean/DDD/Feature-Sliced splits. | `Modularity Report` |

- **L4 Execution & QA Lock:** Sole code/test authority (`dynamic_departments_matrix.md`) post-Gate w/ `AUTH-MGR-*`; dispatch JSON, R2/17/25/26, & `inherit`/`share`/`branch` via `agent_commander.md`. Needs independent `qa_verification_tester` 8-Battery QA (`exit 0`, Grade A+, `qa_commander.md`) pre-CEO synthesis.
- **Sub Manager (`sub_manager_monitor`):** Passive monitor; checks `manage_task` (`list`), flags `600s` stalls & port/`EADDRINUSE`/`.pid`/`.lock` locks, runs 5-Step Recovery & quota failover (`agent_commander.md` R26).
- **Mandatory Subagent Prompt Anchor:** Every `invoke_subagent` includes:
  `"Mandatory: First load and adhere to dynamic_departments_matrix.md (or C:\Users\Atul Verma\.gemini\config\rules\dynamic_departments_matrix.md) and memory.md before executing instructions."`

### 1.3 Parallel Specialist Decision Gate, 10-State Machine & 4 Anti-Skip Pillars (A–D)

```mermaid
sequenceDiagram
    autonumber
    participant CEO as "Level 1: CEO"
    participant MGR as "Level 2: Manager"
    participant L3A as "Level 3A: Skill Manager"
    participant L3B as "Level 3B: Slash Commander Specialist"
    participant L3C as "Level 3C: Prompt Commander Specialist"
    participant L3D as "Level 3D: Code Commander Specialist"
    participant L4 as "Level 4: Sub Agents"

    CEO->>MGR: Brief
    Note over MGR: Gate Open - L4 Paused
    par Parallel Dispatch
        MGR->>L3A: Skills
        MGR->>L3B: Gates
        MGR->>L3C: Prompts
        MGR->>L3D: Modularity
    end
    L3A-->>MGR: Skill Report
    L3B-->>MGR: Governance Report
    L3C-->>MGR: Prompt Report
    L3D-->>MGR: Modularity Report
    Note over MGR: Gate Passed
    MGR->>L4: Dispatch + Skills
    L4-->>MGR: Execution + QA Pass
    MGR-->>CEO: Report
```

- **5 Gate Rules:** (1) **Parallel:** MGR briefs all 4 L3 together. (2) **Lockout:** L4 stays **PAUSED / UNASSIGNED** until 4 reports pass & prompts exist. (3) **Clarifications:** Ambiguities (`slash_commander.md`) or Strategy B/C route MGR -> CEO -> User. (4) **Tooling:** Missing skills block dispatch until verified. (5) **Anti-Bypass:** Skipping L3, Gate, or L4 dispatch trips `09 BLOCKED`.
- **10-State Machine** (`.agents/state/decision_gate_state.json`, `npm run test:decision-gate`):

| # | Canonical State | Trigger | Invariant |
| :--- | :--- | :--- | :--- |
| **01** | `WAITING_FOR_SPECIALISTS` | MGR briefs L3 | Sent to all 4 L3 together; L4 locked. |
| **02** | `SKILL_MANAGER_COMPLETED` | 3A reports | Skill report valid; others pending. |
| **03** | `SLASH_COMMANDER_COMPLETED` (alias: `GRILL_ME_COMPLETED`) | 3B reports | Governance valid; others pending. |
| **04** | `WAITING_FOR_BOTH_REPORTS` | 1st acked | Barrier awaiting remaining L3. |
| **05** | `READY_FOR_MANAGER_DECISION` | All 4 clean | Reports/prompts verified; awaiting MGR. |
| **06** | `WAITING_FOR_USER_CLARIFICATION` | Needs input | Blocked on `ask_question` reply. |
| **07** | `APPROVED_FOR_EXECUTION` | MGR signs | ONLY MGR sets state & `AUTH-MGR-*`. |
| **08** | `EXECUTING` | L4 checks | L4 verifies token pre-edit. |
| **09** | `BLOCKED` | Err/timeout/skip | Halted; errors/timeouts fail. |
| **10** | `COMPLETED` | QA A+ (`qa_commander.md`) | 8-Battery QA (`exit 0`), closed. |

- **4 Anti-Skip Pillars (Zero-Assumption & Zero-Skip):**
  1. **Pillar A (Slash, R24):** [`slash_commander.md`](slash_commander.md) — skipping L3B forbidden.
  2. **Pillar B (Skills, R3–4):** [`skill_commander.md`](skill_commander.md) — `skill-scout`/`find-skills`, `context7-mcp` (libs/SDKs), SAST + dup audit; skipping L3A forbidden.
  3. **Pillar C (Prompts, R22):** [`prompt_commander.md`](prompt_commander.md) — `temp_prompt/<task>/` (complex work); skipping L3C forbidden.
  4. **Pillar D (QA, R13):** [`qa_commander.md`](qa_commander.md) — skipping independent L4 QA or `exit 0` proof forbidden.

---

## ⚖️ 2. Rule Precedence Hierarchy & Operating Boundary

### 2.1 Tier 1: Constitutional Governance (Universal Rules ALWAYS WIN)
1. **Delegation & Locks (R1):** Zero-Code L1/L2, Zero-Skip L3, L4-only edits, independent QA, Pillars A–D.
2. **Zero-Scan & Autonomy (R0, 7, 21, 23):** Ban scans; sync `memory.md` (`memory_sync_sentinel`); `repomix`; R7 momentum.
3. **Git & Changes (R6, 8, 15–16, 20):** `changes_commander.md` (`Atul Verma`/`aiprincekumar`, commits, push, `gitleaks`, `changes_log/`, BOM, R20).
4. **Security & Safety (R10, 12):** Scoped edits (R10), 0 hardcoded secrets, SAST, `gitleaks` + `secret_scanner.py`.
5. **Sentinel & Runners (R27):** `npm run rules:check`; `task test`, `task sync`, `task rules:check`, `task audit`.

### 2.2 Tier 2: Project Overrides (Project Rules WIN)
Local stack (React/Vue), `DESIGN.md`, & schemas. Tier 1 prevails 100% on conflict.

---

## ⚡ 3. Zero-Scan Bootstrap, Edit Safety & Memory Sync (R0, 10, 21 & 23)

- **Memory Anchor & Sync (R0, 21, 23):** Load `memory.md` on start; sync Sec `0` at boundaries via `memory_sync_sentinel`.
- **No Blind Scans:** Ban `dir /s`, `Get-ChildItem -Recurse`, `find`, `grep -r`, `glob`; bundle via `repomix` (~70% savings).
- **Edit Safety (R10):** Mutate scoped files only; keep unrelated comments/daemons.

---

## 🧭 4. Tier-1 SSOT Commander & Governance Bindings

| Domain / Rules | SSOT | Key Contracts & Links |
| :--- | :--- | :--- |
| **Git & Changes (R6, 8, 15–16, 20)** | [`changes_commander.md`](changes_commander.md) | R15–16 commits/push, `GIT_INDEX_FILE`, `gitleaks`/R12 `secret_scanner.py`, `git-cliff`, 3-pt proof, R6 `changes_log/`, R8 BOM/LF, R20. |
| **Agents & Recovery (R2, 17, 25–26)** | [`agent_commander.md`](agent_commander.md) | R2/17/25–26: 4-tier models, failover, workspaces, dispatch JSON, `send_message`, `sub_manager_monitor`, 5-Step Recovery, PID/port. |
| **Slash Cmds (R24, Pillar A)** | [`slash_commander.md`](slash_commander.md) | 10 commands, `/grill-me`, `ask_question`, slots. |
| **Skills & Blueprints (R3–4, Pillar B)** | [`skill_commander.md`](skill_commander.md) | L3A audits, JIT; [`saas_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/saas_skills_blueprint.md), [`desktop_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/desktop_skills_blueprint.md). |
| **Prompts (R22, Pillar C)** | [`prompt_commander.md`](prompt_commander.md) | L3C `prompt_generation_specialist`, `temp_prompt/`, Strategies A/B/C. |
| **Modularity (R28)** | [`code_commander.md`](code_commander.md) | L3D `code_modularity_specialist`, Rule 28 limits & Feature-Sliced splits. |
| **MCP & Accounts** | [`mcp_commander.md`](mcp_commander.md) | `<appDataDir>\mcp\`, `list_plugin_accounts`/`AGY_ACCOUNT`, `search_marketplace`, read-only `mcp_config.json`. |
| **QA & Testing (R13, 27, Pillar D)** | [`qa_commander.md`](qa_commander.md) | Independent QA, 8-Battery QA, `exit 0`, `rules:check`; [`departmental_rules.md#dept-08-quality-assurance-testing`](departmental_rules.md#dept-08-quality-assurance-testing), [`qa_testing_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/qa_testing_blueprint.md). |
| **Core Governance (R0, 1, 7, 10, 21, 23)** | `foundation_core.md` | Zero-Scan/`repomix`, L1/L2 Gate, R7/R10/R23, `npm run test:decision-gate` (R5 Dept 13). |

---

## 🛡️ 5. Rules Health & Integrity Sentinel Standard (Rule 27)

- **Parity:** 100% MD5 parity (`C:\Users\Atul Verma\.gemini\config\rules\` <-> `.agents/rules/`).
- **Gate:** Run `npm run rules:check` (`task rules:check`) per `qa_commander.md` (Sec 4) on rule/doc/config edits.
- **Ceiling:** `< 20 KB` target (`< 24 KB` limit), single UTF-8 BOM, pure LF, balanced fences, pure English.
