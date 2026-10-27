"""The garment measurements that would fit this body, read off the ease bands.

Everything else in the fit engine runs forwards: here is a garment, here is a
body, how well do they go together. This module runs the same arithmetic
backwards. Given a body and a fit intent, what would the label on a garment
that fits have to say?

    ideal garment girth = body measurement + ease band
    flat measurement    = that girth / 2, for circumferences

Both steps are the engine's own, inverted:
:func:`app.domain.fit.config.band_for` supplies the band, and the halving
undoes the doubling :func:`app.domain.fit.engine.analyse_size` applies to
flat widths. That is the whole point of computing it here rather than in the
interface - a second implementation of the ease rules in TypeScript would be
one more thing that can quietly disagree with the recommendation sitting next
to it on screen.

Two honesty notes travel with the figures:

* **Stretch is not included.** The bands already differ by garment class, so a
  knit target is far closer to the body than a woven one. But a specific
  stretch fabric can also be *cut* under the bottom of its band and still be
  comfortable, because the engine credits it relief up to that bottom. No
  product is chosen here, so no fabric is known, and inventing a stretch
  figure to widen the range would be inventing a garment.

* **A range, not a number.** The band is a plateau: anywhere inside it scores
  full marks. Printing a single ideal figure would imply a precision the model
  does not have.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from app.domain.body import BodyProfile
from app.domain.enums import (
    BodyType,
    ComparisonType,
    FitIntent,
    GarmentClass,
    GarmentDimension,
    site_label,
)
from app.domain.fit.config import PAIRINGS, band_for


class GarmentTarget(BaseModel):
    """What one dimension of a well-fitting garment would measure."""

    model_config = ConfigDict(frozen=True)

    dimension: GarmentDimension
    label: str
    comparison: ComparisonType

    body_site: str
    body_label: str
    body_value_cm: float

    ease_min_cm: float
    ease_max_cm: float

    flat_min_cm: float
    flat_max_cm: float
    is_half_measure: bool
    """True when the published figure is half the girth - how chest, waist, hem
    and collar are measured on a size chart, lying flat."""

    weight: float
    is_critical: bool
    rationale: str


class MissingTarget(BaseModel):
    """A dimension that is scored for this garment class but cannot be targeted."""

    model_config = ConfigDict(frozen=True)

    dimension: GarmentDimension
    label: str
    body_site: str
    body_label: str
    reason: str


class GarmentTargets(BaseModel):
    """The whole set, for one body and one fit intent."""

    model_config = ConfigDict(frozen=True)

    body_type: BodyType
    fit_intent: FitIntent
    garment_class: GarmentClass
    targets: tuple[GarmentTarget, ...]
    missing: tuple[MissingTarget, ...]
    note: str


_NOTE = (
    "These are the measurements a garment of this kind would need for the fit "
    "you chose, derived from the same ease targets the size recommendation is "
    "scored against. Girths are shown as the flat half-measurement a size "
    "chart publishes. A range rather than a figure, because anywhere inside "
    "the range scores full marks. Stretch is not added: a specific stretch "
    "fabric can measure slightly under the lower figure and still fit, but "
    "that depends on the fabric, and no garment is chosen here."
)


def garment_targets(profile: BodyProfile, garment_class: GarmentClass) -> GarmentTargets:
    """Invert the ease bands into garment measurements for this body.

    Dimensions the garment class does not score are left out entirely, which
    is why a t-shirt target list has no collar row. Dimensions the class does
    score but the profile has no measurement for are reported in ``missing``,
    rather than omitted - "we have no waist for you" and "a t-shirt has no
    collar" are different statements, and collapsing them would hide a gap in
    the user's own data.
    """
    targets: list[GarmentTarget] = []
    missing: list[MissingTarget] = []

    for dimension, pairing in PAIRINGS.items():
        band = band_for(garment_class, dimension, profile.fit_intent, profile.body_type)
        if band is None:
            continue

        body_label = site_label(pairing.body_site, profile.body_type)
        measurement = profile.get(pairing.body_site)
        if measurement is None:
            missing.append(
                MissingTarget(
                    dimension=dimension,
                    label=pairing.label,
                    body_site=pairing.body_site.value,
                    body_label=body_label,
                    reason=(
                        f"no {body_label.lower()} measurement, so there is nothing "
                        f"to add the ease to"
                    ),
                )
            )
            continue

        halved = pairing.comparison is ComparisonType.CIRCUMFERENCE
        divisor = 2.0 if halved else 1.0
        body_value = measurement.value_cm

        targets.append(
            GarmentTarget(
                dimension=dimension,
                label=pairing.label,
                comparison=pairing.comparison,
                body_site=pairing.body_site.value,
                body_label=body_label,
                body_value_cm=body_value,
                ease_min_cm=band.ideal_min_cm,
                ease_max_cm=band.ideal_max_cm,
                flat_min_cm=(body_value + band.ideal_min_cm) / divisor,
                flat_max_cm=(body_value + band.ideal_max_cm) / divisor,
                is_half_measure=halved,
                weight=band.weight,
                is_critical=band.is_critical,
                rationale=band.rationale,
            )
        )

    return GarmentTargets(
        body_type=profile.body_type,
        fit_intent=profile.fit_intent,
        garment_class=garment_class,
        targets=tuple(targets),
        missing=tuple(missing),
        note=_NOTE,
    )
