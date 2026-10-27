"""Why the neck is not measured from a silhouette, measured rather than asserted.

The engine has always carried a comment saying a horizontal scan cannot
isolate the neck. The precision pass is the right moment to check whether that
is still true, because sub-pixel edges and band medians both make the width
profile considerably more precise - and a reader is entitled to ask whether
the exclusion is now just a habit.

It is not, and this file is the evidence. The two improvements reduce *noise*
in a width. The neck's problem is not noise but **gradient**: it sits on the
steepest part of the entire silhouette, where the body goes from a neck to a
pair of shoulders over a few centimetres. On that slope a small error in
placing the level becomes a large error in the width, and no amount of
precision about where an edge is helps with being at the wrong height.

These tests measure that slope and show what it costs.
"""

from __future__ import annotations

from app.domain.measurement.anatomy import (
    CHEST_LEVEL,
    HIP_LEVEL,
    NECK_LEVEL,
    WAIST_LEVEL,
)
from app.domain.measurement.engine import measured_levels
from app.domain.measurement.geometry import girth_from_width_and_depth

from tests.domain import capture_fixtures as cf

# A silhouette through the neck and shoulders, in centimetres of width at
# fractions of subject height from the crown. The steep part between the neck
# and the shoulder line is the trapezius, and it is the whole problem.
NECK_AND_SHOULDER_PROFILE: dict[float, float] = {
    0.00: 1.0,  # crown
    0.06: 15.5,  # widest part of the head
    0.12: 13.0,  # jaw
    0.145: 12.4,  # the neck itself - about a 39 cm girth
    0.18: 46.0,  # shoulder line, across the acromions
    0.24: 36.0,  # chest, torso only (arms held away)
    0.38: 32.0,  # waist
    0.50: 35.0,  # hip
    1.00: 10.0,  # feet
}

SHOULDER_FRACTION = cf.SHOULDER_FRACTION
HIP_FRACTION = cf.HIP_FRACTION


def _subject_fraction(torso_fraction: float) -> float:
    """A level's torso fraction as a fraction of subject height from the crown."""
    return SHOULDER_FRACTION + torso_fraction * (HIP_FRACTION - SHOULDER_FRACTION)


_VIEW = cf.front_view(NECK_AND_SHOULDER_PROFILE)


def _width_cm_at(subject_fraction: float) -> float:
    return _VIEW.width_at(subject_fraction) / cf.PIXELS_PER_CM


def _gradient_cm_per_percent(subject_fraction: float) -> float:
    """How much the silhouette width changes per 1% of body height here."""
    delta = 0.005
    low = _width_cm_at(subject_fraction - delta)
    high = _width_cm_at(subject_fraction + delta)
    return abs(high - low) / (2 * delta * 100)


# ---------------------------------------------------------------------------
# The measurement
# ---------------------------------------------------------------------------


def test_the_neck_sits_on_the_steepest_gradient_in_the_silhouette() -> None:
    """This is the reason, quantified.

    Measured on the profile above: about 4.9 cm of width per 1% of body height
    at the neck, against 1.3 at the chest and under 0.3 at the waist and hip.
    Around the trunk the body's width changes slowly, so an error in placing
    a level costs little. At the neck the silhouette is climbing towards the
    shoulders several times faster than anywhere else.
    """
    neck = _gradient_cm_per_percent(_subject_fraction(NECK_LEVEL.torso_fraction))
    others = {
        level.name: _gradient_cm_per_percent(_subject_fraction(level.torso_fraction))
        for level in (CHEST_LEVEL, WAIST_LEVEL, HIP_LEVEL)
    }

    worst_other = max(others.values())
    assert neck > worst_other * 3, (
        f"neck gradient {neck:.2f} cm per 1% of height against a worst "
        f"trunk level of {worst_other:.2f} ({others})"
    )
    assert neck > min(others.values()) * 15


def test_the_error_at_the_neck_can_only_add() -> None:
    """The finding that makes the neck different in kind, not just degree.

    Above the neck level the silhouette is nearly flat - it is still neck.
    Below it, the trapezius climbs towards the shoulders. The level therefore
    sits at the *foot of a cliff*, and the two directions are not symmetric:
    placing it slightly high changes the width hardly at all, while placing it
    slightly low adds shoulder.

    That asymmetry is why more photographs do not help. A symmetric error
    averages out over repeated captures; a one-sided one accumulates into a
    bias, and every capture is biased the same way.
    """
    at = _subject_fraction(NECK_LEVEL.torso_fraction)
    here = _width_cm_at(at)
    above = _width_cm_at(at - 0.005)
    below = _width_cm_at(at + 0.005)

    assert abs(above - here) < 0.5, "the silhouette above the neck level is flat"
    assert below - here > 4.0, "the silhouette below the neck level is a cliff"


def test_half_a_percent_of_height_costs_the_neck_a_whole_size_run() -> None:
    """What that cliff means in centimetres of collar.

    Half a percent of a 175 cm body is under a centimetre - comfortably
    inside the error of placing an anatomical level from pose landmarks. At
    the chest it is worth a fraction of a size. At the neck it is worth more
    than the entire range of collar sizes a shirt is made in.
    """

    def girth_change(torso_fraction: float, shift: float) -> float:
        at = _subject_fraction(torso_fraction)
        here = _width_cm_at(at)
        there = _width_cm_at(at + shift)
        # Circular at both levels; the comparison is about the change, so the
        # shape assumption is held constant rather than tuned per level.
        return abs(
            girth_from_width_and_depth(there, there)
            - girth_from_width_and_depth(here, here)
        )

    neck_error = girth_change(NECK_LEVEL.torso_fraction, 0.005)
    chest_error = girth_change(CHEST_LEVEL.torso_fraction, 0.005)

    assert neck_error > 10.0, f"expected a large neck error, got {neck_error:.1f} cm"
    assert chest_error < 3.0, f"expected a small chest error, got {chest_error:.1f} cm"


def test_precision_does_not_help_a_bias() -> None:
    """Sub-pixel edges reduce noise. This error is not noise.

    Measuring the same wrong height more precisely returns the same wrong
    answer. Stated as a test because the tempting conclusion from a precision
    pass is that everything previously excluded for accuracy can now be
    included - and for the neck, nothing about the precision pass touches the
    reason it was excluded.
    """
    at = _subject_fraction(NECK_LEVEL.torso_fraction)

    coarse = round(_width_cm_at(at), 1)
    fine = round(_width_cm_at(at), 4)
    assert abs(coarse - fine) < 0.1

    # The quantity that actually decides the answer is where the level sits,
    # and that is not something a finer edge estimate has any effect on.
    displaced = _width_cm_at(at + 0.005)
    assert displaced - fine > 4.0


# ---------------------------------------------------------------------------
# And so
# ---------------------------------------------------------------------------


def test_the_engine_does_not_report_a_neck_girth() -> None:
    """The conclusion, pinned where a future change would trip over it."""
    result = cf.submission()
    from app.domain.enums import BodySite
    from app.domain.measurement.engine import estimate_measurements

    estimated = {e.site for e in estimate_measurements(result).estimates}
    assert BodySite.NECK_GIRTH not in estimated
    assert "neck" not in {level.name for level in measured_levels()}
