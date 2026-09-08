"""Size recommendation and cross-brand translation.

Cross-brand translation needs no special mechanism here, and that is the point
of the design. Because every size is scored against the same body using the
same geometry, "which size of brand B is equivalent to my brand A medium" is
answered by running the fit engine over brand B's sizes and reporting the
winner. The equivalence is a *consequence* of the measurements rather than a
mapping table someone maintained by hand - so it stays correct as the
catalogue grows, and it can explain itself.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.domain.body import BodyProfile
from app.domain.enums import FitVerdict, GarmentDimension
from app.domain.fit.engine import (
    ClearanceLookup,
    InsufficientFitDataError,
    analyse_garment,
)
from app.domain.fit.trace import SizeFitResult
from app.domain.garment import Garment


class RejectedSize(BaseModel):
    """A size that was considered and not chosen, with the reason."""

    model_config = ConfigDict(frozen=True)

    size_label: str
    score: float
    verdict: FitVerdict
    reason: str


class SizeRecommendation(BaseModel):
    """The best size of one garment for one body, and why."""

    model_config = ConfigDict(frozen=True)

    brand: str
    product: str
    recommended_size: str | None = Field(
        default=None,
        description="None when no size is suitable, which is a real answer.",
    )
    best_result: SizeFitResult | None = None
    all_results: tuple[SizeFitResult, ...] = ()
    rejected: tuple[RejectedSize, ...] = ()
    headline: str = ""

    @property
    def has_recommendation(self) -> bool:
        return self.recommended_size is not None


def _rejection_reason(result: SizeFitResult) -> str:
    """Explain, in one sentence, why a size did not win."""
    if result.veto_applied and result.veto_reason:
        return result.veto_reason

    limiting = result.limiting_dimension
    if limiting is None or limiting.is_within_band:
        return "Fits, but another size matches more of your measurements."

    direction = "tight" if limiting.deviation_cm < 0 else "loose"
    return (
        f"{limiting.label} is {abs(limiting.deviation_cm):.1f} cm too {direction} "
        f"({limiting.effective_ease_cm:+.1f} cm ease against a target of "
        f"{limiting.ideal_min_cm:.0f} to {limiting.ideal_max_cm:.0f} cm)."
    )


def _headline(result: SizeFitResult) -> str:
    """A one-line summary of why the winning size won."""
    good = [d.label for d in result.dimensions if d.is_within_band]
    problems = result.problem_dimensions

    if not problems:
        return (
            f"Size {result.size_label} sits inside the target range on all "
            f"{len(good)} measured dimensions."
        )

    worst = problems[0]
    direction = "tight" if worst.deviation_cm < 0 else "loose"
    return (
        f"Size {result.size_label} is the closest match: {len(good)} of "
        f"{len(result.dimensions)} dimensions are on target, with the "
        f"{worst.label.lower()} slightly {direction}."
    )


def recommend_size(
    profile: BodyProfile,
    garment: Garment,
    clearance_for: ClearanceLookup | None = None,
) -> SizeRecommendation:
    """Choose the best size of one garment for one body.

    A size that triggered a critical veto is never recommended, even when it
    is the highest-scoring option available. If nothing is suitable the
    recommendation is empty rather than a least-bad guess - telling someone
    the garment does not come in their size is more useful than sending them
    a shirt that will not fit.
    """
    ranked = analyse_garment(profile, garment, clearance_for=clearance_for)

    recommendable = [r for r in ranked if r.is_recommendable]
    best = recommendable[0] if recommendable else None

    rejected = tuple(
        RejectedSize(
            size_label=r.size_label,
            score=r.final_score,
            verdict=r.verdict,
            reason=_rejection_reason(r),
        )
        for r in ranked
        if best is None or r.size_label != best.size_label
    )

    if best is None:
        headline = (
            f"No size of the {garment.brand} {garment.name} suits these measurements. "
            f"The closest, size {ranked[0].size_label}, fails on "
            f"{(ranked[0].limiting_dimension.label if ranked[0].limiting_dimension else 'fit')}."
        )
    else:
        headline = _headline(best)

    return SizeRecommendation(
        brand=garment.brand,
        product=garment.name,
        recommended_size=best.size_label if best else None,
        best_result=best,
        all_results=ranked,
        rejected=rejected,
        headline=headline,
    )


# ---------------------------------------------------------------------------
# Cross-brand translation
# ---------------------------------------------------------------------------


class BrandEquivalent(BaseModel):
    """The size of one product that best matches a body."""

    model_config = ConfigDict(frozen=True)

    brand: str
    product: str
    size_label: str | None
    score: float
    verdict: FitVerdict
    chest_ease_cm: float | None = Field(
        default=None,
        description="Effective chest ease, the common axis brands are compared on.",
    )
    note: str = ""


class CrossBrandTranslation(BaseModel):
    """How one body's correct size differs across brands."""

    model_config = ConfigDict(frozen=True)

    equivalents: tuple[BrandEquivalent, ...]
    explanation: str

    @property
    def size_labels(self) -> tuple[str | None, ...]:
        return tuple(e.size_label for e in self.equivalents)

    @property
    def labels_disagree(self) -> bool:
        """Whether the brands use different letters for the same body."""
        labels = {e.size_label for e in self.equivalents if e.size_label}
        return len(labels) > 1


def _chest_ease(result: SizeFitResult | None) -> float | None:
    if result is None:
        return None

    chest = next(
        (d for d in result.dimensions if d.dimension is GarmentDimension.CHEST_WIDTH), None
    )
    return chest.effective_ease_cm if chest else None


def translate_across_brands(profile: BodyProfile, garments: list[Garment]) -> CrossBrandTranslation:
    """Find the best size in each garment, and describe how the labels differ.

    This is the answer to "I am a medium - what am I in this other brand?"
    without ever assuming that a medium is a medium.
    """
    equivalents: list[BrandEquivalent] = []

    for garment in garments:
        try:
            recommendation = recommend_size(profile, garment)
        except InsufficientFitDataError:
            equivalents.append(
                BrandEquivalent(
                    brand=garment.brand,
                    product=garment.name,
                    size_label=None,
                    score=0.0,
                    verdict=FitVerdict.UNSUITABLE,
                    note="Not enough overlapping measurements to compare.",
                )
            )
            continue

        best = recommendation.best_result
        equivalents.append(
            BrandEquivalent(
                brand=garment.brand,
                product=garment.name,
                size_label=recommendation.recommended_size,
                score=best.final_score if best else 0.0,
                verdict=best.verdict if best else FitVerdict.UNSUITABLE,
                chest_ease_cm=_chest_ease(best),
                note=recommendation.headline,
            )
        )

    equivalents.sort(key=lambda e: e.score, reverse=True)
    return CrossBrandTranslation(
        equivalents=tuple(equivalents),
        explanation=_translation_explanation(equivalents),
    )


def _translation_explanation(equivalents: list[BrandEquivalent]) -> str:
    named = [e for e in equivalents if e.size_label]
    if not named:
        return "No brand in the catalogue could be matched to these measurements."

    labels = {e.size_label for e in named}
    if len(labels) == 1:
        label = next(iter(labels))
        return (
            f"Every brand compared puts this body in size {label}, so the labels "
            f"happen to agree here."
        )

    parts = ", ".join(f"{e.brand} {e.size_label}" for e in named)
    return (
        f"The same body takes different labels across brands: {parts}. "
        f"The letters differ because the garments differ - the recommendation is "
        f"driven by measurements, not by the size printed on the label."
    )
