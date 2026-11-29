# Slash Commander Architecture & Command Governance

> **Universal Slash Command SSOT (Rule 24 & Command Governance):**
> - **Core & Hierarchy:** [`foundation_core.md`](foundation_core.md) | [`architecture_recommendation.md`](architecture_recommendation.md)
> - **Navigation & Index:** [`master_rules_navigator.md`](master_rules_navigator.md) | [`universal_rules.md`](universal_rules.md)
> - **8-Commander Peers:** [`skill_commander.md`](skill_commander.md) (`3A`) | [`prompt_commander.md`](prompt_commander.md) (`3C`) | [`code_commander.md`](code_commander.md) (`3D`) | [`git_commander.md`](git_commander.md) (`VCS`) | [`mcp_commander.md`](mcp_commander.md) (`MCP`) | [`qa_commander.md`](qa_commander.md) (`QA`) | [`agent_commander.md`](agent_commander.md) (`Runtime`)
> - **Depts & Ops:** [`departmental_rules.md`](departmental_rules.md) | [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) | [`special_operations_guide.md`](special_operations_guide.md)
> - **Memory & Dev:** [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) | Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com` / [GitHub](https://github.com/aiprincekumar))

---

## 🧭 1. Executive SSOT Mandate & Hierarchy Alignment

`slash_commander.md` is the **Tier-1 Single Source of Truth (SSOT)** for **Rule 24** and all **10 Antigravity Slash Commands** across L1 CEO, L2 Manager, L3 (`3A`–`3D`), L4 Subagents, and Sub Manager. Sibling rules link here without repeating inline specs.

```mermaid
flowchart TD
  Usr["User"] -->|Cmd| CEO["L1 CEO (Zero Code)"]
  CEO -->|/grill-me| Grill["CEO ask_question"]
  CEO -->|/browser| Web["browser (flash)"]
  CEO -->|/swarm| Swarm["Swarm Coordinator"]
  CEO -->|/plan /teamwork /boost /goal| Mgr["L2 Manager (Zero Code)"]
  subgraph Gate ["Specialist Decision Gate"]
    Mgr --> L3A["3A Skill"]
    Mgr --> L3B["3B Slash Commander"]
    Mgr --> L3C["3C Prompt Commander"]
    Mgr --> L3D["3D Code Commander"]
  end
  L3A & L3B & L3C & L3D --> Bar{"Barrier (AUTH-MGR-*)"}
  Bar -->|Clarify| CEO
  Bar -->|Token| L4["L4 Exec & QA"]
