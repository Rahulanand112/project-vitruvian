"""Body-model endpoints.

Returns the cross-section stack the 3D view renders. The same structure the
fit engine reasons over, so the picture and the numbers cannot drift apart.
"""

from __future__ import annotations

from fastapi import APIRouter, Body
from pydantic import BaseModel, Field

from app.domain.bodymodel.cross_section import (
    BodyModel,
    CrossSection,
    model_from_measured_sections,
    model_from_profile,
)
from app.schemas.body import BodyProfileInput

router = APIRouter(prefix="/bodymodel", tags=["body model"])


class BodyModelRequest(BaseModel):
    """A profile, and optionally the sections a capture measured.

    Without the sections, width and depth are recovered from each girth using
    a documented aspect ratio. With them, the body is rendered with the depth
    that was actually measured - and each is rescaled to whatever girth the
    profile now holds, so user corrections are respected.
    """

    profile: BodyProfileInput
    measured_sections: list[CrossSection] = Field(
        default_factory=list,
        description="Cross-sections from a capture. Omit for a typed profile.",
    )


@router.post(
    "/sections",
    response_model=BodyModel,
    summary="Build the cross-section model for a body profile",
)
def sections(request: BodyModelRequest = Body(...)) -> BodyModel:
    profile = request.profile.to_domain()
    if request.measured_sections:
        return model_from_measured_sections(profile, tuple(request.measured_sections))
    return model_from_profile(profile)
