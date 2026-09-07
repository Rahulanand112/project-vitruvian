"""Fit engine behaviour.

These tests encode the claims the system makes about itself. Each one is
written so that a failure points at a specific modelling decision rather than
at "the score changed".
"""

from __future__ import annotations

import pytest
from app.domain.enums import (
    BodySite,
    ComparisonType,
    FitClassification,
    FitIntent,
    FitVerdict,
    GarmentDimension,
    GarmentProvenance,
    MeasurementSource,
)
from app.domain.fit.config import CRITICAL_VETO_CEILING, band_for
from app.domain.fit.engine import (
    InsufficientFitDataError,
    analyse_garment,
    analyse_size,
)
from app.domain.fit.material import (
    MAX_STRETCH_ALLOWANCE_CM,
    applied_stretch_cm,
    stretch_capability_cm,
)
from app.domain.fit.scoring import classify, dimension_score
from app.domain.garment import Fabric

from tests.domain import fixtures
from tests.domain.fixtures import GD

_WOVEN = fixtures.woven_shirt().garment_class
_KNIT = fixtures.knit_tee().garment_class
_CIRCUMFERENCE = ComparisonType.CIRCUMFERENCE


# ---------------------------------------------------------------------------
# Ease arithmetic
# ---------------------------------------------------------------------------


def _dimension(result, dimension: GarmentDimension):
    match = next((d for d in result.dimensions if d.dimension is dimension), None)
    assert match is not None, f"{dimension} was not scored"
    return match


def test_flat_width_is_doubled_to_a_circumference() -> None:
    """A 54 cm flat chest is a 108 cm garment girth, giving 8 cm over a 100 cm chest."""
    profile = fixtures.body_profile()
    garment = fixtures.woven_shirt({"M": {**fixtures.WOVEN_SHIRT_SIZES["M"], GD.CHEST_WIDTH: 54.0}})

    chest = _dimension(analyse_size(profile, garment, garment.sizes[0]), GD.CHEST_WIDTH)

    assert chest.garment_value_cm == 54.0
    assert chest.garment_equivalent_cm == 108.0
    assert chest.body_value_cm == 100.0
    assert chest.raw_ease_cm == pytest.approx(8.0)


def test_linear_dimensions_are_not_doubled() -> None:
    profile = fixtures.body_profile()
    garment = fixtures.woven_shirt()
    result = analyse_size(profile, garment, garment.size("L"))

    shoulder = _dimension(result, GD.SHOULDER_WIDTH)
    assert shoulder.garment_equivalent_cm == shoulder.garment_value_cm == 46.5
    assert shoulder.raw_ease_cm == pytest.approx(0.5)


# ---------------------------------------------------------------------------
# Material model
# ---------------------------------------------------------------------------


def test_stretch_relieves_girth_but_never_length() -> None:
    profile = fixtures.body_profile()
    stretchy = fixtures.woven_shirt(fabric=fixtures.STRETCH_JERSEY)
    result = analyse_size(profile, stretchy, stretchy.size("M"))

    assert _dimension(result, GD.CHEST_WIDTH).stretch_allowance_cm > 0.0
    assert _dimension(result, GD.SLEEVE_LENGTH).stretch_allowance_cm == 0.0
    assert _dimension(result, GD.BODY_LENGTH).stretch_allowance_cm == 0.0
    # The shoulder is a linear span, not a girth: fabric cannot move a seam.
    assert _dimension(result, GD.SHOULDER_WIDTH).stretch_allowance_cm == 0.0


def test_stretch_capability_is_capped() -> None:
    """A very large body in a very stretchy fabric cannot be credited without bound."""
    extreme = Fabric(name="Extreme", stretch_pct=1.0, usable_stretch_fraction=1.0)
    assert stretch_capability_cm(200.0, extreme, _CIRCUMFERENCE) == MAX_STRETCH_ALLOWANCE_CM


