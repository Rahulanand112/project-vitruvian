"""Health and environment endpoints.

``/health`` is intentionally richer than a bare ``{"status": "ok"}``: it
reports the interpreter and platform actually serving the request. Project
Vitruvian is developed on two machines (Windows x64 and macOS ARM64) and
this endpoint is the fastest way to confirm which one a running server is,
and that both resolve the same configuration.
"""

from __future__ import annotations

import platform
import sys

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import Settings, get_settings

router = APIRouter(tags=["system"])


class RuntimeInfo(BaseModel):
    python_version: str
    platform: str
    machine: str
    processor: str


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    environment: str
    runtime: RuntimeInfo


SERVICE_NAME = "vitruvian-backend"
SERVICE_VERSION = "0.1.0"


@router.get("/health", response_model=HealthResponse, summary="Service health")
def health() -> HealthResponse:
    settings: Settings = get_settings()
    return HealthResponse(
        status="ok",
        service=SERVICE_NAME,
        version=SERVICE_VERSION,
        environment=settings.env,
        runtime=RuntimeInfo(
            python_version=sys.version.split()[0],
            platform=platform.platform(),
            machine=platform.machine(),
            processor=platform.processor() or "unknown",
        ),
    )
