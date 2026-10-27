"""Colouring the body by fit, rather than by absolute distance.

The 3D view used to be coloured by fixed thresholds on the radial gap: under
0.4 cm was "contact", under 1.2 cm "close", and so on, whatever the garment
was. The fit engine meanwhile scored each dimension against an ease band that
depends on the garment's class, the wearer's body type and their fit intent.
The two therefore disagreed, and they disagreed in the worst possible
direction: a knit tee with +4 cm of chest ease is **good** to the engine,
because the knit band starts at 4 cm, but its mean radial gap is about
0.64 cm, so the picture painted it "very close". The user saw a warning
colour beside a passing verdict.

That is not a presentation defect. The project's central claim is that the
picture and the numbers cannot disagree, because they are computed from the
same geometry. A colour scale that ignores the band breaks the claim.

This module colours each sampled point by the **same classification the fit
engine applies to the dimension that governs that level**, so the two cannot
diverge: the states are produced by `scoring.classify()` against the band
`config.band_for()` returns, which is the function the engine itself calls.

How a radial gap becomes an ease
--------------------------------

A band is stated as a girth ease, and a clearance is a radius, so one has to
be converted into the other.

Spreading the ease evenly around the outline would be wrong: a body section is
not a circle, and a garment of a given girth leaves more room where the body
sits further from its own axis. The target gap at an angle is therefore scaled
in proportion to the local body radius, and inverting that gives the local
equivalent girth ease:

    E_local(theta) = c(theta) * G_body / r_body(theta)

The conversion factor is the ring's **own girth over its own local radius**,
not 2*pi*. Using 2*pi* times the mean radius is the obvious thing to reach for -
the project's existing tests state the relation that way, because mean
clearance is indeed about ease / 2*pi* - but it is only exact for a circle, and
these sections deliberately are not circles. The discrepancy is the ratio
G_body / (2*pi* * r_mean), which reached 2.5 cm of apparent ease on the trunk
sections here: enough to colour a garment two states away from its own score.

With the girth form, a garment that is a uniform scaling of the body reports
exactly the ring's girth ease at *every* angle, so the heatmap and the engine
agree by construction rather than merely correlating. Where a real garment
departs from a uniform scaling - a shell is rounder than the body it covers -
the spread that remains is the genuine signal: it says where the room actually
is, which is the one thing an ease figure cannot tell you.

What is deliberately *not* done here
------------------------------------

None of this feeds back into the score. The clearance field is derived from
the same girths the ease figures come from, so scoring it would count one
measurement twice while appearing to corroborate it. This module only decides
a colour.
"""

from __future__ import annotations

import math
from collections import Counter
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from app.domain.body import BodyProfile
from app.domain.bodymodel.deformation import DeformationReport
from app.domain.bodymodel.surface import ClearanceField, Surface, SurfaceRing
from app.domain.enums import (
    BodySite,
    BodyType,
    ComparisonType,
    FitClassification,
    FitIntent,
    GarmentClass,
    GarmentDimension,
)
from app.domain.fit.config import PAIRINGS, EaseBand, band_for
from app.domain.fit.material import applied_stretch_cm, stretch_capability_cm
from app.domain.fit.scoring import CLASSIFICATION_DROP, classify
from app.domain.garment import Garment, GarmentSize

TAU = 2.0 * math.pi

CANNOT_CLOSE_TOLERANCE_CM = 0.05
"""How far inside the body a *deformed* garment must still sit to be called
unwearable.

The deformation pass leaves a small contact gap by design, so exact zero is
not a useful threshold; a fifth of a millimetre of residual overlap is
numerical noise, not a garment that does not fit.
"""


class FitState(StrEnum):
    """What a point on the body is told about the garment covering it.

    The first five are exactly ``FitClassification``, so the heatmap and the
    per-dimension table use one vocabulary. ``CANNOT_CLOSE`` is the one state
    with no counterpart in the score: it is a geometric fact rather than a
    judgement, and it means the shell could not be brought onto the body even
    after every centimetre of the fabric's usable stretch was spent.
    """

    TOO_TIGHT = "too_tight"
    TIGHT = "tight"
    GOOD = "good"
    LOOSE = "loose"
    TOO_LOOSE = "too_loose"
    CANNOT_CLOSE = "cannot_close"


