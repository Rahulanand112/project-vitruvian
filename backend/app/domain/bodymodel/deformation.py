"""Material-aware deformation of the garment shell.

**This is not cloth simulation.** There is no drape, no gravity, no collision
response, no weave mechanics, and no physical constant of any kind. No Young's
modulus is used, assumed, or implied.

What this is: a deterministic geometric correction that answers one question
the undeformed shell gets visibly wrong. A garment measured smaller than the
body cannot actually pass through it. Drawn as rigid geometry it does exactly
that, and the picture then shows an impossible object. A garment made of
fabric that stretches would instead sit *on* the body, taut, having given up
some of its slack.

So where the shell would intersect the body, it is pushed out to meet it -
but only as far as the fabric could actually go.

    budget = body girth x stretch_pct x usable_stretch_fraction

That budget is not new. It is the same
:func:`app.domain.fit.material.stretch_capability_cm` the fit engine has always
used to decide how much shortfall a fabric can absorb, including its 8 cm
ceiling. Reusing it is the point: the geometry and the score now draw on one
material model rather than two that could disagree.

Three rules follow from that, and they are what make rigid and stretch
garments look different:

1. **Only intersections deform.** Where the garment already clears the body it
   is left exactly where its measurements put it. A loose shirt does not
   inflate because it happens to be jersey.

2. **The budget is per level and finite.** A rigid poplin at 2% stretch on a
   100 cm chest has about 1 cm of girth to give; a 25% jersey has 8 cm after
   the ceiling. The poplin therefore stays visibly inside the body where it is
   badly undersized - which is the honest picture of a garment that does not
   fit - while the jersey lifts clear.

3. **Deformation never touches the score.** The fit engine reads measurements,
   not geometry. What deforms here is the drawing, and the reported clearance
   that goes with it.

Everything below is *calculated* from *measured* garment and body dimensions
plus the fabric's *estimated* stretch figures, which carry their own
provenance in the catalogue. Nothing is measured about deformation itself.
"""

from __future__ import annotations

import math
from collections.abc import Callable

from pydantic import BaseModel, ConfigDict, Field

from app.domain.bodymodel.surface import (
    SectionOrigin,
    Surface,
    SurfaceRing,
    polygon_perimeter,
)

__all__ = [
    "DeformationReport",
    "RingDeformation",
    "StretchBudget",
    "deform_garment_to_body",
]

StretchBudget = Callable[[float], float]
"""Girth a fabric can give at a level, given that level's body girth.

Injected rather than imported so this module depends on no scoring code.
The caller passes the same capability function the fit engine uses.
"""

CONTACT_GAP_CM = 0.15
"""Gap left between a taut garment and the body it sits on.

Fabric pulled against a body still has thickness, and a surface drawn exactly
coincident with another z-fights when rendered. This is a rendering allowance,
not a measurement of fabric.
"""


class RingDeformation(BaseModel):
    """What happened at one level of the garment."""

    model_config = ConfigDict(frozen=True)

    label: str
    origin: SectionOrigin = "measured"
    height_fraction: float
    intersected_before: bool
    intersecting_after: bool
    stretch_budget_cm: float = Field(description="Girth the fabric could give at this level.")
    stretch_used_cm: float = Field(description="Girth actually taken up.")
    girth_before_cm: float
    girth_after_cm: float
    angles_moved: int


class DeformationReport(BaseModel):
    """Where the shell moved, and how much of the fabric's give it took."""

    model_config = ConfigDict(frozen=True)

    rings: tuple[RingDeformation, ...] = ()
    fabric_name: str = ""
    effective_stretch: float = 0.0

    @property
    def any_deformation(self) -> bool:
        return any(r.stretch_used_cm > 1e-9 for r in self.rings)

    @property
    def total_stretch_used_cm(self) -> float:
        return sum(r.stretch_used_cm for r in self.rings)

    @property
    def still_intersecting(self) -> tuple[str, ...]:
        """Named levels the fabric could not stretch far enough to clear.

        Interpolated rings are excluded. They exist to keep the surface
        smooth, and naming "shoulder-chest-1" in an explanation would present
        a rendering artefact as a place the shirt does not fit.
        """
        return tuple(
            r.label
            for r in self.rings
            if r.intersecting_after and r.origin != "interpolated"
        )


