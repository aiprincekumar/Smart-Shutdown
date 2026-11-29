# Enterprise Departmental Engineering Rules (Dept 01–14)

> **Universal Departmental Standards:**
> - **Master Navigator:** [`master_rules_navigator.md`](master_rules_navigator.md)
> - **Dynamic Routing Matrix:** [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md)
> - **Foundation Core:** [`foundation_core.md`](foundation_core.md)
> - **Special Operations Guide:** [`special_operations_guide.md`](special_operations_guide.md)
> - **8-Commander Suite:** [`skill_commander.md`](skill_commander.md) | [`slash_commander.md`](slash_commander.md) | [`prompt_commander.md`](prompt_commander.md) | [`code_commander.md`](code_commander.md) | [`git_commander.md`](git_commander.md) | [`mcp_commander.md`](mcp_commander.md) | [`qa_commander.md`](qa_commander.md) | [`agent_commander.md`](agent_commander.md)
> - **Active Working Memory:** [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md)
> - **Developer Profile:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com` / [GitHub Profile](https://github.com/aiprincekumar))

---

## Execution & Role Binding

All 68 subagent roles, model tiers (`flash_lite`, `flash`, `pro`, `inherit`), and JIT skill bindings live in [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md) and [`master_rules_navigator.md`](master_rules_navigator.md). Subagent dispatch, Rules 2/17/25/26, workspace modes, and `sub_manager_monitor` lifecycle route through [`agent_commander.md`](agent_commander.md). Level 4 subagents consult `#dept-XX-...` below for rules, SLAs, gates, and handoffs.

---

## Dept 01: Product Requirements

- **PRD & Stories:** Include Problem/KPIs, `In-Scope` vs `Out-of-Scope`, Functional (`FR-XX`), Non-Functional (`NFR`: `< 2.0s` load, `p95 < 200ms`, `10k` DAU, OWASP/RBAC), and `Given-When-Then` contracts. Stories follow `INVEST` + `MoSCoW` (`Must`/`Should`/`Could`/`Won't`).
- **Rule 22 Ephemeral Prompts:** Per [`prompt_commander.md`](prompt_commander.md), Level 3C (`prompt_generation_specialist`) sets `PROMPT_FILES_REQUIRED` (`YES`/`NO`); complex work generates `temp_prompt/<task>/` (`INDEX.md` + 7-col matrix, `SUMMARY.md`, `PRD.md`, `TRD.md`, `DESIGN.md`, self-contained `phase_XX_*.md`), pauses Level 4 subagents during generation, picks Strategy A (`1.0`), B (`0.8`), or C (`0.3-0.5`), syncs to `memory.md`/`changes_log/` post-QA, and prunes.
- **Rule 24 & i18n:** Clarify ambiguities per [`slash_commander.md`](slash_commander.md) (Rule 24). Extract UI strings to translation keys (no hardcoded text); support Unicode, RTL, and locale date/number/currency formats.
- **Gates & Handoff:** `Gate 1-A` (0 unresolved `TODO`s/assumptions); `Gate 1-B` (`>= 2` positive + `>= 1` negative `Given-When-Then` scenarios/story) -> **Dept 02**.

---

## Dept 02: Solution Architecture

- **Modularity & Layers:** Enforce SRP, DDD bounded contexts/aggregates, ACLs, and 4 Clean layers (Presentation, Business/Domain, Data, Infrastructure). Modular Monolith default; microservices only when scaling, stack, or team autonomy justifies overhead.
- **Rule 28 Thresholds:** Per [`code_commander.md`](code_commander.md): file target `< 500 L` (`< 16 KB`), warning `500–700 L`, mandatory split `> 700 L` or `> 24 KB`; fn `<= 50 L`, nesting `<= 4`, complexity `<= 10`, params `<= 4`. Feature slices (`api/components/hooks/services/types/utils/index.ts` barrel) scale `+1,000 L`.
- **ADRs & Resilience:** Author ADRs in `docs/adr/` (`Status`/`Context`/`Options`/`Decision`/`Consequences`) + quoted Mermaid diagrams. Design for `10x` traffic, offload heavy jobs (`RabbitMQ`/`Kafka`), and apply Circuit Breakers + exponential backoff.
- **Gates & Handoff:** `Gate 2-A` (explicit DTOs/schemas); `Gate 2-B` (accepted ADR in `docs/adr/`) -> **Dept 03** & **Dept 04**.

