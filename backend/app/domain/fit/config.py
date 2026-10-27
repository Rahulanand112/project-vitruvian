"""Fit rules: how garment dimensions map to the body, and how much room each
one should leave.

Everything in this module is a **project-defined modelling choice**, informed
by garment-construction convention rather than derived from a validated study.
Each band carries a ``rationale`` string that travels into the fit trace, so
any number the system shows can be traced back to a stated reason. When the
system is eventually validated against real garments and wearers, these are
the constants that get tuned - which is why they live here and not scattered
through the engine.

Sign convention throughout: **ease = garment - body**. Positive means room.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import (
    BodySite,
    BodyType,
    ComparisonType,
    FitIntent,
    GarmentClass,
    GarmentDimension,
)


class DimensionPairing(BaseModel):
    """Which body measurement a garment dimension is compared against."""

    model_config = ConfigDict(frozen=True)

    garment_dimension: GarmentDimension
    body_site: BodySite
    comparison: ComparisonType
    label: str


PAIRINGS: dict[GarmentDimension, DimensionPairing] = {
    GarmentDimension.CHEST_WIDTH: DimensionPairing(
        garment_dimension=GarmentDimension.CHEST_WIDTH,
        body_site=BodySite.CHEST_GIRTH,
        comparison=ComparisonType.CIRCUMFERENCE,
        label="Chest",
    ),
    GarmentDimension.WAIST_WIDTH: DimensionPairing(
        garment_dimension=GarmentDimension.WAIST_WIDTH,
        body_site=BodySite.WAIST_GIRTH,
        comparison=ComparisonType.CIRCUMFERENCE,
        label="Waist",
    ),
    GarmentDimension.HEM_WIDTH: DimensionPairing(
        garment_dimension=GarmentDimension.HEM_WIDTH,
        body_site=BodySite.HIP_GIRTH,
        comparison=ComparisonType.CIRCUMFERENCE,
        label="Hem",
    ),
    GarmentDimension.SHOULDER_WIDTH: DimensionPairing(
        garment_dimension=GarmentDimension.SHOULDER_WIDTH,
        body_site=BodySite.SHOULDER_WIDTH,
        comparison=ComparisonType.LINEAR,
        label="Shoulder",
    ),
    GarmentDimension.SLEEVE_LENGTH: DimensionPairing(
        garment_dimension=GarmentDimension.SLEEVE_LENGTH,
        body_site=BodySite.SLEEVE_LENGTH,
        comparison=ComparisonType.LENGTH,
        label="Sleeve length",
    ),
    GarmentDimension.BODY_LENGTH: DimensionPairing(
        garment_dimension=GarmentDimension.BODY_LENGTH,
        body_site=BodySite.OUTSEAM_TO_HIP,
        comparison=ComparisonType.LENGTH,
        label="Body length",
    ),
    GarmentDimension.NECK_WIDTH: DimensionPairing(
        garment_dimension=GarmentDimension.NECK_WIDTH,
        body_site=BodySite.NECK_GIRTH,
        comparison=ComparisonType.CIRCUMFERENCE,
        label="Collar",
    ),
    GarmentDimension.CUFF_WIDTH: DimensionPairing(
        garment_dimension=GarmentDimension.CUFF_WIDTH,
        body_site=BodySite.UPPER_ARM_GIRTH,
        comparison=ComparisonType.CIRCUMFERENCE,
        label="Sleeve opening",
    ),
    # --- Lower body ---------------------------------------------------------
    GarmentDimension.WAISTBAND_WIDTH: DimensionPairing(
        garment_dimension=GarmentDimension.WAISTBAND_WIDTH,
        body_site=BodySite.WAIST_GIRTH,
        comparison=ComparisonType.CIRCUMFERENCE,
        label="Waistband",
    ),
    GarmentDimension.SEAT_WIDTH: DimensionPairing(
        garment_dimension=GarmentDimension.SEAT_WIDTH,
        body_site=BodySite.HIP_GIRTH,
        comparison=ComparisonType.CIRCUMFERENCE,
        label="Seat",
    ),
    GarmentDimension.THIGH_WIDTH: DimensionPairing(
        garment_dimension=GarmentDimension.THIGH_WIDTH,
        body_site=BodySite.THIGH_GIRTH,
        comparison=ComparisonType.CIRCUMFERENCE,
        label="Thigh",
    ),
    GarmentDimension.KNEE_WIDTH: DimensionPairing(
        garment_dimension=GarmentDimension.KNEE_WIDTH,
        body_site=BodySite.KNEE_GIRTH,
        comparison=ComparisonType.CIRCUMFERENCE,
        label="Knee",
    ),
    GarmentDimension.LEG_OPENING_WIDTH: DimensionPairing(
        garment_dimension=GarmentDimension.LEG_OPENING_WIDTH,
        body_site=BodySite.ANKLE_GIRTH,
        comparison=ComparisonType.CIRCUMFERENCE,
        label="Leg opening",
    ),
    GarmentDimension.INSEAM_LENGTH: DimensionPairing(
        garment_dimension=GarmentDimension.INSEAM_LENGTH,
        body_site=BodySite.INSEAM,
        comparison=ComparisonType.LENGTH,
        label="Inseam",
    ),
    GarmentDimension.FRONT_RISE: DimensionPairing(
        garment_dimension=GarmentDimension.FRONT_RISE,
        body_site=BodySite.RISE,
        comparison=ComparisonType.LENGTH,
        label="Rise",
    ),
}


class EaseBand(BaseModel):
    """The target ease range for one dimension, and how to score deviation.

    The scoring curve is a plateau: full marks anywhere inside
    ``[ideal_min_cm, ideal_max_cm]``, then a linear penalty outside it.

    ``penalty_per_cm_tight`` is larger than ``penalty_per_cm_loose`` for every
    dimension, because the two failures are not symmetric - a garment that is
    slightly loose is wearable, and one that is slightly tight is not.
    """

    model_config = ConfigDict(frozen=True)

    ideal_min_cm: float
    ideal_max_cm: float
    penalty_per_cm_tight: float = Field(gt=0)
    penalty_per_cm_loose: float = Field(gt=0)
    weight: float = Field(gt=0, description="Relative importance in the aggregate score.")
    is_critical: bool = Field(
        default=False,
        description="Critical dimensions can veto a size regardless of other scores.",
    )
    rationale: str

    def model_post_init(self, _context: object) -> None:
        if self.ideal_min_cm > self.ideal_max_cm:
            raise ValueError(
                f"ease band is inverted: min {self.ideal_min_cm} > max {self.ideal_max_cm}"
            )


# ---------------------------------------------------------------------------
# Base bands, defined for FitIntent.REGULAR. Other intents are derived by
# shifting these (see INTENT_SHIFT_CM), so there is one place to change a
# dimension's behaviour rather than three.
# ---------------------------------------------------------------------------

_WOVEN_SHIRT_BANDS: dict[GarmentDimension, EaseBand] = {
    GarmentDimension.CHEST_WIDTH: EaseBand(
        ideal_min_cm=14.0,
        ideal_max_cm=22.0,
        penalty_per_cm_tight=9.0,
        penalty_per_cm_loose=3.0,
        weight=1.0,
        rationale=(
            "A woven shirt has no stretch of its own, so all movement room must be cut "
            "into it. Conventional shirt drafting adds roughly 15-20 cm to the chest "
            "girth for a regular fit."
        ),
    ),
    GarmentDimension.WAIST_WIDTH: EaseBand(
        ideal_min_cm=12.0,
        ideal_max_cm=26.0,
        penalty_per_cm_tight=7.0,
        penalty_per_cm_loose=2.0,
        weight=0.6,
        rationale=(
            "Shirt waists are cut generously and often straight, so a wide band is "
            "acceptable. Waist tightness is felt when seated, hence the tight penalty."
        ),
    ),
    GarmentDimension.HEM_WIDTH: EaseBand(
        ideal_min_cm=12.0,
        ideal_max_cm=30.0,
        penalty_per_cm_tight=5.0,
        penalty_per_cm_loose=1.5,
        weight=0.3,
        rationale=(
            "The hem only needs to clear the hip. A loose hem is a styling matter "
            "rather than a fit failure, so it carries the lowest weight."
        ),
    ),
    GarmentDimension.SHOULDER_WIDTH: EaseBand(
        ideal_min_cm=0.0,
        ideal_max_cm=2.5,
        penalty_per_cm_tight=18.0,
        penalty_per_cm_loose=12.0,
        weight=1.0,
        is_critical=True,
        rationale=(
            "The shoulder seam should sit at the shoulder point. This is the one "
            "dimension a tailor cannot easily alter and that no other dimension can "
            "compensate for, so it is scored steeply in BOTH directions and can veto "
            "a size outright."
        ),
    ),
    GarmentDimension.SLEEVE_LENGTH: EaseBand(
        ideal_min_cm=-1.0,
        ideal_max_cm=2.0,
        penalty_per_cm_tight=8.0,
        penalty_per_cm_loose=5.0,
        weight=0.7,
        rationale=(
            "A shirt cuff should reach the wrist bone. Slightly long is conventional "
            "and easily worn; short is immediately visible."
        ),
    ),
    GarmentDimension.BODY_LENGTH: EaseBand(
        ideal_min_cm=14.0,
        ideal_max_cm=26.0,
        penalty_per_cm_tight=6.0,
        penalty_per_cm_loose=2.5,
        weight=0.5,
        rationale=(
            "A shirt hangs well below the hip line, so its length exceeds the "
            "shoulder-to-hip body measurement by a wide margin. One intended for "
            "tucking needs that length or it will not stay tucked; extra length is "
            "tolerable when tucked in."
        ),
    ),
    GarmentDimension.NECK_WIDTH: EaseBand(
        ideal_min_cm=1.5,
        ideal_max_cm=4.0,
        penalty_per_cm_tight=12.0,
        penalty_per_cm_loose=4.0,
        weight=0.4,
        rationale=(
            "A buttoned collar needs about two fingers of clearance. Tightness here "
            "is the most immediately uncomfortable failure on a shirt."
        ),
    ),
    GarmentDimension.CUFF_WIDTH: EaseBand(
        ideal_min_cm=3.0,
        ideal_max_cm=12.0,
        penalty_per_cm_tight=6.0,
        penalty_per_cm_loose=1.5,
        weight=0.25,
        rationale="The sleeve must clear the upper arm; beyond that it is styling.",
    ),
}

_KNIT_TOP_BANDS: dict[GarmentDimension, EaseBand] = {
    GarmentDimension.CHEST_WIDTH: EaseBand(
        ideal_min_cm=4.0,
        ideal_max_cm=12.0,
        penalty_per_cm_tight=8.0,
        penalty_per_cm_loose=3.5,
        weight=1.0,
        rationale=(
            "A knit supplies its own give, so it is cut far closer than a woven. "
            "Applying woven ease targets to a t-shirt is the classic failure mode - "
            "it would recommend a size or two too large."
        ),
    ),
    GarmentDimension.WAIST_WIDTH: EaseBand(
        ideal_min_cm=4.0,
        ideal_max_cm=16.0,
        penalty_per_cm_tight=6.0,
        penalty_per_cm_loose=2.0,
        weight=0.5,
        rationale="Knit tops are usually cut straight; the waist is rarely the limiting point.",
    ),
    GarmentDimension.HEM_WIDTH: EaseBand(
        ideal_min_cm=4.0,
        ideal_max_cm=20.0,
        penalty_per_cm_tight=5.0,
        penalty_per_cm_loose=1.5,
        weight=0.3,
        rationale="Only needs to clear the hip without clinging.",
    ),
    GarmentDimension.SHOULDER_WIDTH: EaseBand(
        ideal_min_cm=-1.0,
        ideal_max_cm=2.0,
        penalty_per_cm_tight=15.0,
        penalty_per_cm_loose=10.0,
        weight=1.0,
        is_critical=True,
        rationale=(
            "Knit shoulder seams may sit marginally inside the shoulder point without "
            "looking wrong, so the band starts slightly negative - but the seam "
            "position still dominates how the garment reads, and still vetoes."
        ),
    ),
    GarmentDimension.BODY_LENGTH: EaseBand(
        ideal_min_cm=12.0,
        ideal_max_cm=24.0,
        penalty_per_cm_tight=5.0,
        penalty_per_cm_loose=2.5,
        weight=0.5,
        rationale=(
            "A t-shirt is worn untucked, so it must clear the hip line without "
            "reaching mid-thigh. Cut slightly shorter than a tucked shirt."
        ),
    ),
    GarmentDimension.CUFF_WIDTH: EaseBand(
        ideal_min_cm=4.0,
        ideal_max_cm=14.0,
        penalty_per_cm_tight=5.0,
        penalty_per_cm_loose=1.5,
        weight=0.3,
        rationale="The short sleeve should not grip the bicep.",
    ),
}

# ---------------------------------------------------------------------------
# Lower body.
#
# A trouser is not a shirt rotated. A shirt hangs from the shoulders and only
# has to clear the body; a trouser is *supported* by the waist and the seat,
# which changes what "fits" means:
#
#   * **The waistband is the critical dimension**, the way the shoulder is on
#     a shirt. Too tight and it cannot be fastened at all; too loose and the
#     garment falls down. It is the one dimension where both failures are
#     immediate, so it is scored steeply in both directions and can veto.
#   * **Ease is far smaller throughout.** A shirt chest wants 14-22 cm. A
#     trouser waist wants 1-3 cm, because the band has to grip. Applying
#     shirt-sized ease to a trouser would recommend something two sizes too
#     big and unwearable.
#   * **The thigh is what people actually notice.** A trouser that fits at the
#     waist and binds at the thigh is the most common complaint about
#     trousers, and it is invisible to a size chart that lists only waist and
#     inseam.
#
# Every figure below is a stated modelling choice from garment-drafting
# convention, not a validated value - the same standing as the upper-body
# bands above.
# ---------------------------------------------------------------------------

_WOVEN_BOTTOMS_BANDS: dict[GarmentDimension, EaseBand] = {
    GarmentDimension.WAISTBAND_WIDTH: EaseBand(
        ideal_min_cm=1.0,
        ideal_max_cm=3.0,
        penalty_per_cm_tight=20.0,
        penalty_per_cm_loose=14.0,
        weight=1.0,
        is_critical=True,
        rationale=(
            "A waistband has to grip, so the ease is small and the band is "
            "narrow. This is the trouser's equivalent of the shirt shoulder: "
            "too tight will not fasten, too loose will not stay up, and no "
            "other dimension compensates for either - so it is scored steeply "
            "in both directions and can veto a size outright."
        ),
    ),
    GarmentDimension.SEAT_WIDTH: EaseBand(
        ideal_min_cm=4.0,
        ideal_max_cm=12.0,
        penalty_per_cm_tight=9.0,
        penalty_per_cm_loose=3.0,
        weight=0.9,
        rationale=(
            "The seat carries the garment with the waistband and takes the "
            "strain when seated. Tightness here is felt before anywhere else "
            "on a trouser, which is why the tight penalty is three times the "
            "loose one."
        ),
    ),
    GarmentDimension.THIGH_WIDTH: EaseBand(
        ideal_min_cm=4.0,
        ideal_max_cm=12.0,
        penalty_per_cm_tight=8.0,
        penalty_per_cm_loose=2.5,
        weight=0.8,
        rationale=(
            "The dimension most often responsible for a trouser that fits at "
            "the waist and still cannot be worn, and the one a size chart "
            "listing only waist and inseam cannot see. Weighted accordingly."
        ),
    ),
    GarmentDimension.KNEE_WIDTH: EaseBand(
        ideal_min_cm=6.0,
        ideal_max_cm=18.0,
        penalty_per_cm_tight=5.0,
        penalty_per_cm_loose=1.5,
        weight=0.4,
        rationale=(
            "Needs to clear the knee when seated, where the joint is at its "
            "widest. Beyond that the knee is mostly a styling matter - a wide "
            "leg is a choice, not a fault."
        ),
    ),
    GarmentDimension.LEG_OPENING_WIDTH: EaseBand(
        ideal_min_cm=6.0,
        ideal_max_cm=24.0,
        penalty_per_cm_tight=6.0,
        penalty_per_cm_loose=1.0,
        weight=0.25,
        rationale=(
            "Only has to pass over the foot. Above that it is entirely a "
            "question of cut, so the band is wide and the loose penalty is "
            "the lowest in the system."
        ),
    ),
    GarmentDimension.INSEAM_LENGTH: EaseBand(
        ideal_min_cm=-2.0,
        ideal_max_cm=2.0,
        penalty_per_cm_tight=7.0,
        penalty_per_cm_loose=3.0,
        weight=0.8,
        rationale=(
            "A trouser should break on the shoe. Slightly long can be taken "
            "up and is conventional; short is immediately visible and cannot "
            "be fixed. Heavily weighted because it is the one dimension most "
            "people already know their own figure for."
        ),
    ),
    GarmentDimension.FRONT_RISE: EaseBand(
        ideal_min_cm=-1.0,
        ideal_max_cm=3.0,
        penalty_per_cm_tight=9.0,
        penalty_per_cm_loose=2.5,
        weight=0.5,
        rationale=(
            "Decides where the trouser sits. A rise shorter than the body's "
            "pulls the crotch up and is uncomfortable immediately; a longer "
            "one simply sits higher on the waist, which is a style."
        ),
    ),
}

_KNIT_BOTTOMS_BANDS: dict[GarmentDimension, EaseBand] = {
    GarmentDimension.WAISTBAND_WIDTH: EaseBand(
        ideal_min_cm=-4.0,
        ideal_max_cm=2.0,
        penalty_per_cm_tight=10.0,
        penalty_per_cm_loose=8.0,
        weight=1.0,
        is_critical=True,
        rationale=(
            "An elasticated waistband is cut *under* the body measurement and "
            "stretched on - hence a band that starts negative, which no woven "
            "waistband would. It still vetoes, but the penalties are half the "
            "woven ones because the elastic absorbs error a woven band cannot."
        ),
    ),
    GarmentDimension.SEAT_WIDTH: EaseBand(
        ideal_min_cm=0.0,
        ideal_max_cm=8.0,
        penalty_per_cm_tight=7.0,
        penalty_per_cm_loose=3.0,
        weight=0.8,
        rationale="A knit supplies its own give over the seat, so it is cut closer.",
    ),
    GarmentDimension.THIGH_WIDTH: EaseBand(
        ideal_min_cm=0.0,
        ideal_max_cm=10.0,
        penalty_per_cm_tight=6.0,
        penalty_per_cm_loose=2.0,
        weight=0.7,
        rationale="Cut closer than a woven for the same reason a t-shirt is.",
    ),
    GarmentDimension.KNEE_WIDTH: EaseBand(
        ideal_min_cm=2.0,
        ideal_max_cm=16.0,
        penalty_per_cm_tight=4.0,
        penalty_per_cm_loose=1.5,
        weight=0.35,
        rationale="Clears the knee; beyond that it is cut.",
    ),
    GarmentDimension.LEG_OPENING_WIDTH: EaseBand(
        ideal_min_cm=2.0,
        ideal_max_cm=20.0,
        penalty_per_cm_tight=5.0,
        penalty_per_cm_loose=1.0,
        weight=0.25,
        rationale=(
            "Often cuffed, which narrows the opening deliberately - so the "
            "band starts lower than a woven's and a snug opening is not a "
            "fault."
        ),
    ),
    GarmentDimension.INSEAM_LENGTH: EaseBand(
        ideal_min_cm=-3.0,
        ideal_max_cm=2.0,
        penalty_per_cm_tight=5.0,
        penalty_per_cm_loose=2.5,
        weight=0.7,
        rationale=(
            "A jogger is worn shorter than a trouser and often gathered at "
            "the ankle, so a shorter inseam is a cut rather than a mistake."
        ),
    ),
    GarmentDimension.FRONT_RISE: EaseBand(
        ideal_min_cm=0.0,
        ideal_max_cm=4.0,
        penalty_per_cm_tight=7.0,
        penalty_per_cm_loose=2.0,
        weight=0.45,
        rationale="Cut with a slightly longer rise than a woven trouser, by convention.",
    ),
}

BASE_BANDS: dict[GarmentClass, dict[GarmentDimension, EaseBand]] = {
    GarmentClass.WOVEN_SHIRT: _WOVEN_SHIRT_BANDS,
    GarmentClass.KNIT_TOP: _KNIT_TOP_BANDS,
    GarmentClass.WOVEN_BOTTOMS: _WOVEN_BOTTOMS_BANDS,
    GarmentClass.KNIT_BOTTOMS: _KNIT_BOTTOMS_BANDS,
}


# ---------------------------------------------------------------------------
# Women's bands.
#
# Two structural differences drive every number below, and both come from
# garment-drafting convention rather than from a validated study:
#
#   1. **A bust needs less ease than a male chest.** The male chest band is
#      generous partly because a man's chest and waist are close in girth, so
#      a straight-cut shirt must clear the larger of the two. A women's shirt
#      is shaped through the body, so the bust band can be tighter without
#      the garment binding.
#   2. **The waist is the shaped dimension, not a formality.** On a men's
#      shirt the waist band is wide and lightly weighted because shirts are
#      often cut straight. On a women's shirt the waist is deliberately
#      suppressed, so its band is narrower and carries more weight.
#
# The shoulder bands keep their shape but start marginally lower, because a
# women's shoulder seam sits closer to - or just inside - the shoulder point.
# ---------------------------------------------------------------------------

_FEMALE_WOVEN_SHIRT_BANDS: dict[GarmentDimension, EaseBand] = {
    GarmentDimension.CHEST_WIDTH: EaseBand(
        ideal_min_cm=10.0,
        ideal_max_cm=18.0,
        penalty_per_cm_tight=9.0,
        penalty_per_cm_loose=3.0,
        weight=1.0,
        rationale=(
            "A women's woven shirt is shaped through the body rather than cut "
            "straight, so it needs less bust ease than a men's shirt needs chest "
            "ease: roughly 10-18 cm against 14-22 cm. Tightness across the bust is "
            "the most commonly reported fit failure in women's shirts, which is why "
            "the tight penalty matches the men's band exactly."
        ),
    ),
    GarmentDimension.WAIST_WIDTH: EaseBand(
        ideal_min_cm=8.0,
        ideal_max_cm=18.0,
        penalty_per_cm_tight=7.0,
        penalty_per_cm_loose=3.0,
        weight=0.8,
        rationale=(
            "The waist is a shaped dimension on a women's shirt, not an "
            "afterthought. The band is narrower than the men's 12-26 cm and carries "
            "more weight (0.8 against 0.6), because a women's shirt that does not "
            "follow the waist reads as the wrong garment rather than merely a loose "
            "one - so the loose penalty is raised too."
        ),
    ),
    GarmentDimension.HEM_WIDTH: EaseBand(
        ideal_min_cm=8.0,
        ideal_max_cm=24.0,
        penalty_per_cm_tight=5.5,
        penalty_per_cm_loose=1.5,
        weight=0.4,
        rationale=(
            "The hem must clear the hip, which is the fullest trunk level on a "
            "female body rather than the chest. Both the tight penalty and the "
            "weight are slightly above the men's band for that reason."
        ),
    ),
    GarmentDimension.SHOULDER_WIDTH: EaseBand(
        ideal_min_cm=-0.5,
        ideal_max_cm=2.0,
        penalty_per_cm_tight=18.0,
        penalty_per_cm_loose=12.0,
        weight=1.0,
        is_critical=True,
        rationale=(
            "A women's shoulder seam is set closer to the shoulder point and may "
            "sit marginally inside it, so the band starts slightly negative. The "
            "shoulder still vetoes: it cannot be relieved by fabric stretch, and a "
            "wrong shoulder cannot be altered away."
        ),
    ),
    GarmentDimension.SLEEVE_LENGTH: _WOVEN_SHIRT_BANDS[GarmentDimension.SLEEVE_LENGTH],
    GarmentDimension.BODY_LENGTH: EaseBand(
        ideal_min_cm=10.0,
        ideal_max_cm=24.0,
        penalty_per_cm_tight=5.0,
        penalty_per_cm_loose=2.0,
        weight=0.5,
        rationale=(
            "Women's shirts are worn both tucked and untucked and are cut shorter "
            "than men's relative to the hip level, so the band starts lower."
        ),
    ),
    GarmentDimension.NECK_WIDTH: _WOVEN_SHIRT_BANDS[GarmentDimension.NECK_WIDTH],
    GarmentDimension.CUFF_WIDTH: _WOVEN_SHIRT_BANDS[GarmentDimension.CUFF_WIDTH],
}

_FEMALE_KNIT_TOP_BANDS: dict[GarmentDimension, EaseBand] = {
    GarmentDimension.CHEST_WIDTH: EaseBand(
        ideal_min_cm=2.0,
        ideal_max_cm=10.0,
        penalty_per_cm_tight=8.0,
        penalty_per_cm_loose=3.5,
        weight=1.0,
        rationale=(
            "A women's knit top is cut closer still than a men's: the knit supplies "
            "the give and the garment is expected to follow the body. The band "
            "starts at 2 cm rather than 4 cm for that reason."
        ),
    ),
    GarmentDimension.WAIST_WIDTH: EaseBand(
        ideal_min_cm=2.0,
        ideal_max_cm=14.0,
        penalty_per_cm_tight=6.0,
        penalty_per_cm_loose=2.5,
        weight=0.6,
        rationale=(
            "Wider than the woven band because many knit tops are cut straight, but "
            "weighted above the men's equivalent because a shaped knit top that "
            "misses the waist reads badly."
        ),
    ),
    GarmentDimension.HEM_WIDTH: EaseBand(
        ideal_min_cm=2.0,
        ideal_max_cm=18.0,
        penalty_per_cm_tight=5.0,
        penalty_per_cm_loose=1.5,
        weight=0.35,
        rationale="Only needs to clear the hip without clinging.",
    ),
    GarmentDimension.SHOULDER_WIDTH: EaseBand(
        ideal_min_cm=-1.5,
        ideal_max_cm=1.5,
        penalty_per_cm_tight=15.0,
        penalty_per_cm_loose=10.0,
        weight=1.0,
        is_critical=True,
        rationale=(
            "Women's knit shoulder seams routinely sit inside the shoulder point, "
            "so the band is shifted inward relative to the men's knit band. It still "
            "vetoes, for the same reason."
        ),
    ),
    GarmentDimension.BODY_LENGTH: EaseBand(
        ideal_min_cm=8.0,
        ideal_max_cm=22.0,
        penalty_per_cm_tight=5.0,
        penalty_per_cm_loose=2.5,
        weight=0.5,
        rationale=(
            "Cut shorter than a men's t-shirt relative to the hip level, and worn "
            "across a wider range of lengths, so the band starts lower and stays wide."
        ),
    ),
    GarmentDimension.CUFF_WIDTH: EaseBand(
        ideal_min_cm=3.0,
        ideal_max_cm=12.0,
        penalty_per_cm_tight=5.0,
        penalty_per_cm_loose=1.5,
        weight=0.3,
        rationale="The short sleeve should not grip the upper arm.",
    ),
}

# Women's bottoms.
#
# One structural difference drives the changes: the hip is the fullest trunk
# level on a female body rather than the chest, so a women's trouser is cut
# with a larger waist-to-seat difference than a men's. The seat band is
# therefore shifted up and weighted higher, and the waistband band is
# unchanged because a waistband has to grip whatever it sits on.
_FEMALE_WOVEN_BOTTOMS_BANDS: dict[GarmentDimension, EaseBand] = {
    **_WOVEN_BOTTOMS_BANDS,
    GarmentDimension.SEAT_WIDTH: EaseBand(
        ideal_min_cm=5.0,
        ideal_max_cm=14.0,
        penalty_per_cm_tight=9.0,
        penalty_per_cm_loose=3.0,
        weight=1.0,
        rationale=(
            "The seat is the fullest trunk level on a female body, so a "
            "women's trouser is drafted with a larger waist-to-seat "
            "difference than a men's. The band sits higher and carries full "
            "weight: a women's trouser that does not clear the seat cannot be "
            "worn whatever the waist measurement says."
        ),
    ),
    GarmentDimension.THIGH_WIDTH: EaseBand(
        ideal_min_cm=3.0,
        ideal_max_cm=11.0,
        penalty_per_cm_tight=8.0,
        penalty_per_cm_loose=2.5,
        weight=0.8,
        rationale=(
            "Cut marginally closer than a men's trouser, following the same "
            "shaping that gives the larger waist-to-seat difference."
        ),
    ),
}

_FEMALE_KNIT_BOTTOMS_BANDS: dict[GarmentDimension, EaseBand] = {
    **_KNIT_BOTTOMS_BANDS,
    GarmentDimension.SEAT_WIDTH: EaseBand(
        ideal_min_cm=1.0,
        ideal_max_cm=10.0,
        penalty_per_cm_tight=7.0,
        penalty_per_cm_loose=3.0,
        weight=0.9,
        rationale="The same seat shaping as the woven, with the knit's own give on top.",
    ),
}

BANDS_BY_BODY_TYPE: dict[BodyType, dict[GarmentClass, dict[GarmentDimension, EaseBand]]] = {
    BodyType.MALE: BASE_BANDS,
    BodyType.FEMALE: {
        GarmentClass.WOVEN_SHIRT: _FEMALE_WOVEN_SHIRT_BANDS,
        GarmentClass.KNIT_TOP: _FEMALE_KNIT_TOP_BANDS,
        GarmentClass.WOVEN_BOTTOMS: _FEMALE_WOVEN_BOTTOMS_BANDS,
        GarmentClass.KNIT_BOTTOMS: _FEMALE_KNIT_BOTTOMS_BANDS,
    },
}


# ---------------------------------------------------------------------------
# Fit intent shifts the target band without changing its width or penalties.
# Girth dimensions move a lot; the shoulder moves a little; lengths do not move
# at all, because wanting a slim fit does not mean wanting short sleeves.
# ---------------------------------------------------------------------------

_GIRTH_SHIFT: dict[FitIntent, float] = {
    FitIntent.SLIM: -6.0,
    FitIntent.REGULAR: 0.0,
    FitIntent.RELAXED: 8.0,
}

_SHOULDER_SHIFT: dict[FitIntent, float] = {
    FitIntent.SLIM: -1.0,
    FitIntent.REGULAR: 0.0,
    FitIntent.RELAXED: 2.0,
}

_NO_SHIFT: dict[FitIntent, float] = dict.fromkeys(FitIntent, 0.0)

_LEG_GIRTH_SHIFT: dict[FitIntent, float] = {
    FitIntent.SLIM: -3.0,
    FitIntent.REGULAR: 0.0,
    FitIntent.RELAXED: 4.0,
}
"""Leg girths move half as far as trunk girths.

