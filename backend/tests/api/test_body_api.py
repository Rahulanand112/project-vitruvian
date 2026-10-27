"""Measurement bounds, profile review and ideal garment targets, over HTTP.

The frontend has no copy of any of this. These tests are what makes that safe:
they pin the shape of the three responses the interface reads, and they pin the
boundary behaviour - that an impossible value never reaches the engine, and
that an unusual one always does.
"""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient

from tests.api.test_fit_api import female_reference_profile, reference_profile

# ---------------------------------------------------------------------------
# GET /body/measurement-ranges
# ---------------------------------------------------------------------------


def test_the_ranges_are_published_for_each_body_type(client: TestClient) -> None:
    for body_type, label in (("male", "Chest"), ("female", "Bust")):
        response = client.get(
            "/api/body/measurement-ranges", params={"body_type": body_type}
        )
        assert response.status_code == 200
        rows = response.json()
        chest = next(r for r in rows if r["site"] == "chest_girth")
        assert chest["label"] == label
        assert chest["min_cm"] < chest["typical_min_cm"]
        assert chest["typical_max_cm"] < chest["max_cm"]
        assert chest["step_cm"] > 0


def test_the_ranges_default_to_male_so_an_older_client_is_unchanged(
    client: TestClient,
) -> None:
    plain = client.get("/api/body/measurement-ranges").json()
    male = client.get("/api/body/measurement-ranges", params={"body_type": "male"}).json()
    assert plain == male


# ---------------------------------------------------------------------------
# The boundary: what reaches the engine
# ---------------------------------------------------------------------------


def test_an_impossible_measurement_is_refused_before_it_is_analysed(
    client: TestClient,
) -> None:
    """A 350 cm chest would otherwise produce a confident recommendation.

    The engine would run perfectly happily on it: double the flat widths,
    subtract, report an ease of about -240 cm and declare every size
    unsuitable. Nothing in that output would hint that the input was a typo,
    which is why it is stopped here instead.
    """
    profile = reference_profile()
    profile["measurements"] = [
        {"site": "chest_girth", "value_cm": 350.0, "source": "tape_measured"}
    ]

    response = client.post(
        "/api/fit/analyse", json={"profile": profile, "product_id": 1}
    )
    assert response.status_code == 422
    assert "350" in str(response.json()["detail"])


def test_an_impossible_height_is_refused(client: TestClient) -> None:
    response = client.post(
        "/api/body/validate", json=reference_profile(height_cm=12.0)
    )
    assert response.status_code == 422


def test_an_unusual_body_is_analysed_and_merely_flagged(client: TestClient) -> None:
    """Outside the model's proportions is not outside the service.

    This is the case a size chart already fails, so refusing it would be
    refusing the people the project is for.
    """
    profile = reference_profile()
    profile["measurements"] = [
        dict(m, value_cm=145.0) if m["site"] == "chest_girth" else m
        for m in profile["measurements"]
    ]

    review = client.post("/api/body/validate", json=profile)
    assert review.status_code == 200
    flagged = [w for w in review.json()["warnings"] if "chest_girth" in w["sites"]]
    assert flagged, "an atypical chest should be flagged"

    targets = client.post(
        "/api/fit/ideal-garment",
        json={"profile": profile, "garment_type": "formal_shirt"},
    )
    assert targets.status_code == 200
    chest = next(
        t
        for t in targets.json()["targets"]["targets"]
        if t["dimension"] == "chest_width"
    )
    assert chest["body_value_cm"] == 145.0


# ---------------------------------------------------------------------------
# POST /body/validate
# ---------------------------------------------------------------------------


def test_a_clean_profile_reviews_clean(client: TestClient) -> None:
    """An empty warning list is an answer, not a missing field."""
    response = client.post("/api/body/validate", json=reference_profile())
    assert response.status_code == 200
    body = response.json()
    assert body["warnings"] == []
    assert "chest_girth" in body["checked_sites"]
    assert body["body_type"] == "male"


def test_the_review_includes_the_height_even_though_it_is_not_a_measurement_row(
    client: TestClient,
) -> None:
    """Height arrives as its own field, and the length rules need it."""
    profile = reference_profile(height_cm=150.0)
    profile["measurements"] = [
        dict(m, value_cm=70.0) if m["site"] == "outseam_to_hip" else m
        for m in profile["measurements"]
    ]

    warnings = client.post("/api/body/validate", json=profile).json()["warnings"]
    assert any(set(w["sites"]) == {"outseam_to_hip", "height"} for w in warnings)


