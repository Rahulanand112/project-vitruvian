"""Body and garment surfaces, and the clearance between them.

This module upgrades the cross-section model from a stack of pure ellipses to
a stack of **asymmetric superelliptical outlines**, and adds the geometric
relationship the earlier version lacked: a measured, per-angle clearance field
between the body surface and the garment surface.

Three things changed and why:

**Sections are superellipses, not ellipses.** A trunk is not an ellipse. Its
sides are flatter than an ellipse's and its waist is closer to a rounded
rectangle. A superellipse exponent recovers that with one parameter.

**Sections are front/back asymmetric.** A chest protrudes forward; a seat
protrudes backward; a back is flatter than a front. One ratio per section
splits the depth about the body's central axis.

**Every outline is still held to its measured girth.** Whatever shape is used,
the outline is scaled until its perimeter equals the measurement it came from.
This is the constraint that keeps a richer body *measurable* - the appearance
improves, the numbers do not drift.

Nothing here simulates cloth. The garment surface is geometry derived from
garment measurements, and the clearance field is a distance between two
surfaces. Both are stated that way throughout.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import pairwise
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.domain.bodymodel.cross_section import BodyModel, CrossSection

__all__ = [
    "BodyModel",
    "ClearanceField",
    "ClearanceRing",
    "CrossSection",
    "GarmentDimensionInput",
    "SectionShape",
    "Surface",
    "SurfaceRing",
    "build_body_surface",
    "build_garment_surface",
    "clearance_between",
]
from app.domain.enums import BodySite
from app.domain.measurement.geometry import superellipse_point

SectionOrigin = Literal["measured", "derived", "interpolated"]

DEFAULT_ANGLES = 64
"""Angular resolution of a sampled outline.

Enough to render smoothly and to locate a tight region to within about six
degrees, while keeping a whole clearance field under a few thousand floats.
"""


# ---------------------------------------------------------------------------
# Shape parameters
#
# These are MODELLING ASSUMPTIONS about human trunk geometry, not measured
# values. They are gathered here, with the reasoning attached, because they are
# exactly what a future validation study against real cross-sections would
# correct. None of them changes a girth: they redistribute a fixed perimeter
# into a more plausible outline.
# ---------------------------------------------------------------------------


class SectionShape(BaseModel):
    """How a cross-section's fixed perimeter is distributed into an outline."""

    model_config = ConfigDict(frozen=True)

    exponent: float = Field(
        default=2.0,
        ge=1.5,
        le=4.0,
        description="Superellipse exponent. 2.0 is an ellipse; higher is flatter-sided.",
    )
    front_ratio: float = Field(
        default=0.5,
        ge=0.25,
        le=0.75,
        description="Share of the section's depth lying in front of the body axis.",
    )
    rationale: str = ""


SHAPES: dict[str, SectionShape] = {
    "neck": SectionShape(
        exponent=2.0,
        front_ratio=0.50,
        rationale="A neck is close to circular; an ellipse is already a good model.",
    ),
    "shoulder": SectionShape(
        exponent=2.5,
        front_ratio=0.50,
        rationale=(
            "The shoulder line is broad and flat across, so the section is "
            "markedly flatter-sided than an ellipse."
        ),
    ),
    "chest": SectionShape(
        exponent=2.3,
        front_ratio=0.56,
        rationale=(
            "The chest projects forward of the spine while the back is comparatively "
            "flat, so more of the depth sits in front."
        ),
    ),
    "underbust": SectionShape(
        exponent=2.35,
        front_ratio=0.54,
        rationale=("Below the chest the section narrows and the forward projection reduces."),
    ),
    "waist": SectionShape(
        exponent=2.5,
        front_ratio=0.52,
        rationale=(
            "The narrowest and flattest-sided trunk section, closest to a rounded rectangle."
        ),
    ),
    "abdomen": SectionShape(
        exponent=2.2,
        front_ratio=0.58,
        rationale=(
            "The abdomen carries its volume forward, giving the strongest front bias "
            "of any trunk section."
        ),
    ),
    "hip": SectionShape(
        exponent=2.2,
        front_ratio=0.47,
        rationale=(
            "The seat projects behind the axis, so the bias reverses relative to the chest."
        ),
    ),
}

GARMENT_SHAPE = SectionShape(
    exponent=2.1,
    front_ratio=0.51,
    rationale=(
        "A garment does not conform to the body's flatter back; suspended fabric relaxes "
        "towards a rounder, more symmetric section than the body beneath it."
    ),
)


def shape_for(label: str) -> SectionShape:
    """Shape parameters for a named level, defaulting to a plain ellipse."""
    return SHAPES.get(label.strip().lower(), SectionShape())


# ---------------------------------------------------------------------------
# Outlines
# ---------------------------------------------------------------------------


