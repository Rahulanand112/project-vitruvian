"""What a body measurement is allowed to be, and what deserves a second look.

Two different questions get two different answers here, because conflating
them is how a system ends up either accepting nonsense or refusing real
people.

**Hard bounds** catch mistakes rather than describe bodies. A 1000 cm chest is
millimetres typed as centimetres; a 3 cm waist is a slipped decimal point. A
value outside these is rejected at the API boundary, because every figure the
engine prints downstream - ease, score, verdict, the colour of the 3D body -
would otherwise be computed confidently from a typo. They are deliberately far
wider than any population range, so they reject arithmetic errors and nothing
else.

**Typical bounds** are the range this project's own proportional model was
written around: the starting-point figures, the anatomical level positions and
the cross-section shapes in :mod:`app.domain.bodymodel`. Outside them the
geometry still runs and the measurability invariant still holds - the rendered
body still matches the girths given - but the *shape* assumptions were not
chosen with that body in mind. So a value outside the typical range is
flagged for the user to confirm, never rejected and never silently altered.

They are **not** a population claim and not a health judgement. No
anthropometric survey has been consulted; nothing here says a body outside
these figures is unusual, wrong, or anything else. It says this project's
modelling assumptions were not written for it.

**Relationship checks** are the third tier, and they are only ever warnings.
A single value can be a typo in isolation; two values that disagree with each
other usually mean one of them was measured at the wrong place - a shoulder
taken point-to-point instead of across the back, say. That is worth saying out
loud and never worth refusing, because unusual proportions are exactly the
case this project exists to handle well.
"""

from __future__ import annotations

from collections.abc import Mapping

from pydantic import BaseModel, ConfigDict

from app.domain.enums import BodySite, BodyType, site_label

# ---------------------------------------------------------------------------
# Hard bounds: mistake detection, not anatomy
# ---------------------------------------------------------------------------

_HARD_BOUNDS: dict[BodySite, tuple[float, float]] = {
    BodySite.HEIGHT: (120.0, 230.0),
    BodySite.NECK_GIRTH: (20.0, 70.0),
    BodySite.SHOULDER_WIDTH: (25.0, 70.0),
    BodySite.CHEST_GIRTH: (50.0, 200.0),
    BodySite.WAIST_GIRTH: (40.0, 200.0),
    BodySite.HIP_GIRTH: (50.0, 200.0),
    BodySite.UPPER_ARM_GIRTH: (15.0, 80.0),
    BodySite.BACK_WIDTH: (20.0, 70.0),
    BodySite.SLEEVE_LENGTH: (35.0, 100.0),
    BodySite.TORSO_LENGTH: (25.0, 80.0),
    BodySite.OUTSEAM_TO_HIP: (25.0, 90.0),
    BodySite.THIGH_GIRTH: (25.0, 120.0),
    BodySite.KNEE_GIRTH: (20.0, 80.0),
    BodySite.ANKLE_GIRTH: (12.0, 60.0),
    BodySite.INSEAM: (40.0, 120.0),
    BodySite.RISE: (15.0, 50.0),
}


# ---------------------------------------------------------------------------
# Typical bounds: the range this project's proportions were written around
# ---------------------------------------------------------------------------

_TYPICAL_MALE: dict[BodySite, tuple[float, float]] = {
    BodySite.HEIGHT: (150.0, 200.0),
    BodySite.NECK_GIRTH: (33.0, 48.0),
    BodySite.SHOULDER_WIDTH: (38.0, 52.0),
    BodySite.CHEST_GIRTH: (80.0, 130.0),
    BodySite.WAIST_GIRTH: (65.0, 130.0),
    BodySite.HIP_GIRTH: (80.0, 128.0),
    BodySite.UPPER_ARM_GIRTH: (24.0, 42.0),
    BodySite.BACK_WIDTH: (33.0, 48.0),
    BodySite.SLEEVE_LENGTH: (55.0, 70.0),
    BodySite.TORSO_LENGTH: (38.0, 52.0),
    BodySite.OUTSEAM_TO_HIP: (48.0, 64.0),
    BodySite.THIGH_GIRTH: (45.0, 70.0),
    BodySite.KNEE_GIRTH: (33.0, 48.0),
    BodySite.ANKLE_GIRTH: (20.0, 30.0),
    BodySite.INSEAM: (70.0, 90.0),
    BodySite.RISE: (24.0, 34.0),
}

