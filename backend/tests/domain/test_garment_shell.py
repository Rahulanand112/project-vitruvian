"""The 3D garment: shoulder, sleeve, length, collar, and how it deforms.

Every assertion here ties a piece of geometry back to a dimension the
catalogue records. The point of the module under test is that nothing is drawn
that no measurement supports, so these tests check both directions: that a
recorded dimension shapes the shell, and that a missing one leaves it alone.
"""

from __future__ import annotations

import math

import pytest
from app.domain.bodymodel.cross_section import model_from_profile
from app.domain.bodymodel.deformation import (
    CONTACT_GAP_CM,
    _push,
    deform_garment_to_body,
)
from app.domain.bodymodel.garment_shell import (
    SHOULDER_SEAM_EASE_CM,
    GarmentShellInput,
    build_garment_shell,
)
from app.domain.bodymodel.surface import (
    GarmentDimensionInput,
    build_body_surface,
    clearance_between,
    polygon_perimeter,
)
from app.domain.enums import ComparisonType
from app.domain.fit.material import stretch_capability_cm

from tests.domain import fixtures


def _body():
    return build_body_surface(model_from_profile(fixtures.body_profile()))


def _girths(chest=116.0, waist=110.0, hem=114.0):
    return [
        GarmentDimensionInput(dimension="chest_width", equivalent_girth_cm=chest),
        GarmentDimensionInput(dimension="waist_width", equivalent_girth_cm=waist),
        GarmentDimensionInput(dimension="hem_width", equivalent_girth_cm=hem),
    ]


def _spec(**extra):
    return GarmentShellInput(girths=_girths(**extra.pop("girths", {})), **extra)


# ---------------------------------------------------------------------------
# Shoulder
# ---------------------------------------------------------------------------


def test_the_shoulder_width_sets_the_width_of_the_top_ring() -> None:
    body = _body()
    narrow = build_garment_shell(body, _spec(shoulder_width_cm=44.0)).torso
    wide = build_garment_shell(body, _spec(shoulder_width_cm=50.0)).torso

    assert narrow.ring("shoulder").width_cm == pytest.approx(44.0)
    assert wide.ring("shoulder").width_cm == pytest.approx(50.0)
    assert wide.ring("shoulder").girth_cm > narrow.ring("shoulder").girth_cm


def test_without_a_shoulder_measurement_the_torso_starts_at_the_chest() -> None:
    """Nothing is drawn that no measurement supports."""
    body = _body()
    torso = build_garment_shell(body, _spec()).torso

    assert torso.ring("shoulder") is None
    chest = body.ring("chest")
    assert min(r.height_fraction for r in torso.rings) >= chest.height_fraction


def test_the_shoulder_ring_sits_just_off_the_body_shoulder() -> None:
    body = _body()
    torso = build_garment_shell(body, _spec(shoulder_width_cm=46.5)).torso

    garment_shoulder = torso.ring("shoulder")
    body_shoulder = body.ring("shoulder")
    assert garment_shoulder.height_fraction == pytest.approx(body_shoulder.height_fraction)
    assert garment_shoulder.depth_cm == pytest.approx(
        body_shoulder.depth_cm + SHOULDER_SEAM_EASE_CM
    )


# ---------------------------------------------------------------------------
# Body length
# ---------------------------------------------------------------------------


def test_body_length_places_the_hem() -> None:
    """A longer shirt reaches further down the body, and by the right amount."""
    body = _body()
    short = build_garment_shell(body, _spec(body_length_cm=68.0))
    long = build_garment_shell(body, _spec(body_length_cm=80.0))

    assert long.hem_height_fraction > short.hem_height_fraction
    # 12 cm of extra length on a 175 cm body.
    assert (long.hem_height_fraction - short.hem_height_fraction) == pytest.approx(
        12.0 / body.height_cm, abs=1e-6
    )


def test_the_shell_reaches_the_hem_it_declares() -> None:
    body = _body()
    shell = build_garment_shell(body, _spec(body_length_cm=78.0))
    lowest = max(r.height_fraction for r in shell.torso.rings)
    assert lowest == pytest.approx(shell.hem_height_fraction, abs=1e-6)


