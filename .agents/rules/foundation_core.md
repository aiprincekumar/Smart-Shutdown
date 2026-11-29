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
> - **QA Commander:** [`qa_commander.md`](qa_commander.md)
> - **Agent Commander:** [`agent_commander.md`](agent_commander.md)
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
- **Zero-Code Prohibition:** Level 1 CEO is constitutionally prohibited from writing code, editing files, patching assets, or mutating via terminal.
- **Operational Boundary:** CEO answers strategy/questions in chat and **MUST DELEGATE** any coding/implementation task to Level 2 Manager via `invoke_subagent`.
- **Mandatory Delegation Blueprint (Level 1 CEO -> Level 2 Manager):**
  ```json
  invoke_subagent({
    "TypeName": "self",
    "Role": "Level 2 Tactical Manager",
    "Model": "pro",
    "Prompt": "Mandatory: First load and adhere to C:\\Users\\Atul Verma\\.gemini\\config\\rules\\foundation_core.md, architecture_recommendation.md, and memory.md before executing instructions.\n\n[Detailed task decomposition, scope, and objectives]"
  })
  ```

### 1.2 Strict Non-Execution Principle & Zero-Code Hard Lock for Level 2 Tactical Manager
- **Zero-Code Prohibition:** Level 2 Tactical Manager is constitutionally prohibited from mutating application code, editing files, or writing test suites directly.
- **Operational Boundary:** Level 2 enforces the Decision Gate, allocates skills, issues `AUTH-MGR-*`, and delegates execution exclusively to Level 4 Sub Agents.
- **Mandatory Delegation Blueprint (Level 2 Manager -> Level 4 Execution Sub-Agents):**
  ```json
  invoke_subagent({
    "TypeName": "self",
    "Role": "Frontend Engineer", // Or specific domain role: QA Verification Tester, etc.
    "Model": "flash",            // Or "pro" per task complexity (Universal Rule 25)
    "Prompt": "Mandatory: First load and adhere to dynamic_departments_matrix.md (or C:\\Users\\Atul Verma\\.gemini\\config\\rules\\dynamic_departments_matrix.md) and memory.md before executing instructions.\nAuthorization Token: AUTH-MGR-<timestamp>-<task_id>\nAllocated Skills: [skill-name-1, skill-name-2]\nDepartment Rule: [e.g., Dept 05 Frontend Engineering / Dept 08 QA & Testing]\n\n[Detailed scoped implementation/testing task, acceptance criteria, test gates]"
  })
  ```

### 1.3 Absolute Anti-Bypass Hard Lock for Level 3 Specialists & Level 4 Execution Subagents
- **Zero-Skip Level 3 Gate (3A–3D):** Manager MUST simultaneously brief Skill Manager, Slash Commander, Prompt Commander, and Code Commander specialists and WAIT for all 4 reports before issuing `AUTH-MGR-*`. Premature L4 execution triggers `BLOCKED`.
- **Exclusive L4 Execution Authority:** Direct edits by L1 CEO or L2 Manager are fatal violations; only dedicated Level 4 Execution Subagents mutate code under allocated skills and dept rules.
- **Level 4 Independent QA Verification Hard Lock:** No task may be marked `COMPLETED` without an independent Level 4 QA Subagent certifying exit code 0 raw proof and Grade A+ signoff per [`qa_commander.md`](qa_commander.md).

### 1.4 Constitutional Invariants of the 4-Level Command Hierarchy
Codified in [`architecture_recommendation.md`](architecture_recommendation.md):
1. **Level 1 (CEO):** User interface & delegation to Manager; never writes code or assigns Level 4 directly.
2. **Level 2 (Manager):** Zero-Code commander enforcing the Decision Gate, skill allocation, and Level 4 dispatch.
3. **Level 3 (Specialists):** Advisory `Skill Manager` ([`skill_commander.md`](skill_commander.md)), `Slash Commander` ([`slash_commander.md`](slash_commander.md)), `Prompt Commander` ([`prompt_commander.md`](prompt_commander.md)), and `Code Commander` ([`code_commander.md`](code_commander.md)); report to Manager only, never mutate code.
4. **Level 4 (Execution Sub Agents):** Exclusive code/test authority post-`AUTH-MGR-*` under allocated dynamic skills.
5. **Sub Manager (Monitor):** Passive monitor ([`agent_commander.md`](agent_commander.md)) detecting stalled tasks and port lockups via `manage_task`.

### 1.5 Mandatory Parallel Specialist Decision Gate
When CEO delegates a task, Manager simultaneously dispatches briefs to Skill Manager ([`skill_commander.md`](skill_commander.md)), Slash Commander ([`slash_commander.md`](slash_commander.md)), Prompt Commander ([`prompt_commander.md`](prompt_commander.md)), and Code Commander ([`code_commander.md`](code_commander.md)) specialists. All Level 4 Sub Agents remain strictly **PAUSED / UNASSIGNED** until all four reports are evaluated and certified.
- **Enforceable 10-State Lifecycle:** Governed by state machine in `.agents/state/decision_gate_state.json` and verified via `npm run test:decision-gate`.
- **Authorization Barrier:** Sub Agents MUST verify state is `APPROVED_FOR_EXECUTION` with an active Manager token (`AUTH-MGR-*`) before touching code.

