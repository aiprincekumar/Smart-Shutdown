# ARCHITECTURE RECOMMENDATION

> **Universal System Architecture Reference:**
> - **Master Rules Navigator:** [`master_rules_navigator.md`](master_rules_navigator.md)
> - **Foundation Operating Rules:** [`foundation_core.md`](foundation_core.md)
> - **Prompt Commander:** [`prompt_commander.md`](prompt_commander.md)
> - **Code Commander:** [`code_commander.md`](code_commander.md)
> - **Slash Commander:** [`slash_commander.md`](slash_commander.md)
> - **Skill Commander:** [`skill_commander.md`](skill_commander.md)
> - **Git Commander:** [`git_commander.md`](git_commander.md)
> - **MCP Commander:** [`mcp_commander.md`](mcp_commander.md)
> - **QA Commander:** [`qa_commander.md`](qa_commander.md)
> - **Agent Commander:** [`agent_commander.md`](agent_commander.md)
> - **SaaS Skills Blueprint:** [`saas_skills_blueprint.md`](saas_skills_blueprint.md)
> - **Desktop Skills Blueprint:** [`desktop_skills_blueprint.md`](desktop_skills_blueprint.md)
> - **Departmental Rules:** [`departmental_rules.md`](departmental_rules.md)
> - **Active Working Memory:** [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md)
> - **Developer Profile:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com` / [GitHub Profile](https://github.com/aiprincekumar))

---

## 🏛️ 1. Executive Overview & Architectural Scope

This document establishes the enterprise architecture for autonomous subagent coordination, dynamic skill discovery, and the 4-Level Command Hierarchy across Antigravity.

```mermaid
flowchart TD
    User["Developer / User"] -->|Direct Interaction Only| CEO["Level 1: CEO (Supreme Orchestrator - Zero Code)"]
    CEO -->|Task Delegation| Manager["Level 2: Manager (Tactical Commander - Zero Code)"]
    
    subgraph ParallelSpecialistGate ["Mandatory Parallel Specialist Decision Gate"]
        Manager -->|Simultaneous Dispatch| SkillMgr["Level 3A: Skill Manager (Discovery & Allocation)"]
        Manager -->|Simultaneous Dispatch| SlashCmdr["Level 3B: Slash Commander Specialist (Slash Cmds, Decisions & Clarification)"]
        Manager -->|Simultaneous Dispatch| PromptGen["Level 3C: Prompt Commander Specialist (Phased Architecture)"]
        Manager -->|Simultaneous Dispatch| Modularity["Level 3D: Code Commander Specialist (Modularity & Architecture)"]
        SkillMgr -->|Skill Audit Report| GateBarrier{"Manager Gate Barrier (Wait for All)"}
        SlashCmdr -->|Governance & Clarification Report| GateBarrier
        PromptGen -->|Prompt & Strategy Report| GateBarrier
        Modularity -->|Modularity & Architecture Report| GateBarrier
    end
    
    GateBarrier -->|Evaluated Plan & Dynamic Allocation| SubAgents["Level 4: Execution Sub Agents (Direct Code Execution)"]
    SubManager["Background: Sub Manager (Monitor Only)"] -.->|Hang / Stall Detection| Manager
    SubAgents -->|Execution Artifacts & Test Gates| Manager
    Manager -->|Consolidated Report & QA Signoff| CEO
