"""Synthetic captures for measurement-engine tests.

Rather than checking the engine against recorded output, these fixtures build
a body of *known* dimensions, render the silhouette that body would produce,
and let the tests assert that the engine recovers what went in. A round trip
tests the geometry itself; a golden file would only test that the code has not
changed.

No images are involved. The capture contract carries numbers, so the fixtures
are numbers.
"""

from __future__ import annotations

from itertools import pairwise

from app.domain.measurement.anatomy import Landmark
from app.schemas.capture import CaptureSubmission, LandmarkPoint, ViewCapture

# A 175 cm subject photographed in a 1000 px frame, standing between y=50 and
# y=950. Deliberately not filling the frame exactly, so the engine has to use
# the mask bounds rather than the image bounds.
IMAGE_WIDTH_PX = 700
IMAGE_HEIGHT_PX = 1000
SUBJECT_TOP_PX = 50.0
SUBJECT_BOTTOM_PX = 950.0
SUBJECT_HEIGHT_PX = SUBJECT_BOTTOM_PX - SUBJECT_TOP_PX
DEFAULT_HEIGHT_CM = 175.0

PIXELS_PER_CM = SUBJECT_HEIGHT_PX / DEFAULT_HEIGHT_CM

# Where the pose landmarks sit, as fractions of subject height from the crown.
# Chosen to match adult proportions: shoulders around 18% down, hip joints
# around 47% down.
SHOULDER_FRACTION = 0.18
HIP_FRACTION = 0.47
ELBOW_FRACTION = 0.345
WRIST_FRACTION = 0.525

PROFILE_SAMPLES = 201


def _interpolate(anchors: dict[float, float], fraction: float) -> float:
    """Linear interpolation through a sparse {fraction: value} map."""
    points = sorted(anchors.items())
    if fraction <= points[0][0]:
        return points[0][1]
    if fraction >= points[-1][0]:
        return points[-1][1]

    for (left_f, left_v), (right_f, right_v) in pairwise(points):
        if left_f <= fraction <= right_f:
            span = right_f - left_f
            if span == 0:
                return left_v
            weight = (fraction - left_f) / span
            return left_v * (1 - weight) + right_v * weight
    return points[-1][1]


def build_profile(anchors_cm: dict[float, float]) -> list[float]:
    """Render a silhouette width profile, in pixels, from anchor widths in cm."""
    return [
        _interpolate(anchors_cm, index / (PROFILE_SAMPLES - 1)) * PIXELS_PER_CM
        for index in range(PROFILE_SAMPLES)
    ]


def _landmarks(
    shoulder_half_span_cm: float,
    *,
    visibility: float = 0.95,
    shoulder_tilt_fraction: float = 0.0,
) -> list[LandmarkPoint]:
    """Place the landmarks the engine needs, centred in the frame."""
    centre_x = 0.5
    half_span_norm = (shoulder_half_span_cm * PIXELS_PER_CM) / IMAGE_WIDTH_PX

    def y(fraction: float) -> float:
        return (SUBJECT_TOP_PX + fraction * SUBJECT_HEIGHT_PX) / IMAGE_HEIGHT_PX

    hip_half_norm = half_span_norm * 0.62

    placements: dict[Landmark, tuple[float, float]] = {
        Landmark.NOSE: (centre_x, y(0.06)),
        Landmark.LEFT_SHOULDER: (
            centre_x + half_span_norm,
            y(SHOULDER_FRACTION + shoulder_tilt_fraction),
        ),
        Landmark.RIGHT_SHOULDER: (
            centre_x - half_span_norm,
            y(SHOULDER_FRACTION - shoulder_tilt_fraction),
        ),
        Landmark.LEFT_ELBOW: (centre_x + half_span_norm * 1.15, y(ELBOW_FRACTION)),
        Landmark.RIGHT_ELBOW: (centre_x - half_span_norm * 1.15, y(ELBOW_FRACTION)),
        Landmark.LEFT_WRIST: (centre_x + half_span_norm * 1.25, y(WRIST_FRACTION)),
        Landmark.RIGHT_WRIST: (centre_x - half_span_norm * 1.25, y(WRIST_FRACTION)),
        Landmark.LEFT_HIP: (centre_x + hip_half_norm, y(HIP_FRACTION)),
        Landmark.RIGHT_HIP: (centre_x - hip_half_norm, y(HIP_FRACTION)),
        Landmark.LEFT_KNEE: (centre_x + hip_half_norm, y(0.72)),
        Landmark.RIGHT_KNEE: (centre_x - hip_half_norm, y(0.72)),
        Landmark.LEFT_ANKLE: (centre_x + hip_half_norm, y(0.96)),
        Landmark.RIGHT_ANKLE: (centre_x - hip_half_norm, y(0.96)),
    }

    by_index = {int(landmark): position for landmark, position in placements.items()}

    points: list[LandmarkPoint] = []
    for index in range(33):
        position = by_index.get(index)
        if position is None:
            # Unused landmarks still have to exist: the contract requires all 33.
            points.append(LandmarkPoint(index=index, x=0.5, y=0.5, visibility=0.3, presence=0.3))
        else:
            points.append(
                LandmarkPoint(
                    index=index,
                    x=position[0],
                    y=position[1],
                    visibility=visibility,
                    presence=visibility,
                )
            )
    return points


