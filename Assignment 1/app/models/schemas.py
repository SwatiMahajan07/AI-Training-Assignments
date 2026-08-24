from typing import Any, Optional

from pydantic import BaseModel, Field


# ---------- Upload ----------

class EndpointSummary(BaseModel):
    """Lightweight view of an endpoint, used in listings."""

    path: str
    method: str
    operation_id: Optional[str] = None
    summary: Optional[str] = None
    tags: list[str] = Field(default_factory=list)


class UploadSpecResponse(BaseModel):
    spec_id: str
    title: Optional[str] = None
    version: Optional[str] = None
    endpoint_count: int
    endpoints: list[EndpointSummary]
    expires_in_minutes: int


# ---------- Generate ----------

class GenerateRequest(BaseModel):
    spec_id: str
    path: str
    method: str


class HeaderGroup(BaseModel):
    required: list[dict[str, str]] = Field(default_factory=list)
    optional: list[dict[str, str]] = Field(default_factory=list)


class SampleResponse(BaseModel):
    status: int
    body: Any = None


class ErrorScenario(BaseModel):
    status: int
    reason: str
    body: Any = None


class GenerateResponse(BaseModel):
    path: str
    method: str
    summary: str
    headers: HeaderGroup
    sample_request: Any = None
    sample_response: SampleResponse
    error_scenarios: list[ErrorScenario] = Field(default_factory=list)


class ErrorDetail(BaseModel):
    detail: str
