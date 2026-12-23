"""Generate the demonstration catalogue.

    py -3.11 backend/scripts/build_catalogue.py backend/app/data/catalogue.json

**Every measurement this writes is invented.** The brands do not exist. The
file is regenerated rather than hand-edited so that one property holds by
construction rather than by vigilance: *a garment's cut label describes its
actual measurements.* A product called "Slim Fit" is drafted with less ease
than the "Regular Fit" beside it, and an "Oversized" one with a great deal
more, so the fit engine's verdict agrees with the word on the label. Hand
editing a 600-measurement JSON file could not keep that true.

How a garment is drafted here, which is roughly how one is drafted in reality:

    drafted-for body  =  size ladder position  +  brand's house offset
    garment girth     =  drafted-for body      +  the cut's ease

So three things vary independently and each is visible in the output:

* **Size** moves the body the garment was drafted for, up the ladder.
* **Brand** shifts the whole ladder. The three brands are deliberately cut
  about one size apart, which is the entire point of cross-brand translation:
  the same body takes a different letter at each.
* **Cut** sets the ease, and is what the product name claims.

Nothing here is fitted to data, and none of it should be read as describing
how any real brand sizes its garments.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.domain.enums import (  # noqa: E402
    BodyType,
    GarmentClass,
    GarmentRegion,
    GarmentType,
    garment_class_of,
    region_of,
)

# ---------------------------------------------------------------------------
# Size ladders: the body each size is drafted for.
# ---------------------------------------------------------------------------

MALE_LADDER: dict[str, float] = {"S": 88.0, "M": 96.0, "L": 104.0, "XL": 112.0, "XXL": 120.0}
"""Chest girth, in cm, of the body each men's size is drafted for.

8 cm steps, the conventional grade for alpha sizing.
"""

FEMALE_LADDER: dict[str, float] = {"XS": 80.0, "S": 86.0, "M": 92.0, "L": 98.0, "XL": 104.0}
"""Bust girth of the body each women's size is drafted for. 6 cm steps."""

LADDERS = {BodyType.MALE: MALE_LADDER, BodyType.FEMALE: FEMALE_LADDER}


# ---------------------------------------------------------------------------
# Proportions of the drafted-for body, derived from its chest or bust girth.
#
# These describe the fit model's own reference bodies, so a garment drafted
# here is drafted for a body the system would recognise.
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class BodyProportions:
    shoulder_of_chest: float
    waist_of_chest: float
    hip_of_chest: float
    neck_of_chest: float
    upper_arm_of_chest: float
    sleeve_length_cm: float
    shoulder_to_hip_cm: float


PROPORTIONS: dict[BodyType, BodyProportions] = {
    # 100 cm chest -> 46 cm shoulder, 88 waist, 98 hip, 39 neck, 32 arm:
    # the male reference body the fit tests already use.
    BodyType.MALE: BodyProportions(
        shoulder_of_chest=0.460,
        waist_of_chest=0.880,
        hip_of_chest=0.980,
        neck_of_chest=0.390,
        upper_arm_of_chest=0.320,
        sleeve_length_cm=62.0,
        shoulder_to_hip_cm=55.0,
    ),
    # 90 cm bust -> 39 shoulder, 72 waist, 98 hip: the female reference body.
    # Note the hip exceeds the bust, which the male proportions never do.
    BodyType.FEMALE: BodyProportions(
        shoulder_of_chest=0.433,
        waist_of_chest=0.800,
        hip_of_chest=1.089,
        neck_of_chest=0.367,
        upper_arm_of_chest=0.300,
        sleeve_length_cm=57.0,
        shoulder_to_hip_cm=52.0,
    ),
}


# ---------------------------------------------------------------------------
# Lower body.
#
# Trousers are sized by the waist, not the chest, so they get their own
# ladder. Everything else about the drafted-for body is derived from that
# waist, the same way the tops derive theirs from the chest - which keeps a
# trouser drafted for a body this system would recognise.
# ---------------------------------------------------------------------------

