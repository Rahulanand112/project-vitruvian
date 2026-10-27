"""Measuring a leg, which needs the two legs separated first.

Until the capture could tell one leg from the other there was no way to take
these at all. The torso profile follows the run of silhouette containing the
body's midline, and below the crotch that midline is the *gap* between the
legs - so the existing fallback took the widest run in the row and called it
the body, which measures one leg and labels it the whole person.

These are the measurements trousers are actually fitted on, so the system
either takes them properly or says it could not.
"""

from __future__ import annotations

from itertools import pairwise

import pytest
from app.domain.enums import BodySite, BodyType
from app.domain.measurement.anatomy import (
    ANKLE_HEIGHT_FRACTION,
    KNEE_HEIGHT_FRACTION,
    THIGH_HEIGHT_FRACTION,
)
from app.domain.measurement.engine import estimate_measurements
from app.schemas.capture import LEG_BOTTOM_FRACTION, LEG_TOP_FRACTION

from tests.domain import capture_fixtures as cf

SAMPLES = 81


def leg_profile(anchors_cm: dict[float, float]) -> list[float]:
    """Render a leg width profile in pixels from anchor widths in centimetres."""
    points = sorted(anchors_cm.items())

    def at(fraction: float) -> float:
        if fraction <= points[0][0]:
            return points[0][1]
        if fraction >= points[-1][0]:
            return points[-1][1]
        for (lf, lv), (rf, rv) in pairwise(points):
            if lf <= fraction <= rf:
                weight = (fraction - lf) / (rf - lf)
                return lv * (1 - weight) + rv * weight
        return points[-1][1]

    span = LEG_BOTTOM_FRACTION - LEG_TOP_FRACTION
    return [
        at(LEG_TOP_FRACTION + (i / (SAMPLES - 1)) * span) * cf.PIXELS_PER_CM
        for i in range(SAMPLES)
    ]


# A leg tapering from a 19 cm thigh to an 8 cm ankle.
REFERENCE_LEG = {0.55: 19.0, 0.73: 13.0, 0.95: 8.0}


def _measure(legs: list[float] | None, **kwargs):
    front = cf.front_view()
    if legs is not None:
        front = front.model_copy(update={"leg_widths_px": legs})
    return estimate_measurements(cf.submission(front=front, **kwargs))


def _value(result, site: BodySite) -> float | None:
    estimate = next((e for e in result.estimates if e.site is site), None)
    return estimate.value_cm if estimate else None


LEG_SITES = (BodySite.THIGH_GIRTH, BodySite.KNEE_GIRTH, BodySite.ANKLE_GIRTH)


# ---------------------------------------------------------------------------
# It measures
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("site", LEG_SITES)
def test_each_leg_level_is_estimated_from_the_profile(site: BodySite) -> None:
    result = _measure(leg_profile(REFERENCE_LEG))
    value = _value(result, site)
    assert value is not None and value > 0


def test_the_leg_tapers_the_way_the_silhouette_does() -> None:
    """A thigh is wider than a knee is wider than an ankle.

    Obvious, and worth asserting: a sign error or an inverted index in the
    profile would still produce three plausible-looking girths.
    """
    result = _measure(leg_profile(REFERENCE_LEG))
    thigh = _value(result, BodySite.THIGH_GIRTH)
    knee = _value(result, BodySite.KNEE_GIRTH)
    ankle = _value(result, BodySite.ANKLE_GIRTH)

    assert thigh is not None and knee is not None and ankle is not None
    assert thigh > knee > ankle


def test_a_wider_leg_measures_wider() -> None:
    """The correspondence, which is the whole point."""
    narrow = _measure(leg_profile(REFERENCE_LEG))
    wide = _measure(leg_profile({k: v * 1.25 for k, v in REFERENCE_LEG.items()}))

    for site in LEG_SITES:
        narrow_value = _value(narrow, site)
        wide_value = _value(wide, site)
        assert narrow_value is not None and wide_value is not None
        assert wide_value > narrow_value


def test_the_levels_are_inside_the_profile_that_carries_them() -> None:
    """A level outside the sampled span would silently return nothing."""
    for fraction in (THIGH_HEIGHT_FRACTION, KNEE_HEIGHT_FRACTION, ANKLE_HEIGHT_FRACTION):
        assert LEG_TOP_FRACTION <= fraction <= LEG_BOTTOM_FRACTION


# ---------------------------------------------------------------------------
# And it declines to invent
# ---------------------------------------------------------------------------


def test_no_leg_profile_means_no_leg_measurements() -> None:
    """Rather than a proportional guess.

    The upper arm is estimated from a proportion because the alternative was
    skipping the sleeve-opening comparison entirely. A trouser has four leg
    dimensions, and guessing all of them from the hip would produce a
    confident-looking trouser verdict built on nothing observed.
    """
    result = _measure(None)
    for site in LEG_SITES:
        assert _value(result, site) is None


def test_legs_that_could_not_be_separated_are_a_gap_not_a_zero() -> None:
    """The browser writes a zero where the two legs were touching.

    A zero is not a measurement of a leg with no width; it is the absence of
    one, and treating the two the same would report an ankle girth of zero on
    somebody standing with their feet together.
    """
    profile = leg_profile(REFERENCE_LEG)
    # Blank out the ankle end, as touching legs would.
    for i in range(len(profile) * 3 // 4, len(profile)):
        profile[i] = 0.0

    result = _measure(profile)
    assert _value(result, BodySite.THIGH_GIRTH) is not None
    assert _value(result, BodySite.ANKLE_GIRTH) is None


def test_a_leg_measurement_is_less_confident_than_a_trunk_one() -> None:
    """Because a side photograph cannot supply the depth.

    In profile the two legs overlap completely, so there is no second view to
    measure a leg's depth from - the ratio is a stated assumption with no
    fallback to anything measured. The confidence says so.
    """
    result = _measure(leg_profile(REFERENCE_LEG))

    thigh = next(e for e in result.estimates if e.site is BodySite.THIGH_GIRTH)
    chest = next(e for e in result.estimates if e.site is BodySite.CHEST_GIRTH)

    assert thigh.confidence < chest.confidence
    assert "assumed" in thigh.method
    assert thigh.note and "overlap in profile" in thigh.note


@pytest.mark.parametrize("body_type", list(BodyType))
def test_the_leg_levels_are_measured_for_both_body_types(body_type: BodyType) -> None:
    submission = cf.submission(
        front=cf.front_view().model_copy(
            update={"leg_widths_px": leg_profile(REFERENCE_LEG)}
        )
    ).model_copy(update={"body_type": body_type})

    result = estimate_measurements(submission)
    assert _value(result, BodySite.THIGH_GIRTH) is not None
