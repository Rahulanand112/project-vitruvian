"""Level 2: anisotropic material, stiffness, contact states, provenance, validation.

The theme running through these is that a richer model must not become a
looser one. Every new parameter is normalised and stated; none of them is a
physical constant, and none may quietly change a measured girth.
"""

from __future__ import annotations

import pytest
from app.domain.bodymodel.cross_section import model_from_profile
from app.domain.bodymodel.deformation import _relax, deform_garment_to_body
from app.domain.bodymodel.garment_shell import GarmentShellInput, build_garment_shell
from app.domain.bodymodel.surface import (
    CONTACT_THRESHOLDS_CM,
    ContactState,
    GarmentDimensionInput,
    build_body_surface,
    clearance_between,
    contact_state,
)
from app.domain.enums import BodySite, ComparisonType, GarmentProvenance
from app.domain.fit.geometry import summarise_clearance
from app.domain.fit.material import stretch_capability_cm
from app.domain.garment import Fabric, FabricAxis
from app.domain.validation import (
    MeasurementObservation,
    RecommendationObservation,
    build_report,
    summarise_measurements,
    summarise_recommendations,
)

from tests.domain import fixtures


def _body():
    return build_body_surface(model_from_profile(fixtures.body_profile()))


def _shell(body, chest=92.0, waist=88.0, hem=92.0, **extra):
    return build_garment_shell(
        body,
        GarmentShellInput(
            girths=[
                GarmentDimensionInput(dimension="chest_width", equivalent_girth_cm=chest),
                GarmentDimensionInput(dimension="waist_width", equivalent_girth_cm=waist),
                GarmentDimensionInput(dimension="hem_width", equivalent_girth_cm=hem),
            ],
            **extra,
        ),
    )


def _deform(fabric, **shell_args):
    body = _body()
    shell = _shell(body, **shell_args)

    def budget(girth: float) -> float:
        return stretch_capability_cm(girth, fabric, ComparisonType.CIRCUMFERENCE)

    return body, deform_garment_to_body(
        body,
        shell.torso,
        stretch_budget_for=budget,
        fabric_name=fabric.name,
        effective_stretch=fabric.effective_stretch,
        recovery=fabric.recovery,
        stiffness=fabric.stiffness,
    )


# ---------------------------------------------------------------------------
# Anisotropic material
# ---------------------------------------------------------------------------


def test_a_woven_gives_far_less_along_its_length_than_across_it() -> None:
    woven = Fabric(name="Poplin", stretch_pct=0.02, warp_stretch_ratio=0.2)
    assert woven.effective_stretch_along(FabricAxis.WARP) == pytest.approx(
        woven.effective_stretch_along(FabricAxis.WEFT) * 0.2
    )


def test_a_knit_is_much_closer_to_isotropic_than_a_woven() -> None:
    """The distinction that makes the axis worth modelling at all."""
    woven = Fabric(name="Poplin", stretch_pct=0.02, warp_stretch_ratio=0.2)
    knit = Fabric(name="Jersey", stretch_pct=0.18, warp_stretch_ratio=0.55, is_knit=True)
    assert knit.warp_stretch_ratio > woven.warp_stretch_ratio * 2


def test_girth_stretch_is_the_weft_figure() -> None:
    """A girth wraps the body across the fabric width, so the two must agree."""
    fabric = Fabric(name="F", stretch_pct=0.2, usable_stretch_fraction=0.5)
    assert fabric.effective_stretch == fabric.effective_stretch_along(FabricAxis.WEFT)


def test_residual_stretch_is_what_recovery_does_not_return() -> None:
    assert Fabric(name="F", recovery=0.7).residual_stretch == pytest.approx(0.3)
    assert Fabric(name="F", recovery=1.0).residual_stretch == pytest.approx(0.0)


# ---------------------------------------------------------------------------
# Stiffness
# ---------------------------------------------------------------------------


