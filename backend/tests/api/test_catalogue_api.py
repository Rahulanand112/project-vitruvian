"""Catalogue endpoints, exercised against the seeded database.

Updated for Release 2, which replaced the demonstration catalogue. The old
file referenced four brands (Meridian, Northfield, Kestrel, Aria) and products
named for their fabric; the catalogue is now three invented brands carrying a
men's and a women's line each, with product names a shopper would recognise
and a cut label that describes the garment's actual ease. Every assertion
below is the same assertion the previous version made - structure, filtering,
provenance, barcode resolution - re-pointed at the current data, plus the new
properties the rebuild is supposed to guarantee.
"""

from __future__ import annotations

import json
import re
from itertools import pairwise
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

REFERENCE_BRAND = "Mehra & Co."
REFERENCE_PRODUCT = "Regular Fit Formal Shirt"

SEED_FILE = Path(__file__).resolve().parents[3] / "data" / "seed" / "catalogue.json"


def _seed() -> dict:
    return json.loads(SEED_FILE.read_text(encoding="utf-8"))


def _products(client: TestClient, **params: str) -> list[dict]:
    response = client.get("/api/catalogue/products", params=params)
    assert response.status_code == 200, response.text
    return response.json()


# ---------------------------------------------------------------------------
# Listing
# ---------------------------------------------------------------------------


def test_brands_are_listed(client: TestClient) -> None:
    response = client.get("/api/catalogue/brands")
    assert response.status_code == 200

    names = {b["name"] for b in response.json()}
    assert {"Mehra & Co.", "Indigo Lane", "Tashan Clothing"} <= names


def test_products_are_listed_with_size_labels(client: TestClient) -> None:
    products = _products(client)
    assert len(products) >= 12

    shirt = next(
        p
        for p in products
        if p["name"] == REFERENCE_PRODUCT and p["brand"] == REFERENCE_BRAND
    )
    assert shirt["garment_class"] == "woven_shirt"
    assert shirt["garment_type"] == "formal_shirt"
    assert shirt["garment_type_label"] == "Formal Shirt"
    assert shirt["body_type"] == "male"
    assert shirt["size_labels"] == ["S", "M", "L", "XL", "XXL"]


def test_products_can_be_filtered_by_brand(client: TestClient) -> None:
    products = _products(client, brand="Indigo Lane")
    assert products
    assert {p["brand"] for p in products} == {"Indigo Lane"}


def test_products_can_be_filtered_by_body_type(client: TestClient) -> None:
    """A shopper is only ever shown garments cut for their own body."""
    for body_type in ("male", "female"):
        products = _products(client, body_type=body_type)
        assert products, f"no {body_type} garments"
        assert {p["body_type"] for p in products} == {body_type}

    assert len(_products(client, body_type="male")) + len(
        _products(client, body_type="female")
    ) == len(_products(client))


def test_products_can_be_filtered_by_garment_type(client: TestClient) -> None:
    products = _products(client, body_type="male", garment_type="tshirt")
    assert products
    assert {p["garment_type"] for p in products} == {"tshirt"}
    assert {p["garment_class"] for p in products} == {"knit_top"}


def test_garment_types_are_offered_per_body_type(client: TestClient) -> None:
    """The interface must not hard-code this list; it is a catalogue fact."""
    male = client.get("/api/catalogue/garment-types", params={"body_type": "male"}).json()
    female = client.get("/api/catalogue/garment-types", params={"body_type": "female"}).json()

    # Upper body first, then lower, in the order the enum declares them.
    assert [t["garment_type"] for t in male] == [
        "formal_shirt",
        "casual_shirt",
        "tshirt",
        "trousers",
        "jeans",
        "shorts",
        "joggers",
    ]
    assert [t["garment_type"] for t in female] == [
        "tshirt",
        "shirt_top",
        "trousers",
        "jeans",
        "shorts",
        "joggers",
    ]
    # The men's-only shirt split does not appear for women; the bottoms do for
    # both, because a trouser is a trouser.
    assert "formal_shirt" not in [t["garment_type"] for t in female]
    assert {t["label"] for t in male} >= {"Formal Shirt", "T-Shirt", "Jeans", "Shorts"}


