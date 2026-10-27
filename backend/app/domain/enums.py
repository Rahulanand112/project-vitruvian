"""Vocabulary shared by the body model, the garment model and the fit engine.

Every length in this system is in **centimetres**. There is no unit field to
get wrong: values are centimetres by construction, validated at the boundary.
"""

from __future__ import annotations

from enum import StrEnum


class BodyType(StrEnum):
    """Which set of proportions the body model is built from.

    This selects a set of **modelling assumptions** - anatomical level
    positions, cross-section shapes, depth-to-width ratios and garment ease
    bands - not a claim about any individual. Two people of the same body type
    still get entirely different bodies, because every outline is scaled to
    *their* measured girths; the body type only decides how a fixed perimeter
    is distributed and where along the torso each level sits.

    ``MALE`` is the default throughout, so a request that predates this field
    behaves exactly as it did before.

    Only two values exist because only two sets of constants have been
    written. Someone whose proportions are not described well by either should
    enter their measurements directly, which overrides every assumption here -
    the measurability invariant guarantees the rendered body matches the
    girths given, whatever the body type says.
    """

    MALE = "male"
    FEMALE = "female"


class BodySite(StrEnum):
    """A place on the body where a measurement is taken.

    Girth sites are circumferences; width and length sites are straight-line
    distances. The split matters because only girths can be relieved by
    fabric stretch.
    """

    HEIGHT = "height"
    NECK_GIRTH = "neck_girth"

    SHOULDER_WIDTH = "shoulder_width"
    """Acromion to acromion measured ACROSS THE BACK SURFACE (the tailor's
    measurement), not the straight-line biacromial breadth.

    The distinction is not pedantic: the two differ by roughly 6-10% because
    the back is convex, and a shirt's shoulder seam follows the surface. Pose
    landmarks give the straight-line distance, so the measurement engine must
    apply a documented curvature factor before a value is stored under this
    site. Comparing a seam measurement against a straight-line body value
    would make every shirt look several centimetres too wide.
    """

    CHEST_GIRTH = "chest_girth"
    WAIST_GIRTH = "waist_girth"
    HIP_GIRTH = "hip_girth"
    UPPER_ARM_GIRTH = "upper_arm_girth"
    BACK_WIDTH = "back_width"
    SLEEVE_LENGTH = "sleeve_length"  # shoulder point to wrist
    TORSO_LENGTH = "torso_length"  # nape to natural waist
    OUTSEAM_TO_HIP = "outseam_to_hip"
    """Vertical distance from the shoulder line down to the hip circumference
    level (the widest point over the seat), following the body.

    Roughly 55 cm on a 175 cm adult. A shirt is longer than this - it hangs
    below the hip - so the ease band for garment body length is correspondingly
    large. Defining this against an anatomical level rather than against where
    a shirt happens to end keeps the body measurement independent of garment
    convention.
    """

    # --- Lower body ---------------------------------------------------------
    #
    # Trousers are not shirts with the labels changed. A shirt hangs from the
    # shoulders and only has to clear the body; a trouser is *supported* by
    # the waist and seat, so those two carry the fit in a way no shirt
    # dimension does, and the thigh is the dimension people actually notice.

    THIGH_GIRTH = "thigh_girth"
    """Around the fullest part of one thigh, just below the crotch.

    The dimension most often responsible for a trouser that "fits" at the
    waist and still cannot be worn.
    """

    KNEE_GIRTH = "knee_girth"
    """Around the knee, standing. Decides whether a slim leg binds when seated."""

    ANKLE_GIRTH = "ankle_girth"
    """Around the narrowest part of the ankle. What a leg opening must clear."""

    INSEAM = "inseam"
    """Crotch to floor along the inside of the leg.

    The length measurement trousers are actually sold by, and the one a
    wearer can state from a garment they already own.
    """

    RISE = "rise"
    """Natural waist to crotch, measured down the front.

    Decides where a trouser sits on the body. Two trousers with identical
    waist and inseam fit completely differently if their rises differ, which
    is why it is a measurement here rather than a style note.
    """


