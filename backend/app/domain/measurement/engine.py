"""The measurement engine.

Turns a capture - landmarks plus a silhouette width profile - into a body
profile the fit engine can use.

    subject height (given)
      -> centimetres per pixel
      -> body levels located from the shoulder and hip landmarks
      -> widths from the front view, depths from the side view
      -> girths as elliptical perimeters
      -> linear measurements from landmark geometry

Every value produced here is an **estimate**. Each carries the method that
produced it and a confidence derived from observable capture quality, and each
can be overridden by the user with a tape measurement. Nothing in this module
claims to measure a body; it claims to estimate one, and says how well.
"""

from __future__ import annotations

import math

from pydantic import BaseModel, ConfigDict

from app.domain.body import BodyMeasurement, BodyProfile
from app.domain.bodymodel.cross_section import CrossSection, section_geometry_for
from app.domain.enums import BodySite, BodyType, FitIntent, MeasurementSource
from app.domain.measurement.anatomy import (
    ANKLE_HEIGHT_FRACTION,
    CHEST_LEVEL,
    HIP_LEVEL,
    KNEE_HEIGHT_FRACTION,
    THIGH_HEIGHT_FRACTION,
    WAIST_LEVEL,
    BodyLevel,
    Landmark,
    levels_for,
    tailor_shoulder_width,
)
from app.domain.measurement.geometry import (
    CalibrationError,
    centimetres_per_pixel,
    girth_from_width_and_depth,
    polyline_length,
)
from app.domain.measurement.quality import CaptureQuality, QualityGate, assess_capture, gate
from app.schemas.capture import CaptureSubmission, ViewCapture

_LEVEL_TO_SITE: dict[str, BodySite] = {
    CHEST_LEVEL.name: BodySite.CHEST_GIRTH,
    WAIST_LEVEL.name: BodySite.WAIST_GIRTH,
    HIP_LEVEL.name: BodySite.HIP_GIRTH,
}


def assumed_depth_to_width(site: BodySite, body_type: BodyType) -> float:
    """Depth-to-width ratio to assume when no side view was supplied.

    Read from the body model's own section table rather than kept here. The
    two used to hold the same three male numbers in two places, which meant a
    single-photograph capture and the rendered body could silently come to
    disagree about the shape of the same person - and it meant the female
    ratios added to the body model were not reaching the measurement engine at
    all.

    These are **project assumptions**, not survey values. A measurement
    derived through one is reported at markedly lower confidence, and the
    interface says a side photograph would replace the assumption with a
    measurement.
    """
    return section_geometry_for(body_type)[site][2]


def measured_levels(body_type: BodyType = BodyType.MALE) -> tuple[BodyLevel, ...]:
    """Levels the engine will estimate a girth for, for this body type.

    **The neck is deliberately excluded.** A horizontal scan of a silhouette
    cannot isolate the neck: the transition from neck to shoulder happens over
    a few percent of body height, so any row sampled there includes shoulder
    mass and the resulting girth comes out roughly 10 cm too large. Reporting
    it anyway made collar fit score zero on every size and dragged
    recommendations a full size down.

    Sub-pixel edges and band medians, added in the precision pass, do not
    change this. Both reduce *noise* in a width that is being measured
    correctly; the neck's problem is that the width being measured is the
    wrong width - shoulder mass, not neck - and no amount of precision about
    the wrong quantity makes it the right one. See
    ``tests/domain/test_neck_exclusion.py``, which measures the error rather
    than asserting the claim.

    The honest consequence is that collar fit is simply not assessed unless
    the user enters a neck measurement by tape. A skipped dimension with a
    stated reason is worth more than a confidently wrong one.
    """
    return tuple(level for level in levels_for(body_type) if level.name in _LEVEL_TO_SITE)


class MeasurementError(ValueError):
    """The capture cannot be turned into measurements."""


class MeasurementEstimate(BaseModel):
    """One estimated measurement, with how it was produced."""

    model_config = ConfigDict(frozen=True)

    site: BodySite
    value_cm: float
    method: str
    confidence: float
    note: str | None = None