def test_every_offered_garment_type_actually_has_products(client: TestClient) -> None:
    """An empty category in the picker is a dead end for the shopper."""
    for body_type in ("male", "female"):
        offered = client.get(
            "/api/catalogue/garment-types", params={"body_type": body_type}
        ).json()
        for entry in offered:
            products = _products(
                client, body_type=body_type, garment_type=entry["garment_type"]
            )
            assert products, f"{body_type}/{entry['garment_type']} is offered but empty"


# ---------------------------------------------------------------------------
# Detail and provenance
# ---------------------------------------------------------------------------


def test_product_detail_includes_measurements_and_provenance(client: TestClient) -> None:
    listing = _products(client)
    product_id = next(
        p["id"]
        for p in listing
        if p["name"] == REFERENCE_PRODUCT and p["brand"] == REFERENCE_BRAND
    )

    response = client.get(f"/api/catalogue/products/{product_id}")
    assert response.status_code == 200

    product = response.json()
    assert product["fabric"]["name"] == "Cotton poplin"
    assert product["fabric"]["is_knit"] is False

    large = next(s for s in product["sizes"] if s["size_label"] == "L")
    dimensions = {m["dimension"]: m for m in large["measurements"]}
    assert dimensions["chest_width"]["value_cm"] == 61.0

    for measurement in large["measurements"]:
        assert measurement["provenance"]


def test_seed_data_is_labelled_as_demonstration_data(client: TestClient) -> None:
    """The catalogue must not present constructed numbers as real ones."""
    listing = _products(client)
    product = client.get(f"/api/catalogue/products/{listing[0]['id']}").json()

    provenances = {m["provenance"] for s in product["sizes"] for m in s["measurements"]}
    assert provenances == {"synthetic_demo"}


def test_unknown_product_returns_404(client: TestClient) -> None:
    assert client.get("/api/catalogue/products/999999").status_code == 404


# ---------------------------------------------------------------------------
# Barcodes
# ---------------------------------------------------------------------------


def test_barcode_resolves_to_a_product_and_a_size(client: TestClient) -> None:
    response = client.get("/api/catalogue/barcode/8901000000008")
    assert response.status_code == 200

    payload = response.json()
    assert payload["size_label"] == "L"
    assert payload["product"]["name"] == REFERENCE_PRODUCT
    assert payload["product"]["brand"] == REFERENCE_BRAND


def test_every_barcode_in_the_catalogue_is_unique(client: TestClient) -> None:
    """A repeated barcode would resolve a scan to the wrong garment."""
    barcodes = [
        size["barcode"]
        for brand in _seed()["brands"]
        for product in brand["products"]
        for size in product["sizes"]
    ]
    assert barcodes
    duplicates = {code for code in barcodes if barcodes.count(code) > 1}
    assert duplicates == set()
    assert all(len(code) == 13 and code.isdigit() for code in barcodes)


def test_unknown_barcode_explains_why_it_cannot_be_resolved(client: TestClient) -> None:
    """The message must not imply barcodes carry measurements."""
    response = client.get("/api/catalogue/barcode/0000000000000")
    assert response.status_code == 404
    assert "do not contain garment measurements" in response.json()["detail"]


# ---------------------------------------------------------------------------
# The rebuilt catalogue's own guarantees
# ---------------------------------------------------------------------------

# Brands whose real sizing this project must never claim to describe. The
# catalogue is invented; naming a real company beside invented measurements
# would misrepresent that company.
REAL_BRANDS = (
    "peter england",
    "allen solly",
    "van heusen",
    "raymond",
    "fabindia",
    "roadster",
    "louis philippe",
    "arrow",
    "park avenue",
    "john players",
    "flying machine",
    "wrogn",
    "hrx",
    "jack & jones",
    "levi",
    "zara",
    "h&m",
    "uniqlo",
    "nike",
    "adidas",
    "puma",
    "myntra",
    "lifestyle",
    "westside",
    "biba",
    "w for woman",
    "global desi",
)


