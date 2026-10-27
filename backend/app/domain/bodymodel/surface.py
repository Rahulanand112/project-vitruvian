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
from enum import StrEnum
from functools import lru_cache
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
    "clearance_between",
]
from app.domain.enums import BodySite, BodyType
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

FEMALE_SHAPES: dict[str, SectionShape] = {
    "neck": SectionShape(
        exponent=2.0,
        front_ratio=0.50,
        rationale="A neck is close to circular whatever the body type.",
    ),
    "shoulder": SectionShape(
        exponent=2.4,
        front_ratio=0.50,
        rationale=(
            "Broad and flat across like the male shoulder, but slightly less so: "
            "a narrower shoulder girdle spans less flat width before it turns."
        ),
    ),
    "chest": SectionShape(
        exponent=2.1,
        front_ratio=0.63,
        rationale=(
            "The bust is the strongest forward projection on the body, so this "
            "section carries far more of its depth in front than the male chest "
            "(0.63 against 0.56) and is rounder-sided rather than flat, because "
            "the fullness is concentrated at the bust point rather than spread "
            "across the rib cage."
        ),
    ),
    "underbust": SectionShape(
        exponent=2.45,
        front_ratio=0.52,
        rationale=(
            "Directly below the bust the section collapses back towards the rib "
            "cage: the forward bias nearly disappears and the sides flatten. "
            "This is the sharpest shape transition anywhere on the body, and it "
            "is what makes a female trunk read as shaped rather than tapered."
        ),
    ),
    "waist": SectionShape(
        exponent=2.6,
        front_ratio=0.52,
        rationale=(
            "More defined than the male waist - a flatter-sided, more rectangular "
            "section - because the female trunk narrows further at this level "
            "relative to the levels above and below it."
        ),
    ),
    "abdomen": SectionShape(
        exponent=2.25,
        front_ratio=0.56,
        rationale=(
            "Carries its volume forward like the male abdomen, but less strongly: "
            "on a female body more of the trunk's lower volume sits at the hip "
            "below rather than the abdomen itself."
        ),
    ),
    "hip": SectionShape(
        exponent=2.15,
        front_ratio=0.44,
        rationale=(
            "The fullest trunk section on a female body, and the most strongly "
            "rear-biased: the seat projects further behind the axis than on a "
            "male body, so the bias reverses harder relative to the bust."
        ),
    ),
}
"""Female trunk shapes.

Every value is a **modelling assumption** about how a fixed perimeter is
distributed, exactly like its male counterpart. None of them changes a girth:
a bust measured at 92 cm renders as an outline of perimeter 92 cm whatever the
exponent and front ratio say. What they change is the silhouette - where the
body projects forward, where it is flat, and how sharply it narrows.
"""

SHAPES_BY_BODY_TYPE: dict[BodyType, dict[str, SectionShape]] = {
    BodyType.MALE: SHAPES,
    BodyType.FEMALE: FEMALE_SHAPES,
}


GARMENT_SHAPE = SectionShape(
    exponent=2.1,
    front_ratio=0.51,
    rationale=(
        "A garment does not conform to the body's flatter back; suspended fabric relaxes "
        "towards a rounder, more symmetric section than the body beneath it."
    ),
)


def shape_for(label: str, body_type: BodyType = BodyType.MALE) -> SectionShape:
    """Shape parameters for a named level, defaulting to a plain ellipse."""
    return SHAPES_BY_BODY_TYPE[body_type].get(label.strip().lower(), SectionShape())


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


