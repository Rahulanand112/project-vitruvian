"""Vocabulary shared by the body model, the garment model and the fit engine.

Every length in this system is in **centimetres**. There is no unit field to
get wrong: values are centimetres by construction, validated at the boundary.
"""

from __future__ import annotations

from enum import StrEnum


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


GIRTH_SITES: frozenset[BodySite] = frozenset(
    {
        BodySite.NECK_GIRTH,
        BodySite.CHEST_GIRTH,
        BodySite.WAIST_GIRTH,
        BodySite.HIP_GIRTH,
        BodySite.UPPER_ARM_GIRTH,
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


class GarmentClass(StrEnum):
    """Construction class, which governs how much ease a garment needs.

    A woven shirt and a knit t-shirt fitting the same body have very different
    measurements: a knit borrows ease from its own stretch, so it is cut far
    closer. Treating them with one set of ease targets is the single most
    common way a size recommender goes wrong.
    """

    WOVEN_SHIRT = "woven_shirt"
    KNIT_TOP = "knit_top"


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
