"""The cross-section body model.

This is the representation the whole system is built around. A body is a stack
of elliptical cross-sections: each has a height on the body, a width, a depth,
and therefore a girth. The same structure serves three purposes that are
normally three separate subsystems:

* **Measurement** - girth is the ellipse's perimeter.
* **Visualisation** - the 3D torso is a surface lofted through the stack.
* **Fit** - garment rings, built the same way from flat garment measurements,
  are compared against body rings at the same height.

Because all three read the same object, the picture and the numbers cannot
disagree. Rotating the avatar shows the geometry the fit engine actually
reasoned over, not an artist's impression of it.

Sections can be built two ways. From a capture, width and depth are both
measured from silhouettes. From a profile of girths alone - a user who typed
their measurements, or corrected them - the split between width and depth is
recovered using a documented shape assumption. Which of the two happened is
recorded on every section, and the interface says so.
"""

from __future__ import annotations

import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.domain.body import BodyProfile
from app.domain.enums import BodySite
from app.domain.measurement.geometry import ellipse_perimeter

SectionSource = Literal["measured", "derived"]


class CrossSection(BaseModel):
    """One elliptical slice through the body."""

    model_config = ConfigDict(frozen=True)

    site: BodySite
    label: str
    height_fraction: float = Field(
        ge=0.0,
        le=1.0,
        description="Position down the body: 0 is the crown, 1 the soles.",
    )
    width_cm: float = Field(gt=0, description="Side-to-side extent.")
    depth_cm: float = Field(gt=0, description="Front-to-back extent.")
    girth_cm: float = Field(gt=0, description="Perimeter of the ellipse.")
    source: SectionSource

    @property
    def aspect_ratio(self) -> float:
        return self.depth_cm / self.width_cm


class BodyModel(BaseModel):
    """A complete stack of cross-sections, ready to render or to compare."""

    model_config = ConfigDict(frozen=True)

    height_cm: float
    sections: tuple[CrossSection, ...]
    shoulder_width_cm: float | None = None
    sleeve_length_cm: float | None = None

    def section(self, site: BodySite) -> CrossSection | None:
        return next((s for s in self.sections if s.site is site), None)

    @property
    def is_fully_measured(self) -> bool:
        return all(s.source == "measured" for s in self.sections)


# ---------------------------------------------------------------------------
# Where each section sits, and how a girth is split into width and depth.
#
# The height fractions are measured from the crown and are proportions of
# stature. They are project assumptions consistent with adult proportions;
# the aspect ratios likewise. Both are stated here rather than inline so a
# validation study has one place to correct.
# ---------------------------------------------------------------------------

_SECTION_GEOMETRY: dict[BodySite, tuple[str, float, float]] = {
    # site: (label, height fraction from crown, depth-to-width ratio)
    BodySite.NECK_GIRTH: ("Neck", 0.145, 0.95),
    BodySite.CHEST_GIRTH: ("Chest", 0.240, 0.72),
    BodySite.WAIST_GIRTH: ("Waist", 0.380, 0.78),
    BodySite.HIP_GIRTH: ("Hip", 0.500, 0.75),
}

_STACK_ORDER: tuple[BodySite, ...] = (
    BodySite.NECK_GIRTH,
    BodySite.CHEST_GIRTH,
    BodySite.WAIST_GIRTH,
    BodySite.HIP_GIRTH,
)


def split_girth(girth_cm: float, depth_to_width: float) -> tuple[float, float]:
    """Recover a width and depth from a girth and an assumed aspect ratio.

    A circumference alone does not determine a cross-section: many ellipses
    share a perimeter. Given the ratio of depth to width, though, the pair is
    fixed, and can be found by scaling a unit ellipse of that shape until its
    perimeter matches.

    The ellipse perimeter scales linearly with size, so no iteration is
    needed: compute the perimeter at unit width and scale by the ratio of the
    target to it.
    """
    if girth_cm <= 0:
        raise ValueError("girth must be positive")
    if depth_to_width <= 0:
        raise ValueError("depth-to-width ratio must be positive")

    unit_perimeter = ellipse_perimeter(0.5, depth_to_width / 2.0)
    if unit_perimeter <= 0:  # pragma: no cover - unreachable for positive input
        raise ValueError("degenerate cross-section")

    width = girth_cm / unit_perimeter
    return width, width * depth_to_width