def test_relaxing_a_profile_preserves_its_total() -> None:
    """Stiffness redistributes where the fabric sits; it does not add fabric."""
    deficits = [0.0, 0.0, 1.4, 2.0, 0.3, 0.0, 0.0, 0.9]
    for stiffness in (0.0, 0.4, 1.0):
        relaxed = _relax(deficits, stiffness)
        assert sum(relaxed) == pytest.approx(sum(deficits), rel=1e-6)


def test_a_soft_fabric_follows_the_body_more_closely_than_a_stiff_one() -> None:
    deficits = [0.0] * 12 + [2.0] * 4 + [0.0] * 12
    soft = _relax(deficits, 0.1)
    stiff = _relax(deficits, 0.95)

    def variation(values: list[float]) -> float:
        mean = sum(values) / len(values)
        return sum((v - mean) ** 2 for v in values)

    assert variation(stiff) < variation(soft)


def test_zero_stiffness_leaves_the_profile_untouched() -> None:
    deficits = [0.0, 1.0, 2.0, 0.5]
    assert _relax(deficits, 0.0) == deficits


def test_stiffness_changes_the_resulting_geometry() -> None:
    """The property that makes stiffness worth storing: it moves vertices."""
    crisp = Fabric(name="Crisp", stretch_pct=0.18, stiffness=0.95, is_knit=True)
    soft = Fabric(name="Soft", stretch_pct=0.18, stiffness=0.05, is_knit=True)

    _, (crisp_surface, _) = _deform(crisp)
    _, (soft_surface, _) = _deform(soft)

    assert any(
        a.points != b.points
        for a, b in zip(crisp_surface.rings, soft_surface.rings, strict=True)
    )


# ---------------------------------------------------------------------------
# Tension, displacement, recovery
# ---------------------------------------------------------------------------


def test_tension_reaches_one_only_when_the_budget_is_exhausted() -> None:
    rigid = fixtures.RIGID_COTTON
    stretchy = fixtures.STRETCH_JERSEY

    _, (_, tight) = _deform(rigid)
    _, (_, easy) = _deform(stretchy, chest=104.0, waist=100.0, hem=104.0)

    assert tight.peak_tension == pytest.approx(1.0, abs=0.02)
    assert easy.peak_tension < tight.peak_tension


def test_displacement_is_reported_where_the_shell_moved() -> None:
    _, (_, report) = _deform(fixtures.STRETCH_JERSEY)
    moved = [r for r in report.rings if r.stretch_used_cm > 0]
    assert moved
    assert all(r.max_displacement_cm > 0 for r in moved)


def test_a_poorly_recovering_fabric_reports_a_residual() -> None:
    """Reported, never scored: it changes the account, not the arithmetic."""
    bagging = Fabric(name="Loose knit", stretch_pct=0.2, recovery=0.6, is_knit=True)
    firm = Fabric(name="Firm knit", stretch_pct=0.2, recovery=1.0, is_knit=True)

    _, (_, bags) = _deform(bagging)
    _, (_, holds) = _deform(firm)

    assert bags.total_residual_cm > 0
    assert holds.total_residual_cm == pytest.approx(0.0)


def test_strained_levels_exclude_interpolated_rings() -> None:
    _, (_, report) = _deform(fixtures.RIGID_COTTON)
    assert not any("-" in label for label in report.strained_levels)


# ---------------------------------------------------------------------------
# Contact states
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("gap", "expected"),
    [
        (-1.0, ContactState.INTERSECTING),
        (-0.01, ContactState.INTERSECTING),
        (0.0, ContactState.CONTACT),
        (0.39, ContactState.CONTACT),
        (0.4, ContactState.CLOSE),
        (1.19, ContactState.CLOSE),
        (1.2, ContactState.NORMAL),
        (4.99, ContactState.NORMAL),
        (5.0, ContactState.LOOSE),
        (40.0, ContactState.LOOSE),
    ],
)
def test_contact_states_partition_the_number_line(gap: float, expected: ContactState) -> None:
    assert contact_state(gap) is expected