def test_a_hem_below_the_body_is_still_drawn() -> None:
    """A shirt hangs past the hip; the body model stops there."""
    body = _body()
    shell = build_garment_shell(body, _spec(body_length_cm=78.0))
    assert shell.hem_height_fraction > max(r.height_fraction for r in body.rings)


def test_without_a_body_length_the_hem_falls_at_the_lowest_measured_girth() -> None:
    body = _body()
    shell = build_garment_shell(body, _spec())
    hip = body.ring("hip")
    assert shell.hem_height_fraction == pytest.approx(hip.height_fraction)


# ---------------------------------------------------------------------------
# Collar
# ---------------------------------------------------------------------------


def test_the_collar_is_a_ring_of_its_own_at_its_measured_girth() -> None:
    body = _body()
    shell = build_garment_shell(body, _spec(shoulder_width_cm=46.5, collar_girth_cm=41.0))

    assert shell.collar is not None
    assert shell.collar.girth_cm == pytest.approx(41.0)
    neck = body.ring("neck")
    assert shell.collar.height_fraction == pytest.approx(neck.height_fraction)


def test_no_collar_measurement_means_no_collar() -> None:
    assert build_garment_shell(_body(), _spec()).collar is None


# ---------------------------------------------------------------------------
# Sleeves
# ---------------------------------------------------------------------------


def test_a_sleeve_needs_a_length_a_shoulder_and_an_arm() -> None:
    body = _body()

    # No sleeve length: nothing drawn, nothing complained about.
    assert not build_garment_shell(
        body, _spec(shoulder_width_cm=46.5), body_upper_arm_girth_cm=32.0
    ).has_sleeves

    # Length but no shoulder to hang it from.
    shell = build_garment_shell(
        body, _spec(sleeve_length_cm=63.0), body_upper_arm_girth_cm=32.0
    )
    assert not shell.has_sleeves
    assert any("shoulder width" in n for n in shell.notes)

    # Length and shoulder but no arm girth to size it against.
    shell = build_garment_shell(
        body, _spec(shoulder_width_cm=46.5, sleeve_length_cm=63.0)
    )
    assert not shell.has_sleeves
    assert any("upper-arm girth" in n for n in shell.notes)


def test_a_sleeve_is_drawn_on_both_sides_at_its_measured_length() -> None:
    body = _body()
    shell = build_garment_shell(
        body,
        _spec(shoulder_width_cm=46.5, sleeve_length_cm=63.0),
        body_upper_arm_girth_cm=32.0,
    )

    assert len(shell.sleeves) == 2
    assert {s.side for s in shell.sleeves} == {1, -1}
    for sleeve in shell.sleeves:
        assert sleeve.length_cm == pytest.approx(63.0)
        assert sleeve.origin_x_cm == pytest.approx(sleeve.side * 46.5 / 2)


def test_the_sleeve_widens_with_the_garments_chest_ease() -> None:
    """The one derivation in the sleeve, and it is driven by measurements.

    No garment dimension describes a bicep circumference, so the sleeve's
    upper girth is the wearer's arm scaled by the room the garment allows at
    the chest. A roomier shirt therefore gets a roomier sleeve.
    """
    body = _body()
    arm = 32.0

    def upper(chest: float) -> float:
        shell = build_garment_shell(
            body,
            GarmentShellInput(
                girths=_girths(chest=chest),
                shoulder_width_cm=46.5,
                sleeve_length_cm=63.0,
            ),
            body_upper_arm_girth_cm=arm,
        )
        return shell.sleeves[0].upper_girth_cm

    assert upper(124.0) > upper(104.0)
    # And the scaling is exactly the chest ease ratio.
    assert upper(116.0) == pytest.approx(arm * 116.0 / body.ring("chest").girth_cm)


