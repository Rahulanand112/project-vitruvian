"""Building the garment geometry a request needs.

**This is the single pipeline.** Both the surface endpoint (which the 3D view
draws) and the fit endpoint (which the panel reports) call
:func:`dressed_body`, so the geometry behind the picture and the geometry
behind the numbers are the same objects, built once, from the same inputs.

They did not always share it. The surface route honoured the cross-sections a
capture measured while the fit route rebuilt the body from the profile alone;
the two then disagreed about the same body by up to 0.45 cm on a deep-chested
subject, which is visible at the one decimal place the interface prints. There
is now one constructor and one pipeline, and a test asserts the two routes
return identical clearance.

The order matters and is fixed:

    body measurements -> body surface
    garment measurements -> garment shell (torso, collar, sleeves)
    material properties -> deformation
    body + deformed shell -> clearance field
"""

from __future__ import annotations

from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict

from app.domain.body import BodyProfile
from app.domain.bodymodel.cross_section import (
    BodyModel,
    CrossSection,
    model_from_measured_sections,
    model_from_profile,
)
from app.domain.bodymodel.deformation import (
    DeformationReport,
    deform_garment_to_body,
)
from app.domain.bodymodel.garment_shell import (
    GarmentShell,
    GarmentShellInput,
    build_garment_shell,
)
from app.domain.bodymodel.surface import (
    ClearanceField,
    GarmentDimensionInput,
    Surface,
    build_body_surface,
    clearance_between,
)
from app.domain.enums import BodySite, ComparisonType, GarmentDimension
from app.domain.fit.config import PAIRINGS
from app.domain.fit.engine import ClearanceLookup
from app.domain.fit.geometry import summarise_clearance
from app.domain.fit.heatmap import FitHeatmap, classify_fit_surface
from app.domain.fit.material import stretch_capability_cm
from app.domain.fit.trace import ClearanceSummary
from app.domain.garment import Garment, GarmentSize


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


def shell_input_for(size: GarmentSize) -> GarmentShellInput:
    """Everything the catalogue records about one size, in comparable units.

    Widths that describe half a circumference are doubled; spans and lengths
    are passed through as they are measured. Anything the size does not record
    stays ``None``, and the shell simply does not draw that part.
    """

    def value(dimension: GarmentDimension) -> float | None:
        measurement = size.get(dimension)
        return measurement.value_cm if measurement else None

    # Collar and cuff are flat widths describing half a circumference, exactly
    # like chest and waist, so they come through the same doubling rather than
    # being read raw. Taking them from `garment_girths` keeps one conversion in
    # the codebase instead of two that could drift.
    girths = garment_girths(size)
    by_dimension = {g.dimension: g.equivalent_girth_cm for g in girths}

    return GarmentShellInput(
        girths=girths,
        shoulder_width_cm=value(GarmentDimension.SHOULDER_WIDTH),
        body_length_cm=value(GarmentDimension.BODY_LENGTH),
        sleeve_length_cm=value(GarmentDimension.SLEEVE_LENGTH),
        collar_girth_cm=by_dimension.get(GarmentDimension.NECK_WIDTH.value),
        cuff_girth_cm=by_dimension.get(GarmentDimension.CUFF_WIDTH.value),
    )


def body_model_for(
    profile: BodyProfile, measured_sections: Sequence[CrossSection] = ()
) -> BodyModel:
    """The one place a body model is built from a request."""
    return (
        model_from_measured_sections(profile, tuple(measured_sections))
        if measured_sections
        else model_from_profile(profile)
    )


class DressedBody(BaseModel):
    """A body, a garment on it, and the measured relationship between them."""

    model_config = ConfigDict(frozen=True)

    body: Surface
    shell: GarmentShell
    clearance: ClearanceField
    deformation: DeformationReport
    heatmap: FitHeatmap | None = None
    """Per-vertex fit states, classified against the fit engine's own bands.

    Built here rather than in the renderer so there is exactly one place the
    picture's meaning is decided. ``None`` when no level of this body has a
    band - a garment recording nothing the engine scores.
    """


