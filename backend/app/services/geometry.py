"""Building clearance information for a fit analysis.

The fit engine accepts clearance but does not compute it: doing so would tie
a module of pure arithmetic to the body-surface model. This service closes
that gap for callers that have a profile and want the spatial detail, and it
fails soft throughout - a profile too sparse to build a surface from still
gets a complete fit analysis, just without the geometry.
"""

from __future__ import annotations

from app.domain.body import BodyProfile
from app.domain.bodymodel.cross_section import model_from_profile
from app.domain.bodymodel.surface import (
    GarmentDimensionInput,
    build_body_surface,
    build_garment_surface,
    clearance_between,
)
from app.domain.enums import ComparisonType
from app.domain.fit.config import PAIRINGS
from app.domain.fit.engine import ClearanceLookup
from app.domain.fit.geometry import summarise_clearance
from app.domain.fit.trace import ClearanceSummary
from app.domain.garment import GarmentSize


def garment_girths(size: GarmentSize) -> list[GarmentDimensionInput]:
    """The size's circumference dimensions, as the girths they imply.

    Flat widths describe half a circumference. This is the same doubling the
    fit engine applies, kept in step deliberately: if the two disagreed, the
    picture and the numbers would describe different garments.
    """
    girths: list[GarmentDimensionInput] = []
    for dimension, measurement in size.dimensions.items():
        pairing = PAIRINGS.get(dimension)
        if pairing is None or pairing.comparison is not ComparisonType.CIRCUMFERENCE:
            continue
        girths.append(
            GarmentDimensionInput(
                dimension=dimension.value,
                equivalent_girth_cm=measurement.value_cm * 2.0,
            )
        )
    return girths


def clearance_lookup(profile: BodyProfile) -> ClearanceLookup | None:
    """A per-size clearance summariser, or ``None`` if geometry is unavailable.

    The body surface is built once and shared across every size, so analysing
    a five-size garment costs one body surface and five garment shells rather
    than ten surfaces.
    """
    try:
        body = build_body_surface(model_from_profile(profile))
    except ValueError:
        return None

    def lookup(size: GarmentSize) -> ClearanceSummary | None:
        girths = garment_girths(size)
        if not girths:
            return None
        try:
            shell = build_garment_surface(body, girths)
        except ValueError:
            return None
        return summarise_clearance(clearance_between(body, shell))

    return lookup
