"""The ideal garment measurements must be the engine's own arithmetic, inverted.

The panel this module feeds tells the user what a garment that fits them would
measure. It would be easy to write those numbers in the interface from the
ease bands - and that copy would be a second implementation of the fit rules,
free to drift from the one that produces the recommendation printed beside it.

So the property asserted here is the strong form: build a garment whose flat
measurements are exactly the targets, score it with the real engine, and it
must come out perfect. Not "close", not "good" - 100, with every dimension
classified ``good``. If the inversion is wrong by so much as the halving of a
girth, this fails.
"""

from __future__ import annotations

import pytest
from app.domain.enums import (
    BodyType,
    ComparisonType,
    FitIntent,
    GarmentClass,
    GarmentDimension,
    GarmentProvenance,
    SleeveStyle,
)
from app.domain.fit.engine import analyse_size
from app.domain.fit.targets import garment_targets
from app.domain.garment import Garment, GarmentMeasurement, GarmentSize

from tests.domain.fixtures import RIGID_COTTON, STRETCH_JERSEY, body_profile

CLASSES = [GarmentClass.WOVEN_SHIRT, GarmentClass.KNIT_TOP]

_SLEEVE_STYLE = {
    # A woven shirt is long-sleeved, so its sleeve length is compared; the
    # knit band table has no sleeve length at all, so a short sleeve changes
    # nothing but matches the fixtures.
    GarmentClass.WOVEN_SHIRT: SleeveStyle.LONG,
    GarmentClass.KNIT_TOP: SleeveStyle.SHORT,
}

_FABRIC = {
    GarmentClass.WOVEN_SHIRT: RIGID_COTTON,
    GarmentClass.KNIT_TOP: STRETCH_JERSEY,
}


def _garment_at(
    profile, garment_class: GarmentClass, where: str
) -> tuple[Garment, GarmentSize]:
    """A garment measured exactly at the targets: ``min``, ``mid`` or ``max``."""
    targets = garment_targets(profile, garment_class)
    assert targets.targets, "no targets to build a garment from"

    values: dict[GarmentDimension, float] = {}
    for target in targets.targets:
        if where == "min":
            value = target.flat_min_cm
        elif where == "max":
            value = target.flat_max_cm
        else:
            value = (target.flat_min_cm + target.flat_max_cm) / 2.0
        values[target.dimension] = value

    size = GarmentSize(
        size_label=f"target-{where}",
        dimensions={
            dimension: GarmentMeasurement(
                dimension=dimension,
                value_cm=value,
                provenance=GarmentProvenance.SYNTHETIC_DEMO,
            )
            for dimension, value in values.items()
        },
    )
    garment = Garment(
        brand="Target",
        name="Garment built from the targets",
        garment_class=garment_class,
        sleeve_style=_SLEEVE_STYLE[garment_class],
        fabric=_FABRIC[garment_class],
        sizes=(size,),
    )
    return garment, size


# ---------------------------------------------------------------------------
# The inversion property
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("where", ["min", "mid", "max"])
@pytest.mark.parametrize("garment_class", CLASSES)
@pytest.mark.parametrize("intent", list(FitIntent))
@pytest.mark.parametrize("body_type", list(BodyType))
def test_a_garment_built_from_the_targets_scores_perfectly(
    body_type: BodyType, intent: FitIntent, garment_class: GarmentClass, where: str
) -> None:
    """Every edge of the target range must score full marks.

    The band is a plateau, so the bottom edge, the middle and the top edge all
    score 100. Testing all three catches an off-by-one-side error that a
    midpoint-only test would sail past.
    """
    profile = body_profile(body_type=body_type, intent=intent)
    garment, size = _garment_at(profile, garment_class, where)

    result = analyse_size(profile, garment, size)

    wrong = [
        f"{d.label} {d.classification.value} "
        f"(ease {d.effective_ease_cm:+.2f}, band {d.ideal_min_cm}..{d.ideal_max_cm})"
        for d in result.dimensions
        if d.classification.value != "good"
    ]
    assert wrong == []
    assert result.final_score == pytest.approx(100.0)
    assert result.verdict.value == "excellent"
    assert not result.veto_applied