def test_rigid_fabric_offers_almost_no_capability() -> None:
    allowance = stretch_capability_cm(100.0, fixtures.RIGID_COTTON, _CIRCUMFERENCE)
    assert allowance == pytest.approx(1.0)  # 100 x 0.02 x 0.5


def test_stretch_improves_but_does_not_rescue_a_far_too_small_garment() -> None:
    # 102 cm girth against a 100 cm chest: only 2 cm of raw ease, far below
    # the 14-22 cm band. Chosen so the rigid version still scores above zero,
    # otherwise both clamp to 0 and the comparison proves nothing.
    tiny = {"XS": {**fixtures.WOVEN_SHIRT_SIZES["S"], GD.CHEST_WIDTH: 51.0}}

    rigid = fixtures.woven_shirt(tiny, fabric=fixtures.RIGID_COTTON)
    stretchy = fixtures.woven_shirt(tiny, fabric=fixtures.STRETCH_JERSEY)
    profile = fixtures.body_profile()

    rigid_chest = _dimension(analyse_size(profile, rigid, rigid.sizes[0]), GD.CHEST_WIDTH)
    stretch_chest = _dimension(analyse_size(profile, stretchy, stretchy.sizes[0]), GD.CHEST_WIDTH)

    assert stretch_chest.score > rigid_chest.score  # it helps
    assert stretch_chest.classification is FitClassification.TOO_TIGHT  # but not enough


def test_stretch_is_not_applied_when_the_garment_already_has_room() -> None:
    """Stretch is relief, not inflation.

    A jersey does not become baggier for being stretchy. Applying its full
    capability unconditionally used to push comfortable girths into the
    "loose" band, which made well-fitting knits read as oversized.
    """
    assert applied_stretch_cm(raw_ease_cm=20.0, ideal_min_cm=14.0, capability_cm=8.0) == 0.0


def test_stretch_lifts_a_tight_garment_no_further_than_the_band() -> None:
    """6 cm short of the band, 8 cm of capability: only 6 cm is drawn on."""
    assert applied_stretch_cm(raw_ease_cm=8.0, ideal_min_cm=14.0, capability_cm=8.0) == 6.0


def test_stretch_is_limited_by_capability_when_the_shortfall_is_larger() -> None:
    assert applied_stretch_cm(raw_ease_cm=0.0, ideal_min_cm=14.0, capability_cm=8.0) == 8.0


def test_a_stretchy_garment_is_not_scored_as_looser_than_a_rigid_one() -> None:
    """Same measurements, different fabric: the roomy dimensions must agree."""
    profile = fixtures.body_profile()
    rigid = fixtures.woven_shirt(fabric=fixtures.RIGID_COTTON)
    stretchy = fixtures.woven_shirt(fabric=fixtures.STRETCH_JERSEY)

    rigid_waist = _dimension(analyse_size(profile, rigid, rigid.size("L")), GD.WAIST_WIDTH)
    stretch_waist = _dimension(analyse_size(profile, stretchy, stretchy.size("L")), GD.WAIST_WIDTH)

    assert rigid_waist.effective_ease_cm == stretch_waist.effective_ease_cm
    assert stretch_waist.stretch_capability_cm > 0.0  # capability exists
    assert stretch_waist.stretch_allowance_cm == 0.0  # but is not needed


def test_verdict_is_capped_by_the_worst_dimension() -> None:
    """A high average must not describe a fit with a genuinely tight chest."""
    profile = fixtures.body_profile()
    garment = fixtures.woven_shirt()

    result = analyse_size(profile, garment, garment.size("M"))
    chest = _dimension(result, GD.CHEST_WIDTH)

    # 11 cm of effective ease against a 14-22 cm band: 3 cm short, and at
    # 9 points per centimetre that is past the 25-point TOO_TIGHT boundary.
    assert chest.classification is FitClassification.TOO_TIGHT
    assert result.final_score > 85.0  # the average alone would say "excellent"
    assert result.verdict is FitVerdict.ACCEPTABLE


