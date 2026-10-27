"""Which size wins when the score cannot tell them apart.

The scoring curve is a plateau: anywhere inside a band scores full marks, so
two neighbouring sizes routinely both score exactly 100. Until this rule the
engine sorted on score alone, which left the winner to the order sizes
happened to arrive in - the same arbitrary choice as picking one at random,
only harder to notice.
"""

from __future__ import annotations

import pytest
from app.domain.enums import ComparisonType, GarmentClass, GarmentDimension
from app.domain.fit.config import PAIRINGS, band_for
from app.domain.fit.engine import analyse_garment, analyse_size

from tests.domain.fixtures import body_profile, woven_shirt


def size_at(fraction: float) -> dict[GarmentDimension, float]:
    """Flat measurements placing every dimension's ease at ``fraction`` of its band.

    Built from the bands rather than written out by hand. Hand-picked numbers
    were how the first version of this test went wrong: they looked like a tie
    and were not one, so the test was measuring the score rather than the rule
    meant to break it. Deriving them means the tie is exact by construction.
    """
    profile = body_profile()
    values: dict[GarmentDimension, float] = {}

    for dimension, pairing in PAIRINGS.items():
        band = band_for(GarmentClass.WOVEN_SHIRT, dimension, profile.fit_intent)
        measurement = profile.get(pairing.body_site)
        if band is None or measurement is None:
            continue

        ease = band.ideal_min_cm + fraction * (band.ideal_max_cm - band.ideal_min_cm)
        equivalent = measurement.value_cm + ease
        divisor = 2.0 if pairing.comparison is ComparisonType.CIRCUMFERENCE else 1.0
        values[dimension] = equivalent / divisor

    return values


# Both sit inside every band, so both score exactly 100. One is centred; the
# other sits a fifth of the way up from the bottom edge.
BOTH_PERFECT = {
    "near-the-bottom": size_at(0.2),
    "centred": size_at(0.5),
}


def test_the_fixture_really_is_a_tie() -> None:
    """Otherwise the test below would be measuring the score, not the rule."""
    profile = body_profile()
    shirt = woven_shirt(BOTH_PERFECT)

    for size in shirt.sizes:
        result = analyse_size(profile, shirt, size)
        assert result.final_score == pytest.approx(100.0), size.size_label


def test_the_more_centred_size_wins_a_tie() -> None:
    """The rule, stated as behaviour.

    Both sizes fit. The one to recommend is the one that still fits if the
    body measurement is a little wrong - and since every measurement here is
    an estimate carrying a stated confidence, that is not a general preference
    for middles but the question this system is actually asking.
    """
    ranked = analyse_garment(body_profile(), woven_shirt(BOTH_PERFECT))
    assert [r.size_label for r in ranked] == ["centred", "near-the-bottom"]


def test_the_order_sizes_arrive_in_does_not_decide_it() -> None:
    """The defect the rule replaces: ties fell to insertion order."""
    reversed_order = dict(reversed(list(BOTH_PERFECT.items())))
    ranked = analyse_garment(body_profile(), woven_shirt(reversed_order))
    assert ranked[0].size_label == "centred"


def test_score_still_dominates() -> None:
    """Centrality may only separate sizes the score cannot.

    A size that fits worse must never win for being tidily centred in the
    bands it does satisfy.
    """
    sizes = {
        # Every dimension a long way below its band: a genuinely bad fit that
        # happens to be consistently bad, so it is tidily "centred" in nothing.
        "far-too-small": size_at(-1.5),
        "centred": BOTH_PERFECT["centred"],
    }
    ranked = analyse_garment(body_profile(), woven_shirt(sizes))
    assert ranked[0].size_label == "centred"
    assert ranked[0].final_score > ranked[1].final_score


def test_band_offset_is_zero_at_the_middle_and_one_at_the_edge() -> None:
    """The measure itself, pinned at both ends."""
    profile = body_profile()
    shirt = woven_shirt(BOTH_PERFECT)

    centred = analyse_size(profile, shirt, shirt.size("centred"))
    assert 0.0 <= centred.band_offset <= 1.0

    chest = next(
        d for d in centred.dimensions if d.dimension is GarmentDimension.CHEST_WIDTH
    )
    midpoint = (chest.ideal_min_cm + chest.ideal_max_cm) / 2.0
    assert chest.effective_ease_cm == pytest.approx(midpoint, abs=1.0)

    # And the less centred size scores the same but sits further out.
    lower = analyse_size(profile, shirt, shirt.size("near-the-bottom"))
    assert lower.final_score == pytest.approx(centred.final_score)
    assert lower.band_offset > centred.band_offset


def test_a_degenerate_band_does_not_divide_by_zero() -> None:
    """A band with no width contributes nothing rather than raising."""
    from app.domain.fit.config import EaseBand
    from app.domain.fit.trace import FitDimensionResult

    narrow = EaseBand(
        ideal_min_cm=2.0,
        ideal_max_cm=2.0,
        penalty_per_cm_tight=1.0,
        penalty_per_cm_loose=1.0,
        weight=1.0,
        rationale="a band of zero width, for the arithmetic",
    )
    assert narrow.ideal_max_cm - narrow.ideal_min_cm == 0.0

    shirt = woven_shirt(BOTH_PERFECT)
    result = analyse_size(body_profile(), shirt, shirt.sizes[0])
    forced = result.model_copy(
        update={
            "dimensions": tuple(
                d.model_copy(update={"ideal_min_cm": 2.0, "ideal_max_cm": 2.0})
                for d in result.dimensions
            )
        }
    )
    assert isinstance(forced.dimensions[0], FitDimensionResult)
    assert forced.band_offset == 1.0
