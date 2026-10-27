"""A garment the user typed in, scored and then forgotten.

The feature is comparing something you are holding against something in the
catalogue. The property worth defending is that typing one in cannot change
anything: not the catalogue other people see, not any row on the server, and
not the confidence the result claims for itself.
"""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.api.test_fit_api import female_reference_profile, reference_profile

# Flat measurements for a woven shirt that fits the male reference body.
SHIRT_SIZES: list[dict[str, Any]] = [
    {
        "size_label": label,
        "measurements": [
            {"dimension": "chest_width", "value_cm": chest},
            {"dimension": "waist_width", "value_cm": chest - 3.0},
            {"dimension": "hem_width", "value_cm": chest - 1.0},
            {"dimension": "shoulder_width", "value_cm": shoulder},
            {"dimension": "sleeve_length", "value_cm": sleeve},
            {"dimension": "body_length", "value_cm": 73.0},
        ],
    }
    for label, chest, shoulder, sleeve in (
        ("S", 52.0, 43.0, 60.0),
        ("M", 55.0, 44.5, 61.0),
        ("L", 58.0, 46.5, 63.0),
        ("XL", 63.0, 50.0, 65.0),
    )
]


def inline_garment(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "name": "The one in my wardrobe",
        "brand": "Unlabelled",
        "garment_type": "casual_shirt",
        "sleeve_style": "long",
        "fabric": "no_stretch",
        "sizes": SHIRT_SIZES,
    }
    payload.update(overrides)
    return payload


def _analyse(client: TestClient, **overrides: Any):
    return client.post(
        "/api/fit/analyse-inline",
        json={
            "profile": overrides.pop("profile", reference_profile()),
            "garment": inline_garment(**overrides),
        },
    )


# ---------------------------------------------------------------------------
# It works
# ---------------------------------------------------------------------------


def test_a_typed_garment_is_scored_by_the_same_engine(client: TestClient) -> None:
    response = _analyse(client)
    assert response.status_code == 200, response.text

    recommendation = response.json()["recommendation"]
    assert recommendation["recommended_size"] in {"M", "L"}

    best = recommendation["best_result"]
    assert best["dimensions"], "nothing was compared"
    # The full trace, exactly as a catalogue garment produces.
    for dimension in best["dimensions"]:
        assert dimension["rationale"]
        assert "ideal_min_cm" in dimension


def test_the_fabric_answer_changes_the_result(client: TestClient) -> None:
    """A knit is cut closer, so the same measurements read differently."""
    rigid = _analyse(client, fabric="no_stretch").json()
    stretchy = _analyse(client, fabric="very_stretchy").json()

    def chest_allowance(payload: Any) -> float:
        best = payload["recommendation"]["best_result"]
        chest = next(d for d in best["dimensions"] if d["dimension"] == "chest_width")
        return float(chest["stretch_capability_cm"])

    assert chest_allowance(stretchy) > chest_allowance(rigid)


def test_a_garment_cut_for_another_body_is_refused(client: TestClient) -> None:
    response = client.post(
        "/api/fit/analyse-inline",
        json={
            "profile": reference_profile(),
            "garment": inline_garment(garment_type="shirt_top"),
        },
    )
    assert response.status_code == 422
    assert "not cut for a male body" in response.json()["detail"]


