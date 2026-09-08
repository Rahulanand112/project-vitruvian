"""Body and garment surfaces, and the clearance between them.

The property that matters most here is **measurability**: a richer, more
human-looking cross-section must not quietly change the girth it was built
from. Several of these tests exist only to hold that line.
"""

from __future__ import annotations

import math

import pytest
from app.domain.bodymodel.cross_section import model_from_profile
from app.domain.bodymodel.surface import (
    DEFAULT_ANGLES,
    GARMENT_SHAPE,
    SHAPES,
    GarmentDimensionInput,
    SectionShape,
    build_body_surface,
    build_garment_surface,
    clearance_between,
    polygon_perimeter,
    scale_outline_to_girth,
    section_outline,
    shape_for,
)
from app.domain.enums import BodySite
from app.domain.measurement.geometry import (
    ellipse_perimeter,
    solve_superellipse_axes,
    superellipse_perimeter,
    superellipse_point,
)

from tests.domain import fixtures


def _body():
    return model_from_profile(fixtures.body_profile())


# ---------------------------------------------------------------------------
# Superellipse primitives
# ---------------------------------------------------------------------------


def test_superellipse_reduces_to_an_ellipse_at_exponent_two() -> None:
    """The new shape model must contain the old one as a special case."""
    numeric = superellipse_perimeter(16.0, 11.5, 2.0)
    closed_form = ellipse_perimeter(16.0, 11.5)
    assert numeric == pytest.approx(closed_form, rel=1e-4)


def test_a_higher_exponent_encloses_more_area_for_the_same_axes() -> None:
    """Flatter sides mean a longer perimeter at fixed width and depth."""
    ellipse = superellipse_perimeter(16.0, 11.5, 2.0)
    flatter = superellipse_perimeter(16.0, 11.5, 2.6)
    assert flatter > ellipse


def test_superellipse_points_lie_on_the_curve() -> None:
    a, b, n = 16.0, 11.5, 2.4
    for i in range(16):
        x, z = superellipse_point(a, b, n, 2 * math.pi * i / 16)
        assert abs(x / a) ** n + abs(z / b) ** n == pytest.approx(1.0, abs=1e-9)


def test_solving_axes_reproduces_the_requested_girth() -> None:
    width, depth = solve_superellipse_axes(100.0, 0.72, 2.3)
    assert superellipse_perimeter(width / 2, depth / 2, 2.3) == pytest.approx(100.0, rel=1e-4)
    assert depth / width == pytest.approx(0.72)


def test_superellipse_rejects_impossible_input() -> None:
    with pytest.raises(ValueError, match="exponent must be positive"):
        superellipse_point(1.0, 1.0, 0.0, 0.0)
    with pytest.raises(ValueError, match="semi-axes must be positive"):
        superellipse_perimeter(0.0, 1.0, 2.0)


# ---------------------------------------------------------------------------
# Outlines — the measurability guarantee
# ---------------------------------------------------------------------------


def test_an_outline_scaled_to_a_girth_has_that_girth() -> None:
    """The whole point: a richer shape still measures what it claims."""
    raw = section_outline(1.0, 0.72, shape_for("chest"))
    scaled = scale_outline_to_girth(raw, 100.0)
    assert polygon_perimeter(scaled) == pytest.approx(100.0, rel=1e-9)


@pytest.mark.parametrize("label", ["neck", "shoulder", "chest", "waist", "abdomen", "hip"])
def test_every_named_shape_stays_measurable(label: str) -> None:
    raw = section_outline(1.0, 0.75, shape_for(label))
    scaled = scale_outline_to_girth(raw, 92.5)
    assert polygon_perimeter(scaled) == pytest.approx(92.5, rel=1e-9)


def test_the_chest_projects_further_forward_than_backward() -> None:
    """Front/back asymmetry is the point of the front_ratio parameter."""
    points = section_outline(36.0, 26.0, shape_for("chest"))
    front = max(z for _, z in points)
    back = -min(z for _, z in points)
    assert front > back


