"""The garment side of the comparison."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from app.domain.enums import (
    GarmentClass,
    GarmentDimension,
    GarmentProvenance,
    SleeveStyle,
)
from app.domain.values import Centimetres, UnitInterval


class Fabric(BaseModel):
    """Material properties that affect how a garment fits.

    Only two fields enter the fit calculation:

    ``stretch_pct``
        How far the fabric extends under comfortable wearing tension, as a
        fraction of its relaxed dimension. A rigid cotton poplin is ~0.02;
        a cotton jersey ~0.15; a 5% elastane blend ~0.25.

    ``usable_stretch_fraction``
        How much of that extension may be counted towards fit. A garment
        stretched to its limit fits in the sense that it closes, but not in
        any sense the wearer would accept, so the default is well below 1.

    The remaining fields are descriptive: they appear in the interface and the
    report, but no arithmetic depends on them. That separation is deliberate -
    it keeps the fit model honest about which properties it actually uses.
    """

    model_config = ConfigDict(frozen=True)

    name: str
    composition: dict[str, float] = Field(
        default_factory=dict,
        description="Fibre name to percentage, e.g. {'cotton': 95, 'elastane': 5}.",
    )

    stretch_pct: UnitInterval = Field(
        default=0.0,
        description="Comfortable elongation as a fraction of relaxed dimension.",
    )
    usable_stretch_fraction: UnitInterval = Field(
        default=0.5,
        description="Fraction of the fabric's stretch counted towards fit.",
    )

    gsm: float | None = Field(default=None, gt=0, description="Grams per square metre.")
    is_knit: bool = False
    source_note: str = Field(
        default="",
        description="Where the stretch figures came from. Empty means project default.",
    )

    @property
    def effective_stretch(self) -> float:
        """The fraction of body girth this fabric may relieve."""
        return self.stretch_pct * self.usable_stretch_fraction


class GarmentMeasurement(BaseModel):
    """One flat garment dimension, with provenance.

    ``provenance`` is not optional. A value whose origin is unknown cannot be
    stored, which is what keeps unverified numbers from being displayed as
    though they came from a brand's size chart.
    """

    model_config = ConfigDict(frozen=True)

    dimension: GarmentDimension
    value_cm: Centimetres
    provenance: GarmentProvenance
    source_url: HttpUrl | None = None
    verified_at: date | None = None
    note: str | None = None

    @property
    def is_verified(self) -> bool:
        return self.provenance in (
            GarmentProvenance.OFFICIAL_SIZE_CHART,
            GarmentProvenance.PHYSICALLY_MEASURED,
        )


class GarmentSize(BaseModel):
    """One size of one product."""

    model_config = ConfigDict(frozen=True)

    size_label: str = Field(description="As printed on the garment, e.g. 'M', '40', 'L'.")
    dimensions: dict[GarmentDimension, GarmentMeasurement] = Field(default_factory=dict)
    barcode: str | None = None

    def get(self, dimension: GarmentDimension) -> GarmentMeasurement | None:
        return self.dimensions.get(dimension)

    def value(self, dimension: GarmentDimension) -> float | None:
        measurement = self.dimensions.get(dimension)
        return measurement.value_cm if measurement else None

    @property
    def is_fully_verified(self) -> bool:
        return bool(self.dimensions) and all(m.is_verified for m in self.dimensions.values())


class Garment(BaseModel):
    """A product: one brand, one style, several sizes, one fabric."""

    model_config = ConfigDict(frozen=True)

    brand: str
    name: str
    garment_class: GarmentClass = GarmentClass.WOVEN_SHIRT
    sleeve_style: SleeveStyle = SleeveStyle.LONG
    fabric: Fabric
    sizes: tuple[GarmentSize, ...] = ()

    def size(self, label: str) -> GarmentSize | None:
        return next((s for s in self.sizes if s.size_label == label), None)

    @property
    def size_labels(self) -> tuple[str, ...]:
        return tuple(s.size_label for s in self.sizes)