GIRTH_SITES: frozenset[BodySite] = frozenset(
    {
        BodySite.NECK_GIRTH,
        BodySite.CHEST_GIRTH,
        BodySite.WAIST_GIRTH,
        BodySite.HIP_GIRTH,
        BodySite.UPPER_ARM_GIRTH,
        BodySite.THIGH_GIRTH,
        BodySite.KNEE_GIRTH,
        BodySite.ANKLE_GIRTH,
    }
)


class GarmentDimension(StrEnum):
    """A dimension of a garment as it is measured lying flat.

    Flat widths are half-circumferences: a shirt measured 54 cm pit-to-pit has
    a chest circumference of 108 cm. The conversion is applied by the fit
    engine, never stored, so catalogue values match how garments are actually
    measured and published.
    """

    CHEST_WIDTH = "chest_width"  # pit to pit, flat
    WAIST_WIDTH = "waist_width"  # narrowest point, flat
    HEM_WIDTH = "hem_width"  # bottom opening, flat
    SHOULDER_WIDTH = "shoulder_width"  # seam point to seam point
    SLEEVE_LENGTH = "sleeve_length"  # shoulder seam to cuff edge
    BODY_LENGTH = "body_length"  # high point shoulder to hem
    NECK_WIDTH = "neck_width"  # collar, flat
    ARMHOLE_DEPTH = "armhole_depth"
    CUFF_WIDTH = "cuff_width"

    # --- Lower body ---------------------------------------------------------
    WAISTBAND_WIDTH = "waistband_width"  # flat, relaxed
    SEAT_WIDTH = "seat_width"  # flat, at the fullest point
    THIGH_WIDTH = "thigh_width"  # flat, just below the crotch seam
    KNEE_WIDTH = "knee_width"  # flat, at the knee
    LEG_OPENING_WIDTH = "leg_opening_width"  # flat, at the hem
    INSEAM_LENGTH = "inseam_length"  # crotch seam to hem
    OUTSEAM_LENGTH = "outseam_length"  # waistband to hem
    FRONT_RISE = "front_rise"  # waistband to crotch seam, down the front


class GarmentRegion(StrEnum):
    """Which half of the body a garment covers.

    Not cosmetic: it decides which dimensions are even considered. A trouser
    has no chest and a shirt has no inseam, and a system that scored both
    against every dimension would spend most of its output explaining what it
    could not compare.
    """

    UPPER = "upper"
    LOWER = "lower"


class LegStyle(StrEnum):
    """How far down the leg a garment reaches.

    The lower-body counterpart of ``SleeveStyle``, and it exists for the same
    reason: comparing a 25 cm short against a 78 cm inseam would report a
    catastrophic misfit on a perfectly normal pair of shorts.
    """

    LONG = "long"
    CROPPED = "cropped"
    SHORT = "short"


class GarmentClass(StrEnum):
    """Construction class, which governs how much ease a garment needs.

    A woven shirt and a knit t-shirt fitting the same body have very different
    measurements: a knit borrows ease from its own stretch, so it is cut far
    closer. Treating them with one set of ease targets is the single most
    common way a size recommender goes wrong.
    """

    WOVEN_SHIRT = "woven_shirt"
    KNIT_TOP = "knit_top"

    WOVEN_BOTTOMS = "woven_bottoms"
    """Trousers, chinos, jeans, tailored shorts. No give of its own."""

    KNIT_BOTTOMS = "knit_bottoms"
    """Joggers, track pants, anything cut from jersey or a heavy knit.

    Cut far closer than a woven for the same body, for exactly the reason a
    t-shirt is cut closer than a shirt.
    """


