from __future__ import annotations

import json

from fastapi import APIRouter, File, HTTPException, Request, UploadFile

from app.config import settings
from app.models.schemas import EndpointSummary, UploadSpecResponse
from app.services.cache import spec_cache
from app.services.spec_parser import SpecParseError, parse_spec

router = APIRouter(prefix="/spec", tags=["spec"])


@router.post("/upload", response_model=UploadSpecResponse)
async def upload_spec(request: Request, file: UploadFile | None = File(default=None)):
    """Accepts a Swagger/OpenAPI JSON document either as:
    - a multipart file upload (field name 'file'), or
    - a raw JSON body (Content-Type: application/json)

    Parses it, caches it in memory (TTL configured via CACHE_TTL_MINUTES),
    and returns a spec_id to use in subsequent /generate calls.
    """
    if file is not None:
        raw_bytes = await file.read()
        try:
            raw_spec = json.loads(raw_bytes)
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail=f"Uploaded file is not valid JSON: {exc}") from exc
    else:
        try:
            raw_spec = await request.json()
        except json.JSONDecodeError as exc:
            raise HTTPException(
                status_code=400,
                detail="No file uploaded and request body is not valid JSON.",
            ) from exc

    try:
        parsed = parse_spec(raw_spec)
    except SpecParseError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    spec_id = spec_cache.put(parsed)

    return UploadSpecResponse(
        spec_id=spec_id,
        title=parsed["title"],
        version=parsed["version"],
        endpoint_count=len(parsed["endpoints"]),
        endpoints=[
            EndpointSummary(
                path=ep["path"],
                method=ep["method"],
                operation_id=ep.get("operation_id"),
                summary=ep.get("summary"),
                tags=ep.get("tags", []),
            )
            for ep in parsed["endpoints"]
        ],
        expires_in_minutes=settings.cache_ttl_minutes,
    )


@router.get("/{spec_id}/endpoints", response_model=list[EndpointSummary])
async def list_endpoints(spec_id: str):
    parsed = spec_cache.get(spec_id)
    if parsed is None:
        raise HTTPException(
            status_code=404,
            detail="spec_id not found or expired. Please re-upload the spec.",
        )
    return [
        EndpointSummary(
            path=ep["path"],
            method=ep["method"],
            operation_id=ep.get("operation_id"),
            summary=ep.get("summary"),
            tags=ep.get("tags", []),
        )
        for ep in parsed["endpoints"]
    ]
