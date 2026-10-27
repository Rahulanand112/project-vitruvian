"""The result of a fit analysis, including every intermediate value.

The explanation shown to the user is **rendered from these objects**, not
generated alongside them. There is no second code path that describes the
computation in words and could drift out of step with it: if the interface
says "chest ease 6.2 cm", that number is `effective_ease_cm` on the chest
result, and if the engine changes, the sentence changes with it.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import (
    BodySite,
    ComparisonType,
    ConfidenceLevel,
    FitClassification,
    FitIntent,
    FitVerdict,
    GarmentDimension,
    GarmentProvenance,
    MeasurementSource,
)
from app.domain.values import Score, SignedCentimetres, UnitInterval


class SkippedDimension(BaseModel):
    """A dimension that could not be scored, and why.

    Recorded rather than silently dropped: a fit result computed from three of
    seven dimensions is a different claim from one computed from all seven,
    and the interface has to be able to say so.
    """

    model_config = ConfigDict(frozen=True)

    dimension: GarmentDimension
    reason: str


class FitDimensionResult(BaseModel):
    """One garment dimension compared against one body measurement."""

    model_config = ConfigDict(frozen=True)

    dimension: GarmentDimension
    label: str
    comparison: ComparisonType

    # --- body side ---
    body_site: BodySite
    body_value_cm: float
    body_source: MeasurementSource
    body_confidence: UnitInterval

    # --- garment side ---
    garment_value_cm: float = Field(description="As measured flat, exactly as catalogued.")
    garment_equivalent_cm: float = Field(
        description="Converted for comparison: flat widths are doubled to a girth."
    )
    garment_provenance: GarmentProvenance

    # --- the calculation ---
    raw_ease_cm: SignedCentimetres = Field(description="garment_equivalent - body")
    stretch_capability_cm: float = Field(
        description="Girth the fabric could absorb if this dimension needed it."
    )
    stretch_allowance_cm: float = Field(
        description="How much of that capability this fit actually draws on."
    )
    effective_ease_cm: SignedCentimetres = Field(description="raw_ease + stretch_allowance")

    ideal_min_cm: float
    ideal_max_cm: float

    score: Score
    weight: float
    classification: FitClassification
    is_critical: bool

    rationale: str = Field(description="Why this dimension has the target range it has.")
    material_note: str

    @property
    def is_within_band(self) -> bool:
        return self.classification is FitClassification.GOOD

    @property
    def deviation_cm(self) -> float:
        """Signed distance outside the ideal band; 0.0 when inside it."""
        if self.effective_ease_cm < self.ideal_min_cm:
            return self.effective_ease_cm - self.ideal_min_cm
        if self.effective_ease_cm > self.ideal_max_cm:
            return self.effective_ease_cm - self.ideal_max_cm
        return 0.0


class ConfidenceBreakdown(BaseModel):
    """Where the confidence figure came from.

    Each component is computed from something observable. None is invented,
    and any component that cannot be computed is reported as unavailable
    rather than defaulted to a flattering number.
    """

    model_config = ConfigDict(frozen=True)

    body_measurement_confidence: UnitInterval = Field(
        description="Weighted mean confidence of the body measurements actually used."
    )
    garment_data_confidence: UnitInterval = Field(
        description="Fraction of garment dimensions from a verified source."
    )
    coverage: UnitInterval = Field(
        description="Scored dimensions divided by dimensions this garment class expects."
    )
    overall: UnitInterval

    @property
    def level(self) -> ConfidenceLevel:
        if self.overall >= 0.75:
            return ConfidenceLevel.HIGH
        if self.overall >= 0.45:
            return ConfidenceLevel.MEDIUM
        return ConfidenceLevel.LOW


class RegionClearance(BaseModel):
    """Measured garment-to-body distance around one level of the body."""

    model_config = ConfigDict(frozen=True)

    label: str
    minimum_cm: float
    mean_cm: float
    maximum_cm: float
    tightest_direction: str = Field(
        description="Where around the body the narrowest gap sits: front, back, left or right."
    )
    intersects: bool = Field(
        description="Whether the garment outline passes inside the body outline."
    )

    state: str = Field(
        default="normal",
        description="Tightest contact state around this level: intersecting to loose.",
    )
    tight_fraction: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Share of the level's angles in contact or tighter.",
    )
    loose_fraction: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Share of the level's angles with more room than the class expects.",
    )
    deformed: bool = Field(
        default=False,
        description="Whether the fabric had to stretch onto the body at this level.",
    )
    tension: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Share of the fabric's give consumed here. 0 when nothing stretched.",
    )


class ClearanceSummary(BaseModel):
    """Spatial detail behind the per-dimension eases.

    **This adds *where*, not *how much*.** The clearance field is computed from
    the same girths the ease figures come from, so it carries no independent
    information about magnitude - using it to adjust a score would double-count
    the same measurement. What it does add is direction: an ease of +16 cm at
    the chest is a single number, while the clearance field can say that the
    narrowest point of that ease sits at the back rather than the front.
    """

    model_config = ConfigDict(frozen=True)

    regions: tuple[RegionClearance, ...]
    angles: int
    tightest_region: str | None = None
    any_intersection: bool = False

    @property
    def tight_regions(self) -> tuple[str, ...]:
        """Levels where the garment is in contact or tighter."""
        return tuple(
            r.label for r in self.regions if r.state in ("intersecting", "contact", "close")
        )

    @property
    def loose_regions(self) -> tuple[str, ...]:
        return tuple(r.label for r in self.regions if r.state == "loose")

    @property
    def deformed_regions(self) -> tuple[str, ...]:
        return tuple(r.label for r in self.regions if r.deformed)


class SizeFitResult(BaseModel):
    """The complete, traceable verdict for one size of one garment."""

    model_config = ConfigDict(frozen=True)

    brand: str
    product: str
    size_label: str
    fit_intent: FitIntent

    dimensions: tuple[FitDimensionResult, ...]
    skipped: tuple[SkippedDimension, ...] = ()

    weighted_score: Score = Field(description="Aggregate before any veto is applied.")
    final_score: Score = Field(description="Aggregate after vetoes.")
    verdict: FitVerdict

    veto_applied: bool = False
    veto_reason: str | None = None

    confidence: ConfidenceBreakdown
    clearance: ClearanceSummary | None = None

    @property
    def scored_dimension_count(self) -> int:
        return len(self.dimensions)

    @property
    def limiting_dimension(self) -> FitDimensionResult | None:
        """The dimension holding the score back the most.

        Weighted by importance, so a poor shoulder outranks a slightly poor
        hem even when the hem's raw score is lower. This is what the interface
        names when it explains why a size was not chosen.
        """
        if not self.dimensions:
            return None
        # weight x (score - 100) is the weighted deficit, always <= 0.
        # The most negative value is the dimension costing the most.
        return min(self.dimensions, key=lambda d: d.weight * (d.score - 100.0))

    @property
    def problem_dimensions(self) -> tuple[FitDimensionResult, ...]:
        """Dimensions outside their ideal band, worst first."""
        outside = [d for d in self.dimensions if not d.is_within_band]
        return tuple(sorted(outside, key=lambda d: d.score))

    @property
    def is_recommendable(self) -> bool:
        """Whether this size may be offered as a recommendation at all."""
        return not self.veto_applied and self.verdict is not FitVerdict.UNSUITABLE

    @property
    def band_offset(self) -> float:
        """How far off-centre this size sits in its bands, 0 (centred) to 1 (at an edge).

        The scoring curve is a plateau: anywhere inside a band scores full
        marks, so two neighbouring sizes can both score exactly 100 and the
        engine has no opinion between them. Something has to decide, and
        leaving it to the order sizes happen to appear in is not an answer -
        it is the same arbitrary choice, just harder to see.

        This is the tie-break: prefer the size sitting nearest the middle of
        its bands. The argument is specific to this system rather than a
        general preference for middles. Every body measurement here is an
        *estimate* carrying a stated confidence, so the real question between
        two sizes that both fit is which one still fits if the measurement is
        a little wrong - and that is the centred one, which has room to drift
        in either direction before it leaves the band.

        Weighted by each dimension's importance, so being centred at the
        shoulder counts for more than being centred at the hem. Dimensions
        with a degenerate band contribute nothing rather than a division by
        zero.
        """
        total_weight = 0.0
        total = 0.0
        for dimension in self.dimensions:
            half_width = (dimension.ideal_max_cm - dimension.ideal_min_cm) / 2.0
            if half_width <= 0.0:
                continue
            midpoint = (dimension.ideal_min_cm + dimension.ideal_max_cm) / 2.0
            offset = abs(dimension.effective_ease_cm - midpoint) / half_width
            total += dimension.weight * min(1.0, offset)
            total_weight += dimension.weight

        return total / total_weight if total_weight > 0.0 else 1.0

    @property
    def ranking_key(self) -> tuple[float, float]:
        """Sort key placing the best size first.

        Score dominates; ``band_offset`` only separates sizes the score cannot.
        """
        return (-self.final_score, self.band_offset)
