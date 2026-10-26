"""Time the endpoints that do real work.

    py -3.11 backend/scripts/benchmark.py [--runs 25]

Why this exists: three finished documents quoted performance figures that no
committed script could reproduce. They were measured ad hoc during development
and the method was not recorded, so when they were re-measured later they did
not come out the same and there was no way to tell whether the code had got
slower or the measurement had changed. A number nobody can reproduce is not
evidence.

The method, stated so it can be repeated:

* in-process through ``TestClient``, so the figures are the server's own work
  and not the network between it and a client;
* every response asserted ``200`` **before** anything is timed, because a
  422 is extremely fast and would otherwise look like a performance win;
* one warm-up call per endpoint, discarded, so first-call import and cache
  population do not land in the sample;
* median and 95th percentile reported, not the mean - one scheduling hiccup
  moves a mean and tells you nothing.

These are latencies on whatever machine runs the script. They say nothing
about accuracy, and nothing here has been validated against real people.
"""

from __future__ import annotations

import argparse
import logging
import platform
import statistics
import sys
import time
from collections.abc import Callable
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "backend"))

logging.disable(logging.INFO)

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

MALE_PROFILE = {
    "label": "Benchmark body",
    "height_cm": 175.0,
    "body_type": "male",
    "fit_intent": "regular",
    "measurements": [
        {"site": "chest_girth", "value_cm": 100.0, "confidence": 0.8},
        {"site": "waist_girth", "value_cm": 88.0, "confidence": 0.8},
        {"site": "hip_girth", "value_cm": 98.0, "confidence": 0.8},
        {"site": "shoulder_width", "value_cm": 46.0, "confidence": 0.8},
        {"site": "neck_girth", "value_cm": 39.0, "confidence": 0.8},
        {"site": "sleeve_length", "value_cm": 62.0, "confidence": 0.8},
        {"site": "outseam_to_hip", "value_cm": 55.0, "confidence": 0.8},
        {"site": "upper_arm_girth", "value_cm": 32.0, "confidence": 0.8},
    ],
}


def _percentile(sorted_values: list[float], fraction: float) -> float:
    if not sorted_values:
        return float("nan")
    index = min(len(sorted_values) - 1, max(0, round(fraction * (len(sorted_values) - 1))))
    return sorted_values[index]


def measure(label: str, call: Callable[[], object], runs: int) -> tuple[str, float, float]:
    response = call()
    status = getattr(response, "status_code", None)
    if status != 200:
        body = getattr(response, "text", "")[:200]
        raise SystemExit(f"{label}: expected HTTP 200 before timing, got {status}\n  {body}")

    samples: list[float] = []
    for _ in range(runs):
        started = time.perf_counter()
        call()
        samples.append((time.perf_counter() - started) * 1000.0)

    samples.sort()
    return label, statistics.median(samples), _percentile(samples, 0.95)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=25, help="timed calls per endpoint")
    args = parser.parse_args()

    client = TestClient(app)

    products = client.get("/api/catalogue/products", params={"body_type": "male"}).json()
    if not products:
        raise SystemExit("the catalogue is empty - run backend/scripts/seed_db.py first")
    product = next(
        (p for p in products if {"S", "M", "L"} <= set(p["size_labels"])), products[0]
    )
    product_id = product["id"]

    cases: list[tuple[str, Callable[[], object]]] = [
        (
            f"fit/analyse ({len(product['size_labels'])} sizes)",
            lambda: client.post(
                "/api/fit/analyse", json={"profile": MALE_PROFILE, "product_id": product_id}
            ),
        ),
        (
            "bodymodel/surface (body + garment + heatmap)",
            lambda: client.post(
                "/api/bodymodel/surface",
                json={
                    "profile": MALE_PROFILE,
                    "product_id": product_id,
                    "size_label": "M",
                },
            ),
        ),
        (
            "bodymodel/surface (body only)",
            lambda: client.post("/api/bodymodel/surface", json={"profile": MALE_PROFILE}),
        ),
        (
            "fit/cross-brand (whole wardrobe)",
            lambda: client.post("/api/fit/cross-brand", json={"profile": MALE_PROFILE}),
        ),
        (
            "bodymodel/sections",
            lambda: client.post("/api/bodymodel/sections", json={"profile": MALE_PROFILE}),
        ),
    ]

    print(f"Project Vitruvian - endpoint latency, {args.runs} runs after a warm-up")
    print(f"  {platform.python_version()} on {platform.platform()}")
    print(f"  {platform.processor() or 'unknown processor'}")
    print(f"  catalogue: {len(products)} men's products; timed against "
          f"{product['brand']} {product['name']}")
    print()
    print(f"  {'endpoint':<46} {'median':>9} {'p95':>9}")
    print(f"  {'-' * 46} {'-' * 9} {'-' * 9}")
    for label, call in cases:
        name, median, p95 = measure(label, call, args.runs)
        print(f"  {name:<46} {median:>7.1f}ms {p95:>7.1f}ms")
    print()
    print("  Latency only. No accuracy figure is implied or available.")


if __name__ == "__main__":
    main()
