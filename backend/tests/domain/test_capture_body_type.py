"""A capture must be measured against the body it says it is.

Release 2 added female anatomical levels, female depth-to-width proportions
and a female shoulder correction. Until this pass, none of them reached the
measurement engine: a woman photographing herself was measured at male level
positions, with male proportions, and the result was handed to a fit engine
that then scored it against women's ease bands. The arithmetic ran cleanly
throughout, which is exactly what made it worth testing.
"""

from __future__ import annotations

import pytest
from app.domain.enums import BodySite, BodyType
from app.domain.measurement.anatomy import (
    FEMALE_BUST_LEVEL,
    FEMALE_HIP_LEVEL,
    FEMALE_WAIST_LEVEL,
    levels_for,
)
from app.domain.measurement.engine import (
    assumed_depth_to_width,
    estimate_measurements,
    measured_levels,
)

from tests.domain import capture_fixtures as cf


def _value(result, site: BodySite) -> float:
    estimate = next((e for e in result.estimates if e.site is site), None)
    assert estimate is not None, f"{site} was not estimated"
    return estimate.value_cm


def _measure(body_type: BodyType, **kwargs):
    submission = cf.submission(**kwargs).model_copy(update={"body_type": body_type})
    return estimate_measurements(submission)


# ---------------------------------------------------------------------------
# The levels themselves
# ---------------------------------------------------------------------------


def test_the_engine_measures_at_this_body_type_s_levels() -> None:
    male = {level.name: level.torso_fraction for level in measured_levels(BodyType.MALE)}
    female = {
        level.name: level.torso_fraction for level in measured_levels(BodyType.FEMALE)
    }

    assert female["chest"] == FEMALE_BUST_LEVEL.torso_fraction
    assert female["waist"] == FEMALE_WAIST_LEVEL.torso_fraction
    assert female["hip"] == FEMALE_HIP_LEVEL.torso_fraction

    # Higher bust, higher waist, lower hip. If these ever coincide the body
    # type has stopped meaning anything to the measurement engine.
    assert female["chest"] < male["chest"]
    assert female["waist"] < male["waist"]
    assert female["hip"] > male["hip"]


@pytest.mark.parametrize("body_type", list(BodyType))
def test_the_neck_stays_excluded_for_both_body_types(body_type: BodyType) -> None:
    """Whatever else differs, the neck is not measured from a silhouette."""
    names = {level.name for level in measured_levels(body_type)}
    assert "neck" not in names
    assert "neck" in {level.name for level in levels_for(body_type)}


def test_a_female_capture_is_measured_somewhere_a_male_one_is_not() -> None:
    """The levels must actually change the numbers, not just the table.

    The fixture body changes width down its length, so reading it at different
    heights has to give different girths. If these came out equal, the body
    type would be reaching the table and stopping there.
    """
    male = _measure(BodyType.MALE)
    female = _measure(BodyType.FEMALE)

    differing = [
        site
        for site in (BodySite.CHEST_GIRTH, BodySite.WAIST_GIRTH, BodySite.HIP_GIRTH)
        if _value(male, site) != pytest.approx(_value(female, site))
    ]
    assert differing, "the body type did not reach a single girth"


def test_the_shoulder_correction_follows_the_body_type() -> None:
    """A female shoulder gets the female acromion offset and curvature factor."""
    male = _value(_measure(BodyType.MALE), BodySite.SHOULDER_WIDTH)
    female = _value(_measure(BodyType.FEMALE), BodySite.SHOULDER_WIDTH)

    # Same landmarks, smaller offset and a flatter back arc, so the female
    # correction must land lower from identical input.
    assert female < male


def test_the_shoulder_to_hip_length_follows_the_body_type() -> None:
    """It is measured to the hip *circumference* level, which moves."""
    male = _value(_measure(BodyType.MALE), BodySite.OUTSEAM_TO_HIP)
    female = _value(_measure(BodyType.FEMALE), BodySite.OUTSEAM_TO_HIP)

    # The female hip level sits lower (1.14 against 1.08 of the torso span),
    # so the distance down to it is longer from the same landmarks.
    assert female > male


# ---------------------------------------------------------------------------
# Depth proportions, when no side view was supplied
# ---------------------------------------------------------------------------


def test_the_assumed_depth_comes_from_the_body_model_s_own_table() -> None:
    """One table, not two.

    These ratios used to be duplicated: the same three male numbers in the
    measurement engine and in the cross-section model. Two copies of a
    modelling assumption is one copy too many - they can drift, and while they
    did the female ratios existed in one of them and were unreachable from the
    other.
    """
    from app.domain.bodymodel.cross_section import section_geometry_for

    for body_type in BodyType:
        table = section_geometry_for(body_type)
        for site in (BodySite.CHEST_GIRTH, BodySite.WAIST_GIRTH, BodySite.HIP_GIRTH):
            assert assumed_depth_to_width(site, body_type) == table[site][2]


def test_a_female_bust_is_assumed_deeper_than_a_male_chest() -> None:
    """The assumption that most changes a single-photograph capture."""
    assert assumed_depth_to_width(
        BodySite.CHEST_GIRTH, BodyType.FEMALE
    ) > assumed_depth_to_width(BodySite.CHEST_GIRTH, BodyType.MALE)


def test_a_single_view_female_capture_differs_from_a_male_one() -> None:
    """With no side photograph the depth ratio is the whole shape model."""
    male = _value(_measure(BodyType.MALE, with_side=False), BodySite.CHEST_GIRTH)
    female = _value(_measure(BodyType.FEMALE, with_side=False), BodySite.CHEST_GIRTH)
    assert male != pytest.approx(female)


# ---------------------------------------------------------------------------
# It travels into the profile
# ---------------------------------------------------------------------------


def test_the_result_carries_the_body_type_into_the_profile() -> None:
    """So a capture cannot be paired with the wrong body model afterwards."""
    result = _measure(BodyType.FEMALE)
    assert result.body_type is BodyType.FEMALE
    assert result.to_profile().body_type is BodyType.FEMALE


def test_a_capture_that_does_not_say_is_measured_as_male() -> None:
    """The default everywhere else in the system, so a older client is unchanged."""
    result = estimate_measurements(cf.submission())
    assert result.body_type is BodyType.MALE
