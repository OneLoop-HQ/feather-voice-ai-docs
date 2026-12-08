# Documentation project instructions

## About this project

- This is the documentation site for **Feather**, an API for voice AI agents (inbound and outbound calls, outbound campaigns) that also covers chat, SMS, and email. It is published at `https://docs.featherhq.com`.
- Built on [Mintlify](https://mintlify.com). Pages are MDX files with YAML frontmatter; configuration lives in `docs.json`.
- The backend that this documents is `agentic-platform-backend` (internal name "CX Platform API"). Its FastAPI app is the source of truth for the API reference — see the **API Reference** section below for how the spec is regenerated after a release.
- Use the Mintlify MCP server, `https://mcp.mintlify.com`, to edit content and settings via MCP.
- Use the Mintlify docs MCP server, `https://www.mintlify.com/docs/mcp`, to query information about using Mintlify via MCP.

## Terminology

- **Agent** — the AI actor customers build. Write "agent" in prose. The API resource is still `/v1/assistants`, and fields use both `agent_id` and `assistant_id`: keep every literal API name (paths, fields, tags, enum values) verbatim in code and JSON.
- **Revision** — an immutable version of an agent's configuration. You activate a revision (`.../revisions/{rev}/activate`); there is no "publish" verb.
- **Conversation** / **session** — a runtime interaction, created via `POST /v1/conversations` (not `/v1/v2/conversations`). Use "conversation".
- **Channel** — how a conversation reaches the agent: voice (phone or browser), SMS, email, chat/webchat, or API.
- **Campaign** — an outbound cadence of steps. Each **step** names the agent that runs it. An **enrollment** is one contact (lead) in a campaign.
- **Disposition** — the outcome label of a conversation, from the platform (telephony outcomes) or from the agent's post-call extraction rules.
- **Post-call extraction** — structured data and dispositions extracted after a conversation, configured per agent revision.
- **Model tier** — the per-agent quality/speed tier (`low`, `medium`, `high`, `extra_high`). Authors never pick a model directly.
- **Call line** — one phone or browser call in progress; organizations have a fixed number.
- **Do-not-contact (DNC)** — the organization's cross-channel block list for voice and SMS.
- **Knowledge base** (KB) — an indexed document collection. API paths are doubled: `/v1/knowledge-base/knowledge-bases/...`.
- **End user** — the person the agent talks to (`end_user_id`). Reserve "user"/"member" for people in the customer's own org (`/v1/identity/members`).
- **Organization** — the tenant. Avoid "account" or "workspace" for it.
- **Policy**, **Tool**, **Integration**, **Evaluator** — use as named by their API resources.

## Style preferences

- Use active voice and second person ("you")
- Keep sentences concise — one idea per sentence
- Use sentence case for headings
- Bold for UI elements: Click **Settings**
- Code formatting for file names, commands, paths, and code references
- Ground every endpoint, field name, and enum value in the current OpenAPI spec (`api-reference/openapi.source.json`) — do not invent request/response shapes
- Base URL in examples is production: `https://api.featherhq.com`; auth header is `x-api-key: <key>`. The sandbox (`api-sandbox.featherhq.com`) is for internal testing only and is closed to customers: never mention it in pages or in the API reference servers.
- Write for developers using the API. Do not add dashboard click-through steps; where no API exists (API key creation, billing payments), give at most one sentence that names the dashboard area.

## Visual design

- The theme follows the brand page at https://featherhq.com/theme: ink on white, Geist and Geist Mono, square UI corners, and colour only from painted skies. `style.css` holds the sky colours and overrides; `snippets/sky-hero.jsx` holds the Introduction hero and its square-signal animation.
- Each sidebar group gets one sky strip above the page title, chosen by page path in `style.css`. When you add a page or move one between groups, update those path selectors to match `docs.json`.

## API Reference

- The API Reference tab is auto-generated from an OpenAPI spec — one interactive page per endpoint.
- `api-reference/openapi.source.json` is the full upstream spec (source of truth).
- `api-reference/openapi.json` is the **curated** spec Mintlify renders. Do not edit it by hand — it is generated.
- `scripts/build-docs-openapi.py` produces the curated spec from the source: it removes operational / vendor-webhook / internal endpoints (Twilio callbacks, SMS inbound/status, health probes, `/_internal/`, etc.) and applies rendering fixes.
- **To update the API reference after a backend release:** follow the export procedure in `README.md` (export fresh from backend `main`; the backend's `openapi/` files are git-ignored and can be stale), then run `python3 scripts/build-docs-openapi.py`.
- To change which endpoints are hidden, edit the rules at the top of that script: `HIDE_TAGS`, `HIDE_OPERATIONS`, `HIDE_PATH_FRAGMENTS`, and `HIDE_SUMMARY_MARKERS`. `TAG_ORDER` sets the order of groups in the API tab.

## Content boundaries

- Document only customer-facing, API-key-callable endpoints. `scripts/build-docs-openapi.py` strips everything else:
  - internal and staff tags (`HIDE_TAGS`), paths containing `/_internal/`, `/internal/`, `/twilio/`, or `/admin/`, and any operation whose summary says "Feather staff only";
  - dashboard-session-only operations (API key create and revoke, onboarding, test chat, billing payments) and staff routes without the marker (`HIDE_OPERATIONS`);
  - workflows (`workflows` and `workflow-playground` tags and the revision flow-graph routes). Workflows are not part of the public docs.
  Do not write prose for anything hidden there.
- Do not document Teams, KB access control or classification, or approvals and handoffs for new conversations: they were removed or are hidden.
- Public browser-side endpoints (the webchat public loader/session/turn dispatcher, mock public dispatcher) are not part of the API-key surface — describe them conceptually only, don't document them as callable API endpoints.
- Use the production base URL in examples; never include real API keys, org IDs, or secrets.
