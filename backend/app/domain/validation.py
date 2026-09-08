"""Comparing what the system estimated against what someone measured.

**This module computes metrics. It does not contain results, and it never
invents any.** No validation study has been run against this system. Every
function here returns an empty or explicitly-unavailable answer until real
paired observations are supplied, and the API says so in as many words.

That is the whole point of building it now: the infrastructure to report an
honest accuracy figure has to exist before the figure does, or the temptation
is to quote one from nowhere.

Two kinds of comparison are supported:

**Measurement agreement** - the system estimated a 100.2 cm chest from
photographs; a tape said 98.5 cm. Aggregated as error, absolute error, mean
absolute error, bias and spread.

**Recommendation agreement** - the system recommended L; the wearer, having
tried the garment, said M fits. Aggregated as exact-match and within-one-size
rates.
"""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import BodySite

__all__ = [
    "MeasurementObservation",
    "MetricSummary",
    "RecommendationObservation",
    "SizeAgreement",
    "ValidationReport",
    "summarise_measurements",
    "summarise_recommendations",
]


class MeasurementObservation(BaseModel):
    """One estimate paired with one reference measurement of the same thing."""

    model_config = ConfigDict(frozen=True)

    site: BodySite
    estimated_cm: float = Field(gt=0, description="What the system produced.")
    reference_cm: float = Field(gt=0, description="What a tape measurement recorded.")
    subject_id: str = Field(
        description="Opaque identifier. Never a name; body data is personal data."
    )
    recorded_on: date | None = None
    note: str = ""

    @property
    def error_cm(self) -> float:
        """Signed: positive when the system over-estimated."""
        return self.estimated_cm - self.reference_cm

    @property
    def absolute_error_cm(self) -> float:
        return abs(self.error_cm)

    @property
    def percentage_error(self) -> float:
        return self.error_cm / self.reference_cm


class MetricSummary(BaseModel):
    """Aggregated agreement for one measurement site.

    ``bias`` and ``mean_absolute_error`` answer different questions and both
    matter. A method that reads 3 cm high on half its subjects and 3 cm low on
    the other half has near-zero bias and a 3 cm mean absolute error: unbiased
    and unreliable. Reporting only the first would flatter it.
    """

    model_config = ConfigDict(frozen=True)

    site: BodySite
    count: int = Field(ge=0)

    mean_absolute_error_cm: float | None = None
    bias_cm: float | None = Field(
        default=None, description="Mean signed error. Positive means over-estimating."
    )
    spread_cm: float | None = Field(
        default=None, description="Sample standard deviation of the signed error."
    )
    largest_absolute_error_cm: float | None = None
    mean_absolute_percentage_error: float | None = None

    @property
    def is_reportable(self) -> bool:
        """Whether there is enough data for the numbers to mean anything.

        Two observations produce a mean and a standard deviation that are
        arithmetically valid and evidentially worthless. The interface uses
        this to decide whether to show figures or a note explaining that
        validation has not been carried out.
        """
        return self.count >= 5


class SizeAgreement(BaseModel):
    """How often the recommended size matched the size that actually fitted."""

    model_config = ConfigDict(frozen=True)

    count: int = Field(ge=0)
    exact_matches: int = Field(ge=0)
    within_one_size: int = Field(ge=0)

    @property
    def exact_match_rate(self) -> float | None:
        return self.exact_matches / self.count if self.count else None

    @property
    def within_one_rate(self) -> float | None:
        return self.within_one_size / self.count if self.count else None

    @property
    def is_reportable(self) -> bool:
        return self.count >= 5


