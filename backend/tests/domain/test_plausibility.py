"""Measurement bounds: what is refused, what is questioned, what is accepted.

The distinction these tests defend is the whole design. A system that refuses
unusual proportions is useless for the people who most need it - the ones a
size chart already fails. A system that accepts anything computes a confident
verdict from a typo. So there are two tiers, and the tests check that each one
stays on its own side of the line.
"""

from __future__ import annotations

import pytest
from app.domain.enums import BodySite, BodyType
from app.domain.measurement.plausibility import (
    MeasurementRange,
    range_for,
    ranges_for,
    rejection_reason,
    warnings_for,
)

from tests.domain.fixtures import FEMALE_REFERENCE_BODY_CM, REFERENCE_BODY_CM

# ---------------------------------------------------------------------------
# Structure
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("body_type", list(BodyType))
def test_every_site_has_bounds(body_type: BodyType) -> None:
    """A site with no entry would silently accept anything."""
    bounds = {r.site for r in ranges_for(body_type)}
    assert bounds == set(BodySite)


@pytest.mark.parametrize("body_type", list(BodyType))
@pytest.mark.parametrize("site", list(BodySite))
def test_the_typical_range_sits_inside_the_hard_range(
    site: BodySite, body_type: BodyType
) -> None:
    """Otherwise a value could be refused and called typical in one breath."""
    bounds: MeasurementRange = range_for(site, body_type)
    assert bounds.min_cm < bounds.typical_min_cm
    assert bounds.typical_min_cm < bounds.typical_max_cm
    assert bounds.typical_max_cm < bounds.max_cm


def test_the_hard_range_is_much_wider_than_the_typical_one() -> None:
    """The hard bounds exist to catch arithmetic, not to describe bodies.

    If they ever narrowed to population width they would start refusing real
    people, which is the failure this project is meant to avoid. Asserting the
    gap keeps that intent visible to whoever next edits the table.
    """
    for body_type in BodyType:
        for site in BodySite:
            bounds = range_for(site, body_type)
            hard_width = bounds.max_cm - bounds.min_cm
            typical_width = bounds.typical_max_cm - bounds.typical_min_cm
            assert hard_width > typical_width * 1.5, site


def test_a_female_profile_is_asked_for_its_bust() -> None:
    assert range_for(BodySite.CHEST_GIRTH, BodyType.FEMALE).label == "Bust"
    assert range_for(BodySite.CHEST_GIRTH, BodyType.MALE).label == "Chest"


def test_the_two_body_types_do_not_share_one_typical_range() -> None:
    """A single table would make the body-type question decorative."""
    differing = [
        site
        for site in BodySite
        if (
            range_for(site, BodyType.MALE).typical_min_cm,
            range_for(site, BodyType.MALE).typical_max_cm,
        )
        != (
            range_for(site, BodyType.FEMALE).typical_min_cm,
            range_for(site, BodyType.FEMALE).typical_max_cm,
        )
    ]
    assert len(differing) == len(list(BodySite))


# ---------------------------------------------------------------------------
# Rejection: only mistakes
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("body_type", "reference"),
    [(BodyType.MALE, REFERENCE_BODY_CM), (BodyType.FEMALE, FEMALE_REFERENCE_BODY_CM)],
)
def test_the_reference_bodies_are_accepted_without_a_word(
    body_type: BodyType, reference: dict[BodySite, float]
) -> None:
    for site, value in reference.items():
        assert rejection_reason(site, value, body_type) is None
    assert warnings_for(reference, body_type) == ()


def test_millimetres_entered_as_centimetres_are_refused() -> None:
    """1000 mm is 100 cm; typed as centimetres it is a chest nobody has."""
    reason = rejection_reason(BodySite.CHEST_GIRTH, 1000.0)
    assert reason is not None
    assert "chest" in reason
    assert "1000" in reason


def test_a_slipped_decimal_point_is_refused() -> None:
    assert rejection_reason(BodySite.WAIST_GIRTH, 8.8) is not None


def test_an_unusual_but_real_body_is_accepted() -> None:
    """The case this system exists for: refusing it would be refusing the point.

    A 145 cm chest is outside the range this model's proportions were written
    around, so it is flagged. It must not be refused, because the
    measurability invariant still holds - the rendered body is scaled to the
    girths given, whatever the proportional assumptions say.
    """
    assert rejection_reason(BodySite.CHEST_GIRTH, 145.0) is None

    warnings = warnings_for({BodySite.CHEST_GIRTH: 145.0})
    assert len(warnings) == 1
    assert warnings[0].sites == (BodySite.CHEST_GIRTH,)
    assert "above" in warnings[0].message


