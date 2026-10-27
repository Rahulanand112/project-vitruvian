"""Measurement engine behaviour.

The central tests are round trips: a body of known dimensions is rendered into
a silhouette, and the engine must recover the dimensions that went in.
"""

from __future__ import annotations

import math

import pytest
from app.domain.enums import BodySite, MeasurementSource
from app.domain.measurement.anatomy import (
    ACROMION_OFFSET_CM,
    BACK_CURVATURE_FACTOR,
    tailor_shoulder_width,
)
from app.domain.measurement.engine import MeasurementError, estimate_measurements
from app.domain.measurement.geometry import (
    CalibrationError,
    centimetres_per_pixel,
    ellipse_perimeter,
    girth_from_width_and_depth,
    solve_shape_coefficient,
)
from app.domain.measurement.quality import assess_capture

from tests.domain import capture_fixtures as cf


def _value(result, site: BodySite) -> float:
    estimate = next((e for e in result.estimates if e.site is site), None)
    assert estimate is not None, f"{site} was not estimated"
    return estimate.value_cm


# ---------------------------------------------------------------------------
# Geometry primitives
# ---------------------------------------------------------------------------


def test_ellipse_perimeter_reduces_to_a_circle() -> None:
    """With equal axes the ellipse is a circle, so P must be 2*pi*r."""
    assert ellipse_perimeter(10.0, 10.0) == pytest.approx(2 * math.pi * 10.0, rel=1e-9)


def test_ellipse_perimeter_is_between_its_bounds() -> None:
    """A real ellipse's perimeter lies between the two circles that bound it."""
    a, b = 16.0, 11.5
    perimeter = ellipse_perimeter(a, b)
    assert 2 * math.pi * b < perimeter < 2 * math.pi * a


def test_scale_is_height_over_pixels() -> None:
    assert centimetres_per_pixel(180.0, 900.0) == pytest.approx(0.2)


def test_a_subject_too_small_in_frame_is_rejected() -> None:
    with pytest.raises(CalibrationError, match="px tall"):
        centimetres_per_pixel(175.0, 10.0)


def test_shape_coefficient_round_trips() -> None:
    """Calibration must recover exactly the factor it is asked to explain."""
    width, depth, measured = 32.0, 23.0, 96.0
    k = solve_shape_coefficient(width, depth, measured)
    assert girth_from_width_and_depth(width, depth, k) == pytest.approx(measured)


def test_default_shape_coefficient_applies_no_correction() -> None:
    """An uncalibrated system must report the model's own answer, unfudged."""
    assert girth_from_width_and_depth(32.0, 23.0) == pytest.approx(
        ellipse_perimeter(16.0, 11.5)
    )


def test_shoulder_conversion_applies_both_corrections_in_order() -> None:
    expected = (35.0 + ACROMION_OFFSET_CM) * BACK_CURVATURE_FACTOR
    assert tailor_shoulder_width(35.0) == pytest.approx(expected)


# ---------------------------------------------------------------------------
# Round trip: known body in, known body out
# ---------------------------------------------------------------------------


def test_chest_girth_matches_the_ellipse_of_the_rendered_body() -> None:
    """The headline round trip.

    Whatever width and depth the fixture renders at the chest, the engine must
    return the perimeter of that ellipse. Referencing the fixture constants
    rather than literals keeps this a test of the geometry, not of the fixture.
    """
    result = estimate_measurements(cf.submission())

    expected = girth_from_width_and_depth(cf.CHEST_WIDTH_CM, cf.CHEST_DEPTH_CM)
    assert _value(result, BodySite.CHEST_GIRTH) == pytest.approx(expected, rel=0.02)


def test_the_reference_body_measures_like_a_real_adult() -> None:
    """A sanity check on the fixture itself.

    If the synthetic body stops resembling a person, every downstream test
    still passes while proving nothing useful.
    """
    result = estimate_measurements(cf.submission())

    assert 95.0 < _value(result, BodySite.CHEST_GIRTH) < 105.0
    assert 83.0 < _value(result, BodySite.WAIST_GIRTH) < 93.0
    assert 92.0 < _value(result, BodySite.HIP_GIRTH) < 102.0
    assert 43.0 < _value(result, BodySite.SHOULDER_WIDTH) < 49.0
    assert 57.0 < _value(result, BodySite.SLEEVE_LENGTH) < 67.0


def test_waist_and_hip_girths_round_trip_too() -> None:
    result = estimate_measurements(cf.submission())

    assert _value(result, BodySite.WAIST_GIRTH) == pytest.approx(
        girth_from_width_and_depth(cf.WAIST_WIDTH_CM, cf.WAIST_DEPTH_CM), rel=0.02
    )
    assert _value(result, BodySite.HIP_GIRTH) == pytest.approx(
        girth_from_width_and_depth(cf.HIP_WIDTH_CM, cf.HIP_DEPTH_CM), rel=0.02
    )