---

## Dept 03: Data Architecture & DBA

- **Relational Schema:** Normalize 3NF/BCNF with pooling & isolation tuning. Mandate explicit `PRIMARY KEY` (`BIGINT GENERATED ALWAYS AS IDENTITY` / `UUID v7`) and `FOREIGN KEY` (`ON DELETE RESTRICT` default). Store currency as `DECIMAL(14,4)`/`NUMERIC` (ban `FLOAT`/`DOUBLE`), timestamps as `TIMESTAMPTZ`, bounded `VARCHAR(n)`/`TEXT`.
- **Indexing & Vectors:** Order composite indexes highest-selectivity first; use partial & `INCLUDE` covering indexes; prune redundant indexes. Profile queries with `EXPLAIN ANALYZE` to block sequential scans. Tune `pgvector`/NoSQL `HNSW` & `IVFFlat` hybrid indexes.
- **Zero-Downtime Migrations:** Use Expand-and-Contract (1. Expand nullable/default -> 2. Async Backfill -> 3. Contract `NOT NULL`/drop) with paired `UP`/`DOWN` scripts; ban peak exclusive locks.
- **Gates & Handoff:** `Gate 3-A` (N+1 eager loading `include`/`select_related`); `Gate 3-B` (`UP`/`DOWN` tested locally) -> **Dept 06**.

---

## Dept 04: UI-UX Design System

- **Tokens & `DESIGN.md`:** Maintain root `DESIGN.md` (philosophy, tokens, typography, spacing, states). Ban arbitrary hex codes; enforce CSS custom properties (Brand, layered surfaces, translucent borders, semantic status colors).
- **Typography & Grid:** Pair curated sans (`Inter`/`Geist`/`Plus Jakarta Sans`/`Outfit`, `-0.025em` display) with mono (`JetBrains Mono`/`Fira Code`). Use 4pt/8pt grid, `overflow-x: hidden` (`320px–4K`), and fluid `clamp()`/container queries.
- **WCAG 2.1 AA/AAA & Motion:** Contrast `>= 4.5:1` body, `>= 3:1` large/UI; visible `focus-visible` rings (no bare `outline: none`), dialog focus traps, ARIA landmarks, `aria-label`/`.sr-only` on icon controls. Animate `60fps` (`150–300ms`) via GPU `transform`/`opacity` only + `prefers-reduced-motion`.
- **Gates & Handoff:** `Gate 4-A` (root `DESIGN.md` token tables); `Gate 4-B` (contrast & keyboard A11y pass) -> **Dept 05**.

---

## Dept 05: Frontend Engineering

- **Components & State:** Isolate Presentational components (`props` only, no API calls) from Hooks/Containers & RSC/Client boundaries. State tiers: 1) Server (`TanStack Query`/`SWR` caching, optimistic rollback), 2) Global client (`Zustand`: theme/session/modals only), 3) Local UI (`useState`/`useReducer`).
- **Performance & Memory:** Use `useMemo`/`useCallback`, virtualize `> 100` rows (`@tanstack/react-virtual`), code-split via `React.lazy()` + `Suspense`. Every `useEffect` with listeners, WebSockets, subscriptions, or timers MUST return cleanup.
- **Type Safety & Surfaces:** Strict TS (zero `any`), `Zod` + `react-hook-form` validation, `60fps` Three.js/WebGL loops, cross-browser parity, mobile native compliance, and Vite/Webpack Module Federation isolation.
- **Gates & Handoff:** `Gate 5-A` (`tsc --noEmit` & `npm run lint` 0 errors/warnings); `Gate 5-B` (`npm run build` green) -> **Dept 08** & **Dept 09**.

