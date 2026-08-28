"""
Parses Swagger 2.0 / OpenAPI 3.x JSON into a normalized internal representation.

We deliberately avoid heavy third-party OpenAPI-resolution libraries and instead
implement a small, dependency-free local $ref resolver. This is sufficient for
the vast majority of specs (local refs only - no remote/file refs) and keeps
the project easy to reason about.
"""

from __future__ import annotations

from typing import Any

HTTP_METHODS = {"get", "post", "put", "patch", "delete", "options", "head"}


class SpecParseError(ValueError):
    """Raised when the uploaded document isn't a usable Swagger/OpenAPI spec."""


def _resolve_ref(ref: str, root: dict) -> Any:
    """Resolve a local JSON pointer like '#/components/schemas/Pet'."""
    if not ref.startswith("#/"):
        # External/remote refs are not supported - return a placeholder marker.
        return {"$unresolved_ref": ref}

    parts = ref.lstrip("#/").split("/")
    node = root
    for part in parts:
        part = part.replace("~1", "/").replace("~0", "~")
        if isinstance(node, dict) and part in node:
            node = node[part]
        else:
            return {"$unresolved_ref": ref}
    return node


def resolve_refs(node: Any, root: dict, _seen: set[str] | None = None) -> Any:
    """Recursively walk a structure, replacing $ref pointers with resolved values.

    Guards against infinite recursion on circular refs (e.g. self-referencing
    tree-like schemas) via a `_seen` set of ref strings on the current path.
    """
    _seen = _seen or set()

    if isinstance(node, dict):
        if "$ref" in node and isinstance(node["$ref"], str):
            ref = node["$ref"]
            if ref in _seen:
                return {"$circular_ref": ref}
            resolved = _resolve_ref(ref, root)
            return resolve_refs(resolved, root, _seen | {ref})
        return {k: resolve_refs(v, root, _seen) for k, v in node.items()}

    if isinstance(node, list):
        return [resolve_refs(item, root, _seen) for item in node]

    return node


def _is_openapi3(spec: dict) -> bool:
    return isinstance(spec.get("openapi"), str) and spec["openapi"].startswith("3")


def _extract_security_headers_v2(spec: dict, operation: dict) -> list[dict]:
    """Best-effort extraction of security-related header hints for Swagger 2.0."""
    definitions = spec.get("securityDefinitions", {})
    security = operation.get("security", spec.get("security", []))
    hints = []
    for entry in security:
        for scheme_name in entry.keys():
            scheme = definitions.get(scheme_name, {})
            if scheme.get("in") == "header":
                hints.append({"name": scheme.get("name", "Authorization"), "type": scheme.get("type", "apiKey")})
            elif scheme.get("type") == "basic":
                hints.append({"name": "Authorization", "type": "basic"})
    return hints


def _extract_security_headers_v3(spec: dict, operation: dict) -> list[dict]:
    schemes = spec.get("components", {}).get("securitySchemes", {})
    security = operation.get("security", spec.get("security", []))
    hints = []
    for entry in security:
        for scheme_name in entry.keys():
            scheme = schemes.get(scheme_name, {})
            if scheme.get("type") == "apiKey" and scheme.get("in") == "header":
                hints.append({"name": scheme.get("name", "X-API-Key"), "type": "apiKey"})
            elif scheme.get("type") == "http":
                hints.append({"name": "Authorization", "type": scheme.get("scheme", "bearer")})
            elif scheme.get("type") == "oauth2":
                hints.append({"name": "Authorization", "type": "oauth2"})
    return hints


def parse_spec(raw_spec: dict) -> dict:
    """Parse a raw Swagger/OpenAPI dict into a normalized structure:

    {
        "title": str,
        "version": str,
        "spec_version": "swagger2" | "openapi3",
        "endpoints": [
            {
                "path": str,
                "method": str,
                "operation_id": str | None,
                "summary": str | None,
                "description": str | None,
                "tags": [str],
                "parameters": [...],       # path/query/header params (resolved)
                "request_body_schema": {...} | None,
                "responses": {...},        # resolved response schemas keyed by status
                "security_headers": [...], # inferred auth header hints
            },
            ...
        ]
    }
    """
    if not isinstance(raw_spec, dict):
        raise SpecParseError("Uploaded content is not a valid JSON object.")

    paths = raw_spec.get("paths")
    if not isinstance(paths, dict) or not paths:
        raise SpecParseError("Spec has no 'paths' object - is this a valid Swagger/OpenAPI document?")

    is_v3 = _is_openapi3(raw_spec)
    info = raw_spec.get("info", {})

    endpoints = []
    for path, path_item in paths.items():
        if not isinstance(path_item, dict):
            continue

        # Parameters defined at the path level apply to all methods under it.
        shared_params = path_item.get("parameters", [])

        for method, operation in path_item.items():
            if method.lower() not in HTTP_METHODS or not isinstance(operation, dict):
                continue

            operation_resolved = resolve_refs(operation, raw_spec)
            params = resolve_refs(shared_params, raw_spec) + operation_resolved.get("parameters", [])

            request_body_schema = None
            if is_v3:
                request_body = operation_resolved.get("requestBody", {})
                content = request_body.get("content", {})
                json_content = content.get("application/json", next(iter(content.values()), {}))
                request_body_schema = json_content.get("schema")
                security_headers = _extract_security_headers_v3(raw_spec, operation)
            else:
                body_params = [p for p in params if p.get("in") == "body"]
                if body_params:
                    request_body_schema = body_params[0].get("schema")
                security_headers = _extract_security_headers_v2(raw_spec, operation)

            responses = {}
            for status, resp in operation_resolved.get("responses", {}).items():
                if is_v3:
                    content = resp.get("content", {})
                    json_content = content.get("application/json", next(iter(content.values()), {}))
                    schema = json_content.get("schema")
                else:
                    schema = resp.get("schema")
                responses[status] = {
                    "description": resp.get("description"),
                    "schema": schema,
                }

            endpoints.append(
                {
                    "path": path,
                    "method": method.upper(),
                    "operation_id": operation_resolved.get("operationId"),
                    "summary": operation_resolved.get("summary"),
                    "description": operation_resolved.get("description"),
                    "tags": operation_resolved.get("tags", []),
                    "parameters": [
                        {
                            "name": p.get("name"),
                            "in": p.get("in"),
                            "required": p.get("required", False),
                            "type": p.get("type") or (p.get("schema") or {}).get("type"),
                            "description": p.get("description"),
                        }
                        for p in params
                        if isinstance(p, dict)
                    ],
                    "request_body_schema": request_body_schema,
                    "responses": responses,
                    "security_headers": security_headers,
                }
            )

    if not endpoints:
        raise SpecParseError("No valid operations (GET/POST/PUT/PATCH/DELETE/...) found under 'paths'.")

    return {
        "title": info.get("title", "Untitled API"),
        "version": info.get("version", "unknown"),
        "spec_version": "openapi3" if is_v3 else "swagger2",
        "endpoints": endpoints,
    }


def find_endpoint(parsed_spec: dict, path: str, method: str) -> dict | None:
    method = method.upper()
    for ep in parsed_spec["endpoints"]:
        if ep["path"] == path and ep["method"] == method:
            return ep
    return None
