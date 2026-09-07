"""Scoring a single dimension, and turning that score into a verdict.

The curve is a **plateau with linear shoulders**:

      100 |      ________________
          |     /                \\
          |    /                  \\
        0 |___/                    \\____
            ^  ^                  ^  ^
               ideal_min   ideal_max

Full marks anywhere inside the ideal band; outside it, points come off in
proportion to how far outside, at a rate that differs by direction.

A piecewise-linear curve is used rather than a smooth one on purpose. Every
number in the result has to be explainable to a person in one sentence -
"you are 3 cm below the ideal band and each centimetre costs 9 points" is such
a sentence; the output of a Gaussian is not.
"""

from __future__ import annotations

from app.domain.enums import FitClassification, FitVerdict
from app.domain.fit.config import EaseBand

CLASSIFICATION_DROP = 25.0
"""Score loss that separates "tight" from "too tight" (and loose from too loose).

Deriving the classification boundary from the penalty rate rather than adding
separate thresholds means the label and the number can never disagree: a
dimension is labelled TOO_TIGHT exactly when it has lost more than this many
points to tightness.
"""


def dimension_score(effective_ease_cm: float, band: EaseBand) -> float:
    """Score one dimension in [0, 100] from its effective ease."""
    shortfall = max(0.0, band.ideal_min_cm - effective_ease_cm)
    excess = max(0.0, effective_ease_cm - band.ideal_max_cm)

    penalty = shortfall * band.penalty_per_cm_tight + excess * band.penalty_per_cm_loose
    return max(0.0, min(100.0, 100.0 - penalty))


def classify(effective_ease_cm: float, band: EaseBand) -> FitClassification:
    """Label one dimension, using boundaries derived from the scoring curve."""
    if effective_ease_cm < band.ideal_min_cm:
        shortfall = band.ideal_min_cm - effective_ease_cm
        if shortfall * band.penalty_per_cm_tight > CLASSIFICATION_DROP:
            return FitClassification.TOO_TIGHT
        return FitClassification.TIGHT

    if effective_ease_cm > band.ideal_max_cm:
        excess = effective_ease_cm - band.ideal_max_cm
        if excess * band.penalty_per_cm_loose > CLASSIFICATION_DROP:
            return FitClassification.TOO_LOOSE
        return FitClassification.LOOSE

    return FitClassification.GOOD


# Aggregate score to overall verdict. These boundaries are presentation
# choices; they are stated here so the interface and the engine agree.
_VERDICT_THRESHOLDS: tuple[tuple[float, FitVerdict], ...] = (
    (85.0, FitVerdict.EXCELLENT),
    (70.0, FitVerdict.GOOD),
    (55.0, FitVerdict.ACCEPTABLE),
    (35.0, FitVerdict.POOR),
)


def verdict_for(score: float) -> FitVerdict:
    """Map an aggregate score in [0, 100] to a qualitative verdict."""
    for threshold, verdict in _VERDICT_THRESHOLDS:
        if score >= threshold:
            return verdict
    return FitVerdict.UNSUITABLE


# Ordered best to worst, so a cap can be applied by index.
_VERDICT_ORDER: tuple[FitVerdict, ...] = (
    FitVerdict.EXCELLENT,
    FitVerdict.GOOD,
    FitVerdict.ACCEPTABLE,
    FitVerdict.POOR,
    FitVerdict.UNSUITABLE,
)

_CLASSIFICATION_CEILING: dict[FitClassification, FitVerdict] = {
    FitClassification.TOO_TIGHT: FitVerdict.ACCEPTABLE,
    FitClassification.TOO_LOOSE: FitVerdict.ACCEPTABLE,
    FitClassification.TIGHT: FitVerdict.GOOD,
    FitClassification.LOOSE: FitVerdict.GOOD,
    FitClassification.GOOD: FitVerdict.EXCELLENT,
}


def cap_verdict(verdict: FitVerdict, classifications: list[FitClassification]) -> FitVerdict:
    """Hold the overall verdict down to what the worst dimension allows.

    A weighted average can hide a single bad dimension: a shirt whose chest is
    genuinely tight still averages well if six other dimensions are perfect,
    and calling that "excellent" is not something a wearer would agree with.
    The numeric score stays as computed - only the word is capped, so the
    qualitative claim never outruns the worst part of the fit.
    """
    if not classifications:
        return verdict

    ceiling = max(
        (_CLASSIFICATION_CEILING[c] for c in classifications),
        key=_VERDICT_ORDER.index,
    )
    return max((verdict, ceiling), key=_VERDICT_ORDER.index)
