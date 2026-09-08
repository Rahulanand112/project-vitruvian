"""The 3D garment: torso, collar and sleeve, built from measured dimensions.

Every part of the shell is anchored to a dimension the catalogue records. What
cannot be anchored is not drawn, and what is derived says so.

    dimension recorded          what it shapes
    --------------------------  -------------------------------------------
    chest / waist / hem width   the torso's girth at those levels
    shoulder width              the width of the torso's top ring
    body length                 where the hem sits down the body
    collar (neck width)         a ring at the neck opening
    sleeve length               how far the sleeve runs down the arm
    cuff width                  the sleeve's girth at the wrist

Two things this module deliberately does not do. It does not extrapolate the
torso above the shoulder or below the hem - a shirt has no fabric there. And
it does not simulate drape: between anchors the surface is interpolated, so a
side seam runs straight because that is what the measurements say and nothing
more.

Deformation is applied afterwards, in :mod:`app.domain.bodymodel.deformation`.
"""

from __future__ import annotations

import math

from pydantic import BaseModel, ConfigDict, Field

from app.domain.bodymodel.construction import Panel, Seam, build_seams, split_panels
from app.domain.bodymodel.surface import (
    GARMENT_SHAPE,
    SHOULDER_HEIGHT_FRACTION,
    GarmentDimensionInput,
    Surface,
    SurfaceRing,
    polygon_perimeter,
    scale_outline_to_girth,
    section_outline,
    shape_for,
)

__all__ = [
    "GarmentShell",
    "GarmentShellInput",
    "SleeveGeometry",
    "build_garment_shell",
]

# Torso levels that a garment girth can anchor to. Shoulder is absent on
# purpose: a shoulder measurement is a span across the top of the garment, not
# a circumference, so it sets the top ring's *width* instead (see below).
# Collar is absent for the same reason it always was - it is an opening around
# the neck, and interpolating it into the torso once painted a false
# intersection across the whole upper chest.
LEVEL_TO_GARMENT_DIMENSION: dict[str, str] = {
    "chest": "chest_width",
    "waist": "waist_width",
    "hip": "hem_width",
}

SHOULDER_SEAM_EASE_CM = 1.0
"""Depth added to the garment's shoulder ring over the body's.

Fabric sits on the shoulder rather than gripping it. One centimetre is a
modelling assumption, not a measurement; it only affects the depth of the top
ring, never a girth the fit engine reads.
"""

COLLAR_HEIGHT_FRACTION = 0.145
"""Where the collar ring sits - the same level as the body's neck section."""


class SleeveGeometry(BaseModel):
    """A sleeve as a stack of outlines running down the arm.

    The sleeve hangs from the shoulder point at the top of the torso and runs
    ``length_cm`` down the arm. Its girth at the shoulder end is derived, not
    measured (see :func:`build_garment_shell`); its girth at the cuff is
    measured whenever the catalogue records a cuff width.
    """

    model_config = ConfigDict(frozen=True)

    side: int = Field(description="+1 for the wearer's left arm, -1 for the right.")
    length_cm: float = Field(gt=0)
    upper_girth_cm: float = Field(gt=0)
    cuff_girth_cm: float = Field(gt=0)
    origin_x_cm: float = Field(description="Where the sleeve leaves the torso, from the axis.")
    origin_height_fraction: float
    rings: tuple[SurfaceRing, ...]
    cuff_is_measured: bool = Field(
        description="False when the cuff girth was derived rather than recorded."
    )

    @property
    def tapers(self) -> bool:
        return abs(self.cuff_girth_cm - self.upper_girth_cm) > 1e-6


class GarmentShell(BaseModel):
    """A garment in 3D: torso, and the parts the catalogue lets us add."""

    model_config = ConfigDict(frozen=True)

    torso: Surface
    collar: SurfaceRing | None = None
    sleeves: tuple[SleeveGeometry, ...] = ()
    hem_height_fraction: float
    notes: tuple[str, ...] = ()
    panels: tuple[Panel, ...] = ()
    seams: tuple[Seam, ...] = ()

    @property
    def has_sleeves(self) -> bool:
        return len(self.sleeves) > 0


class GarmentShellInput(BaseModel):
    """Everything the catalogue knows about one size, in comparable units."""

    model_config = ConfigDict(frozen=True)

    girths: list[GarmentDimensionInput] = Field(default_factory=list)
    shoulder_width_cm: float | None = None
    body_length_cm: float | None = None
    sleeve_length_cm: float | None = None
    collar_girth_cm: float | None = None
    cuff_girth_cm: float | None = None