class MeasurementResult(BaseModel):
    """Everything the engine produced from one capture."""

    model_config = ConfigDict(frozen=True)

    height_cm: float
    estimates: tuple[MeasurementEstimate, ...]
    cross_sections: tuple[CrossSection, ...] = ()
    """The width/depth pairs the girths were computed from.

    A girth alone does not determine a cross-section - many ellipses share a
    perimeter - so without these the 3D model would have to guess the shape
    back out of the number. Returning them means a captured body is rendered
    with the depth that was actually measured rather than an assumed ratio.
    """
    quality: CaptureQuality
    gate: QualityGate
    """Whether the capture was good enough to measure, and how loudly to hedge.

    Always present rather than only on a bad capture, so the interface reads
    one field instead of inferring a verdict from a score it would have to
    re-threshold itself."""
    centimetres_per_pixel: float
    side_view_used: bool
    body_type: BodyType = BodyType.MALE
    """Which set of level positions and proportions this capture was measured
    against. Echoed back so the client cannot pair a capture with the wrong
    body model later."""

    def to_profile(self, label: str = "My measurements") -> BodyProfile:
        """Assemble a body profile the fit engine can consume."""
        measurements = {
            estimate.site: BodyMeasurement(
                site=estimate.site,
                value_cm=estimate.value_cm,
                source=MeasurementSource.ESTIMATED,
                confidence=estimate.confidence,
                method=estimate.method,
                note=estimate.note,
            )
            for estimate in self.estimates
        }
        return BodyProfile(
            label=label,
            height_cm=self.height_cm,
            body_type=self.body_type,
            fit_intent=FitIntent.REGULAR,
            measurements=measurements,
        )


# ---------------------------------------------------------------------------
# Locating body levels
# ---------------------------------------------------------------------------


def _subject_fraction(view: ViewCapture, normalised_y: float) -> float:
    """Convert an image-normalised y into a fraction of the subject's height.

    Landmarks are normalised to the image; the width profile is indexed by
    position down the subject. Without this conversion the two would be
    silently misaligned by however much empty space sits above the head.
    """
    y_px = normalised_y * view.image_height_px
    return (y_px - view.subject_top_px) / view.subject_pixel_height


def _torso_span(view: ViewCapture) -> tuple[float, float]:
    """Shoulder and hip positions as fractions of subject height."""
    shoulders = [view.landmark(Landmark.LEFT_SHOULDER), view.landmark(Landmark.RIGHT_SHOULDER)]
    hips = [view.landmark(Landmark.LEFT_HIP), view.landmark(Landmark.RIGHT_HIP)]

    if any(point is None for point in shoulders + hips):
        raise MeasurementError(
            "Shoulder and hip landmarks are required to locate body levels, "
            "and at least one was not detected. Make sure the whole torso is "
            "visible in the photograph."
        )

    shoulder_y = sum(_subject_fraction(view, p.y) for p in shoulders if p) / 2.0
    hip_y = sum(_subject_fraction(view, p.y) for p in hips if p) / 2.0

    if hip_y <= shoulder_y:
        raise MeasurementError(
            "The hips were detected above the shoulders. The subject may be "
            "lying down, upside down, or only partly in frame."
        )
    return shoulder_y, hip_y


def _level_fraction(view: ViewCapture, torso_fraction: float) -> float:
    shoulder_y, hip_y = _torso_span(view)
    return shoulder_y + torso_fraction * (hip_y - shoulder_y)


# ---------------------------------------------------------------------------
# The engine
# ---------------------------------------------------------------------------


