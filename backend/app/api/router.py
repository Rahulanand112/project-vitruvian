"""Aggregate API router.

Feature routers are mounted here so ``main.py`` stays free of route detail.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import (
    body,
    bodymodel,
    catalogue,
    fit,
    health,
    measurement,
    surface,
    validation,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(catalogue.router)
api_router.include_router(body.router)
api_router.include_router(measurement.router)
api_router.include_router(bodymodel.router)
api_router.include_router(surface.router)
api_router.include_router(validation.router)
api_router.include_router(fit.router)
