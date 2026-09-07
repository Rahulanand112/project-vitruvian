"""Personal calibration of the girth model.

The claim being tested: one tape measurement improves several estimates,
because the correction it reveals is a property of the person rather than of
the one measurement they happened to take.
"""

from __future__ import annotations

import pytest
from app.domain.bodymodel.cross_section import (
    apply_calibration,
    solve_calibration,
)
from app.domain.enums import BodySite
from app.domain.measurement.engine import estimate_measurements
from app.domain.measurement.geometry import ellipse_perimeter

from tests.domain import capture_fixtures as cf


def _sections():
    return estimate_measurements(cf.submission()).cross_sections


def test_solving_recovers_the_factor_that_explains_the_tape() -> None:
    sections = _sections()
    chest = next(s for s in sections if s.site is BodySite.CHEST_GIRTH)

    # Claim the tape read 5% more than the ellipse predicted.
    target = chest.girth_cm * 1.05
    coefficient = solve_calibration(sections, BodySite.CHEST_GIRTH, target)

    assert coefficient == pytest.approx(1.05, rel=1e-6)


def test_applying_the_factor_reproduces_the_tape_measurement() -> None:
    sections = _sections()
    chest = next(s for s in sections if s.site is BodySite.CHEST_GIRTH)
    target = chest.girth_cm + 4.0

    coefficient = solve_calibration(sections, BodySite.CHEST_GIRTH, target)
    corrected, _ = apply_calibration(sections, coefficient)

    corrected_chest = next(s for s in corrected if s.site is BodySite.CHEST_GIRTH)
    assert corrected_chest.girth_cm == pytest.approx(target)


def test_the_correction_reaches_the_other_measurements() -> None:
    """The point of calibrating rather than overwriting."""
    sections = _sections()
    chest = next(s for s in sections if s.site is BodySite.CHEST_GIRTH)

    coefficient = solve_calibration(sections, BodySite.CHEST_GIRTH, chest.girth_cm * 1.06)
    corrected, corrections = apply_calibration(sections, coefficient)

    waist_before = next(s for s in sections if s.site is BodySite.WAIST_GIRTH)
    waist_after = next(s for s in corrected if s.site is BodySite.WAIST_GIRTH)

    assert waist_after.girth_cm == pytest.approx(waist_before.girth_cm * 1.06, rel=1e-6)
    assert len(corrections) == len(sections)


def test_the_measured_silhouette_is_not_altered() -> None:
    """Width and depth came from the image and were not what was wrong."""
    sections = _sections()
    corrected, _ = apply_calibration(sections, 1.08)

    for before, after in zip(sections, corrected, strict=True):
        assert after.width_cm == before.width_cm
        assert after.depth_cm == before.depth_cm
        assert after.shape_coefficient == pytest.approx(1.08)


def test_calibrating_twice_converges_rather_than_compounding() -> None:
    """Re-calibrating to the same tape value must be a no-op, not a doubling."""
    sections = _sections()
    chest = next(s for s in sections if s.site is BodySite.CHEST_GIRTH)
    target = chest.girth_cm * 1.07

    first_k = solve_calibration(sections, BodySite.CHEST_GIRTH, target)
    once, _ = apply_calibration(sections, first_k)

    second_k = solve_calibration(once, BodySite.CHEST_GIRTH, target)
    twice, _ = apply_calibration(once, second_k)

    assert second_k == pytest.approx(first_k, rel=1e-9)
    chest_twice = next(s for s in twice if s.site is BodySite.CHEST_GIRTH)
    assert chest_twice.girth_cm == pytest.approx(target)


def test_an_uncalibrated_section_reports_the_raw_geometry() -> None:
    sections = _sections()
    for section in sections:
        assert section.shape_coefficient == 1.0
        assert not section.is_calibrated
        assert section.girth_cm == pytest.approx(
            ellipse_perimeter(section.width_cm / 2, section.depth_cm / 2)
        )


def test_calibrating_against_a_site_with_no_section_is_explained() -> None:
    sections = _sections()
    with pytest.raises(ValueError, match="nothing to calibrate against"):
        solve_calibration(sections, BodySite.NECK_GIRTH, 40.0)


def test_a_nonsense_tape_value_is_rejected() -> None:
    with pytest.raises(ValueError, match="must be positive"):
        solve_calibration(_sections(), BodySite.CHEST_GIRTH, 0.0)