```

---

## 🎖️ 2. The 4-Level Command Hierarchy & Operational Roles

### 2.1 Level 1: CEO (Supreme Orchestrator & User Interface)
- **Primary Function:** Exclusive interface with the human developer. Maintains global vision, strategy, and final QA review.
- **Operational Boundaries:**
  - Communicates exclusively with User and Level 2 Manager; never assigns tasks directly to Level 4 Sub Agents.
  - Routes Level 3B clarifications to user via [`slash_commander.md`](slash_commander.md).
  - Delivers synthesized executive responses to user from consolidated Manager reports.

### 2.2 Level 2: Manager (Parallel Sub-Agent Commander)
- **Primary Function:** Central tactical commander responsible for task decomposition, parallel scheduling, specialist gate coordination, dynamic skill allocation, and subagent dispatch.
- **Level 2 Manager Zero-Code Hard Lock:**
  - **Zero-Code Prohibition:** Strictly prohibited from mutating application code, editing files, applying patches, or writing test suites directly.
  - **Mandatory Subagent Delegation:** For ANY code writing, file editing, refactoring, bug fixing, test execution, or verification, Level 2 **MUST DELEGATE** to dedicated Level 4 Execution Sub-Agents via `invoke_subagent`. Direct code mutation by Level 2 is a fatal constitutional breach.
- **Absolute Anti-Bypass Hard Lock (Zero-Skip Level 3):**
  - Constitutionally prohibited from skipping ANY Level 3 Specialist (Skill Manager, Slash Commander, Prompt Commander, Code Commander).
  - MUST simultaneously dispatch to all four specialists and wait for all reports before issuing an authorization token (`AUTH-MGR-*`).
- **Operational Boundaries:**
  - Enforces the **Mandatory Parallel Specialist Decision Gate**: dispatches task simultaneously to Level 3 specialists and waits for all reports.
  - Evaluates specialist findings, resolves clarifications (via CEO), assigns dynamic skills, issues authorization tokens (`AUTH-MGR-*`), and dispatches Level 4 Sub Agents.
  - Monitors execution health via telemetry from Sub Manager (Monitor).
  - Consolidates subagent outputs, validates verification test suites, and submits unified reports to CEO.

### 2.3 Level 3: Specialized Advisory Agents
Level 3 specialists advise the Manager before any code or file mutation occurs. They do not execute project implementation tasks directly.

#### A. Skill Manager (Skill Discovery, Verification & Allocation)
- **Primary Scope:** Governed by [`skill_commander.md`](skill_commander.md) (Tier-1 SSOT for Rules 3 & 4, Anti-Skip Pillar B). Audits capabilities, discovers skills exclusively via `skill-scout` and `find-skills`, binds mandatory `context7-mcp`, enforces SAST & Rule 4 duplicate checks, and allocates domain packs.
- **Output:** Submits formal `Skill Allocation Report` to Manager (`02 SKILL_MANAGER_COMPLETED`).

#### B. Slash Commander Specialist (User Clarification, Decision & Governance Manager)
- **Primary Scope:** Governed by [`slash_commander.md`](slash_commander.md) (Rule 24 & Anti-Skip Pillar A).
- **Output:** Submits Governance Report to Manager (user clarifications route Manager -> CEO only).

#### C. Prompt Commander Specialist (Phased Architecture & Strategy Governance)
- **Primary Scope:** Governed by [`prompt_commander.md`](prompt_commander.md) (`prompt_generation_specialist`, Rule 22). Assesses prompt requirements (`PROMPT_FILES_REQUIRED` = `YES`/`NO`), architects self-contained phase prompts in `temp_prompt/<task_name>/`, pauses execution subagents during generation, evaluates 3 implementation strategies (A: Autonomous, B: Single Consultation, C: Phase-by-Phase), and delivers Prompt & Strategy Report to Manager.

#### D. Code Commander Specialist (Modularity & File Thresholds)
- **Primary Scope:** Governed by [`code_commander.md`](code_commander.md) (`code_modularity_specialist`, Rule 28). Audits codebases against file length thresholds (target < 500 lines, warning 500–700 lines, mandatory hard split > 700 lines or > 24 KB), enforces function length <= 50 lines and nesting depth <= 4, evaluates architectural modularity (Clean Architecture, DDD, Feature-Sliced modularity), and designs scalable directory topologies for +1,000 future lines.
- **Output:** Submits formal Modularity & Architecture Assessment Report to Manager before subagent execution.

### 2.4 Level 4: Execution Sub Agents (Actual Task Execution)
- **Sole Execution Authority:** Dedicated domain specialists operating under [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md).
- **Exclusive Coding Authority:** The ONLY agents permitted to write application code, modify codebase files, create implementation assets, and run test suites.
- **Pre-requisite & Dispatch Lifecycle:** Dispatched ONLY after Manager clears Decision Gate barrier and issues `AUTH-MGR-*`; Rules 2/17/25/26 dispatch, language isolation, and `inherit`/`share`/`branch` workspace modes route through [`agent_commander.md`](agent_commander.md).
- **Independent QA Separation (Pillar D):** Final verification MUST be executed by an independent Level 4 QA Subagent (`qa_verification_tester`, distinct from implementation authors) executing the 8-Battery audit per [`qa_commander.md`](qa_commander.md).

### 2.5 Background Operational Role: Sub Manager (Parallel Sub-Agent Monitor)
- **Primary Scope:** Continuous passive background health, lifecycle, and process monitor.
- **Operational Boundaries:**
  - Possesses **NO** task-assignment, planning, or delegation authority.
  - Inspects subagent process states using `manage_task` with action `list`.
  - Detects zombie processes, stalled tasks, unhandled exceptions, and port lockups (Rule 26).
  - Reports telemetry alerts and hang notifications directly to the Manager.
- **Server Restart Recovery & Quota Failover (SSOT):** On `[Notice]` stop alerts, restarts, or quota/capacity blocks, Manager and Sub Manager execute the **5-Step Server Restart Resumption Protocol** and fail-closed quota handling governed by [`agent_commander.md`](agent_commander.md) (Sections 3–4), paired with OS port/`EADDRINUSE` and `.pid` lockfile cleanup in [`special_operations_guide.md`](special_operations_guide.md) (Section 8).

---

## 🚦 3. Mandatory Parallel Specialist Decision Gate

The Parallel Specialist Decision Gate is a mandatory synchronization barrier executed on every task:

```mermaid
sequenceDiagram
    autonumber
    participant CEO as Level 1: CEO
    participant MGR as Level 2: Manager
    participant SKILL as Level 3A: Skill Manager
    participant SLASH as Level 3B: Slash Commander Specialist
    participant PROMPT as Level 3C: Prompt Commander Specialist
    participant MODULAR as Level 3D: Code Commander Specialist
    participant SUB as Level 4: Sub Agents

    CEO->>MGR: Task Brief & Context
    Note over MGR: Gate Initiation: Execution Sub Agents Paused
    par Parallel Specialist Dispatch
        MGR->>SKILL: Evaluate Capability & Skill Requirements
        MGR->>SLASH: Evaluate Ambiguities & Governance Gates
        MGR->>PROMPT: Assess Prompt Requirements & Strategy
        MGR->>MODULAR: Assess Code Modularity & File Length Thresholds
    end
    SKILL-->>MGR: Skill Allocation Report (Tools Ready / Sourced)
    SLASH-->>MGR: Governance & Clarification Report
    PROMPT-->>MGR: Prompt Dossier & Strategy Recommendation
    MODULAR-->>MGR: Modularity & Architecture Assessment Report
    Note over MGR: Gate Barrier Passed: All Specialist Reports Evaluated
    MGR->>SUB: Dispatch Sub Agents with Allocated Skills
    SUB-->>MGR: Execution Completed & QA Passed
    MGR-->>CEO: Consolidated Executive Report
