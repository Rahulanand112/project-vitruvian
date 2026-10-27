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
from app.domain.bodymodel.construction import Panel, Seam
from app.domain.bodymodel.deformation import DeformationReport
from app.domain.bodymodel.garment_shell import (
    SleeveContact,
    SleeveGeometry,
    sleeve_contacts,
)
from app.domain.bodymodel.surface import (
    DEFAULT_ANGLES,
    ClearanceField,
    CrossSection,
    Surface,
    SurfaceRing,
    build_body_surface,
)
from app.domain.enums import garment_type_label, garment_type_suits
from app.domain.fit.heatmap import FitHeatmap
from app.schemas.body import BodyProfileInput
from app.schemas.garment import InlineGarmentInput
from app.services.catalogue import ProductNotFoundError, load_garment
from app.services.geometry import body_model_for, dressed_body, upper_arm_girth_of

router = APIRouter(prefix="/bodymodel", tags=["body model"])


class SurfaceRequest(BaseModel):
    """A profile, and optionally a garment to build a clearance field against.

    The garment may come from the catalogue (``product_id``) or be described
    in the request (``garment``). Both paths produce the same response from
    the same geometry: a garment somebody typed in gets the 3D body, the
    clearance field and the fit heatmap exactly as a catalogue one does.

    Supplying both is refused rather than silently preferring one, because
    the caller clearly meant something and guessing which would eventually be
    wrong.
    """

    profile: BodyProfileInput
    measured_sections: list[CrossSection] = Field(default_factory=list)
    product_id: int | None = None
    garment: InlineGarmentInput | None = None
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

    ``deformation`` records where the shell was pushed out of the body and how
    much of the fabric's give that took. It moves geometry only; no score
    depends on it.
    """

    body: Surface
    garment: Surface | None = None
    collar: SurfaceRing | None = None
    sleeves: list[SleeveGeometry] = Field(default_factory=list)
    hem_height_fraction: float | None = None
    panels: list[Panel] = Field(default_factory=list)
    seams: list[Seam] = Field(default_factory=list)
    sleeve_contacts: list[SleeveContact] = Field(default_factory=list)
    clearance: ClearanceField | None = None
    heatmap: FitHeatmap | None = None
    """Per-vertex fit states, already classified against the fit engine's own
    bands. The interface maps these to colours and decides nothing itself, so
    the picture cannot disagree with the numbers beside it."""
    deformation: DeformationReport | None = None
    notes: list[str] = Field(default_factory=list)
    note: str | None = None


@router.post("/surface", response_model=SurfaceResponse, summary="Body and garment surfaces")
def surface(
    request: SurfaceRequest = Body(...), session: Session = Depends(get_db)
) -> SurfaceResponse:
    profile = request.profile.to_domain()

    model = body_model_for(profile, request.measured_sections)

    try:
        body = build_body_surface(model, angles=request.angles)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if request.product_id is not None and request.garment is not None:
        raise HTTPException(
            status_code=422,
            detail=(
                "Supply either a product_id or a garment, not both - there is "
                "no sensible way to choose between them."
            ),
        )

    product_id = request.product_id
    inline = request.garment
    if request.size_label is None or (product_id is None and inline is None):
        return SurfaceResponse(body=body)

    if inline is not None:
        if not garment_type_suits(inline.garment_type, profile.body_type):
            raise HTTPException(
                status_code=422,
                detail=(
                    f"{garment_type_label(inline.garment_type)} is not cut for a "
                    f"{profile.body_type.value} body."
                ),
            )
        # Built in memory and discarded with the request, exactly as on the
        # fit route. No session is touched on this path.
        garment = inline.to_domain(profile.body_type)
    elif product_id is not None:
        try:
            garment = load_garment(session, product_id)
        except ProductNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
    else:  # pragma: no cover - excluded by the guard above
        return SurfaceResponse(body=body)

    if garment.body_type is not profile.body_type:
        # The same refusal the fit route makes, for the same reason: the 3D
        # view and the fit panel must never disagree about whether a garment
        # can be assessed at all.
        raise HTTPException(
            status_code=422,
            detail=(
                f"{garment.brand} {garment.name} is cut for a "
                f"{garment.body_type.value} body, and this profile is "
                f"{profile.body_type.value}."
            ),
        )

    size = garment.size(request.size_label)
    if size is None:
        raise HTTPException(
            status_code=404,
            detail=f"{garment.brand} {garment.name} has no size {request.size_label}",
        )

    dressed = dressed_body(
        body,
        garment,
        size,
        upper_arm_girth_cm=upper_arm_girth_of(profile),
        profile=profile,
    )
    if dressed is None:
        # A garment with too few girth dimensions still has a valid body
        # surface; returning it with a note beats failing the whole request.
        return SurfaceResponse(
            body=body,
            note=(
                f"{garment.brand} {garment.name} size {size.size_label} records too few "
                f"circumference measurements to build a garment shell."
            ),
        )

    return SurfaceResponse(
        body=body,
        garment=dressed.shell.torso,
        collar=dressed.shell.collar,
        sleeves=list(dressed.shell.sleeves),
        hem_height_fraction=dressed.shell.hem_height_fraction,
        panels=list(dressed.shell.panels),
        seams=list(dressed.shell.seams),
        sleeve_contacts=list(
            sleeve_contacts(dressed.shell, upper_arm_girth_of(profile))
        ),
        clearance=dressed.clearance,
        heatmap=dressed.heatmap,
        deformation=dressed.deformation,
        notes=list(dressed.shell.notes),
    )