def estimate_measurements(submission: CaptureSubmission) -> MeasurementResult:
    """Estimate body measurements from a capture."""
    front = submission.front
    quality = assess_capture(submission)

    # Refused before anything is computed. A capture that fails here would
    # otherwise produce a full set of girths, each with a method string and a
    # confidence, from landmarks the model could not see - and the output
    # would look exactly like a good one.
    verdict = gate(quality)
    if not verdict.usable:
        raise MeasurementError(" ".join(verdict.reasons))

    try:
        scale = centimetres_per_pixel(submission.height_cm, front.subject_pixel_height)
    except CalibrationError as exc:
        raise MeasurementError(str(exc)) from exc

    side_scale: float | None = None
    if submission.side is not None:
        try:
            side_scale = centimetres_per_pixel(
                submission.height_cm, submission.side.subject_pixel_height
            )
        except CalibrationError:
            # A bad side view degrades to the single-view path rather than
            # failing the whole capture.
            side_scale = None

    estimates: list[MeasurementEstimate] = [
        MeasurementEstimate(
            site=BodySite.HEIGHT,
            value_cm=submission.height_cm,
            method="supplied by the user",
            confidence=1.0,
            note="The calibration input. Every other measurement is scaled from it.",
        )
    ]

    body_type = submission.body_type
    girths, sections = _girth_estimates(submission, scale, side_scale, quality, body_type)
    estimates.extend(girths)
    estimates.extend(_linear_estimates(front, scale, quality, body_type))

    return MeasurementResult(
        height_cm=submission.height_cm,
        estimates=tuple(estimates),
        cross_sections=tuple(sections),
        quality=quality,
        gate=verdict,
        centimetres_per_pixel=scale,
        side_view_used=side_scale is not None,
        body_type=body_type,
    )


def _girth_estimates(
    submission: CaptureSubmission,
    scale: float,
    side_scale: float | None,
    quality: CaptureQuality,
    body_type: BodyType = BodyType.MALE,
) -> tuple[list[MeasurementEstimate], list[CrossSection]]:
    front = submission.front
    side = submission.side if side_scale is not None else None

    estimates: list[MeasurementEstimate] = []
    sections: list[CrossSection] = []

    for level in measured_levels(body_type):
        site = _LEVEL_TO_SITE[level.name]

        width_cm = front.width_at(_level_fraction(front, level.torso_fraction)) * scale
        if width_cm <= 0:
            continue  # the silhouette had no body at this level

        if side is not None and side_scale is not None:
            depth_cm = side.width_at(_level_fraction(side, level.torso_fraction)) * side_scale
            method = (
                f"elliptical girth from a {width_cm:.1f} cm front width and a "
                f"{depth_cm:.1f} cm side depth"
            )
            note = level.rationale
            confidence = quality.overall
        else:
            ratio = assumed_depth_to_width(site, body_type)
            depth_cm = width_cm * ratio
            method = (
                f"elliptical girth from a {width_cm:.1f} cm front width, with depth "
                f"assumed at {ratio:.2f} x width"
            )
            note = (
                "No side view was supplied, so body depth was assumed from a "
                "typical proportion rather than measured. A side photograph "
                "would replace this assumption."
            )
            confidence = quality.overall * 0.6

        if depth_cm <= 0:
            continue

        girth_cm = girth_from_width_and_depth(width_cm, depth_cm)

        estimates.append(
            MeasurementEstimate(
                site=site,
                value_cm=girth_cm,
                method=method,
                confidence=min(1.0, max(0.0, confidence)),
                note=note,
            )
        )

        sections.append(
            CrossSection(
                site=site,
                label=level.name.capitalize(),
                # Clamped: when the mask bounds and the landmarks disagree - a
                # partially framed subject, say - a computed level can fall
                # outside the body. That is a degraded capture, already
                # reflected in the quality score, not a reason to fail.
                height_fraction=min(
                    1.0, max(0.0, _level_fraction(front, level.torso_fraction))
                ),
                width_cm=width_cm,
                depth_cm=depth_cm,
                girth_cm=girth_cm,
                # Only 'measured' when the depth came from a real side view.
                source="measured" if side is not None else "derived",
            )
        )

    return estimates, sections


def _landmark_distance_cm(
    view: ViewCapture, a: Landmark, b: Landmark, scale: float
) -> float | None:
    """Distance between two landmarks, in centimetres."""
    first = view.landmark(a)
    second = view.landmark(b)
    if first is None or second is None:
        return None

    dx = (second.x - first.x) * view.image_width_px
    dy = (second.y - first.y) * view.image_height_px
    return math.hypot(dx, dy) * scale


