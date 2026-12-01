# Enterprise Architecture & Rules Navigator

> **Core & Nav:** [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) | [`foundation_core.md`](foundation_core.md) | [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) | [`departmental_rules.md`](departmental_rules.md) | [`universal_rules.md`](universal_rules.md)
> **8-Commanders:** [`skill_commander.md`](skill_commander.md) | [`slash_commander.md`](slash_commander.md) | [`prompt_commander.md`](prompt_commander.md) | [`code_commander.md`](code_commander.md) | [`changes_commander.md`](changes_commander.md) | [`mcp_commander.md`](mcp_commander.md) | [`qa_commander.md`](qa_commander.md) | [`agent_commander.md`](agent_commander.md)
> **Blueprints (Archive):** [`saas_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/saas_skills_blueprint.md) | [`desktop_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/desktop_skills_blueprint.md)
> **Dev:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com` / [GitHub](https://github.com/aiprincekumar))

---

## 🧭 1. Enterprise Departmental Architecture Overview

Antigravity enforces the **4-Level Command Hierarchy** ([`foundation_core.md`](foundation_core.md)) and **8-Commander Tier-1 SSOT Suite**:
- **L1 CEO & L2 Manager:** Zero-Code Hard Lock; L1 delegates solely to L2; L2 enforces the Zero-Skip 4-Specialist Gate before issuing `AUTH-MGR-*` and dispatching L4.
- **L3 & Tier-1 SSOTs:** [`skill_commander.md`](skill_commander.md), [`slash_commander.md`](slash_commander.md), [`prompt_commander.md`](prompt_commander.md), [`code_commander.md`](code_commander.md), [`changes_commander.md`](changes_commander.md), [`mcp_commander.md`](mcp_commander.md), [`qa_commander.md`](qa_commander.md), [`agent_commander.md`](agent_commander.md).
- **L4 & Sub Manager:** Sole code authority across 14 depts ([`departmental_rules.md`](departmental_rules.md)), verified by independent QA and monitored via `manage_task`; 10-state `.agents/state/decision_gate_state.json` verified via `npm run test:decision-gate`.

---

## ⚖️ 2. Rule Precedence Hierarchy & Operating Boundary

Per [`foundation_core.md`](foundation_core.md):
- **Tier 1 (Universal Rules WIN):** Rule 1 L1/L2 Zero-Code & L3/L4/QA separation ([`qa_commander.md`](qa_commander.md); Rule 13/Pillar D), Agent runtime ([`agent_commander.md`](agent_commander.md); Rules 2/17/25/26), Zero-Scan `memory.md` (Rule 0/21/23), Git & Changes ([`changes_commander.md`](changes_commander.md); Rules 6/8/12/15–16/20), MCP ([`mcp_commander.md`](mcp_commander.md)), Slash Cmds ([`slash_commander.md`](slash_commander.md); Rule 24), Edit safety (Rule 10), Rule 5 Rule In Hindi ([Dept 13](departmental_rules.md#dept-13-sre-continuity-ops)), `npm run rules:check` (Rule 27).
- **Tier 2 (Project Rules WIN):** Local stack, `DESIGN.md`, and schemas within Tier 1 bounds.

---

## 🏢 3. Department Directory & Quick Routing

> **Dynamic Model & Thinking Selection (Rule 25):** AI models and thinking levels are selected dynamically at runtime based on availability and task requirements per [`agent_commander.md`](agent_commander.md).

| Department | Name | Core Scope | Dedicated Rule Document |
| :--- | :--- | :--- | :--- |
| **Foundation** | **Foundation Core** | CEO lock, Hierarchy, Gate, 10-State, Zero-Scan | [`foundation_core.md`](foundation_core.md) |
| **Dynamic Matrix** | **Dept Matrix** | 14-dept JIT skill routing | [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) |
| **Dept Rules** | **Dept Rules** | Dept 01–14 SLAs & gates | [`departmental_rules.md`](departmental_rules.md) |
| **Slash Cmds** | **Slash Cmdr** | 10 slash cmds & `/grill-me` | [`slash_commander.md`](slash_commander.md) |
| **Skill Cmdr** | **Skill Cmdr** | L3A discovery, `context7-mcp` | [`skill_commander.md`](skill_commander.md) |
| **Prompt Cmdr** | **Prompt Cmdr** | L3C `temp_prompt/` & Rule 22 | [`prompt_commander.md`](prompt_commander.md) |
| **Code Cmdr** | **Code Cmdr** | L3D Rule 28 splits & slices | [`code_commander.md`](code_commander.md) |
| **Changes Cmdr** | **Changes Cmdr** | R6, 8, 12, 15–16, 20: VCS, logs, BOM, `gitleaks`, `git-cliff` | [`changes_commander.md`](changes_commander.md) |
| **MCP Cmdr** | **MCP Cmdr** | MCP schemas, accounts, config | [`mcp_commander.md`](mcp_commander.md) |
| **QA Cmdr** | **QA Cmdr** | R13, Pillar D, 8-Battery QA | [`qa_commander.md`](qa_commander.md) |
| **Agent Cmdr** | **Agent Cmdr** | R2/17/25/26, SubMgr, port/PID, recovery | [`agent_commander.md`](agent_commander.md) |
| **SaaS Skills** | **SaaS Blueprint** | 9-phase SaaS lifecycle skills (Archive) | [`saas_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/saas_skills_blueprint.md) |
| **Desktop Skills** | **Desktop Blueprint** | 8-phase desktop & UIA E2E (Archive) | [`desktop_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/desktop_skills_blueprint.md) |
| **Dept 01** | **Product Req** | PRDs, stories, specs | [Dept 01](departmental_rules.md#dept-01-product-requirements) |
| **Dept 02** | **Solution Arch** | HLD/LLD, ADRs, Rule 28 | [Dept 02](departmental_rules.md#dept-02-solution-architecture) |
| **Dept 03** | **Data & DBA** | 3NF schemas, indexes, migrations | [Dept 03](departmental_rules.md#dept-03-data-architecture-dba) |
| **Dept 04** | **UI/UX Design** | `DESIGN.md`, tokens, A11y | [Dept 04](departmental_rules.md#dept-04-ui-ux-design-system) |
| **Dept 05** | **Frontend Eng** | React/Vue/Vite, state, canvas | [Dept 05](departmental_rules.md#dept-05-frontend-engineering) |
| **Dept 06** | **Backend & API** | REST/GraphQL, auth, queues | [Dept 06](departmental_rules.md#dept-06-backend-api-engineering) |
| **Dept 07** | **Tech Docs** | OpenAPI specs, runbooks | [Dept 07](departmental_rules.md#dept-07-technical-documentation) |
| **Dept 08** | **QA & Testing** | Unit, Playwright E2E, TDD | [Dept 08](departmental_rules.md#dept-08-quality-assurance-testing) |
| **Dept 09** | **Web Vitals** | CWV, heap, bundles | [Dept 09](departmental_rules.md#dept-09-performance-web-vitals) |
| **Dept 10** | **AppSec** | OWASP Top 10, SAST, secrets | [Dept 10](departmental_rules.md#dept-10-appsec-infosec) |
| **Dept 11** | **Legal & IP** | SPDX, licenses, GDPR/HIPAA | [Dept 11](departmental_rules.md#dept-11-legal-license-compliance) |
| **Dept 12** | **DevOps** | CI/CD, builds, SemVer | [Dept 12](departmental_rules.md#dept-12-devops-build-release) |
| **Dept 13** | **SRE & Continuity** | Rule In Hindi, memory sync, DR, SubMgr | [Dept 13](departmental_rules.md#dept-13-sre-continuity-ops) |
| **Dept 14** | **Telemetry** | OTel, JSON logs, flags | [Dept 14](departmental_rules.md#dept-14-telemetry-flags) |

---

## 🔀 4. Task-Driven Routing Decision Matrix

- **Feature:** Dept 01 -> Dept 02 -> Dept 03/04 -> Dept 05/06 -> Dept 08 -> Dept 10 -> Dept 12 -> Dept 13.
- **Bug Fix / Refactor:** Dept 08 (Repro) -> Dept 05/06 (Fix) -> Dept 10 (Sec) -> Dept 12 (Log) -> Dept 13 (Sync).

---

## 🔄 5. Inter-Departmental Baton-Passing Lifecycle

1. **Scope & Design:** Dept 01 (PRD) -> Dept 02 (Arch) -> Dept 03 (DBA) + Dept 04 (UI/UX).
2. **Build & Verify:** Dept 05/06 (Eng) -> Dept 08 (QA) -> Dept 09 (Perf) + Dept 10 (Sec).
3. **Docs & Release:** Dept 07 (Docs) + Dept 11 (Legal) -> Dept 12 (DevOps) + Dept 13 (SRE/Sync) + Dept 14 (Telemetry).

---

## 🧑‍💼 6. Master Enterprise Roles & Subagents Roster

68 enterprise roles across 14 departments:

| Department | Scope Focus | Dedicated Subagent Roles | Playbook |
| :--- | :--- | :--- | :--- |
| **Dept 01: Product Requirements** | PRDs, stories, i18n. | `Product Scope Architect`, `Business Systems Analyst`, `Technical Product Owner`, `UX Research Analyst`, `Localization Product Analyst` | [Dept 01](departmental_rules.md#dept-01-product-requirements) |
| **Dept 02: Solution Architecture** | HLD/LLD, MADRs, Rule 28. | `System Architect`, `Integration Architect`, `Domain Architecture Specialist`, `Code Standards Architect`, `Code Modularity Architect` | [Dept 02](departmental_rules.md#dept-02-solution-architecture) |
| **Dept 03: Data Architecture & DBA** | 3NF, migrations, vectors. | `Database Administrator`, `Vector Database Specialist`, `Data Migration Specialist`, `Query Performance Tuner` | [Dept 03](departmental_rules.md#dept-03-data-architecture-dba) |
| **Dept 04: UI/UX Design System** | `DESIGN.md`, motion, A11y. | `Design System Lead`, `Visual UI Designer`, `Motion Design Specialist`, `Accessibility Specialist`, `Visual QA Specialist`, `Design Token Engineer` | [Dept 04](departmental_rules.md#dept-04-ui-ux-design-system) |
| **Dept 05: Frontend Engineering** | React/Vue, state, Three.js. | `Frontend Engineer`, `Frontend State Architect`, `Canvas Motion Specialist`, `Responsive Web Specialist`, `Mobile Native Specialist`, `Micro-Frontend Architect` | [Dept 05](departmental_rules.md#dept-05-frontend-engineering) |
| **Dept 06: Backend & API Engineering** | APIs, OAuth2, Redis, queues. | `Backend API Engineer`, `Distributed Systems Engineer`, `Backend Security Engineer`, `Queue Systems Specialist`, `AI Integration Engineer`, `Real-time Systems Specialist` | [Dept 06](departmental_rules.md#dept-06-backend-api-engineering) |
| **Dept 07: Technical Documentation** | OpenAPI, Swagger, runbooks. | `Technical Documentation Writer`, `API Specification Specialist`, `Developer Experience Engineer`, `ADR Documentation Specialist` | [Dept 07](departmental_rules.md#dept-07-technical-documentation) |
| **Dept 08: Quality Assurance & Testing** | TDD, Playwright, k6, DAST. | `Automation Test Engineer`, `E2E QA Engineer`, `Load Test Engineer`, `Exploratory QA Specialist`, `DAST Security QA Engineer` | [Dept 08](departmental_rules.md#dept-08-quality-assurance-testing) |
| **Dept 09: Performance & Web Vitals** | CWV, heap, bundles. | `Web Vitals Engineer`, `Memory Leak Specialist`, `Bundle Optimization Engineer`, `Latency Optimization Engineer` | [Dept 09](departmental_rules.md#dept-09-performance-web-vitals) |
| **Dept 10: AppSec & InfoSec** | SAST, OWASP, `gitleaks`. | `AppSec Engineer`, `Penetration Tester`, `Secrets Governance Officer`, `Cloud Security Auditor` | [Dept 10](departmental_rules.md#dept-10-appsec-infosec) |
| **Dept 11: Legal & License Compliance** | Licenses, SPDX, PII. | `Open Source License Auditor`, `Data Privacy Officer`, `IP Compliance Specialist`, `Regulatory Compliance Specialist` | [Dept 11](departmental_rules.md#dept-11-legal-license-compliance) |
| **Dept 12: DevOps, Build & Release** | CI/CD, builds, SemVer. | `CI/CD Pipeline Engineer`, `Build Systems Engineer`, `Release Manager`, `Containerization Specialist` | [Dept 12](departmental_rules.md#dept-12-devops-build-release) |
| **Dept 13: SRE & Continuity Ops** | R5 Hindi, DR, R23 sync, SubMgr. | `Continuity & Failover Specialist`, `Site Reliability Engineer`, `Disaster Recovery Specialist`, `Memory Sentinel`, `FinOps Cost Specialist`, `Chaos Resilience Specialist`, `Rule In Hindi Specialist` | [Dept 13](departmental_rules.md#dept-13-sre-continuity-ops) |
| **Dept 14: Telemetry & Flags** | OTel, traces, flags, RCA. | `Telemetry Engineer`, `Feature Flag Manager`, `Metrics Dashboard Specialist`, `Incident Commander` | [Dept 14](departmental_rules.md#dept-14-telemetry-flags) |

---

## 🛡️ 7. Universal Compliance Checklist for All Agents

- [ ] **Memory:** Sync [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) continuously (Rule 23).
- [ ] **Zero-Scan:** Zero blind recursive scans (`dir /s`, `find`) (Rule 0/21).
- [ ] **Skills:** Follow assigned departmental JIT skill bindings.
- [ ] **QA:** `npm run build` & `npm test` pass (`exit 0`) via independent QA ([`qa_commander.md`](qa_commander.md); Rule 13/Pillar D).
- [ ] **Security:** Zero hardcoded secrets or injection bugs (Rule 10).
- [ ] **Logs:** 5-tier entry in `changes_log/` (Rule 6; [`changes_commander.md`](changes_commander.md)).
- [ ] **Rules Sentinel:** Run `npm run rules:check` for links, purity, and MD5 parity (Rule 27).

---

## 📑 8. Canonical Universal Rules Directory (Rules 0–28 Index)

| Rule | Title | Domain | SSOT |
| :--- | :--- | :--- | :--- |
| **Rule 0** | Zero-Scan Bootstrap | Arch | [`foundation_core.md`](foundation_core.md) |
| **Rule 1** | CEO & Delegation | Delegation | [`foundation_core.md`](foundation_core.md) |
| **Rule 2** | Parallel Dispatch | Parallelism | [`agent_commander.md`](agent_commander.md) |
| **Rule 3** | Skill Discovery | Tooling | [`skill_commander.md`](skill_commander.md) |
| **Rule 4** | Skill Duplication | Tooling | [`skill_commander.md`](skill_commander.md) |
| **Rule 5** | Rule In Hindi Engine | SRE | [`departmental_rules.md`](departmental_rules.md#dept-13-sre-continuity-ops) |
| **Rule 6** | Changes Log | Audit | [`changes_commander.md`](changes_commander.md) |
| **Rule 7** | Local Autonomy | Autonomy | [`foundation_core.md`](foundation_core.md) |
| **Rule 8** | UTF-8 BOM | Hygiene | [`changes_commander.md`](changes_commander.md) |
| **Rule 9** | Clean SOLID | Arch | [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) |
| **Rule 10** | Edit Safety | Safety | [`foundation_core.md`](foundation_core.md) |
| **Rule 11** | Clean Errors | Errors | [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) |
| **Rule 12** | OWASP & SAST | InfoSec | [`changes_commander.md`](changes_commander.md) |
| **Rule 13** | Independent QA | QA | [`qa_commander.md`](qa_commander.md) |
| **Rule 14** | Tech Docs | Docs | [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) |
| **Rule 15** | Git Push Engine | VCS | [`changes_commander.md`](changes_commander.md) |
| **Rule 16** | Identity Profile | Identity | [`changes_commander.md`](changes_commander.md) |
| **Rule 17** | Lang Isolation | Language | [`agent_commander.md`](agent_commander.md) |
| **Rule 18** | Rules Parity | Governance | [`rules_navigator.md`](rules_navigator.md) |
| **Rule 19** | Row Headings | Design | [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) |
| **Rule 20** | Feature Memory | Forensics | [`changes_commander.md`](changes_commander.md) |
| **Rule 21** | Memory Anchor | Memory | [`foundation_core.md`](foundation_core.md) |
| **Rule 22** | Phased Prompts | Prompts | [`prompt_commander.md`](prompt_commander.md) |
| **Rule 23** | Memory Sync | Continuity | [`foundation_core.md`](foundation_core.md) |
| **Rule 24** | Slash Commands | Discovery | [`slash_commander.md`](slash_commander.md) |
| **Rule 25** | Model Budget | Cost | [`agent_commander.md`](agent_commander.md) |
| **Rule 26** | Task Hygiene | Lifecycle | [`agent_commander.md`](agent_commander.md) |
| **Rule 27** | Rules Sentinel | Governance | [`qa_commander.md`](qa_commander.md) |
| **Rule 28** | Code Modularity | Modularity | [`code_commander.md`](code_commander.md) |
