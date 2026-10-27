"""Body type carried end to end: male stays the default, female is a real body.

The point of these tests is not that female constants exist, but that they
reach every stage - measurement levels, cross-section split, rendered surface,
ease bands and the fit score - and that adding them did not weaken the
invariants the male path already relied on.
"""

from __future__ import annotations

import pytest
from app.domain.bodymodel.cross_section import (
    model_from_profile,
    section_geometry_for,
)
from app.domain.bodymodel.surface import (
    FEMALE_SHAPES,
    SHAPES,
    build_body_surface,
    polygon_perimeter,
    proportions_for,
    scale_outline_to_girth,
    section_outline,
    shape_for,
)
from app.domain.enums import (
    BodySite,
    BodyType,
    FitIntent,
    GarmentClass,
    GarmentDimension,
    GarmentRegion,
    region_of,
)
from app.domain.fit.config import BANDS_BY_BODY_TYPE, band_for
from app.domain.fit.engine import analyse_size
from app.domain.measurement.anatomy import (
    levels_for,
    tailor_shoulder_width,
)

from tests.domain.fixtures import body_profile, female_profile, knit_tee, woven_shirt

# ---------------------------------------------------------------------------
# Backward compatibility
# ---------------------------------------------------------------------------


def test_a_profile_without_a_body_type_is_male() -> None:
    """Every request written before this field existed must behave as it did."""
    assert body_profile().body_type is BodyType.MALE


def test_the_male_path_still_uses_the_original_constants() -> None:
    """Female constants were added alongside the male ones, not over them."""
    assert shape_for("chest") == SHAPES["chest"]
    assert shape_for("chest", BodyType.MALE) == SHAPES["chest"]
    assert proportions_for(BodyType.MALE).shoulder_depth_of_chest == 0.86
    assert levels_for(BodyType.MALE) == levels_for()


# ---------------------------------------------------------------------------
# The invariant, for the new shapes
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("label", sorted(FEMALE_SHAPES))
def test_every_female_shape_stays_measurable(label: str) -> None:
    """The measurability invariant is not negotiable for a new body type.

    Whatever the exponent and front ratio say, an outline scaled to a girth
    must have exactly that perimeter. A female shape that broke this would
    render a body whose numbers disagreed with its picture.
    """
    raw = section_outline(1.0, 0.75, shape_for(label, BodyType.FEMALE))
    scaled = scale_outline_to_girth(raw, 92.5)
    assert polygon_perimeter(scaled) == pytest.approx(92.5, rel=1e-9)


def test_every_female_shape_carries_a_rationale() -> None:
    """These are modelling assumptions, so each must say why it holds."""
    missing = [label for label, shape in FEMALE_SHAPES.items() if not shape.rationale.strip()]
    assert missing == []


def test_the_female_shape_table_covers_the_male_one() -> None:
    """A level present for one body type must be present for the other, or a
    female body would silently fall back to a plain ellipse there."""
    assert set(FEMALE_SHAPES) == set(SHAPES)


# ---------------------------------------------------------------------------
# The two bodies actually differ
# ---------------------------------------------------------------------------


def test_the_bust_projects_further_forward_than_a_male_chest() -> None:
    """The clearest single difference between the two trunk models."""
    male = section_outline(36.0, 26.0, shape_for("chest", BodyType.MALE))
    female = section_outline(36.0, 26.0, shape_for("chest", BodyType.FEMALE))
    assert max(z for _, z in female) > max(z for _, z in male)


def test_the_female_waist_is_more_defined_than_the_male_one() -> None:
    """A higher exponent is a flatter-sided, more suppressed waist section."""
    assert (
        shape_for("waist", BodyType.FEMALE).exponent > shape_for("waist", BodyType.MALE).exponent
    )


def test_a_female_hip_is_wider_and_shallower_at_the_same_girth() -> None:
    """The depth-to-width ratio is what makes a typed-in female profile render
    as a female silhouette rather than a narrow male one."""
    male_ratio = section_geometry_for(BodyType.MALE)[BodySite.HIP_GIRTH][2]
    female_ratio = section_geometry_for(BodyType.FEMALE)[BodySite.HIP_GIRTH][2]
    assert female_ratio < male_ratio


def test_a_female_shoulder_correction_is_smaller() -> None:
    """Narrower girdle, less deltoid mass outboard of the landmark."""
    assert tailor_shoulder_width(35.0, BodyType.FEMALE) < tailor_shoulder_width(
        35.0, BodyType.MALE
    )


def test_the_female_bust_level_sits_higher_than_the_male_chest_level() -> None:
    male_chest = next(level for level in levels_for(BodyType.MALE) if level.name == "chest")
    female_bust = next(level for level in levels_for(BodyType.FEMALE) if level.name == "chest")
    assert female_bust.torso_fraction < male_chest.torso_fraction


# ---------------------------------------------------------------------------
# It reaches the rendered body
# ---------------------------------------------------------------------------