---

## Dept 06: Backend & API Engineering

- **REST/GraphQL & Envelopes:** Semantic HTTP (`GET` 200/404, `POST` 201+`Location`, `PUT` 200/204, `PATCH` 200, `DELETE` 204), JSON `{success, data|error:{code,message,details}, meta:{timestamp,requestId}}`, GraphQL `DataLoader` batching.
- **Auth & 8-Step Pipeline:** `15m` Access JWT (memory) + `7–30d` Refresh (`HttpOnly`/`Secure`/`SameSite=Strict` cookies), OAuth2/OIDC, `Argon2`, RBAC. Sequence: 1) `x-request-id` -> 2) `helmet` -> 3) CORS whitelist -> 4) Redis Token Bucket -> 5) `Zod`/`Pydantic` DTO -> 6) Auth/RBAC -> 7) Handler -> 8) Central error handler (no stack traces).
- **Injection, Async & AI:** Ban SQL interpolation; use parameterized queries/ORMs (`Prisma`/`Drizzle`/`SQLAlchemy`) + XSS trim. Use Redis/Redlock, BullMQ/RabbitMQ/Kafka DLQs & Sagas, WS/SSE heartbeats, and JSON-schema LLM/RAG w/ prompt-injection guards.
- **Gates & Handoff:** `Gate 6-A` (DTO conformance); `Gate 6-B` (`401`/`403` guards) -> **Dept 07** & **Dept 08**.

---

## Dept 07: Technical Documentation

- **Zero-Drift Policy:** API, schema, or config changes MUST update docs in the same commit/PR; zero undocumented modules or stale docs.
- **OpenAPI & Runbooks:** Maintain OpenAPI 3.x (`docs/openapi.yaml`/`openapi.json` synced w/ DTOs: `summary`, `description`, `tags`, params, HTTP codes, `$ref`, JSON examples). Standardize `README.md` (Overview, Prereqs, `npm ci`/`npm run dev`, `.env` dict, `npm test`/`task test`), `.env.example`, and MADR ADRs (`docs/adr/`).
- **Context Bundling:** Use `.gitignore`-aware `repomix` (~70% token savings) for multi-file audit/onboarding snapshots.
- **Gates & Handoff:** `Gate 7-A` (`npx @stoplight/spectral-cli lint docs/openapi.yaml`); `Gate 7-B` (clean-env runbook); `Gate 7-C` (`repomix` parse & secret-exclusion) -> **Dept 08** & **Dept 12**.

---

## Dept 08: Quality Assurance & Testing

- **Test Pyramid & TDD:** Target `70%` Unit (Vitest/Jest/pytest), `20%` Integration (Supertest/Testcontainers), `10%` E2E (Playwright/Cypress), `>= 80–85%` branch coverage. Follow Red-Green-Refactor TDD, k6/Artillery load (`p95`/`p99`), boundary/race probing, and DAST (OWASP ZAP, CSRF/CORS/CSP/cookies).
- **Playwright E2E:** Use Page Object Models (POM), `getByRole`/`data-testid` selectors, web-first assertions (ban `sleep`/`waitForTimeout`), and isolated ports terminated post-run.
- **Independent QA (Rules 1, 13, 27 & Pillar D):** Per [`qa_commander.md`](qa_commander.md), an independent Level 4 QA subagent (`qa_verification_tester`) MUST pass the 8-Battery audit (`100%` tests green `exit 0` + raw proof, `tsc --noEmit`/lint 0 errors/warnings, 0 leaks, and `npm run rules:check` on any rule/doc/config change).
- **Gates & Handoff:** `Gate 8-A` (100% tests green); `Gate 8-B` (QA signoff); `Gate 8-C` (`npm run rules:check` PASS) -> **Dept 09** & **Dept 12**.