class GarmentType(StrEnum):
    """What a shopper calls a garment, as distinct from how it is constructed.

    ``GarmentClass`` is the engineering fact that decides ease: a woven has no
    give, a knit does. ``GarmentType`` is the word on the label. Several types
    map onto one class - a formal shirt and a casual shirt are both woven
    shirts and are scored identically - but they are listed, filtered and
    shopped for separately, so the catalogue records both.

    Keeping them apart means the fit engine never has to know what a garment
    is called, and the interface never has to know how it is scored.
    """

    FORMAL_SHIRT = "formal_shirt"
    CASUAL_SHIRT = "casual_shirt"
    TSHIRT = "tshirt"
    SHIRT_TOP = "shirt_top"
    """Women's woven shirt or top. One type rather than the men's formal/casual
    split, because the two are not distinguished as sharply at retail."""

    # --- Lower body ---------------------------------------------------------
    TROUSERS = "trousers"
    JEANS = "jeans"
    SHORTS = "shorts"
    JOGGERS = "joggers"


_GARMENT_TYPE_CLASS: dict[GarmentType, GarmentClass] = {
    GarmentType.FORMAL_SHIRT: GarmentClass.WOVEN_SHIRT,
    GarmentType.CASUAL_SHIRT: GarmentClass.WOVEN_SHIRT,
    GarmentType.TSHIRT: GarmentClass.KNIT_TOP,
    GarmentType.SHIRT_TOP: GarmentClass.WOVEN_SHIRT,
    GarmentType.TROUSERS: GarmentClass.WOVEN_BOTTOMS,
    GarmentType.JEANS: GarmentClass.WOVEN_BOTTOMS,
    GarmentType.SHORTS: GarmentClass.WOVEN_BOTTOMS,
    GarmentType.JOGGERS: GarmentClass.KNIT_BOTTOMS,
}

_CLASS_REGION: dict[GarmentClass, GarmentRegion] = {
    GarmentClass.WOVEN_SHIRT: GarmentRegion.UPPER,
    GarmentClass.KNIT_TOP: GarmentRegion.UPPER,
    GarmentClass.WOVEN_BOTTOMS: GarmentRegion.LOWER,
    GarmentClass.KNIT_BOTTOMS: GarmentRegion.LOWER,
}

_GARMENT_TYPE_LEG_STYLE: dict[GarmentType, LegStyle] = {
    GarmentType.TROUSERS: LegStyle.LONG,
    GarmentType.JEANS: LegStyle.LONG,
    GarmentType.JOGGERS: LegStyle.LONG,
    GarmentType.SHORTS: LegStyle.SHORT,
}

_GARMENT_TYPE_BODY_TYPES: dict[GarmentType, frozenset[BodyType]] = {
    GarmentType.FORMAL_SHIRT: frozenset({BodyType.MALE}),
    GarmentType.CASUAL_SHIRT: frozenset({BodyType.MALE}),
    GarmentType.TSHIRT: frozenset({BodyType.MALE, BodyType.FEMALE}),
    GarmentType.SHIRT_TOP: frozenset({BodyType.FEMALE}),
    GarmentType.TROUSERS: frozenset({BodyType.MALE, BodyType.FEMALE}),
    GarmentType.JEANS: frozenset({BodyType.MALE, BodyType.FEMALE}),
    GarmentType.SHORTS: frozenset({BodyType.MALE, BodyType.FEMALE}),
    GarmentType.JOGGERS: frozenset({BodyType.MALE, BodyType.FEMALE}),
}

_GARMENT_TYPE_LABELS: dict[GarmentType, str] = {
    GarmentType.FORMAL_SHIRT: "Formal Shirt",
    GarmentType.CASUAL_SHIRT: "Casual Shirt",
    GarmentType.TSHIRT: "T-Shirt",
    GarmentType.SHIRT_TOP: "Shirt / Top",
    GarmentType.TROUSERS: "Trousers",
    GarmentType.JEANS: "Jeans",
    GarmentType.SHORTS: "Shorts",
    GarmentType.JOGGERS: "Joggers",
}