def test_the_body_type_survives_into_the_model_and_the_surface() -> None:
    model = model_from_profile(female_profile())
    assert model.body_type is BodyType.FEMALE
    assert build_body_surface(model).body_type is BodyType.FEMALE


def test_two_bodies_of_identical_measurements_render_differently() -> None:
    """Same girths, same height, different body type - different silhouette.

    This is the test that would fail if the body type were accepted at the
    boundary and then dropped before the geometry was built.
    """
    shared = {
        BodySite.CHEST_GIRTH: 92.0,
        BodySite.WAIST_GIRTH: 76.0,
        BodySite.HIP_GIRTH: 96.0,
    }
    male = build_body_surface(
        model_from_profile(body_profile(shared, body_type=BodyType.MALE))
    )
    female = build_body_surface(
        model_from_profile(body_profile(shared, body_type=BodyType.FEMALE))
    )

    male_chest = male.ring("Chest")
    female_chest = female.ring("Chest")
    assert male_chest is not None and female_chest is not None
    assert female_chest.depth_cm > male_chest.depth_cm
    assert female_chest.width_cm < male_chest.width_cm


def test_a_female_body_still_measures_what_it_was_given() -> None:
    """The invariant, end to end: the rendered ring's perimeter is the girth."""
    surface = build_body_surface(
        model_from_profile(body_profile({BodySite.CHEST_GIRTH: 94.0}, body_type=BodyType.FEMALE))
    )
    chest = surface.ring("Chest")
    assert chest is not None
    assert chest.girth_cm == pytest.approx(94.0, rel=1e-6)
    assert polygon_perimeter(chest.points) == pytest.approx(94.0, rel=1e-3)


# ---------------------------------------------------------------------------
# Ease bands
# ---------------------------------------------------------------------------


def test_every_band_of_every_body_type_is_valid_and_explained() -> None:
    for body_type, classes in BANDS_BY_BODY_TYPE.items():
        for garment_class, dimensions in classes.items():
            for dimension, band in dimensions.items():
                where = f"{body_type.value}/{garment_class.value}/{dimension.value}"
                assert band.ideal_min_cm <= band.ideal_max_cm, where
                assert band.rationale.strip(), where
                assert band.penalty_per_cm_tight >= band.penalty_per_cm_loose, where


def test_both_body_types_score_the_same_dimensions() -> None:
    """A dimension scored for one body type and not the other would silently
    drop out of the analysis rather than report a reason."""
    for garment_class in GarmentClass:
        male = set(BANDS_BY_BODY_TYPE[BodyType.MALE][garment_class])
        female = set(BANDS_BY_BODY_TYPE[BodyType.FEMALE][garment_class])
        assert male == female, garment_class.value


# The classes that cover each half of the body. Derived rather than listed,
# so a new garment class joins the right tests without anybody remembering to
# add it.
UPPER_CLASSES = [c for c in GarmentClass if region_of(c) is GarmentRegion.UPPER]
LOWER_CLASSES = [c for c in GarmentClass if region_of(c) is GarmentRegion.LOWER]


def test_every_garment_class_belongs_to_one_half_of_the_body() -> None:
    """Otherwise the split below would quietly skip a class."""
    assert UPPER_CLASSES and LOWER_CLASSES
    assert len(UPPER_CLASSES) + len(LOWER_CLASSES) == len(list(GarmentClass))


def test_a_bust_needs_less_ease_than_a_male_chest() -> None:
    """The headline difference between the two upper-body band tables."""
    for garment_class in UPPER_CLASSES:
        male = band_for(
            garment_class, GarmentDimension.CHEST_WIDTH, FitIntent.REGULAR, BodyType.MALE
        )
        female = band_for(
            garment_class, GarmentDimension.CHEST_WIDTH, FitIntent.REGULAR, BodyType.FEMALE
        )
        assert male is not None and female is not None
        assert female.ideal_min_cm < male.ideal_min_cm


def test_a_womans_trouser_is_cut_for_a_fuller_seat() -> None:
    """The lower-body counterpart, and the opposite direction.

    The hip is the fullest trunk level on a female body rather than the
    chest, so a women's trouser is drafted with a larger waist-to-seat
    difference - the seat band sits *higher* than the men's, where the bust
    band sits lower than the male chest. Asserting both directions stops
    "women's bands are smaller" becoming a rule of thumb that gets applied
    where it does not hold.
    """
    for garment_class in LOWER_CLASSES:
        male = band_for(
            garment_class, GarmentDimension.SEAT_WIDTH, FitIntent.REGULAR, BodyType.MALE
        )
        female = band_for(
            garment_class, GarmentDimension.SEAT_WIDTH, FitIntent.REGULAR, BodyType.FEMALE
        )
        assert male is not None and female is not None
        assert female.ideal_max_cm > male.ideal_max_cm
        assert female.weight >= male.weight


