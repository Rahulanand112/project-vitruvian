"""Catalogue endpoints, exercised against the seeded database."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_brands_are_listed(client: TestClient) -> None:
    response = client.get("/api/catalogue/brands")
    assert response.status_code == 200

    names = {b["name"] for b in response.json()}
    assert {"Meridian", "Northfield", "Kestrel", "Aria"} <= names


def test_products_are_listed_with_size_labels(client: TestClient) -> None:
    response = client.get("/api/catalogue/products")
    assert response.status_code == 200

    products = response.json()
    assert len(products) >= 6

    oxford = next(p for p in products if p["name"] == "Classic Oxford Shirt")
    assert oxford["brand"] == "Meridian"
    assert oxford["garment_class"] == "woven_shirt"
    assert oxford["size_labels"] == ["S", "M", "L", "XL"]


def test_products_can_be_filtered_by_brand(client: TestClient) -> None:
    response = client.get("/api/catalogue/products", params={"brand": "Aria"})
    assert response.status_code == 200

    products = response.json()
    assert products
    assert {p["brand"] for p in products} == {"Aria"}
    assert all(p["garment_class"] == "knit_top" for p in products)


def test_product_detail_includes_measurements_and_provenance(client: TestClient) -> None:
    listing = client.get("/api/catalogue/products").json()
    product_id = next(p["id"] for p in listing if p["name"] == "Classic Oxford Shirt")

    response = client.get(f"/api/catalogue/products/{product_id}")
    assert response.status_code == 200

    product = response.json()
    assert product["fabric"]["name"] == "Cotton oxford"
    assert product["fabric"]["is_knit"] is False

    large = next(s for s in product["sizes"] if s["size_label"] == "L")
    dimensions = {m["dimension"]: m for m in large["measurements"]}
    assert dimensions["chest_width"]["value_cm"] == 58.0

    # Every measurement must declare where it came from.
    for measurement in large["measurements"]:
        assert measurement["provenance"]


def test_seed_data_is_labelled_as_demonstration_data(client: TestClient) -> None:
    """The catalogue must not present constructed numbers as real ones."""
    listing = client.get("/api/catalogue/products").json()
    product = client.get(f"/api/catalogue/products/{listing[0]['id']}").json()

    provenances = {
        m["provenance"] for s in product["sizes"] for m in s["measurements"]
    }
    assert provenances == {"synthetic_demo"}


def test_unknown_product_returns_404(client: TestClient) -> None:
    assert client.get("/api/catalogue/products/999999").status_code == 404


def test_barcode_resolves_to_a_product_and_a_size(client: TestClient) -> None:
    response = client.get("/api/catalogue/barcode/8901234500035")
    assert response.status_code == 200

    payload = response.json()
    assert payload["size_label"] == "L"
    assert payload["product"]["name"] == "Classic Oxford Shirt"
    assert payload["product"]["brand"] == "Meridian"


def test_unknown_barcode_explains_why_it_cannot_be_resolved(client: TestClient) -> None:
    """The message must not imply barcodes carry measurements."""
    response = client.get("/api/catalogue/barcode/0000000000000")
    assert response.status_code == 404
    assert "do not contain garment measurements" in response.json()["detail"]