_TYPICAL_FEMALE: dict[BodySite, tuple[float, float]] = {
    BodySite.HEIGHT: (140.0, 190.0),
    BodySite.NECK_GIRTH: (28.0, 42.0),
    BodySite.SHOULDER_WIDTH: (33.0, 47.0),
    BodySite.CHEST_GIRTH: (72.0, 125.0),
    BodySite.WAIST_GIRTH: (55.0, 120.0),
    BodySite.HIP_GIRTH: (78.0, 135.0),
    BodySite.UPPER_ARM_GIRTH: (21.0, 40.0),
    BodySite.BACK_WIDTH: (29.0, 43.0),
    BodySite.SLEEVE_LENGTH: (50.0, 66.0),
    BodySite.TORSO_LENGTH: (34.0, 48.0),
    BodySite.OUTSEAM_TO_HIP: (44.0, 60.0),
    BodySite.THIGH_GIRTH: (45.0, 72.0),
    BodySite.KNEE_GIRTH: (32.0, 46.0),
    BodySite.ANKLE_GIRTH: (19.0, 28.0),
    BodySite.INSEAM: (65.0, 85.0),
    BodySite.RISE: (23.0, 33.0),
}

_TYPICAL_BY_BODY_TYPE: dict[BodyType, dict[BodySite, tuple[float, float]]] = {
    BodyType.MALE: _TYPICAL_MALE,
    BodyType.FEMALE: _TYPICAL_FEMALE,
}

_HARD_NOTE = (
    "Outside this range the value is almost certainly a typing mistake - "
    "millimetres entered as centimetres, or a misplaced decimal point - so it "
    "is refused rather than analysed."
)

_TYPICAL_NOTE = (
    "This project's proportional model, level positions and section shapes "
    "were written around this range. A value outside it is still used exactly "
    "as given; it is flagged only so you can confirm it was measured where "
    "this system expects. It is not a statement about bodies."
)


class MeasurementRange(BaseModel):
    """The bounds for one site, for one body type."""

    model_config = ConfigDict(frozen=True)

    site: BodySite
    label: str
    min_cm: float
    max_cm: float
    typical_min_cm: float
    typical_max_cm: float
    step_cm: float = 0.5
    hard_note: str = _HARD_NOTE
    typical_note: str = _TYPICAL_NOTE

    def rejects(self, value_cm: float) -> bool:
        return not (self.min_cm <= value_cm <= self.max_cm)

    def is_typical(self, value_cm: float) -> bool:
        return self.typical_min_cm <= value_cm <= self.typical_max_cm


def range_for(site: BodySite, body_type: BodyType = BodyType.MALE) -> MeasurementRange:
    """The bounds for one site, labelled as this body type names it."""
    hard_min, hard_max = _HARD_BOUNDS[site]
    typical_min, typical_max = _TYPICAL_BY_BODY_TYPE[body_type][site]
    return MeasurementRange(
        site=site,
        label=site_label(site, body_type),
        min_cm=hard_min,
        max_cm=hard_max,
        typical_min_cm=typical_min,
        typical_max_cm=typical_max,
        step_cm=1.0 if site is BodySite.HEIGHT else 0.5,
    )


def ranges_for(body_type: BodyType = BodyType.MALE) -> tuple[MeasurementRange, ...]:
    """Every site's bounds, in the order :class:`BodySite` declares them."""
    return tuple(range_for(site, body_type) for site in BodySite)


def rejection_reason(
    site: BodySite, value_cm: float, body_type: BodyType = BodyType.MALE
) -> str | None:
    """Why this value cannot be analysed, or ``None`` if it can.

    Only hard bounds reject. A value that is merely atypical returns ``None``
    here and is reported by :func:`warnings_for` instead.
    """
    bounds = range_for(site, body_type)
    if not bounds.rejects(value_cm):
        return None
    return (
        f"{bounds.label.lower()} of {value_cm:g} cm is outside the "
        f"{bounds.min_cm:g}-{bounds.max_cm:g} cm range this system can analyse. "
        f"{_HARD_NOTE}"
    )


# ---------------------------------------------------------------------------
# Warnings
# ---------------------------------------------------------------------------


