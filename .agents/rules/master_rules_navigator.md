# Enterprise Architecture & Master Rules Navigator

> **Universal System Navigation Anchor:**
> - **Active Memory:** [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) (Ecosystem state & topology)
> - **Architecture:** [`architecture_recommendation.md`](architecture_recommendation.md) (4-Level Hierarchy)
> - **Prompt Commander:** [`prompt_commander.md`](prompt_commander.md) (Level 3C, Rule 22)
> - **Code Commander:** [`code_commander.md`](code_commander.md) (Level 3D, Rule 28)
> - **Slash Commander:** [`slash_commander.md`](slash_commander.md) (10 cmds, Rule 24)
> - **Skill Commander:** [`skill_commander.md`](skill_commander.md) (Level 3A, Rules 3–4, `context7-mcp`)
> - **Git Commander:** [`git_commander.md`](git_commander.md) (Rules 15–16, `gitleaks`, `git-cliff`)
> - **MCP Commander:** [`mcp_commander.md`](mcp_commander.md) (MCP servers, schemas, plugin accounts)
> - **QA Commander:** [`qa_commander.md`](qa_commander.md) (Rule 13, Pillar D, 8-Battery QA)
> - **Agent Commander:** [`agent_commander.md`](agent_commander.md) (Rules 2, 17, 25, 26, SubMgr)
> - **SaaS Blueprint:** [`saas_skills_blueprint.md`](saas_skills_blueprint.md) (9-phase SaaS skills)
> - **Desktop Blueprint:** [`desktop_skills_blueprint.md`](desktop_skills_blueprint.md) (8-phase desktop skills)
> - **Foundation Core:** [`foundation_core.md`](foundation_core.md) (CEO Zero-Code Lock & governance)
> - **Special Ops:** [`special_operations_guide.md`](special_operations_guide.md) (SRE backup, logs, BOM)
> - **Dynamic Matrix:** [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) (14-dept skill router)
> - **Departmental Rules:** [`departmental_rules.md`](departmental_rules.md) (Dept 01–14 thresholds & gates)
> - **Universal Rules Pointer:** [`universal_rules.md`](universal_rules.md) (16-doc index, 25 files)
> - **Developer Profile:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com` / [GitHub](https://github.com/aiprincekumar))

---

## 🧭 1. Enterprise Departmental Architecture Overview

Antigravity runs on the **4-Level Command Hierarchy** ([`architecture_recommendation.md`](architecture_recommendation.md)) and **8-Commander Tier-1 SSOT Suite**:
- **Level 1 (CEO):** Sole user interface; strategy & delegation to Level 2 Manager (Zero-Code Hard Lock).
- **Level 2 (Manager):** Tactical commander; enforces Zero-Code Hard Lock, Specialist Decision Gate (Zero-Skip Level 3), and delegates execution exclusively to Level 4 Sub Agents.
- **Level 3 (Specialists):** `Skill Manager` ([`skill_commander.md`](skill_commander.md); Rules 3–4), `Slash Commander Specialist` ([`slash_commander.md`](slash_commander.md); Rule 24), `Prompt Commander Specialist` ([`prompt_commander.md`](prompt_commander.md); Rule 22), and `Code Commander Specialist` ([`code_commander.md`](code_commander.md); Rule 28), paired with `Git` ([`git_commander.md`](git_commander.md)), `MCP` ([`mcp_commander.md`](mcp_commander.md)), `QA` ([`qa_commander.md`](qa_commander.md)), & `Agent` ([`agent_commander.md`](agent_commander.md)) SSOTs. Mandatory gate; cannot be bypassed.
- **Level 4 (Execution Sub Agents):** Sole code mutation authority across 14 depts ([`departmental_rules.md`](departmental_rules.md)); requires independent QA signoff ([`qa_commander.md`](qa_commander.md)). Level 1/2 edits prohibited.
- **Sub Manager (Monitor):** Passive monitor ([`agent_commander.md`](agent_commander.md)) detecting hangs, stalled tasks, and port lockups.
- **Decision Gate:** 10-state machine (`.agents/state/decision_gate_state.json`), verified via `npm run test:decision-gate`.

---

## ⚖️ 2. Rule Precedence Hierarchy & Operating Boundary

Governed by the Two-Tier Precedence Matrix in [`foundation_core.md`](foundation_core.md):
- **Tier 1 (Universal Rules ALWAYS WIN):** CEO/Manager Zero-Code delegation (Rule 1), Zero-Skip Level 3 Gate, Level 4 execution + QA Gate ([`qa_commander.md`](qa_commander.md); Rule 13/Pillar D), Agent runtime/recovery ([`agent_commander.md`](agent_commander.md); Rules 2, 17, 25, 26), Zero-Scan [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) anchoring (Rule 0/21), Atul Verma & Git Engine ([`git_commander.md`](git_commander.md); Rules 15–16), MCP/plugin SSOT ([`mcp_commander.md`](mcp_commander.md)), zero secrets/SAST (Rule 10/12), 10-day FIFO backup & Rule In Hindi (Rule 5), 5-Tier Changes Log (Rule 6), `npm run rules:check` (Rule 27), and Rule 24 ([`slash_commander.md`](slash_commander.md)).
- **Tier 2 (Project-Level Rules WIN):** Tech stack (React/Vue), `DESIGN.md` tokens, and business schema within Tier 1 limits.

---

## 🏢 3. Department Directory & Quick Routing

| Department | Name | Core Scope | AI Model | Dedicated Rule Document |
| :--- | :--- | :--- | :--- | :--- |
| **Foundation** | **Foundation Core Rules** | CEO model, Zero-Scan, governance | `pro` | [`foundation_core.md`](foundation_core.md) |
| **Operations** | **Special Operations & SRE** | Rule 5 backup, changes log, BOM | `flash_lite` | [`special_operations_guide.md`](special_operations_guide.md) |
| **Architecture** | **System Architecture & Hierarchy** | 4-Level Command Hierarchy | `pro` | [`architecture_recommendation.md`](architecture_recommendation.md) |
| **Dynamic Matrix** | **14 Departments Dynamic Matrix** | Dynamic skill routing across 14 depts | `flash` | [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) |
| **Dept Rules** | **Enterprise Departmental Rules** | Distilled mandates, SLAs & gates (Dept 01–14) | `flash` | [`departmental_rules.md`](departmental_rules.md) |
| **Slash Cmds** | **Slash Commander Governance** | SSOT for 10 slash commands & /grill-me | `pro` | [`slash_commander.md`](slash_commander.md) |
| **Skill Cmdr** | **Skill Commander SSOT** | Level 3A `skill-scout`/`find-skills`, `context7-mcp`, Rules 3–4 | `pro` | [`skill_commander.md`](skill_commander.md) |
| **Prompt Cmdr** | **Prompt Commander SSOT** | Level 3C `temp_prompt/` & Strategy A/B/C (Rule 22) | `pro` | [`prompt_commander.md`](prompt_commander.md) |
| **Code Cmdr** | **Code Commander SSOT** | Level 3D Rule 28 thresholds & feature slices | `pro` | [`code_commander.md`](code_commander.md) |
| **Git Cmdr** | **Git Commander SSOT** | Rules 15 & 16, push engine, `gitleaks` & `git-cliff` | `flash_lite` | [`git_commander.md`](git_commander.md) |
| **MCP Cmdr** | **MCP Commander SSOT** | MCP servers, schema lookup, plugin accounts & config guard | `flash` | [`mcp_commander.md`](mcp_commander.md) |
| **QA Cmdr** | **QA Commander SSOT** | Rule 13, Pillar D, 8-Battery QA & rules:check | `flash` / `pro` | [`qa_commander.md`](qa_commander.md) |
| **Agent Cmdr** | **Agent Commander SSOT** | Rules 2, 17, 25, 26, SubMgr & Restart Recovery | `pro` | [`agent_commander.md`](agent_commander.md) |
| **SaaS Skills** | **SaaS Skills Blueprint** | 9-phase SaaS lifecycle skills & gap routing | `flash` | [`saas_skills_blueprint.md`](saas_skills_blueprint.md) |
| **Desktop Skills** | **Desktop Skills Blueprint** | 8-phase desktop skills, UIA E2E & native guards | `flash` | [`desktop_skills_blueprint.md`](desktop_skills_blueprint.md) |
| **Dept 01** | **Product Requirements** | PRD authoring, user stories, specs | `flash` | [Dept 01](departmental_rules.md#dept-01-product-requirements) |
| **Dept 02** | **Solution Architecture** | HLD/LLD boundaries, ADRs, Rule 28 modularity | `pro` | [Dept 02](departmental_rules.md#dept-02-solution-architecture) |
| **Dept 03** | **Data Architecture & DBA** | Schema design, indexing, migrations | `pro` | [Dept 03](departmental_rules.md#dept-03-data-architecture-dba) |
| **Dept 04** | **UI/UX Design System** | DESIGN.md, tokens, typography, A11y | `flash` | [Dept 04](departmental_rules.md#dept-04-ui-ux-design-system) |
| **Dept 05** | **Frontend Engineering** | React/Vue/Vite, UI state, rendering | `flash` | [Dept 05](departmental_rules.md#dept-05-frontend-engineering) |
| **Dept 06** | **Backend & API Engineering** | REST/GraphQL APIs, auth, queues | `flash` / `pro` | [Dept 06](departmental_rules.md#dept-06-backend-api-engineering) |
| **Dept 07** | **Technical Documentation** | OpenAPI specs, runbooks, dev guides | `flash_lite` | [Dept 07](departmental_rules.md#dept-07-technical-documentation) |
| **Dept 08** | **Quality Assurance & Testing** | Unit, E2E (Playwright), TDD gates | `flash` | [Dept 08](departmental_rules.md#dept-08-quality-assurance-testing) |
| **Dept 09** | **Performance & Web Vitals** | Core Web Vitals, heap, bundles | `pro` | [Dept 09](departmental_rules.md#dept-09-performance-web-vitals) |
| **Dept 10** | **AppSec & InfoSec** | OWASP Top 10, secret scanning, SAST | `pro` | [Dept 10](departmental_rules.md#dept-10-appsec-infosec) |
| **Dept 11** | **Legal & License Compliance** | Open-source licenses, SPDX, GDPR | `flash_lite` | [Dept 11](departmental_rules.md#dept-11-legal-license-compliance) |
| **Dept 12** | **DevOps, Build & Release** | CI/CD pipelines, build gates, releases | `flash_lite` | [Dept 12](departmental_rules.md#dept-12-devops-build-release) |
| **Dept 13** | **SRE & Backup Ops** | Dual backup, 10-day FIFO, memory sync | `flash_lite` | [Dept 13](departmental_rules.md#dept-13-sre-backup-ops) |
| **Dept 14** | **Telemetry & Flags** | OpenTelemetry, logging, feature flags | `flash` | [Dept 14](departmental_rules.md#dept-14-telemetry-flags) |

---

## 🔀 4. Task-Driven Routing Decision Matrix

- **Feature Work:** Dept 01 (Scope) ➔ Dept 02 (Arch) ➔ Dept 03/04 (DBA & UI) ➔ Dept 05/06 (Build) ➔ Dept 08 (QA) ➔ Dept 10 (Security) ➔ Dept 12 (Release) ➔ Dept 13 (Sync).
- **Bug Fix / Refactor:** Dept 08 (Repro QA) ➔ Dept 05/06 (Surgical Fix) ➔ Dept 10 (Security Audit) ➔ Dept 12 (Changes Log) ➔ Dept 13 (Memory Sync).

---

## 🔄 5. Inter-Departmental Baton-Passing Lifecycle

1. **Scope:** Dept 01 (PRD) ➔ Dept 02 (Architecture)
2. **Design & Schema:** Dept 02 ➔ Dept 03 (DBA) + Dept 04 (UI/UX)
3. **Engineering:** Dept 03/04 ➔ Dept 05 (Frontend) + Dept 06 (Backend)
4. **Verification:** Dept 05/06 ➔ Dept 08 (QA & Verification Subagent)
5. **Hardening:** Dept 08 ➔ Dept 09 (Performance) + Dept 10 (Security)
6. **Documentation:** Dept 10 ➔ Dept 07 (Technical Docs) + Dept 11 (Legal)
7. **Release & Operations:** Dept 07/11 ➔ Dept 12 (DevOps) + Dept 13 (SRE/Memory Sync) + Dept 14 (Telemetry)

---

## 🧑‍💼 6. Master Enterprise Roles & Subagents Roster

Antigravity operates a specialized 68-role enterprise division across 14 departments:

| Department | Scope Focus | Dedicated Subagent Roles | Playbook Reference |
| :--- | :--- | :--- | :--- |
| **Dept 01: Product Requirements** | PRD, user stories, acceptance criteria, i18n specs. | `Product Scope Architect`, `Business Systems Analyst`, `Technical Product Owner`, `UX Research Analyst`, `Localization Product Analyst` | [Dept 01](departmental_rules.md#dept-01-product-requirements) |
| **Dept 02: Solution Architecture** | HLD/LLD boundaries, MADRs, DDD boundaries, Rule 28 modularity. | `System Architect`, `Integration Architect`, `Domain Architecture Specialist`, `Code Standards Architect`, `Code Modularity Architect` | [Dept 02](departmental_rules.md#dept-02-solution-architecture) |
| **Dept 03: Data Architecture & DBA** | 3NF/BCNF schemas, migrations, vector indexing. | `Database Administrator`, `Vector Database Specialist`, `Data Migration Specialist`, `Query Performance Tuner` | [Dept 03](departmental_rules.md#dept-03-data-architecture-dba) |
| **Dept 04: UI/UX Design System** | Design tokens, DESIGN.md, 60fps motion, A11y. | `Design System Lead`, `Visual UI Designer`, `Motion Design Specialist`, `Accessibility Specialist`, `Visual QA Specialist`, `Design Token Engineer` | [Dept 04](departmental_rules.md#dept-04-ui-ux-design-system) |
| **Dept 05: Frontend Engineering** | React/Vue components, UI state, Three.js canvas. | `Frontend Engineer`, `Frontend State Architect`, `Canvas Motion Specialist`, `Responsive Web Specialist`, `Mobile Native Specialist`, `Micro-Frontend Architect` | [Dept 05](departmental_rules.md#dept-05-frontend-engineering) |
| **Dept 06: Backend & API Engineering** | REST/GraphQL APIs, OAuth2 RBAC, Redis, WebSockets. | `Backend API Engineer`, `Distributed Systems Engineer`, `Backend Security Engineer`, `Queue Systems Specialist`, `AI Integration Engineer`, `Real-time Systems Specialist` | [Dept 06](departmental_rules.md#dept-06-backend-api-engineering) |
| **Dept 07: Technical Documentation** | OpenAPI 3.1 specs, Swagger UI sync, runbooks. | `Technical Documentation Writer`, `API Specification Specialist`, `Developer Experience Engineer`, `ADR Documentation Specialist` | [Dept 07](departmental_rules.md#dept-07-technical-documentation) |
| **Dept 08: Quality Assurance & Testing** | TDD test suites, Playwright E2E, k6 stress testing. | `Automation Test Engineer`, `E2E QA Engineer`, `Load Test Engineer`, `Exploratory QA Specialist`, `DAST Security QA Engineer` | [Dept 08](departmental_rules.md#dept-08-quality-assurance-testing) |
| **Dept 09: Performance & Web Vitals** | Web Vitals (LCP/INP/CLS), DevTools heap, bundles. | `Web Vitals Engineer`, `Memory Leak Specialist`, `Bundle Optimization Engineer`, `Latency Optimization Engineer` | [Dept 09](departmental_rules.md#dept-09-performance-web-vitals) |
| **Dept 10: AppSec & InfoSec** | SAST scans, OWASP Top 10, gitleaks detection. | `AppSec Engineer`, `Penetration Tester`, `Secrets Governance Officer`, `Cloud Security Auditor` | [Dept 10](departmental_rules.md#dept-10-appsec-infosec) |
| **Dept 11: Legal & License Compliance** | License audits (MIT/GPL), SPDX, PII compliance. | `Open Source License Auditor`, `Data Privacy Officer`, `IP Compliance Specialist`, `Regulatory Compliance Specialist` | [Dept 11](departmental_rules.md#dept-11-legal-license-compliance) |
| **Dept 12: DevOps, Build & Release** | GitHub Actions CI/CD, build gates, SemVer releases. | `CI/CD Pipeline Engineer`, `Build Systems Engineer`, `Release Manager`, `Containerization Specialist` | [Dept 12](departmental_rules.md#dept-12-devops-build-release) |
| **Dept 13: SRE & Backup Ops** | Rule 5 backup, 10-day FIFO, Rule 23 memory sync. | `Antigravity Backup Specialist`, `Site Reliability Engineer`, `Disaster Recovery Specialist`, `Memory Sentinel`, `FinOps Cost Specialist`, `Chaos Resilience Specialist`, `Rule In Hindi Specialist` | [Dept 13](departmental_rules.md#dept-13-sre-backup-ops) |
| **Dept 14: Telemetry & Flags** | OpenTelemetry, trace context, canary rollouts, flags. | `Telemetry Engineer`, `Feature Flag Manager`, `Metrics Dashboard Specialist`, `Incident Commander` | [Dept 14](departmental_rules.md#dept-14-telemetry-flags) |

---

## 🛡️ 7. Universal Compliance Checklist for All Agents

Verify all 7 items before task completion:
- [ ] **Memory Anchoring:** Continuous sync with [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) (Rule 23).
- [ ] **Zero-Scan Compliance:** Zero-scan rule: zero blind recursive scans (`dir /s`, `find`) (Rule 0 / 21).
- [ ] **Dynamic Skill Adherence:** Full compliance with assigned departmental skill bindings.
- [ ] **Quality Gate Certification:** `npm run build` & `npm test` pass (`exit 0`) via independent QA ([`qa_commander.md`](qa_commander.md); Rule 13/Pillar D).
- [ ] **Security Audit:** Zero hardcoded credentials, API keys, or injection bugs (Rule 10).
- [ ] **Changes Log Audit Entry:** Standardized 5-tier audit entry in `changes_log/` (Rule 6).
- [ ] **Rules Health Sentinel:** Run `npm run rules:check` for truncation, links, purity, and MD5 parity (Rule 27).

---

## 📑 8. Canonical Universal Rules Directory (Rules 0–28 Index)

| Rule | Title | Domain | Dedicated Rule Document |
| :--- | :--- | :--- | :--- |
| **Rule 0** | Zero-Scan Bootstrap & Memory Anchoring | Architecture | [`foundation_core.md`](foundation_core.md) |
| **Rule 1** | CEO Orchestrator & Subagent Delegation | Delegation | [`foundation_core.md`](foundation_core.md) |
| **Rule 2** | Pre-Task Parallel Dispatch Optimization | Parallelism | [`agent_commander.md`](agent_commander.md) |
| **Rule 3** | Skill Requirement Discovery & Sourcing | Tooling | [`skill_commander.md`](skill_commander.md) |
| **Rule 4** | Mandatory Skill Duplication Verification | Tooling | [`skill_commander.md`](skill_commander.md) |
| **Rule 5** | Antigravity Backup, 10-Day FIFO & Rule In Hindi | SRE & DR | [`special_operations_guide.md`](special_operations_guide.md) |
| **Rule 6** | Project Changes Log (5-Tier Architecture) | Audit Log | [`special_operations_guide.md`](special_operations_guide.md) |
| **Rule 7** | Autonomous Local Execution vs Git Push Lock | Autonomy | [`foundation_core.md`](foundation_core.md) |
| **Rule 8** | Timestamp Standards & UTF-8 with BOM | Hygiene | [`special_operations_guide.md`](special_operations_guide.md) |
| **Rule 9** | Code Quality & Clean Architecture (SOLID/DRY) | Architecture | [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) |
| **Rule 10** | Surgical File Editing Safety & Regressions | Reliability | [`special_operations_guide.md`](special_operations_guide.md) |
| **Rule 11** | Error Handling & Credential-Free Logging | Robustness | [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) |
| **Rule 12** | Security Best Practices, OWASP & SAST | InfoSec | [`special_operations_guide.md`](special_operations_guide.md) |
| **Rule 13** | Test Verification Gates & Automated Quality | QA Gates | [`qa_commander.md`](qa_commander.md) |
| **Rule 14** | Technical Documentation & Reporting | Documentation | [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) |
| **Rule 15** | Git Operations & Autonomous Push Engine | VCS Governance | [`git_commander.md`](git_commander.md) |
| **Rule 16** | Developer Identity: Atul Verma (aiprincekumar) | Author Identity | [`git_commander.md`](git_commander.md) |
| **Rule 17** | Dedicated Subagent per Language | Language | [`agent_commander.md`](agent_commander.md) |
| **Rule 18** | Project Rules Replication & Active Sync | Governance | [`master_rules_navigator.md`](master_rules_navigator.md) |
| **Rule 19** | Single-Row Section Headings Standard | UI Design | [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) |
| **Rule 20** | Feature Memory & 7-Column Diagnostic Matrix | Forensics | [`special_operations_guide.md`](special_operations_guide.md) |
| **Rule 21** | Zero-Scan Discovery & Memory Anchor | Memory State | [`foundation_core.md`](foundation_core.md) |
| **Rule 22** | Prompt Commander & Phased Architecture Standard | Prompt Arch | [`prompt_commander.md`](prompt_commander.md) |
| **Rule 23** | Stage-by-Stage Memory Synchronization | Continuity | [`special_operations_guide.md`](special_operations_guide.md) |
| **Rule 24** | Slash Commands, /grill-me & /teamwork | Discovery | [`slash_commander.md`](slash_commander.md) |
| **Rule 25** | Dynamic Model Selection & Thinking Budget | Cost & Model | [`agent_commander.md`](agent_commander.md) |
| **Rule 26** | Subagent Task Hygiene & Zero-Hang Standard | Lifecycle | [`agent_commander.md`](agent_commander.md) |
| **Rule 27** | Rules Health & Integrity Sentinel Standard ([`qa_commander.md`](qa_commander.md)) | Governance | [`foundation_core.md`](foundation_core.md) |
| **Rule 28** | Code Commander & Modularity Standard | Modularity | [`code_commander.md`](code_commander.md) |
