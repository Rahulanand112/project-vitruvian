"""The cross-section body model."""

from __future__ import annotations

import pytest
from app.domain.bodymodel.cross_section import (
    ellipse_points,
    model_from_profile,
    scale_section_to_girth,
    split_girth,
)
from app.domain.enums import BodySite
from app.domain.measurement.geometry import ellipse_perimeter, girth_from_width_and_depth

from tests.domain import fixtures


def test_split_girth_round_trips_through_the_perimeter() -> None:
    """The recovered width and depth must reproduce the girth they came from."""
    width, depth = split_girth(100.0, 0.72)
    assert girth_from_width_and_depth(width, depth) == pytest.approx(100.0)


def test_split_girth_respects_the_requested_shape() -> None:
    width, depth = split_girth(100.0, 0.72)
    assert depth / width == pytest.approx(0.72)


def test_a_circular_section_splits_into_equal_axes() -> None:
    width, depth = split_girth(100.0, 1.0)
    assert width == pytest.approx(depth)
    assert width == pytest.approx(100.0 / 3.141592653589793, rel=1e-6)


def test_split_girth_rejects_impossible_input() -> None:
    with pytest.raises(ValueError, match="girth must be positive"):
        split_girth(0.0, 0.72)
    with pytest.raises(ValueError, match="depth-to-width"):
        split_girth(100.0, 0.0)


def test_model_is_built_from_the_profile_girths() -> None:
    model = model_from_profile(fixtures.body_profile())

    sites = [section.site for section in model.sections]
    assert BodySite.CHEST_GIRTH in sites
    assert BodySite.WAIST_GIRTH in sites
    assert BodySite.HIP_GIRTH in sites

    chest = model.section(BodySite.CHEST_GIRTH)
    assert chest is not None
    assert chest.girth_cm == pytest.approx(100.0)
    assert chest.width_cm > chest.depth_cm  # a torso is wider than it is deep


def test_sections_are_ordered_down_the_body() -> None:
    model = model_from_profile(fixtures.body_profile())
    fractions = [section.height_fraction for section in model.sections]
    assert fractions == sorted(fractions)


def test_derived_sections_are_labelled_as_derived() -> None:
    """A width recovered from an assumption must not look measured."""
    model = model_from_profile(fixtures.body_profile())
    assert all(section.source == "derived" for section in model.sections)
    assert not model.is_fully_measured


def test_a_missing_girth_is_simply_absent() -> None:
    profile = fixtures.body_profile(
        only={BodySite.HEIGHT, BodySite.CHEST_GIRTH, BodySite.SHOULDER_WIDTH}
    )
    model = model_from_profile(profile)

    assert model.section(BodySite.CHEST_GIRTH) is not None
    assert model.section(BodySite.WAIST_GIRTH) is None


def test_linear_measurements_travel_with_the_model() -> None:
    """The 3D view needs the shoulder span and arm length to place limbs."""
    model = model_from_profile(fixtures.body_profile())
    assert model.shoulder_width_cm == pytest.approx(46.0)
    assert model.sleeve_length_cm == pytest.approx(62.0)


def test_scaling_a_section_preserves_its_shape() -> None:
    """A user correction must move the avatar without deforming it."""
    model = model_from_profile(fixtures.body_profile())
    chest = model.section(BodySite.CHEST_GIRTH)
    assert chest is not None

    grown = scale_section_to_girth(chest, 110.0)

    assert grown.girth_cm == pytest.approx(110.0)
    assert grown.aspect_ratio == pytest.approx(chest.aspect_ratio)
    assert girth_from_width_and_depth(grown.width_cm, grown.depth_cm) == pytest.approx(110.0)


def test_outline_points_lie_on_the_ellipse() -> None:
    model = model_from_profile(fixtures.body_profile())
    chest = model.section(BodySite.CHEST_GIRTH)
    assert chest is not None

    a, b = chest.width_cm / 2.0, chest.depth_cm / 2.0
    for x, z in ellipse_points(chest, segments=16):
        assert (x / a) ** 2 + (z / b) ** 2 == pytest.approx(1.0, rel=1e-9)


def test_outline_needs_at_least_three_points() -> None:
    model = model_from_profile(fixtures.body_profile())
    chest = model.section(BodySite.CHEST_GIRTH)
    assert chest is not None
    with pytest.raises(ValueError, match="at least three"):
        ellipse_points(chest, segments=2)


def test_the_model_agrees_with_the_measurement_it_came_from() -> None:
    """The whole point: one geometry, so the picture matches the numbers."""
    profile = fixtures.body_profile()
    model = model_from_profile(profile)

    for section in model.sections:
        measurement = profile.get(section.site)
        assert measurement is not None
        assert section.girth_cm == pytest.approx(measurement.value_cm)
        assert ellipse_perimeter(
            section.width_cm / 2, section.depth_cm / 2
        ) == pytest.approx(measurement.value_cm)
