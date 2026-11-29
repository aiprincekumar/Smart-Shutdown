# MCP Commander Architecture, Schema & Plugin Governance

> **Universal MCP, Plugin Account & Config SSOT (8-Commander Tier-1 SSOT Suite):**
> - **8-Commander Peers:** **Skill** [`skill_commander.md`](skill_commander.md) (`3A`) | **Slash** [`slash_commander.md`](slash_commander.md) (`3B`) | **Prompt** [`prompt_commander.md`](prompt_commander.md) (`3C`) | **Code** [`code_commander.md`](code_commander.md) (`3D`) | **Git** [`git_commander.md`](git_commander.md) (`VCS`) | **QA** [`qa_commander.md`](qa_commander.md) (`QA`) | **Agent** [`agent_commander.md`](agent_commander.md) (`Runtime`)
> - **Core & Ops:** [`foundation_core.md`](foundation_core.md) | [`architecture_recommendation.md`](architecture_recommendation.md) | [`special_operations_guide.md`](special_operations_guide.md)
> - **Nav & Matrix:** [`master_rules_navigator.md`](master_rules_navigator.md) | [`universal_rules.md`](universal_rules.md) | [`dynamic_departments_matrix.md`](dynamic_departments_matrix.md)
> - **Lead Depts (02, 06, 10):** [`departmental_rules.md`](departmental_rules.md) ([Dept 02](departmental_rules.md#dept-02-solution-architecture) | [Dept 06](departmental_rules.md#dept-06-backend-api-engineering) | [Dept 10](departmental_rules.md#dept-10-appsec-infosec))
> - **Active Working Memory:** [`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md)
> - **Developer Profile:** Atul Verma (`aiprincekumar` / `aiprincekumar010100@gmail.com` / [GitHub Profile](https://github.com/aiprincekumar))

---

## 🧭 1. Executive SSOT Mandate & MCP Lifecycle

`mcp_commander.md` is the **Tier-1 Single Source of Truth (SSOT)** governing Model Context Protocol (MCP) servers, `<appDataDir>\mcp\` schema registries, plugin accounts (`list_plugin_accounts`, `AGY_ACCOUNT`), marketplace discovery (`search_marketplace`), and read-only `mcp_config.json` secret discipline across the **8-Commander Tier-1 SSOT Suite**. Sibling rules and Level 4 subagents reference this SSOT instead of duplicating MCP or auth rules inline.

```mermaid
flowchart TD
    NEED["Task Needs External Tool or API"] --> CHECK["Check Local Skills and Installed MCPs"]
    CHECK -->|Installed MCP Match| AUTH["Verify Account and Config Readiness"]
    CHECK -->|Missing External Gap| MKT["Run search_marketplace and Suggest Card"]
    AUTH -->|Sign-In Required| ACC["Run list_plugin_accounts and Prompt User"]
    AUTH -->|Ready| SCHEMA["Read instructions.md and toolName.json"]
    SCHEMA --> CALL["Execute call_mcp_tool or list_resources"]
    CALL --> GATE["Validate Output, Auth, and 429 Limits"]
    GATE -->|Valid| DONE["Deliver Verified Result"]
    GATE -->|Error or Auth Block| FAIL["Fail Closed: Fix Schema or Report Provider"]
```

---

## 📦 2. Installed MCP Inventory, Schema Registry & Plugin Landscape

All MCP endpoints, schema directories, and installed plugins follow the verified environment inventory below (metadata only — zero live credentials).

### 2.1 Verified `mcp_config.json` Servers (Read-Only Metadata Only)

Global MCP config lives at `C:\Users\Atul Verma\.gemini\config\mcp_config.json` (`READ-ONLY` — **NEVER** inspect, print, or copy env values):

| Server Key | Launcher | Env Var Keys (Values Hidden) | Primary SSOT Ownership & Scope |
| :--- | :--- | :--- | :--- |
| **`notion-mcp-server`** | `npx` | `OPENAPI_MCP_HEADERS` | `mcp_commander.md` (Notion OpenAPI transport, 24 schemas) |
| **`github`** | `npx` | `GITHUB_PERSONAL_ACCESS_TOKEN` | `mcp_commander.md` (Remote API/PRs) vs [`git_commander.md`](git_commander.md) (Git CLI) |
| **`stitch-mcp`** | `npx` | `STITCH_API_KEY` | `mcp_commander.md` (MCP transport) vs [`skill_commander.md`](skill_commander.md) (Stitch skills) |
| **`stitch-cli-proxy`** | `npx` | `STITCH_API_KEY` | `mcp_commander.md` (Stitch CLI proxy) vs [`skill_commander.md`](skill_commander.md) |
| **`dak`** | `npx` | *(none configured)* | `mcp_commander.md` (Data Agent Kit setup via `dak-setup`) |

### 2.2 Installed Schema Directories (`C:\Users\Atul Verma\.gemini\antigravity\mcp\`)

All `14` verified `<appDataDir>\mcp\<serverName>\` directories store tool `.json` schemas and optional `instructions.md` files:

| Schema Directory (`<serverName>`) | JSONs | `instructions.md` | Backing Mode | Runtime Readiness |
| :--- | :---: | :---: | :--- | :--- |
| **`canva_canva`** | `40` | `No` | Plugin (`canva`) | Lazy/Auth-gated; waiting on sign-in |
| **`chrome_devtools`** | `31` | `No` | Plugin (`chrome-devtools-plugin`) | Local DevTools MCP (Eager in runtime) |
| **`context7_context7`** | `2` | `Yes` | Plugin (`context7`) | Lazy (`resolve-library-id`, `query-docs`) |
| **`data-agent-kit-plugin_dak-data-agent-kit`** | `0` | `No` | Plugin (`data-agent-kit-plugin`) | Empty dir; pending `dak-setup` |
| **`data-agent-kit-plugin_dak-notebook`** | `9` | `No` | Plugin (`data-agent-kit-plugin`) | Lazy (`list_cells` .. `get_cell_outputs`) |
| **`data-agent-kit-plugin_dak-viz`** | `0` | `No` | Plugin (`data-agent-kit-plugin`) | Empty dir; pending `dak-setup` |
| **`gemini-api_gemini-api-docs`** | `2` | `Yes` | Plugin (`gemini-api`) | Docs (`gemini_search_docs`, `gemini_get_doc`) |
| **`github`** | `26` | `No` | Config (`npx`) | Lazy GitHub REST/GraphQL tools |
| **`github_github`** | `26` | `No` | Plugin (`github`) | Lazy plugin-backed GitHub tools |
| **`mobbin_mobbin`** | `8` | `No` | Plugin (`mobbin`) | Lazy/Auth-gated; waiting on sign-in |
| **`notion-mcp-server`** | `24` | `No` | Config (`npx`) | Lazy Notion OpenAPI tools |
| **`notion_notion`** | `77` | `Yes` | Plugin (`notion`) | Auth-gated; waiting on sign-in |
| **`stitch-cli-proxy`** | `19` | `No` | Config (`npx`) | Lazy Stitch proxy (`create_project` .. `download_assets`) |
| **`stitch-mcp`** | `19` | `No` | Config (`npx`) | Lazy Stitch MCP (`create_project` .. `download_assets`) |

### 2.3 Installed Plugin Landscape (`C:\Users\Atul Verma\.gemini\config\plugins\` — 27 Plugins)

- **MCP-Exposing Plugins (`8`):** `canva`, `chrome-devtools-plugin`, `context7`, `data-agent-kit-plugin`, `gemini-api`, `github`, `mobbin`, `notion`.
- **Google OAuth2 CLI Plugins (`6` — Disconnected):** `gcalendar`, `gdocs`, `gdrive`, `gmail`, `gsheets`, `gslides` (`google (oauth2): not connected` in `list_plugin_accounts`; require Plugins Manager sign-in).
- **Skill, SDK & Design Packs (`13`):** `agent-skills`, `ai-document-suite`, `android-cli-plugin`, `ecc-skills`, `firebase`, `flutter`, `google-antigravity-sdk`, `google-developer-knowledge`, `looker`, `modern-web-guidance-plugin`, `stitch-build`, `stitch-design`, `stitch-utilities`.
- **Readiness Notes:** `dak-data-agent-kit` and `dak-viz` hold `0` schemas until `dak` is configured via `dak-setup`; `canva_canva`, `mobbin_mobbin`, and `notion_notion` await user sign-in.

---

## ⚙️ 3. Execution Protocols: Resolution, Schema-First, Resources & Errors

Agents must minimize context bloat and validate every MCP signature against disk schemas before issuing calls.

### 3.1 Eager vs. Lazy Tool Resolution & Bloat Control

- **Eager vs. Lazy:** Eager servers expose full schemas directly; Lazy servers expose only `<toolName>` identifiers (`notion_notion` `77`, `canva_canva` `40`, `chrome_devtools` `31`, `github` `26`, `notion-mcp-server` `24`, `stitch-mcp` `19`) until invoked via `call_mcp_tool`.
- **Zero-Bloat Mandate:** Read only the `<toolName>.json` files needed for the active step; never bulk-load unused schemas or dump unpaginated responses into context.

### 3.2 Mandatory Schema-First Validation & Invocation

Follow this strict 3-step pipeline before every `call_mcp_tool` execution:
1. **Read Server Instructions:** Inspect `<appDataDir>\mcp\<serverName>\instructions.md` via `read_file` if present (`context7_context7`, `gemini-api_gemini-api-docs`, `notion_notion`).
2. **Read Exact Tool Schema:** Inspect `<appDataDir>\mcp\<serverName>\<toolName>.json` via `read_file` for exact keys, types, enums, and `required` fields. **Never guess schemas.**
3. **Invoke Validated Call:** Execute `call_mcp_tool(ServerName="<serverName>", ToolName="<toolName>", Arguments={...})` adhering strictly to JSON Schema / `Zod` validation (`mcp-server-patterns`).

### 3.3 Resource Discovery (`list_resources` & `read_resource`)

- Enumerate read-only server URIs with `list_resources(ServerName="<serverName>")` and fetch payloads with `read_resource(ServerName="<serverName>", Uri="<uri>")`; never invent resource URIs.

### 3.4 Error Handling, Auth Failures & Rate Limiting

- **400 / Schema Errors:** Re-read `<toolName>.json`, repair missing/typed parameters, and avoid blind retries.
- **401 / 403 / Sign-In Errors:** Stop retries immediately, run `list_plugin_accounts`, and tell the user which provider to reconnect (never bypass auth or probe credentials).
- **429 / Rate Limits:** Apply bounded exponential backoff (`1s`, `2s`, `4s`; max 3 retries) honoring `Retry-After`, then fail closed and narrow query scope (e.g., single-concept `query-docs` calls).
- **Empty Schema Dirs (`0` JSONs):** Do not invoke `call_mcp_tool` on unconfigured dirs (`dak-data-agent-kit`, `dak-viz`); report setup prerequisite instead.

---

## 🔐 4. Plugin Accounts, `AGY_ACCOUNT` & Marketplace Discovery

Plugin CLI invocations, multi-account disambiguation, and missing capability sourcing obey strict discovery and auth boundaries.

### 4.1 Pre-CLI Account Check (`list_plugin_accounts`) & `AGY_ACCOUNT`

- **Mandatory Pre-CLI Audit:** Run `list_plugin_accounts` before calling any plugin CLI (`gcalendar`, `gdocs`, `gdrive`, `gmail`, `gsheets`, `gslides`, `canva`) or diagnosing auth failures.
- **Multi-Account Routing (`AGY_ACCOUNT`):** For providers with multiple connected accounts, prefix sandboxed CLI runs with `AGY_ACCOUNT=<accountName>` using the **internal `name`** from `list_plugin_accounts` — **NEVER** the user-chosen label (e.g., `"personal"`, `"work"`). Omitting it uses the default account.

### 4.2 Reconnect Guidance, Sign-In Cards & `dak` Readiness

- **Provider Reconnect:** When `list_plugin_accounts` shows `not connected` or CLI auth fails, instruct the user to reconnect that **exact provider name** in the **Plugins Manager**.
- **Sign-In Gate Cards:** When `list_plugin_accounts` reports a plugin MCP server awaiting sign-in (`canva_canva`, `mobbin_mobbin`, `notion_notion`), output `<plugin-card catalog-id="<id>"></plugin-card>` (`canva`, `mobbin`, or `notion`) on its own line and stop for user login.
- **`dak` Setup Flow:** If a `SessionStart` hook or task needs Data Agent Kit while `dak-data-agent-kit`/`dak-viz` are empty, run `dak-setup` (`C:\Users\Atul Verma\.gemini\config\plugins\data-agent-kit-plugin\skills\dak-setup\SKILL.md`) interactively via Level 1 CEO (`gcloud` -> ADC -> project ID -> region -> GCP services).

### 4.3 Marketplace Discovery (`search_marketplace`)

- **Discovery Trigger:** When no installed MCP, tool, or skill covers a needed product/SaaS workflow, call `search_marketplace(queries=[...], kind="plugin"|"skill"|"all")` (1–3 short keywords) before building fragile workarounds.
- **Presentation Rules:** Suggest `1` strong match (at most `2` distinct options, or `3` when browsing) with a one-sentence rationale and `<plugin-card catalog-id="<id>"></plugin-card>` on its own line.
- **Hard Guardrails:** Never auto-install plugins yourself; never emit `<plugin-card>` for already-installed entries (tell the user it is installed and to enable it if disabled), except when an auth error requests `<plugin-card>` for sign-in.

---

## 🛡️ 5. Security Sandboxing, Cross-SSOT Arbitration & Hierarchy Integration

MCP usage operates under read-only config locks, zero-secret scanning, deterministic cross-SSOT routing, and 4-Level Command Hierarchy gates.

### 5.1 Read-Only `mcp_config.json` & Zero-Leak Secret Policy

- **Read-Only Invariant:** `C:\Users\Atul Verma\.gemini\config\mcp_config.json` is strictly **READ-ONLY** unless the user explicitly directs config updates; never copy `env` credentials into prompts, logs, rules, or code.
- **Placeholder & `gitleaks` Gate:** Use `${ENV_VAR}` or `<TOKEN>` placeholders exclusively (zero real tokens or credential prefixes in docs/examples); verify `gitleaks detect --redact` and `--no-git --redact` (`0` leaks) alongside `security-review`.

### 5.2 Tool Decision & Cross-SSOT Arbitration Matrix

| Domain | MCP Server / Tool | Peer SSOT / Surface | Arbitration Rule |
| :--- | :--- | :--- | :--- |
| **Library Docs** | `context7_context7` (`resolve-library-id`, `query-docs`) | [`skill_commander.md`](skill_commander.md) (`context7-mcp`) | `mcp_commander.md` governs schema lookup & `call_mcp_tool`; `skill_commander.md` governs mandatory coding-workflow binding (`query-docs` / `query-code`). |
| **GitHub vs VCS** | `github` / `github_github` (`26` MCP tools) | [`git_commander.md`](git_commander.md) (Rules 15 & 16) | Use GitHub MCP for remote APIs (issues, PRs, reviews, code search); use `git` CLI (`commit`, `ls-remote`, `push`, `gitleaks`, `git-cliff`) per [`git_commander.md`](git_commander.md). |
| **Browser vs DevTools** | `chrome_devtools` (`31` tools, `a11y-debugging`, `memory-leak-debugging`) | [`slash_commander.md`](slash_commander.md) (`/browser`) | Use `chrome_devtools` for explicit DevTools audits/heap profiling; route interactive web UI & localhost viewing to `invoke_subagent(TypeName="browser", Model="flash")`. |
| **Google Stitch UI** | `stitch-mcp` / `stitch-cli-proxy` (`19` tools) | [`skill_commander.md`](skill_commander.md) (`stitch-*`) | `mcp_commander.md` governs server transport (`STITCH_API_KEY` env ref) & schemas; `skill_commander.md` governs `design-md`, `react-components`, and `stitch-loop`. |
| **Local Workspace** | `read_file`, `write_file`, `edit_file`, `run_command`, `repomix` | Heavy MCP loops / blind disk scans | Prefer native tools & `repomix` for local files; obey Rules 0 & 21 zero-scan anchoring ([`memory.md`](file:///C:/Users/Atul%20Verma/.gemini/memory.md)) and prohibit blind recursive scans. |

### 5.3 Level 3A Pre-Gate & Level 4 `AUTH-MGR-*` Execution Integration

- **Level 3A Pre-Gate:** Within the Specialist Decision Gate ([`architecture_recommendation.md`](architecture_recommendation.md)), Level 3A (`skill_commander.md`) checks MCP/plugin dependencies (`list_plugin_accounts`, `search_marketplace`), binds `context7-mcp` + domain skills, and escalates disconnected OAuth/sign-in gaps to Level 2 -> Level 1 CEO before execution tokens issue.
- **Level 4 `AUTH-MGR-*` & QA Gate:** Level 4 subagents ([`agent_commander.md`](agent_commander.md)) receive allocated `SKILL.md` paths and scoped `<serverName>` targets from Level 2, enforce schema-first reads (`instructions.md` + `<toolName>.json`), preserve read-only `mcp_config.json`, pass Dept 08 (`verification-loop` via [`qa_commander.md`](qa_commander.md)) + Dept 10 (`gitleaks`, `security-review`) QA, and clear `manage_task` (Rule 26) before completion.

---

## ✅ 6. Verification & Compliance Checklist

- [ ] **Encoding & Size Ceiling:** `<= 16,384 B` optimal (`< 20,480 B` Rule 27 limit), `< 500` lines, single UTF-8 BOM (`0xEF, 0xBB, 0xBF`, `DoubleBOM=False`), pure LF (`CRLF=0`), `0` Devanagari (`[\u0900-\u097F]`).
- [ ] **Structure & Link Integrity:** Balanced triple-backtick fences, quoted Mermaid nodes `id["..."]` (`0` HTML tags), non-empty leaf headings, and `100%` resolving relative / `file:///` links.
- [ ] **Schema & Account Discipline:** `instructions.md` + `<toolName>.json` inspected pre-`call_mcp_tool`; `list_resources`/`read_resource` used for resources; `list_plugin_accounts` checked pre-CLI with `AGY_ACCOUNT=<accountName>` (never display label); `search_marketplace` used for external gaps without auto-install.
- [ ] **Zero-Leak & Cross-SSOT Purity:** `mcp_config.json` read-only (`0` secret values/prefixes); `gitleaks detect --redact` and `--no-git --redact` pass (`exit 0`); cross-SSOT boundaries (`skill_commander.md`, `git_commander.md`, `slash_commander.md`) respected.
