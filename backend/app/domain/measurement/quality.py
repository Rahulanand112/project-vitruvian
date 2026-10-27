"""Capture quality, and the confidence that follows from it.

Every component here is computed from something the models actually reported
or from geometry that can be checked. Nothing is assumed, and nothing is
invented to make a number look better. Where a component cannot be computed -
most often because no side view was supplied - it is reported as unavailable
rather than defaulted to a flattering value.

The components are deliberately kept separate all the way to the interface, so
a user whose confidence is low can be told *which* part of the capture was the
problem, and fix that rather than retaking everything.
"""

from __future__ import annotations

import math

from pydantic import BaseModel, ConfigDict, Field

from app.domain.measurement.anatomy import Landmark
from app.domain.values import UnitInterval
from app.schemas.capture import CaptureSubmission, ViewCapture

# Landmarks the measurement engine actually depends on. Confidence is judged
# on these rather than on all 33: a poorly tracked ankle does not make a chest
# measurement worse, and averaging it in would understate a good capture.
LOAD_BEARING_LANDMARKS: tuple[Landmark, ...] = (
    Landmark.LEFT_SHOULDER,
    Landmark.RIGHT_SHOULDER,
    Landmark.LEFT_ELBOW,
    Landmark.RIGHT_ELBOW,
    Landmark.LEFT_WRIST,
    Landmark.RIGHT_WRIST,
    Landmark.LEFT_HIP,
    Landmark.RIGHT_HIP,
)

MAX_ACCEPTABLE_TILT_DEG = 8.0
"""Shoulder or hip line tilt beyond which the subject is not standing square.

A tilted shoulder line in a front view means the subject is turned or leaning,
which foreshortens horizontal distances - and horizontal distances are exactly
what the width profile measures.
"""

MIN_FRAME_FILL = 0.45
"""Fraction of the image height the subject should occupy.

Below this, each centimetre is represented by too few pixels for the width
profile to resolve a body level cleanly.
"""

MAX_HEIGHT_DISAGREEMENT = 0.08
"""Tolerated relative difference between the two views' subject heights.

Both photographs show the same person, so after scaling they must agree about
how tall that person is. A large disagreement means the camera distance or
angle changed between shots, which invalidates pairing a width from one view
with a depth from the other.
"""


class QualityComponent(BaseModel):
    """One observable contribution to confidence."""

    model_config = ConfigDict(frozen=True)

    name: str
    score: UnitInterval | None = Field(
        default=None, description="None means the component could not be computed."
    )
    detail: str
    weight: float = Field(
        default=1.0,
        gt=0,
        description="How much this component matters to the trustworthiness of a measurement.",
    )

    @property
    def available(self) -> bool:
        return self.score is not None


class CaptureQuality(BaseModel):
    """The full quality picture for one capture."""

    model_config = ConfigDict(frozen=True)

    components: tuple[QualityComponent, ...]
    overall: UnitInterval
    warnings: tuple[str, ...] = ()

    def component(self, name: str) -> QualityComponent | None:
        return next((c for c in self.components if c.name == name), None)


def _line_tilt_degrees(view: ViewCapture, left: Landmark, right: Landmark) -> float | None:
    """Angle of the line between two landmarks, relative to horizontal."""
    a = view.landmark(left)
    b = view.landmark(right)
    if a is None or b is None:
        return None

    dx = (b.x - a.x) * view.image_width_px
    dy = (b.y - a.y) * view.image_height_px
    if dx == 0.0 and dy == 0.0:
        return None

    # Both magnitudes, so the result is the acute angle to horizontal in
    # [0, 90]. Using the signed dx would return 180 degrees whenever the two
    # landmarks arrive in right-to-left order - which is the normal case for a
    # front-facing subject, and would flag every good capture as tilted.
    return math.degrees(math.atan2(abs(dy), abs(dx)))


def _landmark_visibility(view: ViewCapture) -> QualityComponent:
    scores = [
        point.visibility
        for landmark in LOAD_BEARING_LANDMARKS
        if (point := view.landmark(landmark)) is not None
    ]
    if not scores:
        return QualityComponent(
            name="landmark_visibility",
            score=None,
            detail="No load-bearing landmarks were reported.",
        )

    mean = sum(scores) / len(scores)
    return QualityComponent(
        name="landmark_visibility",
        score=mean,
        detail=(
            f"The pose model reported {mean:.0%} mean visibility across the "
            f"{len(scores)} landmarks used for measurement."
        ),
        # Weighted highest: if the landmarks are unreliable, every level the
        # engine locates is unreliable, and nothing downstream can recover.
        weight=3.0,
    )


