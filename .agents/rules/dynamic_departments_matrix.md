# Dynamic Departmental Rules & Skill Routing Matrix

> **Universal Dynamic Routing Matrix:**
> - **Rules Navigator:** [`rules_navigator.md`](rules_navigator.md)
> - **Departmental Rules:** [`departmental_rules.md`](departmental_rules.md)
> - **Foundation Core:** [`foundation_core.md`](foundation_core.md)
> - **Slash Commander:** [`slash_commander.md`](slash_commander.md)
> - **Skill Commander:** [`skill_commander.md`](skill_commander.md)
> - **Prompt Commander:** [`prompt_commander.md`](prompt_commander.md)
> - **Code Commander:** [`code_commander.md`](code_commander.md)
> - **Changes Commander:** [`changes_commander.md`](changes_commander.md)
> - **MCP Commander:** [`mcp_commander.md`](mcp_commander.md)
> - **QA Commander:** [`qa_commander.md`](qa_commander.md)
> - **Agent Commander:** [`agent_commander.md`](agent_commander.md)
> - **SaaS Skills Blueprint (Archive):** [`saas_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/saas_skills_blueprint.md)
> - **Desktop Skills Blueprint (Archive):** [`desktop_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/desktop_skills_blueprint.md)
> - **Active Working Memory:** [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md)
> - **Developer Profile:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com` / [GitHub Profile](https://github.com/aiprincekumar))

---

## 🧭 1. Executive Dynamic Routing Overview

This document provides a lean, high-density matrix mapping all 14 enterprise departments to their recommended AI models, dedicated subagent roles, core scopes, dynamic skill bindings, and on-demand deep playbooks. Subagents load domain skills just-in-time (JIT) rather than ingesting monolithic departmental rules into the global context window.

```mermaid
flowchart LR
    Task["Incoming Task Directives"] --> Matrix["Dynamic Matrix Router"]
    Matrix --> D01["Dept 01-02: Scope and Architecture"]
    Matrix --> D03["Dept 03-04: DBA and UI/UX Design"]
    Matrix --> D05["Dept 05-06: Frontend and Backend"]
    Matrix --> D08["Dept 08-10: QA, Vitals and AppSec"]
    Matrix --> D12["Dept 11-14: Release, SRE and Telemetry"]