A slim trouser is slim through the leg, but the absolute room available
there is far smaller to begin with - a thigh band is 4-12 cm where a shirt
chest is 14-22 - so shifting by the trunk figure would push a slim fit
straight through the bottom of the band.
"""

INTENT_SHIFT_CM: dict[GarmentDimension, dict[FitIntent, float]] = {
    GarmentDimension.CHEST_WIDTH: _GIRTH_SHIFT,
    GarmentDimension.WAIST_WIDTH: _GIRTH_SHIFT,
    GarmentDimension.HEM_WIDTH: _GIRTH_SHIFT,
    GarmentDimension.SHOULDER_WIDTH: _SHOULDER_SHIFT,
    GarmentDimension.SLEEVE_LENGTH: _NO_SHIFT,
    GarmentDimension.BODY_LENGTH: _NO_SHIFT,
    GarmentDimension.NECK_WIDTH: _NO_SHIFT,
    GarmentDimension.CUFF_WIDTH: _GIRTH_SHIFT,
    # The waistband never moves: it has to grip whatever fit was asked for.
    # A "relaxed" trouser is relaxed through the leg and seat, not falling
    # down.
    GarmentDimension.WAISTBAND_WIDTH: _NO_SHIFT,
    GarmentDimension.SEAT_WIDTH: _LEG_GIRTH_SHIFT,
    GarmentDimension.THIGH_WIDTH: _LEG_GIRTH_SHIFT,
    GarmentDimension.KNEE_WIDTH: _LEG_GIRTH_SHIFT,
    GarmentDimension.LEG_OPENING_WIDTH: _LEG_GIRTH_SHIFT,
    # Lengths do not move, here for the same reason as sleeves: wanting a
    # slim fit does not mean wanting short trousers.
    GarmentDimension.INSEAM_LENGTH: _NO_SHIFT,
    GarmentDimension.FRONT_RISE: _NO_SHIFT,
}


def band_for(
    garment_class: GarmentClass,
    dimension: GarmentDimension,
    intent: FitIntent,
    body_type: BodyType = BodyType.MALE,
) -> EaseBand | None:
    """Return the ease band for a dimension, shifted for the wearer's intent.

    Returns ``None`` when the dimension is not scored for this garment class -
    a knit top has no collar band, for instance.
    """
    base = BANDS_BY_BODY_TYPE[body_type][garment_class].get(dimension)
    if base is None:
        return None

    shift = INTENT_SHIFT_CM.get(dimension, _NO_SHIFT)[intent]
    if shift == 0.0:
        return base

    return base.model_copy(
        update={
            "ideal_min_cm": base.ideal_min_cm + shift,
            "ideal_max_cm": base.ideal_max_cm + shift,
        }
    )


# ---------------------------------------------------------------------------
# Aggregate scoring thresholds
# ---------------------------------------------------------------------------

CRITICAL_VETO_SCORE = 45.0
"""A critical dimension scoring below this triggers the veto."""

CRITICAL_VETO_CEILING = 45.0
"""The aggregate score is capped here when a critical dimension fails.

Without this cap, a size that is far too wide in the shoulder but generous
everywhere else outscores a size that fits - which is how ease-based
recommenders drift towards always choosing the largest size.
"""

MIN_DIMENSIONS_FOR_CONFIDENT_RESULT = 3
"""Below this many comparable dimensions the result is reported as low coverage."""