MALE_WAIST_LADDER: dict[str, float] = {
    "28": 74.0, "30": 79.0, "32": 84.0, "34": 89.0, "36": 94.0, "38": 99.0,
}
FEMALE_WAIST_LADDER: dict[str, float] = {
    "24": 62.0, "26": 67.0, "28": 72.0, "30": 77.0, "32": 82.0, "34": 87.0,
}

WAIST_LADDERS: dict[BodyType, dict[str, float]] = {
    BodyType.MALE: MALE_WAIST_LADDER,
    BodyType.FEMALE: FEMALE_WAIST_LADDER,
}


@dataclass(frozen=True)
class LowerProportions:
    """The drafted-for lower body, derived from its waist girth."""

    seat_of_waist: float
    thigh_of_seat: float
    knee_of_thigh: float
    ankle_of_knee: float
    inseam_cm: float
    rise_cm: float


LOWER_PROPORTIONS: dict[BodyType, LowerProportions] = {
    # 88 cm waist -> 98 seat, 57 thigh, 39 knee, 24 ankle. The male reference
    # body the fit tests already use, extended downwards.
    BodyType.MALE: LowerProportions(
        seat_of_waist=1.114,
        thigh_of_seat=0.582,
        knee_of_thigh=0.684,
        ankle_of_knee=0.615,
        inseam_cm=78.0,
        rise_cm=27.0,
    ),
    # 72 cm waist -> 98 seat. Note the ratio is far larger than the male one:
    # that waist-to-seat difference is the structural fact a women's trouser
    # is drafted around, and getting it wrong is what makes a men's block
    # unwearable on a female body.
    BodyType.FEMALE: LowerProportions(
        seat_of_waist=1.361,
        thigh_of_seat=0.592,
        knee_of_thigh=0.670,
        ankle_of_knee=0.600,
        inseam_cm=74.0,
        rise_cm=26.0,
    ),
}


@dataclass(frozen=True)
class BottomsCut:
    """The ease each named trouser fit adds to the body it was drafted for."""

    name: str
    waist_ease: float
    """Girth ease at the waistband. Small by design - a band has to grip."""

    seat_ease: float
    thigh_ease: float
    knee_ease: float
    leg_opening_ease: float
    inseam_ease: float = 0.0
    rise_ease: float = 0.0


WOVEN_BOTTOMS_CUTS: dict[str, BottomsCut] = {
    "slim": BottomsCut("Slim Fit", 2.0, 6.0, 5.0, 9.0, 8.0, -1.0, 0.0),
    "regular": BottomsCut("Regular Fit", 2.0, 9.0, 8.0, 13.0, 14.0, 0.0, 1.0),
    "relaxed": BottomsCut("Relaxed Fit", 2.0, 13.0, 12.0, 18.0, 21.0, 0.0, 2.5),
}

KNIT_BOTTOMS_CUTS: dict[str, BottomsCut] = {
    # The waistband is cut *under* the body and stretched on, which is what
    # the negative ease records. No woven band would be drafted this way.
    "slim": BottomsCut("Tapered", -2.0, 3.0, 2.0, 6.0, 4.0, -2.0, 1.0),
    "regular": BottomsCut("Relaxed", -1.0, 6.0, 6.0, 11.0, 9.0, -1.0, 2.0),
}


# ---------------------------------------------------------------------------
# Cuts: the ease each named fit adds to the body it was drafted for.
#
# The ordering within each column is the property the product names claim, and
# a test asserts it holds in the generated file.
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Cut:
    name: str
    chest_ease: float
    """Girth ease at the chest or bust. The headline number."""

    waist_suppression: float
    """How much narrower than the chest the waist is cut, as a girth."""

    hem_over_hip: float
    """Girth ease at the hem, over the hip."""

    shoulder_ease: float
    body_length_ease: float
    sleeve_ease: float = 1.0
    cuff_ease: float = 8.0


WOVEN_CUTS_MALE: dict[str, Cut] = {
    "slim": Cut("Slim Fit", 12.0, 8.0, 10.0, 0.5, 15.0),
    "regular": Cut("Regular Fit", 18.0, 4.0, 16.0, 1.5, 19.0),
    "relaxed": Cut("Relaxed Fit", 25.0, 1.0, 24.0, 2.3, 22.0),
}