def _linear_estimates(
    view: ViewCapture,
    scale: float,
    quality: CaptureQuality,
    body_type: BodyType = BodyType.MALE,
) -> list[MeasurementEstimate]:
    estimates: list[MeasurementEstimate] = []
    confidence = quality.overall
    hip_level = next(
        level for level in levels_for(body_type) if level.name == HIP_LEVEL.name
    )

    # --- Shoulder ---
    landmark_span = _landmark_distance_cm(
        view, Landmark.LEFT_SHOULDER, Landmark.RIGHT_SHOULDER, scale
    )
    if landmark_span and landmark_span > 0:
        estimates.append(
            MeasurementEstimate(
                site=BodySite.SHOULDER_WIDTH,
                value_cm=tailor_shoulder_width(landmark_span, body_type),
                method=(
                    f"{landmark_span:.1f} cm between shoulder landmarks, corrected "
                    f"outward to the acromion and along the curve of the back"
                ),
                confidence=confidence,
                note=(
                    "The correction constants are modelling assumptions. Because the "
                    "shoulder is the fit engine's hard constraint, a tape measurement "
                    "here improves recommendations more than any other correction."
                ),
            )
        )

    # --- Sleeve length: shoulder to elbow to wrist, averaged over both arms ---
    arm_lengths: list[float] = []
    for shoulder, elbow, wrist in (
        (Landmark.LEFT_SHOULDER, Landmark.LEFT_ELBOW, Landmark.LEFT_WRIST),
        (Landmark.RIGHT_SHOULDER, Landmark.RIGHT_ELBOW, Landmark.RIGHT_WRIST),
    ):
        points = [view.landmark(index) for index in (shoulder, elbow, wrist)]
        if any(point is None for point in points):
            continue
        pixels = [
            (point.x * view.image_width_px, point.y * view.image_height_px)
            for point in points
            if point
        ]
        arm_lengths.append(polyline_length(pixels) * scale)

    if arm_lengths:
        estimates.append(
            MeasurementEstimate(
                site=BodySite.SLEEVE_LENGTH,
                value_cm=sum(arm_lengths) / len(arm_lengths),
                method=(
                    "shoulder to elbow to wrist along the arm, averaged over "
                    f"{len(arm_lengths)} arm(s)"
                ),
                confidence=confidence,
                note=(
                    "Measured along the bend of the arm rather than in a straight "
                    "line, matching how a sleeve is measured."
                ),
            )
        )

    # --- Shoulder line down to the hip circumference level ---
    try:
        shoulder_y, hip_y = _torso_span(view)
    except MeasurementError:
        return estimates

    hip_y_fraction = shoulder_y + hip_level.torso_fraction * (hip_y - shoulder_y)
    torso_px = (hip_y_fraction - shoulder_y) * view.subject_pixel_height
    if torso_px > 0:
        estimates.append(
            MeasurementEstimate(
                site=BodySite.OUTSEAM_TO_HIP,
                value_cm=torso_px * scale,
                method="shoulder line to the hip circumference level",
                confidence=confidence,
                note=hip_level.rationale,
            )
        )

    # --- Upper arm girth, from the silhouette at bicep height ---
    upper_arm = _upper_arm_girth(view, scale, confidence)
    if upper_arm is not None:
        estimates.append(upper_arm)

    estimates.extend(_leg_estimates(view, scale, confidence, body_type))

    return estimates


# Depth-to-width ratios for the leg, used to turn a measured width into a
# girth. Stated assumptions, like every other ratio in this module: a thigh
# is close to round, a knee slightly flattened front-to-back, an ankle more
# so. A side photograph does not help here - in profile the two legs overlap
# completely, so there is no second view to measure a leg's depth from, which
# is why these are assumptions rather than a fallback.
_LEG_DEPTH_TO_WIDTH: dict[BodySite, float] = {
    BodySite.THIGH_GIRTH: 0.92,
    BodySite.KNEE_GIRTH: 0.88,
    BodySite.ANKLE_GIRTH: 0.78,
}