def build_garment_shell(
    body: Surface,
    spec: GarmentShellInput,
    *,
    body_upper_arm_girth_cm: float | None = None,
) -> GarmentShell:
    """Build the garment's 3D geometry against a body surface.

    The torso runs from the shoulder (when a shoulder width is recorded) or
    from the highest measured girth otherwise, down to the hem implied by the
    garment's body length. Levels the garment does not measure are
    interpolated between the ones it does.
    """
    notes: list[str] = []
    by_dimension = {d.dimension: d.equivalent_girth_cm for d in spec.girths}

    anchors: list[tuple[float, float]] = []
    for ring in body.rings:
        dimension = LEVEL_TO_GARMENT_DIMENSION.get(ring.label.lower())
        if dimension and dimension in by_dimension:
            anchors.append((ring.height_fraction, by_dimension[dimension]))

    if len(anchors) < 2:
        raise ValueError(
            f"a garment surface needs at least two measured levels; got {len(anchors)}"
        )
    anchors.sort(key=lambda a: a[0])

    top_anchor, bottom_anchor = anchors[0][0], anchors[-1][0]

    # --- the top of the torso --------------------------------------------
    #
    # A shoulder width is a span, not a girth, so it cannot join `anchors`.
    # It sets the width of a ring built directly from a width and a depth;
    # that ring's girth is then whatever its own outline measures.
    shoulder_ring: SurfaceRing | None = None
    body_shoulder = body.ring("shoulder")
    if spec.shoulder_width_cm and body_shoulder is not None:
        depth = body_shoulder.depth_cm + SHOULDER_SEAM_EASE_CM
        # The shoulder ring keeps the *body's* section profile rather than
        # relaxing towards the rounder garment one. Fabric is supported by the
        # shoulder line and follows it; it does not hang free there the way it
        # does over the torso. Using the rounder profile here also produced a
        # false intersection: the body's shoulder section is flatter-sided
        # (exponent 2.5) than the garment's (2.1), so its corners projected
        # through a garment ring that was wider and deeper at every axis.
        outline = section_outline(
            spec.shoulder_width_cm, depth, shape_for("shoulder"), body.angles
        )
        shoulder_ring = SurfaceRing(
            label="Shoulder",
            site=None,
            height_fraction=body_shoulder.height_fraction,
            girth_cm=polygon_perimeter(outline),
            width_cm=spec.shoulder_width_cm,
            depth_cm=depth,
            origin="measured",
            points=outline,
        )
        anchors.insert(0, (shoulder_ring.height_fraction, shoulder_ring.girth_cm))
        top_anchor = shoulder_ring.height_fraction
    elif spec.shoulder_width_cm:
        notes.append("No shoulder ring: the body surface has no shoulder level to place it on.")

    # --- the bottom of the torso -----------------------------------------
    #
    # Body length is measured from the high point of the shoulder downwards,
    # so it converts straight into a height fraction.
    hem_height = bottom_anchor
    if spec.body_length_cm and body.height_cm > 0:
        implied = SHOULDER_HEIGHT_FRACTION + spec.body_length_cm / body.height_cm
        hem_height = min(1.0, implied)
        if hem_height < bottom_anchor:
            notes.append(
                f"Body length {spec.body_length_cm:.0f} cm places the hem above the "
                f"lowest measured girth; the hem is drawn at the measured level instead."
            )
            hem_height = bottom_anchor

    def girth_at(height: float) -> float | None:
        if height < top_anchor - 1e-9 or height > hem_height + 1e-9:
            return None
        if height >= anchors[-1][0]:
            # Below the lowest measured girth the garment keeps that girth: a
            # shirt's hem does not taper further, and inventing a taper would
            # be geometry with nothing behind it.
            return anchors[-1][1]
        for index in range(len(anchors) - 1):
            h0, g0 = anchors[index]
            h1, g1 = anchors[index + 1]
            if h0 <= height <= h1:
                if h1 == h0:
                    return g0
                t = (height - h0) / (h1 - h0)
                return g0 + t * (g1 - g0)
        return anchors[-1][1]

    # --- torso rings ------------------------------------------------------
    heights: list[tuple[float, SurfaceRing | None]] = [
        (ring.height_fraction, ring) for ring in body.rings
    ]
    if hem_height > body.rings[-1].height_fraction:
        # Extra levels so the skirt of the garment below the last body level
        # is drawn rather than stopping short.
        last = body.rings[-1].height_fraction
        for step in range(1, 4):
            heights.append((last + (hem_height - last) * step / 3.0, None))
    heights.sort(key=lambda h: h[0])

    rings: list[SurfaceRing] = []
    for height, body_ring in heights:
        if shoulder_ring is not None and abs(height - shoulder_ring.height_fraction) < 1e-9:
            rings.append(shoulder_ring)
            continue

        girth = girth_at(height)
        if girth is None:
            continue

        reference = body_ring or body.rings[-1]
        ratio = reference.depth_cm / reference.width_cm
        relaxed = ratio + (1.0 - ratio) * 0.25
        raw = section_outline(1.0, relaxed, GARMENT_SHAPE, body.angles)
        scaled = scale_outline_to_girth(raw, girth)
        xs = [p[0] for p in scaled]
        zs = [p[1] for p in scaled]
        rings.append(
            SurfaceRing(
                label=body_ring.label if body_ring else f"below-hip-{height:.3f}",
                site=body_ring.site if body_ring else None,
                height_fraction=height,
                girth_cm=girth,
                width_cm=max(xs) - min(xs),
                depth_cm=max(zs) - min(zs),
                origin="measured" if body_ring and body_ring.site else "interpolated",
                points=scaled,
            )
        )

    torso = Surface(height_cm=body.height_cm, rings=tuple(rings), angles=body.angles)

    # --- collar -----------------------------------------------------------
    collar: SurfaceRing | None = None
    if spec.collar_girth_cm:
        neck = body.ring("neck")
        height = neck.height_fraction if neck else COLLAR_HEIGHT_FRACTION
        ratio = (neck.depth_cm / neck.width_cm) if neck else 0.95
        raw = section_outline(1.0, ratio, shape_for("neck"), body.angles)
        outline = scale_outline_to_girth(raw, spec.collar_girth_cm)
        xs = [p[0] for p in outline]
        zs = [p[1] for p in outline]
        collar = SurfaceRing(
            label="collar",
            site=None,
            height_fraction=height,
            girth_cm=spec.collar_girth_cm,
            width_cm=max(xs) - min(xs),
            depth_cm=max(zs) - min(zs),
            origin="measured",
            points=outline,
        )

    # --- sleeves ----------------------------------------------------------
    sleeves: tuple[SleeveGeometry, ...] = ()
    if spec.sleeve_length_cm and shoulder_ring is not None:
        upper, cuff, measured_cuff, sleeve_note = _sleeve_girths(
            spec, by_dimension, body, body_upper_arm_girth_cm
        )
        if sleeve_note:
            notes.append(sleeve_note)
        if upper is not None and cuff is not None:
            sleeves = tuple(
                _build_sleeve(
                    side=side,
                    spec=spec,
                    body=body,
                    shoulder_ring=shoulder_ring,
                    upper_girth_cm=upper,
                    cuff_girth_cm=cuff,
                    cuff_is_measured=measured_cuff,
                )
                for side in (1, -1)
            )
    elif spec.sleeve_length_cm:
        notes.append("No sleeve drawn: a sleeve needs a shoulder width to hang from.")

    return GarmentShell(
        torso=torso,
        collar=collar,
        sleeves=sleeves,
        hem_height_fraction=hem_height,
        notes=tuple(notes),
        panels=split_panels(torso),
        seams=build_seams(
            torso,
            collar=collar,
            sleeve_origins=tuple(
                (s.side, s.origin_x_cm, s.origin_height_fraction, s.rings[0].points)
                for s in sleeves
            ),
            has_shoulder_measurement=shoulder_ring is not None,
            has_body_length=spec.body_length_cm is not None,
        ),
    )


