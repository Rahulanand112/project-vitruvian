"""Logging setup.

A single ``configure_logging`` entry point so log formatting is identical
across the API server, the test suite, and the seed/CLI scripts.
"""

from __future__ import annotations

import logging
import sys

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)-28s | %(message)s"
_DATE_FORMAT = "%H:%M:%S"

_configured = False


def configure_logging(level: str = "INFO") -> None:
    """Install a console handler on the root logger exactly once."""
    global _configured
    if _configured:
        return

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT))

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)

    # uvicorn installs its own noisy access logger; let it propagate to ours.
    logging.getLogger("uvicorn.access").handlers.clear()
    logging.getLogger("uvicorn.error").handlers.clear()

    _configured = True


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