```

---

## 📋 2. Central Registry & Routing Table (All 10 Slash Commands)

| Command | Activation | Owner | Key Tools / Skills | Anchor | Slot |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`/grill-me`** | Default | L3B -> Mgr -> CEO | `ask_question`, `interview-me`, `git ls-remote` | Rule 24 / Pillar A | `DEEP_SPEC_ACTIVE` |
| **`/plan`** | On-Demand | L3C Prompt Commander | `temp_prompt/`, `phase-prompt-architect` | Rule 22 / Pillar C | `EXTENSION_SLOT_READY` |
| **`/teamwork`** | Per-Task | L1 -> L2 -> L4 | `invoke_subagent`, `team-agent-orchestration`, [`agent_commander.md`](agent_commander.md) | Rule 1, 2, 24 | `EXTENSION_SLOT_READY` |
| **`/swarm`** | Explicit Only | Swarm Coordinator | `swarm`, `swarm_pane`, `swarm_monitor` | Explicit Guard | `EXTENSION_SLOT_READY` |
| **`/boost`** | Complex | L1 -> L2 (`pro`) | `Model: "pro"`, `3C`+`3D`, [`qa_commander.md`](qa_commander.md) | Rule 25 / Pillar D | `EXTENSION_SLOT_READY` |
| **`/browser`** | Web UI / App | `browser` (`flash`) | `invoke_subagent`, `BROWSER_HOST_FACTS` | Subagent Mandate | `EXTENSION_SLOT_READY` |
| **`/goal`** | Long-Run | L1 -> L2 + Monitor | `continuous-agent-loop`, `manage_task`, [`agent_commander.md`](agent_commander.md), [`qa_commander.md`](qa_commander.md) | Rule 1, 26 | `EXTENSION_SLOT_READY` |
| **`/compact`** | Phase End | Session + Sentinel | `strategic-compact`, `memory-sync-sentinel` | Rule 23 | `EXTENSION_SLOT_READY` |
| **`/schedule`** | Cron / Timer | Scheduler + SubMgr | `schedule`, `manage_task`, [`agent_commander.md`](agent_commander.md) | Rule 26 | `EXTENSION_SLOT_READY` |
| **`/learn`** | Post-Fix | L2 -> L3A / Dept 07 | `rules-distill`, `npm run rules:check` | Rule 6, 27 | `EXTENSION_SLOT_READY` |

**Routing Invariants:**
- Explicit `/swarm` or active swarm only; never start/inspect `swarm` unprompted.
- Skipping L3B Slash Commander Specialist (`/grill-me` / Pillar A) trips `09 BLOCKED`.
- Route live/localhost web UI to `invoke_subagent(TypeName="browser", Model="flash")`; ban `curl`/`wget`/`ps`/`lsof`/`netstat`/`python` UI scraping.
- Ban shell `sleep` for `/schedule`; use `schedule` + `manage_task`.
- Under `/plan`, `/teamwork`, `/boost`, `/goal`, L1/L2 obey Zero-Code Locks; only L4 edits post-`AUTH-MGR-*`.

---

## 🔍 3. Deep Architecture: `/grill-me` (Rule 24, Level 3B & Pillar A)

### 3.1 Dual Activation & Unidirectional Routing
1. **CEO Pre-Delegation Interview (`interview-me`):** Fires on `/grill-me` (`"interview me"`, `"grill me"`, `"stress-test my thinking"`) or underspecified prompts. Open with `HYPOTHESIS` + `CONFIDENCE` (`0–100%`, gaps if `< 70%`). Ask focused questions with best guesses for **Outcome**, **User**, **Constraints**, **Explicit Non-Goals (Out-of-Scope)**, and **Verification Gate**; probe *"What would you actually want if you didn't have to justify it?"* on buzzwords (`"scalable"`, `"clean"`). Standalone `/grill-me` ends on confirmed restate (`spec-driven-development`); build asks delegate to L2 Manager.
2. **Mandatory `Level 3B: Slash Commander Specialist`:** Enforces **Anti-Skip Pillar A (Mandatory Slash Commander Specialist Gate / Rule 24 & Zero-Assumption Protocol)**. Manager briefs `3A`–`3D` in parallel and locks L4 until all 4 reports clear.
3. **Isolation:** `Level 3B` NEVER mutates files, dispatches L4, calls `ask_question`, or contacts CEO/User directly:

```mermaid
sequenceDiagram
  autonumber
  participant L3B as "Level 3B: Slash Commander"
  participant MGR as "Level 2: Manager"
  participant CEO as "Level 1: CEO"
  participant USR as "User"
  participant L4 as "Level 4: Subagents"
  L3B->>MGR: send_message (Governance Report)
  alt Clarification Required
    MGR->>MGR: State 06 WAITING_FOR_USER_CLARIFICATION (L4 Locked)
    MGR->>CEO: Escalate Options
    CEO->>USR: ask_question (Recommended First)
    USR-->>CEO: Choice
    CEO-->>MGR: Relay Answers
    MGR->>MGR: resolveUserClarification -> State 05
  else 95%+ Verified
    MGR->>MGR: State 05 READY_FOR_MANAGER_DECISION
  end
  MGR->>MGR: AUTH-MGR-* -> State 07 APPROVED_FOR_EXECUTION
  MGR->>L4: invoke_subagent (Skills + Token)