def _sleeve_girths(
    spec: GarmentShellInput,
    by_dimension: dict[str, float],
    body: Surface,
    body_upper_arm_girth_cm: float | None,
) -> tuple[float | None, float | None, bool, str]:
    """Girth at the top and bottom of the sleeve.

    The cuff is measured when the catalogue records a cuff width. The upper
    sleeve is **derived**: no garment dimension describes a bicep
    circumference, so it is the wearer's own upper-arm girth scaled by the
    room the garment allows at the chest. A shirt cut 16% larger than the
    chest gets a sleeve 16% larger than the arm. That is one stated
    assumption over two measured quantities, which is as close to the
    catalogue as this can get.
    """
    if body_upper_arm_girth_cm is None or body_upper_arm_girth_cm <= 0:
        return None, None, False, (
            "No sleeve drawn: it would need the wearer's upper-arm girth, which "
            "this profile does not have."
        )

    body_chest = body.ring("chest")
    garment_chest = by_dimension.get("chest_width")
    if body_chest is None or not garment_chest:
        return None, None, False, "No sleeve drawn: the chest ease it scales from is unknown."

    ease_ratio = garment_chest / body_chest.girth_cm
    upper = body_upper_arm_girth_cm * ease_ratio

    if spec.cuff_girth_cm:
        return upper, spec.cuff_girth_cm, True, ""

    # No cuff width recorded, so the sleeve is drawn straight. Inventing a
    # taper would be geometry the catalogue does not support.
    return upper, upper, False, (
        "Sleeve drawn without taper: this size records no cuff width."
    )


