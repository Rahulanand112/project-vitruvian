"""ASGI entrypoint for the API on Vercel.

Vercel runs the backend as a serverless function rather than as the
long-lived process ``start.py`` starts, so it needs a module exposing a
top-level ``app``. ``vercel.json`` points at this file and roots the function
at ``backend/``, which is why the catalogue seed lives inside the package: a
bundle of this directory alone still carries the garments to seed from.

Two things differ from a local run, both set in ``vercel.json``:

* ``VITRUVIAN_DATABASE_URL`` points into ``/tmp``. A function's filesystem is
  read-only apart from that directory, so the database cannot sit beside the
  code, and ``/tmp`` does not survive between instances. That is what the
  startup seeding is for: every cold start rebuilds the catalogue from
  ``app/data/catalogue.json``.
* ``VITRUVIAN_ENV`` is production, which at present only labels the startup
  log line. The interactive API docs stay available at ``/docs``; nothing in
  the app switches them off, and on a demonstration deployment they earn
  their place.

The frontend is not served from here. It is a separate static build, and
Vercel routes to it; see the rewrites in ``vercel.json``.
"""

from __future__ import annotations

from app.main import create_app

app = create_app()