def dressed_body(
    body: Surface,
    garment: Garment,
    size: GarmentSize,
    *,
    upper_arm_girth_cm: float | None = None,
    profile: BodyProfile | None = None,
) -> DressedBody | None:
    """Build the garment on the body, deform it, and measure the gap.

    Returns ``None`` when the size records too few girths to build a shell
    from - a garment that cannot be drawn still gets a complete fit analysis,
    just without geometry.
    """
    spec = shell_input_for(size)
    if not spec.girths:
        return None

    try:
        shell = build_garment_shell(
            body, spec, body_upper_arm_girth_cm=upper_arm_girth_cm
        )
    except ValueError:
        return None

    # The same capability function the score uses, so one material model
    # drives both the arithmetic and the geometry.
    def budget(body_girth_cm: float) -> float:
        return stretch_capability_cm(body_girth_cm, garment.fabric, ComparisonType.CIRCUMFERENCE)

    torso, report = deform_garment_to_body(
        body,
        shell.torso,
        stretch_budget_for=budget,
        fabric_name=garment.fabric.name,
        effective_stretch=garment.fabric.effective_stretch,
        recovery=garment.fabric.recovery,
        stiffness=garment.fabric.stiffness,
        warp_stretch_ratio=garment.fabric.warp_stretch_ratio,
        garment_length_cm=spec.body_length_cm or 0.0,
    )

    # Ride-up shortens the garment, so the hem is reported where the fabric
    # would actually sit rather than where the tape says the garment is long.
    # The rings themselves are left alone: they are the garment's measured
    # outlines, and a derived lift must not overwrite a measurement.
    hem = shell.hem_height_fraction
    if report.ride_up_cm > 0 and body.height_cm > 0:
        hem = max(
            shell.torso.rings[0].height_fraction,
            hem - report.ride_up_cm / body.height_cm,
        )
    deformed = shell.model_copy(update={"torso": torso, "hem_height_fraction": hem})

    as_worn = clearance_between(body, torso)

    # The heatmap needs a second clearance field - against the garment as
    # measured rather than as worn - and the fit analysis does not need the
    # heatmap at all. Building it for every size of every garment cost the
    # analysis endpoint a quarter of its time for an answer nobody read, so it
    # is computed only where it is rendered.
    heatmap = None
    if profile is not None:
        heatmap = classify_fit_surface(
            body,
            shell.torso,
            # As measured: what the band judges. A garment narrower than the
            # body is tight, and that it can be stretched on is what the
            # relief term expresses, exactly as the engine expresses it.
            clearance_between(body, shell.torso),
            # As worn: what is rendered, and the only thing that can say a
            # shell could not be brought onto the body at all.
            as_worn,
            report,
            garment,
            size,
            profile,
        )

    return DressedBody(
        body=body,
        shell=deformed,
        clearance=as_worn,
        deformation=report,
        heatmap=heatmap,
    )


def clearance_lookup(
    profile: BodyProfile,
    garment: Garment,
    measured_sections: Sequence[CrossSection] = (),
) -> ClearanceLookup | None:
    """A per-size clearance summariser, or ``None`` if geometry is unavailable.

    The body surface is built once and shared across every size, so analysing
    a five-size garment costs one body surface and five garment shells rather
    than ten surfaces.
    """
    try:
        body = build_body_surface(body_model_for(profile, measured_sections))
    except ValueError:
        return None

    def lookup(size: GarmentSize) -> ClearanceSummary | None:
        # No profile, so no heatmap: this path only needs the clearance
        # summary that travels with the fit trace.
        dressed = dressed_body(
            body, garment, size, upper_arm_girth_cm=upper_arm_girth_of(profile)
        )
        if dressed is None:
            return None
        return summarise_clearance(dressed.clearance, dressed.deformation)

    return lookup


def upper_arm_girth_of(profile: BodyProfile) -> float | None:
    """The wearer's upper-arm girth, if the profile carries one.

    The sleeve needs it: no garment dimension describes a bicep
    circumference, so the sleeve's upper girth is derived from the arm it has
    to go around. Without it no sleeve is drawn, which is the honest outcome.
    """
    measurement = profile.get(BodySite.UPPER_ARM_GIRTH)
    return measurement.value_cm if measurement else None
