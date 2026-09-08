"""Surface endpoints.

Returns the sampled body surface, the garment surface built from a product's
own measurements, and the clearance field between them. One call, because the
3D view needs all three together and they must be built from the same angular
sampling to be comparable.
"""

from __future__ import annotations

from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.domain.bodymodel.cross_section import (
    model_from_measured_sections,
    model_from_profile,
)
from app.domain.bodymodel.surface import (
    DEFAULT_ANGLES,
    ClearanceField,
    CrossSection,
    GarmentDimensionInput,
    Surface,
    build_body_surface,
    build_garment_surface,
    clearance_between,
)
from app.domain.enums import ComparisonType
from app.domain.fit.config import PAIRINGS
from app.schemas.body import BodyProfileInput
from app.services.catalogue import ProductNotFoundError, load_garment

router = APIRouter(prefix="/bodymodel", tags=["body model"])


class SurfaceRequest(BaseModel):
    """A profile, and optionally a garment to build a clearance field against."""

    profile: BodyProfileInput
    measured_sections: list[CrossSection] = Field(default_factory=list)
    product_id: int | None = None
    size_label: str | None = None
    angles: int = Field(
        default=DEFAULT_ANGLES,
        ge=16,
        le=180,
        description="Angular resolution. Both surfaces are sampled identically.",
    )


class SurfaceResponse(BaseModel):
    """Body surface, garment surface and the clearance between them.

    ``clearance`` is a geometric distance between two surfaces - not a strain,
    a pressure, or any physical quantity. It is present only when a garment was
    requested and could be built.
    """

    body: Surface
    garment: Surface | None = None
    clearance: ClearanceField | None = None
    note: str | None = None


@router.post("/surface", response_model=SurfaceResponse, summary="Body and garment surfaces")
def surface(
    request: SurfaceRequest = Body(...), session: Session = Depends(get_db)
) -> SurfaceResponse:
    profile = request.profile.to_domain()

    model = (
        model_from_measured_sections(profile, tuple(request.measured_sections))
        if request.measured_sections
        else model_from_profile(profile)
    )

    try:
        body = build_body_surface(model, angles=request.angles)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if request.product_id is None or request.size_label is None:
        return SurfaceResponse(body=body)

    try:
        garment = load_garment(session, request.product_id)
    except ProductNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    size = garment.size(request.size_label)
    if size is None:
        raise HTTPException(
            status_code=404,
            detail=f"{garment.brand} {garment.name} has no size {request.size_label}",
        )

    # Flat widths describe half a circumference; the surface builder wants the
    # girth they imply, which is the same conversion the fit engine applies.
    dimensions: list[GarmentDimensionInput] = []
    for dimension, measurement in size.dimensions.items():
        pairing = PAIRINGS.get(dimension)
        if pairing is None or pairing.comparison is not ComparisonType.CIRCUMFERENCE:
            continue
        dimensions.append(
            GarmentDimensionInput(
                dimension=dimension.value,
                equivalent_girth_cm=measurement.value_cm * 2.0,
            )
        )

    try:
        garment_surface = build_garment_surface(body, dimensions)
    except ValueError as exc:
        # A garment with too few girth dimensions still has a valid body
        # surface; returning it with a note beats failing the whole request.
        return SurfaceResponse(body=body, note=str(exc))

    return SurfaceResponse(
        body=body,
        garment=garment_surface,
        clearance=clearance_between(body, garment_surface),
    )
