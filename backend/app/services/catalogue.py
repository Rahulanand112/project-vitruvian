"""Reading the catalogue, and translating it into domain objects.

The ORM rows and the domain objects are deliberately separate types. Rows know
about tables, foreign keys and nullability; domain objects know about garments
and are what the fit engine consumes. Keeping the boundary explicit means the
engine never has a database session in scope and stays testable from literals.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.domain.enums import BodyType, GarmentType
from app.domain.garment import Fabric, Garment, GarmentMeasurement, GarmentSize
from app.models.catalogue import BrandRow, ProductRow, ProductSizeRow


class ProductNotFoundError(LookupError):
    """No catalogue entry matches the requested identifier."""


def _parse_composition(raw: str) -> dict[str, float]:
    """Parse "cotton:95,elastane:5" into a mapping.

    Malformed fragments are skipped rather than raising: a display-only field
    should not be able to take down a fit analysis.
    """
    composition: dict[str, float] = {}
    for fragment in raw.split(","):
        fibre, separator, percentage = fragment.partition(":")
        if not separator:
            continue
        try:
            composition[fibre.strip()] = float(percentage)
        except ValueError:
            continue
    return composition


def to_domain_fabric(row: ProductRow) -> Fabric:
    fabric = row.fabric
    return Fabric(
        name=fabric.name,
        composition=_parse_composition(fabric.composition),
        stretch_pct=fabric.stretch_pct,
        usable_stretch_fraction=fabric.usable_stretch_fraction,
        warp_stretch_ratio=fabric.warp_stretch_ratio,
        recovery=fabric.recovery,
        stiffness=fabric.stiffness,
        gsm=fabric.gsm,
        is_knit=fabric.is_knit,
        source_note=fabric.source_note,
    )


def to_domain_size(row: ProductSizeRow) -> GarmentSize:
    return GarmentSize(
        size_label=row.size_label,
        barcode=row.barcode,
        dimensions={
            measurement.dimension: GarmentMeasurement(
                dimension=measurement.dimension,
                value_cm=measurement.value_cm,
                provenance=measurement.provenance,
                source_url=measurement.source_url,
                verified_at=measurement.verified_at,
                note=measurement.note,
            )
            for measurement in row.measurements
        },
    )


def to_domain_garment(row: ProductRow) -> Garment:
    return Garment(
        brand=row.brand.name,
        name=row.name,
        garment_class=row.garment_class,
        garment_type=row.garment_type,
        body_type=row.body_type,
        sleeve_style=row.sleeve_style,
        fabric=to_domain_fabric(row),
        sizes=tuple(to_domain_size(size) for size in row.sizes),
    )


# ---------------------------------------------------------------------------
# Queries
# ---------------------------------------------------------------------------

# Products are always loaded with their brand, fabric, sizes and measurements.
# A garment is meaningless without them, and loading them eagerly avoids the
# N+1 query that would otherwise fire once per size during an analysis.
_FULL_PRODUCT = (
    selectinload(ProductRow.sizes).selectinload(ProductSizeRow.measurements),
    selectinload(ProductRow.brand),
    selectinload(ProductRow.fabric),
)


def list_brands(session: Session) -> list[BrandRow]:
    return list(session.scalars(select(BrandRow).order_by(BrandRow.name)))


def list_products(
    session: Session,
    *,
    brand: str | None = None,
    body_type: BodyType | None = None,
    garment_type: GarmentType | None = None,
) -> list[ProductRow]:
    """Products, optionally narrowed to one brand, body type or garment type.

    ``body_type`` is the filter that matters: a shopper is only ever shown
    garments cut for their own body. Leaving it ``None`` returns everything,
    which is what the barcode path and the admin-ish listings want.
    """
    statement = select(ProductRow).options(*_FULL_PRODUCT).join(BrandRow)
    if brand is not None:
        statement = statement.where(BrandRow.name == brand)
    if body_type is not None:
        statement = statement.where(ProductRow.body_type == body_type)
    if garment_type is not None:
        statement = statement.where(ProductRow.garment_type == garment_type)
    return list(session.scalars(statement.order_by(BrandRow.name, ProductRow.name)))


def get_product(session: Session, product_id: int) -> ProductRow:
    statement = select(ProductRow).options(*_FULL_PRODUCT).where(ProductRow.id == product_id)
    row = session.scalars(statement).one_or_none()
    if row is None:
        raise ProductNotFoundError(f"No product with id {product_id}")
    return row


def find_by_barcode(session: Session, barcode: str) -> tuple[ProductRow, str]:
    """Resolve a scanned code to a product and the size label it identifies.

    A barcode identifies one size of one product, which is why the size label
    is returned alongside: scanning a garment tells the system which size the
    user is physically holding, not merely which style.
    """
    statement = (
        select(ProductSizeRow)
        .options(selectinload(ProductSizeRow.product))
        .where(ProductSizeRow.barcode == barcode)
    )
    size_row = session.scalars(statement).one_or_none()
    if size_row is None:
        raise ProductNotFoundError(f"No catalogue entry matches barcode {barcode}")

    return get_product(session, size_row.product_id), size_row.size_label


def load_garment(session: Session, product_id: int) -> Garment:
    """Load a product as a domain object ready for the fit engine."""
    return to_domain_garment(get_product(session, product_id))