_FROM_CLASSIFICATION: dict[FitClassification, FitState] = {
    FitClassification.TOO_TIGHT: FitState.TOO_TIGHT,
    FitClassification.TIGHT: FitState.TIGHT,
    FitClassification.GOOD: FitState.GOOD,
    FitClassification.LOOSE: FitState.LOOSE,
    FitClassification.TOO_LOOSE: FitState.TOO_LOOSE,
}

# Worst first, so a ring's reported state is the one worth acting on. A level
# that is comfortable almost all the way round and cannot close at one angle
# is not a comfortable level.
_SEVERITY: tuple[FitState, ...] = (
    FitState.CANNOT_CLOSE,
    FitState.TOO_TIGHT,
    FitState.TOO_LOOSE,
    FitState.TIGHT,
    FitState.LOOSE,
    FitState.GOOD,
)

# Which garment dimension governs each measured body level. Derived from
# PAIRINGS rather than restated, so a change to the fit engine's pairings
# cannot leave the heatmap colouring against a band the engine no longer uses.
_CIRCUMFERENCE_DIMENSIONS: dict[BodySite, tuple[GarmentDimension, ...]] = {}
for _dimension, _pairing in PAIRINGS.items():
    if _pairing.comparison is ComparisonType.CIRCUMFERENCE:
        _CIRCUMFERENCE_DIMENSIONS.setdefault(_pairing.body_site, ())
        _CIRCUMFERENCE_DIMENSIONS[_pairing.body_site] += (_dimension,)

SITES_WITH_A_GIRTH_COMPARISON: frozenset[BodySite] = frozenset(_CIRCUMFERENCE_DIMENSIONS)


def dimension_for_site(
    site: BodySite,
    garment_class: GarmentClass,
    intent: FitIntent,
    body_type: BodyType,
) -> GarmentDimension | None:
    """Which garment dimension this class compares this body level against.

    A site can have more than one. The waist is compared against a shirt's
    ``waist_width`` and a trouser's ``waistband_width``; the hip against a
    shirt's ``hem_width`` and a trouser's ``seat_width``. Which one applies
    depends entirely on what the garment is.

    This used to be a flat ``{site: dimension}`` map, which was correct for
    exactly as long as every site had one circumference dimension. The moment
    trousers were added, the later entries silently overwrote the earlier
    ones - so a shirt's waist and hip levels looked up a band that woven
    shirts do not have, found ``None``, and dropped off the 3D body
    altogether. The surface still rendered, and two thirds of the heatmap
    quietly disappeared.

    Resolving it through ``band_for`` instead means the answer comes from the
    same table the engine scores with, so a new garment class cannot
    reintroduce the problem.
    """
    for dimension in _CIRCUMFERENCE_DIMENSIONS.get(site, ()):
        if band_for(garment_class, dimension, intent, body_type) is not None:
            return dimension
    return None


def fit_position(effective_ease_cm: float, band: EaseBand) -> float:
    """Where an ease sits relative to its band, as a signed, scale-free number.

    Zero anywhere inside the band. Negative when tight, positive when loose,
    and reaching -1 or +1 exactly at the boundary where ``classify`` switches
    to TOO_TIGHT or TOO_LOOSE - because both are derived from the same penalty
    rate and the same ``CLASSIFICATION_DROP``.

    This exists so the renderer can shade smoothly without deciding anything.
    States are categorical, so interpolating them between rings would band the
    surface into stripes; interpolating this and mapping it back through the
    same boundaries gives a continuous gradient whose meaning is still fixed
    here rather than in the interface.
    """
    if effective_ease_cm < band.ideal_min_cm:
        shortfall = band.ideal_min_cm - effective_ease_cm
        return -shortfall * band.penalty_per_cm_tight / CLASSIFICATION_DROP
    if effective_ease_cm > band.ideal_max_cm:
        excess = effective_ease_cm - band.ideal_max_cm
        return excess * band.penalty_per_cm_loose / CLASSIFICATION_DROP
    return 0.0


