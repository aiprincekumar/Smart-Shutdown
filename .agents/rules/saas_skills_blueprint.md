# SaaS End-to-End Skills Blueprint (Idea to Production)

> **SaaS Lifecycle Skill Architecture & Discovery Playbook:**
> - **Parent SSOT:** [`skill_commander.md`](skill_commander.md) | **Sibling Blueprint:** [`desktop_skills_blueprint.md`](desktop_skills_blueprint.md)
> - **8-Commander Peers:** [`slash_commander.md`](slash_commander.md) | [`prompt_commander.md`](prompt_commander.md) | [`code_commander.md`](code_commander.md) | [`git_commander.md`](git_commander.md) | [`mcp_commander.md`](mcp_commander.md) | [`qa_commander.md`](qa_commander.md) | [`agent_commander.md`](agent_commander.md)
> - **Dept Routing & Rules:** [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) | [`departmental_rules.md`](departmental_rules.md)
> - **Hierarchy & Core:** [`architecture_recommendation.md`](architecture_recommendation.md) | [`foundation_core.md`](foundation_core.md)
> - **Navigation & Index:** [`master_rules_navigator.md`](master_rules_navigator.md) | [`universal_rules.md`](universal_rules.md)
> - **Active Working Memory:** [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md)
> - **Developer Profile:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com` / [GitHub Profile](https://github.com/aiprincekumar))

---

## 1. Executive Scope, Triggers & Pipeline

This blueprint maps the complete **9-Phase Idea-to-Production SaaS Lifecycle** to **verified installed Antigravity skills** and explicit **`[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]`** gap queries governed by [`skill_commander.md`](skill_commander.md). It applies whenever a task builds, refactors, secures, or ships:
- **Multi-Tenant Web Applications & B2B/B2C SaaS** (organization isolation, RBAC, invitations, onboarding)
- **API Platforms & Integration Hubs** (REST/GraphQL APIs, webhooks, background workers, rate limiting)
- **Analytics & Admin Dashboards** (interactive data views, design systems, Core Web Vitals optimization)
- **Subscription & Billing Engines** (tiered plans, trials, seats, customer portals, idempotent webhooks)
- **Cloud Deployments & Production SaaS Ops** (Docker/Kubernetes/edge hosting, CI/CD, observability, canary gates)

```mermaid
flowchart LR
    P1["P1: Ideation & Scope"] --> P2["P2: Arch & Multi-Tenancy"]
    P2 --> P3["P3: UI/UX Design System"]
    P2 --> P5["P5: Backend & Database"]
    P3 --> P4["P4: Frontend Engineering"]
    P4 --> P6["P6: Auth & Billing"]
    P5 --> P6
    P6 --> P7["P7: QA & Browser E2E"]
    P7 --> P8["P8: Security & Compliance"]
    P8 --> P9["P9: DevOps & Cloud Ship"]