def test_the_hip_reverses_that_bias() -> None:
    """A seat projects behind the axis where a chest projects in front."""
    points = section_outline(36.0, 26.0, shape_for("hip"))
    front = max(z for _, z in points)
    back = -min(z for _, z in points)
    assert back > front


def test_an_unknown_level_falls_back_to_a_plain_ellipse() -> None:
    shape = shape_for("no-such-level")
    assert shape.exponent == 2.0
    assert shape.front_ratio == 0.5


def test_every_documented_shape_carries_its_reasoning() -> None:
    for shape in SHAPES.values():
        assert shape.rationale
    assert GARMENT_SHAPE.rationale


def test_outline_rejects_degenerate_input() -> None:
    with pytest.raises(ValueError, match="must be positive"):
        section_outline(0.0, 10.0, SectionShape())
    with pytest.raises(ValueError, match="at least eight"):
        section_outline(10.0, 10.0, SectionShape(), angles=4)


# ---------------------------------------------------------------------------
# Body surface
# ---------------------------------------------------------------------------


def test_the_surface_is_richer_than_the_measured_stack() -> None:
    model = _body()
    surface = build_body_surface(model)
    assert len(surface.rings) > len(model.sections)


def test_measured_rings_keep_their_measured_girth() -> None:
    """Interpolation and reshaping must not move a measurement."""
    model = _body()
    surface = build_body_surface(model)

    for section in model.sections:
        ring = surface.ring(section.label)
        assert ring is not None
        assert ring.girth_cm == pytest.approx(section.girth_cm)
        assert polygon_perimeter(ring.points) == pytest.approx(section.girth_cm, rel=1e-6)


def test_rings_are_ordered_down_the_body() -> None:
    surface = build_body_surface(_body())
    heights = [r.height_fraction for r in surface.rings]
    assert heights == sorted(heights)


def test_the_garment_surface_has_no_shoulder_ring() -> None:
    """Shoulder is a span, not a girth - it cannot form a clearance ring."""
    body = build_body_surface(_body())
    garment = build_garment_surface(body, _garment_dimensions())
    assert garment.ring("shoulder") is None
    # ...but the body still has one, for silhouette.
    assert body.ring("shoulder") is not None


def test_a_shoulder_ring_is_derived_from_the_shoulder_measurement() -> None:
    surface = build_body_surface(_body())
    shoulder = surface.ring("shoulder")
    assert shoulder is not None
    assert shoulder.origin == "derived"
    # Broader than the chest below it, which is what makes the torso flare.
    chest = surface.ring("chest")
    assert chest is not None
    assert shoulder.width_cm > chest.width_cm


def test_interpolated_rings_are_labelled_as_such() -> None:
    """A ring that was not measured must never claim to have been."""
    surface = build_body_surface(_body())
    origins = {r.origin for r in surface.rings}
    assert "interpolated" in origins
    for ring in surface.rings:
        if ring.origin == "interpolated":
            assert ring.site is None


def test_interpolated_girths_lie_between_their_neighbours() -> None:
    model = _body()
    surface = build_body_surface(model)
    chest = surface.ring("chest")
    waist = surface.ring("waist")
    assert chest is not None and waist is not None

    between = [
        r for r in surface.rings
        if chest.height_fraction < r.height_fraction < waist.height_fraction
    ]
    assert between
    low, high = sorted((chest.girth_cm, waist.girth_cm))
    for ring in between:
        assert low <= ring.girth_cm <= high


def test_a_wider_body_produces_a_wider_surface() -> None:
    narrow = build_body_surface(model_from_profile(fixtures.body_profile()))
    wide = build_body_surface(
        model_from_profile(fixtures.body_profile({BodySite.CHEST_GIRTH: 120.0}))
    )
    assert wide.ring("chest").width_cm > narrow.ring("chest").width_cm  # type: ignore[union-attr]