def test_a_recorded_cuff_makes_the_sleeve_taper() -> None:
    body = _body()
    spec_args = {"shoulder_width_cm": 46.5, "sleeve_length_cm": 63.0}

    straight = build_garment_shell(
        body, _spec(**spec_args), body_upper_arm_girth_cm=32.0
    ).sleeves[0]
    tapered = build_garment_shell(
        body, _spec(cuff_girth_cm=24.0, **spec_args), body_upper_arm_girth_cm=32.0
    ).sleeves[0]

    assert not straight.tapers
    assert not straight.cuff_is_measured
    assert tapered.tapers
    assert tapered.cuff_is_measured
    assert tapered.cuff_girth_cm == pytest.approx(24.0)
    assert tapered.rings[-1].girth_cm < tapered.rings[0].girth_cm


# ---------------------------------------------------------------------------
# Material-aware deformation
# ---------------------------------------------------------------------------


def _budget_for(fabric):
    def budget(body_girth_cm: float) -> float:
        return stretch_capability_cm(body_girth_cm, fabric, ComparisonType.CIRCUMFERENCE)

    return budget


def _deform(fabric, chest=92.0, waist=88.0, hem=92.0):
    body = _body()
    shell = build_garment_shell(body, _spec(girths={"chest": chest, "waist": waist, "hem": hem}))
    return body, deform_garment_to_body(
        body,
        shell.torso,
        stretch_budget_for=_budget_for(fabric),
        fabric_name=fabric.name,
        effective_stretch=fabric.effective_stretch,
    )


def test_a_garment_that_already_clears_the_body_is_left_exactly_where_it_was() -> None:
    """A loose shirt does not inflate just because it happens to be jersey."""
    body = _body()
    shell = build_garment_shell(body, _spec())
    before = shell.torso

    after, report = deform_garment_to_body(
        body,
        before,
        stretch_budget_for=_budget_for(fixtures.STRETCH_JERSEY),
    )

    assert not report.any_deformation
    for a, b in zip(after.rings, before.rings, strict=True):
        assert a.points == b.points


def test_stretch_fabric_moves_the_geometry_and_rigid_fabric_barely_does() -> None:
    """The property the audit found missing: material must change the mesh."""
    _, (rigid_surface, rigid) = _deform(fixtures.RIGID_COTTON)
    _, (stretch_surface, stretchy) = _deform(fixtures.STRETCH_JERSEY)

    assert rigid.any_deformation
    assert stretchy.any_deformation
    assert stretchy.total_stretch_used_cm > rigid.total_stretch_used_cm * 3

    # And the vertices really are in different places.
    moved = [
        a.points != b.points
        for a, b in zip(rigid_surface.rings, stretch_surface.rings, strict=True)
    ]
    assert any(moved)


def test_a_rigid_garment_that_is_far_too_small_still_reads_as_intersecting() -> None:
    """Deformation must not rescue a garment that does not fit.

    The honest picture of a 92 cm poplin on a 100 cm chest is fabric that
    cannot close, and the geometry should keep saying so.
    """
    _, (_, rigid) = _deform(fixtures.RIGID_COTTON)
    assert rigid.still_intersecting


def test_deformation_never_exceeds_the_fabrics_budget() -> None:
    for fabric in (fixtures.RIGID_COTTON, fixtures.STRETCH_JERSEY):
        _, (_, report) = _deform(fabric)
        for ring in report.rings:
            assert ring.stretch_used_cm <= ring.stretch_budget_cm + 1e-6


def test_the_budget_is_the_same_one_the_fit_engine_scores_with() -> None:
    """One material model, not two that could drift apart."""
    body = _body()
    _, (_, report) = _deform(fixtures.STRETCH_JERSEY)
    chest_ring = next(r for r in report.rings if r.label == "Chest")
    expected = stretch_capability_cm(
        body.ring("chest").girth_cm, fixtures.STRETCH_JERSEY, ComparisonType.CIRCUMFERENCE
    )
    assert chest_ring.stretch_budget_cm == pytest.approx(expected)


def test_a_deformed_garment_sits_on_the_body_rather_than_inside_it() -> None:
    body = _body()
    surface, report = _deform(fixtures.STRETCH_JERSEY)[1]
    field = clearance_between(body, surface)

    for ring in report.rings:
        if ring.intersected_before and not ring.intersecting_after:
            measured = field.ring(ring.label)
            assert measured is not None
            assert min(measured.clearances_cm) >= -1e-6
            # Left just clear of the body, not coincident with it.
            assert min(measured.clearances_cm) == pytest.approx(CONTACT_GAP_CM, abs=0.05)


