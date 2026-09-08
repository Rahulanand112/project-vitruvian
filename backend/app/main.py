"""FastAPI application factory for Project Vitruvian."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.core.config import REPO_ROOT, Settings, get_settings
from app.core.logging import configure_logging, get_logger
from app.db.session import get_engine
from app.models.catalogue import Base

logger = get_logger(__name__)

DESCRIPTION = """
Garment-body compatibility engine.

Body measurements, garment measurements, fit analysis and cross-brand size
recommendation are all derived from one shared cross-section representation.

**Privacy:** this API never receives body photographs. Pose landmarks and
silhouette widths are computed in the browser; only derived scalars are sent.
""".strip()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    logger.info("Starting %s in %s mode", app.title, settings.env)
    logger.info("Database: %s", settings.resolved_database_url())

    # Create any missing tables. Safe to run on every start: it adds tables
    # that do not exist and leaves existing ones alone. Schema *changes* will
    # need migrations once the shape stops moving.
    Base.metadata.create_all(get_engine())

    yield
    logger.info("Shutting down %s", app.title)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the FastAPI application.

    Accepting an explicit ``settings`` argument keeps the app constructible
    with overridden configuration in tests.
    """
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title="Project Vitruvian API",
        description=DESCRIPTION,
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs",
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router, prefix="/api")

    _mount_frontend(app)

    @app.exception_handler(ValueError)
    async def value_error_handler(_: Request, exc: ValueError) -> JSONResponse:
        """Surface domain validation errors as 422 rather than a bare 500.

        The measurement and fit engines raise ``ValueError`` for physically
        impossible inputs (negative girths, inverted size ranges). Those are
        client mistakes, not server faults.
        """
        logger.warning("Domain validation error: %s", exc)
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    return app


def _mount_frontend(app: FastAPI) -> None:
    """Serve the built frontend, when one has been built.

    This is what lets the packaged project run from a single command: with
    ``frontend/dist`` present the backend serves the interface itself, so the
    only prerequisite is Python. In development the Vite dev server handles
    the frontend instead and this directory does not exist, so the mount is
    simply skipped.

    Mounted last, and only at the root, so every ``/api`` route continues to
    take precedence.
    """
    dist = REPO_ROOT / "frontend" / "dist"
    if not (dist / "index.html").is_file():
        logger.info("No built frontend at %s - serving the API only.", dist)
        return

    app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
    logger.info("Serving the built frontend from %s", dist)


app = create_app()