class HeatmapRing(BaseModel):
    """One level of the body, coloured by how the garment fits it."""

    model_config = ConfigDict(frozen=True)

    label: str
    height_fraction: float
    site: BodySite | None = None

    dimension: GarmentDimension
    """The garment dimension whose band this level was judged against."""

    dimension_label: str
    governed_by: str
    """The level whose band was used, which for a derived or interpolated ring
    is the nearest level the fit engine actually scores."""

    states: list[FitState]
    local_ease_cm: list[float]
    """The girth ease each sampled angle is equivalent to, after stretch
    relief - the quantity that was classified."""

    fit_position: list[float]
    """Each angle's signed distance from its band: 0 ideal, -1 the too-tight
    boundary, +1 the too-loose one. For shading only; it decides nothing."""

    raw_local_ease_cm: list[float]
    """The same quantity before relief, which depends only on the geometry.

    Kept separate because relief is capped at the bottom of the band, so the
    effective ease moves when the fit intent moves even though the body and
    the garment have not. Anything asking "did the geometry change?" must read
    this one."""

    ideal_min_cm: float
    ideal_max_cm: float
    mean_ease_cm: float
    mean_raw_ease_cm: float

    ring_ease_cm: float
    """The level's girth ease after relief - garment girth minus body girth.

    This is the quantity ``dominant_state`` classifies, and the quantity the
    fit engine scores for the governing dimension. It needs no radial
    conversion, so the two agree exactly rather than to within a tolerance."""
    dominant_state: FitState
    """What this level mostly is - the state covering the most of the ring.

    This is the figure that must agree with the dimension's score."""

    worst_state: FitState
    """The most severe state present anywhere on the ring.

    A level that is comfortable almost all the way round and cannot close at
    one angle is not a comfortable level, so this is what the interface should
    warn about even when ``dominant_state`` is reassuring."""

    @property
    def worst_angle(self) -> int:
        return min(range(len(self.local_ease_cm)), key=lambda i: self.local_ease_cm[i])


class FitHeatmap(BaseModel):
    """Per-vertex fit states for the whole dressed body.

    The frontend maps these states to colours and does nothing else. There is
    no threshold, no band and no classification in the interface, so there is
    exactly one place the picture's meaning is decided.
    """

    model_config = ConfigDict(frozen=True)

    rings: tuple[HeatmapRing, ...]
    angles: int

    def ring(self, label: str) -> HeatmapRing | None:
        return next((r for r in self.rings if r.label.lower() == label.lower()), None)


def _governing_rings(body: Surface) -> list[SurfaceRing]:
    """Body rings the fit engine has a band for."""
    return [
        r
        for r in body.rings
        if r.site is not None and r.site in SITES_WITH_A_GIRTH_COMPARISON
    ]


def _nearest_governing(ring: SurfaceRing, governing: list[SurfaceRing]) -> SurfaceRing:
    """Which scored level decides a derived or interpolated ring's colour.

    A shoulder, underbust or abdomen ring has no ease band of its own - the
    engine never scores those levels, because no garment dimension is recorded
    for them. Colouring them by the nearest level the engine *does* score is
    the honest option: it says "this region is governed by the chest" rather
    than inventing a target for it.
    """
    return min(governing, key=lambda g: abs(g.height_fraction - ring.height_fraction))