def garment_class_of(garment_type: GarmentType) -> GarmentClass:
    """How this type is constructed, and therefore how it is scored."""
    return _GARMENT_TYPE_CLASS[garment_type]


def garment_type_label(garment_type: GarmentType) -> str:
    """The name a shopper would recognise."""
    return _GARMENT_TYPE_LABELS[garment_type]


def garment_types_for(body_type: BodyType) -> tuple[GarmentType, ...]:
    """The types offered for a body type, in the order they are shown."""
    return tuple(
        garment_type
        for garment_type in GarmentType
        if body_type in _GARMENT_TYPE_BODY_TYPES[garment_type]
    )


def garment_type_suits(garment_type: GarmentType, body_type: BodyType) -> bool:
    """Whether this type is cut for this body type."""
    return body_type in _GARMENT_TYPE_BODY_TYPES[garment_type]


def region_of(garment_class: GarmentClass) -> GarmentRegion:
    """Which half of the body this class covers."""
    return _CLASS_REGION[garment_class]


def leg_style_of(garment_type: GarmentType) -> LegStyle:
    """How far down the leg this type reaches. ``LONG`` for upper-body types,
    which never have the comparison applied to them anyway."""
    return _GARMENT_TYPE_LEG_STYLE.get(garment_type, LegStyle.LONG)


class SleeveStyle(StrEnum):
    """Sleeve length class.

    Used to suppress comparisons that would be nonsense: a short sleeve is
    ~22 cm and the wearer's arm is ~60 cm, so comparing the two as a length
    would report a catastrophic misfit on a perfectly normal t-shirt.
    """

    LONG = "long"
    SHORT = "short"
    SLEEVELESS = "sleeveless"


class ComparisonType(StrEnum):
    """How a garment dimension is compared against a body measurement."""

    CIRCUMFERENCE = "circumference"
    """Flat garment width is doubled, then compared against a body girth."""

    LINEAR = "linear"
    """A straight-line garment span compared against a body span."""

    LENGTH = "length"
    """A garment length compared against a body length. Never stretch-relieved."""


class FitIntent(StrEnum):
    """How close to the body the wearer wants the garment to sit."""

    SLIM = "slim"
    REGULAR = "regular"
    RELAXED = "relaxed"


class MeasurementSource(StrEnum):
    """Where a body measurement came from. Surfaced in the interface."""

    ESTIMATED = "estimated"
    """Derived by the measurement engine from images. An estimate."""

    USER_CONFIRMED = "user_confirmed"
    """An estimate the user reviewed and accepted unchanged."""

    TAPE_MEASURED = "tape_measured"
    """Entered by the user from a physical tape measurement."""


class GarmentProvenance(StrEnum):
    """Where a garment measurement came from. Surfaced in the interface."""

    OFFICIAL_SIZE_CHART = "official_size_chart"
    """Transcribed from the brand's published size guide."""

    PHYSICALLY_MEASURED = "physically_measured"
    """Measured from the actual garment with a tape."""

    USER_ENTERED = "user_entered"
    """Supplied by a user; unverified."""

    SYNTHETIC_DEMO = "synthetic_demo"
    """Constructed for demonstration. Never presented as a real product."""

    @property
    def tier(self) -> int:
        """How much a measurement from this source can be relied on.

        3 is a garment someone put a tape around; 0 is a number this project
        made up for a demonstration. The ordering exists so confidence is
        computed from the *source* of the data rather than from whether it
        happens to be present, and so the interface can sort and badge by it.
        """
        return _PROVENANCE_TIER[self]

    @property
    def weight(self) -> float:
        """Confidence contribution, in [0, 1].

        ``SYNTHETIC_DEMO`` contributes exactly zero. That is why this project
        honestly reports 0% garment-data confidence on its own seeded
        catalogue instead of a comfortable-looking number.
        """
        return _PROVENANCE_WEIGHT[self]

    @property
    def is_real_world(self) -> bool:
        """Whether this describes a garment that exists outside the demo."""
        return self is not GarmentProvenance.SYNTHETIC_DEMO


