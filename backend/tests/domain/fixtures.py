"""Deterministic fixtures for fit-engine tests.

The reference body is a 175 cm adult male with unremarkable proportions, and
the reference shirt is sized so that L is the correct answer. Both are stated
as plain numbers here so a test failure can be reasoned about by hand.
"""

from __future__ import annotations

from app.domain.body import BodyMeasurement, BodyProfile
from app.domain.enums import (
    BodySite,
    BodyType,
    FitIntent,
    GarmentClass,
    GarmentDimension,
    GarmentProvenance,
    MeasurementSource,
    SleeveStyle,
)
from app.domain.garment import Fabric, Garment, GarmentMeasurement, GarmentSize

# --- Body -----------------------------------------------------------------

REFERENCE_BODY_CM: dict[BodySite, float] = {
    BodySite.HEIGHT: 175.0,
    BodySite.CHEST_GIRTH: 100.0,
    BodySite.WAIST_GIRTH: 88.0,
    BodySite.HIP_GIRTH: 98.0,
    BodySite.SHOULDER_WIDTH: 46.0,  # across the back
    BodySite.NECK_GIRTH: 39.0,
    BodySite.SLEEVE_LENGTH: 62.0,
    BodySite.OUTSEAM_TO_HIP: 55.0,  # shoulder line to hip circumference level
    BodySite.UPPER_ARM_GIRTH: 32.0,
}


FEMALE_REFERENCE_BODY_CM: dict[BodySite, float] = {
    BodySite.HEIGHT: 165.0,
    BodySite.CHEST_GIRTH: 90.0,   # bust
    BodySite.WAIST_GIRTH: 72.0,
    BodySite.HIP_GIRTH: 98.0,     # the fullest trunk level, unlike the male body
    BodySite.SHOULDER_WIDTH: 39.0,
    BodySite.NECK_GIRTH: 33.0,
    BodySite.SLEEVE_LENGTH: 57.0,
    BodySite.OUTSEAM_TO_HIP: 52.0,
    BodySite.UPPER_ARM_GIRTH: 27.0,
}
"""A 165 cm adult female with an hourglass-ish waist-to-hip relationship.

Chosen so the hip exceeds the bust, which is the structural difference from
the male reference body and the thing most likely to break an assumption that
the chest is the widest trunk level.
"""


def body_profile(
    overrides: dict[BodySite, float] | None = None,
    *,
    label: str = "Reference body",
    intent: FitIntent = FitIntent.REGULAR,
    confidence: float = 0.8,
    source: MeasurementSource = MeasurementSource.ESTIMATED,
    only: set[BodySite] | None = None,
    body_type: BodyType = BodyType.MALE,
) -> BodyProfile:
    """Build a body profile, optionally overriding or restricting measurements."""
    base = REFERENCE_BODY_CM if body_type is BodyType.MALE else FEMALE_REFERENCE_BODY_CM
    values = {**base, **(overrides or {})}
    if only is not None:
        values = {site: v for site, v in values.items() if site in only}

    measurements = {
        site: BodyMeasurement(
            site=site,
            value_cm=value,
            source=source,
            confidence=confidence,
            method="test fixture",
        )
        for site, value in values.items()
    }
    return BodyProfile(
        label=label,
        height_cm=values.get(BodySite.HEIGHT, 175.0),
        body_type=body_type,
        fit_intent=intent,
        measurements=measurements,
    )


def female_profile(**kwargs: object) -> BodyProfile:
    """The female reference body, for tests that need one by name."""
    kwargs.setdefault("label", "Female reference body")
    return body_profile(body_type=BodyType.FEMALE, **kwargs)  # type: ignore[arg-type]


# --- Garments -------------------------------------------------------------

RIGID_COTTON = Fabric(
    name="Cotton poplin",
    composition={"cotton": 100.0},
    stretch_pct=0.02,
    usable_stretch_fraction=0.5,
    is_knit=False,
    source_note="test fixture",
)

STRETCH_JERSEY = Fabric(
    name="Cotton-elastane jersey",
    composition={"cotton": 95.0, "elastane": 5.0},
    stretch_pct=0.25,
    usable_stretch_fraction=0.5,
    is_knit=True,
    source_note="test fixture",
)


