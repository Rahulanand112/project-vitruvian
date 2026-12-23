"""ASGI entrypoint for deploying the API on Vercel.

Vercel runs the backend as a serverless function rather than as the long-lived
process `start.py` starts, so it needs a module exposing a top-level ``app``.

This lives at the repository root rather than inside ``backend/`` for one
reason: the catalogue seed is at ``data/seed/catalogue.json``, outside the
backend package, and the function's bundle is rooted where this file sits.
Rooting the service here keeps the seed reachable without copying it.

Two things differ from a local run, both set in ``vercel.json``:

* ``VITRUVIAN_DATABASE_URL`` points into ``/tmp``. A function's filesystem is
  read-only apart from that directory, so the database cannot live beside the
  code. ``/tmp`` does not persist between instances, which is why the app
  seeds an empty catalogue on startup.
* ``VITRUVIAN_ENV`` is production, which at present only labels the startup
  log line. The interactive API docs stay available at ``/docs``; nothing in
  the app switches them off, and on a demonstration deployment they are worth
  having.

The frontend is not served from here. It is a separate static build and
Vercel routes to it; see the rewrites in ``vercel.json``.
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.main import create_app  # noqa: E402  (path set above)

app = create_app()