_PROVENANCE_TIER: dict[GarmentProvenance, int] = {
    GarmentProvenance.PHYSICALLY_MEASURED: 3,
    GarmentProvenance.OFFICIAL_SIZE_CHART: 2,
    GarmentProvenance.USER_ENTERED: 1,
    GarmentProvenance.SYNTHETIC_DEMO: 0,
}

_PROVENANCE_WEIGHT: dict[GarmentProvenance, float] = {
    # A tape on the actual garment is the reference the whole system compares
    # against, so it is the only source that scores full marks.
    GarmentProvenance.PHYSICALLY_MEASURED: 1.0,
    # A published chart describes the pattern, not the garment; cutting and
    # finishing move real dimensions away from it.
    GarmentProvenance.OFFICIAL_SIZE_CHART: 0.8,
    # Someone measured something, but nothing here verified how.
    GarmentProvenance.USER_ENTERED: 0.4,
    # Invented for a demonstration. Contributes nothing, by design.
    GarmentProvenance.SYNTHETIC_DEMO: 0.0,
}


class FitClassification(StrEnum):
    """Qualitative verdict for a single dimension."""

    TOO_TIGHT = "too_tight"
    TIGHT = "tight"
    GOOD = "good"
    LOOSE = "loose"
    TOO_LOOSE = "too_loose"


class FitVerdict(StrEnum):
    """Qualitative verdict for a garment size as a whole."""

    EXCELLENT = "excellent"
    GOOD = "good"
    ACCEPTABLE = "acceptable"
    POOR = "poor"
    UNSUITABLE = "unsuitable"


class ConfidenceLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


# ---------------------------------------------------------------------------
# Body-type-dependent presentation
# ---------------------------------------------------------------------------

_FEMALE_SITE_LABELS: dict[BodySite, str] = {
    BodySite.CHEST_GIRTH: "Bust",
}
"""Sites a female profile names differently.

Only the label changes. ``CHEST_GIRTH`` deliberately remains the site a bust
is stored under rather than gaining a ``BUST_GIRTH`` of its own, because the
site is the join between the body and the garment: it appears in ``PAIRINGS``,
in every ease-band table, in the cross-section stack and in the measurement
engine's output. A parallel site would double all of that to express a
difference that is purely one of naming, and would silently score a female
profile against nothing the first time a table was missed.
"""

_DEFAULT_SITE_LABELS: dict[BodySite, str] = {
    BodySite.NECK_GIRTH: "Neck",
    BodySite.CHEST_GIRTH: "Chest",
    BodySite.WAIST_GIRTH: "Waist",
    BodySite.HIP_GIRTH: "Hip",
    BodySite.SHOULDER_WIDTH: "Shoulder",
    BodySite.UPPER_ARM_GIRTH: "Upper arm",
    BodySite.SLEEVE_LENGTH: "Sleeve length",
    BodySite.OUTSEAM_TO_HIP: "Shoulder to hip",
    BodySite.BACK_WIDTH: "Back width",
    BodySite.TORSO_LENGTH: "Torso length",
    BodySite.HEIGHT: "Height",
    BodySite.THIGH_GIRTH: "Thigh",
    BodySite.KNEE_GIRTH: "Knee",
    BodySite.ANKLE_GIRTH: "Ankle",
    BodySite.INSEAM: "Inseam",
    BodySite.RISE: "Rise",
}


def site_label(site: BodySite, body_type: BodyType = BodyType.MALE) -> str:
    """How a site is named in the interface for this body type."""
    if body_type is BodyType.FEMALE and site in _FEMALE_SITE_LABELS:
        return _FEMALE_SITE_LABELS[site]
    return _DEFAULT_SITE_LABELS.get(site, site.value.replace("_", " ").title())
