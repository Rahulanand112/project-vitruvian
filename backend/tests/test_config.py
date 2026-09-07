"""Configuration behaviour that the rest of the system depends on."""

from __future__ import annotations

from pathlib import Path

import pytest
from app.core.config import REPO_ROOT, Settings


def test_repo_root_points_at_repository() -> None:
    assert (REPO_ROOT / "backend").is_dir()
    assert (REPO_ROOT / ".gitignore").is_file()


def test_relative_sqlite_path_is_anchored_to_repo_root() -> None:
    settings = Settings(database_url="sqlite:///data/test-anchor.db")
    resolved = settings.resolved_database_url()
    assert resolved.startswith("sqlite:///")
    assert Path(resolved.removeprefix("sqlite:///")).is_absolute()
    assert "data/test-anchor.db" in resolved


def test_absolute_sqlite_path_is_left_alone() -> None:
    absolute = (REPO_ROOT / "data" / "explicit.db").as_posix()
    settings = Settings(database_url=f"sqlite:///{absolute}")
    assert settings.resolved_database_url() == f"sqlite:///{absolute}"


def test_cors_origins_accept_comma_separated_string() -> None:
    settings = Settings(cors_origins="http://a.test, http://b.test")  # type: ignore[arg-type]
    assert settings.cors_origins == ["http://a.test", "http://b.test"]


def test_invalid_log_level_is_rejected() -> None:
    with pytest.raises(ValueError, match="log_level"):
        Settings(log_level="chatty")
