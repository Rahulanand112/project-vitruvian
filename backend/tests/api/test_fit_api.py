"""Fit analysis endpoints, end to end through HTTP."""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient

from tests.domain.fixtures import REFERENCE_BODY_CM


def reference_profile(**overrides: Any) -> dict[str, Any]:
    """The reference body as an API payload."""
    payload: dict[str, Any] = {
        "label": "Reference body",
        "height_cm": 175.0,
        "fit_intent": "regular",
        "measurements": [
            {
                "site": site.value,
                "value_cm": value,
                "source": "estimated",
                "confidence": 0.8,
                "method": "test payload",
            }
            for site, value in REFERENCE_BODY_CM.items()
        ],
    }
    payload.update(overrides)
    return payload


def _product_id(client: TestClient, name: str) -> int:
    products = client.get("/api/catalogue/products").json()
    return int(next(p["id"] for p in products if p["name"] == name))


def test_analyse_returns_a_recommendation_with_a_full_trace(client: TestClient) -> None:
    product_id = _product_id(client, "Classic Oxford Shirt")

    response = client.post(
        "/api/fit/analyse",
        json={"profile": reference_profile(), "product_id": product_id},
    )
    assert response.status_code == 200

    payload = response.json()
    assert payload["recommendation"]["recommended_size"] == "L"
    assert payload["recommendation"]["headline"]

    # Every size analysed, each carrying its own computation.
    assert {r["size_label"] for r in payload["results"]} == {"S", "M", "L", "XL"}

    large = next(r for r in payload["results"] if r["size_label"] == "L")
    chest = next(d for d in large["dimensions"] if d["dimension"] == "chest_width")
    assert chest["body_value_cm"] == 100.0
    assert chest["garment_equivalent_cm"] == 116.0
    assert chest["raw_ease_cm"] == 16.0
    assert chest["rationale"]
    assert chest["material_note"]


def test_rejected_sizes_come_back_with_reasons(client: TestClient) -> None:
    product_id = _product_id(client, "Classic Oxford Shirt")
    response = client.post(
        "/api/fit/analyse",
        json={"profile": reference_profile(), "product_id": product_id},
    )

    rejected = response.json()["recommendation"]["rejected"]
    assert {r["size_label"] for r in rejected} == {"S", "M", "XL"}
    assert all(r["reason"] for r in rejected)


def test_confidence_is_reported_alongside_the_result(client: TestClient) -> None:
    product_id = _product_id(client, "Classic Oxford Shirt")
    response = client.post(
        "/api/fit/analyse",
        json={"profile": reference_profile(), "product_id": product_id},
    )

    confidence = response.json()["results"][0]["confidence"]
    assert 0.0 <= confidence["overall"] <= 1.0
    assert 0.0 <= confidence["coverage"] <= 1.0
    assert confidence["garment_data_confidence"] == 0.0  # synthetic demo data


def test_cross_brand_translation_across_the_catalogue(client: TestClient) -> None:
    response = client.post(
        "/api/fit/cross-brand", json={"profile": reference_profile()}
    )
    assert response.status_code == 200

    payload = response.json()
    by_brand = {
        (e["brand"], e["product"]): e["size_label"] for e in payload["equivalents"]
    }

    # The three woven brands are cut a size apart from each other, so the same
    # body must not take the same label in all of them.
    assert by_brand[("Meridian", "Classic Oxford Shirt")] == "L"
    assert by_brand[("Northfield", "Tailored Poplin Shirt")] == "XL"
    assert by_brand[("Kestrel", "Relaxed Overshirt")] == "M"
    assert "measurements" in payload["explanation"]


def test_cross_brand_can_be_limited_to_chosen_products(client: TestClient) -> None:
    ids = [
        _product_id(client, "Classic Oxford Shirt"),
        _product_id(client, "Relaxed Overshirt"),
    ]
    response = client.post(
        "/api/fit/cross-brand",
        json={"profile": reference_profile(), "product_ids": ids},
    )
    assert response.status_code == 200
    assert len(response.json()["equivalents"]) == 2


def test_a_larger_body_shifts_the_recommendation_up(client: TestClient) -> None:
    """The endpoint must respond to the body, not just echo the catalogue."""
    product_id = _product_id(client, "Classic Oxford Shirt")

    larger = reference_profile()
    for measurement in larger["measurements"]:
        if measurement["site"] in {"chest_girth", "waist_girth", "hip_girth"}:
            measurement["value_cm"] += 10.0
        if measurement["site"] == "shoulder_width":
            measurement["value_cm"] += 2.0

    response = client.post(
        "/api/fit/analyse", json={"profile": larger, "product_id": product_id}
    )
    assert response.json()["recommendation"]["recommended_size"] == "XL"


# ---------------------------------------------------------------------------
# Validation and error handling
# ---------------------------------------------------------------------------


def test_unknown_product_returns_404(client: TestClient) -> None:
    response = client.post(
        "/api/fit/analyse", json={"profile": reference_profile(), "product_id": 999999}
    )
    assert response.status_code == 404


def test_negative_measurement_is_rejected(client: TestClient) -> None:
    profile = reference_profile()
    profile["measurements"][1]["value_cm"] = -5.0

    response = client.post(
        "/api/fit/analyse", json={"profile": profile, "product_id": 1}
    )
    assert response.status_code == 422


def test_duplicate_measurement_sites_are_rejected(client: TestClient) -> None:
    """Two values for one site would make the result depend on payload order."""
    profile = reference_profile()
    profile["measurements"].append(
        {
            "site": "chest_girth",
            "value_cm": 120.0,
            "source": "estimated",
            "confidence": 0.9,
            "method": "duplicate",
        }
    )

    response = client.post(
        "/api/fit/analyse", json={"profile": profile, "product_id": 1}
    )
    assert response.status_code == 422
    assert "duplicate" in response.text.lower()


def test_empty_measurement_list_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/api/fit/analyse",
        json={"profile": reference_profile(measurements=[]), "product_id": 1},
    )
    assert response.status_code == 422


def test_profile_without_comparable_measurements_returns_422(client: TestClient) -> None:
    """A well-formed request that cannot be answered is 422, not 500."""
    product_id = _product_id(client, "Classic Oxford Shirt")
    response = client.post(
        "/api/fit/analyse",
        json={
            "profile": reference_profile(
                measurements=[
                    {
                        "site": "height",
                        "value_cm": 175.0,
                        "source": "tape_measured",
                        "confidence": 1.0,
                        "method": "tape",
                    }
                ]
            ),
            "product_id": product_id,
        },
    )
    assert response.status_code == 422