def test_the_state_bands_are_ordered_and_do_not_overlap() -> None:
    bounds = [b for b, _ in CONTACT_THRESHOLDS_CM]
    assert bounds == sorted(bounds)
    assert len(set(bounds)) == len(bounds)


def test_a_level_is_described_by_its_tightest_point_not_its_average() -> None:
    """A level loose almost all the way round with one intersection has a problem."""
    body = _body()
    field = clearance_between(body, _shell(body, chest=88.0).torso)
    ring = field.ring("Chest")
    assert ring is not None
    assert ring.minimum_cm < 0
    assert ring.dominant_state == ContactState.INTERSECTING.value


def test_regions_report_how_much_of_the_way_round_is_tight() -> None:
    body = _body()
    shell = _shell(body, chest=99.0, waist=95.0, hem=99.0)
    summary = summarise_clearance(clearance_between(body, shell.torso))

    chest = next(r for r in summary.regions if r.label == "Chest")
    assert 0.0 < chest.tight_fraction <= 1.0
    assert chest.tight_fraction + chest.loose_fraction <= 1.0


def test_a_roomy_garment_reports_loose_regions_and_no_tight_ones() -> None:
    body = _body()
    summary = summarise_clearance(
        clearance_between(body, _shell(body, chest=140.0, waist=136.0, hem=140.0).torso)
    )
    assert summary.loose_regions
    assert not summary.tight_regions


def test_the_summary_marks_which_regions_the_fabric_stretched_onto() -> None:
    body, (surface, report) = _deform(fixtures.STRETCH_JERSEY)
    summary = summarise_clearance(clearance_between(body, surface), report)

    assert summary.deformed_regions
    for label in summary.deformed_regions:
        region = next(r for r in summary.regions if r.label == label)
        assert region.tension > 0


# ---------------------------------------------------------------------------
# Provenance
# ---------------------------------------------------------------------------


def test_provenance_tiers_rank_a_tape_above_a_size_chart_above_an_invention() -> None:
    assert (
        GarmentProvenance.PHYSICALLY_MEASURED.tier
        > GarmentProvenance.OFFICIAL_SIZE_CHART.tier
        > GarmentProvenance.USER_ENTERED.tier
        > GarmentProvenance.SYNTHETIC_DEMO.tier
    )


def test_demonstration_data_contributes_no_confidence_at_all() -> None:
    """The reason this project honestly reports 0% garment confidence."""
    assert GarmentProvenance.SYNTHETIC_DEMO.weight == 0.0
    assert not GarmentProvenance.SYNTHETIC_DEMO.is_real_world


def test_every_provenance_has_a_tier_and_a_weight() -> None:
    for provenance in GarmentProvenance:
        assert isinstance(provenance.tier, int)
        assert 0.0 <= provenance.weight <= 1.0


def test_confidence_follows_provenance_rather_than_mere_presence() -> None:
    """A catalogue of invented numbers must not score like a measured one.

    Both garments here have exactly the same measurements. Only where the
    numbers came from differs, and that alone must move the confidence.
    """
    from app.domain.fit.engine import analyse_size
    from app.domain.garment import Garment, GarmentMeasurement, GarmentSize

    profile = fixtures.body_profile()
    measured = fixtures.woven_shirt()

    def reprovenance(garment: Garment, provenance: GarmentProvenance) -> Garment:
        return garment.model_copy(
            update={
                "sizes": tuple(
                    GarmentSize(
                        size_label=size.size_label,
                        dimensions={
                            dimension: GarmentMeasurement(
                                dimension=m.dimension,
                                value_cm=m.value_cm,
                                provenance=provenance,
                            )
                            for dimension, m in size.dimensions.items()
                        },
                    )
                    for size in garment.sizes
                )
            }
        )

    demo = reprovenance(measured, GarmentProvenance.SYNTHETIC_DEMO)
    chart = reprovenance(measured, GarmentProvenance.OFFICIAL_SIZE_CHART)

    def confidence(garment: Garment) -> float:
        return analyse_size(
            profile, garment, garment.sizes[0]
        ).confidence.garment_data_confidence

    assert confidence(measured) == pytest.approx(1.0)
    assert confidence(chart) == pytest.approx(0.8)
    assert confidence(demo) == pytest.approx(0.0)