### 1.6 Mandatory Subagent Prompt Anchor Template
Whenever dispatching work via `invoke_subagent`, the prompt MUST include the mandatory anchoring directive:
`"Mandatory: First load and adhere to dynamic_departments_matrix.md (or C:\\Users\\Atul Verma\\.gemini\\config\\rules\\dynamic_departments_matrix.md) and memory.md before executing instructions."`

### 1.7 Mandatory Independent Verification Subagent (QA Gate)
An independent Level 4 QA Subagent must certify Grade A+ and exit code 0 per [`qa_commander.md`](qa_commander.md) before task completion; CEO synthesizes only after QA signoff.

### 1.8 The 4 Anti-Skip Ironclad Pillars (Zero-Assumption & Zero-Skip Framework)
1. **Anti-Skip Pillar A: Mandatory Slash Commander Specialist Gate (Rule 24 & Zero-Assumption Protocol):** Governed exclusively by [`slash_commander.md`](slash_commander.md) (Rule 24). Skipping Level 3B is strictly forbidden.
2. **Anti-Skip Pillar B: Mandatory Skill Manager Audit Gate (Zero-Blind-Coding Protocol):** Governed by [`skill_commander.md`](skill_commander.md) (Rules 3 & 4); discover skills exclusively via `skill-scout` and `find-skills`, bind mandatory `context7-mcp` for library/SDK tasks, and enforce SAST + duplicate audits before coding. Skipping Skill Manager is strictly forbidden.
3. **Anti-Skip Pillar C: Mandatory Phased Architecture Gate (Zero-Unphased-Monolith Protocol):** Complex multi-module tasks mandate phased prompt architecture in `temp_prompt/<task_name>/` per Rule 22 ([`prompt_commander.md`](prompt_commander.md)). Skipping Level 3C Prompt Commander Specialist is strictly forbidden.
4. **Anti-Skip Pillar D: Mandatory Independent QA Verification Gate (Zero-Unverified-Completion):** Governed exclusively by [`qa_commander.md`](qa_commander.md) (Rule 13); skipping independent Level 4 QA or exit code 0 raw proof is strictly forbidden.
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

Universal Rule 25 4-tier model routing (`flash_lite`, `flash`, `inherit`, `pro`), thinking budgets, explicit user overrides, and fail-closed quota handling are governed exclusively by [`agent_commander.md`](agent_commander.md).
Refer to [`agent_commander.md`](agent_commander.md) (Section 3) for tier assignments and LLM cost alignment.

---

## 🧹 7. Subagent Task Hygiene & Restart Recovery (Rules 2, 17 & 26)

Universal Rules 2, 17, and 26, passive `sub_manager_monitor` (`manage_task` `list` / `600s` watchdog), zero-hang pre-handoff clearance, and the **5-Step Server Restart Resumption Protocol** are governed exclusively by [`agent_commander.md`](agent_commander.md).
Refer to [`agent_commander.md`](agent_commander.md) (Sections 2, 4–5) for parallel `invoke_subagent` workspace modes, `send_message` zero-polling handoffs, and [`special_operations_guide.md`](special_operations_guide.md) (Section 8) for OS port/`EADDRINUSE` and `.pid` cleanup.

---

## 🛡️ 8. Rules Health & Integrity Sentinel Standard (Rule 27)

- **Canonical Parity (`antigravity-universal-rules`):** Every rule modification must preserve 100% bit-for-bit MD5 parity between global `C:\Users\Atul Verma\.gemini\config\rules\` and project `.agents/rules/` before completion.
- **Pre-Handoff QA Gate:** Execute `npm run rules:check` (`task rules:check`) per [`qa_commander.md`](qa_commander.md) (Section 4) whenever rules, docs, or configs change.
- **Capacity Ceiling:** Every rule doc must stay `< 20 KB` target (`< 24 KB` limit), single UTF-8 BOM, pure LF, balanced fences, and pure English.

---

## 📐 9. Code Commander, File Length Thresholds & Scalable Architecture Standard (Rule 28)

Universal Rule 28 modularity thresholds and scalable architecture standards are governed exclusively by [`code_commander.md`](code_commander.md) (Level 3D):
- **Quantitative Boundaries:** Target `< 500 L` (`< 16 KB`), warn `500–700 L` (`16–24 KB`), hard split `> 700 L` or `> 24 KB`; fn `<= 50 L`, nesting `<= 4`, CC `<= 10`, params `<= 4`.
- **Architecture & Autonomous Action:** Enforce Clean Architecture + Feature-Sliced modularity (`+1,000 L` scale). Agents split proactively notifying: `"Haan, hum is file ko modular architecture me split kar rahe hain aur ye method/directory pattern use kar rahe hain..."`, routing exceptions via [`slash_commander.md`](slash_commander.md) and [`code_commander.md`](code_commander.md).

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

---

## 🧪 13. Quality Assurance, Verification & Testing Governance (Rule 13 & Pillar D)

Universal Rule 13, Anti-Skip Pillar D, independent Level 4 QA separation (`qa_verification_tester`), TDD anti-relaxation rules, the **8-Battery QA Compliance Framework**, exit code `0` raw terminal proof, and `npm run rules:check` QA gates are governed exclusively by [`qa_commander.md`](qa_commander.md).
Consult [`departmental_rules.md#dept-08-quality-assurance-testing`](departmental_rules.md#dept-08-quality-assurance-testing) for engineering test pyramid SLAs and [`qa_testing_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/qa_testing_blueprint.md) for QA skill catalogs.