```

### 3.2 Trigger vs. Authorized Bypass Matrix

| Condition / Context | Route | Mandate |
| :--- | :--- | :--- |
| Unclear Outcome, Constraints, Out-of-Scope, or Test Gate | **Trigger** | Run CEO interview or set `clarificationRequired: true`. |
| Architecture forks, destructive ops, or unclear Git remote | **Trigger** | Surface choices via `ask_question` pre-mutation. |
| Explicit `/grill-me`, `"interview me"`, `"stress-test my thinking"` | **Trigger** | Run `interview-me` until confirmed restate. |
| Single-spot mechanical fixes or pure read-only Q&A | **Bypass** | Act/reply cleanly; L3B clears without prompt. |
| Speed override (`"just do it"`) or `>= 95%` (`memory.md` + reads) | **Bypass** | Skip prompts; advance straight to `State 05`. |
| Non-interactive Level 4 Subagents | **Bypass** | NEVER call `ask_question`; report blockers to Manager. |

### 3.3 `ask_question` Payload & `(Recommended)` Contract
- **Explore First (Zero-Scan):** Inspect `memory.md` + targeted reads first; ban `dir /s`, `find`, `grep -r`.
- **Schema:**
  ```json
  {"questions":[{"question":"Trade-off choice","options":["(Recommended) Option A - rationale","Option B - rationale"],"is_multi_select":false}]}
  ```
- **Contract:** Put recommended option **FIRST** prefixed strictly `"(Recommended) "`; omit numbering (`1.`, `A)`), `'Other'`, and `'select all that apply'`; attach concise rationale (`interview-me`); **ban `ask_question` on trivial yes/no checks** (plain text if needed, else act via Rule 7).

### 3.4 Zero-Interruption UX Rules (Rules 7, 15 & 28)
- **Rule 15 Git Operations ([`git_commander.md`](git_commander.md)):** NEVER interrupt via `ask_question` for routine local micro-commits (`"Haan, local me commit ho chuka hai [hash/message]"`), `git ls-remote` upstream checks, or deterministic single-remote pushes governed by [`git_commander.md`](git_commander.md); escalate **ONLY** if target remote/branch is ambiguous or `gitleaks` fails.
- **Rule 7 & 28 Modularity Splits ([`code_commander.md`](code_commander.md)):** NEVER interrupt via `ask_question` for safe checks or routine Rule 28 splits (`"Haan, hum is file ko modular architecture me split kar rahe hain..."`). Escalate Rule 28 splits **ONLY** on: (1) mutually exclusive architectures, (2) public API breaks, or (3) new dependency/framework migrations.

### 3.5 95% Confidence Stop, Restate & State Machine Contract
- **95% Stop & Restate:** Stop once able to predict the next 3 user reactions. Restate **Outcome**, **Constraints**, **Out-of-Scope**, and **Verification Gate** for `"yes"`. Narrow hollow `"whatever you think"` / `"sounds good"` replies on real forks to 2 choices; ask missing foundations if stalled.
- **State Machine (`gate-state-validator.js`):** L3B submits governance report (runtime API `submitGrillMeReport({ report, clarificationRequired, questions, status, error })`): `03 SLASH_COMMANDER_COMPLETED` (backward-compatible runtime alias: `GRILL_ME_COMPLETED`) -> `04 WAITING_FOR_BOTH_REPORTS` -> `06 WAITING_FOR_USER_CLARIFICATION` (clarification/Strategy B-C; L4 locked) OR `05 READY_FOR_MANAGER_DECISION` -> `resolveUserClarification` -> `05` -> `07 APPROVED_FOR_EXECUTION` (`AUTH-MGR-*`). Missing/invalid `report`, error status, or skipping L3B trips `09 BLOCKED`.

---

## 🧩 4. Standardized Extension Slot Architecture & Rule 28 Split Rules

Every Section 5 slot uses a **6-field schema**: (1) `Status` (`EXTENSION_SLOT_READY` / `DEEP_SPEC_ACTIVE`), (2) `Hierarchy Owner & Gate`, (3) `Tools & Skills`, (4) `Guardrails & Pre-Conditions`, (5) `Execution Contract`, (6) `Rule 28 Split Trigger`.

**Outgrowth Policy:** Keep slots `<= 25 L`. Promote inline to `DEEP_SPEC_ACTIVE` only while file `< 500 L` & `< 16 KB` (`< 20,480 B` Rule 27). Beyond **40 L/slot** or near **500 L / 16 KB**, extract to `config/skills/<cmd>-*/SKILL.md` or `config/rules/<CMD>_ARCHITECTURE.md`, leave a pointer here, update `universal_rules.md`/`memory.md`, and pass `npm run rules:check`.

---

## ⚙️ 5. Structured Extension Slots (Remaining 9 Commands)

### 5.1 /plan
- **Status:** `EXTENSION_SLOT_READY`
- **Hierarchy Owner & Gate:** L3C `prompt_generation_specialist` (Rule 22) in Gate.
- **Tools & Skills:** `prompt_commander.md`, `planning-and-task-breakdown`, `phase-prompt-architect`, `temp_prompt/<task>/`.
- **Guardrails & Pre-Conditions:** Set `PROMPT_FILES_REQUIRED`; lock L4 while drafting; pick Strategy A (`1.0`), B (`0.8`), or C (`0.3-0.5`).
- **Execution Contract:** Author `INDEX.md` (7-col matrix), `SUMMARY.md`, `PRD.md`, `TRD.md`, `phase_XX_*.md`; prune post-QA Grade A+.
- **Rule 28 Split Trigger:** > 40 L -> `prompt_commander.md` / `phase-prompt-architect/SKILL.md`.

### 5.2 /teamwork
- **Status:** `EXTENSION_SLOT_READY`
- **Hierarchy Owner & Gate:** L1 CEO -> L2 Manager -> Gate (`3A`–`3D`) -> L4.
- **Tools & Skills:** `invoke_subagent`, `send_message`, `team-agent-orchestration`, `parallel-execution-optimizer`, `dynamic_departments_matrix.md`.
- **Guardrails & Pre-Conditions:** Enforce L1/L2 Zero-Code Locks, Zero-Skip L3, `AUTH-MGR-*`, independent QA Exit 0.
- **Execution Contract:** Run parallel L4 bursts ([`agent_commander.md`](agent_commander.md)); monitor via `manage_task: list`; sync `memory.md` (Rule 23).
- **Rule 28 Split Trigger:** > 40 L -> `architecture_recommendation.md` / `team-agent-orchestration/SKILL.md`.

### 5.3 /swarm
- **Status:** `EXTENSION_SLOT_READY`
- **Hierarchy Owner & Gate:** Swarm Coordinator + Workers (`narrator`/`monitor`).
- **Tools & Skills:** `swarm` (`status`/`models`/`add`/`model`/`kill`/`title`), `post_message`, `read_board`, `swarm_wait`, `swarm_pane`, `swarm_monitor`.
- **Guardrails & Pre-Conditions:** **EXPLICIT USER ONLY** — never unprompted; load `swarm_pane` pre-`add`; `workspace: "share"`/`"branch"` writers (`inherit` readers); push only if asked; board tools +1 turn post-`add`.
- **Execution Contract:** Role-name workers, full cold-start briefs, cite `#seq`, `open_board`, `[done]`, land pre-`kill`.
- **Rule 28 Split Trigger:** > 40 L -> `config/rules/SWARM_ARCHITECTURE.md` / dedicated skill.