# ---------------------------------------------------------------------------
# Validation framework
# ---------------------------------------------------------------------------


def _observation(estimated: float, reference: float, subject: str = "s1"):
    return MeasurementObservation(
        site=BodySite.CHEST_GIRTH,
        estimated_cm=estimated,
        reference_cm=reference,
        subject_id=subject,
    )


def test_an_empty_report_says_accuracy_is_unknown() -> None:
    """The single most important behaviour in this module."""
    report = build_report([], [])
    assert not report.has_data
    assert "No validation data" in report.status
    assert report.measurement_sites == ()


def test_error_bias_and_spread_answer_different_questions() -> None:
    """A method 3 cm high on half its subjects and 3 cm low on the rest is
    unbiased and unreliable. Reporting only bias would flatter it."""
    observations = [
        _observation(103.0, 100.0, "a"),
        _observation(97.0, 100.0, "b"),
        _observation(103.0, 100.0, "c"),
        _observation(97.0, 100.0, "d"),
    ]
    summary = summarise_measurements(observations)[0]

    assert summary.bias_cm == pytest.approx(0.0)
    assert summary.mean_absolute_error_cm == pytest.approx(3.0)
    assert summary.spread_cm == pytest.approx(3.464, abs=0.01)


def test_a_consistent_over_estimate_shows_up_as_bias() -> None:
    summary = summarise_measurements(
        [_observation(102.0, 100.0, str(i)) for i in range(4)]
    )[0]
    assert summary.bias_cm == pytest.approx(2.0)
    assert summary.spread_cm == pytest.approx(0.0)


def test_spread_is_undefined_for_a_single_observation() -> None:
    """Not zero. One point has no spread, and reporting 0.0 would imply
    perfect consistency from a single measurement."""
    summary = summarise_measurements([_observation(100.0, 100.0)])[0]
    assert summary.spread_cm is None
    assert summary.count == 1


def test_too_few_observations_are_not_reportable() -> None:
    few = summarise_measurements([_observation(100.0, 99.0, str(i)) for i in range(3)])[0]
    enough = summarise_measurements([_observation(100.0, 99.0, str(i)) for i in range(6)])[0]
    assert not few.is_reportable
    assert enough.is_reportable


def test_percentage_error_is_relative_to_the_reference() -> None:
    summary = summarise_measurements([_observation(105.0, 100.0)])[0]
    assert summary.mean_absolute_percentage_error == pytest.approx(0.05)


def _recommendation(recommended: str, accepted: str, subject: str = "s1"):
    return RecommendationObservation(
        subject_id=subject,
        product_id=1,
        recommended_size=recommended,
        accepted_size=accepted,
        size_ladder=("S", "M", "L", "XL"),
    )


def test_size_agreement_counts_exact_and_within_one() -> None:
    agreement = summarise_recommendations(
        [
            _recommendation("L", "L", "a"),
            _recommendation("L", "M", "b"),
            _recommendation("L", "S", "c"),
            _recommendation("M", "M", "d"),
        ]
    )
    assert agreement.count == 4
    assert agreement.exact_matches == 2
    assert agreement.exact_match_rate == pytest.approx(0.5)
    assert agreement.within_one_size == 3
    assert agreement.within_one_rate == pytest.approx(0.75)


