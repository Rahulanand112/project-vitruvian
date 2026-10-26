"""Fit analysis endpoints.

These take measurements and return a full computation trace. Nothing is
persisted: a body profile arrives, is analysed, and is gone. That is a
deliberate choice rather than an omission - body measurements are personal
data, and the demo has no need to retain them.
"""

from __future__ import annotations

from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.domain.body import BodyProfile
from app.domain.bodymodel.cross_section import CrossSection
from app.domain.fit.engine import ClearanceLookup, InsufficientFitDataError
from app.domain.fit.trace import SizeFitResult
from app.domain.garment import Garment
from app.domain.recommendation import (
    CrossBrandTranslation,
    SizeRecommendation,
    recommend_size,
    translate_across_brands,
)
from app.schemas.body import BodyProfileInput
from app.services import catalogue as catalogue_service
from app.services.geometry import clearance_lookup

router = APIRouter(prefix="/fit", tags=["fit"])


class AnalyseRequest(BaseModel):
    profile: BodyProfileInput
    product_id: int
    measured_sections: list[CrossSection] = Field(
        default_factory=list,
        description=(
            "Cross-sections a capture measured, if any. Supplied so the "
            "clearance reported here is computed against the same body the 3D "
            "view renders, rather than one rebuilt from population proportions."
        ),
    )


class AnalyseResponse(BaseModel):
    recommendation: SizeRecommendation
    results: list[SizeFitResult] = Field(
        description="Every size analysed, best first, each with its full trace."
    )


def _load_garment(session: Session, product_id: int) -> Garment:
    try:
        return catalogue_service.load_garment(session, product_id)
    except catalogue_service.ProductNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


def _require_matching_body_type(garment: Garment, profile: BodyProfile) -> None:
    """Refuse to score a garment cut for a different body.

    The arithmetic would run perfectly happily: it would double the flat
    widths, subtract the girths and report an ease. The result would be
    meaningless, because a women's shirt is drafted against a different set of
    ease targets from the ones a male profile is scored with, and the shoulder
    and waist shaping assume a body this one is not. Reporting a confident
    number for it would be worse than refusing.
    """
    if garment.body_type is profile.body_type:
        return
    raise HTTPException(
        status_code=422,
        detail=(
            f"{garment.brand} {garment.name} is cut for a "
            f"{garment.body_type.value} body, and this profile is "
            f"{profile.body_type.value}. Choose a garment cut for your body "
            f"type - the ease targets and the shaping are different, so a "
            f"score across the two would not mean anything."
        ),
    )


@router.post("/analyse", response_model=AnalyseResponse, summary="Analyse fit for one product")
def analyse(
    request: AnalyseRequest = Body(...),
    session: Session = Depends(get_db),
) -> AnalyseResponse:
    garment = _load_garment(session, request.product_id)
    profile = request.profile.to_domain()
    _require_matching_body_type(garment, profile)

    # Geometry is optional: if a body surface cannot be built from this
    # profile the fit analysis still runs, just without spatial detail.
    lookup: ClearanceLookup | None = clearance_lookup(
        profile, garment, request.measured_sections
    )

    try:
        recommendation = recommend_size(profile, garment, clearance_for=lookup)
    except InsufficientFitDataError as exc:
        # 422: the request is well-formed, but the measurements supplied do
        # not overlap the garment's recorded dimensions enough to answer.
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return AnalyseResponse(
        recommendation=recommendation,
        results=list(recommendation.all_results),
    )


class CrossBrandRequest(BaseModel):
    profile: BodyProfileInput
    measured_sections: list[CrossSection] = Field(default_factory=list)
    product_ids: list[int] | None = Field(
        default=None,
        description="Products to compare. Omit to compare the whole catalogue.",
    )


@router.post(
    "/cross-brand",
    response_model=CrossBrandTranslation,
    summary="Translate a body's size across brands",
)
def cross_brand(
    request: CrossBrandRequest = Body(...),
    session: Session = Depends(get_db),
) -> CrossBrandTranslation:
    profile = request.profile.to_domain()

    if request.product_ids:
        garments = [_load_garment(session, pid) for pid in request.product_ids]
        for garment in garments:
            _require_matching_body_type(garment, profile)
    else:
        # Only this shopper's own wardrobe. Translating a size across garments
        # cut for a different body would produce letters that mean nothing.
        garments = [
            catalogue_service.to_domain_garment(row)
            for row in catalogue_service.list_products(session, body_type=profile.body_type)
        ]

    if not garments:
        raise HTTPException(
            status_code=404,
            detail=(
                f"The catalogue has no garments cut for a "
                f"{profile.body_type.value} body."
            ),
        )

    return translate_across_brands(profile, garments)