### 5.4 /boost
- **Status:** `EXTENSION_SLOT_READY`
- **Hierarchy Owner & Gate:** L1 CEO -> L2 (`Model: "pro"`) -> Gate (`3A`–`3D`).
- **Tools & Skills:** `Model: "pro"` (Rule 25), `architecture-decision-records`, `doubt-driven-development`, `security-review`.
- **Guardrails & Pre-Conditions:** High-rigor complex mode; never skip L3C/L3D audits or independent QA verification ([`qa_commander.md`](qa_commander.md)).
- **Execution Contract:** Pair deep reasoning with `3C` phases, `3D` modularity, Dept 08/10 review, `gitleaks`, Exit 0.
- **Rule 28 Split Trigger:** > 40 L -> `config/skills/boost-workflow/SKILL.md`.

### 5.5 /browser
- **Status:** `EXTENSION_SLOT_READY`
- **Hierarchy Owner & Gate:** Dedicated `browser` Subagent (`Model: "flash"`).
- **Tools & Skills:** `invoke_subagent(TypeName="browser", Model="flash")`, `send_message`, `BROWSER_HOST_FACTS`, `browser_sandbox/`.
- **Guardrails & Pre-Conditions:** Route live/JS/localhost UI here; ban `curl`/`wget`/`ps`/`lsof`/`netstat`/`python`; stage `<ArtifactDir>/browser_sandbox/uploads/` & `references/`; ban abuse/CAPTCHA bypass.
- **Execution Contract:** Resume via `send_message` on same flow/login; leave idle (no `kill`); cite `BROWSER_HOST_FACTS` only. Route `chrome_devtools` MCP DevTools/heap audits via [`mcp_commander.md`](mcp_commander.md) (`/browser` owns live UI).
- **Rule 28 Split Trigger:** > 40 L -> `config/skills/browser-qa/SKILL.md`.

