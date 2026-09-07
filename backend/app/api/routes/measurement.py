"""Measurement endpoints.

The browser sends what it extracted from the photographs - landmarks, a
silhouette profile, image dimensions - and receives estimated measurements
with their methods and confidences. No image ever crosses this boundary, and
nothing is stored.
"""

from __future__ import annotations

from fastapi import APIRouter, Body, HTTPException
from pydantic import BaseModel, Field

from app.domain.enums import BodySite
from app.domain.measurement.engine import (
    MeasurementError,
    MeasurementResult,
    estimate_measurements,
)
from app.domain.measurement.geometry import (
    girth_from_width_and_depth,
    solve_shape_coefficient,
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
    """Solve a personal shape coefficient from one tape measurement.

    The elliptical girth model assumes a cross-section shape that no real
    torso exactly has. Rather than discarding the estimate and storing the
    tape value alone, this recovers the factor reconciling the two - which can
    then be applied to that person's other cross-sections. One tape
    measurement improves several estimates instead of replacing one.
    """

    width_cm: float = Field(gt=0, description="Front width at the measured level.")
    depth_cm: float = Field(gt=0, description="Side depth at the same level.")
    measured_girth_cm: float = Field(gt=0, description="What the tape actually read.")
    site: BodySite = BodySite.CHEST_GIRTH


class CalibrationResponse(BaseModel):
    site: BodySite
    shape_coefficient: float
    uncalibrated_girth_cm: float
    measured_girth_cm: float
    explanation: str


@router.post(
    "/calibrate",
    response_model=CalibrationResponse,
    summary="Solve a shape coefficient from a tape measurement",
)
def calibrate(request: CalibrationRequest = Body(...)) -> CalibrationResponse:
    try:
        coefficient = solve_shape_coefficient(
            request.width_cm, request.depth_cm, request.measured_girth_cm
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    uncalibrated = girth_from_width_and_depth(request.width_cm, request.depth_cm)
    direction = "larger" if coefficient > 1 else "smaller"

    return CalibrationResponse(
        site=request.site,
        shape_coefficient=coefficient,
        uncalibrated_girth_cm=uncalibrated,
        measured_girth_cm=request.measured_girth_cm,
        explanation=(
            f"Your {request.site.value.replace('_', ' ')} measures "
            f"{request.measured_girth_cm:.1f} cm, where the elliptical model predicted "
            f"{uncalibrated:.1f} cm from the silhouette. Your cross-section is "
            f"{abs(coefficient - 1) * 100:.1f}% {direction} than a plain ellipse, and "
            f"applying that factor to your other measurements should improve them too."
        ),
    )
