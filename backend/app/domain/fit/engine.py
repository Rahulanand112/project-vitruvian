"""The fit engine.

Compares one garment size against one body profile and returns a fully
traceable result. Pure functions over plain data: no database, no HTTP, no
image handling, so the whole engine is testable from a dictionary of numbers.

The pipeline for each dimension is:

    garment flat measurement
      -> converted to a comparable quantity (widths doubled to girths)
      -> raw ease = garment - body
      -> stretch relief applied, for circumferences only, and only as
         far as the bottom of the ideal band
      -> effective ease scored against the ease band for this
         garment class and fit intent
      -> classified

and then across dimensions:

    weighted mean of dimension scores
      -> critical-dimension veto
      -> verdict, capped by the worst single dimension
"""

from __future__ import annotations

from collections.abc import Callable

from app.domain.body import BodyProfile
from app.domain.enums import (
    ComparisonType,
    FitIntent,
    GarmentDimension,
    LegStyle,
    SleeveStyle,
)
from app.domain.fit.config import (
    CRITICAL_VETO_CEILING,
    CRITICAL_VETO_SCORE,
    PAIRINGS,
    band_for,
)
from app.domain.fit.material import (
    applied_stretch_cm,
    describe_allowance,
    stretch_capability_cm,
)
from app.domain.fit.scoring import cap_verdict, classify, dimension_score, verdict_for
from app.domain.fit.trace import (
    ClearanceSummary,
    ConfidenceBreakdown,
    FitDimensionResult,
    SizeFitResult,
    SkippedDimension,
)
from app.domain.garment import Garment, GarmentSize


class InsufficientFitDataError(ValueError):
    """Not enough overlapping measurements to compare a garment with a body.

    Subclasses ``ValueError`` so the API layer maps it to HTTP 422: the
    request is answerable in principle, but not with the data supplied.
    """


# Weights for combining confidence components. Body measurement quality
# dominates because it is the only estimated input; garment data is usually
# transcribed or measured; coverage matters but is already visible separately.
_CONFIDENCE_WEIGHTS = {"body": 0.5, "garment": 0.3, "coverage": 0.2}


def _is_applicable(dimension: GarmentDimension, garment: Garment) -> tuple[bool, str]:
    """Whether a dimension is meaningful for this garment at all.

    Two suppressions, and they are the same idea applied to each end of the
    body: a garment that does not reach a landmark cannot be compared against
    the body measurement taken there. A short sleeve is ~22 cm against an arm
    of ~60, and a pair of shorts is ~30 cm against an inseam of ~78 - scoring
    either would report a catastrophic misfit on a perfectly ordinary garment.
    """
    if dimension is GarmentDimension.SLEEVE_LENGTH and garment.sleeve_style is not SleeveStyle.LONG:
        return False, f"not compared for {garment.sleeve_style.value}-sleeve garments"

    if dimension is GarmentDimension.INSEAM_LENGTH and garment.leg_style is not LegStyle.LONG:
        return False, f"not compared for {garment.leg_style.value} garments"

    if dimension is GarmentDimension.KNEE_WIDTH and garment.leg_style is LegStyle.SHORT:
        return False, "not compared for shorts, which end above the knee"

    return True, ""