@lru_cache(maxsize=4096)
def _unit_outline(
    depth_to_width: float,
    exponent: float,
    front_ratio: float,
    angles: int,
) -> tuple[tuple[float, float], ...]:
    """A cached outline of unit width, before it is scaled to a girth.

    Almost every outline in the system is built the same way: sample a unit
    shape, then scale it until its perimeter equals a measured girth. The
    sampling is pure and expensive - two fractional powers per angle - and the
    same handful of shapes recur across every ring of every size. Caching the
    unit form turned the dominant cost of a fit analysis into a dictionary
    lookup.

    Cached on the shape parameters only. The girth is applied afterwards, so
    the measurability invariant is untouched: a cached shape is still scaled
    to whatever this particular level measured.
    """
    semi_width = 0.5
    front_depth = depth_to_width * front_ratio
    back_depth = depth_to_width * (1.0 - front_ratio)

    points: list[tuple[float, float]] = []
    for index in range(angles):
        theta = 2.0 * math.pi * index / angles
        semi_depth = front_depth if math.sin(theta) >= 0 else back_depth
        points.append(superellipse_point(semi_width, semi_depth, exponent, theta))
    return tuple(points)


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

    # Rounded so that near-identical shapes share a cache entry. Five decimal
    # places on a ratio is far finer than any difference the render or the
    # clearance field could show.
    unit = _unit_outline(
        round(depth_cm / width_cm, 5),
        round(shape.exponent, 4),
        round(shape.front_ratio, 4),
        angles,
    )
    # A fresh list every time: callers store these on frozen models, and a
    # shared mutable list would be a trap for whoever edits this next.
    return [(x * width_cm, z * width_cm) for x, z in unit]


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
    body_type: BodyType = BodyType.MALE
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

WAIST_HEIGHT_FRACTION = 0.38
HIP_HEIGHT_FRACTION = 0.50
"""The measured levels the abdomen is derived between.

Kept as constants rather than read from the model so the derivation stays
well defined even when a profile is missing one of them.
"""

UNDERBUST_HEIGHT_FRACTION = 0.295
"""Where the underbust level sits, between the chest and the waist.

The trunk narrows fastest just below the chest, and a single straight run from
chest to waist renders that as a flat taper. This level is derived the same
way the abdomen is - interpolated girth, its own section profile - so the
narrowing happens where it actually happens.
"""

ABDOMEN_HEIGHT_FRACTION = 0.435
"""Where the abdomen level sits, as a fraction of stature from the crown.

Between the waist (0.38) and the hip (0.50), around the navel.
"""


class SurfaceProportions(BaseModel):
    """Where the derived levels sit, for one body type.

    The shoulder, underbust and abdomen levels are not measured by anything.
    They exist so the trunk narrows and projects where a body actually does
    rather than running straight between the levels that *were* measured. All
    five numbers are **modelling assumptions**.
    """

    model_config = ConfigDict(frozen=True)

    shoulder_height_fraction: float
    shoulder_depth_of_chest: float
    underbust_height_fraction: float
    abdomen_height_fraction: float
    waist_height_fraction: float
    hip_height_fraction: float
    rationale: str


MALE_PROPORTIONS = SurfaceProportions(
    shoulder_height_fraction=SHOULDER_HEIGHT_FRACTION,
    shoulder_depth_of_chest=SHOULDER_DEPTH_OF_CHEST,
    underbust_height_fraction=UNDERBUST_HEIGHT_FRACTION,
    abdomen_height_fraction=ABDOMEN_HEIGHT_FRACTION,
    waist_height_fraction=WAIST_HEIGHT_FRACTION,
    hip_height_fraction=HIP_HEIGHT_FRACTION,
    rationale="The original adult-male proportions this project was built on.",
)

FEMALE_PROPORTIONS = SurfaceProportions(
    shoulder_height_fraction=0.188,
    shoulder_depth_of_chest=0.80,
    underbust_height_fraction=0.287,
    abdomen_height_fraction=0.445,
    waist_height_fraction=0.372,
    hip_height_fraction=0.512,
    rationale=(
        "Four differences from the male proportions, each visible in the "
        "rendered silhouette. The shoulder sits marginally higher and is "
        "notably shallower relative to the bust below it (0.80 against 0.86), "
        "because a female shoulder girdle is slight where the bust is deep - "
        "this is what stops the shoulders reading as a male yoke. The "
        "underbust sits higher and closer to the bust, giving the sharp "
        "narrowing directly below it that defines a female trunk. The abdomen "
        "sits lower, between a higher waist and a lower hip."
    ),
)

PROPORTIONS_BY_BODY_TYPE: dict[BodyType, SurfaceProportions] = {
    BodyType.MALE: MALE_PROPORTIONS,
    BodyType.FEMALE: FEMALE_PROPORTIONS,
}


def proportions_for(body_type: BodyType = BodyType.MALE) -> SurfaceProportions:
    """Derived-level placement for a body type."""
    return PROPORTIONS_BY_BODY_TYPE[body_type]


