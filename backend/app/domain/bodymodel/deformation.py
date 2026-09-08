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
    "ride_up_cm",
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
    max_displacement_cm: float = Field(
        default=0.0, description="Furthest any single point on this ring travelled."
    )
    tension: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description=(
            "Share of the fabric's available give this level consumed. 1.0 means "
            "the fabric is at the limit the model allows and still may not clear."
        ),
    )
    residual_cm: float = Field(
        default=0.0,
        description=(
            "Girth the fabric would not give back, from its recovery figure. "
            "Reported, never scored."
        ),
    )


class DeformationReport(BaseModel):
    """Where the shell moved, and how much of the fabric's give it took."""

    model_config = ConfigDict(frozen=True)

    rings: tuple[RingDeformation, ...] = ()
    fabric_name: str = ""
    effective_stretch: float = 0.0
    recovery: float = 1.0
    stiffness: float = 0.5
    warp_stretch_ratio: float = Field(
        default=0.35, description="Lengthwise give as a fraction of the crosswise figure."
    )
    ride_up_cm: float = Field(
        default=0.0,
        ge=0.0,
        description="How far the hem is drawn up by stretching the garment around the body.",
    )

    @property
    def any_deformation(self) -> bool:
        return any(r.stretch_used_cm > 1e-9 for r in self.rings)

    @property
    def total_stretch_used_cm(self) -> float:
        return sum(r.stretch_used_cm for r in self.rings)

    @property
    def peak_tension(self) -> float:
        return max((r.tension for r in self.rings), default=0.0)

    @property
    def total_residual_cm(self) -> float:
        """Girth this fabric would not fully give back after being worn."""
        return sum(r.residual_cm for r in self.rings)

    @property
    def strained_levels(self) -> tuple[str, ...]:
        """Named levels working at or near the fabric's limit."""
        return tuple(
            r.label
            for r in self.rings
            if r.tension >= 0.85 and r.origin != "interpolated"
        )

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


def ride_up_cm(
    peak_tension: float,
    effective_stretch: float,
    warp_stretch_ratio: float,
    garment_length_cm: float,
) -> float:
    """How far a garment's hem lifts when it is stretched around the body.

    A tight t-shirt rides up. Fabric pulled taut around the chest has to find
    that extra width somewhere, and where it cannot give lengthwise it takes
    the length instead.

    The model states one principle rather than fitting a coefficient:

        a fabric that gives equally in both directions need not steal length;
        one that gives nothing lengthwise gives up all of it.

    So the hem lifts by the fraction the fabric is actually stretched, scaled
    by how much of that it *cannot* absorb along its own length:

        ride-up = length x (stretch actually used) x (1 - warp ratio)

    Note which way this falls out. Per centimetre of stretch, a high warp
    ratio rides up less. But a jersey also stretches much further before it
    reaches the same tension, so in absolute terms a tight tee rides up
    *more* than a woven shirt of the same size - the woven barely stretches
    at all, it simply does not fit. On the reference body a size S oxford at
    full tension lifts 0.6 cm while a size M stretch tee at two-thirds
    tension lifts 2.6 cm, which matches the garment that actually needs
    pulling down during the day.

    This is a stated modelling assumption. It is reported, never scored: the
    fit engine already judges body length against its own measurement, and
    folding a derived lift into that number would hide it.
    """
    if peak_tension <= 0.0 or garment_length_cm <= 0.0:
        return 0.0
    strained = effective_stretch * min(1.0, peak_tension)
    return max(0.0, garment_length_cm * strained * (1.0 - warp_stretch_ratio))


