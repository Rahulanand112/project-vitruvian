"""Loading catalogue seed data.

Seed data lives in ``app/data/catalogue.json`` rather than in Python so that
adding a garment does not require touching code, and so the provenance notice
sits alongside the values it describes.

Seeding is idempotent: running it twice leaves one copy of everything. That
matters because it is run during development far more often than once.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.domain.enums import (
    BodyType,
    GarmentClass,
    GarmentDimension,
    GarmentProvenance,
    GarmentType,
    SleeveStyle,
)
from app.models.catalogue import (
    BrandRow,
    FabricRow,
    GarmentMeasurementRow,
    ProductRow,
    ProductSizeRow,
)

logger = get_logger(__name__)

# Inside the package, not at the repository root, so that the file travels
# with the code. A deployment that bundles only ``backend/`` still has a
# catalogue to seed from.
DEFAULT_SEED_PATH = Path(__file__).resolve().parents[1] / "data" / "catalogue.json"


class SeedDataError(ValueError):
    """The seed file is missing or structurally invalid."""


def load_seed_document(path: Path | None = None) -> dict[str, Any]:
    seed_path = path or DEFAULT_SEED_PATH
    if not seed_path.is_file():
        raise SeedDataError(f"Seed file not found: {seed_path}")

    try:
        document: dict[str, Any] = json.loads(seed_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SeedDataError(f"Seed file is not valid JSON: {exc}") from exc

    for required in ("fabrics", "brands"):
        if required not in document:
            raise SeedDataError(f"Seed file is missing the '{required}' section")

    return document


def _seed_provenance(document: dict[str, Any]) -> GarmentProvenance:
    """Read the provenance the seed file declares for its own contents.

    Defaulting is deliberately absent. A seed file that does not say where its
    numbers came from is a bug, not something to paper over with an optimistic
    default.
    """
    notice = document.get("_notice", {})
    raw = notice.get("provenance")
    if raw is None:
        raise SeedDataError("Seed file must declare _notice.provenance")

    # Seed files are hand-edited, so accept either the enum's value
    # ("synthetic_demo") or its member name ("SYNTHETIC_DEMO").
    try:
        return GarmentProvenance(str(raw).lower())
    except ValueError:
        pass
    try:
        return GarmentProvenance[str(raw).upper()]
    except KeyError as exc:
        valid = ", ".join(p.value for p in GarmentProvenance)
        raise SeedDataError(
            f"Unknown provenance in seed file: {raw!r}. Expected one of: {valid}"
        ) from exc


def seed_catalogue(session: Session, path: Path | None = None) -> dict[str, int]:
    """Insert seed data, skipping anything already present.

    Returns a count of rows created, by entity.
    """
    document = load_seed_document(path)
    provenance = _seed_provenance(document)
    verified_at = _parse_date(document.get("_notice", {}).get("verified_at"))

    created = {"fabrics": 0, "brands": 0, "products": 0, "sizes": 0, "measurements": 0}

    fabrics: dict[str, FabricRow] = {}
    for entry in document["fabrics"]:
        name = entry["name"]
        row = session.scalars(select(FabricRow).where(FabricRow.name == name)).one_or_none()
        if row is None:
            row = FabricRow(
                name=name,
                composition=entry.get("composition", ""),
                stretch_pct=float(entry.get("stretch_pct", 0.0)),
                usable_stretch_fraction=float(entry.get("usable_stretch_fraction", 0.5)),
                warp_stretch_ratio=float(entry.get("warp_stretch_ratio", 0.35)),
                recovery=float(entry.get("recovery", 0.85)),
                stiffness=float(entry.get("stiffness", 0.5)),
                gsm=entry.get("gsm"),
                is_knit=bool(entry.get("is_knit", False)),
                source_note=entry.get("source_note", ""),
            )
            session.add(row)
            session.flush()
            created["fabrics"] += 1
        fabrics[name] = row

    for brand_entry in document["brands"]:
        brand_name = brand_entry["name"]
        brand = session.scalars(
            select(BrandRow).where(BrandRow.name == brand_name)
        ).one_or_none()
        if brand is None:
            brand = BrandRow(
                name=brand_name,
                size_system=brand_entry.get("size_system", "alpha"),
                notes=brand_entry.get("notes", ""),
            )
            session.add(brand)
            session.flush()
            created["brands"] += 1

        for product_entry in brand_entry.get("products", []):
            product_name = product_entry["name"]
            product_body_type = BodyType(product_entry.get("body_type", "male"))
            existing = session.scalars(
                select(ProductRow).where(
                    ProductRow.brand_id == brand.id,
                    ProductRow.body_type == product_body_type,
                    ProductRow.name == product_name,
                )
            ).one_or_none()
            if existing is not None:
                continue

            fabric_name = product_entry["fabric"]
            if fabric_name not in fabrics:
                raise SeedDataError(
                    f"Product '{product_name}' references unknown fabric '{fabric_name}'"
                )

            product = ProductRow(
                brand_id=brand.id,
                fabric_id=fabrics[fabric_name].id,
                name=product_name,
                body_type=product_body_type,
                garment_type=GarmentType(product_entry.get("garment_type", "casual_shirt")),
                garment_class=GarmentClass(product_entry["garment_class"]),
                sleeve_style=SleeveStyle(product_entry.get("sleeve_style", "long")),
                description=product_entry.get("description", ""),
            )
            session.add(product)
            session.flush()
            created["products"] += 1

            for size_entry in product_entry.get("sizes", []):
                size = ProductSizeRow(
                    product_id=product.id,
                    size_label=size_entry["label"],
                    sort_order=int(size_entry.get("sort_order", 0)),
                    barcode=size_entry.get("barcode"),
                )
                session.add(size)
                session.flush()
                created["sizes"] += 1

                for dimension_name, value in size_entry.get("measurements", {}).items():
                    try:
                        dimension = GarmentDimension(dimension_name)
                    except ValueError as exc:
                        raise SeedDataError(
                            f"Unknown garment dimension '{dimension_name}' in "
                            f"{brand_name} {product_name} {size_entry['label']}"
                        ) from exc

                    session.add(
                        GarmentMeasurementRow(
                            size_id=size.id,
                            dimension=dimension,
                            value_cm=float(value),
                            provenance=provenance,
                            source_url=document.get("_notice", {}).get("source_url"),
                            verified_at=verified_at,
                            note=None,
                        )
                    )
                    created["measurements"] += 1

    logger.info(
        "Seeded catalogue: %d fabrics, %d brands, %d products, %d sizes, %d measurements",
        created["fabrics"],
        created["brands"],
        created["products"],
        created["sizes"],
        created["measurements"],
    )
    return created


def _parse_date(raw: object) -> date | None:
    if not isinstance(raw, str):
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError:
        return None
