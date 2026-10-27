"""The garment side of the comparison."""

from __future__ import annotations

from datetime import date
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from app.domain.enums import (
    BodyType,
    GarmentClass,
    GarmentDimension,
    GarmentProvenance,
    GarmentType,
    LegStyle,
    SleeveStyle,
)
from app.domain.values import Centimetres, UnitInterval


class FabricAxis(StrEnum):
    """Which way a fabric is being stretched.

    Woven cloth is not the same in both directions: it gives noticeably more
    across the width than along the length, and diagonally more than either.
    A garment's girth wraps the body across the fabric width, while its length
    runs along the warp - so the two use different figures.
    """

    WEFT = "weft"
    """Across the fabric width. This is the direction a girth stretches in."""

    WARP = "warp"
    """Along the fabric length. This is the direction a body length stretches in."""


class Fabric(BaseModel):
    """Material properties that affect how a garment fits.

    **Every number here is a normalised modelling parameter, not a measured
    physical constant.** There is no Young's modulus, no elastic tensor, and
    no claim to one. Each field is a value in a stated range with a stated
    meaning, chosen per fabric class and recorded with its provenance in
    ``source_note``. That is an honest model; a fabricated modulus would not
    be.

    Four properties enter the calculation:

    ``stretch_pct``
        Comfortable elongation across the fabric width, as a fraction of the
        relaxed dimension. A rigid cotton poplin is ~0.02; a cotton jersey
        ~0.15; a 5% elastane blend ~0.25.

    ``warp_stretch_ratio``
        How much of that the fabric gives along its length instead. Wovens are
        strongly anisotropic (a poplin gives far less along the warp than
        across the weft); knits much less so. This is what makes a body length
        behave differently from a chest girth.

    ``usable_stretch_fraction``
        How much of the available extension may be counted towards fit. A
        garment stretched to its limit closes, but not in any sense a wearer
        would accept, so the default is well below 1.

    ``recovery``
        How completely the fabric returns to shape after being stretched. It
        does not change how far a garment can stretch; it changes how the
        result is described, because a fabric that stretches and stays
        stretched fits differently on the second wearing from the first.

    ``stiffness`` is descriptive-but-used: it limits how sharply the rendered
    shell may be pulled onto the body, so a crisp poplin does not shrink-wrap
    the way a soft jersey does.

    ``gsm``, ``is_knit`` and ``composition`` remain purely descriptive. That
    separation is deliberate - it keeps the model honest about which
    properties actually do work.
    """

    model_config = ConfigDict(frozen=True)

    name: str
    composition: dict[str, float] = Field(
        default_factory=dict,
        description="Fibre name to percentage, e.g. {'cotton': 95, 'elastane': 5}.",
    )

    stretch_pct: UnitInterval = Field(
        default=0.0,
        description="Comfortable elongation across the fabric width (weft).",
    )
    warp_stretch_ratio: UnitInterval = Field(
        default=0.35,
        description=(
            "Lengthwise stretch as a fraction of the weft figure. 1.0 would be "
            "isotropic; wovens sit near 0.2, knits nearer 0.6."
        ),
    )
    usable_stretch_fraction: UnitInterval = Field(
        default=0.5,
        description="Fraction of the fabric's stretch counted towards fit.",
    )
    recovery: UnitInterval = Field(
        default=0.85,
        description=(
            "How completely the fabric returns to shape after stretching. "
            "1.0 recovers fully; lower values bag out with wear."
        ),
    )
    stiffness: UnitInterval = Field(
        default=0.5,
        description=(
            "Resistance to being pulled into a shape. 0 drapes like jersey, "
            "1 holds its own form like a crisp poplin."
        ),
    )

    gsm: float | None = Field(default=None, gt=0, description="Grams per square metre.")
    is_knit: bool = False
    source_note: str = Field(
        default="",
        description="Where the stretch figures came from. Empty means project default.",
    )

    @property
    def effective_stretch(self) -> float:
        """The fraction of body girth this fabric may relieve.

        Girths wrap the body across the fabric width, so this is the weft
        figure. Kept as the name the fit engine has always used.
        """
        return self.stretch_pct * self.usable_stretch_fraction

    def effective_stretch_along(self, axis: FabricAxis) -> float:
        """Usable stretch in one direction."""
        if axis is FabricAxis.WEFT:
            return self.effective_stretch
        return self.effective_stretch * self.warp_stretch_ratio

    @property
    def residual_stretch(self) -> float:
        """The share of an applied stretch the fabric would not give back.

        Reported, never scored: a garment that has to stretch to fit is a
        different proposition from one that does not, and the difference is
        worth stating rather than folding into a number.
        """
        return 1.0 - self.recovery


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
    garment_type: GarmentType = GarmentType.CASUAL_SHIRT
    body_type: BodyType = BodyType.MALE
    """The body this garment is cut for.

    Carried so a route can refuse a mismatch rather than silently scoring a
    women's shirt against a male body - the numbers would come out, and they
    would be meaningless.
    """

    sleeve_style: SleeveStyle = SleeveStyle.LONG
    leg_style: LegStyle = LegStyle.LONG
    """How far down the leg this garment reaches.

    Defaults to ``LONG`` and is ignored entirely for upper-body garments,
    which have no leg comparison to suppress.
    """

    fabric: Fabric
    sizes: tuple[GarmentSize, ...] = ()

    def size(self, label: str) -> GarmentSize | None:
        return next((s for s in self.sizes if s.size_label == label), None)

    @property
    def size_labels(self) -> tuple[str, ...]:
        return tuple(s.size_label for s in self.sizes)


