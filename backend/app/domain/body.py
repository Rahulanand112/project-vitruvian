"""The body side of the comparison."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import (
    BodySite,
    BodyType,
    ConfidenceLevel,
    FitIntent,
    MeasurementSource,
    site_label,
)
from app.domain.values import Centimetres, UnitInterval


def confidence_level(confidence: float) -> ConfidenceLevel:
    """Bucket a numeric confidence for display.

    Thresholds are presentation choices, documented here so the interface and
    the engine agree on what "medium" means.
    """
    if confidence >= 0.75:
        return ConfidenceLevel.HIGH
    if confidence >= 0.45:
        return ConfidenceLevel.MEDIUM
    return ConfidenceLevel.LOW


class BodyMeasurement(BaseModel):
    """One measurement, with the story of where it came from.

    ``source`` and ``confidence`` travel with the value everywhere. No part of
    the system may present a measurement without them.
    """

    model_config = ConfigDict(frozen=True)

    site: BodySite
    value_cm: Centimetres
    source: MeasurementSource
    confidence: UnitInterval
    method: str = Field(
        description="How the value was obtained, e.g. 'elliptical girth model (front+side)'."
    )
    note: str | None = None

    @property
    def level(self) -> ConfidenceLevel:
        return confidence_level(self.confidence)

    @property
    def is_user_supplied(self) -> bool:
        return self.source in (MeasurementSource.TAPE_MEASURED, MeasurementSource.USER_CONFIRMED)


class BodyProfile(BaseModel):
    """A person's measurements, as the fit engine sees them."""

    model_config = ConfigDict(frozen=True)

    label: str
    height_cm: Centimetres
    body_type: BodyType = BodyType.MALE
    """Which set of proportional assumptions to build this body from.

    Defaults to ``MALE`` so every request written before this field existed
    keeps its previous behaviour exactly.
    """

    fit_intent: FitIntent = FitIntent.REGULAR
    measurements: dict[BodySite, BodyMeasurement] = Field(default_factory=dict)

    def get(self, site: BodySite) -> BodyMeasurement | None:
        return self.measurements.get(site)

    def label_for(self, site: BodySite) -> str:
        """How this profile names a site - "Bust" rather than "Chest" for a
        female body, for instance."""
        return site_label(site, self.body_type)

    def value(self, site: BodySite) -> float | None:
        measurement = self.measurements.get(site)
        return measurement.value_cm if measurement else None

    @property
    def sites(self) -> frozenset[BodySite]:
        return frozenset(self.measurements)

    def with_measurement(self, measurement: BodyMeasurement) -> BodyProfile:
        """Return a copy with one measurement replaced.

        Profiles are frozen so a user correction produces a new profile rather
        than mutating one that an in-flight analysis may still be reading.
        """
        updated = {**self.measurements, measurement.site: measurement}
        return self.model_copy(update={"measurements": updated})
