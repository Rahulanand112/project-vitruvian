"""Body-model endpoints.

Returns the cross-section stack the 3D view renders. The same structure the
fit engine reasons over, so the picture and the numbers cannot drift apart.
"""

from __future__ import annotations

from fastapi import APIRouter, Body

from app.domain.bodymodel.cross_section import BodyModel, model_from_profile
from app.schemas.body import BodyProfileInput

router = APIRouter(prefix="/bodymodel", tags=["body model"])


@router.post(
    "/sections",
    response_model=BodyModel,
    summary="Build the cross-section model for a body profile",
)
def sections(profile: BodyProfileInput = Body(...)) -> BodyModel:
    return model_from_profile(profile.to_domain())
