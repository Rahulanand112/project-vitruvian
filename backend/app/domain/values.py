"""Validated scalar types.

The fit engine multiplies, subtracts and averages measurements. A single NaN
or negative value entering that arithmetic would propagate silently into a
recommendation, so measurements are validated at construction rather than
checked at the point of use.
"""

from __future__ import annotations

import math
from typing import Annotated

from pydantic import AfterValidator, Field


def _finite(value: float) -> float:
    if not math.isfinite(value):
        raise ValueError("measurement must be a finite number, got NaN or infinity")
    return value


Centimetres = Annotated[float, Field(gt=0, le=400), AfterValidator(_finite)]
"""A positive, finite length in centimetres.

The 400 cm ceiling is a sanity bound, not an anatomical claim: it catches unit
mistakes (millimetres entered as centimetres) without rejecting real values.
"""

SignedCentimetres = Annotated[float, Field(ge=-400, le=400), AfterValidator(_finite)]
"""A finite length difference in centimetres. Ease may be negative."""

UnitInterval = Annotated[float, Field(ge=0.0, le=1.0), AfterValidator(_finite)]
"""A proportion in [0, 1] - confidence, stretch fraction, coverage."""

Score = Annotated[float, Field(ge=0.0, le=100.0), AfterValidator(_finite)]
"""A score in [0, 100]."""