KNIT_CUTS_MALE: dict[str, Cut] = {
    "slim": Cut("Slim Fit", 3.0, 2.0, 3.0, -0.5, 13.0, cuff_ease=5.0),
    "regular": Cut("Regular Fit", 8.0, 0.0, 8.0, 0.8, 17.0, cuff_ease=8.0),
    "oversized": Cut("Oversized", 22.0, -2.0, 20.0, 3.2, 22.0, cuff_ease=13.0),
}

WOVEN_CUTS_FEMALE: dict[str, Cut] = {
    "slim": Cut("Fitted", 9.0, 7.0, 9.0, 0.2, 12.0),
    "regular": Cut("Regular Fit", 14.0, 4.0, 14.0, 1.0, 16.0),
    "relaxed": Cut("Relaxed Fit", 20.0, 1.0, 21.0, 1.9, 20.0),
}

KNIT_CUTS_FEMALE: dict[str, Cut] = {
    "slim": Cut("Fitted", 2.0, 2.0, 2.0, -1.0, 10.0, cuff_ease=4.0),
    "regular": Cut("Regular Fit", 6.0, 0.0, 7.0, 0.3, 14.0, cuff_ease=7.0),
    "oversized": Cut("Oversized", 18.0, -2.0, 17.0, 2.6, 20.0, cuff_ease=11.0),
}


# ---------------------------------------------------------------------------
# Brands. Each shifts the whole ladder, so the same body takes a different
# letter at each - which is what cross-brand translation exists to report.
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Brand:
    name: str
    offset_cm: float
    notes: str
    barcode_prefix: str


BRANDS: tuple[Brand, ...] = (
    Brand(
        name="Mehra & Co.",
        offset_cm=0.0,
        notes=(
            "Invented brand. Drafted to the ladder exactly, and used as the "
            "reference the other two are offset against."
        ),
        barcode_prefix="890100",
    ),
    Brand(
        name="Indigo Lane",
        offset_cm=-6.0,
        notes=(
            "Invented brand. Its house block runs about one size narrow: every "
            "size is drafted for a body 6 cm smaller in the chest than the "
            "reference, so a shopper typically takes one size up here."
        ),
        barcode_prefix="890200",
    ),
    Brand(
        name="Tashan Clothing",
        offset_cm=6.0,
        notes=(
            "Invented brand. Its house block runs about one size full: every "
            "size is drafted for a body 6 cm larger in the chest than the "
            "reference, so a shopper typically takes one size down here."
        ),
        barcode_prefix="890300",
    ),
)


# ---------------------------------------------------------------------------
# The product line each brand carries.
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ProductSpec:
    garment_type: GarmentType
    body_type: BodyType
    cut_key: str
    noun: str
    fabric: str
    sleeve_style: str
    description: str
    sizes: tuple[str, ...] = ()
    collar: bool = field(default=False)
    leg_style: str = "long"


MALE_SIZES = ("S", "M", "L", "XL", "XXL")
FEMALE_SIZES = ("XS", "S", "M", "L", "XL")

MALE_WAIST_SIZES = ("28", "30", "32", "34", "36", "38")
FEMALE_WAIST_SIZES = ("24", "26", "28", "30", "32", "34")