# ---------------------------------------------------------------------------
# A reference subject with dimensions chosen so the expected girths are easy
# to verify by hand.
# ---------------------------------------------------------------------------

# Chosen so the resulting girths land on a recognisable adult male: roughly
# 100 cm chest, 88 cm waist, 97 cm hip. Values that produce familiar numbers
# make a wrong result obvious at a glance.
CHEST_WIDTH_CM = 36.5
WAIST_WIDTH_CM = 32.0
HIP_WIDTH_CM = 35.5

CHEST_DEPTH_CM = 26.5
WAIST_DEPTH_CM = 24.0
HIP_DEPTH_CM = 26.0

CHEST_FRACTION = 0.238
WAIST_FRACTION = 0.377
HIP_FRACTION_LEVEL = 0.493

REFERENCE_FRONT_WIDTHS_CM: dict[float, float] = {
    0.00: 16.0,  # crown
    0.10: 16.0,  # head
    0.14: 13.0,  # neck
    0.18: 42.0,  # shoulders
    CHEST_FRACTION: CHEST_WIDTH_CM,
    WAIST_FRACTION: WAIST_WIDTH_CM,
    HIP_FRACTION_LEVEL: HIP_WIDTH_CM,
    0.60: 23.0,
    1.00: 12.0,  # feet
}

REFERENCE_SIDE_DEPTHS_CM: dict[float, float] = {
    0.00: 20.0,
    0.10: 20.0,
    0.14: 13.0,
    0.18: 25.0,
    CHEST_FRACTION: CHEST_DEPTH_CM,
    WAIST_FRACTION: WAIST_DEPTH_CM,
    HIP_FRACTION_LEVEL: HIP_DEPTH_CM,
    0.60: 21.0,
    1.00: 24.0,
}

SHOULDER_HALF_SPAN_CM = 18.8
"""Half the distance between shoulder landmarks: a 37.6 cm landmark span.

The engine corrects this outward to the acromion and along the back curve,
yielding roughly (37.6 + 5) x 1.08 = 46 cm - the across-the-back measurement
a tailor would take on an average adult male.
"""


def front_view(
    widths_cm: dict[float, float] | None = None,
    *,
    visibility: float = 0.95,
    shoulder_tilt_fraction: float = 0.0,
    subject_top_px: float = SUBJECT_TOP_PX,
    subject_bottom_px: float = SUBJECT_BOTTOM_PX,
) -> ViewCapture:
    return ViewCapture(
        view="front",
        image_width_px=IMAGE_WIDTH_PX,
        image_height_px=IMAGE_HEIGHT_PX,
        subject_top_px=subject_top_px,
        subject_bottom_px=subject_bottom_px,
        widths_px=build_profile(widths_cm or REFERENCE_FRONT_WIDTHS_CM),
        landmarks=_landmarks(
            SHOULDER_HALF_SPAN_CM,
            visibility=visibility,
            shoulder_tilt_fraction=shoulder_tilt_fraction,
        ),
    )


def side_view(depths_cm: dict[float, float] | None = None) -> ViewCapture:
    return ViewCapture(
        view="side",
        image_width_px=IMAGE_WIDTH_PX,
        image_height_px=IMAGE_HEIGHT_PX,
        subject_top_px=SUBJECT_TOP_PX,
        subject_bottom_px=SUBJECT_BOTTOM_PX,
        widths_px=build_profile(depths_cm or REFERENCE_SIDE_DEPTHS_CM),
        landmarks=_landmarks(SHOULDER_HALF_SPAN_CM),
    )


def submission(
    *,
    with_side: bool = True,
    height_cm: float = DEFAULT_HEIGHT_CM,
    front: ViewCapture | None = None,
    side: ViewCapture | None = None,
) -> CaptureSubmission:
    return CaptureSubmission(
        height_cm=height_cm,
        front=front or front_view(),
        side=(side or side_view()) if with_side else None,
    )
