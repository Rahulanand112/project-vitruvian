"""Measurement endpoints.

The browser sends what it extracted from the photographs - landmarks, a
silhouette profile, image dimensions - and receives estimated measurements
with their methods and confidences. No image ever crosses this boundary, and
nothing is stored.
"""

from __future__ import annotations

from fastapi import APIRouter, Body, HTTPException
from pydantic import BaseModel, Field

from app.domain.bodymodel.cross_section import (
    Correction,
    CrossSection,
    apply_calibration,
    solve_calibration,
)
from app.domain.enums import BodySite
from app.domain.measurement.engine import (
    MeasurementError,
    MeasurementResult,
    estimate_measurements,
)
from app.schemas.capture import CaptureSubmission

router = APIRouter(prefix="/measurement", tags=["measurement"])


@router.post(
    "/estimate",
    response_model=MeasurementResult,
    summary="Estimate body measurements from a capture",
)
def estimate(submission: CaptureSubmission = Body(...)) -> MeasurementResult:
    try:
        return estimate_measurements(submission)
    except MeasurementError as exc:
        # 422: the payload is well-formed, but the capture it describes cannot
        # be measured - the subject was too small in frame, or upside down.
        raise HTTPException(status_code=422, detail=str(exc)) from exc


class CalibrationRequest(BaseModel):
    """Calibrate the elliptical model against one tape measurement.

    The measurement engine estimates girth as the perimeter of an ellipse
    fitted to the silhouette. A torso is not an ellipse, and by how much it
    differs varies from person to person - so rather than simply overwriting
    the value the user measured, this solves the factor reconciling the two
    and applies it to their *other* cross-sections as well.

    One tape measurement therefore improves several estimates instead of
    replacing one, which is a considerably better return on the user's time.
    """

    sections: list[CrossSection] = Field(
        min_length=1,
        description="Cross-sections from a capture, as returned by /measurement/estimate.",
    )
    site: BodySite = Field(
        default=BodySite.CHEST_GIRTH,
        description="Which site was measured with a tape.",
    )
    measured_girth_cm: float = Field(gt=0, le=400, description="What the tape read.")


class CalibrationResponse(BaseModel):
    site: BodySite
    shape_coefficient: float
    uncalibrated_girth_cm: float
    measured_girth_cm: float
    corrected_sections: list[CrossSection]
    corrections: list[Correction]
    explanation: str


@router.post(
    "/calibrate",
    response_model=CalibrationResponse,
    summary="Calibrate the girth model from one tape measurement",
)
def calibrate(request: CalibrationRequest = Body(...)) -> CalibrationResponse:
    sections = tuple(request.sections)

    try:
        coefficient = solve_calibration(sections, request.site, request.measured_girth_cm)
        corrected, corrections = apply_calibration(sections, coefficient)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    anchor = next(c for c in corrections if c.site is request.site)
    others = [c for c in corrections if c.site is not request.site]

    if coefficient > 1:
        direction = f"{(coefficient - 1) * 100:.1f}% larger"
    elif coefficient < 1:
        direction = f"{(1 - coefficient) * 100:.1f}% smaller"
    else:
        direction = "exactly as large as"

    detail = (
        ", ".join(
            f"{c.label.lower()} {c.before_cm:.1f} to {c.after_cm:.1f} cm" for c in others
        )
        or "no other cross-sections were available to correct"
    )

    return CalibrationResponse(
        site=request.site,
        shape_coefficient=coefficient,
        uncalibrated_girth_cm=anchor.before_cm,
        measured_girth_cm=request.measured_girth_cm,
        corrected_sections=list(corrected),
        corrections=list(corrections),
        explanation=(
            f"Your {request.site.value.replace('_', ' ')} measures "
            f"{request.measured_girth_cm:.1f} cm where the elliptical model predicted "
            f"{anchor.before_cm:.1f} cm from your silhouette. Your cross-sections are "
            f"{direction} a plain ellipse of the same width and depth, and applying that "
            f"to the rest moves {detail}."
        ),
    )
