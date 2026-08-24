from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.models.schemas import ErrorScenario, GenerateRequest, GenerateResponse, HeaderGroup, SampleResponse
from app.services.cache import spec_cache
from app.services.llm_client import generate_docs_for_endpoint
from app.services.spec_parser import find_endpoint

router = APIRouter(prefix="/generate", tags=["generate"])


@router.post("", response_model=GenerateResponse)
async def generate(req: GenerateRequest):
    parsed = spec_cache.get(req.spec_id)
    if parsed is None:
        raise HTTPException(
            status_code=404,
            detail="spec_id not found or expired. Please re-upload the spec.",
        )

    endpoint = find_endpoint(parsed, req.path, req.method)
    if endpoint is None:
        raise HTTPException(
            status_code=404,
            detail=f"No endpoint found for {req.method.upper()} {req.path} in this spec.",
        )

    try:
        result = generate_docs_for_endpoint(endpoint)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    try:
        return GenerateResponse(
            path=endpoint["path"],
            method=endpoint["method"],
            summary=result["summary"],
            headers=HeaderGroup(**result.get("headers", {})),
            sample_request=result.get("sample_request"),
            sample_response=SampleResponse(**result["sample_response"]),
            error_scenarios=[ErrorScenario(**e) for e in result.get("error_scenarios", [])],
        )
    except (KeyError, TypeError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"LLM response was missing expected fields: {exc}",
        ) from exc