def test_all_good_dimensions_permit_an_excellent_verdict() -> None:
    profile = fixtures.body_profile()
    garment = fixtures.woven_shirt()

    result = analyse_size(profile, garment, garment.size("L"))

    assert all(d.is_within_band for d in result.dimensions)
    assert result.verdict is FitVerdict.EXCELLENT


# ---------------------------------------------------------------------------
# Dimension scoring
# ---------------------------------------------------------------------------


def test_ease_inside_the_band_scores_full_marks() -> None:
    band = band_for(_WOVEN, GD.CHEST_WIDTH, FitIntent.REGULAR)
    assert band is not None
    for ease in (band.ideal_min_cm, 18.0, band.ideal_max_cm):
        assert dimension_score(ease, band) == 100.0


def test_tightness_is_penalised_harder_than_looseness() -> None:
    """The asymmetry is the point: loose is wearable, tight is not."""
    band = band_for(_WOVEN, GD.CHEST_WIDTH, FitIntent.REGULAR)
    assert band is not None

    three_cm_tight = dimension_score(band.ideal_min_cm - 3.0, band)
    three_cm_loose = dimension_score(band.ideal_max_cm + 3.0, band)

    assert three_cm_tight < three_cm_loose


def test_score_is_clamped_to_zero() -> None:
    band = band_for(_WOVEN, GD.CHEST_WIDTH, FitIntent.REGULAR)
    assert band is not None
    assert dimension_score(-100.0, band) == 0.0


def test_classification_matches_the_scoring_curve() -> None:
    band = band_for(_WOVEN, GD.CHEST_WIDTH, FitIntent.REGULAR)
    assert band is not None

    assert classify(band.ideal_min_cm + 1.0, band) is FitClassification.GOOD
    assert classify(band.ideal_min_cm - 1.0, band) is FitClassification.TIGHT
    assert classify(band.ideal_min_cm - 10.0, band) is FitClassification.TOO_TIGHT
    assert classify(band.ideal_max_cm + 1.0, band) is FitClassification.LOOSE
    assert classify(band.ideal_max_cm + 20.0, band) is FitClassification.TOO_LOOSE


# ---------------------------------------------------------------------------
# The headline behaviour: recommendation quality
# ---------------------------------------------------------------------------


def test_best_size_is_the_correct_size_not_the_largest() -> None:
    """The failure mode this system exists to avoid.

    Ease-based scoring rewards room, so without care the largest size always
    wins. Here L fits and XL is oversized; L must come first.
    """
    profile = fixtures.body_profile()
    garment = fixtures.woven_shirt()

    ranked = analyse_garment(profile, garment)

    assert ranked[0].size_label == "L"
    assert [r.size_label for r in ranked] == ["L", "XL", "M", "S"]
    assert ranked[0].final_score > ranked[1].final_score


def test_every_dimension_of_the_correct_size_sits_inside_its_band() -> None:
    profile = fixtures.body_profile()
    garment = fixtures.woven_shirt()

    result = analyse_size(profile, garment, garment.size("L"))

    outside = [d.label for d in result.dimensions if not d.is_within_band]
    assert outside == []
    assert result.final_score == pytest.approx(100.0)


def test_a_smaller_body_gets_a_smaller_recommendation() -> None:
    """Recommendations must actually respond to the body, not just the catalogue."""
    garment = fixtures.woven_shirt()

    small = fixtures.body_profile(
        {
            BodySite.CHEST_GIRTH: 88.0,
            BodySite.WAIST_GIRTH: 76.0,
            BodySite.HIP_GIRTH: 88.0,
            BodySite.SHOULDER_WIDTH: 42.5,
            BodySite.SLEEVE_LENGTH: 59.0,
            BodySite.OUTSEAM_TO_HIP: 68.0,
            BodySite.NECK_GIRTH: 36.0,
        }
    )

    assert analyse_garment(small, garment)[0].size_label == "S"