def classify_fit_surface(
    body: Surface,
    shell: Surface,
    undeformed: ClearanceField,
    deformed: ClearanceField,
    deformation: DeformationReport,
    garment: Garment,
    size: GarmentSize,
    profile: BodyProfile,
) -> FitHeatmap | None:
    """Colour every sampled point by the band governing its level.

    ``undeformed`` is the clearance against the garment as measured, which is
    what the band judges: a garment narrower than the body is tight, and the
    fact that it can be stretched onto the body is what the relief term
    expresses, exactly as the fit engine expresses it.

    ``deformed`` is the clearance against the garment as it is rendered, and
    is used for one thing only: deciding where the shell could not be brought
    onto the body at all.
    """
    governing = _governing_rings(body)
    if not governing:
        return None

    body_by_label = {r.label.lower(): r for r in body.rings}
    shell_by_label = {r.label.lower(): r for r in shell.rings}
    deformed_by_label = {r.label.lower(): r for r in deformed.rings}
    still_intersecting = {name.lower() for name in deformation.still_intersecting}

    rings: list[HeatmapRing] = []
    for clearance_ring in undeformed.rings:
        body_ring = body_by_label.get(clearance_ring.label.lower())
        if body_ring is None:
            continue

        governor = (
            body_ring
            if body_ring.site in SITES_WITH_A_GIRTH_COMPARISON
            else _nearest_governing(body_ring, governing)
        )
        assert governor.site is not None
        dimension = dimension_for_site(
            governor.site,
            garment.garment_class,
            profile.fit_intent,
            profile.body_type,
        )
        if dimension is None:
            continue

        band: EaseBand | None = band_for(
            garment.garment_class, dimension, profile.fit_intent, profile.body_type
        )
        if band is None:
            continue

        # The band is a property of the dimension, but the stretch available
        # is a property of the girth being stretched, so capability is taken
        # at this ring rather than at the governing level.
        capability = stretch_capability_cm(
            body_ring.girth_cm, garment.fabric, ComparisonType.CIRCUMFERENCE
        )

        radii = body_ring.radii
        mean_radius = sum(radii) / len(radii)
        deformed_ring = deformed_by_label.get(clearance_ring.label.lower())

        states: list[FitState] = []
        raw_eases: list[float] = []
        eases: list[float] = []
        positions: list[float] = []
        for index, gap in enumerate(clearance_ring.clearances_cm):
            radius = radii[index] if index < len(radii) else mean_radius
            # A degenerate radius would divide by zero; fall back to the ring
            # mean, which is the un-weighted interpretation.
            denominator = radius if radius > 1e-9 else mean_radius
            raw_local = gap * body_ring.girth_cm / denominator
            relief = applied_stretch_cm(raw_local, band.ideal_min_cm, capability)
            effective = raw_local + relief
            raw_eases.append(raw_local)
            eases.append(effective)
            positions.append(fit_position(effective, band))

            unwearable = (
                deformed_ring is not None
                and index < len(deformed_ring.clearances_cm)
                and deformed_ring.clearances_cm[index] < -CANNOT_CLOSE_TOLERANCE_CM
            )
            if unwearable or (clearance_ring.label.lower() in still_intersecting and gap < 0):
                states.append(FitState.CANNOT_CLOSE)
            else:
                states.append(_FROM_CLASSIFICATION[classify(effective, band)])

        counts = Counter(states)
        mean_effective = sum(eases) / len(eases)

        # The level's own verdict comes from the girths, not from averaging
        # the per-angle conversions.
        #
        # Those two are not the same number. A garment shell is rounder than
        # the body beneath it, so it is not a uniform scaling of it, and the
        # mean of the per-angle equivalent eases drifts from the true girth
        # ease by a percent or two - enough, at a band edge, to colour a level
        # one state away from the score the engine gave the same dimension.
        #
        # The girth difference needs no conversion and is exactly what the
        # engine subtracts, so taking it makes the two agree by construction
        # rather than to within a tolerance. The per-angle states are left
        # exactly as computed: they are the spatial detail, and they are what
        # the colour actually paints.
        shell_ring = shell_by_label.get(clearance_ring.label.lower())
        if shell_ring is not None:
            ring_raw = shell_ring.girth_cm - body_ring.girth_cm
        else:
            ring_raw = sum(raw_eases) / len(raw_eases)
        ring_effective = ring_raw + applied_stretch_cm(
            ring_raw, band.ideal_min_cm, capability
        )

        dominant = _FROM_CLASSIFICATION[classify(ring_effective, band)]
        worst = next(s for s in _SEVERITY if s in counts)
        if FitState.CANNOT_CLOSE in counts:
            # Not a judgement that can be averaged: if any part of the shell
            # could not be brought onto the body, the level cannot be worn as
            # measured whatever its girths say.
            dominant = FitState.CANNOT_CLOSE

        rings.append(
            HeatmapRing(
                label=clearance_ring.label,
                height_fraction=clearance_ring.height_fraction,
                site=body_ring.site,
                dimension=dimension,
                dimension_label=PAIRINGS[dimension].label,
                governed_by=governor.label,
                states=states,
                fit_position=positions,
                local_ease_cm=eases,
                raw_local_ease_cm=raw_eases,
                ideal_min_cm=band.ideal_min_cm,
                ideal_max_cm=band.ideal_max_cm,
                mean_ease_cm=mean_effective,
                ring_ease_cm=ring_effective,
                mean_raw_ease_cm=sum(raw_eases) / len(raw_eases),
                dominant_state=dominant,
                worst_state=worst,
            )
        )

    if not rings:
        return None
    return FitHeatmap(rings=tuple(rings), angles=undeformed.angles)