def interpolate_girth(
    lower_girth_cm: float,
    lower_height: float,
    upper_girth_cm: float,
    upper_height: float,
    at_height: float,
) -> float:
    """Girth at a height between two measured levels.

    Used for every derived trunk level. Linear and deliberately so: any curve
    would be inventing a circumference between two that were measured.
    """
    span = upper_height - lower_height
    if span <= 0:
        return lower_girth_cm
    t = (at_height - lower_height) / span
    return lower_girth_cm + t * (upper_girth_cm - lower_girth_cm)


def abdomen_girth_cm(
    waist_girth_cm: float,
    hip_girth_cm: float,
    body_type: BodyType = BodyType.MALE,
) -> float:
    """Girth at the abdomen level, interpolated between waist and hip.

    **This is a derivation, not a measurement.** No abdomen circumference is
    captured by the CV pipeline and none is asked for, so the girth here is
    simply the linear interpolation between the two measured levels either
    side of it, at this level's height.

    Deliberately no "belly" bulge factor is applied. Adding one would invent a
    circumference the system never measured, and it would be indefensible: how
    far a given person's abdomen exceeds the waist-to-hip line is exactly what
    a measurement would have told us.

    What the abdomen level *does* contribute is shape rather than size. The
    same interpolated perimeter is redistributed through the abdomen's own
    section profile, which carries a stronger forward bias (front_ratio 0.58)
    than the waist above it (0.52) or the hip below it (0.47). So the trunk
    projects forward through this region instead of passing straight from one
    to the other, which is both anatomically right and visible in the
    clearance field at the front of a garment.
    """
    p = proportions_for(body_type)
    span = p.hip_height_fraction - p.waist_height_fraction
    if span <= 0:
        return waist_girth_cm
    t = (p.abdomen_height_fraction - p.waist_height_fraction) / span
    return waist_girth_cm + t * (hip_girth_cm - waist_girth_cm)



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

    body_type = model.body_type
    proportions = proportions_for(body_type)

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
            shape=shape_for(section.label, body_type),
            origin="measured",
            site=section.site,
        )
        for section in model.sections
    ]

    chest = next((s for s in model.sections if s.site is BodySite.CHEST_GIRTH), None)
    if model.shoulder_width_cm and chest:
        shoulder_depth = chest.depth_cm * proportions.shoulder_depth_of_chest
        outline = section_outline(
            model.shoulder_width_cm, shoulder_depth, shape_for("shoulder", body_type), angles
        )
        controls.append(
            Control(
                label="Shoulder",
                height_fraction=proportions.shoulder_height_fraction,
                girth_cm=polygon_perimeter(outline),
                depth_to_width=shoulder_depth / model.shoulder_width_cm,
                shape=shape_for("shoulder", body_type),
                origin="derived",
                site=None,
            )
        )

    # Derived trunk levels, each interpolated between the two measured levels
    # either side of it. They add no girth the system did not already have -
    # the perimeter is the interpolation - but each redistributes that
    # perimeter through its own section profile, so the trunk narrows and
    # projects where a body actually does instead of running straight between
    # measurements.
    derived_levels = (
        (
            "Underbust",
            proportions.underbust_height_fraction,
            BodySite.CHEST_GIRTH,
            BodySite.WAIST_GIRTH,
        ),
        (
            "Abdomen",
            proportions.abdomen_height_fraction,
            BodySite.WAIST_GIRTH,
            BodySite.HIP_GIRTH,
        ),
    )
    for label, height, lower_site, upper_site in derived_levels:
        lower_section = next((s for s in model.sections if s.site is lower_site), None)
        upper_section = next((s for s in model.sections if s.site is upper_site), None)
        if lower_section is None or upper_section is None:
            continue

        span = upper_section.height_fraction - lower_section.height_fraction
        share = (height - lower_section.height_fraction) / span if span > 0 else 0.5
        lower_ratio = lower_section.depth_cm / lower_section.width_cm
        upper_ratio = upper_section.depth_cm / upper_section.width_cm

        controls.append(
            Control(
                label=label,
                height_fraction=height,
                girth_cm=interpolate_girth(
                    lower_section.girth_cm,
                    lower_section.height_fraction,
                    upper_section.girth_cm,
                    upper_section.height_fraction,
                    height,
                ),
                depth_to_width=lower_ratio + share * (upper_ratio - lower_ratio),
                shape=shape_for(label, body_type),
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
                    # The shape is interpolated too, not inherited from the
                    # upper control. Inheriting it stepped the forward bias at
                    # every level boundary - most visibly below the abdomen,
                    # where front_ratio dropped from 0.58 to 0.47 across a
                    # single ring and creased the surface. Blending the two
                    # profiles lets the bias reverse gradually, which is what
                    # a trunk actually does between the navel and the seat.
                    shape=SectionShape(
                        exponent=control.shape.exponent
                        + t_step * (upper.shape.exponent - control.shape.exponent),
                        front_ratio=control.shape.front_ratio
                        + t_step * (upper.shape.front_ratio - control.shape.front_ratio),
                        rationale=(
                            f"Blended {control.label.lower()} to {upper.label.lower()}."
                        ),
                    ),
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
    return Surface(
        height_cm=model.height_cm,
        body_type=body_type,
        rings=tuple(rings),
        angles=angles,
    )


# ---------------------------------------------------------------------------
# Clearance
# ---------------------------------------------------------------------------


class ClearanceRing(BaseModel):
    """Body-to-garment distance around one level, in centimetres."""

    model_config = ConfigDict(frozen=True)

    label: str
    site: BodySite | None = None
    origin: SectionOrigin = "measured"
    height_fraction: float
    clearances_cm: list[float]

    @property
    def states(self) -> list[str]:
        """Contact state at every angle, in the same order as the samples."""
        return [contact_state(c).value for c in self.clearances_cm]

    @property
    def dominant_state(self) -> str:
        """The tightest state present, which is the one worth reporting.

        A level that is loose almost all the way round but intersecting at one
        angle is not a loose level; it is a level with a problem.
        """
        order = [s.value for _, s in CONTACT_THRESHOLDS_CM] + [ContactState.LOOSE.value]
        present = set(self.states)
        return next(s for s in order if s in present)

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
                origin=body_ring.origin,
                height_fraction=body_ring.height_fraction,
                clearances_cm=[g - b for b, g in zip(body_radii, garment_radii, strict=True)],
            )
        )

    return ClearanceField(rings=tuple(rings), angles=body.angles)