PRODUCT_LINE: tuple[ProductSpec, ...] = (
    # --- Men -------------------------------------------------------------
    ProductSpec(
        GarmentType.FORMAL_SHIRT, BodyType.MALE, "slim", "Formal Shirt",
        "Cotton poplin", "long",
        "Close-cut formal shirt in a crisp poplin, shaped through the waist.",
        MALE_SIZES, collar=True,
    ),
    ProductSpec(
        GarmentType.FORMAL_SHIRT, BodyType.MALE, "regular", "Formal Shirt",
        "Cotton poplin", "long",
        "Conventionally cut formal shirt, straight through the body.",
        MALE_SIZES, collar=True,
    ),
    ProductSpec(
        GarmentType.CASUAL_SHIRT, BodyType.MALE, "regular", "Casual Shirt",
        "Cotton oxford", "long",
        "Everyday button-down in an oxford weave.",
        MALE_SIZES, collar=True,
    ),
    ProductSpec(
        GarmentType.CASUAL_SHIRT, BodyType.MALE, "relaxed", "Linen-Blend Casual Shirt",
        "Cotton oxford", "short",
        "Loose summer shirt, cut generously and worn untucked.",
        MALE_SIZES,
    ),
    ProductSpec(
        GarmentType.TSHIRT, BodyType.MALE, "regular", "Round-Neck T-Shirt",
        "Cotton jersey", "short",
        "Everyday jersey t-shirt, cut straight.",
        MALE_SIZES,
    ),
    ProductSpec(
        GarmentType.TSHIRT, BodyType.MALE, "slim", "Stretch T-Shirt",
        "Cotton-elastane jersey", "short",
        "Close-fitting stretch t-shirt that follows the body.",
        MALE_SIZES,
    ),
    ProductSpec(
        GarmentType.TSHIRT, BodyType.MALE, "oversized", "T-Shirt",
        "Cotton jersey", "short",
        "Deliberately baggy t-shirt with a dropped shoulder.",
        MALE_SIZES,
    ),
    # --- Women -----------------------------------------------------------
    ProductSpec(
        GarmentType.SHIRT_TOP, BodyType.FEMALE, "slim", "Cotton Shirt",
        "Cotton poplin", "long",
        "Fitted shirt, shaped at the waist.",
        FEMALE_SIZES, collar=True,
    ),
    ProductSpec(
        GarmentType.SHIRT_TOP, BodyType.FEMALE, "regular", "Everyday Shirt",
        "Cotton poplin", "long",
        "Regular-fit shirt, lightly shaped.",
        FEMALE_SIZES, collar=True,
    ),
    ProductSpec(
        GarmentType.SHIRT_TOP, BodyType.FEMALE, "relaxed", "Linen-Blend Top",
        "Cotton oxford", "short",
        "Loose top cut straight through the body.",
        FEMALE_SIZES,
    ),
    ProductSpec(
        GarmentType.TSHIRT, BodyType.FEMALE, "regular", "Round-Neck T-Shirt",
        "Cotton jersey", "short",
        "Everyday jersey t-shirt.",
        FEMALE_SIZES,
    ),
    ProductSpec(
        GarmentType.TSHIRT, BodyType.FEMALE, "slim", "Stretch T-Shirt",
        "Cotton-elastane jersey", "short",
        "Close-fitting stretch t-shirt.",
        FEMALE_SIZES,
    ),
    ProductSpec(
        GarmentType.TSHIRT, BodyType.FEMALE, "oversized", "Boyfriend T-Shirt",
        "Cotton jersey", "short",
        "Deliberately loose t-shirt with a dropped shoulder.",
        FEMALE_SIZES,
    ),
    # --- Lower body, men --------------------------------------------------
    ProductSpec(
        GarmentType.TROUSERS, BodyType.MALE, "slim", "Chinos",
        "Cotton twill", "long",
        "Cotton chinos cut close through the thigh and tapered to the ankle.",
        MALE_WAIST_SIZES,
    ),
    ProductSpec(
        GarmentType.TROUSERS, BodyType.MALE, "regular", "Chinos",
        "Cotton twill", "long",
        "Everyday chinos, straight through the leg.",
        MALE_WAIST_SIZES,
    ),
    ProductSpec(
        GarmentType.JEANS, BodyType.MALE, "slim", "Jeans",
        "Stretch denim", "long",
        "Denim with a little elastane, cut narrow through the knee.",
        MALE_WAIST_SIZES,
    ),
    ProductSpec(
        GarmentType.JEANS, BodyType.MALE, "relaxed", "Jeans",
        "Rigid denim", "long",
        "Rigid denim with a generous seat and a straight leg.",
        MALE_WAIST_SIZES,
    ),
    ProductSpec(
        GarmentType.SHORTS, BodyType.MALE, "regular", "Shorts",
        "Cotton twill", "short",
        "Mid-thigh cotton shorts.",
        MALE_WAIST_SIZES, leg_style="short",
    ),
    ProductSpec(
        GarmentType.JOGGERS, BodyType.MALE, "regular", "Joggers",
        "Cotton jersey", "long",
        "Jersey joggers with an elasticated waist and a cuffed ankle.",
        MALE_WAIST_SIZES,
    ),
    # --- Lower body, women ------------------------------------------------
    ProductSpec(
        GarmentType.TROUSERS, BodyType.FEMALE, "slim", "Tapered Trousers",
        "Cotton twill", "long",
        "Tapered trousers shaped over the seat and narrowed to the ankle.",
        FEMALE_WAIST_SIZES,
    ),
    ProductSpec(
        GarmentType.TROUSERS, BodyType.FEMALE, "relaxed", "Wide-Leg Trousers",
        "Cotton twill", "long",
        "Wide-leg trousers cut full from the hip.",
        FEMALE_WAIST_SIZES,
    ),
    ProductSpec(
        GarmentType.JEANS, BodyType.FEMALE, "slim", "Jeans",
        "Stretch denim", "long",
        "High-rise stretch denim, close through the thigh.",
        FEMALE_WAIST_SIZES,
    ),
    ProductSpec(
        GarmentType.SHORTS, BodyType.FEMALE, "regular", "Shorts",
        "Cotton twill", "short",
        "Mid-thigh cotton shorts.",
        FEMALE_WAIST_SIZES, leg_style="short",
    ),
    ProductSpec(
        GarmentType.JOGGERS, BodyType.FEMALE, "regular", "Joggers",
        "Cotton jersey", "long",
        "Jersey joggers with an elasticated waist and a cuffed ankle.",
        FEMALE_WAIST_SIZES,
    ),

)