def test_no_real_brand_name_appears_in_the_catalogue() -> None:
    # Whole words only. A substring search reports "Arrow" inside "narrow",
    # which appears legitimately in a brand note describing its house block.
    document = _seed()
    haystack = json.dumps(document).lower()
    found = [
        name
        for name in REAL_BRANDS
        if re.search(rf"(?<![a-z]){re.escape(name)}(?![a-z])", haystack)
    ]
    assert found == [], f"real brand names in demonstration data: {found}"


def test_the_catalogue_declares_itself_synthetic() -> None:
    notice = _seed()["_notice"]
    assert notice["provenance"] == "SYNTHETIC_DEMO"
    assert "invented" in notice["summary"].lower()


_CUT_RANK = {"Fitted": 0, "Slim Fit": 0, "Regular Fit": 1, "Relaxed Fit": 2, "Oversized": 3}


def _cut_of(name: str) -> str | None:
    return next((cut for cut in _CUT_RANK if name.startswith(cut)), None)


def test_every_product_name_declares_a_cut() -> None:
    names = [p["name"] for b in _seed()["brands"] for p in b["products"]]
    undeclared = [name for name in names if _cut_of(name) is None]
    assert undeclared == []


def test_a_cut_label_describes_the_garments_actual_ease() -> None:
    """The property the generator exists to guarantee.

    Within one brand, body type and garment type, a Slim Fit must really be
    drafted with less chest ease than the Regular Fit beside it, and an
    Oversized with considerably more. If this failed, the engine's verdict
    would contradict the word on the label.
    """
    groups: dict[tuple[str, str, str], list[tuple[int, str, float]]] = {}
    for brand in _seed()["brands"]:
        for product in brand["products"]:
            cut = _cut_of(product["name"])
            assert cut is not None
            medium = next(
                (s for s in product["sizes"] if s["label"] == "M"), product["sizes"][0]
            )
            # The headline girth differs by region: a top is claimed tighter
            # or looser at the chest, a trouser at the thigh. Comparing a
            # trouser's chest would compare nothing, since it has none.
            measurements = medium["measurements"]
            headline = (
                measurements["chest_width"]
                if "chest_width" in measurements
                else measurements["thigh_width"]
            ) * 2
            key = (brand["name"], product["body_type"], product["garment_type"])
            groups.setdefault(key, []).append((_CUT_RANK[cut], product["name"], headline))

    compared = 0
    for key, entries in groups.items():
        entries.sort()
        for tighter, looser in pairwise(entries):
            if tighter[0] == looser[0]:
                continue
            compared += 1
            assert tighter[2] < looser[2], (
                f"{key}: {tighter[1]} ({tighter[2]} cm) is not cut tighter than "
                f"{looser[1]} ({looser[2]} cm)"
            )
    assert compared >= 6, "too few cut pairs compared to be meaningful"


@pytest.mark.parametrize("body_type", ["male", "female"])
def test_the_three_brands_are_cut_about_a_size_apart(
    client: TestClient, body_type: str
) -> None:
    """Cross-brand translation needs brands that genuinely disagree."""
    by_brand: dict[str, float] = {}
    for brand in _seed()["brands"]:
        product = next(
            p
            for p in brand["products"]
            if p["body_type"] == body_type and _cut_of(p["name"]) == "Regular Fit"
        )
        medium = next(s for s in product["sizes"] if s["label"] == "M")
        by_brand[brand["name"]] = medium["measurements"]["chest_width"] * 2

    spread = max(by_brand.values()) - min(by_brand.values())
    assert spread >= 8.0, f"brands barely differ: {by_brand}"
