"""The documentation has to describe the system that exists.

This is here because it already went wrong once. The demonstration script
named four brands and a dozen barcodes that were correct when it was written
and silently stopped being correct when the catalogue was rebuilt - so the
script walked a presenter through products that no longer existed, and
nothing anywhere failed.

Prose cannot be type-checked, but the *facts* in it can be. These tests pull
the concrete claims out of the markdown and check them against the running
system, so a document that goes stale breaks the build instead of embarrassing
somebody in a demonstration.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[3]
DOCS = REPO_ROOT / "docs"

BARCODE = re.compile(r"\b89\d{11}\b")


def _markdown_files() -> list[Path]:
    files = [
        *sorted(DOCS.glob("*.md")),
        REPO_ROOT / "README.md",
        REPO_ROOT / "HANDOFF.md",
        REPO_ROOT / "PROJECT_STATUS.md",
    ]
    return [path for path in files if path.exists()]


def _quoted_barcodes() -> list[tuple[Path, str]]:
    found: list[tuple[Path, str]] = []
    for path in _markdown_files():
        text = path.read_text(encoding="utf-8")
        for code in BARCODE.findall(text):
            found.append((path, code))
    return found


def test_the_documentation_quotes_some_barcodes() -> None:
    """Otherwise the test below would pass by having nothing to check."""
    assert len(_quoted_barcodes()) >= 4


def test_every_barcode_in_the_documentation_resolves(client: TestClient) -> None:
    """A code that no longer exists is a demonstration that fails live."""
    broken: list[str] = []
    for path, code in _quoted_barcodes():
        if client.get(f"/api/catalogue/barcode/{code}").status_code != 200:
            broken.append(f"{path.name}: {code}")

    assert broken == [], "barcodes in the documentation that no longer resolve"


def test_no_document_names_a_brand_the_catalogue_does_not_have(
    client: TestClient,
) -> None:
    """Catches the failure that actually happened.

    The brands were renamed wholesale in Release 2 and four documents went on
    naming the old ones. Checked against the brands the catalogue reports
    rather than a list kept here, so renaming them again cannot quietly make
    this test wrong too.
    """
    current = {brand["name"] for brand in client.get("/api/catalogue/brands").json()}
    assert current, "the catalogue has no brands - is it seeded?"

    # Brands this project has shipped at some point. A document naming one
    # that is no longer in the catalogue is describing a system that is gone.
    retired = {"Meridian", "Northfield", "Kestrel", "Aria"} - current

    offenders: list[str] = []
    for path in _markdown_files():
        text = path.read_text(encoding="utf-8")
        for brand in retired:
            # Word boundaries: "Aria" must not match "variation".
            if re.search(rf"\b{re.escape(brand)}\b", text):
                offenders.append(f"{path.name} names the retired brand {brand!r}")

    assert offenders == []


@pytest.mark.parametrize(
    "document",
    ["README.md", "PROJECT_STATUS.md", "HANDOFF.md"],
)
def test_no_document_claims_an_accuracy(document: str) -> None:
    """The one claim this project must never make by accident.

    Nothing here has been validated against a real body, so an accuracy figure
    in a document would be an invention - and documents are exactly where one
    would creep in, because prose is not reviewed as closely as code.
    """
    path = REPO_ROOT / document
    text = path.read_text(encoding="utf-8").lower()

    # "no accuracy figure is claimed" is the sentence we *want* to see, so
    # the check is for a figure attached to the word rather than the word.
    assert not re.search(r"\d+(\.\d+)?\s*%\s*accura", text), document
    assert not re.search(r"accurate to within", text), document
    assert not re.search(r"accuracy of \d", text), document