def test_the_message_names_the_site_the_way_the_wearer_sees_it() -> None:
    reason = rejection_reason(BodySite.CHEST_GIRTH, 1000.0, BodyType.FEMALE)
    assert reason is not None and "bust" in reason
    assert "chest" not in reason


# ---------------------------------------------------------------------------
# Warnings: questions, never corrections
# ---------------------------------------------------------------------------


def test_a_warning_states_which_rows_it_is_about() -> None:
    """So the interface can mark the rows rather than print a riddle."""
    warnings = warnings_for(
        {
            BodySite.CHEST_GIRTH: 100.0,
            BodySite.SLEEVE_LENGTH: 50.0,
            BodySite.OUTSEAM_TO_HIP: 55.0,
        }
    )
    pair = [w for w in warnings if len(w.sites) == 2]
    assert pair, "the sleeve/hip disagreement was not reported"
    assert set(pair[0].sites) == {BodySite.SLEEVE_LENGTH, BodySite.OUTSEAM_TO_HIP}
    assert pair[0].detail


def test_a_shoulder_taken_the_wrong_way_is_questioned() -> None:
    """Point-to-point and across-the-back differ by 6-10%, and it shows here."""
    warnings = warnings_for(
        {BodySite.CHEST_GIRTH: 90.0, BodySite.SHOULDER_WIDTH: 46.0}
    )
    messages = " ".join(w.message for w in warnings)
    assert "shoulder span is at least half" in messages


def test_a_neck_and_chest_swapped_between_rows_is_questioned() -> None:
    warnings = warnings_for({BodySite.CHEST_GIRTH: 60.0, BodySite.NECK_GIRTH: 38.0})
    sites = {frozenset(w.sites) for w in warnings}
    assert frozenset({BodySite.NECK_GIRTH, BodySite.CHEST_GIRTH}) in sites


def test_a_length_kept_from_a_different_height_is_questioned() -> None:
    """The one place a stale value hides after a height change.

    Rescaling touches estimates and leaves typed values alone, by design. So a
    shoulder-to-hip the user typed at one height survives a change to another,
    and nothing else in the system would mention it.
    """
    warnings = warnings_for({BodySite.HEIGHT: 150.0, BodySite.OUTSEAM_TO_HIP: 70.0})
    pair = [
        w
        for w in warnings
        if set(w.sites) == {BodySite.OUTSEAM_TO_HIP, BodySite.HEIGHT}
    ]
    assert pair
    assert "%" in pair[0].message


def test_warnings_never_alter_or_refuse_anything() -> None:
    """The contract: a warning is a question. The value is used as given."""
    values = {
        BodySite.HEIGHT: 175.0,
        BodySite.CHEST_GIRTH: 145.0,
        BodySite.NECK_GIRTH: 55.0,
        BodySite.SHOULDER_WIDTH: 60.0,
    }
    before = dict(values)
    warnings = warnings_for(values)

    assert values == before
    assert warnings
    for site, value in values.items():
        assert rejection_reason(site, value) is None


def test_the_bounds_make_no_claim_about_bodies() -> None:
    """The wording is load-bearing, so it is pinned.

    These figures describe this project's modelling assumptions. A sentence
    that read as a judgement about the wearer would be both wrong and, on a
    screen showing someone their own measurements, unkind.
    """
    bounds = range_for(BodySite.CHEST_GIRTH)
    assert "not a statement about bodies" in bounds.typical_note
    for word in ("normal", "abnormal", "healthy", "ideal", "average"):
        assert word not in bounds.typical_note.lower()
        assert word not in bounds.hard_note.lower()


def test_a_profile_described_by_two_different_heights_is_reported() -> None:
    """A capture leaves a height row behind; editing the field does not clear it.

    The field is what every estimate is scaled from, so it wins - but a body
    described by two heights at once is a fault, and nothing else in the
    system would mention it.
    """
    warnings = warnings_for(
        {BodySite.HEIGHT: 175.0, BodySite.CHEST_GIRTH: 100.0},
        declared_height_cm=160.0,
    )
    first = warnings[0]
    assert first.sites == (BodySite.HEIGHT,)
    assert "160" in first.message and "175" in first.message

    # And the declared figure is the one the length rules use, not the row.
    agreeing = warnings_for(
        {BodySite.HEIGHT: 160.0, BodySite.CHEST_GIRTH: 100.0},
        declared_height_cm=160.0,
    )
    assert all(w.sites != (BodySite.HEIGHT,) for w in agreeing)


def test_rounding_alone_never_reports_two_heights() -> None:
    assert (
        warnings_for({BodySite.HEIGHT: 175.4}, declared_height_cm=175.0) == ()
    )
