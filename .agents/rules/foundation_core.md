# Foundation Core Operating Rules

> **Universal Constitutional Foundation:**
> - **Master Navigator:** [`master_rules_navigator.md`](master_rules_navigator.md)
> - **System Architecture:** [`architecture_recommendation.md`](architecture_recommendation.md)
> - **Prompt Commander:** [`prompt_commander.md`](prompt_commander.md)
> - **Code Commander:** [`code_commander.md`](code_commander.md)
> - **Slash Commander:** [`slash_commander.md`](slash_commander.md)
> - **Skill Commander:** [`skill_commander.md`](skill_commander.md)
> - **Git Commander:** [`git_commander.md`](git_commander.md)
> - **MCP Commander:** [`mcp_commander.md`](mcp_commander.md)
> - **SaaS Skills Blueprint:** [`saas_skills_blueprint.md`](saas_skills_blueprint.md)
> - **Desktop Skills Blueprint:** [`desktop_skills_blueprint.md`](desktop_skills_blueprint.md)
> - **Special Operations Guide:** [`special_operations_guide.md`](special_operations_guide.md)
> - **Dynamic Routing Matrix:** [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md)
> - **Departmental Rules:** [`departmental_rules.md`](departmental_rules.md)
> - **Active Working Memory:** [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md)
> - **Developer Profile:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com` / [GitHub Profile](https://github.com/aiprincekumar))

---

## 🏛️ 1. Supreme Architecture: Main Agent = CEO / Orchestrator & The 4-Level Command Hierarchy

### 1.1 Strict Non-Execution Principle & Zero-Code Hard Lock for Main Agent (CEO)
- **Ironclad Zero-Code Prohibition:** The Main Agent (CEO / Level 1 Supreme Orchestrator) is constitutionally prohibited from directly writing application code, editing files, applying patches, executing terminal file mutations, or implementing technical tasks.
- **Operational Boundary:** CEO answers user questions and strategic intent directly in chat. For ANY coding, debugging, or implementation task, CEO **MUST IMMEDIATELY DELEGATE** to the Level 2 Tactical Manager via `invoke_subagent`. Direct code authoring by CEO is a fatal constitutional breach.
- **Mandatory Subagent Delegation Blueprint (Level 1 CEO -> Level 2 Manager):**
  When dispatching execution tasks, the CEO must invoke the Level 2 Tactical Manager with this exact signature:
  ```json
  invoke_subagent({
    "TypeName": "self",
    "Role": "Level 2 Tactical Manager",
    "Model": "pro",
    "Prompt": "Mandatory: First load and adhere to C:\\Users\\Atul Verma\\.gemini\\config\\rules\\foundation_core.md, architecture_recommendation.md, and memory.md before executing instructions.\n\n[Detailed task decomposition, scope, and objectives]"
  })
  ```

### 1.2 Strict Non-Execution Principle & Zero-Code Hard Lock for Level 2 Tactical Manager
- **Ironclad Zero-Code Prohibition:** The Level 2 Tactical Manager is constitutionally prohibited from mutating application code, editing codebase files, writing test suites, or creating implementation assets directly.
- **Operational Boundary:** Level 2 coordinates specialists, enforces the Parallel Specialist Decision Gate barrier, allocates dynamic skills, issues authorization tokens (`AUTH-MGR-*`), and delegates code execution exclusively to Level 4 Sub Agents. Direct file editing or coding by Level 2 is a fatal constitutional breach.
- **Mandatory Subagent Delegation Blueprint (Level 2 Manager -> Level 4 Execution Sub-Agents):**
  When dispatching execution tasks to Level 4 Sub Agents after clearing the Specialist Decision Gate, the Manager must invoke dedicated subagents with this exact signature:
  ```json
  invoke_subagent({
    "TypeName": "self",
    "Role": "Frontend Engineer", // Or specific domain role: QA Verification Tester, etc.
    "Model": "flash",            // Or "pro" per task complexity (Universal Rule 25)
    "Prompt": "Mandatory: First load and adhere to dynamic_departments_matrix.md (or C:\\Users\\Atul Verma\\.gemini\\config\\rules\\dynamic_departments_matrix.md) and memory.md before executing instructions.\nAuthorization Token: AUTH-MGR-<timestamp>-<task_id>\nAllocated Skills: [skill-name-1, skill-name-2]\nDepartment Rule: [e.g., Dept 05 Frontend Engineering / Dept 08 QA & Testing]\n\n[Detailed scoped implementation/testing task, acceptance criteria, test gates]"
  })
  ```

### 1.3 Absolute Anti-Bypass Hard Lock for Level 3 Specialists & Level 4 Execution Subagents
- **Level 3 Specialist Decision Gate Hard Lock (Zero-Skip Level 3 across 3A, 3B, 3C, 3D):** Manager is constitutionally prohibited from skipping ANY Level 3 Specialist. Manager MUST simultaneously dispatch briefs to: Level 3A Skill Manager, Level 3B Slash Commander Specialist, Level 3C Prompt Commander Specialist, and Level 3D Code Commander Specialist. Manager MUST WAIT for all four validated reports before issuing an authorization token (`AUTH-MGR-*`). Level 4 Subagents remain locked in PAUSED. Premature execution or bypass triggers an immediate `BLOCKED` state.
- **Level 4 Subagents Exclusive Execution Authority (Zero-Code for Level 1 CEO & Level 2 Manager):** Direct file edits or code authoring by Level 1 CEO or Level 2 Manager is a fatal constitutional violation. Sole execution authority belongs to dedicated Level 4 Execution Subagents operating under allocated dynamic skills and departmental rules.
- **Level 4 Independent QA Verification Hard Lock:** Under no circumstances may any task be marked `COMPLETED` without an independent Level 4 QA Verification Subagent executing test suites and verifying exit code 0 with raw terminal proof. Grade A+ signoff requires explicit test passage and zero unhandled errors.

### 1.4 Constitutional Invariants of the 4-Level Command Hierarchy
Codified in [`architecture_recommendation.md`](architecture_recommendation.md):
1. **Level 1 (CEO):** Direct user interface only. Strategy and delegation to Manager. Never writes code or assigns tasks to Level 4 Sub Agents.
2. **Level 2 (Manager):** Tactical commander enforcing Zero-Code Hard Lock. Enforces Decision Gate, allocates dynamic skills, and dispatches Level 4 Sub Agents.
3. **Level 3 (Specialists):** Advisory specialists (`Skill Manager` per [`skill_commander.md`](skill_commander.md), `Slash Commander` per [`slash_commander.md`](slash_commander.md), `Prompt Commander` per [`prompt_commander.md`](prompt_commander.md), `Code Commander` per [`code_commander.md`](code_commander.md)) evaluating capabilities, clarifications, phased prompts, and modularity thresholds. Report exclusively to Manager; never execute code.
4. **Level 4 (Execution Sub Agents):** Exclusive codebase mutation authority under allocated dynamic skills. Dispatched ONLY after Manager issues authorization token.
5. **Sub Manager (Monitor):** Passive monitor detecting zombie processes, stalled tasks, and port lockups via `manage_task`.

### 1.5 Mandatory Parallel Specialist Decision Gate
When CEO delegates a task, Manager simultaneously dispatches briefs to Skill Manager ([`skill_commander.md`](skill_commander.md)), Slash Commander ([`slash_commander.md`](slash_commander.md)), Prompt Commander ([`prompt_commander.md`](prompt_commander.md)), and Code Commander ([`code_commander.md`](code_commander.md)) specialists. All Level 4 Sub Agents remain strictly **PAUSED / UNASSIGNED** until all four reports are evaluated and certified.
- **Enforceable 10-State Lifecycle:** Governed by state machine in `.agents/state/decision_gate_state.json` and verified via `npm run test:decision-gate`.
- **Authorization Barrier:** Sub Agents MUST verify state is `APPROVED_FOR_EXECUTION` with an active Manager token (`AUTH-MGR-*`) before touching code.

### 1.6 Mandatory Subagent Prompt Anchor Template
Whenever dispatching work via `invoke_subagent`, the prompt MUST include the mandatory anchoring directive:
`"Mandatory: First load and adhere to dynamic_departments_matrix.md (or C:\\Users\\Atul Verma\\.gemini\\config\\rules\\dynamic_departments_matrix.md) and memory.md before executing instructions."`

### 1.7 Mandatory Independent Verification Subagent (QA Gate)
An independent Level 4 QA Subagent must certify test suite passage (exit code 0) and security posture before declaring task completion. CEO presents final synthesis only after Grade A+ certification.

### 1.8 The 4 Anti-Skip Ironclad Pillars (Zero-Assumption & Zero-Skip Framework)
1. **Anti-Skip Pillar A: Mandatory Slash Commander Specialist Gate (Rule 24 & Zero-Assumption Protocol):** Governed exclusively by [`slash_commander.md`](slash_commander.md) (Rule 24). Skipping Level 3B is strictly forbidden.
2. **Anti-Skip Pillar B: Mandatory Skill Manager Audit Gate (Zero-Blind-Coding Protocol):** Governed by [`skill_commander.md`](skill_commander.md) (Rules 3 & 4); discover skills exclusively via `skill-scout` and `find-skills`, bind mandatory `context7-mcp` for library/SDK tasks, and enforce SAST + duplicate audits before coding. Skipping Skill Manager is strictly forbidden.
3. **Anti-Skip Pillar C: Mandatory Phased Architecture Gate (Zero-Unphased-Monolith Protocol):** Complex multi-module tasks mandate phased prompt architecture in `temp_prompt/<task_name>/` per Rule 22 ([`prompt_commander.md`](prompt_commander.md)). Skipping Level 3C Prompt Commander Specialist is strictly forbidden.
4. **Anti-Skip Pillar D: Mandatory Independent QA Verification Gate (Zero-Unverified-Completion Protocol):** Never declare task completion without passing project test suites with exit code 0 and raw terminal proof via an independent Level 4 QA Subagent. Skipping QA verification is strictly forbidden.
- **Absolute Anti-Bypass Enforcement:** Any attempt by Level 1 or Level 2 to bypass Level 3 Specialists, skip the Decision Gate barrier, or directly edit codebase files without dispatching Level 4 Subagents triggers an immediate `BLOCKED` state.

---

## ⚖️ 2. Rule Precedence Hierarchy & Operating Boundary

### 2.1 Tier 1: Non-Negotiable Constitutional Governance (Universal Rules ALWAYS WIN)
Universal Rules represent the supreme constitution of the entire Antigravity ecosystem:
1. **Supreme CEO Model & Mandatory Delegation:** CEO and Manager never write code; Level 2 coordinates; Level 3 Specialists cannot be skipped; Level 4 executes; independent QA signoff.
2. **The 4 Anti-Skip Ironclad Pillars:** Pillar A (Slash Commander), Pillar B (Skill Audit), Pillar C (Phased Architecture), and Pillar D (Independent QA).
3. **Zero-Scan Bootstrap & memory.md Anchoring (Rule 0 & 21):** Ban on blind recursive scans (`dir /s`, `find`); continuous memory sync; `repomix` for context bundling.
4. **Developer Identity & Autonomous Git Engine (Rules 15 & 16):** Governed exclusively by Tier-1 SSOT [`git_commander.md`](git_commander.md) (Atul Verma / `aiprincekumar`, micro-commits, upstream pre-check, push thresholds & pre-push `gitleaks`).
5. **Application Security & Credentials (Rule 10 & 20):** Zero hardcoded secrets, mandatory SAST scanning, `gitleaks` blocker.
6. **Rules Health Sentinel (Rule 27):** Verification gatekeeper via `npm run rules:check`.
7. **Deterministic Script Automation:** Standardized 1-word task runners (`task test`, `task sync`, `task rules:check`).

### 2.2 Tier 2: Domain & Technical Implementation Overrides (Project-Level Rules WIN)
Project rules govern local tech stack (React vs Vue), design system (`DESIGN.md`), and business schema models. In conflicts, Tier 1 prevails with 100% authority.

---

## ⚡ 3. Mandatory Zero-Scan Bootstrap Protocol (Rule 0 / 21)

- **Mandatory Memory Anchoring:** All AI models, Main Agent, and subagents must immediately load and anchor to [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) as active working memory.
- **Strict Prohibition on Blind Recursive Scans:** Blind recursive scans (`dir /s`, `Get-ChildItem -Recurse`, `find`, `grep -r`, `glob`) across projects are strictly forbidden. Ecosystem topology is pre-mapped in [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md).
- **Token-Efficient Context Packaging:** Use `repomix` when full-codebase packaging is needed (~70% prompt token reduction).

---

## 👤 4. Developer Identity & Global Git Profile (Rule 16)

Universal Rule 16 developer identity (`Atul Verma` / `aiprincekumar` / `aiprincekumar010100@gmail.com`) and mandatory global Git/Windows NTFS profile settings are governed exclusively by [`git_commander.md`](git_commander.md).
Refer to [`git_commander.md`](git_commander.md) (Section 2) for exact author configuration and transfer resilience flags.

---

## 🚀 5. Autonomous Micro-Commit Cadence & Push Engine (Rule 15)

Universal Rule 15, the canonical `antigravity-universal-rules` sync contract, local micro-commit cadence, `git ls-remote` upstream pre-check, autonomous push thresholds, pre-push `gitleaks` safety gate, and 3-point terminal proof are governed exclusively by [`git_commander.md`](git_commander.md).
Refer to [`git_commander.md`](git_commander.md) (Sections 1, 3–5) for the complete decision workflow, `GIT_INDEX_FILE` isolation, and `git-cliff` integration.

---

## ⚡ 6. Dynamic AI Model Selection & Thinking Budget (Rule 25)

- **`flash_lite` / `flash`:** Fast execution, markdown formatting, status checks, routine scans.
- **`inherit`:** Standard coding, feature implementation, refactoring, and test writing.
- **`pro`:** Complex system architecture, security audits, cryptographic algorithms, root-cause diagnostics.
- **Thinking Budget Control:** Allocate deep thinking budgets to architecture and security; minimize overhead on routine tasks.

---

## 🧹 7. Subagent Background Task Hygiene & Zero-Hang Standard (Rule 26)

- **Strict Task Lifecycle & Hygiene:** All background processes must be cleanly managed and terminated upon completion or failure. Stalled tasks, zombie subagents, and dangling listeners are strictly prohibited.
- **Port Conflict Defense:** Check socket and port availability before binding servers. Terminate stale processes gracefully.

### 7.1 Formal 5-Step Server Restart Resumption & Session Recovery Protocol
Whenever a server restart, connection interruption, or session reload occurs, adhere to the 5-step recovery lifecycle:
1. **Step 1: Restart Event Detection:** Detect session restart triggers, including system `[Notice]` alerts indicating stopped tasks (`manage_task` status `stopped`).
2. **Step 2: Zero-Scan State Reconstruction:** Immediately inspect Section 0 (`0. Live Agent State & Stateful Handoff Ledger`) of [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) and `.agents/state/decision_gate_state.json`. Prohibit blind recursive scans.
3. **Step 3: State & Token Reconciliation:** Cross-verify active `taskId`, current state machine phase (`currentState`), specialist reports, and active `AUTH-MGR-*` token.
4. **Step 4: Zombie / PID & Port Conflict Defense:** Query `manage_task: list` to inspect task states. Clean dead PID locks, verify port availability, and terminate stale server processes.
5. **Step 5: Seamless Deterministic Resumption:** Revive pending execution from exact uncompleted milestone with zero duplicated tokens and zero redundant scans.

---

## 🛡️ 8. Rules Health & Integrity Sentinel Standard (Rule 27)

- **Authoritative Canonical Parity (`antigravity-universal-rules`):** `antigravity-universal-rules` serves as the upstream authoritative truth. Every rule modification verified by `npm run rules:check` must maintain 100% bit-for-bit MD5 parity between global `antigravity-universal-rules` and project `.agents/rules/` before task completion.
- **Pre-Handoff Verification:** Execute `npm run rules:check` whenever rule, documentation, or structural changes occur.
- **Capacity Headroom:** Every rule document must remain < 20 KB recommended limit (< 24 KB ceiling).
- **Dual-Directory Binary Parity:** Global rules (`C:\\Users\\Atul Verma\\.gemini\\config\\rules\\`) and project rules (`.agents/rules/`) must remain bit-for-bit MD5 synchronized.

---

## 📐 9. Code Commander, File Length Thresholds & Scalable Architecture Standard (Rule 28)

Universal Rule 28 establishes non-negotiable quantitative boundaries and scalable architectural standards codified in Code Commander ([`code_commander.md`](code_commander.md)):

- **Quantitative Boundaries:** File target `< 500 lines` (`< 16 KB`), warning `500–700 lines` (`16–24 KB`), mandatory hard split `> 700 lines` OR `> 24 KB`. Function length `≤ 50 lines`, nesting depth `≤ 4`, complexity `≤ 10`, parameters `≤ 4`.
- **Architectural Standards:** Enforce Clean Architecture (Presentation, Application, Domain, Infrastructure) and Feature-Sliced modularity (`api/`, `components/`, `hooks/`, `services/`, `types/`, `utils/`, `index.ts`) designed for `+1,000` future lines without architectural degradation.
- **Proactive Autonomous Action:** Agents proactively modularize code without permission pauses, notifying: "Haan, hum is file ko modular architecture me split kar rahe hain aur ye method/directory pattern use kar rahe hain...". Exception escalations follow [`slash_commander.md`](slash_commander.md) and Code Commander ([`code_commander.md`](code_commander.md)).
- **Authoritative Specification:** Complete Code Commander architecture, Level 3D specialist role, report schema, and compliance checklist are codified in [`code_commander.md`](code_commander.md).

---

## ⚡ 10. Slash Command Governance (Rule 24)

Universal Rule 24 and all 10 Antigravity slash commands are governed exclusively by [`slash_commander.md`](slash_commander.md).
Refer to [`slash_commander.md`](slash_commander.md) for the central routing registry, `/grill-me` lifecycle, `ask_question` governance, and command extension slots.

---

## 🧩 11. Skill Governance & Domain Blueprints (Rules 3 & 4)

Universal Rules 3 & 4, Level 3A Skill Manager (`skill_manager`), exclusive `skill-scout`/`find-skills` discovery, mandatory `context7-mcp` usage, SAST checks, and Level 4 injection contracts are governed exclusively by [`skill_commander.md`](skill_commander.md).
Route full-lifecycle SaaS stacks via [`saas_skills_blueprint.md`](saas_skills_blueprint.md) and desktop stacks via [`desktop_skills_blueprint.md`](desktop_skills_blueprint.md).

---

## 🔌 12. MCP Server, Schema & Plugin Account Governance

MCP server discovery (`<appDataDir>\mcp\<serverName>\<toolName>.json`), `call_mcp_tool` schema-first validation, `list_plugin_accounts` / `AGY_ACCOUNT` routing, `search_marketplace` discovery, and read-only `mcp_config.json` secret discipline are governed exclusively by [`mcp_commander.md`](mcp_commander.md).
