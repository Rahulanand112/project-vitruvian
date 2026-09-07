"""The whole pipeline, end to end, in one run.

    node scripts/py.mjs scripts/demo_pipeline.py

Starts from a synthetic capture - the numbers a browser would extract from two
photographs - and follows them all the way to a cross-brand recommendation.
Every stage prints what it produced, so a break anywhere is visible.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.session import session_scope  # noqa: E402
from app.domain.enums import BodySite  # noqa: E402
from app.domain.measurement.engine import estimate_measurements  # noqa: E402
from app.domain.recommendation import (  # noqa: E402
    recommend_size,
    translate_across_brands,
)
from app.services.catalogue import list_products, to_domain_garment  # noqa: E402
from tests.domain import capture_fixtures as cf  # noqa: E402

RULE = "=" * 78


def stage(number: int, title: str) -> None:
    print(f"\n{RULE}\n  [{number}] {title}\n{RULE}")


def main() -> None:
    # ---- 1. What the browser would send -----------------------------------
    stage(1, "CAPTURE  (what the browser extracts and sends)")
    submission = cf.submission()
    print(f"    stated height        {submission.height_cm:.0f} cm")
    print(f"    front view           {submission.front.image_width_px}x"
          f"{submission.front.image_height_px} px, subject "
          f"{submission.front.subject_pixel_height:.0f} px tall")
    print(f"    silhouette samples   {len(submission.front.widths_px)}")
    print(f"    landmarks            {len(submission.front.landmarks)}")
    print(f"    side view            {'yes' if submission.side else 'no'}")
    print("\n    No image data is present in this payload - by construction.")

    # ---- 2. Measurement ----------------------------------------------------
    stage(2, "MEASUREMENT  (estimated, with method and confidence)")
    result = estimate_measurements(submission)
    print(f"    {'SITE':<20}{'VALUE':>9}{'CONF':>7}   METHOD")
    print("    " + "-" * 72)
    for estimate in result.estimates:
        print(
            f"    {estimate.site.value:<20}{estimate.value_cm:>7.1f} cm"
            f"{estimate.confidence:>7.0%}   {estimate.method[:38]}"
        )

    # ---- 3. Capture quality ------------------------------------------------
    stage(3, "CAPTURE QUALITY  (why the confidence is what it is)")
    for component in result.quality.components:
        score = f"{component.score:.0%}" if component.score is not None else "n/a"
        print(f"    {component.name:<26}{score:>6}  (weight {component.weight:.0f})")
    print(f"\n    combined: {result.quality.overall:.0%}"
          "   [weighted geometric mean - the weakest component dominates]")
    for warning in result.quality.warnings:
        print(f"    ! {warning}")

    # ---- 4. Body profile ---------------------------------------------------
    stage(4, "BODY PROFILE  (handed to the fit engine)")
    profile = result.to_profile("Demo subject")
    print(f"    {profile.label}: {len(profile.measurements)} measurements, "
          f"all marked ESTIMATED")
    chest = profile.get(BodySite.CHEST_GIRTH)
    if chest:
        print(f"    chest {chest.value_cm:.1f} cm, confidence {chest.confidence:.0%} "
              f"({chest.level.value})")

    # ---- 5. Fit ------------------------------------------------------------
    with session_scope() as session:
        garments = [to_domain_garment(row) for row in list_products(session)]

    oxford = next(g for g in garments if g.name == "Classic Oxford Shirt")

    stage(5, f"FIT ANALYSIS  ({oxford.brand} {oxford.name})")
    recommendation = recommend_size(profile, oxford)
    print(f"    RECOMMENDED: size {recommendation.recommended_size}")
    print(f"    {recommendation.headline}\n")

    best = recommendation.best_result
    if best is not None:
        print(f"    {'DIMENSION':<15}{'BODY':>8}{'GARMENT':>9}{'EASE':>8}"
              f"{'TARGET':>12}{'SCORE':>7}  STATUS")
        print("    " + "-" * 70)
        for d in best.dimensions:
            target = f"{d.ideal_min_cm:.0f}..{d.ideal_max_cm:.0f}"
            print(
                f"    {d.label:<15}{d.body_value_cm:>8.1f}{d.garment_equivalent_cm:>9.1f}"
                f"{d.effective_ease_cm:>+8.1f}{target:>12}{d.score:>7.0f}  "
                f"{d.classification.value}"
            )

    # ---- 6. Why not the others --------------------------------------------
    stage(6, "WHY NOT THE OTHER SIZES")
    for rejected in recommendation.rejected:
        print(f"    {rejected.size_label:<5}{rejected.score:>6.1f}  {rejected.reason}")

    # ---- 7. Cross-brand ----------------------------------------------------
    stage(7, "CROSS-BRAND TRANSLATION")
    translation = translate_across_brands(profile, garments)
    print(f"    {'BRAND':<12}{'PRODUCT':<27}{'SIZE':>5}{'SCORE':>7}{'CHEST EASE':>12}")
    print("    " + "-" * 70)
    for equivalent in translation.equivalents:
        ease = (
            f"{equivalent.chest_ease_cm:+.1f} cm"
            if equivalent.chest_ease_cm is not None
            else "-"
        )
        print(
            f"    {equivalent.brand:<12}{equivalent.product[:26]:<27}"
            f"{str(equivalent.size_label):>5}{equivalent.score:>7.1f}{ease:>12}"
        )
    print(f"\n    {translation.explanation}\n")


if __name__ == "__main__":
    main()
