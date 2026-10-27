"""The heatmap must agree with the fit engine.

This is the regression test for the defect Release 2 set out to fix. The 3D
view was coloured by fixed thresholds on the radial gap - under 0.4 cm was
"contact", under 1.2 cm "close" - while the engine scored each dimension
against a band that depends on the garment's class, the wearer's body type and
their fit intent. A knit tee with +4 cm of chest ease is *good* to the engine,
because the knit band starts at 4 cm, but its mean gap is about 0.64 cm, so
the picture painted a warning colour beside a passing verdict.

The project's central claim is that the picture and the numbers cannot
disagree. A colour scale that ignored the band broke it.
"""

from __future__ import annotations

import pytest
from app.domain.bodymodel.cross_section import model_from_profile
from app.domain.bodymodel.surface import build_body_surface
from app.domain.enums import BodySite, BodyType, FitIntent, GarmentDimension
from app.domain.fit.engine import analyse_size
from app.domain.fit.heatmap import FitState
from app.domain.garment import Garment
from app.services.geometry import dressed_body

from tests.domain.fixtures import body_profile, knit_tee, woven_shirt

# The levels the engine scores directly, and the ring that carries each.
LEVEL_TO_DIMENSION = {
    "Chest": GarmentDimension.CHEST_WIDTH,
    "Waist": GarmentDimension.WAIST_WIDTH,
    "Hip": GarmentDimension.HEM_WIDTH,
}

CLASSIFICATION_TO_STATE = {
    "too_tight": FitState.TOO_TIGHT,
    "tight": FitState.TIGHT,
    "good": FitState.GOOD,
    "loose": FitState.LOOSE,
    "too_loose": FitState.TOO_LOOSE,
}


def _dress(profile, garment: Garment, size_label: str):
    body = build_body_surface(model_from_profile(profile))
    size = garment.size(size_label)
    assert size is not None
    return dressed_body(
        body,
        garment,
        size,
        upper_arm_girth_cm=profile.value(BodySite.UPPER_ARM_GIRTH),
        profile=profile,
    )


# ---------------------------------------------------------------------------
# The headline defect
# ---------------------------------------------------------------------------


def test_a_well_fitting_knit_is_not_painted_as_a_warning() -> None:
    """The exact case the old colour scale got wrong.

    A knit with ease inside its own band produces a radial gap well under the
    old 1.2 cm "close" threshold. Judged against the band it belongs to, it is
    simply a good fit.
    """
    tee = knit_tee()
    profile = body_profile()

    best = max(
        (analyse_size(profile, tee, size) for size in tee.sizes),
        key=lambda r: r.final_score,
    )
    chest = next(d for d in best.dimensions if d.dimension is GarmentDimension.CHEST_WIDTH)
    assert chest.classification.value == "good", "fixture no longer exercises the defect"

    dressed = _dress(profile, tee, best.size_label)
    assert dressed is not None and dressed.heatmap is not None

    ring = dressed.heatmap.ring("Chest")
    assert ring is not None
    assert ring.dominant_state is FitState.GOOD

    # And the mean gap really is in the range the old scale called "close",
    # so this test would fail against the previous implementation.
    mean_gap = sum(
        r.mean_cm for r in dressed.clearance.rings if r.label.lower() == "chest"
    )
    assert mean_gap < 1.2


# ---------------------------------------------------------------------------
# The agreement property, across the whole catalogue
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("intent", list(FitIntent))
@pytest.mark.parametrize("body_type", list(BodyType))
def test_the_heatmap_agrees_with_the_engine(body_type: BodyType, intent: FitIntent) -> None:
    """For every garment, size, body type and fit intent, the colour at a
    scored level must be the classification the engine gave that dimension.

    This is the property that makes the picture trustworthy. It holds by
    construction - both sides call `scoring.classify()` against the band
    `config.band_for()` returns - but construction is exactly the kind of
    thing that quietly stops being true, so it is asserted.
    """
    profile = body_profile(body_type=body_type, intent=intent)
    checked = 0
    disagreements: list[str] = []

    for garment in (woven_shirt(), knit_tee()):
        for size in garment.sizes:
            result = analyse_size(profile, garment, size)
            dressed = _dress(profile, garment, size.size_label)
            if dressed is None or dressed.heatmap is None:
                continue

            by_dimension = {d.dimension: d for d in result.dimensions}
            for level, dimension in LEVEL_TO_DIMENSION.items():
                ring = dressed.heatmap.ring(level)
                scored = by_dimension.get(dimension)
                if ring is None or scored is None:
                    continue

                checked += 1
                expected = CLASSIFICATION_TO_STATE[scored.classification.value]
                if ring.dominant_state is FitState.CANNOT_CLOSE:
                    # A shell that cannot be brought onto the body is a
                    # geometric fact with no counterpart in the score, and it
                    # may only arise where the engine also says too tight.
                    if scored.classification.value != "too_tight":
                        disagreements.append(
                            f"{garment.name} {size.size_label} {level}: "
                            f"cannot_close but engine says {scored.classification.value}"
                        )
                    continue
                if ring.dominant_state is not expected:
                    disagreements.append(
                        f"{garment.name} {size.size_label} {level}: "
                        f"heatmap {ring.dominant_state.value} vs "
                        f"engine {scored.classification.value} "
                        f"(ease {scored.effective_ease_cm:.1f}, "
                        f"band {scored.ideal_min_cm}..{scored.ideal_max_cm}, "
                        f"ring mean {ring.mean_ease_cm:.1f})"
                    )

    assert checked >= 12, "too few level comparisons to be meaningful"
    assert disagreements == []


