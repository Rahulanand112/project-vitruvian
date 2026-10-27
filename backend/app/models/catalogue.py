"""Persistence model for the garment catalogue.

The schema mirrors how garments are actually described in the trade: a brand
publishes products, a product comes in sizes, and each size has a set of flat
measurements. Fabric is attached to the product because it is a property of
the style, not of an individual size.

Every measurement row carries its provenance, source and verification date.
Those columns are ``NOT NULL`` where they can be, because a value whose origin
is unknown is exactly the kind of number this project must not display.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from app.domain.enums import (
    BodyType,
    GarmentClass,
    GarmentDimension,
    GarmentProvenance,
    GarmentType,
    SleeveStyle,
)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


def _utcnow() -> datetime:
    return datetime.now(UTC)


class FabricRow(Base):
    __tablename__ = "fabric"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)

    # Stored as "cotton:95,elastane:5" - a short, readable, queryable form
    # that avoids a join table for what is presentational detail.
    composition: Mapped[str] = mapped_column(String(200), default="")

    stretch_pct: Mapped[float] = mapped_column(Float, default=0.0)
    usable_stretch_fraction: Mapped[float] = mapped_column(Float, default=0.5)
    # Normalised modelling parameters, not measured physical constants.
    warp_stretch_ratio: Mapped[float] = mapped_column(Float, default=0.35)
    recovery: Mapped[float] = mapped_column(Float, default=0.85)
    stiffness: Mapped[float] = mapped_column(Float, default=0.5)
    gsm: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_knit: Mapped[bool] = mapped_column(default=False)
    source_note: Mapped[str] = mapped_column(String(500), default="")

    products: Mapped[list[ProductRow]] = relationship(back_populates="fabric")

    __table_args__ = (
        CheckConstraint("stretch_pct >= 0 AND stretch_pct <= 1", name="ck_fabric_stretch"),
        CheckConstraint(
            "usable_stretch_fraction >= 0 AND usable_stretch_fraction <= 1",
            name="ck_fabric_usable",
        ),
    )


class BrandRow(Base):
    __tablename__ = "brand"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    size_system: Mapped[str] = mapped_column(String(40), default="alpha")
    notes: Mapped[str] = mapped_column(String(500), default="")

    products: Mapped[list[ProductRow]] = relationship(
        back_populates="brand", cascade="all, delete-orphan"
    )


class ProductRow(Base):
    __tablename__ = "product"

    id: Mapped[int] = mapped_column(primary_key=True)
    brand_id: Mapped[int] = mapped_column(ForeignKey("brand.id", ondelete="CASCADE"))
    fabric_id: Mapped[int] = mapped_column(ForeignKey("fabric.id"))

    name: Mapped[str] = mapped_column(String(160))
    body_type: Mapped[BodyType] = mapped_column(
        Enum(BodyType, native_enum=False, length=16),
        default=BodyType.MALE,
        index=True,
    )
    """Which body this product is cut for.

    Indexed because every catalogue listing filters on it: a shopper is only
    ever shown garments cut for their own body type.
    """

    garment_type: Mapped[GarmentType] = mapped_column(
        Enum(GarmentType, native_enum=False, length=24),
        default=GarmentType.CASUAL_SHIRT,
        index=True,
    )
    """What a shopper calls this garment, as distinct from how it is
    constructed. ``garment_class`` below is the engineering fact that decides
    ease; this is the word on the label."""

    garment_class: Mapped[GarmentClass] = mapped_column(
        Enum(GarmentClass, native_enum=False, length=32)
    )
    sleeve_style: Mapped[SleeveStyle] = mapped_column(
        Enum(SleeveStyle, native_enum=False, length=32), default=SleeveStyle.LONG
    )
    description: Mapped[str] = mapped_column(String(500), default="")

    brand: Mapped[BrandRow] = relationship(back_populates="products")
    fabric: Mapped[FabricRow] = relationship(back_populates="products")
    sizes: Mapped[list[ProductSizeRow]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="ProductSizeRow.sort_order",
    )

    # Body type is part of the key: a brand legitimately sells a men's and a
    # women's garment of the same name, and they are different products with
    # different measurements. Keying on (brand, name) alone made the seeder
    # treat the second one as already present and skip it silently.
    __table_args__ = (
        UniqueConstraint(
            "brand_id", "body_type", "name", name="uq_product_brand_body_name"
        ),
    )


class ProductSizeRow(Base):
    __tablename__ = "product_size"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id", ondelete="CASCADE"))

    size_label: Mapped[str] = mapped_column(String(20))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    # A scanned code resolves to exactly one size of one product. Nullable
    # because most catalogue entries will never have a barcode recorded.
    barcode: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)

    product: Mapped[ProductRow] = relationship(back_populates="sizes")
    measurements: Mapped[list[GarmentMeasurementRow]] = relationship(
        back_populates="size", cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("product_id", "size_label", name="uq_size_product_label"),
    )


class GarmentMeasurementRow(Base):
    __tablename__ = "garment_measurement"

    id: Mapped[int] = mapped_column(primary_key=True)
    size_id: Mapped[int] = mapped_column(ForeignKey("product_size.id", ondelete="CASCADE"))

    dimension: Mapped[GarmentDimension] = mapped_column(
        Enum(GarmentDimension, native_enum=False, length=40)
    )
    value_cm: Mapped[float] = mapped_column(Float)

    provenance: Mapped[GarmentProvenance] = mapped_column(
        Enum(GarmentProvenance, native_enum=False, length=40)
    )
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    verified_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    note: Mapped[str | None] = mapped_column(String(500), nullable=True)

    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    size: Mapped[ProductSizeRow] = relationship(back_populates="measurements")

    __table_args__ = (
        UniqueConstraint("size_id", "dimension", name="uq_measurement_size_dimension"),
        CheckConstraint("value_cm > 0 AND value_cm <= 400", name="ck_measurement_range"),
    )