class MeasurementWarning(BaseModel):
    """Something worth confirming about a measurement, or about two together.

    Never a refusal and never a correction. ``sites`` names every measurement
    the warning is about, so the interface can mark the right rows rather than
    printing a sentence the user has to map back onto a form themselves.
    """

    model_config = ConfigDict(frozen=True)

    sites: tuple[BodySite, ...]
    message: str
    detail: str


def _atypical_warning(
    site: BodySite, value_cm: float, body_type: BodyType
) -> MeasurementWarning | None:
    bounds = range_for(site, body_type)
    if bounds.is_typical(value_cm):
        return None
    direction = "above" if value_cm > bounds.typical_max_cm else "below"
    return MeasurementWarning(
        sites=(site,),
        message=(
            f"{bounds.label} of {value_cm:g} cm is {direction} the "
            f"{bounds.typical_min_cm:g}-{bounds.typical_max_cm:g} cm range this "
            f"model's proportions were written around."
        ),
        detail=_TYPICAL_NOTE,
    )


def _ratio_warnings(
    values: Mapping[BodySite, float], body_type: BodyType
) -> list[MeasurementWarning]:
    """Pairs of measurements that disagree with each other.

    Each rule below describes a measuring mistake it is meant to catch. None
    of them is a statement about what a body may be: every one of them fires
    as a question, and the value is used unchanged either way.
    """
    found: list[MeasurementWarning] = []

    chest = values.get(BodySite.CHEST_GIRTH)
    neck = values.get(BodySite.NECK_GIRTH)
    shoulder = values.get(BodySite.SHOULDER_WIDTH)
    arm = values.get(BodySite.UPPER_ARM_GIRTH)
    sleeve = values.get(BodySite.SLEEVE_LENGTH)
    to_hip = values.get(BodySite.OUTSEAM_TO_HIP)
    height = values.get(BodySite.HEIGHT)
    hip = values.get(BodySite.HIP_GIRTH)
    chest_name = site_label(BodySite.CHEST_GIRTH, body_type).lower()

    if chest is not None and neck is not None and neck >= chest / 2.0:
        found.append(
            MeasurementWarning(
                sites=(BodySite.NECK_GIRTH, BodySite.CHEST_GIRTH),
                message=(
                    f"The neck measurement is at least half the {chest_name} "
                    f"measurement ({neck:g} cm against {chest:g} cm)."
                ),
                detail=(
                    "Usually this means the tape went around the shoulders rather "
                    "than the base of the neck, or the two values were entered in "
                    "the wrong rows. Both are used exactly as given."
                ),
            )
        )

    if chest is not None and shoulder is not None and shoulder * 2.0 >= chest:
        found.append(
            MeasurementWarning(
                sites=(BodySite.SHOULDER_WIDTH, BodySite.CHEST_GIRTH),
                message=(
                    f"The shoulder span is at least half the {chest_name} girth "
                    f"({shoulder:g} cm against {chest:g} cm)."
                ),
                detail=(
                    "The shoulder measurement this system wants runs across the "
                    "back surface from one shoulder point to the other, not around "
                    "anything and not down the arm. A span that large relative to "
                    "the chest usually means a different measurement was taken."
                ),
            )
        )

    if chest is not None and arm is not None and arm >= chest / 2.0:
        found.append(
            MeasurementWarning(
                sites=(BodySite.UPPER_ARM_GIRTH, BodySite.CHEST_GIRTH),
                message=(
                    f"The upper arm girth is at least half the {chest_name} girth "
                    f"({arm:g} cm against {chest:g} cm)."
                ),
                detail=(
                    "The upper arm is measured around the widest part of the bicep. "
                    "A value this large relative to the chest is worth checking."
                ),
            )
        )

    if sleeve is not None and to_hip is not None and sleeve <= to_hip:
        found.append(
            MeasurementWarning(
                sites=(BodySite.SLEEVE_LENGTH, BodySite.OUTSEAM_TO_HIP),
                message=(
                    f"The sleeve length is not longer than the shoulder-to-hip "
                    f"length ({sleeve:g} cm against {to_hip:g} cm)."
                ),
                detail=(
                    "Sleeve length runs from the shoulder point to the wrist bone "
                    "with the arm hanging, so it normally exceeds the shoulder-to-hip "
                    "distance. Check whether the sleeve was measured to the elbow."
                ),
            )
        )

    # Lengths are the measurements height rescaling moves, so a length that has
    # drifted far from the height it was scaled from is the one place where a
    # stale value is most likely to hide.
    if height is not None and to_hip is not None:
        fraction = to_hip / height
        if not 0.25 <= fraction <= 0.42:
            found.append(
                MeasurementWarning(
                    sites=(BodySite.OUTSEAM_TO_HIP, BodySite.HEIGHT),
                    message=(
                        f"Shoulder to hip is {fraction:.0%} of the stated height "
                        f"({to_hip:g} cm of {height:g} cm)."
                    ),
                    detail=(
                        "This system's level positions place the hip circumference "
                        "roughly 28-37% of standing height below the shoulder line. "
                        "A length well outside that may have been measured from a "
                        "different point, or kept from a different height."
                    ),
                )
            )

    inseam = values.get(BodySite.INSEAM)
    if height is not None and inseam is not None:
        fraction = inseam / height
        if not 0.38 <= fraction <= 0.56:
            found.append(
                MeasurementWarning(
                    sites=(BodySite.INSEAM, BodySite.HEIGHT),
                    message=(
                        f"The inseam is {fraction:.0%} of the stated height "
                        f"({inseam:g} cm of {height:g} cm)."
                    ),
                    detail=(
                        "An inseam is usually somewhere between 42% and 50% of "
                        "standing height. Well outside that often means the "
                        "figure came from a pair of trousers rather than from "
                        "the body - a trouser's inseam is the garment's, not "
                        "yours."
                    ),
                )
            )

    thigh = values.get(BodySite.THIGH_GIRTH)
    if thigh is not None and hip is not None and thigh >= hip:
        found.append(
            MeasurementWarning(
                sites=(BodySite.THIGH_GIRTH, BodySite.HIP_GIRTH),
                message=(
                    f"One thigh measures at least as much as the hips "
                    f"({thigh:g} cm against {hip:g} cm)."
                ),
                detail=(
                    "The hip measurement goes around both legs and the seat, "
                    "so it is normally well above a single thigh. Check that "
                    "the thigh was measured around one leg only."
                ),
            )
        )

    return found


