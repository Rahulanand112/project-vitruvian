"""How a garment is put together: panels and seams.

A garment is not a tube. It is flat panels joined at seams, and where those
seams fall is what a pattern actually specifies. The shell already samples the
outlines, so splitting it into the pieces it would really be cut from costs
almost nothing and makes the render show construction rather than a sock.

**Every landmark here is placed by a dimension the catalogue records.** No seam
sits where it does for the look of it: a garment with no sleeve gets no
armhole, one with no shoulder width gets no shoulder seam, and each seam
carries the measurement that placed it so the interface can say so.

What this is not: a pattern. Real patterns have darts, eases distributed
unevenly around a curve, seam allowances, and grainlines. None of that is
recorded anywhere in this system, so none of it is drawn.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.domain.bodymodel.surface import Surface, SurfaceRing

__all__ = [
    "Panel",
    "Seam",
    "SeamKind",
    "build_seams",
    "split_panels",
]


class SeamKind(StrEnum):
    """The seams a shirt is actually built from."""

    SHOULDER = "shoulder"
    """Across the top, joining the front panel to the back."""

    SIDE = "side"
    """Down the left and right, joining the front panel to the back."""

    ARMHOLE = "armhole"
    """Where a sleeve is set into the body."""

    HEM = "hem"
    """The finished bottom edge."""

    COLLAR = "collar"
    """Where the collar is joined to the neckline."""


class Seam(BaseModel):
    """One seam, as a path over the garment.

    ``points`` are ``(x, z, height_fraction)`` in the same centimetre space as
    every outline, so a renderer can draw a seam without knowing anything about
    how it was derived.
    """

    model_config = ConfigDict(frozen=True)

    kind: SeamKind
    label: str
    points: list[tuple[float, float, float]]
    derived_from: str = Field(description="Which garment measurement placed this seam.")


class Panel(BaseModel):
    """One piece of cloth the garment would be cut from.

    A panel is a contiguous angular span of the torso rings, recorded as
    indices into the outlines rather than as duplicated geometry - the points
    already exist and copying them would let the two drift apart.
    """

    model_config = ConfigDict(frozen=True)

    name: str
    start_angle: int = Field(description="First angular sample, inclusive.")
    end_angle: int = Field(description="Last angular sample, inclusive; may wrap.")
    ring_labels: list[str]

    @property
    def spans_seam(self) -> bool:
        """Whether this panel wraps past the start of the sample order."""
        return self.end_angle >= self.start_angle + 1 and self.end_angle > self.start_angle


def split_panels(torso: Surface) -> tuple[Panel, ...]:
    """Divide the torso into the front and back panels it is cut from.

    The split is at the wearer's left and right - a quarter and three quarters
    of the way round - because that is where a side seam falls on a shirt with
    no shaping, which is the only kind this system has measurements for.

    Sampling starts at the wearer's left and runs towards the front, so the
    front panel is the middle half of each ring and the back panel wraps the
    two ends.
    """
    if not torso.rings:
        return ()

    angles = len(torso.rings[0].points)
    quarter = angles // 4
    labels = [ring.label for ring in torso.rings]

    return (
        Panel(
            name="front",
            start_angle=quarter,
            end_angle=3 * quarter,
            ring_labels=labels,
        ),
        Panel(
            name="back",
            start_angle=3 * quarter,
            end_angle=quarter + angles,
            ring_labels=labels,
        ),
    )


def build_seams(
    torso: Surface,
    *,
    collar: SurfaceRing | None = None,
    sleeve_origins: tuple[tuple[int, float, float, list[tuple[float, float]]], ...] = (),
    has_shoulder_measurement: bool = False,
    has_body_length: bool = False,
) -> tuple[Seam, ...]:
    """Trace the seams the recorded measurements place.

    ``sleeve_origins`` carries ``(side, origin_x_cm, height_fraction, outline)``
    per sleeve, so this module needs to know nothing about how a sleeve is
    built - only where it leaves the body.
    """
    if not torso.rings:
        return ()

    angles = len(torso.rings[0].points)
    quarter = angles // 4
    seams: list[Seam] = []

    def at(ring: SurfaceRing, index: int) -> tuple[float, float, float]:
        x, z = ring.points[index % len(ring.points)]
        return (x, z, ring.height_fraction)

    # --- side seams: straight down the left-right axis ---------------------
    for name, index in (("left", 0), ("right", angles // 2)):
        seams.append(
            Seam(
                kind=SeamKind.SIDE,
                label=f"{name} side seam",
                points=[at(ring, index) for ring in torso.rings],
                derived_from="chest, waist and hem widths",
            )
        )

    # --- shoulder seams: across the top ring, side towards the neck --------
    top = torso.rings[0]
    if has_shoulder_measurement and top.label.lower() == "shoulder":
        for name, start, direction in (("left", 0, 1), ("right", angles // 2, -1)):
            seams.append(
                Seam(
                    kind=SeamKind.SHOULDER,
                    label=f"{name} shoulder seam",
                    points=[
                        at(top, (start + direction * step) % angles)
                        for step in range(quarter // 2 + 1)
                    ],
                    derived_from="shoulder width",
                )
            )

    # --- armholes: a closed loop where each sleeve leaves the body ---------
    for side, origin_x, height, outline in sleeve_origins:
        seams.append(
            Seam(
                kind=SeamKind.ARMHOLE,
                label=("left" if side > 0 else "right") + " armhole",
                points=[(x + origin_x, z, height) for x, z in outline],
                derived_from="sleeve length and the wearer's upper-arm girth",
            )
        )

    # --- hem: the finished bottom edge -------------------------------------
    hem_ring = torso.rings[-1]
    seams.append(
        Seam(
            kind=SeamKind.HEM,
            label="hem",
            points=[at(hem_ring, index) for index in range(angles)],
            derived_from="body length" if has_body_length else "hem width",
        )
    )

    # --- collar join -------------------------------------------------------
    if collar is not None:
        seams.append(
            Seam(
                kind=SeamKind.COLLAR,
                label="collar join",
                points=[(x, z, collar.height_fraction) for x, z in collar.points],
                derived_from="collar width",
            )
        )

    return tuple(seams)