def test_the_review_stores_nothing(client: TestClient) -> None:
    """Two identical reviews, and nothing accumulates between them.

    There is no body data on the server by design, so the only way to check
    this from outside is that a review leaves no trace a second one can see.
    """
    first = client.post("/api/body/validate", json=female_reference_profile()).json()
    second = client.post("/api/body/validate", json=female_reference_profile()).json()
    assert first == second


# ---------------------------------------------------------------------------
# POST /fit/ideal-garment
# ---------------------------------------------------------------------------


def _targets(client: TestClient, profile: dict[str, Any], garment_type: str) -> Any:
    response = client.post(
        "/api/fit/ideal-garment",
        json={"profile": profile, "garment_type": garment_type},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_the_targets_are_the_flat_measurements_a_size_chart_publishes(
    client: TestClient,
) -> None:
    body = _targets(client, reference_profile(), "formal_shirt")
    assert body["garment_type_label"] == "Formal Shirt"
    assert body["targets"]["garment_class"] == "woven_shirt"

    chest = next(
        t for t in body["targets"]["targets"] if t["dimension"] == "chest_width"
    )
    # 100 cm chest + 14..22 cm of woven ease, halved for a flat measurement.
    assert chest["is_half_measure"] is True
    assert chest["flat_min_cm"] == 57.0
    assert chest["flat_max_cm"] == 61.0

    shoulder = next(
        t for t in body["targets"]["targets"] if t["dimension"] == "shoulder_width"
    )
    assert shoulder["is_half_measure"] is False
    assert shoulder["flat_min_cm"] == 46.0


def test_the_targets_agree_with_the_size_the_engine_recommends(
    client: TestClient,
) -> None:
    """The reason this is computed server-side, asserted over HTTP.

    The recommended size's own chest measurement must land inside the target
    range the panel prints. If the two could disagree, the interface would be
    showing a user a recommendation and, beside it, the figures proving it
    wrong.
    """
    profile = reference_profile()
    products = client.get(
        "/api/catalogue/products", params={"body_type": "male", "garment_type": "tshirt"}
    ).json()
    assert products
    product_id = products[0]["id"]

    analysis = client.post(
        "/api/fit/analyse", json={"profile": profile, "product_id": product_id}
    )
    assert analysis.status_code == 200
    best = analysis.json()["recommendation"]["best_result"]
    chest_scored = next(
        d for d in best["dimensions"] if d["dimension"] == "chest_width"
    )

    targets = _targets(client, profile, "tshirt")
    chest_target = next(
        t for t in targets["targets"]["targets"] if t["dimension"] == "chest_width"
    )

    assert chest_scored["classification"] == "good"
    assert (
        chest_target["flat_min_cm"]
        <= chest_scored["garment_value_cm"]
        <= chest_target["flat_max_cm"]
    )


def test_fit_intent_moves_the_targets(client: TestClient) -> None:
    def chest_min(intent: str) -> float:
        body = _targets(client, reference_profile(fit_intent=intent), "formal_shirt")
        chest = next(
            t for t in body["targets"]["targets"] if t["dimension"] == "chest_width"
        )
        return float(chest["flat_min_cm"])

    assert chest_min("slim") < chest_min("regular") < chest_min("relaxed")


def test_a_womans_targets_are_labelled_and_banded_for_her(client: TestClient) -> None:
    body = _targets(client, female_reference_profile(), "shirt_top")
    chest = next(
        t for t in body["targets"]["targets"] if t["dimension"] == "chest_width"
    )
    assert chest["body_label"] == "Bust"
    # The women's woven band is 10-18 cm against the men's 14-22 cm.
    assert chest["ease_min_cm"] == 10.0
    assert chest["ease_max_cm"] == 18.0


def test_a_garment_type_cut_for_another_body_is_refused(client: TestClient) -> None:
    response = client.post(
        "/api/fit/ideal-garment",
        json={"profile": reference_profile(), "garment_type": "shirt_top"},
    )
    assert response.status_code == 422
    assert "not cut for a male body" in response.json()["detail"]


def test_the_targets_never_claim_an_accuracy(client: TestClient) -> None:
    body = _targets(client, reference_profile(), "tshirt")
    note = body["targets"]["note"].lower()
    assert "%" not in note
    assert "accurac" not in note
    assert "stretch is not added" in note