@pytest.mark.parametrize("garment_class", CLASSES)
def test_a_girth_target_is_half_the_girth_and_a_span_target_is_not(
    garment_class: GarmentClass,
) -> None:
    """The halving is the step most easily lost, so it is asserted directly.

    A flat chest width is half a circumference; a shoulder span is not. Getting
    this backwards would double every girth target - and the resulting numbers
    would still look like plausible garment measurements, which is exactly why
    it needs a test rather than a reading.
    """
    profile = body_profile()
    targets = garment_targets(profile, garment_class)

    for target in targets.targets:
        expected_divisor = 2.0 if target.comparison is ComparisonType.CIRCUMFERENCE else 1.0
        assert target.is_half_measure is (expected_divisor == 2.0)
        assert target.flat_min_cm == pytest.approx(
            (target.body_value_cm + target.ease_min_cm) / expected_divisor
        )
        assert target.flat_max_cm == pytest.approx(
            (target.body_value_cm + target.ease_max_cm) / expected_divisor
        )


# ---------------------------------------------------------------------------
# It responds to the things the band depends on
# ---------------------------------------------------------------------------


def test_fit_intent_moves_the_target_without_moving_the_body() -> None:
    """The point of the panel: the preference changes the garment, not you."""
    chest_for = {}
    for intent in FitIntent:
        targets = garment_targets(
            body_profile(intent=intent), GarmentClass.WOVEN_SHIRT
        )
        chest = next(
            t for t in targets.targets if t.dimension is GarmentDimension.CHEST_WIDTH
        )
        chest_for[intent] = chest

    bodies = {t.body_value_cm for t in chest_for.values()}
    assert len(bodies) == 1, "the body measurement must not move with intent"

    assert (
        chest_for[FitIntent.SLIM].flat_min_cm
        < chest_for[FitIntent.REGULAR].flat_min_cm
        < chest_for[FitIntent.RELAXED].flat_min_cm
    )


def test_a_knit_target_is_closer_to_the_body_than_a_woven_one() -> None:
    profile = body_profile()
    woven = garment_targets(profile, GarmentClass.WOVEN_SHIRT)
    knit = garment_targets(profile, GarmentClass.KNIT_TOP)

    def chest(targets):
        return next(
            t for t in targets.targets if t.dimension is GarmentDimension.CHEST_WIDTH
        )

    assert chest(knit).flat_min_cm < chest(woven).flat_min_cm
    assert chest(knit).flat_max_cm < chest(woven).flat_max_cm


def test_a_female_profile_is_told_about_its_bust() -> None:
    """The label follows the body type, as it does everywhere else."""
    targets = garment_targets(
        body_profile(body_type=BodyType.FEMALE), GarmentClass.WOVEN_SHIRT
    )
    chest = next(
        t for t in targets.targets if t.dimension is GarmentDimension.CHEST_WIDTH
    )
    assert chest.body_label == "Bust"
    assert targets.body_type is BodyType.FEMALE


def test_a_knit_top_has_no_collar_target() -> None:
    """Absent because the class does not score it, not because data is missing."""
    profile = body_profile()
    knit = garment_targets(profile, GarmentClass.KNIT_TOP)

    dimensions = {t.dimension for t in knit.targets}
    assert GarmentDimension.NECK_WIDTH not in dimensions
    assert GarmentDimension.NECK_WIDTH not in {m.dimension for m in knit.missing}


def test_a_missing_body_measurement_is_reported_rather_than_omitted() -> None:
    """"We have no waist for you" is not the same as "this garment has no waist".

    Dropping the row silently would leave the user looking at a shorter table
    with no indication that the gap is theirs to fill.
    """
    from app.domain.enums import BodySite

    profile = body_profile(
        only={
            BodySite.HEIGHT,
            BodySite.CHEST_GIRTH,
            BodySite.SHOULDER_WIDTH,
        }
    )
    targets = garment_targets(profile, GarmentClass.WOVEN_SHIRT)

    missing = {m.dimension for m in targets.missing}
    assert GarmentDimension.WAIST_WIDTH in missing
    assert GarmentDimension.HEM_WIDTH in missing
    for entry in targets.missing:
        assert entry.reason
        assert entry.body_label

    produced = {t.dimension for t in targets.targets}
    assert GarmentDimension.CHEST_WIDTH in produced
    assert produced.isdisjoint(missing)


def test_no_accuracy_or_single_ideal_figure_is_claimed() -> None:
    """A plateau band cannot honestly be printed as one number."""
    targets = garment_targets(body_profile(), GarmentClass.WOVEN_SHIRT)
    assert "%" not in targets.note
    assert "accurate" not in targets.note.lower()
    for target in targets.targets:
        assert target.flat_max_cm > target.flat_min_cm