_LEG_LEVELS: tuple[tuple[BodySite, float, str], ...] = (
    (BodySite.THIGH_GIRTH, THIGH_HEIGHT_FRACTION, "just below the crotch"),
    (BodySite.KNEE_GIRTH, KNEE_HEIGHT_FRACTION, "at the knee"),
    (BodySite.ANKLE_GIRTH, ANKLE_HEIGHT_FRACTION, "above the ankle bone"),
)


def _leg_estimates(
    view: ViewCapture,
    scale: float,
    confidence: float,
    body_type: BodyType,
) -> list[MeasurementEstimate]:
    """Thigh, knee and ankle girths from the separated-leg profile.

    These are the measurements trousers are actually fitted on, and until the
    capture could separate the two legs there was no way to take them: the
    torso profile follows the run containing the body midline, and below the
    crotch that midline is the gap between the legs.

    Every level here is measured from *one* leg, which is what a tape around
    a thigh measures. Where the browser could not separate the legs the
    profile carries a gap rather than a number, and this returns nothing for
    that level - a skipped measurement with a stated reason, as everywhere
    else in this engine.
    """
    estimates: list[MeasurementEstimate] = []

    for site, height_fraction, where in _LEG_LEVELS:
        width_px = view.leg_width_at(height_fraction)
        if width_px is None or width_px <= 0:
            continue

        width_cm = width_px * scale
        ratio = _LEG_DEPTH_TO_WIDTH[site]
        girth_cm = girth_from_width_and_depth(width_cm, width_cm * ratio)

        estimates.append(
            MeasurementEstimate(
                site=site,
                value_cm=girth_cm,
                method=(
                    f"elliptical girth from a {width_cm:.1f} cm silhouette width "
                    f"{where}, with depth assumed at {ratio:.2f} x width"
                ),
                # Lower than the trunk girths and deliberately so: a trunk
                # depth can be measured from a side photograph, and a leg's
                # cannot, because in profile the two legs overlap completely.
                confidence=min(1.0, max(0.0, confidence * 0.7)),
                note=(
                    "Measured from one leg in the front view. The depth is a "
                    "stated proportion rather than a measurement - a side "
                    "photograph cannot supply it, because the legs overlap in "
                    "profile. Enter a tape measurement if trouser fit matters "
                    "to you."
                ),
            )
        )

    return estimates


def _upper_arm_girth(
    view: ViewCapture, scale: float, confidence: float
) -> MeasurementEstimate | None:
    """Estimate upper-arm girth from the arm's length, not the silhouette.

    The silhouette profile follows the torso, not the arms, so it cannot
    supply an arm width. Upper-arm girth is instead derived from upper-arm
    length using a fixed proportion - a weak estimate, reported as such, and
    included only because the sleeve-opening comparison is otherwise skipped
    entirely.
    """
    upper_arm_cm = _landmark_distance_cm(
        view, Landmark.LEFT_SHOULDER, Landmark.LEFT_ELBOW, scale
    ) or _landmark_distance_cm(view, Landmark.RIGHT_SHOULDER, Landmark.RIGHT_ELBOW, scale)

    if not upper_arm_cm or upper_arm_cm <= 0:
        return None

    # Project assumption: upper-arm girth is roughly the upper-arm length.
    # Both are around 30 cm on an average adult. This is the weakest estimate
    # the engine produces and its confidence says so.
    return MeasurementEstimate(
        site=BodySite.UPPER_ARM_GIRTH,
        value_cm=upper_arm_cm,
        method="assumed equal to upper-arm length, a coarse proportional estimate",
        confidence=min(1.0, confidence * 0.4),
        note=(
            "The silhouette profile follows the torso, so the arm's width cannot be "
            "read from it. This is the least reliable estimate produced; enter a tape "
            "measurement if the sleeve-opening fit matters to you."
        ),
    )