def test_a_woman_can_type_in_her_own_garment(client: TestClient) -> None:
    response = client.post(
        "/api/fit/analyse-inline",
        json={
            "profile": female_reference_profile(),
            "garment": inline_garment(garment_type="shirt_top"),
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["recommendation"]["all_results"]


# ---------------------------------------------------------------------------
# It says what it is
# ---------------------------------------------------------------------------


def test_every_typed_measurement_is_marked_user_entered(client: TestClient) -> None:
    """Not a presentational detail: it is what lowers the confidence."""
    best = _analyse(client).json()["recommendation"]["best_result"]

    provenances = {d["garment_provenance"] for d in best["dimensions"]}
    assert provenances == {"user_entered"}


def test_a_typed_garment_reports_lower_garment_confidence_than_a_measured_one(
    client: TestClient,
) -> None:
    """The honesty property, asserted as a number rather than a label.

    `USER_ENTERED` carries a weight of 0.4 against `PHYSICALLY_MEASURED`'s
    1.0, so this cannot be forgotten at a call site - it falls out of the
    provenance the schema stamps on every measurement.
    """
    typed = _analyse(client).json()["recommendation"]["best_result"]
    assert typed["confidence"]["garment_data_confidence"] == pytest.approx(0.4)


# ---------------------------------------------------------------------------
# And it writes nothing
# ---------------------------------------------------------------------------


def test_typing_a_garment_does_not_add_it_to_the_catalogue(client: TestClient) -> None:
    """The property the whole schema exists for.

    Checked by counting the catalogue either side rather than by inspecting
    the route, so it keeps holding if the route is rewritten.
    """
    before = client.get("/api/catalogue/products").json()

    for _ in range(3):
        assert _analyse(client).status_code == 200

    after = client.get("/api/catalogue/products").json()
    assert len(after) == len(before)
    assert [p["id"] for p in after] == [p["id"] for p in before]
    assert "The one in my wardrobe" not in {p["name"] for p in after}


def test_the_same_typed_garment_scores_the_same_every_time(client: TestClient) -> None:
    """Nothing accumulated between calls, so nothing drifts between them."""
    first = _analyse(client).json()["recommendation"]
    second = _analyse(client).json()["recommendation"]
    assert first == second


# ---------------------------------------------------------------------------
# Input it must refuse
# ---------------------------------------------------------------------------


def test_duplicate_sizes_are_refused(client: TestClient) -> None:
    duplicate = SHIRT_SIZES[:1] + SHIRT_SIZES[:1]
    assert _analyse(client, sizes=duplicate).status_code == 422


def test_duplicate_dimensions_within_a_size_are_refused(client: TestClient) -> None:
    """Which of the two is the chest is not a question with a good answer."""
    confused = [
        {
            "size_label": "M",
            "measurements": [
                {"dimension": "chest_width", "value_cm": 55.0},
                {"dimension": "chest_width", "value_cm": 58.0},
            ],
        }
    ]
    assert _analyse(client, sizes=confused).status_code == 422


def test_a_garment_with_no_comparable_dimension_is_refused_with_a_reason(
    client: TestClient,
) -> None:
    lonely = [
        {
            "size_label": "M",
            "measurements": [{"dimension": "armhole_depth", "value_cm": 24.0}],
        }
    ]
    response = _analyse(client, sizes=lonely)
    assert response.status_code == 422
    assert "could be compared" in response.json()["detail"]


def test_an_impossible_measurement_is_refused(client: TestClient) -> None:
    silly = [
        {
            "size_label": "M",
            "measurements": [{"dimension": "chest_width", "value_cm": -5.0}],
        }
    ]
    assert _analyse(client, sizes=silly).status_code == 422


# ---------------------------------------------------------------------------
# The fabric options
# ---------------------------------------------------------------------------


def test_the_fabric_choices_publish_what_they_assume(client: TestClient) -> None:
    """So the interface can show the user what their answer committed them to."""
    response = client.get("/api/fit/fabric-choices")
    assert response.status_code == 200

    choices = response.json()
    assert len(choices) == 4
    for choice in choices:
        assert choice["label"] and choice["hint"]
        assert 0.0 <= choice["stretch_pct"] <= 1.0

    by_value = {c["value"]: c for c in choices}
    assert by_value["no_stretch"]["stretch_pct"] < by_value["stretchy"]["stretch_pct"]
    assert by_value["stretchy"]["stretch_pct"] < by_value["very_stretchy"]["stretch_pct"]
    assert by_value["no_stretch"]["is_knit"] is False
    assert by_value["very_stretchy"]["is_knit"] is True


# ---------------------------------------------------------------------------
# The 3D body, for a garment nobody published
# ---------------------------------------------------------------------------


def test_a_typed_garment_gets_the_same_3d_body_as_a_catalogue_one(
    client: TestClient,
) -> None:
    """Otherwise typing one in would be a second-class path.

    The point of entering a garment by hand is to get the same answer about
    it, and the answer includes the picture. A verdict without the shell and
    the heatmap would leave the user reading numbers with no way to see where
    the garment actually sits.
    """
    response = client.post(
        "/api/bodymodel/surface",
        json={
            "profile": reference_profile(),
            "garment": inline_garment(),
            "size_label": "M",
        },
    )
    assert response.status_code == 200, response.text

    body = response.json()
    assert body["garment"] is not None, "no garment shell was built"
    assert body["heatmap"] is not None, "no fit heatmap was computed"
    assert body["clearance"] is not None

    scored = [ring for ring in body["heatmap"]["rings"] if ring["site"]]
    assert len(scored) >= 3


def test_supplying_both_a_product_and_a_garment_is_refused(client: TestClient) -> None:
    """There is no sensible way to choose between them, so it does not try."""
    response = client.post(
        "/api/bodymodel/surface",
        json={
            "profile": reference_profile(),
            "product_id": 1,
            "garment": inline_garment(),
            "size_label": "M",
        },
    )
    assert response.status_code == 422
    assert "not both" in response.json()["detail"]


def test_the_surface_route_refuses_a_garment_cut_for_another_body(
    client: TestClient,
) -> None:
    """The same refusal the fit route makes, for the same reason.

    If the two disagreed, the 3D view would happily draw a garment the fit
    panel had just declined to assess.
    """
    response = client.post(
        "/api/bodymodel/surface",
        json={
            "profile": reference_profile(),
            "garment": inline_garment(garment_type="shirt_top"),
            "size_label": "M",
        },
    )
    assert response.status_code == 422
    assert "not cut for a male body" in response.json()["detail"]


def test_a_typed_garment_writes_nothing_even_through_the_surface_route(
    client: TestClient,
) -> None:
    """The route has no session; this checks the consequence rather than the code."""
    before = client.get("/api/catalogue/products").json()

    for _ in range(3):
        client.post(
            "/api/bodymodel/surface",
            json={
                "profile": reference_profile(),
                "garment": inline_garment(),
                "size_label": "M",
            },
        )

    after = client.get("/api/catalogue/products").json()
    assert [p["id"] for p in after] == [p["id"] for p in before]