def test_deformation_conserves_the_shape_of_a_ring_it_does_not_touch() -> None:
    """Only angles that intersect move; the rest keep their measured radius."""
    body = _body()
    shell = build_garment_shell(body, _spec(girths={"chest": 101.0}))
    after, report = deform_garment_to_body(
        body, shell.torso, stretch_budget_for=_budget_for(fixtures.STRETCH_JERSEY)
    )

    chest_report = next(r for r in report.rings if r.label == "Chest")
    assert 0 < chest_report.angles_moved < len(after.ring("Chest").points)


def test_a_deformed_ring_reports_the_girth_it_grew_to() -> None:
    after, report = _deform(fixtures.STRETCH_JERSEY)[1]
    for ring in report.rings:
        if ring.stretch_used_cm > 0:
            assert ring.girth_after_cm > ring.girth_before_cm
            assert ring.girth_after_cm == pytest.approx(
                after.ring(ring.label).girth_cm, abs=1e-6
            )


def test_deformation_leaves_the_sleeve_and_collar_alone() -> None:
    """They are not part of the torso loft and have no body ring to meet."""
    body = _body()
    shell = build_garment_shell(
        body,
        _spec(
            girths={"chest": 92.0, "waist": 88.0, "hem": 92.0},
            shoulder_width_cm=46.5,
            sleeve_length_cm=63.0,
            collar_girth_cm=41.0,
        ),
        body_upper_arm_girth_cm=32.0,
    )
    _, report = deform_garment_to_body(
        body, shell.torso, stretch_budget_for=_budget_for(fixtures.STRETCH_JERSEY)
    )
    assert report.any_deformation
    assert shell.collar.girth_cm == pytest.approx(41.0)
    assert all(s.length_cm == pytest.approx(63.0) for s in shell.sleeves)


def test_the_contact_gap_is_small_enough_to_read_as_touching() -> None:
    assert 0 < CONTACT_GAP_CM < 0.5


def test_a_uniform_radial_push_costs_about_two_pi_of_girth() -> None:
    """Why the budget is measured rather than computed from 2*pi*d.

    On a circle a radial push of d adds exactly 2*pi*d of perimeter. These
    outlines are superellipses, so it does not: pushing the chest ring out by
    0.5 cm adds about 3.05 cm, not 3.14 - roughly 3% less, because the flatter
    sides gain less length than a circle would.

    The relation is close enough to reason with and too loose to spend a
    fabric's stretch budget against, which is exactly why
    `deform_garment_to_body` measures the perimeter it actually produces.
    """
    ring = _body().ring("chest")
    d = 0.5
    grown = _push(ring.points, [d] * len(ring.points), 1.0)

    actual = polygon_perimeter(grown) - ring.girth_cm
    circular = 2 * math.pi * d

    assert actual == pytest.approx(circular, rel=0.05)
    assert actual < circular


def test_the_report_never_names_an_interpolated_level() -> None:
    """Regression: the panel once blamed "shoulder-chest-1".

    Interpolated rings exist to keep the surface smooth. Naming one as a place
    the shirt does not fit presents a rendering artefact as an anatomical
    finding - the same mistake the clearance summary already guards against.
    """
    _, (_, report) = _deform(fixtures.RIGID_COTTON)

    assert report.still_intersecting
    assert not any("-" in label for label in report.still_intersecting)

    interpolated = {r.label for r in report.rings if r.origin == "interpolated"}
    assert interpolated
    assert not (set(report.still_intersecting) & interpolated)


def test_deformation_still_applies_to_interpolated_rings() -> None:
    """They are hidden from the report, not excluded from the geometry.

    A shell that deformed only at named levels would kink between them.
    """
    _, (_, report) = _deform(fixtures.STRETCH_JERSEY)
    interpolated = [r for r in report.rings if r.origin == "interpolated"]
    assert any(r.stretch_used_cm > 0 for r in interpolated)
