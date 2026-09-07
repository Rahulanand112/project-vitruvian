"""Cross-brand size translation against the seeded catalogue.

    node scripts/py.mjs scripts/demo_cross_brand.py

Demonstrates the headline claim: the same body takes different size labels
across brands, and the system can say why.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.session import session_scope  # noqa: E402
from app.domain.recommendation import recommend_size, translate_across_brands  # noqa: E402
from app.services.catalogue import list_products, to_domain_garment  # noqa: E402
from tests.domain import fixtures  # noqa: E402

RULE = "=" * 78


def main() -> None:
    profile = fixtures.body_profile()

    with session_scope() as session:
        garments = [to_domain_garment(row) for row in list_products(session)]

    print(f"\n{RULE}")
    print(f"  BODY: {profile.label}")
    chest = profile.value(fixtures.BodySite.CHEST_GIRTH)
    shoulder = profile.value(fixtures.BodySite.SHOULDER_WIDTH)
    waist = profile.value(fixtures.BodySite.WAIST_GIRTH)
    print(f"  chest {chest:.0f} cm | shoulder {shoulder:.0f} cm | waist {waist:.0f} cm")
    print(f"  fit intent: {profile.fit_intent.value}")
    print(RULE)

    translation = translate_across_brands(profile, garments)

    print(f"\n  {'BRAND':<12}{'PRODUCT':<26}{'SIZE':>6}{'SCORE':>8}{'VERDICT':>12}{'CHEST EASE':>12}")
    print("  " + "-" * 76)
    for e in translation.equivalents:
        ease = f"{e.chest_ease_cm:+.1f} cm" if e.chest_ease_cm is not None else "-"
        print(
            f"  {e.brand:<12}{e.product[:25]:<26}{(e.size_label or '-'):>6}"
            f"{e.score:>8.1f}{e.verdict.value:>12}{ease:>12}"
        )

    print(f"\n  {translation.explanation}\n")

    print(RULE)
    print("  WHY THAT SIZE - one product in detail")
    print(RULE)
    oxford = next(g for g in garments if g.name == "Classic Oxford Shirt")
    rec = recommend_size(profile, oxford)
    print(f"\n  {rec.brand} {rec.product}")
    print(f"  RECOMMENDED: {rec.recommended_size}")
    print(f"  {rec.headline}\n")
    print("  Sizes considered and set aside:")
    for r in rec.rejected:
        print(f"    {r.size_label:<5} {r.score:>5.1f}  {r.reason}")
    print()


if __name__ == "__main__":
    main()