def deform_garment_to_body(
    body: Surface,
    garment: Surface,
    *,
    stretch_budget_for: StretchBudget,
    fabric_name: str = "",
    effective_stretch: float = 0.0,
    recovery: float = 1.0,
    stiffness: float = 0.5,
    warp_stretch_ratio: float = 0.35,
    garment_length_cm: float = 0.0,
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

        raw_deficits = [
            max(0.0, b + CONTACT_GAP_CM - g) for b, g in zip(body_radii, garment_radii, strict=True)
        ]
        # A stiff fabric will not follow a sharp change in the body's outline;
        # it bridges across it. A soft one conforms closely. Smoothing the
        # deficit profile around the ring by an amount set by `stiffness` is
        # what makes a crisp poplin sit differently from a soft jersey at the
        # same measurements, rather than both shrink-wrapping identically.
        deficits = _relax(raw_deficits, stiffness)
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
                    max_displacement_cm=0.0,
                    tension=0.0,
                    residual_cm=0.0,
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
            #
            # Seeded with the linear estimate: growth is very nearly
            # proportional to the share, so the first bracket is already close
            # and twelve halvings then leave the share accurate to about one
            # part in four thousand - far finer than a centimetre of fabric.
            # The seed and the iteration count together cost roughly a third
            # of what a cold 24-step bisection did, on a path that runs once
            # per ring per size.
            guess = min(1.0, max(0.0, budget / full_growth)) if full_growth > 0 else 0.0
            low, high = 0.0, 1.0
            if polygon_perimeter(_push(ring.points, deficits, guess)) - ring.girth_cm <= budget:
                low = guess
            else:
                high = guess

            for _ in range(12):
                mid = (low + high) / 2.0
                if polygon_perimeter(_push(ring.points, deficits, mid)) - ring.girth_cm <= budget:
                    low = mid
                else:
                    high = mid
            moved = _push(ring.points, deficits, low)

        after_radii = [math.hypot(x, z) for x, z in moved]
        still = any(a < b - 1e-6 for a, b in zip(after_radii, body_radii, strict=True))
        girth_after = polygon_perimeter(moved)
        used = max(0.0, girth_after - ring.girth_cm)
        displacement = max(
            (a - g for a, g in zip(after_radii, garment_radii, strict=True)), default=0.0
        )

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
                stretch_used_cm=used,
                girth_before_cm=ring.girth_cm,
                girth_after_cm=girth_after,
                angles_moved=sum(1 for d in deficits if d > 1e-9),
                max_displacement_cm=displacement,
                tension=min(1.0, used / budget) if budget > 1e-9 else 1.0,
                residual_cm=used * (1.0 - recovery),
            )
        )

    peak = max((r.tension for r in reports), default=0.0)
    return (
        Surface(height_cm=garment.height_cm, rings=tuple(deformed), angles=garment.angles),
        DeformationReport(
            rings=tuple(reports),
            fabric_name=fabric_name,
            effective_stretch=effective_stretch,
            recovery=recovery,
            stiffness=stiffness,
            warp_stretch_ratio=warp_stretch_ratio,
            ride_up_cm=ride_up_cm(
                peak, effective_stretch, warp_stretch_ratio, garment_length_cm
            ),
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


def _relax(deficits: list[float], stiffness: float) -> list[float]:
    """Smooth a ring's deficit profile according to how stiff the fabric is.

    A soft jersey follows the body closely, so its deficits are used almost as
    measured. A crisp poplin spans local hollows instead of dipping into them,
    so its profile is blurred around the ring and it ends up sitting further
    off the body at the tight spots and closer at the slack ones.

    Implemented as a circular moving average whose width grows with
    ``stiffness``. That is a geometric analogy for bending resistance, not a
    bending model: no stiffness modulus exists here and none is implied.
    """
    count = len(deficits)
    if count < 3 or stiffness <= 0.0:
        return list(deficits)

    # Up to about a fifth of the ring at maximum stiffness.
    half = max(1, round(stiffness * count * 0.10))
    if half * 2 + 1 >= count:
        mean = sum(deficits) / count
        return [mean] * count

    relaxed: list[float] = []
    window = half * 2 + 1
    for index in range(count):
        total = 0.0
        for offset in range(-half, half + 1):
            total += deficits[(index + offset) % count]
        relaxed.append(total / window)

    # Stiffness blends towards the smoothed profile rather than replacing it,
    # so a fabric is never smoothed further than its stiffness warrants.
    return [
        raw + (smooth - raw) * stiffness
        for raw, smooth in zip(deficits, relaxed, strict=True)
    ]