### 5.6 /goal
- **Status:** `EXTENSION_SLOT_READY`
- **Hierarchy Owner & Gate:** L1 CEO -> L2 -> L4 + Sub Manager.
- **Tools & Skills:** `continuous-agent-loop`, `ralphinho-rfc-pipeline`, `verification-loop`, `manage_task`, `memory.md`.
- **Guardrails & Pre-Conditions:** Long-horizon mode; checkpoint `memory.md` Sec 0 (Rule 23); halt identical-error loops; obey Rule 26 ([`agent_commander.md`](agent_commander.md)).
- **Execution Contract:** Iterate milestones until independent QA ([`qa_commander.md`](qa_commander.md)) passes 100% (Exit 0) with 0 `gitleaks` leaks.
- **Rule 28 Split Trigger:** > 40 L -> `config/skills/continuous-agent-loop/SKILL.md`.

### 5.7 /compact
- **Status:** `EXTENSION_SLOT_READY`
- **Hierarchy Owner & Gate:** Context Manager + `memory_sync_sentinel` (Rule 23).
- **Tools & Skills:** `strategic-compact`, `memory-sync-sentinel`, `memory.md` Sec 0, `.agents/state/decision_gate_state.json`.
- **Guardrails & Pre-Conditions:** **Persist to disk BEFORE compacting** (`memory.md` Sec 0, `INDEX.md`, plans); never compact mid-edit.
- **Execution Contract:** Compact at phase shifts (Research -> Plan -> Implement -> Verify -> Release) with handoff notes.
- **Rule 28 Split Trigger:** > 40 L -> `config/skills/strategic-compact/SKILL.md`.

### 5.8 /schedule
- **Status:** `EXTENSION_SLOT_READY`
- **Hierarchy Owner & Gate:** Scheduler + Sub Manager (Rule 26).
- **Tools & Skills:** `schedule` (`DurationSeconds`, `CronExpression`, `IsDaemon`, `ExactTiming`, `TimerCondition`), `manage_task` (`list`/`status`/`kill`) per [`agent_commander.md`](agent_commander.md).
- **Guardrails & Pre-Conditions:** Ban shell `sleep`; default `ExactTiming: false`; `IsDaemon: true` standing crons only; kill done timers.
- **Execution Contract:** Register timer/cron, end turn reactively (0 polling), handle `Prompt`, audit `manage_task: list`.
- **Rule 28 Split Trigger:** > 40 L -> `config/rules/SCHEDULER_ARCHITECTURE.md`.

### 5.9 /learn
- **Status:** `EXTENSION_SLOT_READY`
- **Hierarchy Owner & Gate:** L2 -> L3A Skill Manager / Dept 07 Docs.
- **Tools & Skills:** `rules-distill`, `continuous-learning-v2`, `memory-sync-sentinel`, `npm run rules:check`, `gitleaks`.
- **Guardrails & Pre-Conditions:** 3-layer filter (2+ cases, actionable, violation risk); user approval pre-edit; BOM, English, `< 20 KB`.
- **Execution Contract:** Distill lessons (`What` in rules, `How` in skills), pass `npm run rules:check`, Rule 15 sync ([`git_commander.md`](git_commander.md)).
- **Rule 28 Split Trigger:** > 40 L -> `config/skills/rules-distill/SKILL.md`.

---

## ✅ 6. Verification & Compliance Checklist

- [ ] **Encoding & Size:** Single UTF-8 BOM (`0xEF, 0xBB, 0xBF`, `DoubleBOM=False`), LF (`CRLF=0`), `< 500 L`, `< 16 KB` optimal (`< 20 KB` Rule 27).
- [ ] **Syntax & Purity:** Pure English (`0` Devanagari), even triple-backtick fences, quoted Mermaid `id["..."]` (0 HTML), underscored tools (`ask_question`, `invoke_subagent`, `send_message`, `manage_task`).
- [ ] **SSOT Parity:** 10 cmds (Sec 2), `/grill-me` (Sec 3), 6-field schema (Sec 4), 9 `EXTENSION_SLOT_READY` slots (Sec 5), valid links, `0` `gitleaks`, `npm run rules:check` ([`qa_commander.md`](qa_commander.md)).
