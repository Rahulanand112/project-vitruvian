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

from app.domain.enums import BodyType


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

# ---------------------------------------------------------------------------
# Leg levels.
#
# Expressed as fractions of *standing height from the crown* rather than of
# the shoulder-to-hip span, because that is what the leg profile is indexed
# by and because below the hip there is no second landmark to interpolate
# against - the knee and ankle landmarks exist, but they mark joints rather
# than the widest circumference, exactly as the hip landmark does.
# ---------------------------------------------------------------------------

THIGH_HEIGHT_FRACTION = 0.58
"""Just below the crotch, where a thigh is at its fullest.

Placed a little below the crotch itself: at the crotch the two legs have
barely separated, and a few rows either way change the width sharply.
"""

KNEE_HEIGHT_FRACTION = 0.73
"""The knee joint, where a trouser has to clear the bend when seated."""

ANKLE_HEIGHT_FRACTION = 0.93
"""The narrowest part of the ankle, above the foot."""


ALL_LEVELS: tuple[BodyLevel, ...] = (NECK_LEVEL, CHEST_LEVEL, WAIST_LEVEL, HIP_LEVEL)
"""The male levels, kept under their original name so existing callers and
tests continue to read the same tuple."""


# ---------------------------------------------------------------------------
# Female levels.
#
# Three differences from the male stack, each a stated modelling assumption
# drawn from garment-drafting convention rather than from scan data:
#
#   1. The bust is the fullest trunk level and sits slightly HIGHER than the
#      male chest level, because the fullness is carried forward at the bust
#      point rather than spread over the whole upper chest.
#   2. The natural waist is HIGHER and more defined. A female torso narrows
#      sooner below the bust, which is why women's shirts are shaped at the
#      waist where men's are often cut straight.
#   3. The hip level sits LOWER relative to the shoulder-to-hip span and is
#      the widest trunk level, rather than the chest.
#
# A validation study against real subjects is exactly what would correct
# these; they are placed here, next to the male ones, so there is one file to
# correct rather than several.
# ---------------------------------------------------------------------------

FEMALE_NECK_LEVEL = BodyLevel(
    name="neck",
    torso_fraction=-0.12,
    rationale=(
        "Same placement as the male neck level: above the shoulder line at the "
        "base of the neck. Nothing about the neck's position relative to the "
        "shoulders is body-type specific."
    ),
)

FEMALE_BUST_LEVEL = BodyLevel(
    name="chest",
    torso_fraction=0.17,
    rationale=(
        "The bust point sits a little higher than the male chest level - about a "
        "sixth of the way from the shoulder line to the hip line - because the "
        "fullest part of a female trunk is carried at the bust rather than "
        "spread across the upper chest. This is the level a women's shirt's "
        "chest measurement corresponds to."
    ),
)

FEMALE_WAIST_LEVEL = BodyLevel(
    name="waist",
    torso_fraction=0.62,
    rationale=(
        "The female natural waist sits higher than the male one, around three "
        "fifths of the way down from the shoulder line. The torso narrows "
        "sooner below the bust, which is why women's tops are shaped here."
    ),
)

FEMALE_HIP_LEVEL = BodyLevel(
    name="hip",
    torso_fraction=1.14,
    rationale=(
        "The widest part of the hips sits further below the hip landmarks than "
        "on a male body, because the female pelvis is wider and the fullest "
        "circumference falls lower over the seat."
    ),
)

FEMALE_LEVELS: tuple[BodyLevel, ...] = (
    FEMALE_NECK_LEVEL,
    FEMALE_BUST_LEVEL,
    FEMALE_WAIST_LEVEL,
    FEMALE_HIP_LEVEL,
)

MALE_LEVELS: tuple[BodyLevel, ...] = ALL_LEVELS

LEVELS_BY_BODY_TYPE: dict[BodyType, tuple[BodyLevel, ...]] = {
    BodyType.MALE: MALE_LEVELS,
    BodyType.FEMALE: FEMALE_LEVELS,
}


def levels_for(body_type: BodyType = BodyType.MALE) -> tuple[BodyLevel, ...]:
    """The cross-section levels used for this body type."""
    return LEVELS_BY_BODY_TYPE[body_type]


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


FEMALE_ACROMION_OFFSET_CM = 4.2
"""Acromion offset for a female body.

Smaller than the male offset because the shoulder girdle is narrower and the
deltoid mass that carries the landmark outboard of the joint is less
pronounced. A **modelling assumption**, not a measured value.
"""

FEMALE_BACK_CURVATURE_FACTOR = 1.07
"""Back-curvature factor for a female body.

Marginally lower than the male factor: a narrower back spans less arc for the
same chord. Like its male counterpart this is a stated assumption, and the
shoulder is the fit engine's hard constraint, so it remains the single
highest-value quantity to calibrate against a real tape measurement.
"""

_SHOULDER_CORRECTION: dict[BodyType, tuple[float, float]] = {
    BodyType.MALE: (ACROMION_OFFSET_CM, BACK_CURVATURE_FACTOR),
    BodyType.FEMALE: (FEMALE_ACROMION_OFFSET_CM, FEMALE_BACK_CURVATURE_FACTOR),
}


def tailor_shoulder_width(
    landmark_distance_cm: float, body_type: BodyType = BodyType.MALE
) -> float:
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
    offset, curvature = _SHOULDER_CORRECTION[body_type]
    return (landmark_distance_cm + offset) * curvature

UPPER_ARM_LEVEL_FRACTION = 0.35
"""Where along the shoulder-to-elbow segment the upper arm girth is taken.

Just below the mid-point of the upper arm, approximating the fullest part of
the bicep.
"""