# ---------------------------------------------------------------------------
# Garment surface
# ---------------------------------------------------------------------------

# The mapping from body level to garment dimension, and the rules about
# which dimensions may supply a girth at all, live with the shell builder
# in `garment_shell.py`. This module keeps only the input type.


class GarmentDimensionInput(BaseModel):
    """One garment dimension, expressed as the girth it implies.

    Deliberately a plain structure rather than the fit engine's result type, so
    a garment surface can be built from a catalogue entry alone - before any
    fit analysis has run.
    """

    model_config = ConfigDict(frozen=True)

    dimension: str
    equivalent_girth_cm: float = Field(gt=0)


# ---------------------------------------------------------------------------
# Contact states
# ---------------------------------------------------------------------------


class ContactState(StrEnum):
    """What the garment is doing at one point on the body.

    Bands over a measured radial gap, not fit verdicts - the fit engine decides
    what fits. They exist so the interface can say *where* a garment is doing
    something, and so the renderer and the report can agree on the words.
    """

    INTERSECTING = "intersecting"
    """The shell passes inside the body: it could not be worn as measured."""

    CONTACT = "contact"
    """Touching. The fabric is against the skin here."""

    CLOSE = "close"
    """Very little room; the garment will be felt at this point."""

    NORMAL = "normal"
    """Comfortable clearance."""

    LOOSE = "loose"
    """More room than the garment class would usually be cut with."""


CONTACT_THRESHOLDS_CM: tuple[tuple[float, ContactState], ...] = (
    (0.0, ContactState.INTERSECTING),
    (0.4, ContactState.CONTACT),
    (1.2, ContactState.CLOSE),
    (5.0, ContactState.NORMAL),
)
"""Upper bound of each state, in centimetres of radial gap.

Anything above the last bound is :attr:`ContactState.LOOSE`. These are
presentation bands over a measured distance. They were chosen so that
``CONTACT`` covers the range a garment drawn onto the body occupies (the
deformation pass leaves a 0.15 cm contact gap), and so ``NORMAL`` spans the
radial equivalent of roughly 7 to 31 cm of girth ease - the range shirts are
actually cut in.
"""


def contact_state(clearance_cm: float) -> ContactState:
    """Classify one radial gap."""
    for bound, state in CONTACT_THRESHOLDS_CM:
        if clearance_cm < bound:
            return state
    return ContactState.LOOSE