def _pose_squareness(view: ViewCapture) -> QualityComponent:
    """How square to the camera the subject is standing.

    Only meaningful for the front view. In a side view the two shoulders
    project onto nearly the same point, so their tilt says nothing.
    """
    if view.view != "front":
        return QualityComponent(
            name="pose_squareness",
            score=None,
            detail="Not assessed for a side view: the shoulders overlap in profile.",
        )

    shoulder_tilt = _line_tilt_degrees(view, Landmark.LEFT_SHOULDER, Landmark.RIGHT_SHOULDER)
    hip_tilt = _line_tilt_degrees(view, Landmark.LEFT_HIP, Landmark.RIGHT_HIP)

    tilts = [t for t in (shoulder_tilt, hip_tilt) if t is not None]
    if not tilts:
        return QualityComponent(
            name="pose_squareness",
            score=None,
            detail="Shoulder and hip landmarks were not available.",
        )

    worst = max(tilts)
    score = max(0.0, 1.0 - worst / (MAX_ACCEPTABLE_TILT_DEG * 2))
    return QualityComponent(
        name="pose_squareness",
        score=min(1.0, score),
        detail=(
            f"Shoulder and hip lines are tilted by up to {worst:.1f} degrees from "
            f"horizontal ({MAX_ACCEPTABLE_TILT_DEG:.0f} degrees or less is good)."
        ),
        weight=2.0,
    )


def _framing(view: ViewCapture) -> QualityComponent:
    fill = view.subject_pixel_height / view.image_height_px
    score = min(1.0, fill / MIN_FRAME_FILL)

    return QualityComponent(
        name="framing",
        score=score,
        detail=(
            f"The subject occupies {fill:.0%} of the frame height "
            f"({view.subject_pixel_height:.0f} px), giving "
            f"{view.subject_pixel_height / 100:.1f} px per centimetre at 100 cm."
        ),
        weight=2.0,
    )


def _view_consistency(submission: CaptureSubmission) -> QualityComponent:
    """Do the two views agree about how tall the subject is?"""
    if submission.side is None:
        return QualityComponent(
            name="view_consistency",
            score=None,
            detail="No side view was supplied, so the two views cannot be cross-checked.",
        )

    front_fill = submission.front.subject_pixel_height / submission.front.image_height_px
    side_fill = submission.side.subject_pixel_height / submission.side.image_height_px

    mean = (front_fill + side_fill) / 2.0
    if mean <= 0:
        return QualityComponent(
            name="view_consistency",
            score=None,
            detail="Subject height could not be established in one of the views.",
        )

    disagreement = abs(front_fill - side_fill) / mean
    score = max(0.0, 1.0 - disagreement / (MAX_HEIGHT_DISAGREEMENT * 2))

    return QualityComponent(
        name="view_consistency",
        score=min(1.0, score),
        detail=(
            f"The two views disagree about the subject's framed height by "
            f"{disagreement:.1%} ({MAX_HEIGHT_DISAGREEMENT:.0%} or less is good). "
            f"A large difference means the camera moved between shots."
        ),
    )


def _depth_availability(submission: CaptureSubmission) -> QualityComponent:
    if submission.side is None:
        return QualityComponent(
            name="depth_source",
            score=0.35,
            detail=(
                "No side view: circumferences are estimated from population "
                "depth-to-width proportions rather than measured from a silhouette. "
                "Adding a side photograph is the single biggest improvement available."
            ),
        )
    return QualityComponent(
        name="depth_source",
        score=1.0,
        detail="Body depths were measured from a side-view silhouette.",
        weight=2.0,
    )


def assess_capture(submission: CaptureSubmission) -> CaptureQuality:
    """Compute every quality component and combine them."""
    components: list[QualityComponent] = [
        _landmark_visibility(submission.front),
        _pose_squareness(submission.front),
        _framing(submission.front),
        _view_consistency(submission),
        _depth_availability(submission),
    ]

    if submission.side is not None:
        components.append(
            _landmark_visibility(submission.side).model_copy(
                update={"name": "landmark_visibility_side", "weight": 1.0}
            )
        )
        components.append(
            _framing(submission.side).model_copy(
                update={"name": "framing_side", "weight": 1.0}
            )
        )

    return CaptureQuality(
        components=tuple(components),
        overall=combine(components),
        warnings=tuple(_warnings(components)),
    )


def combine(components: list[QualityComponent]) -> float:
    """Combine components into one confidence figure.

    A **weighted geometric mean**, not an arithmetic one. The distinction
    matters: with an arithmetic mean, six good components outvote one bad one,
    so a capture whose landmarks were barely detected still reports high
    confidence. But a measurement is only as trustworthy as its weakest
    load-bearing input, and a geometric mean has exactly that property - as any
    factor approaches zero, so does the result.

    Components that could not be computed are excluded rather than counted as
    either good or bad.
    """
    scored = [c for c in components if c.score is not None]
    if not scored:
        return 0.0

    # A component that failed outright makes the whole capture untrustworthy;
    # log(0) is undefined, so this case is handled before taking logarithms.
    if any(c.score == 0.0 for c in scored):
        return 0.0

    total_weight = sum(c.weight for c in scored)
    log_sum = sum(c.weight * math.log(c.score) for c in scored if c.score is not None)
    return math.exp(log_sum / total_weight)