def cuts_for(spec: ProductSpec) -> dict[str, Cut]:
    knit = garment_class_of(spec.garment_type).value == "knit_top"
    if spec.body_type is BodyType.MALE:
        return KNIT_CUTS_MALE if knit else WOVEN_CUTS_MALE
    return KNIT_CUTS_FEMALE if knit else WOVEN_CUTS_FEMALE


def bottoms_cuts_for(spec: ProductSpec) -> dict[str, BottomsCut]:
    """Which trouser cut table applies. Knit bottoms are drafted differently
    enough - a stretched-on waistband rather than a gripping one - that they
    get their own table rather than a modifier on the woven one."""
    if garment_class_of(spec.garment_type) is GarmentClass.KNIT_BOTTOMS:
        return KNIT_BOTTOMS_CUTS
    return WOVEN_BOTTOMS_CUTS


def bottoms_measurements_for(
    spec: ProductSpec, brand: Brand, size: str
) -> dict[str, float]:
    """Flat measurements for one size of one trouser, short or jogger.

    Drafted from the waist outwards, because that is how a trouser is sized
    and how a wearer thinks about one. The brand offset applies here too, so
    the same body takes a different waist label at each brand - the
    cross-brand point holds for bottoms exactly as it does for tops.
    """
    cut = bottoms_cuts_for(spec)[spec.cut_key]
    prop = LOWER_PROPORTIONS[spec.body_type]

    ladder = WAIST_LADDERS[spec.body_type]
    waist = ladder[size] + brand.offset_cm * 0.6
    scale = waist / ladder[list(ladder)[len(ladder) // 2]]

    body_seat = waist * prop.seat_of_waist
    body_thigh = body_seat * prop.thigh_of_seat
    body_knee = body_thigh * prop.knee_of_thigh
    body_ankle = body_knee * prop.ankle_of_knee

    values: dict[str, float] = {
        # Girths, published as the flat half-measurement.
        "waistband_width": (waist + cut.waist_ease) / 2.0,
        "seat_width": (body_seat + cut.seat_ease) / 2.0,
        "thigh_width": (body_thigh + cut.thigh_ease) / 2.0,
        "leg_opening_width": (body_ankle + cut.leg_opening_ease) / 2.0,
        # Lengths, not halved.
        "front_rise": prop.rise_cm * scale + cut.rise_ease,
    }

    if spec.leg_style == "short":
        # A short has no inseam to compare and no knee to clear, so neither is
        # recorded. An absent measurement is reported as not compared; a
        # fabricated one would be scored.
        values["outseam_length"] = prop.rise_cm * scale + cut.rise_ease + 22.0
    else:
        values["knee_width"] = (body_knee + cut.knee_ease) / 2.0
        values["inseam_length"] = prop.inseam_cm * scale + cut.inseam_ease
        values["outseam_length"] = (
            prop.inseam_cm * scale + cut.inseam_ease + prop.rise_cm * scale + cut.rise_ease
        )

    return {k: round(v, 1) for k, v in values.items()}


def measurements_for(spec: ProductSpec, brand: Brand, size: str) -> dict[str, float]:
    """Flat measurements, in centimetres, for one size of one product."""
    if region_of(garment_class_of(spec.garment_type)) is GarmentRegion.LOWER:
        return bottoms_measurements_for(spec, brand, size)

    cut = cuts_for(spec)[spec.cut_key]
    prop = PROPORTIONS[spec.body_type]

    # The body this size of this brand is drafted for.
    chest = LADDERS[spec.body_type][size] + brand.offset_cm
    scale = chest / LADDERS[spec.body_type]["M"]

    body_waist = chest * prop.waist_of_chest
    body_hip = chest * prop.hip_of_chest
    body_shoulder = chest * prop.shoulder_of_chest
    body_neck = chest * prop.neck_of_chest
    body_arm = chest * prop.upper_arm_of_chest

    chest_girth = chest + cut.chest_ease
    waist_girth = max(chest_girth - cut.waist_suppression, body_waist + 4.0)
    hem_girth = max(body_hip + cut.hem_over_hip, waist_girth - 4.0)

    values: dict[str, float] = {
        # Flat widths are half-circumferences, which is how garments are
        # measured and published; the fit engine doubles them back.
        "chest_width": chest_girth / 2.0,
        "waist_width": waist_girth / 2.0,
        "hem_width": hem_girth / 2.0,
        # A seam-to-seam span, not a girth, so it is not halved.
        "shoulder_width": body_shoulder + cut.shoulder_ease,
        "body_length": prop.shoulder_to_hip_cm * scale + cut.body_length_ease,
    }

    if spec.sleeve_style == "long":
        values["sleeve_length"] = prop.sleeve_length_cm * scale + cut.sleeve_ease
        values["cuff_width"] = (body_arm * 0.62 + cut.cuff_ease * 0.5) / 2.0
    else:
        values["cuff_width"] = (body_arm + cut.cuff_ease) / 2.0

    if spec.collar:
        values["neck_width"] = (body_neck + 2.0) / 2.0

    return {k: round(v, 1) for k, v in values.items()}


# Fabrics the lower-body line needs, added if the seed file does not already
# carry them. Every figure is a normalised modelling parameter chosen for a
# class of cloth - there is no measured physical constant anywhere here, and
# the source notes say so.
EXTRA_FABRICS: tuple[dict, ...] = (
    {
        "name": "Cotton twill",
        "composition": "cotton:100",
        "stretch_pct": 0.03,
        "usable_stretch_fraction": 0.5,
        "gsm": 260.0,
        "is_knit": False,
        "source_note": (
            "Project default for a rigid chino twill. Heavier and stiffer "
            "than shirting, with almost no give in either direction. "
            "Normalised modelling parameters, not measured properties."
        ),
        "warp_stretch_ratio": 0.2,
        "recovery": 0.94,
        "stiffness": 0.72,
    },
    {
        "name": "Rigid denim",
        "composition": "cotton:100",
        "stretch_pct": 0.02,
        "usable_stretch_fraction": 0.45,
        "gsm": 380.0,
        "is_knit": False,
        "source_note": (
            "Project default for unwashed, non-stretch denim: the stiffest "
            "cloth in this catalogue, which is why a rigid jean has to be cut "
            "with the room it needs rather than borrowing any. Normalised "
            "modelling parameters, not measured properties."
        ),
        "warp_stretch_ratio": 0.15,
        "recovery": 0.9,
        "stiffness": 0.9,
    },
    {
        "name": "Stretch denim",
        "composition": "cotton:98,elastane:2",
        "stretch_pct": 0.14,
        "usable_stretch_fraction": 0.5,
        "gsm": 340.0,
        "is_knit": False,
        "source_note": (
            "Project default for denim with a small elastane content. The "
            "elastane lifts weft stretch substantially while the warp stays "
            "stable, which is why a stretch jean can be cut closer through "
            "the thigh than a rigid one. Normalised modelling parameters, "
            "not measured properties."
        ),
        "warp_stretch_ratio": 0.25,
        "recovery": 0.86,
        "stiffness": 0.7,
    },
)


def build() -> dict:
    fabrics = json.loads((REPO_ROOT / "backend" / "app" / "data" / "catalogue.json").read_text("utf-8"))[
        "fabrics"
    ]
    known = {fabric["name"] for fabric in fabrics}
    fabrics = [*fabrics, *(f for f in EXTRA_FABRICS if f["name"] not in known)]

    brands = []
    barcode_serial = 0
    for brand in BRANDS:
        products = []
        for spec in PRODUCT_LINE:
            cut = cuts_for(spec)[spec.cut_key]
            sizes = []
            for order, size in enumerate(spec.sizes, start=1):
                barcode_serial += 1
                sizes.append(
                    {
                        "label": size,
                        "sort_order": order,
                        "barcode": f"{brand.barcode_prefix}{barcode_serial:07d}",
                        "measurements": measurements_for(spec, brand, size),
                    }
                )
            products.append(
                {
                    "name": f"{cut.name} {spec.noun}",
                    "garment_class": garment_class_of(spec.garment_type).value,
                    "garment_type": spec.garment_type.value,
                    "body_type": spec.body_type.value,
                    "sleeve_style": spec.sleeve_style,
                    "fabric": spec.fabric,
                    "description": spec.description,
                    "sizes": sizes,
                }
            )
        brands.append(
            {
                "name": brand.name,
                "size_system": "alpha",
                "notes": brand.notes,
                "products": products,
            }
        )

    return {
        "_notice": {
            "provenance": "SYNTHETIC_DEMO",
            "summary": (
                "Every measurement in this file is constructed for demonstration. "
                "The three brands are invented and do not correspond to any real "
                "company. Generated by backend/scripts/build_catalogue.py."
            ),
            "why_not_real_brands": [
                "Publishing invented measurements under a real company's name would "
                "misrepresent that company's sizing, and the project's provenance "
                "rule forbids presenting unverified values as though they came from "
                "an official size chart.",
                "Real data enters the catalogue through two routes instead: "
                "PHYSICALLY_MEASURED rows from garments measured with a tape, and "
                "OFFICIAL_SIZE_CHART rows transcribed from a brand's published size "
                "guide with its source URL recorded.",
            ],
            "design_intent": (
                "The three brands are deliberately cut about one size apart, so "
                "cross-brand translation has something real to translate: Mehra & Co. "
                "is the reference, Indigo Lane is drafted about one size narrow, and "
                "Tashan Clothing about one size full. Within each brand the cut named "
                "in the product title is the cut it was drafted with, so a Slim Fit "
                "really does carry less ease than the Regular Fit beside it."
            ),
            "how_it_is_generated": (
                "drafted-for body = size ladder + brand offset; garment girth = "
                "drafted-for body + the cut's ease. Regenerate with: "
                "py -3.11 backend/scripts/build_catalogue.py backend/app/data/catalogue.json"
            ),
            "units": "centimetres, measured flat",
        },
        "fabrics": fabrics,
        "brands": brands,
    }


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO_ROOT / "backend" / "app" / "data" / "catalogue.json"
    document = build()
    out.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    products = sum(len(b["products"]) for b in document["brands"])
    sizes = sum(len(p["sizes"]) for b in document["brands"] for p in b["products"])
    measurements = sum(
        len(s["measurements"])
        for b in document["brands"]
        for p in b["products"]
        for s in p["sizes"]
    )
    print(
        f"wrote {out}\n"
        f"  {len(document['brands'])} brands, {products} products, "
        f"{sizes} sizes, {measurements} measurements"
    )