```

### Mandatory Foundational Mandates
1. **`context7-mcp` Everywhere:** **`context7-mcp`** is **mandatory** across all phases for live, version-accurate framework and SDK documentation (React, Next.js, Vite, Tailwind, Prisma, Drizzle, Stripe, Clerk, Better Auth, Auth.js, Supabase, BullMQ, OpenTelemetry). Never rely on stale training-data APIs.
2. **Zero-Guess Gap Routing:** Missing capabilities marked **`[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]`** MUST be resolved exclusively through **`skill-scout`** and **`find-skills`** (under Level 3A Skill Manager audit per [`skill_commander.md`](skill_commander.md)) before Level 4 subagent dispatch.
3. **Verified Names Only:** Only verified installed skill names below may be allocated in `AUTH-MGR-*` tokens unless newly installed and audited via `skill-scout`.

---

## 2. Complete 9-Phase SaaS Skill Directory

### Phase 1: Ideation & Product Scope (Dept 01)
- **Verified Installed Skills:** `interview-me`, `idea-refine`, `spec-driven-development`, `constraint-driven-development`, `planning-and-task-breakdown`, `product-lens`, `product-capability`, `market-research`, `competitive-platform-analysis`, `blueprint`, `enhance-prompt`, `site-md`, `i18n-sync`, `search-first`, `context7-mcp`.
- **Gap Discovery `[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]`:**
  - SaaS pricing models, packaging tiers, and unit economics (MRR/ARR/CAC/LTV/churn): `npx skills find saas pricing`.
- **Scope Clarification:** `finance-billing-ops` is strictly for **post-launch revenue/billing operations**, NOT greenfield Phase 1 pricing strategy or product scoping.

### Phase 2: System Architecture & Multi-Tenancy (Dept 02 / Dept 03)
- **Verified Installed Skills:** `architecture-decision-records`, `hexagonal-architecture`, `contract-first`, `coding-standards`, `documentation-and-adrs`, `code-simplification`, `backend-patterns`, `api-design`, `postgres-patterns`, `database-migrations`, `redis-patterns`, `schema-mapping`, `context7-mcp`.
- **Gap Discovery `[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]`:**
  - Multi-tenant organization isolation & PostgreSQL Row-Level Security (RLS): `npx skills find multi-tenant saas` | `npx skills find row level security`.
  - Feature-flag & plan-based entitlement gating: `npx skills find feature flags`.
- **Scope Clarification:** Use `sapporta` **only** when building or modifying a Sapporta-framework application; never allocate it to generic SaaS architectures.

### Phase 3: UI/UX Design System (Dept 04)
- **Verified Installed Skills:** `design-md`, `design-system`, `frontend-design`, `frontend-design-direction`, `taste-design`, `make-interfaces-feel-better`, `web-design-guidelines`, `frontend-a11y`, `accessibility`, `a11y-debugging`, `shadcn-ui`, `manage-design-system`, `generate-design`, `extract-design-md`, `code-to-design`, `stitch-loop`, `motion-foundations`, `motion-patterns`, `motion-advanced`, `best-practices`, `search`, `redesign-screen`, `context7-mcp`.
- **Execution Notes:** Anchor root `DESIGN.md` tokens (`design-md` / `extract-design-md`), enforce WCAG 2.1 AA/AAA (`frontend-a11y`, `a11y-debugging`), and pair Stitch workflows (`manage-design-system`, `stitch-loop`) with `shadcn-ui`.

### Phase 4: Frontend Engineering (Dept 05)
- **Verified Installed Skills:** `frontend-patterns`, `frontend-ui-engineering`, `react-patterns`, `react-best-practices`, `react-performance`, `react-components`, `react-vite-dashboard`, `nextjs-turbopack`, `vue-patterns`, `nuxt4-patterns`, `ui-to-vue`, `angular-developer`, `vite-patterns`, `bun-runtime`, `shadcn-ui`, `seo`, `modern-web-guidance`, `i18n-sync`, `context7-mcp`.
- **Gap Discovery `[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]`:**
  - Next.js App Router RSC/Server Actions & streaming patterns: `npx skills find nextjs app router`.
  - TanStack Query v5 caching, optimistic mutations & pagination: `npx skills find tanstack query`.

### Phase 5: Backend/API & Database (Dept 03 / Dept 06)
- **Verified Installed Skills:** `backend-patterns`, `api-design`, `api-and-interface-design`, `api-connector-builder`, `postgres-patterns`, `mysql-patterns`, `prisma-patterns`, `database-migrations`, `redis-patterns`, `clickhouse-io`, `nestjs-patterns`, `fastapi-patterns`, `django-patterns`, `django-celery`, `laravel-patterns`, `rails-patterns`, `golang-patterns`, `dotnet-patterns`, `springboot-patterns`, `quarkus-patterns`, `kotlin-ktor-patterns`, `firebase_firestore`, `firebase_data_connect_basics`, `mailtrap-email-integration`, `mcp-server-patterns`, `context7-mcp`.
- **Gap Discovery `[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]`:**
  - Drizzle ORM type-safe SQL & migrations: `npx skills find drizzle orm`.
  - Supabase Postgres/Auth/Storage/RLS stack: `npx skills find supabase`.
  - End-to-end typed tRPC procedures: `npx skills find trpc`.
  - Redis-backed BullMQ job queues & retries: `npx skills find bullmq`.

### Phase 6: Auth & Subscriptions/Billing (Dept 06 / Dept 10)
- **Verified Installed Skills:** `firebase_auth_basics` (Firebase Auth only), `security-review`, `security-and-hardening`, `django-security`, `laravel-security`, `springboot-security`, `quarkus-security`, `cookie-debugging`, `customer-billing-ops` (post-launch support ops), `finance-billing-ops` (post-launch revenue audit), `context7-mcp` (mandatory for live Stripe/Auth SDK APIs).
- **Critical Gap Discovery `[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]`:**
  - **Stripe SaaS Billing** (Checkout, Subscriptions, Customer Portal, metered seats, idempotent webhooks):
    `npx skills find stripe` | `npx skills find stripe billing` | `gh search code "name: stripe" --filename SKILL.md`.
  - **Modern SaaS Auth & Enterprise SSO** (Clerk, Better Auth, Auth.js, WorkOS, SAML/OIDC org switching):
    `npx skills find clerk auth` | `npx skills find better-auth` | `npx skills find authjs`.
- **Scope Clarification:** `agent-payment-x402` is **crypto/HTTP-402 agent wallet payments**, NOT Stripe SaaS subscriptions; never substitute it for Stripe billing.

### Phase 7: QA Testing & Verification (Dept 08 / Dept 09 / [`qa_commander.md`](qa_commander.md))
- **Verified Installed Skills:** `test-driven-development`, `tdd-workflow`, `e2e-testing`, `browser-qa`, `browser-testing-with-devtools`, `click-path-audit`, `agent-browser`, `react-testing`, `python-testing`, `django-tdd`, `django-verification`, `golang-testing`, `csharp-testing`, `rust-testing`, `laravel-tdd`, `laravel-verification`, `springboot-tdd`, `springboot-verification`, `verification-loop`, `production-audit`, `eval-harness`, `code-review-and-quality`, `debugging-and-error-recovery`, `memory-leak-debugging`, `debug-optimize-lcp`, `performance-optimization`, `context7-mcp`.
- **Gap Discovery `[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]`:**
  - Vitest fast unit/integration runner & coverage: `npx skills find vitest`.
  - k6 distributed load & spike testing (`p95`/`p99` SLAs): `npx skills find k6 load testing`.

### Phase 8: Security & Compliance (Dept 10 / Dept 11)
- **Verified Installed Skills:** `security-review`, `security-and-hardening`, `security-scan`, `secret-scanning`, `dependency-scanning`, `dependabot`, `hipaa-compliance`, `healthcare-phi-compliance`, `firebase_security_rules_auditor`, `accidental-data-loss-prevention`, `gcs-security-assessment`, `context7-mcp`.
- **Gap Discovery `[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]`:**
  - GDPR/CCPA data subject rights, consent & retention: `npx skills find gdpr compliance`.
  - SOC 2 Type II controls, audit trails & evidence automation: `npx skills find soc2`.
  - OSS SPDX license auditing (`legal-license-compliance` is **NOT** installed): `npx skills find license audit`.

### Phase 9: DevOps/CI-CD & Cloud Deployment (Dept 12 / Dept 14)
- **Verified Installed Skills:** `ci-cd-and-automation`, `deployment-patterns`, `docker-patterns`, `kubernetes-patterns`, `uncloud`, `github-actions-efficiency`, `github-actions-hardening`, `github-actions-runtime-upgrade-conventions`, `github-release`, `git-workflow`, `git-workflow-and-versioning`, `git-commit`, `git-flow-branch-creator`, `shipping-and-launch`, `canary-watch`, `observability-and-instrumentation`, `dashboard-builder`, `firebase_app_hosting_basics`, `firebase_hosting_basics`, `terminal-ops`, `context7-mcp`.
- **Gap Discovery `[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]`:**
  - Vercel edge/preview deployments: `npx skills find vercel`.
  - Cloudflare Workers/KV/D1/R2 edge compute: `npx skills find cloudflare workers`.
  - Terraform IaC state & cloud provisioning: `npx skills find terraform`.
  - Sentry error tracking & release source maps: `npx skills find sentry`.

---

## 3. SaaS Engineering Guardrails & Non-Negotiables

| Guardrail Domain | Mandatory Enforcement Standard | Primary Rules / Metrics |
| :--- | :--- | :--- |
| **Multi-Tenant RLS Isolation** | Scope every tenant query by `tenant_id` / `org_id` + PostgreSQL RLS (`SET LOCAL app.tenant_id`); ban client-trusted tenant IDs to prevent cross-tenant IDOR. | Dept 03, Dept 10 (OWASP A01) |
| **8-Step API Middleware** | Enforce strict order: `1) x-request-id` -> `2) helmet` -> `3) CORS whitelist` -> `4) Redis Token Bucket` -> `5) Zod/Pydantic DTO` -> `6) Auth/RBAC` -> `7) Handler` -> `8) Central error handler` (zero stack traces). | Dept 06 (`departmental_rules.md`) |
| **Webhook Idempotency & Stripe** | Verify raw-body cryptographic signatures (`constructEvent`); persist event IDs in an idempotency table (`UNIQUE event_id`) inside atomic DB transactions; verify live SDK docs via `context7-mcp`. | Dept 06, Phase 6 |
| **Core Web Vitals & Heap** | Enforce `LCP < 2.5s`, `INP < 200ms`, `CLS < 0.1`, `TTFB < 800ms`, entry JS `<= 150 KB` gz, async `<= 50 KB` gz, and 3-snapshot heap return-to-baseline. | Dept 09 (`debug-optimize-lcp`) |
| **WCAG 2.1 AA/AAA** | Contrast `>= 4.5:1` body / `>= 3:1` UI, visible `focus-visible` rings, dialog focus traps, ARIA landmarks, `prefers-reduced-motion`. | Dept 04 (`frontend-a11y`, `a11y-debugging`) |
| **`/browser` Live Verification** | Route live/localhost web UI QA exclusively to `invoke_subagent(TypeName="browser", Model="flash")`; verify origins/screenshots via `BROWSER_HOST_FACTS`; ban `curl`/`wget` UI checks. | `slash_commander.md`, `browser-qa` |
| **Rule 28 Feature-Sliced Layout** | Structure modules as `features/<domain>/{api,components,hooks,services,types,utils,index.ts}`; keep files `< 500 L` (`< 16 KB`), hard split `> 700 L` (`> 24 KB`), fn `<= 50 L`, nesting `<= 4`, CC `<= 10`, params `<= 4`. | Rule 28 ([`code_commander.md`](code_commander.md)) |
| **Zero Secret Leaks** | Run `gitleaks detect --redact` and `--no-git` pre-commit/pre-push; enforce **`0`** leaks across code, tests, `.env.example`, and git history. | Rule 15 ([`git_commander.md`](git_commander.md)), Dept 10 (`secret-scanning`) |

---

## 4. Rule 25 Model-Tier Pre-Bundled Skill Packs ([`agent_commander.md`](agent_commander.md))

| Tier | Target SaaS Workloads | Pre-Bundled Verified Skill Pack (`context7-mcp` Mandatory) |
| :--- | :--- | :--- |
| **`flash_lite`** | PRD formatting, i18n keys, ADRs, commit/release notes, SPDX/license prep, CI boilerplate | `i18n-sync`, `documentation-and-adrs`, `git-commit`, `github-release`, `context7-mcp` |
| **`flash`** | Product scope, UI design tokens, React/Vue/Vite/Next.js features, unit/E2E Playwright tests, `/browser` QA, CI/CD | `spec-driven-development`, `design-md`, `shadcn-ui`, `frontend-patterns`, `react-patterns`, `e2e-testing`, `browser-qa`, `ci-cd-and-automation`, `context7-mcp` |
| **`pro`** | Multi-tenant HLD/RLS schemas, Stripe/Auth security, distributed queues, CWV/memory-leak tuning, AppSec audits, production verification | `architecture-decision-records`, `hexagonal-architecture`, `backend-patterns`, `postgres-patterns`, `security-review`, `security-and-hardening`, `performance-optimization`, `memory-leak-debugging`, `production-audit`, `context7-mcp` |

---

## 5. SaaS Phase-Gate Verification Checklist

- [ ] **Skill & Context Gate:** Level 3A `skill-scout` / `find-skills` executed for all `[DISCOVER_VIA_SCOUT_OR_FIND_SKILLS]` gaps; `context7-mcp` queried for current SDK signatures.
- [ ] **Architecture & Tenant Gate:** Feature-sliced Rule 28 layout (`api/components/hooks/services/types/utils/index.ts`), accepted ADR in `docs/adr/`, and PostgreSQL RLS / `tenant_id` isolation verified.
- [ ] **API & Billing Gate:** 8-step middleware pipeline active; `Zod`/`Pydantic` DTOs enforced; webhook raw-body signature verification and DB idempotency keys tested under replay.
- [ ] **Frontend, A11y & Vitals Gate:** `tsc --noEmit` & lint `0` errors; `DESIGN.md` tokens applied; WCAG AA/AAA contrast & keyboard traps verified; `LCP < 2.5s`, `INP < 200ms`, `CLS < 0.1`.
- [ ] **Independent QA & Browser Gate:** Level 4 QA subagent verified `100%` unit/integration/E2E tests (`exit 0` + raw proof, 8-Battery Pillar D per [`qa_commander.md`](qa_commander.md)) and `/browser` (`flash`) live UI verification via `BROWSER_HOST_FACTS`, with Rule 26 port/process cleanup ([`agent_commander.md`](agent_commander.md)).
- [ ] **Security, Rules & Ship Gate:** `gitleaks detect --redact` `0` leaks; `npm run rules:check` `PASS`; Rule 6 `changes_log/` + `memory.md` synced; Rule 15 ([`git_commander.md`](git_commander.md)) local commit / autonomous push (`>= 3` files) complete.
