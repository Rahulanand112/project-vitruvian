"""Generate the demonstration catalogue.

    py -3.11 backend/scripts/build_catalogue.py data/seed/catalogue.json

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
    GarmentType,
    garment_class_of,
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


MALE_SIZES = ("S", "M", "L", "XL", "XXL")
FEMALE_SIZES = ("XS", "S", "M", "L", "XL")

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
)


def cuts_for(spec: ProductSpec) -> dict[str, Cut]:
    knit = garment_class_of(spec.garment_type).value == "knit_top"
    if spec.body_type is BodyType.MALE:
        return KNIT_CUTS_MALE if knit else WOVEN_CUTS_MALE
    return KNIT_CUTS_FEMALE if knit else WOVEN_CUTS_FEMALE


def measurements_for(spec: ProductSpec, brand: Brand, size: str) -> dict[str, float]:
    """Flat measurements, in centimetres, for one size of one product."""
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


def build() -> dict:
    fabrics = json.loads((REPO_ROOT / "data" / "seed" / "catalogue.json").read_text("utf-8"))[
        "fabrics"
    ]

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
                "py -3.11 backend/scripts/build_catalogue.py data/seed/catalogue.json"
            ),
            "units": "centimetres, measured flat",
        },
        "fabrics": fabrics,
        "brands": brands,
    }


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO_ROOT / "data" / "seed" / "catalogue.json"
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
