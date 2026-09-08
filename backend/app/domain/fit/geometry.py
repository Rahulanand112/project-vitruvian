"""Turning a clearance field into something the fit result can report.

The fit engine works in girths and eases: single numbers per body level. The
surface model works in outlines: a radius at every angle. This module is the
join between them, and it exists to answer one question the ease figures
cannot - *where around the body* is the garment closest?

It deliberately does not compute a score. Clearance is derived from the same
girths the eases come from, so a clearance-based score would be the ease score
wearing a different hat.
"""

from __future__ import annotations

import math

from app.domain.bodymodel.deformation import DeformationReport, RingDeformation
from app.domain.bodymodel.surface import ClearanceField, ClearanceRing, ContactState
from app.domain.fit.trace import ClearanceSummary, RegionClearance

# Where each angle sits on the body. The outline sampler places +z forward and
# +x to the wearer's left (theta = 2*pi*i/angles, x = cos, z = sin), so the
# cardinal directions fall at quarter turns.
_TIGHT_STATES = frozenset(
    {
        ContactState.INTERSECTING.value,
        ContactState.CONTACT.value,
        ContactState.CLOSE.value,
    }
)
"""States that count as the garment being felt at that point."""

_DIRECTIONS: tuple[tuple[float, str], ...] = (
    (0.0, "the wearer's left side"),
    (0.5 * math.pi, "the front"),
    (math.pi, "the wearer's right side"),
    (1.5 * math.pi, "the back"),
)


def direction_at(index: int, angles: int) -> str:
    """Name the nearest cardinal direction to one angular sample."""
    if angles <= 0:
        raise ValueError("an outline needs at least one angular sample")
    theta = 2.0 * math.pi * (index % angles) / angles

    def separation(target: float) -> float:
        # Angular distance the short way round, so 350 degrees is near 0.
        gap = abs(theta - target) % (2.0 * math.pi)
        return min(gap, 2.0 * math.pi - gap)

    return min(_DIRECTIONS, key=lambda d: separation(d[0]))[1]


def summarise_ring(
    ring: ClearanceRing,
    angles: int,
    deformation: RingDeformation | None = None,
) -> RegionClearance:
    """Reduce one level's clearances to the figures a report can carry.

    ``deformation`` is the record for this same level, when the fabric had to
    stretch onto the body here. It is carried through rather than recomputed
    so the region's account of itself and the geometry agree.
    """
    tightest_index = min(range(len(ring.clearances_cm)), key=lambda i: ring.clearances_cm[i])
    states = ring.states
    tight = sum(1 for s in states if s in _TIGHT_STATES)
    loose = sum(1 for s in states if s == ContactState.LOOSE.value)

    return RegionClearance(
        label=ring.label,
        minimum_cm=ring.minimum_cm,
        mean_cm=ring.mean_cm,
        maximum_cm=ring.maximum_cm,
        tightest_direction=direction_at(tightest_index, angles),
        intersects=ring.intersects,
        state=ring.dominant_state,
        tight_fraction=tight / len(states),
        loose_fraction=loose / len(states),
        deformed=bool(deformation and deformation.stretch_used_cm > 1e-6),
        tension=deformation.tension if deformation else 0.0,
    )


def summarise_clearance(
    field: ClearanceField, deformation: DeformationReport | None = None
) -> ClearanceSummary:
    """Reduce a full clearance field to a per-level summary.

    Measured and derived levels are reported; interpolated ones are not. The
    field also contains rings inserted purely to keep the rendered surface
    smooth, and naming one of those in a written explanation would present a
    rendering artefact as an anatomical finding.

    Derived levels - the shoulder and the abdomen - do belong here. Neither
    has a girth anyone measured, but both are anatomical places a garment can
    be tight, and the shoulder in particular is where a shirt fails first.
    """
    measured = [ring for ring in field.rings if ring.origin in ("measured", "derived")]
    by_label = (
        {r.label: r for r in deformation.rings} if deformation is not None else {}
    )
    regions = tuple(
        summarise_ring(ring, field.angles, by_label.get(ring.label)) for ring in measured
    )

    tightest = min(regions, key=lambda r: r.minimum_cm) if regions else None
    return ClearanceSummary(
        regions=regions,
        angles=field.angles,
        tightest_region=tightest.label if tightest else None,
        any_intersection=any(r.intersects for r in regions),
    )
