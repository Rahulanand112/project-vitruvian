"""The 3D view and the fit panel must describe the same garment on the same body.

This is the regression test for the defect the Level 1 audit found. The two
endpoints used to build their own body models: `/bodymodel/surface` honoured
the cross-sections a capture measured, while `/fit/analyse` rebuilt the body
from the profile alone and fell back to population depth ratios. They then
disagreed about the same body - by 0.03 cm on an average subject, but by
0.45 cm on a deep-chested one, which is visible at the one decimal place the
interface prints.

The system's headline claim is that the picture and the numbers cannot
disagree, so this file asserts they are identical, not merely close.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

PROFILE = {
    "label": "Consistency",
    "height_cm": 175,
    "fit_intent": "regular",
    "measurements": [
        {"site": "chest_girth", "value_cm": 100, "confidence": 0.9},
        {"site": "waist_girth", "value_cm": 86, "confidence": 0.9},
        {"site": "hip_girth", "value_cm": 98, "confidence": 0.9},
        {"site": "shoulder_width", "value_cm": 45, "confidence": 0.9},
        {"site": "neck_girth", "value_cm": 39, "confidence": 0.8},
        {"site": "sleeve_length", "value_cm": 62, "confidence": 0.8},
        {"site": "outseam_to_hip", "value_cm": 55, "confidence": 0.8},
        {"site": "upper_arm_girth", "value_cm": 32, "confidence": 0.7},
    ],
}


FEMALE_PROFILE = {
    "label": "Consistency (female)",
    "height_cm": 165,
    "body_type": "female",
    "fit_intent": "regular",
    "measurements": [
        {"site": "chest_girth", "value_cm": 90, "confidence": 0.9},
        {"site": "waist_girth", "value_cm": 72, "confidence": 0.9},
        {"site": "hip_girth", "value_cm": 98, "confidence": 0.9},
        {"site": "shoulder_width", "value_cm": 39, "confidence": 0.9},
        {"site": "neck_girth", "value_cm": 33, "confidence": 0.8},
        {"site": "sleeve_length", "value_cm": 57, "confidence": 0.8},
        {"site": "outseam_to_hip", "value_cm": 52, "confidence": 0.8},
        {"site": "upper_arm_girth", "value_cm": 27, "confidence": 0.7},
    ],
}

PROFILES = {"male": PROFILE, "female": FEMALE_PROFILE}


def _product_for(client, body_type: str) -> int:
    """A garment cut for this body type.

    Both routes refuse a body-type mismatch, so a female profile has to be
    dressed in a women's garment for the comparison to mean anything.
    """
    products = client.get(
        "/api/catalogue/products", params={"body_type": body_type}
    ).json()
    assert products, f"catalogue has no {body_type} garments"
    sized = [p for p in products if {"S", "M", "L"} <= set(p["size_labels"])]
    return int((sized or products)[0]["id"])


def _section(site: str, label: str, height: float, width: float, depth: float, girth: float):
    return {
        "site": site,
        "label": label,
        "height_fraction": height,
        "width_cm": width,
        "depth_cm": depth,
        "girth_cm": girth,
        "source": "measured",
    }


# A barrel-chested subject: the same girths as the profile, but far deeper
# than wide. This is the shape that made the two routes disagree, because a
# body rebuilt from population proportions is nothing like it.
DEEP_SECTIONS = [
    _section("chest_girth", "Chest", 0.24, 28.5, 28.5, 100.0),
    _section("waist_girth", "Waist", 0.38, 25.0, 25.0, 86.0),
    _section("hip_girth", "Hip", 0.50, 28.0, 28.0, 98.0),
]


def _view_clearance(client: TestClient, sections, size="L", product_id=None, profile=None):
    profile = profile or PROFILE
    if product_id is None:
        product_id = _product_for(client, profile.get("body_type", "male"))
    response = client.post(
        "/api/bodymodel/surface",
        json={
            "profile": profile,
            "measured_sections": sections,
            "product_id": product_id,
            "size_label": size,
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["clearance"] is not None
    return {r["label"]: r["clearances_cm"] for r in body["clearance"]["rings"]}


def _panel_clearance(client: TestClient, sections, size="L", product_id=None, profile=None):
    profile = profile or PROFILE
    if product_id is None:
        product_id = _product_for(client, profile.get("body_type", "male"))
    response = client.post(
        "/api/fit/analyse",
        json={
            "profile": profile,
            "product_id": product_id,
            "measured_sections": sections,
        },
    )
    assert response.status_code == 200, response.text
    result = next(r for r in response.json()["results"] if r["size_label"] == size)
    assert result["clearance"] is not None
    return {r["label"]: r for r in result["clearance"]["regions"]}


@pytest.mark.parametrize("body_type", list(PROFILES), ids=list(PROFILES))
@pytest.mark.parametrize("sections", [[], DEEP_SECTIONS], ids=["derived-body", "measured-body"])
def test_the_two_routes_report_identical_clearance(
    client: TestClient, sections, body_type
) -> None:
    """Not "close": identical. They are the same objects, built once.

    Runs for both body types: a female body is built from different
    proportions, shapes and depth ratios, so it is a genuinely different route
    through the same pipeline and could diverge independently of the male one.
    """
    profile = PROFILES[body_type]
    view = _view_clearance(client, sections, profile=profile)
    panel = _panel_clearance(client, sections, profile=profile)

    assert panel, "the fit panel reported no clearance regions"

    for label, region in panel.items():
        assert label in view, f"the 3D view has no {label} ring"
        rays = view[label]
        assert region["minimum_cm"] == pytest.approx(min(rays), abs=1e-9)
        assert region["maximum_cm"] == pytest.approx(max(rays), abs=1e-9)
        assert region["mean_cm"] == pytest.approx(sum(rays) / len(rays), abs=1e-9)


def test_measured_sections_actually_change_the_answer(client: TestClient) -> None:
    """Guards against the two routes agreeing because both ignore the sections.

    If `measured_sections` were dropped on both sides, the test above would
    still pass while the system quietly rendered the wrong body. A deep-chested
    subject must produce a different clearance from a population-proportioned
    one.
    """
    derived = _panel_clearance(client, [])
    measured = _panel_clearance(client, DEEP_SECTIONS)

    differences = [
        abs(derived[label]["minimum_cm"] - measured[label]["minimum_cm"])
        for label in derived
        if label in measured
    ]
    assert differences
    assert max(differences) > 0.1


def test_every_size_stays_consistent_between_the_routes(client: TestClient) -> None:
    for size in ("S", "M", "L", "XL"):
        view = _view_clearance(client, DEEP_SECTIONS, size=size)
        panel = _panel_clearance(client, DEEP_SECTIONS, size=size)
        for label, region in panel.items():
            assert region["minimum_cm"] == pytest.approx(min(view[label]), abs=1e-9), (
                f"size {size} disagrees at {label}"
            )


def test_the_view_reports_the_deformation_the_panel_was_measured_against(
    client: TestClient,
) -> None:
    """A tight size deforms; the clearance both routes report is the deformed one."""
    product_id = _product_for(client, "male")
    response = client.post(
        "/api/bodymodel/surface",
        json={
            "profile": PROFILE,
            "measured_sections": [],
            "product_id": product_id,
            "size_label": "S",
        },
    )
    assert response.status_code == 200
    payload = response.json()

    assert payload["deformation"] is not None
    assert any(r["stretch_used_cm"] > 0 for r in payload["deformation"]["rings"])

    view = {r["label"]: r["clearances_cm"] for r in payload["clearance"]["rings"]}
    panel = _panel_clearance(client, [], size="S", product_id=product_id)
    for label, region in panel.items():
        assert region["minimum_cm"] == pytest.approx(min(view[label]), abs=1e-9)


def test_the_two_body_types_are_not_the_same_body(client: TestClient) -> None:
    """Guards against the female path being accepted and then ignored.

    Without this, the consistency test above would pass for "female" simply by
    building a male body twice.
    """
    male = _view_clearance(client, [], profile=PROFILE)
    female = _view_clearance(client, [], profile=FEMALE_PROFILE)

    shared = set(male) & set(female)
    assert shared, "the two bodies share no named rings to compare"
    differences = [
        abs(sum(male[label]) / len(male[label]) - sum(female[label]) / len(female[label]))
        for label in shared
    ]
    assert max(differences) > 0.1