def test_the_female_waist_carries_more_weight_than_the_male_one() -> None:
    """A women's shirt is shaped at the waist; a men's often is not."""
    male = band_for(
        GarmentClass.WOVEN_SHIRT, GarmentDimension.WAIST_WIDTH, FitIntent.REGULAR, BodyType.MALE
    )
    female = band_for(
        GarmentClass.WOVEN_SHIRT, GarmentDimension.WAIST_WIDTH, FitIntent.REGULAR, BodyType.FEMALE
    )
    assert male is not None and female is not None
    assert female.weight > male.weight


@pytest.mark.parametrize("body_type", list(BodyType))
@pytest.mark.parametrize("garment_class", list(GarmentClass))
def test_intent_shifts_apply_to_both_body_types(
    body_type: BodyType, garment_class: GarmentClass
) -> None:
    """Slim must ask for less room and relaxed for more, whoever is wearing it.

    Checked against whichever girth the class actually has - the chest for a
    top, the seat for a trouser - rather than assuming every garment has a
    chest.
    """
    dimension = (
        GarmentDimension.CHEST_WIDTH
        if region_of(garment_class) is GarmentRegion.UPPER
        else GarmentDimension.SEAT_WIDTH
    )
    slim = band_for(garment_class, dimension, FitIntent.SLIM, body_type)
    regular = band_for(garment_class, dimension, FitIntent.REGULAR, body_type)
    relaxed = band_for(garment_class, dimension, FitIntent.RELAXED, body_type)
    assert slim is not None and regular is not None and relaxed is not None
    assert slim.ideal_min_cm < regular.ideal_min_cm < relaxed.ideal_min_cm
    assert slim.ideal_max_cm < regular.ideal_max_cm < relaxed.ideal_max_cm


@pytest.mark.parametrize("body_type", list(BodyType))
@pytest.mark.parametrize("garment_class", LOWER_CLASSES)
def test_the_waistband_does_not_move_with_fit_intent(
    body_type: BodyType, garment_class: GarmentClass
) -> None:
    """The one girth that is deliberately exempt.

    A waistband has to grip whatever fit was asked for. A "relaxed" trouser
    is relaxed through the seat and leg; it is not falling down. Shifting the
    waistband with intent would make a relaxed fit mean a trouser that does
    not stay up, which nobody asking for a relaxed fit means.
    """
    bands = [
        band_for(garment_class, GarmentDimension.WAISTBAND_WIDTH, intent, body_type)
        for intent in FitIntent
    ]
    assert all(b is not None for b in bands)
    assert len({b.ideal_min_cm for b in bands if b}) == 1
    assert len({b.ideal_max_cm for b in bands if b}) == 1


@pytest.mark.parametrize("body_type", list(BodyType))
def test_leg_girths_shift_less_than_trunk_girths(body_type: BodyType) -> None:
    """There is simply less room in a leg to give away.

    A thigh band is 4-12 cm where a shirt chest is 14-22. Shifting a slim fit
    by the trunk figure would push the thigh straight through the bottom of
    its band and call every slim trouser too tight.
    """

    def shift(garment_class: GarmentClass, dimension: GarmentDimension) -> float:
        slim = band_for(garment_class, dimension, FitIntent.SLIM, body_type)
        regular = band_for(garment_class, dimension, FitIntent.REGULAR, body_type)
        assert slim is not None and regular is not None
        return regular.ideal_min_cm - slim.ideal_min_cm

    trunk = shift(GarmentClass.WOVEN_SHIRT, GarmentDimension.CHEST_WIDTH)
    leg = shift(GarmentClass.WOVEN_BOTTOMS, GarmentDimension.THIGH_WIDTH)

    assert 0 < leg < trunk


# ---------------------------------------------------------------------------
# It reaches the score
# ---------------------------------------------------------------------------


def test_a_female_profile_is_scored_against_the_female_bands() -> None:
    """The same garment on the same measurements must score differently for
    the two body types, because the targets differ."""
    shirt = woven_shirt()
    size = shirt.size("L")
    assert size is not None

    shared = {
        BodySite.CHEST_GIRTH: 96.0,
        BodySite.WAIST_GIRTH: 82.0,
        BodySite.HIP_GIRTH: 96.0,
    }
    male = analyse_size(body_profile(shared, body_type=BodyType.MALE), shirt, size)
    female = analyse_size(body_profile(shared, body_type=BodyType.FEMALE), shirt, size)
    assert male.final_score != female.final_score


def test_a_female_profile_produces_a_complete_analysis() -> None:
    """Every stage has to accept the new body type, not merely the first one."""
    for garment in (woven_shirt(), knit_tee()):
        for size in garment.sizes:
            result = analyse_size(female_profile(), garment, size)
            assert result.dimensions, f"{garment.name} {size.label} scored nothing"
            assert 0.0 <= result.final_score <= 100.0


def test_a_female_profile_names_the_chest_site_bust() -> None:
    assert female_profile().label_for(BodySite.CHEST_GIRTH) == "Bust"
    assert body_profile().label_for(BodySite.CHEST_GIRTH) == "Chest"