def deform_garment_to_body(
    body: Surface,
    garment: Surface,
    *,
    stretch_budget_for: StretchBudget,
    fabric_name: str = "",
    effective_stretch: float = 0.0,
) -> tuple[Surface, DeformationReport]:
    """Push the garment out of the body, as far as its fabric allows.

    ``stretch_budget_for`` is injected rather than computed here so this module
    depends on no fit-engine code; the caller passes the same capability
    function the scoring path uses.
    """
    body_by_height = {round(r.height_fraction, 6): r for r in body.rings}

    deformed: list[SurfaceRing] = []
    reports: list[RingDeformation] = []

    for ring in garment.rings:
        reference = body_by_height.get(round(ring.height_fraction, 6))
        if reference is None or len(reference.points) != len(ring.points):
            deformed.append(ring)
            continue

        body_radii = reference.radii
        garment_radii = ring.radii

        deficits = [
            max(0.0, b + CONTACT_GAP_CM - g) for b, g in zip(body_radii, garment_radii, strict=True)
        ]
        if not any(d > 1e-9 for d in deficits):
            deformed.append(ring)
            reports.append(
                RingDeformation(
                    label=ring.label,
                    origin=ring.origin,
                    height_fraction=ring.height_fraction,
                    intersected_before=False,
                    intersecting_after=False,
                    stretch_budget_cm=stretch_budget_for(reference.girth_cm),
                    stretch_used_cm=0.0,
                    girth_before_cm=ring.girth_cm,
                    girth_after_cm=ring.girth_cm,
                    angles_moved=0,
                )
            )
            continue

        budget = stretch_budget_for(reference.girth_cm)

        # How much girth the full correction would actually cost, measured on
        # the outline rather than estimated from it. An earlier version priced
        # the push as `mean radial deficit x 2*pi`, which is exact only for a
        # circle and only when every angle moves - and here neither holds, so
        # it could authorise a push that spent more than the fabric had.
        full = _push(ring.points, deficits, 1.0)
        full_growth = polygon_perimeter(full) - ring.girth_cm

        if full_growth <= budget:
            moved = full
        else:
            # Bisect for the largest share the budget covers. Perimeter grows
            # monotonically with the share, so this converges cleanly and
            # lands under the bound rather than over it.
            low, high = 0.0, 1.0
            for _ in range(24):
                mid = (low + high) / 2.0
                if polygon_perimeter(_push(ring.points, deficits, mid)) - ring.girth_cm <= budget:
                    low = mid
                else:
                    high = mid
            moved = _push(ring.points, deficits, low)

        after_radii = [math.hypot(x, z) for x, z in moved]
        still = any(a < b - 1e-6 for a, b in zip(after_radii, body_radii, strict=True))
        girth_after = polygon_perimeter(moved)

        xs = [p[0] for p in moved]
        zs = [p[1] for p in moved]
        deformed.append(
            ring.model_copy(
                update={
                    "points": moved,
                    "girth_cm": girth_after,
                    "width_cm": max(xs) - min(xs),
                    "depth_cm": max(zs) - min(zs),
                }
            )
        )
        reports.append(
            RingDeformation(
                label=ring.label,
                origin=ring.origin,
                height_fraction=ring.height_fraction,
                intersected_before=True,
                intersecting_after=still,
                stretch_budget_cm=budget,
                stretch_used_cm=max(0.0, girth_after - ring.girth_cm),
                girth_before_cm=ring.girth_cm,
                girth_after_cm=girth_after,
                angles_moved=sum(1 for d in deficits if d > 1e-9),
            )
        )

    return (
        Surface(height_cm=garment.height_cm, rings=tuple(deformed), angles=garment.angles),
        DeformationReport(
            rings=tuple(reports),
            fabric_name=fabric_name,
            effective_stretch=effective_stretch,
        ),
    )


def _push(
    points: list[tuple[float, float]], deficits: list[float], share: float
) -> list[tuple[float, float]]:
    """Move each point outward along its own radius by ``share`` of its deficit.

    Radial rather than along the surface normal: the whole model is built on
    radii from the body axis, and clearance is measured the same way, so
    pushing along the radius keeps the deformation in the same coordinate the
    rest of the system reasons in.
    """
    moved: list[tuple[float, float]] = []
    for (x, z), deficit in zip(points, deficits, strict=True):
        radius = math.hypot(x, z)
        if radius <= 1e-9:
            moved.append((x, z))
            continue
        scale = 1.0 + (deficit * share) / radius
        moved.append((x * scale, z * scale))
    return moved