HEIGHT_DISAGREEMENT_CM = 1.0
"""How far a height measurement row may sit from the declared height.

Generous enough that rounding never trips it, tight enough that a row kept
from a previous profile does.
"""


def warnings_for(
    values: Mapping[BodySite, float],
    body_type: BodyType = BodyType.MALE,
    *,
    declared_height_cm: float | None = None,
) -> tuple[MeasurementWarning, ...]:
    """Everything worth confirming about a set of measurements.

    Per-site warnings come first, in site order, then the relationship ones.
    Nothing here changes a value or refuses one.

    ``declared_height_cm`` is the height from the profile's own field, which is
    the figure the geometry is actually built from. A profile may *also* carry
    a ``height`` measurement row, and the two can disagree - a row kept from a
    previous capture after the field was edited, say. When that happens the
    field wins for every rule here, and the disagreement itself is reported,
    because a body described by two different heights at once is a real fault
    that nothing else in the system would mention.
    """
    effective = dict(values)
    row_height = effective.get(BodySite.HEIGHT)
    disagreement: MeasurementWarning | None = None

    if declared_height_cm is not None:
        effective[BodySite.HEIGHT] = declared_height_cm
        if (
            row_height is not None
            and abs(row_height - declared_height_cm) > HEIGHT_DISAGREEMENT_CM
        ):
            disagreement = MeasurementWarning(
                sites=(BodySite.HEIGHT,),
                message=(
                    f"Two different heights are recorded: {declared_height_cm:g} cm "
                    f"as your height, and {row_height:g} cm as a measurement."
                ),
                detail=(
                    f"The {declared_height_cm:g} cm figure is the one every "
                    f"estimate is scaled from, so that is the one in use. The "
                    f"other is usually left over from an earlier capture."
                ),
            )

    per_site = [
        warning
        for site in BodySite
        if site in effective
        for warning in (_atypical_warning(site, effective[site], body_type),)
        if warning is not None
    ]
    found = per_site + _ratio_warnings(effective, body_type)
    if disagreement is not None:
        found.insert(0, disagreement)
    return tuple(found)