def test_a_wider_body_yields_a_larger_chest() -> None:
    """The engine must respond to the silhouette, not return constants."""
    narrow = estimate_measurements(cf.submission())

    wide_widths = {**cf.REFERENCE_FRONT_WIDTHS_CM, cf.CHEST_FRACTION: 45.0}
    wide = estimate_measurements(cf.submission(front=cf.front_view(wide_widths)))

    assert _value(wide, BodySite.CHEST_GIRTH) > _value(narrow, BodySite.CHEST_GIRTH) + 10.0


def test_neck_girth_is_not_estimated_from_the_silhouette() -> None:
    """Deliberately absent.

    A horizontal scan cannot separate the neck from the shoulders, and the
    value it produces is around 10 cm too large - enough to score collar fit at
    zero on every size. Not answering is the correct answer here.
    """
    result = estimate_measurements(cf.submission())

    assert all(estimate.site is not BodySite.NECK_GIRTH for estimate in result.estimates)


def test_shoulder_width_is_the_corrected_tailor_measurement() -> None:
    result = estimate_measurements(cf.submission())

    landmark_span = cf.SHOULDER_HALF_SPAN_CM * 2
    assert _value(result, BodySite.SHOULDER_WIDTH) == pytest.approx(
        tailor_shoulder_width(landmark_span), rel=0.02
    )
    # Sanity: the corrected value must exceed the raw landmark span.
    assert _value(result, BodySite.SHOULDER_WIDTH) > landmark_span


def test_height_is_echoed_as_the_calibration_input() -> None:
    result = estimate_measurements(cf.submission(height_cm=182.0))
    assert _value(result, BodySite.HEIGHT) == 182.0


def test_measurements_scale_with_stated_height() -> None:
    """Everything is derived from the one calibration input, so it must scale."""
    shorter = estimate_measurements(cf.submission(height_cm=160.0))
    taller = estimate_measurements(cf.submission(height_cm=190.0))

    ratio = _value(taller, BodySite.CHEST_GIRTH) / _value(shorter, BodySite.CHEST_GIRTH)
    assert ratio == pytest.approx(190.0 / 160.0, rel=0.01)


def test_sleeve_length_follows_the_bend_of_the_arm() -> None:
    """Shoulder to elbow to wrist, not shoulder to wrist in a straight line."""
    result = estimate_measurements(cf.submission())
    sleeve = _value(result, BodySite.SLEEVE_LENGTH)

    assert 45.0 < sleeve < 80.0  # plausible for a 175 cm subject


def test_torso_length_is_anatomical_not_garment_shaped() -> None:
    """Shoulder line to hip level, around 55 cm on a 175 cm subject."""
    result = estimate_measurements(cf.submission())
    assert 45.0 < _value(result, BodySite.OUTSEAM_TO_HIP) < 65.0


# ---------------------------------------------------------------------------
# Degrading without a side view
# ---------------------------------------------------------------------------


def test_a_capture_without_a_side_view_still_produces_measurements() -> None:
    result = estimate_measurements(cf.submission(with_side=False))

    assert not result.side_view_used
    assert _value(result, BodySite.CHEST_GIRTH) > 0


def test_assumed_depth_is_declared_in_the_method_and_note() -> None:
    """A guessed depth must never look like a measured one."""
    result = estimate_measurements(cf.submission(with_side=False))
    chest = next(e for e in result.estimates if e.site is BodySite.CHEST_GIRTH)

    assert "assumed" in chest.method
    assert chest.note is not None and "side photograph" in chest.note


def test_omitting_the_side_view_lowers_confidence() -> None:
    with_side = estimate_measurements(cf.submission())
    without_side = estimate_measurements(cf.submission(with_side=False))

    a = next(e for e in with_side.estimates if e.site is BodySite.CHEST_GIRTH)
    b = next(e for e in without_side.estimates if e.site is BodySite.CHEST_GIRTH)
    assert b.confidence < a.confidence


# ---------------------------------------------------------------------------
# Capture quality
# ---------------------------------------------------------------------------


def test_a_clean_capture_scores_well() -> None:
    quality = estimate_measurements(cf.submission()).quality

    assert quality.overall > 0.8
    assert quality.warnings == ()


def test_a_tilted_subject_is_penalised_and_advised() -> None:
    """A subject turned this far is now refused outright, not merely penalised.

    Updated for the quality gate. The fixture's tilt is past the point where
    ``pose_squareness`` scores zero, which took the geometric mean to zero
    too - so before gating this capture produced a full set of girths, every
    one of them labelled with a confidence of 0.0, and the application went on
    to recommend a size from them. Scoring the problem was never the gap; not
    acting on the score was.

    The measurement is still the same measurement, and the advice is still the
    same advice. What changed is that the advice now arrives instead of a
    number rather than beside one.
    """
    tilted = cf.front_view(shoulder_tilt_fraction=0.05)
    submission = cf.submission(front=tilted)

    quality = assess_capture(submission)
    squareness = quality.component("pose_squareness")
    assert squareness is not None and squareness.score is not None
    assert squareness.score < 0.6
    assert any("square to the camera" in warning for warning in quality.warnings)

    with pytest.raises(MeasurementError) as refusal:
        estimate_measurements(submission)
    assert "turned too far" in str(refusal.value)
    assert "square to the camera" in str(refusal.value)


