"""Body measurement bounds and review.

Two endpoints, both read-only and both stateless. Nothing a body profile
contains is written anywhere: ``/validate`` reads a profile, returns what is
worth confirming about it, and forgets it.

These exist so the interface has no copy of the bounds. A second set of
limits in TypeScript would be the first thing to drift, and it would drift
silently - the form would accept a value the API then refused, or warn about
one the engine was perfectly happy with.
"""

from __future__ import annotations

from fastapi import APIRouter, Body, Query
from pydantic import BaseModel

from app.domain.enums import BodySite, BodyType
from app.domain.measurement.plausibility import (
    MeasurementRange,
    MeasurementWarning,
    ranges_for,
    warnings_for,
)
from app.schemas.body import BodyProfileInput

router = APIRouter(prefix="/body", tags=["body"])


@router.get(
    "/measurement-ranges",
    response_model=list[MeasurementRange],
    summary="Bounds for each measurement, for one body type",
)
def get_measurement_ranges(
    body_type: BodyType = Query(
        default=BodyType.MALE,
        description="Whose labels and typical range to return.",
    ),
) -> list[MeasurementRange]:
    """Every site's hard and typical bounds.

    The hard bounds are what the API refuses; the typical bounds are what this
    project's proportional model was written around. The labels follow the body
    type, so a female profile is asked for a bust rather than a chest.
    """
    return list(ranges_for(body_type))


class ProfileReview(BaseModel):
    """What is worth confirming about a profile, if anything.

    An empty ``warnings`` list is a meaningful answer, not a missing one: it
    says every value is inside the range the model was written for and no two
    of them disagree.
    """

    body_type: BodyType
    warnings: list[MeasurementWarning]
    checked_sites: list[BodySite]


@router.post(
    "/validate",
    response_model=ProfileReview,
    summary="Review a profile's measurements",
)
def validate_profile(profile: BodyProfileInput = Body(...)) -> ProfileReview:
    """Report what deserves a second look. Never alters or refuses anything.

    A profile that reaches this endpoint has already passed the hard bounds -
    they are enforced by the request schema, so an impossible value returns 422
    before this function runs. What is left is the softer tier: values outside
    the range this model's proportions were written around, and pairs of values
    that disagree with each other.
    """
    values = {m.site: m.value_cm for m in profile.measurements}
    values.setdefault(BodySite.HEIGHT, profile.height_cm)

    return ProfileReview(
        body_type=profile.body_type,
        warnings=list(
            warnings_for(
                values, profile.body_type, declared_height_cm=profile.height_cm
            )
        ),
        checked_sites=sorted(values, key=list(BodySite).index),
    )
