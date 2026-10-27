"""Catalogue endpoints: brands, products, sizes and barcode lookup."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.domain.enums import (
    BodyType,
    GarmentClass,
    GarmentDimension,
    GarmentProvenance,
    GarmentType,
    SleeveStyle,
    garment_class_of,
    garment_type_label,
    garment_types_for,
)
from app.models.catalogue import ProductRow
from app.services import catalogue as catalogue_service

router = APIRouter(prefix="/catalogue", tags=["catalogue"])


class BrandOut(BaseModel):
    id: int
    name: str
    size_system: str
    notes: str


class FabricOut(BaseModel):
    name: str
    composition: str
    stretch_pct: float
    usable_stretch_fraction: float
    warp_stretch_ratio: float
    recovery: float
    stiffness: float
    gsm: float | None
    is_knit: bool
    source_note: str


class MeasurementOut(BaseModel):
    dimension: GarmentDimension
    value_cm: float
    provenance: GarmentProvenance
    source_url: str | None
    verified_at: date | None
    note: str | None


class SizeOut(BaseModel):
    id: int
    size_label: str
    barcode: str | None
    measurements: list[MeasurementOut]


class ProductOut(BaseModel):
    id: int
    brand: str
    name: str
    garment_class: GarmentClass
    sleeve_style: SleeveStyle
    description: str
    fabric: FabricOut
    sizes: list[SizeOut]


class ProductSummaryOut(BaseModel):
    """A product without its measurement detail, for list views."""

    id: int
    brand: str
    name: str
    garment_class: GarmentClass
    garment_type: GarmentType
    garment_type_label: str
    body_type: BodyType
    sleeve_style: SleeveStyle
    description: str
    fabric_name: str
    size_labels: list[str]


def _to_product_out(row: ProductRow) -> ProductOut:
    return ProductOut(
        id=row.id,
        brand=row.brand.name,
        name=row.name,
        garment_class=row.garment_class,
        sleeve_style=row.sleeve_style,
        description=row.description,
        fabric=FabricOut(
            name=row.fabric.name,
            composition=row.fabric.composition,
            stretch_pct=row.fabric.stretch_pct,
            usable_stretch_fraction=row.fabric.usable_stretch_fraction,
            warp_stretch_ratio=row.fabric.warp_stretch_ratio,
            recovery=row.fabric.recovery,
            stiffness=row.fabric.stiffness,
            gsm=row.fabric.gsm,
            is_knit=row.fabric.is_knit,
            source_note=row.fabric.source_note,
        ),
        sizes=[
            SizeOut(
                id=size.id,
                size_label=size.size_label,
                barcode=size.barcode,
                measurements=[
                    MeasurementOut(
                        dimension=m.dimension,
                        value_cm=m.value_cm,
                        provenance=m.provenance,
                        source_url=m.source_url,
                        verified_at=m.verified_at,
                        note=m.note,
                    )
                    for m in size.measurements
                ],
            )
            for size in row.sizes
        ],
    )


def _to_summary(row: ProductRow) -> ProductSummaryOut:
    return ProductSummaryOut(
        id=row.id,
        brand=row.brand.name,
        name=row.name,
        garment_class=row.garment_class,
        garment_type=row.garment_type,
        garment_type_label=garment_type_label(row.garment_type),
        body_type=row.body_type,
        sleeve_style=row.sleeve_style,
        description=row.description,
        fabric_name=row.fabric.name,
        size_labels=[size.size_label for size in row.sizes],
    )


@router.get("/brands", response_model=list[BrandOut], summary="List brands")
def get_brands(session: Session = Depends(get_db)) -> list[BrandOut]:
    return [
        BrandOut(id=b.id, name=b.name, size_system=b.size_system, notes=b.notes)
        for b in catalogue_service.list_brands(session)
    ]


@router.get("/products", response_model=list[ProductSummaryOut], summary="List products")
def get_products(
    brand: str | None = Query(default=None, description="Filter to one brand by name."),
    body_type: BodyType | None = Query(
        default=None,
        description="Only garments cut for this body type. Omit to list everything.",
    ),
    garment_type: GarmentType | None = Query(
        default=None,
        description="Only this kind of garment, e.g. formal_shirt.",
    ),
    session: Session = Depends(get_db),
) -> list[ProductSummaryOut]:
    return [
        _to_summary(row)
        for row in catalogue_service.list_products(
            session, brand=brand, body_type=body_type, garment_type=garment_type
        )
    ]


class GarmentTypeOut(BaseModel):
    """One kind of garment a shopper can choose from."""

    garment_type: GarmentType
    label: str
    garment_class: GarmentClass


@router.get(
    "/garment-types",
    response_model=list[GarmentTypeOut],
    summary="Garment types offered for a body type",
)
def get_garment_types(
    body_type: BodyType = Query(
        default=BodyType.MALE, description="Whose wardrobe to list."
    ),
) -> list[GarmentTypeOut]:
    """What onboarding offers, so the choices live in one place.

    The frontend must not hard-code this list: which types exist for which
    body type is a catalogue fact, and a copy of it in the interface would be
    the first thing to go stale.
    """
    return [
        GarmentTypeOut(
            garment_type=garment_type,
            label=garment_type_label(garment_type),
            garment_class=garment_class_of(garment_type),
        )
        for garment_type in garment_types_for(body_type)
    ]


@router.get("/products/{product_id}", response_model=ProductOut, summary="Product detail")
def get_product(product_id: int, session: Session = Depends(get_db)) -> ProductOut:
    try:
        row = catalogue_service.get_product(session, product_id)
    except catalogue_service.ProductNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return _to_product_out(row)


class BarcodeResolutionOut(BaseModel):
    """What a scanned code resolved to.

    ``size_label`` is the size the scanned garment physically is - a barcode
    identifies one size of one product, not merely the style.
    """

    product: ProductOut
    size_label: str


@router.get(
    "/barcode/{code}",
    response_model=BarcodeResolutionOut,
    summary="Resolve a scanned barcode",
)
def resolve_barcode(code: str, session: Session = Depends(get_db)) -> BarcodeResolutionOut:
    try:
        row, size_label = catalogue_service.find_by_barcode(session, code)
    except catalogue_service.ProductNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=(
                f"Barcode {code} is not in the catalogue. Retail barcodes do not "
                f"contain garment measurements, so an unknown code has to be "
                f"matched to a product manually."
            ),
        ) from exc
    return BarcodeResolutionOut(product=_to_product_out(row), size_label=size_label)