class FabricChoice(StrEnum):
    """How stretchy a garment is, in words a shopper can answer.

    A user entering a garment from its label cannot be asked for a weft
    elongation fraction. They can be asked whether the thing stretches, so
    these four presets are what that question maps onto.

    Each preset is a **stated assumption about a class of cloth**, not a
    measurement of the specific garment in front of the user. Anything scored
    through one is marked ``USER_ENTERED`` provenance, which carries the
    lowest non-zero confidence weight in the system, so a comparison built on
    these never reports the confidence of one built on a measured garment.
    """

    NO_STRETCH = "no_stretch"
    SLIGHT_STRETCH = "slight_stretch"
    STRETCHY = "stretchy"
    VERY_STRETCHY = "very_stretchy"


FABRIC_PRESETS: dict[FabricChoice, Fabric] = {
    FabricChoice.NO_STRETCH: Fabric(
        name="Non-stretch woven",
        stretch_pct=0.02,
        warp_stretch_ratio=0.2,
        usable_stretch_fraction=0.5,
        recovery=0.95,
        stiffness=0.8,
        is_knit=False,
        source_note=(
            "Preset for a rigid woven - shirting cotton, linen, denim without "
            "elastane. A stated assumption for a class of cloth, not a "
            "measurement of any particular garment."
        ),
    ),
    FabricChoice.SLIGHT_STRETCH: Fabric(
        name="Woven with a little give",
        stretch_pct=0.08,
        warp_stretch_ratio=0.25,
        usable_stretch_fraction=0.5,
        recovery=0.9,
        stiffness=0.65,
        is_knit=False,
        source_note=(
            "Preset for a woven with a small elastane content, the kind that "
            "gives slightly when pulled but holds its shape."
        ),
    ),
    FabricChoice.STRETCHY: Fabric(
        name="Knit jersey",
        stretch_pct=0.15,
        warp_stretch_ratio=0.6,
        usable_stretch_fraction=0.5,
        recovery=0.85,
        stiffness=0.35,
        is_knit=True,
        source_note="Preset for a plain cotton jersey, as a t-shirt is made from.",
    ),
    FabricChoice.VERY_STRETCHY: Fabric(
        name="High-stretch knit",
        stretch_pct=0.25,
        warp_stretch_ratio=0.6,
        usable_stretch_fraction=0.5,
        recovery=0.8,
        stiffness=0.25,
        is_knit=True,
        source_note=(
            "Preset for a knit with noticeable elastane - ribbed, performance "
            "or athleisure cloth."
        ),
    ),
}

FABRIC_CHOICE_LABELS: dict[FabricChoice, str] = {
    FabricChoice.NO_STRETCH: "No stretch",
    FabricChoice.SLIGHT_STRETCH: "A little give",
    FabricChoice.STRETCHY: "Stretchy",
    FabricChoice.VERY_STRETCHY: "Very stretchy",
}

FABRIC_CHOICE_HINTS: dict[FabricChoice, str] = {
    FabricChoice.NO_STRETCH: "Shirting cotton, linen, rigid denim.",
    FabricChoice.SLIGHT_STRETCH: "A woven with a touch of elastane.",
    FabricChoice.STRETCHY: "An ordinary t-shirt jersey.",
    FabricChoice.VERY_STRETCHY: "Ribbed or performance knit.",
}


def fabric_for(choice: FabricChoice) -> Fabric:
    """The preset fabric behind a shopper's answer."""
    return FABRIC_PRESETS[choice]
