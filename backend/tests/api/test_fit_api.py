"""Fit analysis endpoints, end to end through HTTP."""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient

from tests.domain.fixtures import FEMALE_REFERENCE_BODY_CM, REFERENCE_BODY_CM


def reference_profile(**overrides: Any) -> dict[str, Any]:
    """The male reference body as an API payload."""
    payload: dict[str, Any] = {
        "label": "Reference body",
        "height_cm": 175.0,
        "body_type": "male",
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


def female_reference_profile(**overrides: Any) -> dict[str, Any]:
    """The female reference body as an API payload."""
    payload: dict[str, Any] = {
        "label": "Female reference body",
        "height_cm": 165.0,
        "body_type": "female",
        "fit_intent": "regular",
        "measurements": [
            {
                "site": site.value,
                "value_cm": value,
                "source": "estimated",
                "confidence": 0.8,
                "method": "test payload",
            }
            for site, value in FEMALE_REFERENCE_BODY_CM.items()
        ],
    }
    payload.update(overrides)
    return payload


# Product names now repeat across brands and across body types - three brands
# each carry a "Regular Fit Round-Neck T-Shirt" - so a lookup has to say which.
REFERENCE_BRAND = "Mehra & Co."
REFERENCE_SHIRT = "Regular Fit Formal Shirt"


def _product_id(
    client: TestClient,
    name: str,
    *,
    brand: str = REFERENCE_BRAND,
    body_type: str = "male",
) -> int:
    products = client.get("/api/catalogue/products").json()
    return int(
        next(
            p["id"]
            for p in products
            if p["name"] == name and p["brand"] == brand and p["body_type"] == body_type
        )
    )


def test_analyse_returns_a_recommendation_with_a_full_trace(client: TestClient) -> None:
    product_id = _product_id(client, REFERENCE_SHIRT)

    response = client.post(
        "/api/fit/analyse",
        json={"profile": reference_profile(), "product_id": product_id},
    )
    assert response.status_code == 200

    payload = response.json()
    assert payload["recommendation"]["recommended_size"] == "M"
    assert payload["recommendation"]["headline"]

    # Every size analysed, each carrying its own computation.
    assert {r["size_label"] for r in payload["results"]} == {"S", "M", "L", "XL", "XXL"}

    medium = next(r for r in payload["results"] if r["size_label"] == "M")
    chest = next(d for d in medium["dimensions"] if d["dimension"] == "chest_width")
    assert chest["body_value_cm"] == 100.0
    # Drafted for a 96 cm chest with 18 cm of regular-fit ease, published as a
    # flat 57.0 cm pit-to-pit and doubled back by the engine.
    assert chest["garment_equivalent_cm"] == 114.0
    assert chest["raw_ease_cm"] == 14.0
    assert chest["rationale"]
    assert chest["material_note"]


def test_rejected_sizes_come_back_with_reasons(client: TestClient) -> None:
    product_id = _product_id(client, REFERENCE_SHIRT)
    response = client.post(
        "/api/fit/analyse",
        json={"profile": reference_profile(), "product_id": product_id},
    )

    payload = response.json()
    recommended = payload["recommendation"]["recommended_size"]
    rejected = payload["recommendation"]["rejected"]

    # Every size except the recommended one is accounted for, with a reason.
    assert {r["size_label"] for r in rejected} == {
        r["size_label"] for r in payload["results"]
    } - {recommended}
    assert all(r["reason"] for r in rejected)


def test_confidence_is_reported_alongside_the_result(client: TestClient) -> None:
    product_id = _product_id(client, REFERENCE_SHIRT)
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

    # The three brands are drafted about one size apart, so the same body must
    # not take the same letter in all of them. Indigo Lane runs narrow, so it
    # takes a larger letter than the reference brand for the same garment.
    tee = "Regular Fit Round-Neck T-Shirt"
    assert by_brand[("Mehra & Co.", tee)] == "M"
    assert by_brand[("Indigo Lane", tee)] == "L"
    assert "measurements" in payload["explanation"]

    # Only this shopper's own wardrobe is translated.
    assert all(e["brand"] in {"Mehra & Co.", "Indigo Lane", "Tashan Clothing"}
               for e in payload["equivalents"])


def test_cross_brand_can_be_limited_to_chosen_products(client: TestClient) -> None:
    ids = [
        _product_id(client, REFERENCE_SHIRT),
        _product_id(client, "Oversized T-Shirt"),
    ]
    response = client.post(
        "/api/fit/cross-brand",
        json={"profile": reference_profile(), "product_ids": ids},
    )
    assert response.status_code == 200
    assert len(response.json()["equivalents"]) == 2


def test_a_larger_body_shifts_the_recommendation_up(client: TestClient) -> None:
    """The endpoint must respond to the body, not just echo the catalogue."""
    product_id = _product_id(client, REFERENCE_SHIRT)

    larger = reference_profile()
    for measurement in larger["measurements"]:
        if measurement["site"] in {"chest_girth", "waist_girth", "hip_girth"}:
            measurement["value_cm"] += 10.0
        if measurement["site"] == "shoulder_width":
            measurement["value_cm"] += 2.0

    smaller_body = client.post(
        "/api/fit/analyse", json={"profile": reference_profile(), "product_id": product_id}
    ).json()["recommendation"]["recommended_size"]
    response = client.post(
        "/api/fit/analyse", json={"profile": larger, "product_id": product_id}
    )
    larger_body = response.json()["recommendation"]["recommended_size"]

    ladder = ["S", "M", "L", "XL", "XXL"]
    assert ladder.index(larger_body) > ladder.index(smaller_body)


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
    product_id = _product_id(client, REFERENCE_SHIRT)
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


# ---------------------------------------------------------------------------
# Body types through the API
# ---------------------------------------------------------------------------


def test_a_female_profile_is_analysed_against_a_womens_garment(
    client: TestClient,
) -> None:
    product_id = _product_id(
        client, "Regular Fit Everyday Shirt", body_type="female"
    )
    response = client.post(
        "/api/fit/analyse",
        json={"profile": female_reference_profile(), "product_id": product_id},
    )
    assert response.status_code == 200, response.text

    payload = response.json()
    assert payload["recommendation"]["recommended_size"]
    assert payload["results"]
    assert all(r["dimensions"] for r in payload["results"])


def test_a_garment_cut_for_another_body_is_refused_not_scored(
    client: TestClient,
) -> None:
    """The arithmetic would run; the answer would be meaningless."""
    mens_shirt = _product_id(client, REFERENCE_SHIRT)
    response = client.post(
        "/api/fit/analyse",
        json={"profile": female_reference_profile(), "product_id": mens_shirt},
    )
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert "cut for a male body" in detail
    assert "female" in detail


def test_the_reverse_mismatch_is_refused_too(client: TestClient) -> None:
    womens_top = _product_id(
        client, "Regular Fit Everyday Shirt", body_type="female"
    )
    response = client.post(
        "/api/fit/analyse",
        json={"profile": reference_profile(), "product_id": womens_top},
    )
    assert response.status_code == 422


def test_cross_brand_only_translates_the_shoppers_own_wardrobe(
    client: TestClient,
) -> None:
    """A women's size letter is not an answer to a man's question."""
    for profile, expected in (
        (reference_profile(), "male"),
        (female_reference_profile(), "female"),
    ):
        response = client.post("/api/fit/cross-brand", json={"profile": profile})
        assert response.status_code == 200, response.text

        equivalents = response.json()["equivalents"]
        assert equivalents

        listed = client.get(
            "/api/catalogue/products", params={"body_type": expected}
        ).json()
        allowed = {(p["brand"], p["name"]) for p in listed}
        assert all((e["brand"], e["product"]) in allowed for e in equivalents)
