# Feather Docs

The source of the [Feather](https://featherhq.com) developer docs, published at [docs.featherhq.com](https://docs.featherhq.com). Feather is an API for voice AI agents: inbound and outbound calls and outbound campaigns, plus chat, SMS, and email. Built on [Mintlify](https://mintlify.com).

## Structure

- `docs.json` — site configuration and navigation.
- `introduction.mdx`, `authentication.mdx`, `quickstart.mdx` — Get Started pages.
- `concepts/*.mdx` — Core Concepts (agents, conversations, channels, knowledge bases, memory, policies, analytics, privacy).
- `guides/*.mdx` — task-based guides: voice and outbound, channels, integrations, evaluations, webhooks, audit log, billing.
- `api-reference/` — the OpenAPI-driven API reference (see below).
- `AGENTS.md` — writing conventions and terminology for contributors and AI tools.

## API reference

The **API Reference** tab is generated from an OpenAPI spec — one interactive page per endpoint.

- `api-reference/openapi.source.json` — the full upstream spec exported from the backend (source of truth).
- `api-reference/openapi.json` — the **curated** spec Mintlify renders. Generated; do not edit by hand.
- `scripts/build-docs-openapi.py` — produces the curated spec from the source, stripping internal/operational endpoints.

To refresh after a backend release:

1. Export the spec fresh from an up-to-date backend `main`. The backend's `openapi/` files are git-ignored, so a local copy can be stale:

   ```bash
   cd agentic-platform-backend && git checkout main && git pull
   APP_ENV=test uv run python scripts/export_openapi.py
   ```

   Check `info.version` in `openapi/openapi.json`, then copy it to `api-reference/openapi.source.json`.
2. Run `python3 scripts/build-docs-openapi.py`. It prints how many operations it kept and hid.
3. Check for new internal endpoints the rules miss:
   - Search the new spec for summaries that contain "Feather staff only" (hidden automatically) and for new tags.
   - In the backend, run `rg -n "require_internal|require_dashboard_session" src`, including inline `await require_internal(` calls. Add each new staff-only or dashboard-session-only operation to `HIDE_OPERATIONS`.
4. Review the diff of `api-reference/openapi.json`.

## Local development

Install the [Mintlify CLI](https://www.npmjs.com/package/mint) and run it from the repo root (where `docs.json` lives):

```bash
npm i -g mint
mint dev
```

Preview at `http://localhost:3000`. Check for broken links with `mint broken-links`.

## Publishing

Changes deploy automatically when merged to the default branch via the Mintlify GitHub app.