def polygon_perimeter(points: list[tuple[float, float]]) -> float:
    """Closed-polygon perimeter."""
    if len(points) < 3:
        return 0.0
    total = 0.0
    for index, (x, z) in enumerate(points):
        nx, nz = points[(index + 1) % len(points)]
        total += math.hypot(nx - x, nz - z)
    return total


def section_outline(
    width_cm: float,
    depth_cm: float,
    shape: SectionShape,
    angles: int = DEFAULT_ANGLES,
) -> list[tuple[float, float]]:
    """Sample an asymmetric superelliptical outline.

    Front and back are separate half-superellipses sharing a width, joined at
    the body's left-right axis, so the section can project further forward than
    backward without a discontinuity in width.
    """
    if width_cm <= 0 or depth_cm <= 0:
        raise ValueError("section width and depth must be positive")
    if angles < 8:
        raise ValueError("an outline needs at least eight angular samples")

    semi_width = width_cm / 2.0
    front_depth = depth_cm * shape.front_ratio
    back_depth = depth_cm * (1.0 - shape.front_ratio)

    points: list[tuple[float, float]] = []
    for index in range(angles):
        theta = 2.0 * math.pi * index / angles
        semi_depth = front_depth if math.sin(theta) >= 0 else back_depth
        points.append(superellipse_point(semi_width, semi_depth, shape.exponent, theta))
    return points


def scale_outline_to_girth(
    points: list[tuple[float, float]], girth_cm: float
) -> list[tuple[float, float]]:
    """Scale an outline so its perimeter equals a measured girth.

    This is what keeps the model measurable. The shape parameters decide what
    the section *looks* like; this decides how big it is, and it always agrees
    with the measurement.
    """
    if girth_cm <= 0:
        raise ValueError("girth must be positive")

    current = polygon_perimeter(points)
    if current <= 0:  # pragma: no cover - degenerate input
        raise ValueError("cannot scale a degenerate outline")

    factor = girth_cm / current
    return [(x * factor, z * factor) for x, z in points]


# ---------------------------------------------------------------------------
# Surfaces
# ---------------------------------------------------------------------------


class SurfaceRing(BaseModel):
    """One sampled outline at a height on the body."""

    model_config = ConfigDict(frozen=True)

    label: str
    site: BodySite | None = None
    height_fraction: float = Field(ge=0.0, le=1.0)
    girth_cm: float = Field(gt=0)
    width_cm: float = Field(gt=0)
    depth_cm: float = Field(gt=0)
    origin: SectionOrigin
    points: list[tuple[float, float]]

    @property
    def radii(self) -> list[float]:
        return [math.hypot(x, z) for x, z in self.points]


class Surface(BaseModel):
    """A stack of sampled outlines, ordered from the crown downwards."""

    model_config = ConfigDict(frozen=True)

    height_cm: float = Field(gt=0)
    rings: tuple[SurfaceRing, ...]
    angles: int = DEFAULT_ANGLES

    def ring(self, label: str) -> SurfaceRing | None:
        return next((r for r in self.rings if r.label.lower() == label.lower()), None)


SHOULDER_HEIGHT_FRACTION = 0.19
"""Where the shoulder line sits, as a fraction of stature from the crown."""

SHOULDER_DEPTH_OF_CHEST = 0.86
"""Shoulder-section depth as a share of chest depth.

The shoulder girdle is broad but shallow relative to the chest below it.
"""