def test_a_size_off_the_ladder_is_excluded_rather_than_counted_as_a_miss() -> None:
    """It is a data problem, not a disagreement, and counting it either way
    would misstate the rate."""
    agreement = summarise_recommendations(
        [_recommendation("L", "L", "a"), _recommendation("L", "XXL", "b")]
    )
    assert agreement.count == 1
    assert agreement.exact_match_rate == pytest.approx(1.0)


def test_rates_are_none_rather_than_zero_when_nothing_was_observed() -> None:
    agreement = summarise_recommendations([])
    assert agreement.count == 0
    assert agreement.exact_match_rate is None
    assert agreement.within_one_rate is None


def test_a_report_with_some_data_still_refuses_to_quote_a_figure_too_early() -> None:
    report = build_report([_observation(100.0, 99.0, "a")], [])
    assert report.has_data
    assert "not enough" in report.status or "no site" in report.status


# ---------------------------------------------------------------------------
# Warp axis: explanation and ride-up
# ---------------------------------------------------------------------------


def test_a_length_explains_why_it_gets_no_stretch_relief() -> None:
    """The warp figure is consumed by the explanation, not by the score."""
    from app.domain.fit.material import describe_allowance

    knit = Fabric(name="Jersey", stretch_pct=0.2, warp_stretch_ratio=0.6, is_knit=True)
    note = describe_allowance(knit, 0.0, 0.0, ComparisonType.LINEAR)

    assert "60%" in note
    assert "not counted towards fit" in note
    assert "as measured" in note


def test_a_rigid_fabric_says_so_plainly_for_a_length() -> None:
    from app.domain.fit.material import describe_allowance

    woven = Fabric(name="Poplin", stretch_pct=0.005)
    assert "barely stretches" in describe_allowance(woven, 0.0, 0.0, ComparisonType.LINEAR)


def test_a_length_is_still_scored_without_any_stretch_allowance() -> None:
    """The rule this explanation exists to justify must remain in force."""
    from app.domain.fit.material import stretch_capability_cm

    knit = Fabric(name="Jersey", stretch_pct=0.3, warp_stretch_ratio=0.9, is_knit=True)
    assert stretch_capability_cm(70.0, knit, ComparisonType.LINEAR) == 0.0


def test_no_tension_means_no_ride_up() -> None:
    from app.domain.bodymodel.deformation import ride_up_cm

    assert ride_up_cm(0.0, 0.15, 0.5, 74.0) == 0.0


def test_ride_up_falls_as_the_fabric_gives_more_along_its_length() -> None:
    """The principle the model states: a fabric that can give lengthwise
    does not have to steal the length."""
    from app.domain.bodymodel.deformation import ride_up_cm

    rigid_warp = ride_up_cm(1.0, 0.15, 0.1, 74.0)
    free_warp = ride_up_cm(1.0, 0.15, 0.9, 74.0)
    assert rigid_warp > free_warp

    # A fabric that gives equally in both directions steals nothing.
    assert ride_up_cm(1.0, 0.15, 1.0, 74.0) == pytest.approx(0.0)


def test_ride_up_is_bounded_by_the_stretch_actually_used() -> None:
    from app.domain.bodymodel.deformation import ride_up_cm

    length = 74.0
    stretch = 0.15
    assert ride_up_cm(1.0, stretch, 0.0, length) == pytest.approx(length * stretch)
    assert ride_up_cm(0.5, stretch, 0.0, length) == pytest.approx(length * stretch * 0.5)


def test_a_stretch_tee_rides_up_more_than_a_rigid_shirt_in_absolute_terms() -> None:
    """Counter-intuitive but correct, and worth pinning down.

    Per centimetre stretched, a high warp ratio rides up less. But a jersey
    stretches far further before reaching the same tension, so the tee that
    needs pulling down during the day is the stretchy one.
    """
    from app.domain.bodymodel.deformation import ride_up_cm

    woven = ride_up_cm(1.0, 0.01, 0.20, 74.0)
    jersey = ride_up_cm(0.66, 0.14, 0.60, 74.0)
    assert jersey > woven