def analyse_size(
    profile: BodyProfile,
    garment: Garment,
    size: GarmentSize,
    clearance: ClearanceSummary | None = None,
) -> SizeFitResult:
    """Analyse how one size of one garment fits one body.

    ``clearance``, when supplied, is carried into the result as spatial detail.
    It deliberately does not affect the score: it is derived from the same
    girths the ease figures come from, so scoring it would count the same
    measurement twice.
    """
    intent: FitIntent = profile.fit_intent

    results: list[FitDimensionResult] = []
    skipped: list[SkippedDimension] = []
    expected_dimensions = 0

    for dimension, pairing in PAIRINGS.items():
        # Applicability is checked first so that a dimension suppressed by the
        # garment's construction is always reported with its reason, even when
        # the garment class would not have scored it anyway.
        applicable, why_not = _is_applicable(dimension, garment)
        if not applicable:
            skipped.append(SkippedDimension(dimension=dimension, reason=why_not))
            continue

        band = band_for(garment.garment_class, dimension, intent, profile.body_type)
        if band is None:
            continue  # not a scored dimension for this garment class

        # From here the dimension counts towards coverage: it is one the
        # system would score if the data were present.
        expected_dimensions += 1

        garment_measurement = size.get(dimension)
        if garment_measurement is None:
            skipped.append(
                SkippedDimension(
                    dimension=dimension,
                    reason="no measurement recorded for this garment size",
                )
            )
            continue

        body_measurement = profile.get(pairing.body_site)
        if body_measurement is None:
            skipped.append(
                SkippedDimension(
                    dimension=dimension,
                    reason=f"body profile has no {pairing.body_site.value.replace('_', ' ')}",
                )
            )
            continue

        # Flat garment widths describe half a circumference.
        garment_equivalent = (
            garment_measurement.value_cm * 2.0
            if pairing.comparison is ComparisonType.CIRCUMFERENCE
            else garment_measurement.value_cm
        )

        raw_ease = garment_equivalent - body_measurement.value_cm

        capability = stretch_capability_cm(
            body_measurement.value_cm, garment.fabric, pairing.comparison
        )
        allowance = applied_stretch_cm(raw_ease, band.ideal_min_cm, capability)
        effective_ease = raw_ease + allowance

        results.append(
            FitDimensionResult(
                dimension=dimension,
                label=pairing.label,
                comparison=pairing.comparison,
                body_site=pairing.body_site,
                body_value_cm=body_measurement.value_cm,
                body_source=body_measurement.source,
                body_confidence=body_measurement.confidence,
                garment_value_cm=garment_measurement.value_cm,
                garment_equivalent_cm=garment_equivalent,
                garment_provenance=garment_measurement.provenance,
                raw_ease_cm=raw_ease,
                stretch_capability_cm=capability,
                stretch_allowance_cm=allowance,
                effective_ease_cm=effective_ease,
                ideal_min_cm=band.ideal_min_cm,
                ideal_max_cm=band.ideal_max_cm,
                score=dimension_score(effective_ease, band),
                weight=band.weight,
                classification=classify(effective_ease, band),
                is_critical=band.is_critical,
                rationale=band.rationale,
                material_note=describe_allowance(
                    garment.fabric, capability, allowance, pairing.comparison
                ),
            )
        )

    if not results:
        raise InsufficientFitDataError(
            f"No dimension of {garment.brand} {garment.name} size {size.size_label} "
            f"could be compared against this body profile. "
            f"Skipped: {', '.join(s.dimension.value for s in skipped) or 'none'}."
        )

    weighted_score = _weighted_mean(
        values=[r.score for r in results], weights=[r.weight for r in results]
    )

    veto_dimension = _find_veto(results)
    if veto_dimension is not None:
        final_score = min(weighted_score, CRITICAL_VETO_CEILING)
        veto_reason = (
            f"{veto_dimension.label} is {veto_dimension.classification.value.replace('_', ' ')} "
            f"({veto_dimension.effective_ease_cm:+.1f} cm ease against a target of "
            f"{veto_dimension.ideal_min_cm:.1f} to {veto_dimension.ideal_max_cm:.1f} cm). "
            f"No other dimension can compensate for this."
        )
    else:
        final_score = weighted_score
        veto_reason = None

    confidence = _confidence(results, expected_dimensions)

    return SizeFitResult(
        brand=garment.brand,
        product=garment.name,
        size_label=size.size_label,
        fit_intent=intent,
        dimensions=tuple(results),
        skipped=tuple(skipped),
        weighted_score=weighted_score,
        final_score=final_score,
        verdict=cap_verdict(verdict_for(final_score), [r.classification for r in results]),
        veto_applied=veto_dimension is not None,
        veto_reason=veto_reason,
        confidence=confidence,
        clearance=clearance,
    )


