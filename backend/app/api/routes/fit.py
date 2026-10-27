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
from app.domain.enums import (
    GarmentType,
    garment_class_of,
    garment_type_label,
    garment_type_suits,
)
from app.domain.fit.engine import ClearanceLookup, InsufficientFitDataError
from app.domain.fit.targets import GarmentTargets, garment_targets
from app.domain.fit.trace import SizeFitResult
from app.domain.garment import (
    FABRIC_CHOICE_HINTS,
    FABRIC_CHOICE_LABELS,
    FabricChoice,
    Garment,
    fabric_for,
)
from app.domain.recommendation import (
    CrossBrandTranslation,
    SizeRecommendation,
    recommend_size,
    translate_across_brands,
)
from app.schemas.body import BodyProfileInput
from app.schemas.garment import InlineGarmentInput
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


class IdealGarmentRequest(BaseModel):
    """Which body, and which kind of garment the targets are for."""

    profile: BodyProfileInput
    garment_type: GarmentType = Field(
        description=(
            "The kind of garment being shopped for. Its construction class "
            "decides the ease targets: a knit top is cut far closer than a "
            "woven shirt for the same body."
        )
    )


class IdealGarmentResponse(BaseModel):
    garment_type: GarmentType
    garment_type_label: str
    targets: GarmentTargets


@router.post(
    "/ideal-garment",
    response_model=IdealGarmentResponse,
    summary="Garment measurements that would fit this body",
)
def ideal_garment(
    request: IdealGarmentRequest = Body(...),
) -> IdealGarmentResponse:
    """Run the ease bands backwards: body + band, converted back to flat.

    No database, because no product is involved - this is what a garment that
    fits *would* measure, not a search for one that does. The numbers come
    from the same ``band_for()`` the engine scores against, so the targets
    shown beside a recommendation cannot contradict it.
    """
    profile = request.profile.to_domain()

    if not garment_type_suits(request.garment_type, profile.body_type):
        raise HTTPException(
            status_code=422,
            detail=(
                f"{garment_type_label(request.garment_type)} is not cut for a "
                f"{profile.body_type.value} body, so there are no ease targets "
                f"for that combination."
            ),
        )

    return IdealGarmentResponse(
        garment_type=request.garment_type,
        garment_type_label=garment_type_label(request.garment_type),
        targets=garment_targets(profile, garment_class_of(request.garment_type)),
    )


class AnalyseInlineRequest(BaseModel):
    """A body, and a garment the user typed in rather than chose."""

    profile: BodyProfileInput
    garment: InlineGarmentInput
    measured_sections: list[CrossSection] = Field(default_factory=list)


@router.post(
    "/analyse-inline",
    response_model=AnalyseResponse,
    summary="Analyse a garment the user typed in",
)
def analyse_inline(request: AnalyseInlineRequest = Body(...)) -> AnalyseResponse:
    """Score a garment that is not in the catalogue.

    **Nothing is written anywhere.** There is deliberately no ``session``
    parameter on this route: it cannot reach the database even by accident,
    so a garment somebody types cannot become a catalogue entry other people
    see, and cannot accumulate on a server that was never meant to hold
    anyone's wardrobe. The garment is built in memory, scored, and discarded
    with the request - exactly as the body profile already is.

    The same engine, the same bands and the same body as the catalogue path,
    so a typed garment and a catalogue one can be compared like for like. The
    only difference travels in the output rather than the arithmetic: every
    measurement is stamped ``USER_ENTERED``, whose confidence weight is well
    below a measured garment's, so the result reports its own standing.
    """
    profile = request.profile.to_domain()

    if not garment_type_suits(request.garment.garment_type, profile.body_type):
        raise HTTPException(
            status_code=422,
            detail=(
                f"{garment_type_label(request.garment.garment_type)} is not cut "
                f"for a {profile.body_type.value} body. Scoring it against this "
                f"profile would use ease targets drafted for a different body."
            ),
        )

    garment = request.garment.to_domain(profile.body_type)
    lookup: ClearanceLookup | None = clearance_lookup(
        profile, garment, request.measured_sections
    )

    try:
        recommendation = recommend_size(profile, garment, clearance_for=lookup)
    except InsufficientFitDataError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return AnalyseResponse(
        recommendation=recommendation,
        results=list(recommendation.all_results),
    )


class FabricChoiceOut(BaseModel):
    """One answer to "how stretchy is it?", with what it assumes."""

    value: FabricChoice
    label: str
    hint: str
    stretch_pct: float
    is_knit: bool


@router.get(
    "/fabric-choices",
    response_model=list[FabricChoiceOut],
    summary="The stretch options a typed-in garment can declare",
)
def fabric_choices() -> list[FabricChoiceOut]:
    """Published rather than hard-coded in the interface.

    The stretch figure behind each answer is a modelling assumption, and it
    belongs beside the other modelling assumptions. Returning it means the
    interface can show the user what their answer actually assumed.
    """
    return [
        FabricChoiceOut(
            value=choice,
            label=FABRIC_CHOICE_LABELS[choice],
            hint=FABRIC_CHOICE_HINTS[choice],
            stretch_pct=fabric_for(choice).stretch_pct,
            is_knit=fabric_for(choice).is_knit,
        )
        for choice in FabricChoice
    ]