```

### 3.1 Gate Execution Rules
1. **Synchronous Parallel Dispatch:** Manager immediately issues identical contextual briefs to all 4 specialists simultaneously.
2. **Absolute Subagent Lockout:** No Level 4 Sub Agent may be invoked until all Level 3 reports are validated and required prompt files are ready.
3. **Clarification Precedence:** Blocking ambiguities ([`slash_commander.md`](slash_commander.md)) or Strategy B/C pauses route Manager -> CEO -> User.
4. **Tooling Readiness Mandate:** Missing skills hold dispatch until discovered, verified, and installed.
5. **Anti-Bypass Lockout:** Bypassing the gate or skipping any specialist triggers an immediate `BLOCKED` state (Gate State 09).

### 3.2 Enforceable 10-State Execution Machine
Deterministic state machine persisted in `.agents/state/decision_gate_state.json`:

| State # | Canonical State Name | Active Role & Trigger Event | Operational Condition & Invariant |
| :--- | :--- | :--- | :--- |
| **01** | `WAITING_FOR_SPECIALISTS` | Manager dispatches task brief | Tasks issued simultaneously to all 4 specialists; subagents locked. |
| **02** | `SKILL_MANAGER_COMPLETED` | Skill Manager submits verified report | Skill Allocation Report validated; other specialists pending. |
| **03** | `SLASH_COMMANDER_COMPLETED` (alias: `GRILL_ME_COMPLETED`) | Slash Commander Specialist submits verified report | Governance Report validated (backward-compatible runtime alias `GRILL_ME_COMPLETED`); other specialists pending. |
| **04** | `WAITING_FOR_BOTH_REPORTS` | System acknowledges first report | Active hold barrier waiting for remaining specialist reports. |
| **05** | `READY_FOR_MANAGER_DECISION` | All reports validated clean | All 4 specialist reports verified; prompt files ready; awaiting Manager decision. |
| **06** | `WAITING_FOR_USER_CLARIFICATION` | Clarification or consultation required | Execution tasks blocked until user responds via `ask_question`. |
| **07** | `APPROVED_FOR_EXECUTION` | Manager signs authorization token | **Strict Condition:** ONLY Manager can set this state and generate `AUTH-MGR-*` token. |
| **08** | `EXECUTING` | Sub Agent verifies authorization | Sub Agent validates state is `APPROVED_FOR_EXECUTION` before executing any task. |
| **09** | `BLOCKED` | Specialist error, timeout, or bypass attempt | Execution blocked; failed reports, timeouts, or unauthorized attempts never treated as success. |
| **10** | `COMPLETED` | Independent QA certifies Grade A+ ([`qa_commander.md`](qa_commander.md)) | 8-Battery verification passed (`exit 0`), changes logged, and state machine closed. |

### 3.3 State Machine Enforcement & Verification
- **Automated State Ledger:** Persisted at `.agents/state/decision_gate_state.json` and monitored by Sub Manager.
- **Verification Command:** Certified via `npm run test:decision-gate`.

---

## 🗄️ 4. Central Skill Architecture & Blueprints SSOT

Skill governance, 3-tier registry, discovery, SAST, SemVer/rollback, Rule 4 duplicate checks, Rule 25 allocation, and roadmap (Rules 3–4, Pillar B) live exclusively in [`skill_commander.md`](skill_commander.md):
- **Exclusive Discovery & Rule 4:** Discover/install **exclusively** via `skill-scout` & `find-skills` (no scrapers or recursive scans); audit both `config/skills/` and `config/plugins/*/skills/` pre-creation.
- **Mandatory `context7-mcp`:** Foundational skill bound across **all** library/framework/SDK tasks for live docs/source lookup.
- **Level 4 Injection Contract:** On `APPROVED_FOR_EXECUTION` (`AUTH-MGR-*`), Manager injects exact `SKILL.md` paths (`"Mandatory Skill Activated: Read and follow instructions in <SKILL.md path> before execution."`) and logs in [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) Sec 0 & `changes_log/`.
- **Blueprints:** Route SaaS via [`saas_skills_blueprint.md`](saas_skills_blueprint.md), Desktop via [`desktop_skills_blueprint.md`](desktop_skills_blueprint.md), and general depts via [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md).

---

## 📋 5. Mandatory Future Prompt Generation Standard

All generated prompts and phase decks must uphold:
1. **4-Level Hierarchy:** L1 CEO (Zero-Code) -> L2 Manager (Zero-Code) -> L3 Specialists (Zero-Skip Gate across all 4) -> L4 Sub Agents (Exclusive Code Execution) + Sub Manager monitor.
2. **Parallel Decision Gate:** Simultaneous 4-specialist dispatch, barrier wait, and L4 lockout until certified.
3. **Exclusive L4 Execution & QA:** Code edits by L4 only; independent L4 QA signoff (`exit 0`) per [`qa_commander.md`](qa_commander.md).
4. **Rule 15 & 16 Git Engine:** Governed by Tier-1 SSOT [`git_commander.md`](git_commander.md) (autonomous local commits, `git ls-remote` upstream pre-check, online push thresholds, `gitleaks` & 3-pt proof).
5. **Architectural Separation (8-Commander Suite):** `memory.md` (State), [`prompt_commander.md`](prompt_commander.md) (Prompts), [`code_commander.md`](code_commander.md) (Modularity), [`slash_commander.md`](slash_commander.md) (Slash Cmds), [`skill_commander.md`](skill_commander.md) (Skills/Blueprints), [`git_commander.md`](git_commander.md) (VCS/Git), [`mcp_commander.md`](mcp_commander.md) (MCP/Plugins/Accounts), [`qa_commander.md`](qa_commander.md) (QA/Pillar D), [`agent_commander.md`](agent_commander.md) (Runtime/SubMgr/Recovery), `architecture_recommendation.md` (Topology).