class RecommendationObservation(BaseModel):
    """What the system recommended, against what the wearer found fitted."""

    model_config = ConfigDict(frozen=True)

    subject_id: str
    product_id: int
    recommended_size: str
    accepted_size: str = Field(description="The size the wearer reported as fitting.")
    size_ladder: tuple[str, ...] = Field(
        description="The product's sizes in order, so 'within one' is well defined."
    )
    recorded_on: date | None = None

    @property
    def is_exact(self) -> bool:
        return self.recommended_size == self.accepted_size

    @property
    def steps_apart(self) -> int | None:
        """Positions between the two sizes on this product's ladder.

        ``None`` when either size is not on the ladder, which is a data
        problem rather than a disagreement and must not be counted as one.
        """
        ladder = [s.upper() for s in self.size_ladder]
        try:
            return abs(
                ladder.index(self.recommended_size.upper())
                - ladder.index(self.accepted_size.upper())
            )
        except ValueError:
            return None


class ValidationReport(BaseModel):
    """Everything the system can currently say about its own accuracy."""

    model_config = ConfigDict(frozen=True)

    measurement_sites: tuple[MetricSummary, ...] = ()
    size_agreement: SizeAgreement | None = None
    subject_count: int = 0

    @property
    def has_data(self) -> bool:
        return self.subject_count > 0

    @property
    def status(self) -> str:
        """A sentence the interface can show without qualification.

        Deliberately blunt while empty. An accuracy claim with nothing behind
        it is the single most damaging thing this project could publish.
        """
        if not self.has_data:
            return (
                "No validation data has been collected. This system's measurement "
                "accuracy and size-recommendation accuracy are therefore unknown, "
                "and no figure for either should be quoted."
            )
        reportable = [s for s in self.measurement_sites if s.is_reportable]
        if not reportable:
            return (
                f"Validation has begun ({self.subject_count} subject(s)), but no site "
                f"yet has enough observations to report a meaningful error figure."
            )
        return (
            f"Validation covers {self.subject_count} subject(s) across "
            f"{len(reportable)} measurement site(s)."
        )


def summarise_measurements(
    observations: list[MeasurementObservation],
) -> tuple[MetricSummary, ...]:
    """Aggregate paired observations, one summary per site.

    Sites with no observations are absent rather than reported as zero error.
    """
    grouped: dict[BodySite, list[MeasurementObservation]] = defaultdict(list)
    for observation in observations:
        grouped[observation.site].append(observation)

    summaries: list[MetricSummary] = []
    for site, group in sorted(grouped.items(), key=lambda item: item[0].value):
        errors = [o.error_cm for o in group]
        count = len(errors)
        bias = sum(errors) / count

        # Sample standard deviation; undefined for a single observation, and
        # reported as such rather than as zero.
        spread: float | None = None
        if count > 1:
            variance = sum((e - bias) ** 2 for e in errors) / (count - 1)
            spread = math.sqrt(variance)

        summaries.append(
            MetricSummary(
                site=site,
                count=count,
                mean_absolute_error_cm=sum(abs(e) for e in errors) / count,
                bias_cm=bias,
                spread_cm=spread,
                largest_absolute_error_cm=max(abs(e) for e in errors),
                mean_absolute_percentage_error=sum(
                    abs(o.percentage_error) for o in group
                )
                / count,
            )
        )
    return tuple(summaries)


def summarise_recommendations(
    observations: list[RecommendationObservation],
) -> SizeAgreement:
    """Aggregate recommendation outcomes.

    Observations whose sizes are not on the product's ladder are excluded from
    the denominator as well as the numerator: they are a data problem, not a
    disagreement, and counting them either way would misstate the rate.
    """
    usable = [o for o in observations if o.steps_apart is not None]
    return SizeAgreement(
        count=len(usable),
        exact_matches=sum(1 for o in usable if o.is_exact),
        within_one_size=sum(1 for o in usable if (o.steps_apart or 0) <= 1),
    )


def build_report(
    measurements: list[MeasurementObservation],
    recommendations: list[RecommendationObservation],
) -> ValidationReport:
    """Assemble the full picture from whatever observations exist."""
    subjects = {o.subject_id for o in measurements} | {
        o.subject_id for o in recommendations
    }
    return ValidationReport(
        measurement_sites=summarise_measurements(measurements),
        size_agreement=summarise_recommendations(recommendations)
        if recommendations
        else None,
        subject_count=len(subjects),
    )
