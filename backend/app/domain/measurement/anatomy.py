"""Anatomical landmarks and the body levels derived from them.

MediaPipe Pose returns 33 landmarks. This module names the ones the
measurement engine uses and defines where, along the body, each cross-section
is taken.

The vertical positions are expressed as fractions of the shoulder-to-hip
distance rather than as absolute heights, so they transfer between people of
different proportions. They are **modelling assumptions**, chosen from
garment-drafting convention, and are stated here rather than buried in the
engine because they are the constants a future validation study would tune.
"""

from __future__ import annotations

from enum import IntEnum

from pydantic import BaseModel, ConfigDict


class Landmark(IntEnum):
    """MediaPipe Pose landmark indices, named.

    Left and right are the *subject's* left and right, so in a front-facing
    photograph the left shoulder appears on the right of the image. The engine
    only ever uses distances between pairs, so the handedness does not matter
    to the arithmetic - but it matters to anyone reading the code.
    """

    NOSE = 0
    LEFT_EAR = 7
    RIGHT_EAR = 8
    LEFT_SHOULDER = 11
    RIGHT_SHOULDER = 12
    LEFT_ELBOW = 13
    RIGHT_ELBOW = 14
    LEFT_WRIST = 15
    RIGHT_WRIST = 16
    LEFT_HIP = 23
    RIGHT_HIP = 24
    LEFT_KNEE = 25
    RIGHT_KNEE = 26
    LEFT_ANKLE = 27
    RIGHT_ANKLE = 28
    LEFT_HEEL = 29
    RIGHT_HEEL = 30


class BodyLevel(BaseModel):
    """A horizontal plane through the body where a cross-section is taken."""

    model_config = ConfigDict(frozen=True)

    name: str
    torso_fraction: float
    """Position between the shoulder line (0.0) and the hip line (1.0).

    Values outside [0, 1] are allowed: the neck sits above the shoulders.
    """

    rationale: str


# ---------------------------------------------------------------------------
# Where each cross-section is taken.
#
# The shoulder line is the midpoint of the two shoulder landmarks; the hip
# line is the midpoint of the two hip landmarks. Everything else is placed
# between or beyond them.
# ---------------------------------------------------------------------------

NECK_LEVEL = BodyLevel(
    name="neck",
    torso_fraction=-0.12,
    rationale=(
        "Above the shoulder line, at the base of the neck where a collar sits. "
        "Placed by proportion because MediaPipe has no neck landmark."
    ),
)

CHEST_LEVEL = BodyLevel(
    name="chest",
    torso_fraction=0.20,
    rationale=(
        "The fullest part of the chest sits roughly a fifth of the way from the "
        "shoulder line to the hip line. This is the level a shirt's chest "
        "measurement corresponds to."
    ),
)

WAIST_LEVEL = BodyLevel(
    name="waist",
    torso_fraction=0.68,
    rationale=(
        "The natural waist - the narrowest point of the torso - sits around "
        "two thirds of the way down from the shoulder line, above the hip bones."
    ),
)

HIP_LEVEL = BodyLevel(
    name="hip",
    torso_fraction=1.08,
    rationale=(
        "The widest part of the hips sits slightly BELOW the hip landmarks, "
        "which mark the joint rather than the widest circumference."
    ),
)

ALL_LEVELS: tuple[BodyLevel, ...] = (NECK_LEVEL, CHEST_LEVEL, WAIST_LEVEL, HIP_LEVEL)


# ---------------------------------------------------------------------------
# Conversions between what a model reports and what a tape measure would read.
# ---------------------------------------------------------------------------

ACROMION_OFFSET_CM = 5.0
"""Distance the two shoulder landmarks sit inside the acromion, combined.

MediaPipe places its shoulder landmarks at the glenohumeral joint - the ball
of the shoulder - which is roughly 2-3 cm inboard of the acromion on each
side. Biacromial breadth is therefore wider than the landmark separation by
about this much in total.
"""

BACK_CURVATURE_FACTOR = 1.08
"""Converts biacromial breadth into the across-the-back measurement.

A tape following the curve of the back travels further than a straight line
through the body. The two differ by roughly 6-10% depending on build.
"""


def tailor_shoulder_width(landmark_distance_cm: float) -> float:
    """Convert the landmark separation into the measurement a tailor takes.

    Two corrections, applied in order, because they are two distinct physical
    effects and collapsing them into one multiplier would scale the joint
    offset with body size, which is wrong:

    1. The landmarks sit inboard of the acromion (an additive offset).
    2. The tape follows the curve of the back (a multiplicative factor).

    Both constants are **modelling assumptions, not measured values**. Because
    the shoulder is the fit engine's hard constraint, an error here propagates
    into every recommendation - which makes this the single highest-value
    quantity to calibrate against a real tape measurement, and the reason the
    measurement protocol asks for one.
    """
    if landmark_distance_cm <= 0:
        raise ValueError("shoulder landmark distance must be positive")
    return (landmark_distance_cm + ACROMION_OFFSET_CM) * BACK_CURVATURE_FACTOR

UPPER_ARM_LEVEL_FRACTION = 0.35
"""Where along the shoulder-to-elbow segment the upper arm girth is taken.

Just below the mid-point of the upper arm, approximating the fullest part of
the bicep.
"""