def test_the_ring_ease_is_the_number_the_engine_scored() -> None:
    """Not merely the same label: the same number.

    The level's ease is a girth difference, which is exactly what the engine
    subtracts, so these must agree to floating-point precision rather than to
    within a tolerance. If they ever drift, the colour and the figure beside
    it are describing different garments.
    """
    shirt = woven_shirt()
    profile = body_profile()

    compared = 0
    for size in shirt.sizes:
        result = analyse_size(profile, shirt, size)
        dressed = _dress(profile, shirt, size.size_label)
        assert dressed is not None and dressed.heatmap is not None

        by_dimension = {d.dimension: d for d in result.dimensions}
        for level, dimension in LEVEL_TO_DIMENSION.items():
            ring = dressed.heatmap.ring(level)
            scored = by_dimension.get(dimension)
            if ring is None or scored is None:
                continue
            compared += 1
            assert ring.ring_ease_cm == pytest.approx(scored.effective_ease_cm, abs=1e-6), (
                f"{size.size_label} {level}"
            )
    assert compared >= 6


def test_the_per_angle_mean_is_close_to_the_ring_ease_but_need_not_equal_it() -> None:
    """The documented limit of the radial conversion.

    Converting each angle's gap back into a girth ease is exact only when the
    garment is a uniform scaling of the body. A real shell is rounder than the
    body it covers, so the mean of those conversions drifts from the true
    girth ease by a small amount. That drift is why the level's verdict is
    taken from the girths instead - this test pins down how large it actually
    is, so a future change that made it worse would be visible.
    """
    shirt = woven_shirt()
    profile = body_profile()

    drifts = []
    for size in shirt.sizes:
        dressed = _dress(profile, shirt, size.size_label)
        assert dressed is not None and dressed.heatmap is not None
        for level in LEVEL_TO_DIMENSION:
            ring = dressed.heatmap.ring(level)
            if ring is not None:
                drifts.append(abs(ring.mean_ease_cm - ring.ring_ease_cm))

    assert drifts
    assert max(drifts) < 3.0, f"radial conversion drifted by {max(drifts):.2f} cm"


# ---------------------------------------------------------------------------
# It responds to the things the band depends on
# ---------------------------------------------------------------------------


def test_fit_intent_changes_the_colour_without_changing_the_body() -> None:
    """A relaxed wearer wants more room, so the same garment reads tighter."""
    shirt = woven_shirt()
    size = shirt.size("M")
    assert size is not None

    def chest_ring(intent: FitIntent):
        profile = body_profile(intent=intent)
        dressed = _dress(profile, shirt, "M")
        assert dressed is not None and dressed.heatmap is not None
        return dressed.heatmap.ring("Chest")

    slim = chest_ring(FitIntent.SLIM)
    relaxed = chest_ring(FitIntent.RELAXED)
    assert slim is not None and relaxed is not None

    # The band moved, so the target did; the geometry did not. Note this is
    # asserted on the *raw* ease: the effective one legitimately moves with
    # intent, because stretch relief is capped at the bottom of the band.
    assert slim.ideal_min_cm < relaxed.ideal_min_cm
    assert slim.mean_raw_ease_cm == pytest.approx(relaxed.mean_raw_ease_cm, abs=1e-9)


def test_a_knit_and_a_woven_of_the_same_ease_are_coloured_differently() -> None:
    """The defect in one sentence: the class decides the target."""
    profile = body_profile()
    woven = _dress(profile, woven_shirt(), "M")
    knit = _dress(profile, knit_tee(), "M")
    assert woven is not None and knit is not None
    assert woven.heatmap is not None and knit.heatmap is not None

    woven_chest = woven.heatmap.ring("Chest")
    knit_chest = knit.heatmap.ring("Chest")
    assert woven_chest is not None and knit_chest is not None
    assert woven_chest.ideal_min_cm != knit_chest.ideal_min_cm


def test_a_derived_level_says_which_level_governs_it() -> None:
    """The abdomen has no band of its own; it must not invent one."""
    dressed = _dress(body_profile(), woven_shirt(), "L")
    assert dressed is not None and dressed.heatmap is not None

    derived = [r for r in dressed.heatmap.rings if r.site is None]
    assert derived, "no derived rings in the surface"
    for ring in derived:
        assert ring.governed_by
        assert ring.governed_by.lower() in {"chest", "waist", "hip", "neck"}


def test_every_sampled_angle_gets_a_state() -> None:
    dressed = _dress(body_profile(), woven_shirt(), "L")
    assert dressed is not None and dressed.heatmap is not None

    for ring in dressed.heatmap.rings:
        assert len(ring.states) == dressed.heatmap.angles
        assert len(ring.local_ease_cm) == dressed.heatmap.angles


# ---------------------------------------------------------------------------
# And it still does not touch the score
# ---------------------------------------------------------------------------


def test_the_heatmap_does_not_change_the_score() -> None:
    """Decision 3 of the brief, restated for the new classification.

    The heatmap now reads the bands, so it would be easy for it to start
    feeding back into them. It must not: the clearance field is derived from
    the same girths the ease figures use, so scoring it would count one
    measurement twice while appearing to corroborate it.
    """
    shirt = woven_shirt()
    profile = body_profile()

    for size in shirt.sizes:
        without = analyse_size(profile, shirt, size)
        dressed = _dress(profile, shirt, size.size_label)
        assert dressed is not None
        assert dressed.heatmap is not None
        with_geometry = analyse_size(profile, shirt, size)
        assert with_geometry.final_score == without.final_score