# ---------------------------------------------------------------------------
# The shoulder veto
# ---------------------------------------------------------------------------


def test_shoulder_failure_vetoes_a_size_that_scores_well_elsewhere() -> None:
    """A size generous everywhere but wrong at the shoulder must not win."""
    profile = fixtures.body_profile()
    absurd = fixtures.woven_shirt(
        {"L": {**fixtures.WOVEN_SHIRT_SIZES["L"], GD.SHOULDER_WIDTH: 54.0}}
    )

    result = analyse_size(profile, absurd, absurd.sizes[0])

    assert result.veto_applied
    assert result.veto_reason is not None
    assert "Shoulder" in result.veto_reason
    assert result.final_score <= CRITICAL_VETO_CEILING
    assert result.weighted_score > result.final_score  # the veto actually bit
    assert not result.is_recommendable


def test_veto_names_the_shoulder_as_the_limiting_dimension() -> None:
    profile = fixtures.body_profile()
    absurd = fixtures.woven_shirt(
        {"L": {**fixtures.WOVEN_SHIRT_SIZES["L"], GD.SHOULDER_WIDTH: 54.0}}
    )

    limiting = analyse_size(profile, absurd, absurd.sizes[0]).limiting_dimension

    assert limiting is not None
    assert limiting.dimension is GD.SHOULDER_WIDTH


def test_a_vetoed_size_loses_to_an_unvetoed_one() -> None:
    profile = fixtures.body_profile()
    garment = fixtures.woven_shirt(
        {
            "L": fixtures.WOVEN_SHIRT_SIZES["L"],
            "XXL": {**fixtures.WOVEN_SHIRT_SIZES["XL"], GD.SHOULDER_WIDTH: 55.0},
        }
    )

    ranked = analyse_garment(profile, garment)
    assert ranked[0].size_label == "L"
    assert ranked[-1].veto_applied


# ---------------------------------------------------------------------------
# Fit intent
# ---------------------------------------------------------------------------


def test_slim_intent_prefers_a_closer_size_than_relaxed() -> None:
    garment = fixtures.woven_shirt()

    slim = analyse_garment(fixtures.body_profile(intent=FitIntent.SLIM), garment)[0]
    relaxed = analyse_garment(fixtures.body_profile(intent=FitIntent.RELAXED), garment)[0]

    order = ["S", "M", "L", "XL"]
    assert order.index(slim.size_label) < order.index(relaxed.size_label)


# ---------------------------------------------------------------------------
# Garment class
# ---------------------------------------------------------------------------


def test_knit_and_woven_targets_differ() -> None:
    """A knit is cut closer; applying woven ease to a tee would oversize it."""
    woven_band = band_for(_WOVEN, GD.CHEST_WIDTH, FitIntent.REGULAR)
    knit_band = band_for(_KNIT, GD.CHEST_WIDTH, FitIntent.REGULAR)
    assert woven_band is not None and knit_band is not None
    assert knit_band.ideal_min_cm < woven_band.ideal_min_cm


def test_short_sleeves_skip_the_sleeve_length_comparison() -> None:
    """A 22 cm sleeve against a 62 cm arm is not a misfit; it is a t-shirt."""
    profile = fixtures.body_profile()
    tee = fixtures.knit_tee()

    result = analyse_size(profile, tee, tee.size("M"))

    scored = {d.dimension for d in result.dimensions}
    assert GD.SLEEVE_LENGTH not in scored
    assert any(s.dimension is GD.SLEEVE_LENGTH for s in result.skipped)


# ---------------------------------------------------------------------------
# Missing and invalid data
# ---------------------------------------------------------------------------


