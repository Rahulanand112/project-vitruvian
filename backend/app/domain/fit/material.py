"""Material-aware fit adjustment.

This is a **geometric allowance model, not a cloth simulation**. Nothing here
models drape, weave mechanics, or stress distribution. It answers one narrow
question: how much of a shortfall in girth can this fabric absorb before the
wearer would notice?

    stretch allowance = body girth x stretch fraction x usable fraction

Three rules keep the model honest:

1. **Circumference only.** Stretch is applied to girths and never to lengths
   or to the shoulder span. A jersey does not make a short sleeve reach the
   wrist, and it does not move a shoulder seam back to the shoulder point.

   This holds even though the fabric genuinely does give along its length.
   The reason is that a garment pulled lengthwise is being dragged off the
   point it hangs from rather than accommodating the body: stretch a short
   tee downwards and the shoulder seam slides, it does not gain reach. So
   the warp figure explains *why no relief is given* rather than supplying
   any - see :func:`describe_allowance` - and its geometric consequence is
   ride-up, handled in the deformation pass.

2. **Relief, not rescue.** The allowance can lift a garment that is slightly
   under the ideal band up into it. It is bounded, so a genuinely undersized
   garment cannot be scored as a good fit because its fabric is stretchy.

3. **Comfortable, not maximum.** ``usable_stretch_fraction`` deliberately
   discounts the fabric's full elongation. A garment stretched to its limit
   closes, but nobody would call it a fit.
"""

from __future__ import annotations

from app.domain.enums import ComparisonType
from app.domain.garment import Fabric

MAX_STRETCH_ALLOWANCE_CM = 8.0
"""Ceiling on the girth relief any fabric may contribute.

Without a ceiling, the allowance grows with body size: a 130 cm chest in a
25%-stretch knit would be credited over 16 cm of relief, enough to make a
badly undersized garment score well. The bound keeps the model's influence
corrective rather than decisive.
"""


def stretch_capability_cm(
    body_value_cm: float,
    fabric: Fabric,
    comparison: ComparisonType,
) -> float:
    """Girth, in centimetres, that this fabric *could* absorb if called upon.

    This is a capability, not a dimension. How much of it is actually used
    depends on whether the garment is tight - see :func:`applied_stretch_cm`.

    Returns ``0.0`` for every non-circumference comparison.
    """
    if comparison is not ComparisonType.CIRCUMFERENCE:
        return 0.0

    allowance = body_value_cm * fabric.effective_stretch
    return min(allowance, MAX_STRETCH_ALLOWANCE_CM)


def applied_stretch_cm(raw_ease_cm: float, ideal_min_cm: float, capability_cm: float) -> float:
    """How much of the fabric's stretch this fit actually draws on.

    Stretch is **relief, not inflation**. A stretchy garment does not become
    baggier than its measurements; it only means a shortfall in girth need not
    be felt. So the allowance:

    * is zero when the garment already has enough room (``raw_ease`` at or
      above the bottom of the ideal band) - otherwise a jersey would be scored
      as too loose purely for being stretchy;
    * is capped at the amount needed to reach the bottom of the band, so
      stretch can lift a tight garment into an acceptable fit but never past
      it into a loose one.

    Applying the capability unconditionally was the original implementation
    and it was wrong: it inflated every girth on a stretch fabric, which made
    well-fitting knits read as oversized.
    """
    if capability_cm <= 0.0:
        return 0.0

    shortfall = ideal_min_cm - raw_ease_cm
    if shortfall <= 0.0:
        return 0.0

    return min(capability_cm, shortfall)


def describe_allowance(
    fabric: Fabric,
    capability_cm: float,
    applied_cm: float,
    comparison: ComparisonType | None = None,
) -> str:
    """A short human-readable account of the adjustment, for the fit trace.

    ``comparison`` lets a length say *why* it gets no relief rather than
    merely that it gets none. The distinction matters to a reader: "no
    stretch here" reads like a limitation of the model, while "this fabric
    gives a fifth as much along its length, and pulling it there would drag
    the garment off the shoulder" is a property of the cloth.
    """
    if capability_cm <= 0.0:
        if comparison is ComparisonType.LINEAR:
            return _lengthwise_note(fabric)
        return f"{fabric.name} contributes no stretch relief to this dimension."

    if applied_cm <= 0.0:
        return (
            f"{fabric.name} could give about {capability_cm:.1f} cm of stretch, "
            f"but this dimension already has enough room, so none is needed."
        )

    return (
        f"{fabric.name} stretches about {fabric.stretch_pct:.0%}; counting "
        f"{fabric.usable_stretch_fraction:.0%} of that as comfortable, "
        f"{applied_cm:.1f} cm of its {capability_cm:.1f} cm capability is used here."
    )


def _lengthwise_note(fabric: Fabric) -> str:
    """Why a length dimension is scored without any stretch relief."""
    if fabric.stretch_pct <= 0.01:
        return (
            f"{fabric.name} barely stretches in any direction, so this length is "
            f"compared as measured."
        )

    ratio = fabric.warp_stretch_ratio
    give = "about the same" if ratio >= 0.85 else f"about {ratio:.0%} as much"
    return (
        f"{fabric.name} gives {give} along its length as across it, but lengthwise "
        f"stretch is not counted towards fit: pulling a garment down drags it off "
        f"the shoulder rather than making it reach further. This length is compared "
        f"as measured."
    )
