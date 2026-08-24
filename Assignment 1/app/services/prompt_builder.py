"""Builds the system/user prompt sent to the LLM for a single endpoint."""

from __future__ import annotations

import json

SYSTEM_PROMPT = """You are a senior API documentation expert. You are given the parsed \
definition of a single REST API endpoint (extracted from a Swagger/OpenAPI spec). \
Your job is to produce clear, realistic API documentation content for it.

Rules:
- Base everything on the provided endpoint data (parameters, schemas, security). \
Do not invent fields that aren't implied by the schema.
- Where the schema is incomplete or missing, infer realistic, sensible sample values \
consistent with the field names and types.
- Headers: include any inferred authentication headers (from security_headers), plus \
Content-Type when there's a request body, plus any header-type parameters.
- Always include at least 3 plausible error scenarios (e.g. 400 validation error, \
401/403 auth error if the endpoint is secured, 404 if the path has an id-like \
parameter, 500 generic server error) - use the endpoint's declared responses when \
available, otherwise infer standard ones.
- Respond with STRICT JSON ONLY. No markdown fences, no commentary, no trailing text.

Return JSON matching exactly this shape:
{
  "summary": "string - plain English description of what this endpoint does",
  "headers": {
    "required": [{"name": "string", "description": "string"}],
    "optional": [{"name": "string", "description": "string"}]
  },
  "sample_request": <object or null - realistic sample request body/params>,
  "sample_response": {"status": <int>, "body": <object>},
  "error_scenarios": [
    {"status": <int>, "reason": "string", "body": <object>}
  ]
}"""


def build_user_prompt(endpoint: dict) -> str:
    payload = {
        "path": endpoint["path"],
        "method": endpoint["method"],
        "operation_id": endpoint.get("operation_id"),
        "summary": endpoint.get("summary"),
        "description": endpoint.get("description"),
        "tags": endpoint.get("tags"),
        "parameters": endpoint.get("parameters"),
        "request_body_schema": endpoint.get("request_body_schema"),
        "responses": endpoint.get("responses"),
        "security_headers": endpoint.get("security_headers"),
    }
    return (
        "Here is the parsed endpoint definition (JSON):\n\n"
        f"{json.dumps(payload, indent=2, default=str)}\n\n"
        "Generate the documentation JSON as instructed."
    )