def test_an_empty_model_is_refused() -> None:
    from app.domain.bodymodel.cross_section import BodyModel

    with pytest.raises(ValueError, match="no cross-sections"):
        build_body_surface(BodyModel(height_cm=175.0, sections=()))


# ---------------------------------------------------------------------------
# Garment surface
# ---------------------------------------------------------------------------


def _garment_dimensions(chest=116.0, waist=110.0, hem=114.0):
    """Girth-based garment dimensions only.

    Shoulder width is a seam-to-seam span rather than a circumference, so it
    has no place in a clearance surface - see the note in surface.py.
    """
    return [
        GarmentDimensionInput(dimension="chest_width", equivalent_girth_cm=chest),
        GarmentDimensionInput(dimension="waist_width", equivalent_girth_cm=waist),
        GarmentDimensionInput(dimension="hem_width", equivalent_girth_cm=hem),
    ]


def test_the_garment_takes_its_size_from_its_own_measurements() -> None:
    """Not from scaling the body - that would hide a straight side seam."""
    body = build_body_surface(_body())
    garment = build_garment_surface(body, _garment_dimensions())

    chest = garment.ring("chest")
    assert chest is not None
    assert chest.girth_cm == pytest.approx(116.0)
    assert polygon_perimeter(chest.points) == pytest.approx(116.0, rel=1e-6)


def test_a_straight_sided_garment_does_not_follow_the_body_waist() -> None:
    """The body narrows at the waist; a straight garment does not."""
    body = build_body_surface(_body())
    # Same girth at chest and waist: a tube.
    garment = build_garment_surface(body, _garment_dimensions(chest=116.0, waist=116.0))

    assert garment.ring("chest").girth_cm == pytest.approx(  # type: ignore[union-attr]
        garment.ring("waist").girth_cm  # type: ignore[union-attr]
    )
    # ...while the body underneath does narrow.
    assert body.ring("waist").girth_cm < body.ring("chest").girth_cm  # type: ignore[union-attr]


def test_garment_levels_without_a_measurement_are_interpolated_and_marked() -> None:
    body = build_body_surface(_body())
    garment = build_garment_surface(body, _garment_dimensions())

    origins = {r.origin for r in garment.rings}
    assert "interpolated" in origins and "measured" in origins


def test_the_garment_does_not_extend_beyond_its_measured_range() -> None:
    """A shirt has no fabric below its hem; inventing some would create
    clearance readings with nothing behind them."""
    body = build_body_surface(_body())
    garment = build_garment_surface(body, _garment_dimensions())

    lowest_garment = max(r.height_fraction for r in garment.rings)
    lowest_body = max(r.height_fraction for r in body.rings)
    assert lowest_garment <= lowest_body


def test_too_few_garment_dimensions_is_refused() -> None:
    body = build_body_surface(_body())
    with pytest.raises(ValueError, match="at least two measured levels"):
        build_garment_surface(
            body, [GarmentDimensionInput(dimension="chest_width", equivalent_girth_cm=110.0)]
        )


# ---------------------------------------------------------------------------
# Clearance field
# ---------------------------------------------------------------------------


def test_a_roomy_garment_clears_the_body_everywhere() -> None:
    body = build_body_surface(_body())
    garment = build_garment_surface(body, _garment_dimensions())
    field = clearance_between(body, garment)

    assert field.rings
    assert all(r.minimum_cm > 0 for r in field.rings)
    assert not field.intersecting_rings


def test_a_garment_smaller_than_the_body_intersects_it() -> None:
    """Negative clearance is the geometric signal of a garment that cannot fit."""
    body = build_body_surface(_body())
    tight = build_garment_surface(
        body, _garment_dimensions(chest=80.0, waist=78.0, hem=80.0)
    )
    field = clearance_between(body, tight)

    assert field.intersecting_rings
    assert field.tightest is not None
    assert field.tightest.minimum_cm < 0