ClearanceLookup = Callable[[GarmentSize], ClearanceSummary | None]


def analyse_garment(
    profile: BodyProfile,
    garment: Garment,
    clearance_for: ClearanceLookup | None = None,
) -> tuple[SizeFitResult, ...]:
    """Analyse every size of a garment, best fit first.

    Sizes that cannot be compared at all are omitted rather than reported as
    a bad fit - "we cannot tell" and "it does not fit" are different answers.

    ``clearance_for`` is injected rather than computed here: building a surface
    needs a body model, and the engine is deliberately free of that dependency
    so it stays testable from plain numbers. Callers that have the geometry
    supply it; callers that do not still get a complete fit result.
    """
    analysed: list[SizeFitResult] = []
    for size in garment.sizes:
        try:
            clearance = clearance_for(size) if clearance_for is not None else None
            analysed.append(analyse_size(profile, garment, size, clearance=clearance))
        except InsufficientFitDataError:
            continue

    if not analysed:
        raise InsufficientFitDataError(
            f"None of the {len(garment.sizes)} sizes of {garment.brand} {garment.name} "
            f"could be compared against this body profile."
        )

    # Score first, then how centred the size sits in its bands. The second
    # term only ever separates sizes the first cannot - which happens often,
    # because the scoring curve is a plateau and neighbouring sizes routinely
    # both score 100. Sorting on score alone left that to the order the sizes
    # arrived in, which is a decision nobody made.
    return tuple(sorted(analysed, key=lambda r: r.ranking_key))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _weighted_mean(values: list[float], weights: list[float]) -> float:
    """Weighted mean, clamped to [0, 100].

    The clamp is not cosmetic. A mean of values that are each exactly 100.0
    can land on 100.00000000000001 in binary floating point, which fails the
    validated ``Score`` bound and takes the whole analysis down. Clamping here
    keeps the arithmetic inside the contract the type declares.
    """
    total_weight = sum(weights)
    if total_weight <= 0.0:
        raise InsufficientFitDataError("dimension weights sum to zero")

    mean = sum(v * w for v, w in zip(values, weights, strict=True)) / total_weight
    return max(0.0, min(100.0, mean))


def _find_veto(results: list[FitDimensionResult]) -> FitDimensionResult | None:
    """Return the worst failing critical dimension, if any.

    This is what stops the recommender drifting towards the largest size: a
    garment that is far too wide across the shoulders scores well on chest,
    waist and hem, and without the veto that arithmetic wins.
    """
    failing = [r for r in results if r.is_critical and r.score < CRITICAL_VETO_SCORE]
    if not failing:
        return None
    return min(failing, key=lambda r: r.score)


def _confidence(results: list[FitDimensionResult], expected: int) -> ConfidenceBreakdown:
    """Assemble the confidence breakdown from observable quantities."""
    weights = [r.weight for r in results]

    body_confidence = _weighted_mean([r.body_confidence for r in results], weights)

    # Weighted by where each measurement came from, not by whether it merely
    # exists. A published size chart is worth less than a tape on the garment,
    # and a demonstration figure is worth nothing at all.
    garment_confidence = sum(r.garment_provenance.weight for r in results) / len(results)

    coverage = min(1.0, len(results) / expected) if expected > 0 else 0.0

    overall = (
        body_confidence * _CONFIDENCE_WEIGHTS["body"]
        + garment_confidence * _CONFIDENCE_WEIGHTS["garment"]
        + coverage * _CONFIDENCE_WEIGHTS["coverage"]
    )

    return ConfidenceBreakdown(
        body_measurement_confidence=body_confidence,
        garment_data_confidence=garment_confidence,
        coverage=coverage,
        overall=overall,
    )