def test_poor_landmark_visibility_lowers_confidence() -> None:
    """Low visibility lowers confidence; very low visibility stops the capture.

    Updated for the quality gate. Every body level is placed from the shoulder
    and hip landmarks, so when the model reports it can barely see them the
    levels are guesswork - and a girth measured at a guessed level is not a
    measurement of anything. Note the overall score here is a respectable
    0.74: five good components outvoted the one that had failed, which is
    precisely why the floor is per-component rather than on the average.
    """
    faint = cf.front_view(visibility=0.3)
    submission = cf.submission(front=faint)

    quality = assess_capture(submission)
    visibility = quality.component("landmark_visibility")
    assert visibility is not None and visibility.score == pytest.approx(0.3)
    assert quality.overall < 0.8

    with pytest.raises(MeasurementError) as refusal:
        estimate_measurements(submission)
    assert "30%" in str(refusal.value)


def test_middling_landmark_visibility_still_measures() -> None:
    """The gate must not become a wall.

    Just above the floor the capture is measured as normal. A system that
    refused anything imperfect would refuse most real photographs, which is
    how a safety check turns into a feature nobody can use.
    """
    result = estimate_measurements(cf.submission(front=cf.front_view(visibility=0.5)))

    assert result.gate.usable
    assert result.estimates


def test_a_distant_subject_is_flagged_for_framing() -> None:
    """Filling too little of the frame means too few pixels per centimetre.

    Updated for the quality gate. This fixture shrinks the front view without
    touching the side view, so the two end up disagreeing about the subject's
    height by more than the tolerated margin - and pairing a width from one
    view with a depth from the other is then meaningless. The capture is
    refused for that disagreement, which is the more specific fault of the
    two, and the framing component still records what it recorded before.
    """
    distant = cf.front_view(subject_top_px=400.0, subject_bottom_px=700.0)
    submission = cf.submission(front=distant)

    quality = assess_capture(submission)
    framing = quality.component("framing")
    assert framing is not None and framing.score is not None
    assert framing.score < 0.8
    assert any("further back" in w or "fills more" in w for w in quality.warnings)

    with pytest.raises(MeasurementError) as refusal:
        estimate_measurements(submission)
    assert "disagree about how tall" in str(refusal.value)


def test_a_distant_subject_in_a_single_view_is_refused_for_framing() -> None:
    """With no second view to disagree with, framing is the fault named."""
    distant = cf.front_view(subject_top_px=430.0, subject_bottom_px=560.0)

    with pytest.raises(MeasurementError) as refusal:
        estimate_measurements(cf.submission(with_side=False, front=distant))
    assert "too little of the frame" in str(refusal.value)


def test_quality_components_that_cannot_be_computed_are_reported_as_unavailable() -> None:
    """An uncomputable component must not be silently scored as good."""
    quality = estimate_measurements(cf.submission(with_side=False)).quality

    consistency = quality.component("view_consistency")
    assert consistency is not None
    assert consistency.score is None
    assert not consistency.available


# ---------------------------------------------------------------------------
# Failure modes
# ---------------------------------------------------------------------------


def test_missing_torso_landmarks_is_an_explained_failure() -> None:
    view = cf.front_view()
    stripped = view.model_copy(
        update={
            "landmarks": [
                point.model_copy(update={"x": 0.5, "y": 0.5})
                if point.index in (11, 12, 23, 24)
                else point
                for point in view.landmarks
            ]
        }
    )

    with pytest.raises(MeasurementError, match="hips were detected above the shoulders"):
        estimate_measurements(cf.submission(front=stripped))


def test_an_upside_down_subject_is_rejected() -> None:
    view = cf.front_view()
    flipped = view.model_copy(
        update={
            "landmarks": [
                point.model_copy(update={"y": 1.0 - point.y}) for point in view.landmarks
            ]
        }
    )

    with pytest.raises(MeasurementError, match="lying down, upside down"):
        estimate_measurements(cf.submission(front=flipped))


# ---------------------------------------------------------------------------
# Handing over to the fit engine
# ---------------------------------------------------------------------------


def test_result_converts_to_a_body_profile_marked_as_estimated() -> None:
    profile = estimate_measurements(cf.submission()).to_profile()

    assert profile.height_cm == cf.DEFAULT_HEIGHT_CM
    assert BodySite.CHEST_GIRTH in profile.sites

    for measurement in profile.measurements.values():
        assert measurement.source is MeasurementSource.ESTIMATED
        assert measurement.method


def test_the_profile_drives_a_real_fit_analysis() -> None:
    """The two engines must actually connect."""
    from app.domain.recommendation import recommend_size

    from tests.domain import fixtures

    profile = estimate_measurements(cf.submission()).to_profile()
    recommendation = recommend_size(profile, fixtures.woven_shirt())

    assert recommendation.recommended_size in {"S", "M", "L", "XL"}
    assert recommendation.headline