def _size(
    label: str,
    values: dict[GarmentDimension, float],
    provenance: GarmentProvenance = GarmentProvenance.PHYSICALLY_MEASURED,
) -> GarmentSize:
    return GarmentSize(
        size_label=label,
        dimensions={
            dimension: GarmentMeasurement(
                dimension=dimension, value_cm=value, provenance=provenance
            )
            for dimension, value in values.items()
        },
    )


GD = GarmentDimension

# Flat measurements. Widths are half-circumferences, as garments are measured.
# Sized so that L sits inside every ease band for the reference body.
WOVEN_SHIRT_SIZES: dict[str, dict[GarmentDimension, float]] = {
    "S": {
        GD.CHEST_WIDTH: 52.0,
        GD.WAIST_WIDTH: 49.0,
        GD.HEM_WIDTH: 51.0,
        GD.SHOULDER_WIDTH: 43.0,
        GD.SLEEVE_LENGTH: 60.0,
        GD.BODY_LENGTH: 70.0,
        GD.NECK_WIDTH: 19.0,
    },
    "M": {
        GD.CHEST_WIDTH: 55.0,
        GD.WAIST_WIDTH: 52.0,
        GD.HEM_WIDTH: 54.0,
        GD.SHOULDER_WIDTH: 44.5,
        GD.SLEEVE_LENGTH: 61.0,
        GD.BODY_LENGTH: 73.0,
        GD.NECK_WIDTH: 20.0,
    },
    "L": {
        GD.CHEST_WIDTH: 58.0,
        GD.WAIST_WIDTH: 55.0,
        GD.HEM_WIDTH: 57.0,
        GD.SHOULDER_WIDTH: 46.5,
        GD.SLEEVE_LENGTH: 63.0,
        GD.BODY_LENGTH: 76.0,
        GD.NECK_WIDTH: 20.5,
    },
    "XL": {
        GD.CHEST_WIDTH: 63.0,
        GD.WAIST_WIDTH: 58.0,
        GD.HEM_WIDTH: 60.0,
        GD.SHOULDER_WIDTH: 50.0,
        GD.SLEEVE_LENGTH: 65.0,
        GD.BODY_LENGTH: 79.0,
        GD.NECK_WIDTH: 21.0,
    },
}


def woven_shirt(
    sizes: dict[str, dict[GarmentDimension, float]] | None = None,
    *,
    fabric: Fabric = RIGID_COTTON,
    brand: str = "TestBrand",
    name: str = "Reference Shirt",
) -> Garment:
    return Garment(
        brand=brand,
        name=name,
        garment_class=GarmentClass.WOVEN_SHIRT,
        sleeve_style=SleeveStyle.LONG,
        fabric=fabric,
        sizes=tuple(_size(label, values) for label, values in (sizes or WOVEN_SHIRT_SIZES).items()),
    )


KNIT_TEE_SIZES: dict[str, dict[GarmentDimension, float]] = {
    "M": {
        GD.CHEST_WIDTH: 52.0,
        GD.WAIST_WIDTH: 50.0,
        GD.HEM_WIDTH: 51.0,
        GD.SHOULDER_WIDTH: 45.5,
        GD.BODY_LENGTH: 72.0,
        GD.CUFF_WIDTH: 19.0,
    },
    "L": {
        GD.CHEST_WIDTH: 55.0,
        GD.WAIST_WIDTH: 53.0,
        GD.HEM_WIDTH: 54.0,
        GD.SHOULDER_WIDTH: 47.0,
        GD.BODY_LENGTH: 75.0,
        GD.CUFF_WIDTH: 20.5,
    },
}


def knit_tee(fabric: Fabric = STRETCH_JERSEY) -> Garment:
    return Garment(
        brand="TestBrand",
        name="Reference Tee",
        garment_class=GarmentClass.KNIT_TOP,
        sleeve_style=SleeveStyle.SHORT,
        fabric=fabric,
        sizes=tuple(_size(label, values) for label, values in KNIT_TEE_SIZES.items()),
    )