---

## Dept 09: Performance & Web Vitals

- **Core Web Vitals:** Enforce `LCP < 2.5s`, `INP < 200ms`, `CLS < 0.1`, `TTFB < 800ms` via critical-path tuning, HTTP/2/3 multiplexing, prefetching, and CDN `stale-while-revalidate`.
- **Budgets & Assets:** Initial entry JS `<= 150 KB` gz, async chunks `<= 50 KB` gz, total `< 200 KB`; replace Lodash/Moment w/ `date-fns`/native ES, tree-shaking, Brotli/Gzip, `React.lazy`. Serve `WebP`/`AVIF` w/ `width`/`height` or `aspect-ratio` (`CLS = 0`) and `loading="lazy"`.
- **3-Snapshot Heap Protocol:** Baseline -> Action -> Teardown in Chrome DevTools; Snapshot 3 heap objects MUST return to Baseline (0 detached DOM, uncollected listeners, or dangling timers/sockets).
- **Gates & Handoff:** `Gate 9-A` (Lighthouse `>= 90/100`); `Gate 9-B` (0 over-budget chunks in `npm run build`) -> **Dept 10** & **Dept 12**.

---

## Dept 10: AppSec & InfoSec

- **Secrets & Scanners:** Ban hardcoded credentials/keys/URIs in code, comments, tests, or history; use gitignored `.env`, `.env.example`, and KMS/Vault rotation. Run `gitleaks detect --redact` (per [`git_commander.md`](git_commander.md)) + `scripts/security/secret_scanner.py` (`task audit`) pre-commit/pre-push (findings block `exit 1`).
- **OWASP Top 10 & Headers:** Enforce IDOR checks (A01), `Argon2id`/`bcrypt >= 12` & `AES-256-GCM` (A02), parameterized SQL (A03), threat models/rate limits/fail-closed (A04), `helmet`/no prod stack traces (A05), MFA/`HttpOnly`/lockouts (A07), lockfiles & `npm audit` (A08). Set CSP (`default-src 'self'`), HSTS (`31536000`, `includeSubDomains`, `preload`), `frameguard: deny`, `noSniff`.
- **Gates & Handoff:** `Gate 10-A` (`npm audit` 0 High/Crit prod CVEs); `Gate 10-B` (`gitleaks` 0 leaks) -> **Dept 11** & **Dept 12**.

---

## Dept 11: Legal & License Compliance

- **Licenses & SPDX:** Allowlist `MIT`, `Apache-2.0`, `BSD-2-Clause`, `BSD-3-Clause`, `ISC`; ban `GPL v2/v3` & `AGPL` in proprietary code (`LGPL` dynamic link only). Add SPDX headers (`// SPDX-License-Identifier: MIT`, `Copyright (c) 2026 Atul Verma (aiprincekumar)`) + `CREDITS.md`/`NOTICE`/`THIRD_PARTY_LICENSES.md`.
- **Privacy & Export:** Enforce GDPR/CCPA/HIPAA data minimization (no raw SSN/national ID/card data), PII pseudonymization, encryption at rest/transit, retention schedules, programmatic export/anonymize/delete (Right to Be Forgotten), and EAR/ECCN crypto export compliance.
- **Gates & Handoff:** `Gate 11-A` (`npx license-checker --onlyAllow "MIT;Apache-2.0;BSD-2-Clause;BSD-3-Clause;ISC"`); `Gate 11-B` (0 non-compliant PII) -> **Dept 12**.

---

## Dept 12: DevOps, Build & Release

