"""Clearance summarisation: turning a field of radii into reportable facts."""

from __future__ import annotations

import math

import pytest
from app.domain.bodymodel.cross_section import model_from_profile
from app.domain.bodymodel.garment_shell import GarmentShellInput, build_garment_shell
from app.domain.bodymodel.surface import (
    ClearanceField,
    GarmentDimensionInput,
    build_body_surface,
    clearance_between,
)
from app.domain.enums import BodySite, FitVerdict
from app.domain.fit.engine import analyse_garment, analyse_size
from app.domain.fit.geometry import direction_at, summarise_clearance
from app.domain.fit.trace import SizeFitResult
from app.services.geometry import clearance_lookup

from tests.domain.fixtures import body_profile, woven_shirt


def _field(chest: float = 116.0, waist: float = 106.0, hip: float = 110.0) -> ClearanceField:
    body = build_body_surface(model_from_profile(body_profile()))
    shell = build_garment_shell(
        body,
        GarmentShellInput(
            girths=[
                GarmentDimensionInput(dimension="chest_width", equivalent_girth_cm=chest),
                GarmentDimensionInput(dimension="waist_width", equivalent_girth_cm=waist),
                GarmentDimensionInput(dimension="hem_width", equivalent_girth_cm=hip),
            ]
        ),
    )
    return clearance_between(body, shell.torso)


# ---------------------------------------------------------------------------
# Direction naming
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("fraction", "expected"),
    [
        (0.0, "the wearer's left side"),
        (0.25, "the front"),
        (0.5, "the wearer's right side"),
        (0.75, "the back"),
    ],
)
def test_the_cardinal_angles_are_named_from_the_wearers_point_of_view(
    fraction: float, expected: str
) -> None:
    angles = 64
    assert direction_at(round(fraction * angles), angles) == expected


def test_an_angle_just_below_a_full_turn_reads_as_the_left_side_not_the_back() -> None:
    """The naming wraps: 354 degrees is near 0, not near 270."""
    assert direction_at(63, 64) == "the wearer's left side"


def test_direction_naming_needs_a_positive_sample_count() -> None:
    with pytest.raises(ValueError, match="at least one angular sample"):
        direction_at(0, 0)


# ---------------------------------------------------------------------------
# Summarising
# ---------------------------------------------------------------------------


def test_interpolated_levels_are_never_reported() -> None:
    """Interpolated rings smooth the render; they are not findings.

    Naming "chest-waist-1" in an explanation would present a rendering
    artefact as an anatomical observation. Measured levels and derived
    anatomical ones (the shoulder, the abdomen) do belong.
    """
    field = _field()
    summary = summarise_clearance(field)

    assert len(field.rings) > len(summary.regions)

    reported = {r.label for r in summary.regions}
    assert {"Chest", "Waist", "Hip"} <= reported

    interpolated = {r.label for r in field.rings if r.origin == "interpolated"}
    assert interpolated
    assert not (reported & interpolated)
    assert not any("-" in label for label in reported)


def test_the_reported_extremes_match_the_field_they_came_from() -> None:
    field = _field()
    summary = summarise_clearance(field)

    for region in summary.regions:
        ring = field.ring(region.label)
        assert ring is not None
        assert region.minimum_cm == pytest.approx(min(ring.clearances_cm))
        assert region.maximum_cm == pytest.approx(max(ring.clearances_cm))


def test_the_tightest_region_is_the_one_with_the_smallest_minimum() -> None:
    summary = summarise_clearance(_field())
    tightest = min(summary.regions, key=lambda r: r.minimum_cm)
    assert summary.tightest_region == tightest.label


def test_a_garment_smaller_than_the_body_is_reported_as_intersecting() -> None:
    summary = summarise_clearance(_field(chest=90.0, waist=88.0, hip=92.0))
    assert summary.any_intersection is True
    assert any(r.intersects for r in summary.regions)


def test_a_roomy_garment_intersects_nowhere() -> None:
    summary = summarise_clearance(_field(chest=124.0, waist=118.0, hip=120.0))
    assert summary.any_intersection is False
    assert all(r.minimum_cm > 0 for r in summary.regions)


def test_the_mean_clearance_matches_the_ease_it_came_from() -> None:
    """The two representations must agree: mean radial gap == ease / 2*pi.

    This is the invariant that lets the picture and the numbers be shown side
    by side. If it ever failed, the heatmap would be describing a different
    garment from the one the score was computed for.
    """
    profile = body_profile()
    chest_body = profile.get(BodySite.CHEST_GIRTH)
    assert chest_body is not None

    garment_chest = 116.0
    summary = summarise_clearance(_field(chest=garment_chest))
    chest = next(r for r in summary.regions if r.label == "Chest")

    expected = (garment_chest - chest_body.value_cm) / (2.0 * math.pi)
    assert chest.mean_cm == pytest.approx(expected, abs=0.05)


# ---------------------------------------------------------------------------
# Integration with the engine
# ---------------------------------------------------------------------------


def test_the_engine_returns_no_clearance_when_none_is_supplied() -> None:
    """Geometry is optional: the engine still answers without it."""
    garment = woven_shirt()
    result = analyse_size(body_profile(), garment, garment.sizes[0])
    assert result.clearance is None


def test_clearance_does_not_change_the_score() -> None:
    """The decisive property of this integration.

    Clearance is derived from the same girths as ease, so scoring it would
    count one measurement twice. Attaching it must be observationally inert.
    """
    profile = body_profile()
    garment = woven_shirt()
    lookup = clearance_lookup(profile, garment)
    assert lookup is not None

    without = analyse_garment(profile, garment)
    with_geometry = analyse_garment(profile, garment, clearance_for=lookup)

    assert [r.size_label for r in without] == [r.size_label for r in with_geometry]
    for plain, geometric in zip(without, with_geometry, strict=True):
        assert plain.final_score == geometric.final_score
        assert plain.verdict is geometric.verdict
        assert plain.clearance is None
        assert geometric.clearance is not None


def test_a_size_the_engine_scores_lower_is_a_size_the_geometry_finds_tighter() -> None:
    """The two views must not contradict each other in direction.

    They are not independent - that is the point - but a disagreement here
    would mean the conversion between girth and radius had broken.
    """
    profile = body_profile()
    garment = woven_shirt()
    lookup = clearance_lookup(profile, garment)
    assert lookup is not None

    ranked = analyse_garment(profile, garment, clearance_for=lookup)
    scored = [r for r in ranked if r.clearance and r.clearance.regions]
    assert len(scored) >= 2

    best = max(scored, key=lambda r: r.final_score)
    worst = min(scored, key=lambda r: r.final_score)
    assert worst.verdict is not FitVerdict.EXCELLENT

    def tightest(result: SizeFitResult) -> float:
        assert result.clearance is not None
        return min(r.minimum_cm for r in result.clearance.regions)

    assert tightest(worst) < tightest(best)
