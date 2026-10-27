"""Request schemas for body profiles.

The API accepts measurements, never images. This is the whole privacy design
in one type: there is no field here that could carry a photograph, so the
server cannot receive one even by accident.
"""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator, model_validator

from app.domain.body import BodyMeasurement, BodyProfile
from app.domain.enums import BodySite, BodyType, FitIntent, MeasurementSource
from app.domain.measurement.plausibility import rejection_reason
from app.domain.values import Centimetres, UnitInterval


class MeasurementInput(BaseModel):
    """One body measurement supplied by the client."""

    site: BodySite
    value_cm: Centimetres
    source: MeasurementSource = MeasurementSource.ESTIMATED
    confidence: UnitInterval = Field(
        default=0.5,
        description="Client-computed confidence. Required so no measurement arrives unqualified.",
    )
    method: str = Field(
        default="client-supplied",
        max_length=200,
        description="How the value was obtained, recorded for the trace.",
    )
    note: str | None = Field(default=None, max_length=500)

    def to_domain(self) -> BodyMeasurement:
        return BodyMeasurement(
            site=self.site,
            value_cm=self.value_cm,
            source=self.source,
            confidence=self.confidence,
            method=self.method,
            note=self.note,
        )


class BodyProfileInput(BaseModel):
    """A body profile as submitted for analysis."""

    label: str = Field(default="My measurements", max_length=120)
    height_cm: Centimetres
    body_type: BodyType = BodyType.MALE
    """Defaults to male, so a request written before this field existed behaves
    exactly as it did before."""

    fit_intent: FitIntent = FitIntent.REGULAR
    measurements: list[MeasurementInput] = Field(min_length=1)

    @field_validator("measurements")
    @classmethod
    def _reject_duplicate_sites(cls, value: list[MeasurementInput]) -> list[MeasurementInput]:
        """Two values for one site is ambiguous, not a merge problem.

        Silently keeping the last would mean the analysis depends on payload
        ordering, which is exactly the kind of invisible behaviour that makes
        a recommendation impossible to explain afterwards.
        """
        seen: set[BodySite] = set()
        duplicates = {m.site for m in value if m.site in seen or seen.add(m.site)}  # type: ignore[func-returns-value]
        if duplicates:
            names = ", ".join(sorted(site.value for site in duplicates))
            raise ValueError(f"duplicate measurements supplied for: {names}")
        return value

    @model_validator(mode="after")
    def _reject_impossible_values(self) -> BodyProfileInput:
        """Refuse measurements that can only be mistakes.

        The bounds are checked here, after ``body_type`` is known, because the
        label in the message depends on it - a female profile is told about its
        bust, not its chest.

        Only the hard bounds reject. A value that is merely outside the range
        this project's proportions were written around is analysed normally and
        reported as a warning by ``POST /body/validate``: unusual proportions
        are the case this system exists to handle, and refusing them would be
        refusing the point.

        The alternative to rejecting is worse than it looks. Every figure
        downstream - the ease, the score, the verdict, the colour of each level
        on the 3D body - would be computed and presented with full confidence
        from a slipped decimal point, and nothing in the output would hint that
        the input was impossible.
        """
        height_problem = rejection_reason(BodySite.HEIGHT, self.height_cm, self.body_type)
        if height_problem is not None:
            raise ValueError(height_problem)

        problems = [
            reason
            for m in self.measurements
            for reason in (rejection_reason(m.site, m.value_cm, self.body_type),)
            if reason is not None
        ]
        if problems:
            raise ValueError("; ".join(problems))
        return self

    def to_domain(self) -> BodyProfile:
        return BodyProfile(
            label=self.label,
            height_cm=self.height_cm,
            body_type=self.body_type,
            fit_intent=self.fit_intent,
            measurements={m.site: m.to_domain() for m in self.measurements},
        )