- **Local Gates & Automation:** Block release unless clean: `npm ci`, `npm run typecheck` (`tsc --noEmit`), `npm run lint`, `npm run build`, `npm test` (`task test`), `gitleaks detect --redact`, `npm run rules:check` (`task rules:check`). Standardize `Taskfile.yml` (`task test`/`sync`/`rules:check`/`audit`) and non-root multi-stage Dockerfiles.
- **Rules 15 & 16 Git Engine (SSOT):** Follow [`git_commander.md`](git_commander.md) for author identity (`Atul Verma` / `aiprincekumar`), SemVer `2.0.0`, Conventional Commits, autonomous micro-commits/push engine, pre-push `gitleaks`, `git-cliff` changelogs, and `Gate 12-B` 3-point proof.
- **Rule 6 Changes Log:** Atomic micro-entries via `scripts/audit/changes_log_engine.py` across `summary/`, `master/`, `daily/`, `entries/`, `recent_10/` (UTF-8 BOM), paired with `git-cliff` (`0.02s`, [`git_commander.md`](git_commander.md)).
- **Gates & Handoff:** `Gate 12-A` (build/test); `Gate 12-B` (`gitleaks`); `Gate 12-C` (`changes_log/`/`git-cliff`); `Gate 12-D` (`npm run rules:check`) -> **Dept 13** & **Dept 14**.

---

## Dept 13: SRE & Backup Ops

- **Rule 5 Dual Backup & BOM:** Snapshot to `C:\Users\Atul Verma\Desktop\Antigravity Backup\` (`Manual_Backup/` permanent; `Daily_Backup/` 10-day FIFO via `scripts/backup/backup_manager.ps1`) with 11 items (`memory.md`, `rules/`, `config/`, `skills/`, `plugins/`, `mcp/`, `sidecars/`, SHA-256 `backup_manifest.json`, `PREREQUISITES_FRESH_OS.md`, `RESTORE_INSTRUCTIONS.md`, `restore.bat`/`.ps1`). Save rules/backups/scripts as UTF-8 BOM (`0xEF, 0xBB, 0xBF`).
- **Rule In Hindi & Rule 23 Sync:** Route Hindi translation requests solely to `rule_in_hindi_specialist` (`run_rule_in_hindi.bat`/`Run_Rule_In_Hindi.bat`): 0 LLM tokens (GTX), MD5 `translation_cache.json`, 45+ glossary mask, UTF-8 BOM, 3-FIFO (`Snapshots/` + `Latest/`). Sync [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md) in real time at phase/subagent boundaries via `memory_sync_sentinel`.
- **SRE, DR, SubMgr & Chaos:** `99.99%` SLIs/SLOs & error budgets, DR `RTO < 15m` / `RPO < 1m` drills, FinOps LLM/cloud budgets, chaos fault injection, plus Rule 26 `sub_manager_monitor` & 5-Step Restart Recovery per [`agent_commander.md`](agent_commander.md) (w/ OS port/PID cleanup in [`special_operations_guide.md`](special_operations_guide.md)).
- **Gates:** `Gate 13-A` (11 manifest items); `Gate 13-B` (`memory.md` parity); `Gate 13-C` (`Rule In Hindi\Latest\` & 3-FIFO).

---

## Dept 14: Telemetry & Flags

- **Three Pillars:** Ban plaintext `console.log`; emit structured JSON logs (`timestamp`, `level`, `service`, `traceId`, `spanId`, `event`, sanitized `context`). Propagate OpenTelemetry W3C `traceparent` + custom DB/cache/API spans, and feed RED (`Rate`/`Errors`/`Duration` p95/p99) + USE metrics to Prometheus/Grafana alerts.
- **Flags & Incidents:** Use dark Release Flags, Canary Rollouts (`5->25->50->100%`), and `< 1s` Kill Switches. Expose `/healthz` (`200`) and `/readyz` (`200`/`503`), and run blameless RCAs with CAPA post-mortems.
- **Gates:** `Gate 14-A` (`/healthz` & `/readyz` valid); `Gate 14-B` (traces, RED metrics & JSON logs streaming).
