#!/usr/bin/env python3
"""
Build the curated OpenAPI spec that Mintlify renders for the public API reference.

Reads the full upstream spec (api-reference/openapi.source.json) and writes a
curated copy (api-reference/openapi.json) with operational / vendor-webhook /
internal endpoints removed and a few rendering fixes applied.

To refresh after an API update:
  1. Overwrite api-reference/openapi.source.json with the new upstream spec.
  2. Run:  python3 scripts/build-docs-openapi.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "api-reference", "openapi.source.json")
OUT = os.path.join(ROOT, "api-reference", "openapi.json")

HTTP_METHODS = {"get", "post", "put", "patch", "delete", "head", "options"}

# Whole tags that are operational / internal and never invoked by API consumers.
HIDE_TAGS = {
    "warm-transfer",        # Twilio voice webhooks (vendor -> us)
    "benchmarking-internal",  # internal benchmarking sweeps
    "voice-capacity-override",  # /v1/internal/voice capacity operational overrides
    "platform-config",      # /v1/internal/platform-config staff config
    "traces-admin",         # staff switch for an org's conversation traces
    "onboarding",           # dashboard sign-up and guided-tour state
    "workflows",            # workflows are not part of the public docs
    "workflow-playground",  # workflows are not part of the public docs
}
# Note: the "voice-admin" tag is NOT hidden as a whole. Its staff routes live
# under /admin/ (caught by HIDE_PATH_FRAGMENTS) or carry the staff summary
# marker; /v1/voice/org/entitlements and /v1/voice/org/call-lines are
# customer-callable and must stay visible.

# Operation summaries that mark a route as Feather-staff-only (require_internal).
# Matched case-insensitively against `summary` only: some descriptions mention
# staff for routes that are only conditionally restricted and must stay visible.
HIDE_SUMMARY_MARKERS = (
    "feather staff only",
    "(dev only)",  # returns 404 in production
)

# Individual operations to hide, keyed by (METHOD, path).
HIDE_OPERATIONS = {
    ("POST", "/sms/inbound"),            # inbound SMS webhook (vendor -> us)
    ("POST", "/sms/status/{turn_id}"),   # SMS delivery-status callback (vendor -> us)
    ("GET", "/sms/healthz"),             # health probe
    ("GET", "/health"),                  # health probe
    ("GET", "/ready"),                   # readiness probe
    # Dashboard session only (require_dashboard_session): an API key can never call these.
    ("POST", "/v1/identity/api-keys"),
    ("DELETE", "/v1/identity/api-keys/{key_id}"),
    ("POST", "/v1/onboarding"),
    ("POST", "/v1/conversations/test-chat"),
    ("POST", "/v1/billing/portal"),
    ("POST", "/v1/billing/payg/card"),
    ("POST", "/v1/billing/payg/portal"),
    ("POST", "/v1/billing/payg/topups"),
    ("PUT", "/v1/billing/payg/auto-topup"),
    ("POST", "/v1/billing/payg/addons"),
    # Staff only (require_internal) without the summary marker.
    ("POST", "/v1/top-questions/runs"),
    ("GET", "/v1/ask-feather/limits"),
    ("PUT", "/v1/ask-feather/limits"),
    # Staff only through an inline `await require_internal(auth)` call.
    ("POST", "/v1/communication/sip-trunks"),
    ("PATCH", "/v1/communication/sip-trunks/{sip_trunk_id}"),
    ("DELETE", "/v1/communication/sip-trunks/{sip_trunk_id}"),
    # Workflow flow graph on a revision: workflows are not part of the public docs.
    ("GET", "/v1/assistants/{agent_id}/revisions/{revision_id}/graph"),
    ("PUT", "/v1/assistants/{agent_id}/revisions/{revision_id}/graph"),
    ("POST", "/v1/assistants/{agent_id}/revisions/{revision_id}/graph/ops"),
    # Ask Feather's built-in task list; its path suggests product workflows.
    ("GET", "/v1/ask-feather/workflows"),
}

# Any path containing one of these fragments is operational/internal infra.
HIDE_PATH_FRAGMENTS = ("/_internal/", "/internal/", "/twilio/", "/admin/")

SERVERS = [
    {"url": "https://api.featherhq.com", "description": "Production"},
    {"url": "https://api-sandbox.featherhq.com", "description": "Sandbox"},
]

# Order of tag groups in the API Reference tab (voice-first). Tag names stay
# unchanged because the generated page URLs depend on them. Tags in use but not
# listed here are appended alphabetically, so a new backend tag never disappears.
TAG_ORDER = [
    "assistants", "agent-templates", "voice", "voice-admin", "communication", "campaigns",
    "extraction-schemas", "extractions", "conversations", "sms", "email", "email-drafts",
    "webchat", "knowledge-base", "knowledge-base-connectors", "knowledge-base-governance",
    "knowledge-base-evals", "tools", "integrations", "policies", "hitl", "memory",
    "personas", "library", "mocks", "scenarios", "sim_suites", "simulation_runs", "evals",
    "analytics", "knowledge-gap-analytics", "top-questions", "sessions",
    "conversation-exports", "notifications", "webhooks", "identity", "audit",
    "conversation-retention", "privacy", "billing", "model-router", "mcp-chat",
    "ask-feather",
]


def should_hide(method: str, path: str, op: dict) -> bool:
    tags = op.get("tags") or []
    if any(t in HIDE_TAGS for t in tags):
        return True
    if (method.upper(), path) in HIDE_OPERATIONS:
        return True
    if any(frag in path for frag in HIDE_PATH_FRAGMENTS):
        return True
    summary = (op.get("summary") or "").lower()
    if any(marker in summary for marker in HIDE_SUMMARY_MARKERS):
        return True
    return False


def enforce_apikey_auth(op: dict) -> None:
    """Customers authenticate with an API key only (x-api-key header). Drop the
    HTTPBearer alternative so the generated playground advertises API-key auth
    exclusively."""
    sec = op.get("security")
    if not sec:
        return
    sec = [req for req in sec if "HTTPBearer" not in req]
    op["security"] = sec or [{"APIKeyHeader": []}]


def fix_descriptions(op: dict) -> None:
    """Wrap raw `{...}` JSON examples in fenced code blocks so Mintlify's MDX
    renderer doesn't try to evaluate them as JSX expressions."""
    if op.get("operationId") == "bulkIngest":
        op["description"] = (
            "Unified document ingestion endpoint.\n\n"
            "Accepts a multipart form with:\n"
            "- `manifest` (required): JSON array describing each item\n"
            "- `files` (optional): one or more file uploads, referenced by "
            "`file_index` in the manifest\n\n"
            "Manifest format (JSON array):\n\n"
            "```json\n"
            "[\n"
            '  {"type": "file", "file_index": 0, "title": "Report"},\n'
            '  {"type": "text", "title": "FAQ", "content": "What is..."},\n'
            '  {"type": "file", "file_index": 1, "title": "Old Report", "document_id": "uuid"}\n'
            "]\n"
            "```"
        )