def _build_sleeve(
    *,
    side: int,
    spec: GarmentShellInput,
    body: Surface,
    shoulder_ring: SurfaceRing,
    upper_girth_cm: float,
    cuff_girth_cm: float,
    cuff_is_measured: bool,
    steps: int = 6,
) -> SleeveGeometry:
    """A tapered tube of outlines running down one arm."""
    assert spec.sleeve_length_cm is not None

    origin_x = side * (shoulder_ring.width_cm / 2.0)
    length_fraction = spec.sleeve_length_cm / body.height_cm

    rings: list[SurfaceRing] = []
    for step in range(steps + 1):
        t = step / steps
        girth = upper_girth_cm + t * (cuff_girth_cm - upper_girth_cm)
        raw = section_outline(1.0, 1.0, GARMENT_SHAPE, body.angles)
        outline = scale_outline_to_girth(raw, girth)
        xs = [p[0] for p in outline]
        zs = [p[1] for p in outline]
        rings.append(
            SurfaceRing(
                label=f"sleeve-{step}",
                site=None,
                height_fraction=shoulder_ring.height_fraction + length_fraction * t,
                girth_cm=girth,
                width_cm=max(xs) - min(xs),
                depth_cm=max(zs) - min(zs),
                origin="interpolated" if 0 < step < steps else "measured",
                points=outline,
            )
        )

    return SleeveGeometry(
        side=side,
        length_cm=spec.sleeve_length_cm,
        upper_girth_cm=upper_girth_cm,
        cuff_girth_cm=cuff_girth_cm,
        origin_x_cm=origin_x,
        origin_height_fraction=shoulder_ring.height_fraction,
        rings=tuple(rings),
        cuff_is_measured=cuff_is_measured,
    )


def sleeve_clearance_cm(sleeve: SleeveGeometry, upper_arm_girth_cm: float) -> float:
    """Radial gap between the sleeve's upper end and the wearer's arm."""
    return (sleeve.upper_girth_cm - upper_arm_girth_cm) / (2.0 * math.pi)


class SleeveContact(BaseModel):
    """Where a sleeve sits against the arm, and how deeply it is set in.

    Two different questions. Whether the sleeve is too narrow for the arm
    inside it is a fit problem. How far it laps over the torso is *not* a
    problem at all - that overlap is the armhole, and a set-in sleeve always
    has one. An earlier version reported any overlap as a fault and duly
    flagged every size of a well-fitting shirt.
    """

    model_config = ConfigDict(frozen=True)

    side: int
    arm_clearance_cm: float = Field(
        description="Radial gap between the sleeve and the wearer's upper arm."
    )
    grips_arm: bool = Field(description="Whether the sleeve is tighter than the arm.")
    armhole_overlap_cm: float = Field(
        default=0.0,
        ge=0.0,
        description=(
            "How far the sleeve laps over the torso at the shoulder. This is the "
            "armhole join, expected on any set-in sleeve, not a defect."
        ),
    )
    crosses_axis: bool = Field(
        default=False,
        description=(
            "The one genuine construction fault this can detect: the sleeve "
            "reaches past the body's centre line, so the two sleeves would "
            "occupy the same space."
        ),
    )


def sleeve_contacts(
    shell: GarmentShell,
    body_upper_arm_girth_cm: float | None,
) -> tuple[SleeveContact, ...]:
    """Check each sleeve against the arm inside it and the torso beside it.

    The torso test is lateral rather than a full mesh intersection: both parts
    are surfaces of revolution about parallel axes, so their relationship at a
    given height is settled by comparing extents. Calling this general
    collision detection would overstate what is computed - it answers how far
    the sleeve laps the body and whether it has crossed the centre line, and
    nothing else.
    """
    if not shell.sleeves:
        return ()

    contacts: list[SleeveContact] = []
    for sleeve in shell.sleeves:
        clearance = (
            sleeve_clearance_cm(sleeve, body_upper_arm_girth_cm)
            if body_upper_arm_girth_cm
            else 0.0
        )

        # The torso ring at the height the sleeve leaves the body.
        nearest = min(
            shell.torso.rings,
            key=lambda r: abs(r.height_fraction - sleeve.origin_height_fraction),
        )
        torso_edge = max(abs(x) for x, _ in nearest.points)
        sleeve_inner = abs(sleeve.origin_x_cm) - max(abs(x) for x, _ in sleeve.rings[0].points)

        contacts.append(
            SleeveContact(
                side=sleeve.side,
                arm_clearance_cm=clearance,
                grips_arm=bool(body_upper_arm_girth_cm) and clearance < 0.0,
                armhole_overlap_cm=max(0.0, torso_edge - sleeve_inner),
                # Signed: the sleeve's inner edge has passed the body axis.
                crosses_axis=(sleeve_inner * sleeve.side) < 0.0
                if sleeve.side > 0
                else (sleeve_inner * -sleeve.side) < 0.0,
            )
        )
    return tuple(contacts)