def build_body_surface(
    model: BodyModel, angles: int = DEFAULT_ANGLES, interpolate: int = 2
) -> Surface:
    """Build a sampled body surface from the cross-section model.

    Measured sections keep their girths exactly. A shoulder ring is derived
    from the shoulder-width measurement so the torso flares into the shoulders
    rather than rising as a tube, and further rings are interpolated purely for
    surface quality.

    **Interpolation runs over the combined, height-sorted stack** - measured
    sections and the derived shoulder together. Interpolating only between
    measured sections leaves the shoulder sitting between two rings that know
    nothing about it, and the girth sequence becomes non-monotonic
    (neck 39 -> 59 -> shoulder 115 -> 79 -> chest 100), which renders as a disc
    through the shoulders.
    """
    if not model.sections:
        raise ValueError("cannot build a surface from a model with no cross-sections")

    @dataclass
    class Control:
        label: str
        height_fraction: float
        girth_cm: float
        depth_to_width: float
        shape: SectionShape
        origin: SectionOrigin
        site: BodySite | None

    controls: list[Control] = [
        Control(
            label=section.label,
            height_fraction=section.height_fraction,
            girth_cm=section.girth_cm,
            depth_to_width=section.depth_cm / section.width_cm,
            shape=shape_for(section.label),
            origin="measured",
            site=section.site,
        )
        for section in model.sections
    ]

    chest = next((s for s in model.sections if s.site is BodySite.CHEST_GIRTH), None)
    if model.shoulder_width_cm and chest:
        shoulder_depth = chest.depth_cm * SHOULDER_DEPTH_OF_CHEST
        outline = section_outline(
            model.shoulder_width_cm, shoulder_depth, shape_for("shoulder"), angles
        )
        controls.append(
            Control(
                label="shoulder",
                height_fraction=SHOULDER_HEIGHT_FRACTION,
                girth_cm=polygon_perimeter(outline),
                depth_to_width=shoulder_depth / model.shoulder_width_cm,
                shape=shape_for("shoulder"),
                origin="derived",
                site=None,
            )
        )

    controls.sort(key=lambda c: c.height_fraction)

    # Fill between every adjacent pair of the combined stack.
    filled: list[Control] = []
    for index, control in enumerate(controls):
        filled.append(control)
        if interpolate <= 0 or index >= len(controls) - 1:
            continue
        upper = controls[index + 1]
        for step in range(1, interpolate + 1):
            t_step = step / (interpolate + 1)
            filled.append(
                Control(
                    label=f"{control.label.lower()}-{upper.label.lower()}-{step}",
                    height_fraction=control.height_fraction
                    + t_step * (upper.height_fraction - control.height_fraction),
                    girth_cm=control.girth_cm + t_step * (upper.girth_cm - control.girth_cm),
                    depth_to_width=control.depth_to_width
                    + t_step * (upper.depth_to_width - control.depth_to_width),
                    shape=upper.shape,
                    origin="interpolated",
                    site=None,
                )
            )

    rings: list[SurfaceRing] = []
    for control in filled:
        raw = section_outline(1.0, control.depth_to_width, control.shape, angles)
        scaled = scale_outline_to_girth(raw, control.girth_cm)
        xs = [p[0] for p in scaled]
        zs = [p[1] for p in scaled]
        rings.append(
            SurfaceRing(
                label=control.label,
                site=control.site,
                height_fraction=min(1.0, max(0.0, control.height_fraction)),
                girth_cm=control.girth_cm,
                width_cm=max(xs) - min(xs),
                depth_cm=max(zs) - min(zs),
                origin=control.origin,
                points=scaled,
            )
        )

    rings.sort(key=lambda r: r.height_fraction)
    return Surface(height_cm=model.height_cm, rings=tuple(rings), angles=angles)


# ---------------------------------------------------------------------------
# Clearance
# ---------------------------------------------------------------------------


class ClearanceRing(BaseModel):
    """Body-to-garment distance around one level, in centimetres."""

    model_config = ConfigDict(frozen=True)

    label: str
    site: BodySite | None = None
    height_fraction: float
    clearances_cm: list[float]

    @property
    def minimum_cm(self) -> float:
        return min(self.clearances_cm)

    @property
    def maximum_cm(self) -> float:
        return max(self.clearances_cm)

    @property
    def mean_cm(self) -> float:
        return sum(self.clearances_cm) / len(self.clearances_cm)

    @property
    def intersects(self) -> bool:
        """Whether the garment surface passes inside the body surface."""
        return self.minimum_cm < 0.0


class ClearanceField(BaseModel):
    """The full body-to-garment clearance, level by level and angle by angle.

    This is a **geometric distance between two surfaces**, not a physical
    strain or pressure. Nothing here models fabric behaviour; it reports how
    much room exists, and where.
    """

    model_config = ConfigDict(frozen=True)

    rings: tuple[ClearanceRing, ...]
    angles: int

    @property
    def tightest(self) -> ClearanceRing | None:
        return min(self.rings, key=lambda r: r.minimum_cm) if self.rings else None

    @property
    def intersecting_rings(self) -> tuple[ClearanceRing, ...]:
        return tuple(r for r in self.rings if r.intersects)

    def ring(self, label: str) -> ClearanceRing | None:
        return next((r for r in self.rings if r.label.lower() == label.lower()), None)


def clearance_between(body: Surface, garment: Surface) -> ClearanceField:
    """Radial clearance from the body surface to the garment surface.

    Both surfaces are sampled at the same angular resolution about the same
    axis, so the comparison is ray by ray: at each angle the body radius is
    subtracted from the garment radius. A negative result means the garment
    outline passes inside the body outline at that angle - an intersection,
    which is reported to the reader but deliberately not scored: it is a
    restatement of the same girths the ease figures already use.

    Only levels present in both surfaces are compared; a garment has no
    clearance where it has no fabric.
    """
    if body.angles != garment.angles:
        raise ValueError(
            f"surfaces must share an angular resolution "
            f"(body {body.angles}, garment {garment.angles})"
        )

    garment_by_label = {r.label.lower(): r for r in garment.rings}
    rings: list[ClearanceRing] = []

    for body_ring in body.rings:
        garment_ring = garment_by_label.get(body_ring.label.lower())
        if garment_ring is None:
            continue

        body_radii = body_ring.radii
        garment_radii = garment_ring.radii
        rings.append(
            ClearanceRing(
                label=body_ring.label,
                site=body_ring.site,
                height_fraction=body_ring.height_fraction,
                clearances_cm=[g - b for b, g in zip(body_radii, garment_radii, strict=True)],
            )
        )

    return ClearanceField(rings=tuple(rings), angles=body.angles)