def test_clearance_shrinks_as_the_garment_shrinks() -> None:
    body = build_body_surface(_body())
    loose = clearance_between(body, build_garment_surface(body, _garment_dimensions()))
    snug = clearance_between(
        body,
        build_garment_surface(body, _garment_dimensions(chest=104.0, waist=98.0, hem=102.0)),
    )

    assert snug.ring("chest").mean_cm < loose.ring("chest").mean_cm  # type: ignore[union-attr]


def test_the_field_reports_one_value_per_angle() -> None:
    body = build_body_surface(_body())
    field = clearance_between(body, build_garment_surface(body, _garment_dimensions()))

    assert field.angles == DEFAULT_ANGLES
    for ring in field.rings:
        assert len(ring.clearances_cm) == DEFAULT_ANGLES


def test_clearance_varies_around_a_level() -> None:
    """A uniform value would mean the shapes are identical, which they are not:
    the garment relaxes towards a rounder section than the body."""
    body = build_body_surface(_body())
    field = clearance_between(body, build_garment_surface(body, _garment_dimensions()))
    chest = field.ring("chest")
    assert chest is not None
    assert chest.maximum_cm - chest.minimum_cm > 0.1


def test_mismatched_angular_resolution_is_refused() -> None:
    body = build_body_surface(_body(), angles=32)
    other = build_body_surface(_body(), angles=64)
    with pytest.raises(ValueError, match="angular resolution"):
        clearance_between(body, other)


def test_levels_the_garment_does_not_cover_are_omitted() -> None:
    """Clearance is only reported where there is fabric."""
    body = build_body_surface(_body())
    garment = build_garment_surface(body, _garment_dimensions())
    field = clearance_between(body, garment)

    assert len(field.rings) == len(garment.rings)
    assert len(field.rings) <= len(body.rings)


def test_no_ring_spikes_above_both_its_neighbours() -> None:
    """Regression: the shoulder disc.

    Interpolating only between *measured* sections left the derived shoulder
    ring sitting between two rings that knew nothing about it, so the girth
    sequence ran 39 -> 59 -> 115 -> 79 -> 100. The 115 cm shoulder between two
    much smaller rings rendered as a flat disc through the shoulders.

    Every interpolated ring must lie between its immediate neighbours.
    """
    surface = build_body_surface(_body())
    rings = surface.rings

    for index in range(1, len(rings) - 1):
        ring = rings[index]
        if ring.origin != "interpolated":
            continue
        low, high = sorted((rings[index - 1].girth_cm, rings[index + 1].girth_cm))
        assert low - 1e-6 <= ring.girth_cm <= high + 1e-6, (
            f"{ring.label} at {ring.girth_cm:.1f} cm sits outside its neighbours "
            f"({low:.1f}, {high:.1f})"
        )


def test_the_shoulder_sits_between_the_neck_and_the_chest() -> None:
    """Ordering that the loft depends on for a plausible silhouette."""
    surface = build_body_surface(_body())
    heights = {r.label.lower(): r.height_fraction for r in surface.rings}
    assert heights["neck"] < heights["shoulder"] < heights["chest"]


def test_the_garment_surface_starts_at_the_chest_not_the_collar() -> None:
    """Regression: the red band over the shoulders.

    A collar is an opening around the neck, not a cross-section of the torso
    tube. Including it made the garment surface interpolate from ~41 cm at the
    collar to ~116 cm at the chest, passing through the shoulders where the
    body is widest - a false intersection across the whole upper torso.
    """
    body = build_body_surface(_body())
    garment = build_garment_surface(body, _garment_dimensions())

    assert garment.ring("neck") is None
    assert garment.ring("shoulder") is None

    highest = min(r.height_fraction for r in garment.rings)
    chest = body.ring("chest")
    assert chest is not None
    assert highest >= chest.height_fraction

    # And nothing intersects for a garment that comfortably clears the body.
    field = clearance_between(body, garment)
    assert not field.intersecting_rings
