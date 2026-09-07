"""Create the database schema and load seed data.

    node scripts/py.mjs scripts/seed_db.py

Idempotent: safe to run repeatedly.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings  # noqa: E402
from app.core.logging import configure_logging  # noqa: E402
from app.db.session import get_engine, session_scope  # noqa: E402
from app.models.catalogue import Base  # noqa: E402
from app.services.seeding import seed_catalogue  # noqa: E402


def main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)

    print(f"Database: {settings.resolved_database_url()}")
    Base.metadata.create_all(get_engine())
    print("Schema created.")

    with session_scope() as session:
        created = seed_catalogue(session)

    if sum(created.values()) == 0:
        print("Catalogue already seeded - nothing to do.")
    else:
        for entity, count in created.items():
            print(f"  {entity:<14} {count}")


if __name__ == "__main__":
    main()