ADVICE: dict[str, str] = {
    "pose_squareness": "Stand square to the camera with your shoulders level.",
    "framing": (
        "Move further back, or turn the phone upright, so your whole body "
        "fills more of the frame."
    ),
    "landmark_visibility": (
        "Make sure your whole body is visible and well lit, with your arms "
        "held slightly away from your sides."
    ),
    "view_consistency": (
        "Take both photographs from the same distance, with the camera at "
        "the same height."
    ),
    "depth_source": (
        "Add a side-view photograph so your body depth is measured rather "
        "than assumed."
    ),
}
"""What to do about each component, phrased as an action.

Shared by the warnings and the gate, so a capture is never refused for one
reason and advised about another.
"""


WHAT_FAILED: dict[str, str] = {
    "pose_squareness": "you are turned too far from the camera",
    "framing": "you fill too little of the frame",
    "landmark_visibility": "your body could not be made out clearly enough",
    "view_consistency": "the two photographs disagree about how tall you are",
}


def _warnings(components: list[QualityComponent]) -> list[str]:
    """Actionable messages for components that scored poorly.

    Phrased as what to do differently, not as what went wrong: the user can
    retake a photograph, but cannot do anything with the word "low".
    """
    messages: list[str] = []
    for component in components:
        if component.score is None or component.score >= 0.7:
            continue
        base_name = component.name.removesuffix("_side")
        if base_name in ADVICE:
            messages.append(ADVICE[base_name])

    # Preserve order while removing duplicates from the two views.
    return list(dict.fromkeys(messages))


# ---------------------------------------------------------------------------
# Gating
# ---------------------------------------------------------------------------

MIN_LANDMARK_VISIBILITY = 0.40
"""Below this the pose model is not confident it can see the body.

Every body level is placed from the shoulder and hip landmarks. If the model
reports it can barely see them, the levels are guesswork, and a girth measured
at a guessed level is not a measurement of anything. This is the component
that most deserves a hard floor rather than a vote in an average.
"""

MIN_FRAMING = 0.35
"""Below this there are too few pixels per centimetre to resolve a level.

At this score the subject occupies under a sixth of the frame. Sub-pixel edges
and band medians both reduce noise in a width; neither invents resolution that
was never captured.
"""

MIN_OVERALL = 0.35
"""Catch-all floor, for captures that fail in no single way but fail overall."""

PROVISIONAL_BELOW = 0.60
"""Above the gate but not good enough to present without saying so."""


class QualityGate(BaseModel):
    """Whether a capture may be measured at all, and how loudly to hedge."""

    model_config = ConfigDict(frozen=True)

    usable: bool
    provisional: bool
    reasons: tuple[str, ...]
    """Why, phrased as what to do about it. Empty when the capture is good."""


def gate(quality: CaptureQuality) -> QualityGate:
    """Decide whether this capture can be turned into measurements.

    Two tiers, for the same reason the measurement bounds have two: refusing
    everything imperfect would make the feature unusable, and accepting
    everything would mean handing someone a chest girth derived from a body
    the model could not see.

    The hard floors are **per component**, not on the weighted average. A
    capture can score a respectable overall while the one input every level
    depends on has failed, because five good components outvote one bad one -
    and that is exactly the capture that must not produce a number. The
    geometric mean already punishes a weak component; this refuses the ones
    that are not weak but absent.
    """
    failures: list[str] = []

    visibility = quality.component("landmark_visibility")
    if (
        visibility is not None
        and visibility.score is not None
        and visibility.score < MIN_LANDMARK_VISIBILITY
    ):
        failures.append(
            f"The pose model could only see the measurement landmarks with "
            f"{visibility.score:.0%} confidence. Make sure your whole body is in "
            f"frame, well lit, and not obscured by loose clothing."
        )

    framing = quality.component("framing")
    if framing is not None and framing.score is not None and framing.score < MIN_FRAMING:
        failures.append(
            "You occupy too little of the frame to measure. Move the camera back "
            "and turn the phone upright so your whole body fills most of the height."
        )

    if not failures:
        # A component at exactly zero takes the geometric mean to zero, which
        # is the design: a measurement is only as good as its weakest
        # load-bearing input. Name the one that failed - "too much is
        # uncertain" tells the user nothing they can act on.
        for component in quality.components:
            if component.score != 0.0:
                continue
            base = component.name.removesuffix("_side")
            failures.append(
                f"This capture cannot be measured because "
                f"{WHAT_FAILED.get(base, 'one of the quality checks failed')}. "
                f"{ADVICE.get(base, '')}".strip()
            )

    if not failures and quality.overall < MIN_OVERALL:
        failures.append(
            "Too much about this capture is uncertain to measure from it. "
            + " ".join(quality.warnings)
        )

    if failures:
        return QualityGate(usable=False, provisional=False, reasons=tuple(failures))

    if quality.overall < PROVISIONAL_BELOW:
        return QualityGate(
            usable=True,
            provisional=True,
            reasons=tuple(quality.warnings)
            or ("The capture is usable but weak; treat these as rough figures.",),
        )

    return QualityGate(usable=True, provisional=False, reasons=())
