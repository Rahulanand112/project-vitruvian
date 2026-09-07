"""Print a full fit analysis to the terminal.

A development tool for inspecting the engine's reasoning without a UI, and the
quickest way to sanity-check a change to the ease bands.

    node scripts/py.mjs scripts/demo_fit.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain.enums import FitIntent  # noqa: E402
from app.domain.fit.engine import analyse_garment, analyse_size  # noqa: E402
from tests.domain import fixtures  # noqa: E402

RULE = "=" * 78


def show_size_table(profile, garment) -> None:
    print(f"\n{RULE}\n  {garment.brand} - {garment.name}")
    print(f"  Body: {profile.label}  |  Fit intent: {profile.fit_intent.value}\n{RULE}")
    print(f"  {'SIZE':<6}{'SCORE':>8}{'VERDICT':>13}{'CONF':>7}{'COVER':>8}   LIMITING DIMENSION")
    print("  " + "-" * 74)

    for result in analyse_garment(profile, garment):
        limiting = result.limiting_dimension
        note = "-"
        if limiting is not None and not limiting.is_within_band:
            note = f"{limiting.label} {limiting.effective_ease_cm:+.1f} cm"
        flag = "  <-- VETO" if result.veto_applied else ""
        print(
            f"  {result.size_label:<6}"
            f"{result.final_score:>8.1f}"
            f"{result.verdict.value:>13}"
            f"{result.confidence.overall:>7.0%}"
            f"{result.confidence.coverage:>8.0%}"
            f"   {note}{flag}"
        )


def show_dimension_detail(profile, garment, size_label: str) -> None:
    result = analyse_size(profile, garment, garment.size(size_label))

    print(f"\n{RULE}\n  WHY SIZE {size_label}?  score {result.final_score:.1f}"
          f" ({result.verdict.value})\n{RULE}")
    print(
        f"  {'DIMENSION':<15}{'BODY':>8}{'GARMENT':>9}{'EASE':>8}"
        f"{'STRETCH':>9}{'EFFECT':>8}{'TARGET':>14}{'SCORE':>7}  STATUS"
    )
    print("  " + "-" * 90)

    for d in result.dimensions:
        target = f"{d.ideal_min_cm:.0f}..{d.ideal_max_cm:.0f}"
        print(
            f"  {d.label:<15}"
            f"{d.body_value_cm:>8.1f}"
            f"{d.garment_equivalent_cm:>9.1f}"
            f"{d.raw_ease_cm:>+8.1f}"
            f"{d.stretch_allowance_cm:>9.1f}"
            f"{d.effective_ease_cm:>+8.1f}"
            f"{target:>14}"
            f"{d.score:>7.0f}"
            f"  {d.classification.value}"
        )

    for skipped in result.skipped:
        print(f"  {skipped.dimension.value:<15}  skipped - {skipped.reason}")

    print(
        f"\n  Confidence {result.confidence.overall:.0%} "
        f"(body {result.confidence.body_measurement_confidence:.0%}, "
        f"garment data {result.confidence.garment_data_confidence:.0%}, "
        f"coverage {result.confidence.coverage:.0%})"
    )
    if result.veto_reason:
        print(f"\n  VETO: {result.veto_reason}")


def main() -> None:
    profile = fixtures.body_profile()
    shirt = fixtures.woven_shirt()

    show_size_table(profile, shirt)
    show_dimension_detail(profile, shirt, "L")

    print(f"\n\n{RULE}\n  SAME SHIRT, DIFFERENT FIT INTENT\n{RULE}")
    for intent in FitIntent:
        best = analyse_garment(fixtures.body_profile(intent=intent), shirt)[0]
        print(f"  {intent.value:<10} -> size {best.size_label:<4} (score {best.final_score:.1f})")

    print(f"\n\n{RULE}\n  A KNIT TEE IS SCORED AGAINST DIFFERENT TARGETS\n{RULE}")
    show_size_table(profile, fixtures.knit_tee())

    print(f"\n\n{RULE}\n  SHOULDER VETO: a size that is generous everywhere but wrong\n{RULE}")
    absurd = fixtures.woven_shirt(
        {"L": {**fixtures.WOVEN_SHIRT_SIZES["L"], fixtures.GD.SHOULDER_WIDTH: 54.0}}
    )
    show_dimension_detail(profile, absurd, "L")
    print()


if __name__ == "__main__":
    main()
