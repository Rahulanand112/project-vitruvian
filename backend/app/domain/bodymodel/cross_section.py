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
from app.domain.enums import BodySite, BodyType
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
    girth_cm: float = Field(gt=0, description="Girth: shape_coefficient x ellipse perimeter.")
    source: SectionSource
    shape_coefficient: float = Field(
        default=1.0,
        gt=0,
        description="Correction from the elliptical model to this person's real outline.",
    )
    """How much this cross-section's true perimeter exceeds the ellipse's.

    A torso is not an ellipse - the back is flatter than the front - so the
    elliptical estimate is systematically off by an amount that varies from
    person to person. 1.0 means uncorrected: the raw geometric result, which
    is what an uncalibrated system must report.

    Solved from a single tape measurement, then applied to that person's other
    sections. The measured width and depth are left alone, because they came
    from the silhouette and are not what was wrong.
    """

    @property
    def aspect_ratio(self) -> float:
        return self.depth_cm / self.width_cm

    @property
    def is_calibrated(self) -> bool:
        return self.shape_coefficient != 1.0


class BodyModel(BaseModel):
    """A complete stack of cross-sections, ready to render or to compare."""

    model_config = ConfigDict(frozen=True)

    height_cm: float
    body_type: BodyType = BodyType.MALE
    """Which proportional assumptions this model was built from.

    Carried on the model rather than passed alongside it, so a surface built
    from it cannot accidentally be shaped with the other body type's
    constants.
    """

    sections: tuple[CrossSection, ...]
    shoulder_width_cm: float | None = None
    sleeve_length_cm: float | None = None
    upper_arm_girth_cm: float | None = None
    """Carried so the rendered arm is the measured arm.

    The renderer used to size the arm as a fraction of chest width while
    the fit engine scored the real measurement against the cuff. The two
    then described different arms, and a sleeve drawn against the measured
    girth looked baggy on a heuristic one.
    """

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

_FEMALE_SECTION_GEOMETRY: dict[BodySite, tuple[str, float, float]] = {
    # Height fractions sit slightly higher through the trunk and the hip
    # slightly lower, matching the female anatomical levels in
    # ``measurement/anatomy.py``. The depth-to-width ratios are the part that
    # matters most visually: they decide the width/depth split when only a
    # girth is known, so they are what makes a typed-in female profile render
    # as a female silhouette rather than a narrow male one.
    BodySite.NECK_GIRTH: ("Neck", 0.142, 0.95),
    BodySite.CHEST_GIRTH: ("Chest", 0.232, 0.80),
    BodySite.WAIST_GIRTH: ("Waist", 0.372, 0.76),
    BodySite.HIP_GIRTH: ("Hip", 0.512, 0.72),
}
"""Female section placement and aspect ratios.

Three stated assumptions, each visible in the rendered body:

- **Bust 0.80 deep-to-wide** against the male chest's 0.72. A female chest
  section at the same girth is deeper front-to-back and correspondingly
  narrower across, because the circumference is carried forward at the bust
  rather than spread across a broad rib cage.
- **Waist 0.76**, marginally shallower than the male 0.78, giving a slightly
  wider and flatter waist section for the same girth.
- **Hip 0.72** against the male 0.75: a female hip at the same girth is wider
  across and shallower front-to-back, which is the single clearest
  width-versus-depth difference between the two bodies.

None of these changes a girth. They only decide how a measured perimeter is
split between width and depth when the depth was not observed directly - and
when a side photograph *is* available, the measured depth overrides them
entirely.
"""

SECTION_GEOMETRY_BY_BODY_TYPE: dict[BodyType, dict[BodySite, tuple[str, float, float]]] = {
    BodyType.MALE: _SECTION_GEOMETRY,
    BodyType.FEMALE: _FEMALE_SECTION_GEOMETRY,
}


def section_geometry_for(
    body_type: BodyType = BodyType.MALE,
) -> dict[BodySite, tuple[str, float, float]]:
    """Section placement and aspect ratios for a body type."""
    return SECTION_GEOMETRY_BY_BODY_TYPE[body_type]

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
    geometry = section_geometry_for(profile.body_type)

    for site in _STACK_ORDER:
        measurement = profile.get(site)
        if measurement is None:
            continue

        label, height_fraction, ratio = geometry[site]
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
        body_type=profile.body_type,
        sections=tuple(sections),
        shoulder_width_cm=profile.value(BodySite.SHOULDER_WIDTH),
        sleeve_length_cm=profile.value(BodySite.SLEEVE_LENGTH),
        upper_arm_girth_cm=profile.value(BodySite.UPPER_ARM_GIRTH),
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
    geometry = section_geometry_for(profile.body_type)

    for site in _STACK_ORDER:
        measurement = profile.get(site)
        if measurement is None:
            continue

        existing = by_site.get(site)
        if existing is not None:
            sections.append(scale_section_to_girth(existing, measurement.value_cm))
            continue

        label, height_fraction, ratio = geometry[site]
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
        body_type=profile.body_type,
        sections=tuple(sections),
        shoulder_width_cm=profile.value(BodySite.SHOULDER_WIDTH),
        sleeve_length_cm=profile.value(BodySite.SLEEVE_LENGTH),
        upper_arm_girth_cm=profile.value(BodySite.UPPER_ARM_GIRTH),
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


class Correction(BaseModel):
    """One measurement's before and after under a calibration."""

    model_config = ConfigDict(frozen=True)

    site: BodySite
    label: str
    before_cm: float
    after_cm: float

    @property
    def delta_cm(self) -> float:
        return self.after_cm - self.before_cm


def solve_calibration(
    sections: tuple[CrossSection, ...], site: BodySite, measured_girth_cm: float
) -> float:
    """Recover the shape coefficient from one tape measurement.

    The section named by ``site`` is compared against what the tape actually
    read, and the ratio is the factor reconciling the elliptical model with
    this person's real outline.
    """
    if measured_girth_cm <= 0:
        raise ValueError("measured girth must be positive")

    target = next((s for s in sections if s.site is site), None)
    if target is None:
        raise ValueError(
            f"no cross-section was measured at {site.value.replace('_', ' ')}, "
            f"so there is nothing to calibrate against"
        )

    # Divide by the *uncalibrated* geometry, so calibrating twice converges
    # rather than compounding.
    uncalibrated = ellipse_perimeter(target.width_cm / 2.0, target.depth_cm / 2.0)
    if uncalibrated <= 0:  # pragma: no cover - impossible for positive axes
        raise ValueError("degenerate cross-section")

    return measured_girth_cm / uncalibrated


def apply_calibration(
    sections: tuple[CrossSection, ...], coefficient: float
) -> tuple[tuple[CrossSection, ...], tuple[Correction, ...]]:
    """Apply one shape coefficient to every section, and report what changed.

    Width and depth are **not** touched. They came from the silhouette and
    were not the source of the error; what the coefficient corrects is the
    assumption that the outline between them is an ellipse.
    """
    if coefficient <= 0:
        raise ValueError("shape coefficient must be positive")

    corrected: list[CrossSection] = []
    corrections: list[Correction] = []

    for section in sections:
        geometric = ellipse_perimeter(section.width_cm / 2.0, section.depth_cm / 2.0)
        after = geometric * coefficient

        corrected.append(
            section.model_copy(update={"girth_cm": after, "shape_coefficient": coefficient})
        )
        corrections.append(
            Correction(
                site=section.site,
                label=section.label,
                before_cm=section.girth_cm,
                after_cm=after,
            )
        )

    return tuple(corrected), tuple(corrections)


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