def main() -> int:
    with open(SRC) as f:
        spec = json.load(f)

    # Brand the spec title (upstream ships "CX Platform API").
    spec.setdefault("info", {})["title"] = "Feather API"

    paths = spec.get("paths", {})
    kept = 0
    hidden = 0
    used_tags = set()

    for path in list(paths.keys()):
        item = paths[path]
        for method in list(item.keys()):
            if method.lower() not in HTTP_METHODS:
                continue
            op = item[method]
            if should_hide(method, path, op):
                del item[method]
                hidden += 1
                continue
            fix_descriptions(op)
            enforce_apikey_auth(op)
            for t in (op.get("tags") or []):
                used_tags.add(t)
            kept += 1
        # Drop path entries that no longer have any operations.
        if not any(m.lower() in HTTP_METHODS for m in item):
            del paths[path]

    # Mintlify orders the API sidebar groups by the first path that uses each
    # tag, not by the top-level tag list. Reorder paths by TAG_ORDER (stable
    # within a tag) so the groups follow it, and write the tag list to match.
    def tag_rank(tag: str) -> int:
        return TAG_ORDER.index(tag) if tag in TAG_ORDER else len(TAG_ORDER)

    def path_rank(item: dict) -> tuple:
        tags = [
            t for m, op in item.items() if m.lower() in HTTP_METHODS
            for t in (op.get("tags") or [])
        ]
        best = min(tags, key=lambda t: (tag_rank(t), t)) if tags else ""
        return (tag_rank(best), best)

    spec["paths"] = dict(sorted(paths.items(), key=lambda kv: path_rank(kv[1])))

    # Keep any upstream tag metadata and only tags still in use.
    existing = {t.get("name"): t for t in spec.get("tags", [])}
    ordered = [t for t in TAG_ORDER if t in used_tags]
    ordered += sorted(used_tags - set(TAG_ORDER))
    spec["tags"] = [existing.get(name, {"name": name}) for name in ordered]

    # Only public hosts in the playground (the export also adds localhost).
    spec["servers"] = SERVERS

    # Customers use the API key only; drop the other auth schemes entirely.
    schemes = spec.get("components", {}).get("securitySchemes")
    if schemes:
        spec["components"]["securitySchemes"] = {
            k: v for k, v in schemes.items() if k == "APIKeyHeader"
        }

    with open(OUT, "w") as f:
        json.dump(spec, f, indent=2)
        f.write("\n")

    print(f"kept {kept} operations, hid {hidden}")
    print(f"output: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