def test_missing_body_measurement_is_skipped_with_a_reason() -> None:
    profile = fixtures.body_profile(
        only={
            BodySite.HEIGHT,
            BodySite.CHEST_GIRTH,
            BodySite.SHOULDER_WIDTH,
            BodySite.SLEEVE_LENGTH,
        }
    )
    garment = fixtures.woven_shirt()

    result = analyse_size(profile, garment, garment.size("L"))

    skipped = {s.dimension for s in result.skipped}
    assert GD.WAIST_WIDTH in skipped
    reason = next(s.reason for s in result.skipped if s.dimension is GD.WAIST_WIDTH)
    assert "waist" in reason.lower()


def test_partial_data_lowers_coverage_and_confidence() -> None:
    garment = fixtures.woven_shirt()
    full = analyse_size(fixtures.body_profile(), garment, garment.size("L"))
    partial = analyse_size(
        fixtures.body_profile(
            only={BodySite.HEIGHT, BodySite.CHEST_GIRTH, BodySite.SHOULDER_WIDTH}
        ),
        garment,
        garment.size("L"),
    )

    assert partial.confidence.coverage < full.confidence.coverage
    assert partial.confidence.overall < full.confidence.overall


def test_no_overlapping_measurements_raises() -> None:
    profile = fixtures.body_profile(only={BodySite.HEIGHT})
    garment = fixtures.woven_shirt()

    with pytest.raises(InsufficientFitDataError, match="could be compared"):
        analyse_size(profile, garment, garment.size("L"))


def test_unverified_garment_data_lowers_confidence() -> None:
    profile = fixtures.body_profile()
    verified = fixtures.woven_shirt()

    unverified = fixtures.woven_shirt()
    unverified = unverified.model_copy(
        update={
            "sizes": tuple(
                s.model_copy(
                    update={
                        "dimensions": {
                            d: m.model_copy(
                                update={"provenance": GarmentProvenance.SYNTHETIC_DEMO}
                            )
                            for d, m in s.dimensions.items()
                        }
                    }
                )
                for s in unverified.sizes
            )
        }
    )

    a = analyse_size(profile, verified, verified.size("L"))
    b = analyse_size(profile, unverified, unverified.size("L"))

    assert a.confidence.garment_data_confidence == 1.0
    assert b.confidence.garment_data_confidence == 0.0
    assert b.confidence.overall < a.confidence.overall


def test_tape_measured_body_scores_higher_confidence_than_estimated() -> None:
    garment = fixtures.woven_shirt()
    estimated = fixtures.body_profile(confidence=0.55, source=MeasurementSource.ESTIMATED)
    measured = fixtures.body_profile(confidence=1.0, source=MeasurementSource.TAPE_MEASURED)

    a = analyse_size(estimated, garment, garment.size("L"))
    b = analyse_size(measured, garment, garment.size("L"))

    assert b.confidence.overall > a.confidence.overall
    # Confidence must not change the geometry.
    assert a.final_score == b.final_score


# ---------------------------------------------------------------------------
# Trace completeness
# ---------------------------------------------------------------------------


def test_every_dimension_carries_a_complete_trace() -> None:
    """The explanation UI renders these fields; none may be absent."""
    profile = fixtures.body_profile()
    garment = fixtures.woven_shirt()

    result = analyse_size(profile, garment, garment.size("L"))

    for d in result.dimensions:
        assert d.rationale
        assert d.material_note
        assert d.effective_ease_cm == pytest.approx(d.raw_ease_cm + d.stretch_allowance_cm)
        assert d.ideal_min_cm <= d.ideal_max_cm
        assert 0.0 <= d.score <= 100.0


def test_result_serialises_to_json() -> None:
    """The trace crosses the API boundary intact."""
    profile = fixtures.body_profile()
    garment = fixtures.woven_shirt()

    payload = analyse_size(profile, garment, garment.size("L")).model_dump_json()

    assert '"chest_width"' in payload
    assert '"effective_ease_cm"' in payload


