"""A garment the user typed in, rather than one the catalogue knows.

The point of this schema is what it does *not* do: nothing here reaches the
database. A garment described through it is built in memory, scored, and
discarded with the request. There is no insert, no upsert, no "save for
later", and no session parameter on the route that uses it - so a garment
someone types cannot become a catalogue entry other people see, and cannot
accumulate on a server that was never meant to hold anyone's wardrobe.

Every measurement that arrives this way is stamped ``USER_ENTERED``. That is
the lowest non-zero provenance weight in the system, so a comparison built on
typed numbers reports visibly lower confidence than one built on a garment
somebody put a tape around - without anyone having to remember to say so.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.enums import (
    BodyType,
    GarmentDimension,
    GarmentProvenance,
    GarmentType,
    LegStyle,
    SleeveStyle,
    garment_class_of,
    leg_style_of,
)
from app.domain.garment import (
    FabricChoice,
    Garment,
    GarmentMeasurement,
    GarmentSize,
    fabric_for,
)
from app.domain.values import Centimetres

MAX_SIZES = 12
"""More than a size run, and far more than anyone types by hand."""


class InlineMeasurement(BaseModel):
    """One flat measurement, as it is written on a size chart."""

    model_config = ConfigDict(frozen=True)

    dimension: GarmentDimension
    value_cm: Centimetres


class InlineSize(BaseModel):
    """One size of a typed-in garment."""

    model_config = ConfigDict(frozen=True)

    size_label: str = Field(min_length=1, max_length=20)
    measurements: list[InlineMeasurement] = Field(min_length=1)

    @model_validator(mode="after")
    def _reject_duplicate_dimensions(self) -> InlineSize:
        seen: set[GarmentDimension] = set()
        duplicates = {
            m.dimension for m in self.measurements if m.dimension in seen or seen.add(m.dimension)  # type: ignore[func-returns-value]
        }
        if duplicates:
            names = ", ".join(sorted(d.value for d in duplicates))
            raise ValueError(f"duplicate measurements supplied for: {names}")
        return self


class InlineGarmentInput(BaseModel):
    """A garment described by the person holding it."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(default="Your garment", max_length=120)
    brand: str = Field(default="Not in the catalogue", max_length=120)
    garment_type: GarmentType
    sleeve_style: SleeveStyle = SleeveStyle.LONG
    leg_style: LegStyle | None = Field(
        default=None,
        description=(
            "How far down the leg the garment reaches. Omit it and the "
            "garment type decides, which is right almost always - shorts are "
            "short, jeans are long."
        ),
    )
    fabric: FabricChoice = Field(
        description=(
            "How stretchy the garment is, in the terms a shopper can answer. "
            "Maps to a preset fabric: a stated assumption about a class of "
            "cloth, not a measurement of this garment."
        )
    )
    sizes: list[InlineSize] = Field(min_length=1, max_length=MAX_SIZES)

    @model_validator(mode="after")
    def _reject_duplicate_size_labels(self) -> InlineGarmentInput:
        seen: set[str] = set()
        duplicates = {
            s.size_label for s in self.sizes if s.size_label in seen or seen.add(s.size_label)  # type: ignore[func-returns-value]
        }
        if duplicates:
            raise ValueError(f"duplicate size labels: {', '.join(sorted(duplicates))}")
        return self

    def to_domain(self, body_type: BodyType) -> Garment:
        """Build the in-memory garment. Nothing is written anywhere.

        ``body_type`` comes from the profile being compared against rather
        than from the request, because a garment the user is holding is by
        definition one they are considering for themselves - and taking it
        from the payload would let a client declare a mismatch that the fit
        route exists to refuse.
        """
        return Garment(
            brand=self.brand,
            name=self.name,
            garment_class=garment_class_of(self.garment_type),
            garment_type=self.garment_type,
            body_type=body_type,
            sleeve_style=self.sleeve_style,
            leg_style=self.leg_style or leg_style_of(self.garment_type),
            fabric=fabric_for(self.fabric),
            sizes=tuple(
                GarmentSize(
                    size_label=size.size_label,
                    dimensions={
                        m.dimension: GarmentMeasurement(
                            dimension=m.dimension,
                            value_cm=m.value_cm,
                            provenance=GarmentProvenance.USER_ENTERED,
                            note="Typed in by the user; not verified against the garment.",
                        )
                        for m in size.measurements
                    },
                )
                for size in self.sizes
            ),
        )