# ---------------------------------------------------------------------------
# Garment surface
# ---------------------------------------------------------------------------

# Which garment dimension supplies the girth at each body level. The values are
# GarmentDimension names rather than the enum, to keep this module independent
# of the fit package's import graph.
#
# **Shoulder and neck are deliberately absent**, for two different reasons.
#
# A garment's shoulder measurement is a seam-to-seam span, not a
# circumference, so it cannot supply a girth at all.
#
# A collar *is* a circumference, but it is an opening around the neck rather
# than a cross-section of the torso tube. Treating it as one makes the garment
# surface interpolate from roughly 41 cm at the collar to 116 cm at the chest,
# passing through the shoulders - where the body is at its widest and a shirt's
# yoke is wide, not narrow. The result was a false intersection across the
# whole upper torso, rendered as a red band over the shoulders.
#
# Both dimensions are still assessed: they are linear and circumference
# comparisons in the fit engine, where they already work correctly. The
# clearance surface covers the torso tube the garment actually wraps.
_LEVEL_TO_GARMENT_DIMENSION: dict[str, str] = {
    "chest": "chest_width",
    "waist": "waist_width",
    "hip": "hem_width",
}


class GarmentDimensionInput(BaseModel):
    """One garment dimension, expressed as the girth it implies.

    Deliberately a plain structure rather than the fit engine's result type, so
    a garment surface can be built from a catalogue entry alone - before any
    fit analysis has run.
    """

    model_config = ConfigDict(frozen=True)

    dimension: str
    equivalent_girth_cm: float = Field(gt=0)


def build_garment_surface(body: Surface, dimensions: list[GarmentDimensionInput]) -> Surface:
    """Build a garment surface at the body's own levels.

    The garment's size at each level comes from its **own measurements**, not
    from scaling the body: a shirt cut with a straight side seam does not
    follow the wearer's waist, and scaling the body would hide exactly that.

    Levels the garment does not measure are filled by interpolating between the
    ones it does, so the surface is continuous. Levels above the topmost or
    below the lowest measured garment dimension are dropped rather than
    extrapolated - a shirt has no fabric there, and inventing some would create
    clearance readings with nothing behind them.
    """
    by_dimension = {d.dimension: d.equivalent_girth_cm for d in dimensions}

    # Anchors: body levels where the garment states a girth of its own.
    anchors: list[tuple[float, float]] = []
    for ring in body.rings:
        dimension = _LEVEL_TO_GARMENT_DIMENSION.get(ring.label.lower())
        if dimension and dimension in by_dimension:
            anchors.append((ring.height_fraction, by_dimension[dimension]))

    if len(anchors) < 2:
        raise ValueError(
            f"a garment surface needs at least two measured levels; got {len(anchors)}"
        )

    anchors.sort(key=lambda a: a[0])
    top, bottom = anchors[0][0], anchors[-1][0]

    def girth_at(height: float) -> float | None:
        if height < top or height > bottom:
            return None
        for (h0, g0), (h1, g1) in pairwise(anchors):
            if h0 <= height <= h1:
                if h1 == h0:
                    return g0
                t = (height - h0) / (h1 - h0)
                return g0 + t * (g1 - g0)
        return anchors[-1][1]

    rings: list[SurfaceRing] = []
    for body_ring in body.rings:
        girth = girth_at(body_ring.height_fraction)
        if girth is None:
            continue

        # The garment inherits the body's proportion at this level but relaxes
        # towards a rounder section - fabric does not hold the body's flatter
        # back.
        ratio = body_ring.depth_cm / body_ring.width_cm
        relaxed = ratio + (1.0 - ratio) * 0.25
        raw = section_outline(1.0, relaxed, GARMENT_SHAPE, body.angles)
        scaled = scale_outline_to_girth(raw, girth)
        xs = [p[0] for p in scaled]
        zs = [p[1] for p in scaled]

        rings.append(
            SurfaceRing(
                label=body_ring.label,
                site=body_ring.site,
                height_fraction=body_ring.height_fraction,
                girth_cm=girth,
                width_cm=max(xs) - min(xs),
                depth_cm=max(zs) - min(zs),
                origin="measured"
                if _LEVEL_TO_GARMENT_DIMENSION.get(body_ring.label.lower()) in by_dimension
                else "interpolated",
                points=scaled,
            )
        )

    return Surface(height_cm=body.height_cm, rings=tuple(rings), angles=body.angles)