```

---

## 🏢 2. Universal 14-Department Dynamic Matrix

| Dept # & Name | Recommended Model | Dedicated Subagent Roles | Core Scope & Responsibilities | Dynamic Skill Pointers | Deep Playbook Reference |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Dept 01: Product Requirements** | `flash` | `Product Scope Architect`, `Business Systems Analyst`, `Technical Product Owner`, `UX Research Analyst`, `Localization Product Analyst` | PRD authoring, user stories, acceptance criteria, MoSCoW prioritization, i18n/l10n specs, phase decomposition. | `planning-and-task-breakdown`, `spec-driven-development`, `enhance-prompt`, `i18n-sync` | [`departmental_rules.md#dept-01-product-requirements`](departmental_rules.md#dept-01-product-requirements) |
| **Dept 02: Solution Architecture** | `pro` | `System Architect`, `Integration Architect`, `Domain Architecture Specialist`, `Code Standards Architect`, `Code Modularity Architect` | HLD/LLD architecture boundaries, MADR decision records, DDD bounded contexts, Rule 28 code modularity, file length thresholds (<500 lines target, >700 lines hard split), scalable topologies. | `architecture-decision-records`, `api-design`, `backend-patterns`, `hexagonal-architecture`, `code-simplification`, `coding-standards` | [`departmental_rules.md#dept-02-solution-architecture`](departmental_rules.md#dept-02-solution-architecture) |
| **Dept 03: Data Architecture & DBA** | `pro` | `Database Administrator`, `Vector Database Specialist`, `Data Migration Specialist`, `Query Performance Tuner` | Relational 3NF/BCNF modeling, foreign keys, migrations, vector indexing, query tuning. | `postgres-patterns`, `mysql-patterns`, `database-migrations`, `redis-patterns`, `clickhouse-io` | [`departmental_rules.md#dept-03-data-architecture-dba`](departmental_rules.md#dept-03-data-architecture-dba) |
| **Dept 04: UI/UX Design System** | `flash` | `Design System Lead`, `Visual UI Designer`, `Motion Design Specialist`, `Accessibility Specialist`, `Visual QA Specialist`, `Design Token Engineer` | Semantic design tokens, DESIGN.md specs, typography scales, 60fps micro-motion, WCAG AA/AAA. | `frontend-design`, `frontend-design-direction`, `taste-design`, `design-md`, `a11y-debugging` | [`departmental_rules.md#dept-04-ui-ux-design-system`](departmental_rules.md#dept-04-ui-ux-design-system) |
| **Dept 05: Frontend Engineering** | `flash` / `inherit` | `Frontend Engineer`, `Frontend State Architect`, `Canvas Motion Specialist`, `Responsive Web Specialist`, `Mobile Native Specialist`, `Micro-Frontend Architect` | Modular React/Vue components, state machines, canvas/Three.js rendering, responsive layouts, Vite optimization. | `frontend-patterns`, `react-patterns`, `vite-patterns`, `shadcn-ui`, `ui-to-vue`, `bun-runtime` | [`departmental_rules.md#dept-05-frontend-engineering`](departmental_rules.md#dept-05-frontend-engineering) |
| **Dept 06: Backend & API Engineering** | `flash` / `pro` | `Backend API Engineer`, `Distributed Systems Engineer`, `Backend Security Engineer`, `Queue Systems Specialist`, `AI Integration Engineer`, `Real-time Systems Specialist` | REST/GraphQL APIs, OAuth2 RBAC, Redis caching, BullMQ/Kafka queues, LLM integrations, WebSockets, MCP endpoints ([`mcp_commander.md`](mcp_commander.md)). | `backend-patterns`, `api-design`, `api-connector-builder`, `django-patterns`, `nestjs-patterns`, `dotnet-patterns` | [`departmental_rules.md#dept-06-backend-api-engineering`](departmental_rules.md#dept-06-backend-api-engineering) |
| **Dept 07: Technical Documentation** | `flash_lite` | `Technical Documentation Writer`, `API Specification Specialist`, `Developer Experience Engineer`, `ADR Documentation Specialist` | Zero-drift technical documentation, OpenAPI 3.1 specifications, Swagger synchronization, runbooks. | `documentation-lookup`, `codebase-onboarding`, `documentation-and-adrs` | [`departmental_rules.md#dept-07-technical-documentation`](departmental_rules.md#dept-07-technical-documentation) |
| **Dept 08: Quality Assurance & Testing** | `flash` | `Automation Test Engineer`, `E2E QA Engineer`, `Load Test Engineer`, `Exploratory QA Specialist`, `DAST Security QA Engineer` | TDD test suites, unit & integration tests, Playwright E2E automation, regression gates, independent 8-Battery QA & Pillar D ([`qa_commander.md`](qa_commander.md)), code simplification. | `e2e-testing`, `python-testing`, `golang-testing`, `csharp-testing`, `kotlin-testing`, `code-simplification` | [`departmental_rules.md#dept-08-quality-assurance-testing`](departmental_rules.md#dept-08-quality-assurance-testing) |
| **Dept 09: Performance & Web Vitals** | `pro` | `Web Vitals Engineer`, `Memory Leak Specialist`, `Bundle Optimization Engineer`, `Latency Optimization Engineer` | Core Web Vitals (LCP < 2.5s, INP < 200ms, CLS < 0.1), DevTools heap snapshots, bundle budgets. | `performance-optimization`, `memory-leak-debugging`, `debug-optimize-lcp`, `react-performance` | [`departmental_rules.md#dept-09-performance-web-vitals`](departmental_rules.md#dept-09-performance-web-vitals) |
| **Dept 10: AppSec & InfoSec** | `pro` | `AppSec Engineer`, `Penetration Tester`, `Secrets Governance Officer`, `Cloud Security Auditor` | SAST scans, OWASP Top 10 mitigation, secret scanning (gitleaks), CSRF/SSRF prevention, token safety & read-only `mcp_config.json` ([`mcp_commander.md`](mcp_commander.md)). | `security-review`, `secret-scanning`, `dependency-scanning`, `django-security`, `springboot-security` | [`departmental_rules.md#dept-10-appsec-infosec`](departmental_rules.md#dept-10-appsec-infosec) |
| **Dept 11: Legal & License Compliance** | `flash_lite` | `Open Source License Auditor`, `Data Privacy Officer`, `IP Compliance Specialist`, `Regulatory Compliance Specialist` | Dependency license audits (MIT vs GPL), SPDX manifests, THIRD_PARTY_LICENSES.md, GDPR/HIPAA privacy (discover license audit gaps via [`skill_commander.md`](skill_commander.md)). | `security-and-hardening`, `hipaa-compliance` | [`departmental_rules.md#dept-11-legal-license-compliance`](departmental_rules.md#dept-11-legal-license-compliance) |
| **Dept 12: DevOps, Build & Release** | `flash_lite` | `CI/CD Pipeline Engineer`, `Build Systems Engineer`, `Release Manager`, `Containerization Specialist` | GitHub Actions CI/CD, build compiler verification, Rule 6 changes log, Rules 15 & 16 / `git-cliff` ([`changes_commander.md`](changes_commander.md)). | `ci-cd-and-automation`, `github-actions-efficiency`, `github-release`, `git-flow-branch-creator` | [`departmental_rules.md#dept-12-devops-build-release`](departmental_rules.md#dept-12-devops-build-release) |
| **Dept 13: SRE & Continuity Ops** | `flash_lite` | `Continuity & Failover Specialist`, `Site Reliability Engineer`, `Disaster Recovery Specialist`, `Memory Sentinel`, `FinOps Cost Specialist`, `Chaos Resilience Specialist`, `Rule In Hindi Specialist` | Rule 5 1-click Rule In Hindi engine, continuity/DR failover, Rule 23 memory sync, Rule 26 SubMgr, port/PID & restart recovery ([`agent_commander.md`](agent_commander.md)). | `memory-sync-sentinel`, `continuous-agent-loop`, `unified-notifications-ops` | [`departmental_rules.md#dept-13-sre-continuity-ops`](departmental_rules.md#dept-13-sre-continuity-ops) |
| **Dept 14: Telemetry & Flags** | `flash` | `Telemetry Engineer`, `Feature Flag Manager`, `Metrics Dashboard Specialist`, `Incident Commander` | OpenTelemetry SDK instrumentation, structured logging, canary rollouts, kill switches, Grafana dashboards, subagent runtime telemetry ([`agent_commander.md`](agent_commander.md)). | `dashboard-builder`, `terminal-ops` | [`departmental_rules.md#dept-14-telemetry-flags`](departmental_rules.md#dept-14-telemetry-flags) |

---

## ⚡ 3. Dynamic Skill Binding & JIT Execution Protocol

1. **Manager Evaluation:** Level 2 Manager inspects task requirements during the Specialist Decision Gate.
2. **Skill Allocation & Discovery Lock:** Level 3A Skill Manager operates under [`skill_commander.md`](skill_commander.md) (Rules 3 & 4, Anti-Skip Pillar B), discovering gaps exclusively via `skill-scout` and `find-skills`, binding mandatory `context7-mcp` for library/SDK work, and enforcing SAST + duplicate checks before allocating JIT skills.
3. **Domain Blueprint Routing:** Route SaaS/Web stacks via [`saas_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/saas_skills_blueprint.md), Windows/macOS/cross-platform Desktop stacks via [`desktop_skills_blueprint.md`](file:///C:/Users/Atul%20Verma/.gemini/config/rules/archive/skill_archive/desktop_skills_blueprint.md), and cross-cutting tasks via Section 2 above.
4. **Departmental Rules Reference:** Subagents consult the matching `#dept-XX-...` section in [`departmental_rules.md`](departmental_rules.md) for binding engineering mandates, numeric thresholds, quality gates, and downstream handoffs.
5. **Level 4 Subagent Dispatch:** Manager dispatches Level 4 execution subagents via `invoke_subagent` injecting `"Mandatory Skill Activated: Read and follow instructions in <SKILL.md path> before execution."`; Level 2 never edits codebase files directly.
6. **Slash Command Routing:** Workflows triggered by slash commands (`/grill-me`, `/plan`, `/teamwork`, etc.) route through [`slash_commander.md`](slash_commander.md) (Rule 24).
7. **MCP & Plugin Tool Binding:** Lazy MCP schemas (`<appDataDir>\mcp\`), `list_plugin_accounts`, `search_marketplace`, and read-only `mcp_config.json` discipline route through [`mcp_commander.md`](mcp_commander.md).
8. **Subagent Model, Workspace & Recovery Routing:** Rule 2 parallel lanes, Rule 17 language isolation, Rule 25 4-tier model/quota routing, Rule 26 `sub_manager_monitor` hygiene, `inherit`/`share`/`branch` modes, and 5-Step Restart Recovery route through [`agent_commander.md`](agent_commander.md).
9. **Independent QA & Pillar D Gate:** Pre-completion verification, exit code `0` raw proof, `npm run rules:check`, and the 8-Battery audit execute via an independent Level 4 QA Subagent under [`qa_commander.md`](qa_commander.md).