def model_from_profile(profile: BodyProfile) -> BodyModel:
    """Build a cross-section model from a profile of girths.

    Used when measurements were typed or corrected by hand: only the girth is
    known, so the width/depth split comes from the documented aspect ratios
    and each section is marked ``derived``.
    """
    sections: list[CrossSection] = []

    for site in _STACK_ORDER:
        measurement = profile.get(site)
        if measurement is None:
            continue

        label, height_fraction, ratio = _SECTION_GEOMETRY[site]
        width, depth = split_girth(measurement.value_cm, ratio)

        sections.append(
            CrossSection(
                site=site,
                label=label,
                height_fraction=height_fraction,
                width_cm=width,
                depth_cm=depth,
                girth_cm=measurement.value_cm,
                source="derived",
            )
        )

    return BodyModel(
        height_cm=profile.height_cm,
        sections=tuple(sections),
        shoulder_width_cm=profile.value(BodySite.SHOULDER_WIDTH),
        sleeve_length_cm=profile.value(BodySite.SLEEVE_LENGTH),
    )


def model_from_measured_sections(
    profile: BodyProfile, measured: tuple[CrossSection, ...]
) -> BodyModel:
    """Build the model from sections a capture actually measured.

    Each measured section is rescaled to the girth currently in the profile,
    which may differ if the user corrected it. Scaling both axes equally keeps
    the *shape* that was measured while meeting the *size* that was entered -
    so a correction moves the avatar without deforming it into an assumed
    aspect ratio.

    Sections with no corresponding girth in the profile are dropped, and any
    girth with no measured section falls back to the derived split, so a
    partially measured body still produces a complete model.
    """
    by_site = {section.site: section for section in measured}
    sections: list[CrossSection] = []

    for site in _STACK_ORDER:
        measurement = profile.get(site)
        if measurement is None:
            continue

        existing = by_site.get(site)
        if existing is not None:
            sections.append(scale_section_to_girth(existing, measurement.value_cm))
            continue

        label, height_fraction, ratio = _SECTION_GEOMETRY[site]
        width, depth = split_girth(measurement.value_cm, ratio)
        sections.append(
            CrossSection(
                site=site,
                label=label,
                height_fraction=height_fraction,
                width_cm=width,
                depth_cm=depth,
                girth_cm=measurement.value_cm,
                source="derived",
            )
        )

    sections.sort(key=lambda section: section.height_fraction)

    return BodyModel(
        height_cm=profile.height_cm,
        sections=tuple(sections),
        shoulder_width_cm=profile.value(BodySite.SHOULDER_WIDTH),
        sleeve_length_cm=profile.value(BodySite.SLEEVE_LENGTH),
    )


def scale_section_to_girth(section: CrossSection, girth_cm: float) -> CrossSection:
    """Resize a section to a new girth, preserving its shape.

    When a user corrects a chest measurement, the cross-section must follow -
    otherwise the avatar would stop matching the numbers beside it. Scaling
    both axes by the same factor keeps the shape that was measured while
    meeting the girth that was entered.
    """
    if girth_cm <= 0:
        raise ValueError("girth must be positive")

    factor = girth_cm / section.girth_cm
    return section.model_copy(
        update={
            "width_cm": section.width_cm * factor,
            "depth_cm": section.depth_cm * factor,
            "girth_cm": girth_cm,
        }
    )


def ellipse_points(section: CrossSection, segments: int = 32) -> list[tuple[float, float]]:
    """Sample the section's outline, for rendering or debugging.

    Returns (x, z) pairs in centimetres, centred on the body's axis, going
    anticlockwise from the subject's right.
    """
    if segments < 3:
        raise ValueError("an outline needs at least three points")

    a = section.width_cm / 2.0
    b = section.depth_cm / 2.0
    return [
        (a * math.cos(2 * math.pi * i / segments), b * math.sin(2 * math.pi * i / segments))
        for i in range(segments)
    ]
