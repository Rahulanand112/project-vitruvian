"""Aggregate API router.

Feature routers are mounted here so ``main.py`` stays free of route detail.
Domain routers (measurement, bodymodel, garment, fit, recommendation, scan)
are added in later phases.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import health

api_router = APIRouter()
api_router.include_router(health.router)
