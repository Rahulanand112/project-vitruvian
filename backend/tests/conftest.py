"""Shared test fixtures.

Tests run against a throwaway SQLite file seeded from the real seed data, so
API tests exercise the same catalogue the application ships with rather than a
parallel set of literals that could drift away from it.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session", autouse=True)
def _test_database(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Path]:
    """Point the application at a temporary database for the whole session."""
    db_path = tmp_path_factory.mktemp("db") / "test.db"
    os.environ["VITRUVIAN_DATABASE_URL"] = f"sqlite:///{db_path.as_posix()}"

    # Settings and the engine are cached; clear both so they pick up the
    # override rather than the developer's real database.
    from app.core.config import get_settings
    from app.db.session import get_engine, reset_engine, session_scope

    get_settings.cache_clear()
    reset_engine()

    from app.models.catalogue import Base
    from app.services.seeding import seed_catalogue

    Base.metadata.create_all(get_engine())
    with session_scope() as session:
        seed_catalogue(session)

    yield db_path

    reset_engine()
    get_settings.cache_clear()
    os.environ.pop("VITRUVIAN_DATABASE_URL", None)


@pytest.fixture(scope="session")
def client(_test_database: Path) -> TestClient:
    from app.main import create_app

    return TestClient(create_app())
