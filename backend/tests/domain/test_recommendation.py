"""Size recommendation and cross-brand translation behaviour."""

from __future__ import annotations

import pytest
from app.domain.enums import BodySite, FitIntent, GarmentDimension
from app.domain.recommendation import (
    recommend_size,
    translate_across_brands,
)

from tests.domain import fixtures


def test_recommends_the_size_that_fits() -> None:
    recommendation = recommend_size(fixtures.body_profile(), fixtures.woven_shirt())

    assert recommendation.recommended_size == "L"
    assert recommendation.has_recommendation
    assert recommendation.best_result is not None
    assert "L" in recommendation.headline


def test_every_rejected_size_carries_a_reason() -> None:
    recommendation = recommend_size(fixtures.body_profile(), fixtures.woven_shirt())

    rejected_labels = {r.size_label for r in recommendation.rejected}
    assert rejected_labels == {"S", "M", "XL"}
    for rejected in recommendation.rejected:
        assert rejected.reason
        assert rejected.reason.endswith(".")


def test_rejection_reason_names_the_limiting_dimension_and_the_numbers() -> None:
    recommendation = recommend_size(fixtures.body_profile(), fixtures.woven_shirt())

    small = next(r for r in recommendation.rejected if r.size_label == "S")
    assert "Chest" in small.reason
    assert "cm" in small.reason


def test_a_vetoed_size_is_never_recommended_even_when_top_scoring() -> None:
    """The veto must survive ranking, not merely lower a score."""
    profile = fixtures.body_profile()
    garment = fixtures.woven_shirt(
        {
            "M": fixtures.WOVEN_SHIRT_SIZES["M"],
            "L": {**fixtures.WOVEN_SHIRT_SIZES["L"], GarmentDimension.SHOULDER_WIDTH: 54.0},
        }
    )

    recommendation = recommend_size(profile, garment)

    assert recommendation.recommended_size == "M"
    vetoed = next(r for r in recommendation.rejected if r.size_label == "L")
    assert "compensate" in vetoed.reason


def test_no_suitable_size_returns_an_empty_recommendation() -> None:
    """Saying "nothing here fits" beats returning a least-bad guess."""
    profile = fixtures.body_profile()
    only_absurd = fixtures.woven_shirt(
        {"L": {**fixtures.WOVEN_SHIRT_SIZES["L"], GarmentDimension.SHOULDER_WIDTH: 56.0}}
    )

    recommendation = recommend_size(profile, only_absurd)

    assert recommendation.recommended_size is None
    assert not recommendation.has_recommendation
    assert "No size" in recommendation.headline


# ---------------------------------------------------------------------------
# Cross-brand
# ---------------------------------------------------------------------------


def _brand_variant(brand: str, offset_cm: float):
    """A shirt cut uniformly wider or narrower than the reference block."""
    sizes = {
        label: {
            dimension: value + (offset_cm / 2 if "width" in dimension.value else 0.0)
            for dimension, value in values.items()
        }
        for label, values in fixtures.WOVEN_SHIRT_SIZES.items()
    }
    return fixtures.woven_shirt(sizes, brand=brand, name=f"{brand} Shirt")


def test_same_body_takes_different_labels_across_brands() -> None:
    """The headline cross-brand claim."""
    profile = fixtures.body_profile()

    runs_small = _brand_variant("RunsSmall", -6.0)
    reference = _brand_variant("Reference", 0.0)
    runs_large = _brand_variant("RunsLarge", 6.0)

    translation = translate_across_brands(profile, [runs_small, reference, runs_large])

    by_brand = {e.brand: e.size_label for e in translation.equivalents}
    order = ["S", "M", "L", "XL"]

    assert order.index(by_brand["RunsLarge"]) < order.index(by_brand["Reference"])
    assert order.index(by_brand["Reference"]) < order.index(by_brand["RunsSmall"])
    assert translation.labels_disagree


def test_translation_explains_why_the_labels_differ() -> None:
    profile = fixtures.body_profile()
    translation = translate_across_brands(
        profile, [_brand_variant("A", -6.0), _brand_variant("B", 6.0)]
    )

    assert "measurements" in translation.explanation
    assert "A" in translation.explanation and "B" in translation.explanation


def test_translation_reports_agreement_when_brands_agree() -> None:
    profile = fixtures.body_profile()
    translation = translate_across_brands(
        profile, [_brand_variant("A", 0.0), _brand_variant("B", 0.0)]
    )

    assert not translation.labels_disagree
    assert "agree" in translation.explanation


def test_translation_survives_a_garment_it_cannot_compare() -> None:
    """One unusable garment must not take down the whole comparison."""
    profile = fixtures.body_profile(only={BodySite.HEIGHT, BodySite.CHEST_GIRTH})
    incomparable = fixtures.knit_tee()  # no chest-only overlap after skips

    translation = translate_across_brands(
        profile, [_brand_variant("Usable", 0.0), incomparable]
    )

    assert len(translation.equivalents) == 2
    assert any(e.size_label is not None for e in translation.equivalents)


def test_chest_ease_is_reported_as_the_common_axis() -> None:
    profile = fixtures.body_profile()
    translation = translate_across_brands(profile, [_brand_variant("A", 0.0)])

    equivalent = translation.equivalents[0]
    assert equivalent.chest_ease_cm is not None
    assert 0.0 < equivalent.chest_ease_cm < 40.0


@pytest.mark.parametrize("intent", list(FitIntent))
def test_translation_works_for_every_fit_intent(intent: FitIntent) -> None:
    profile = fixtures.body_profile(intent=intent)
    translation = translate_across_brands(profile, [_brand_variant("A", 0.0)])

    assert translation.equivalents[0].size_label is not None
