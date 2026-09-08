"""Validation endpoints.

The system's accuracy is unknown until someone measures it. This endpoint
exists so that the answer, when it exists, comes from recorded observations
rather than from a number someone typed into a slide.

Observations are supplied by the caller and aggregated here; nothing is
persisted. The store of record for a validation study is a file the
researcher controls, not a table this demo owns.
"""

from __future__ import annotations

from fastapi import APIRouter, Body
from pydantic import BaseModel, Field

from app.domain.validation import (
    MeasurementObservation,
    MetricSummary,
    RecommendationObservation,
    SizeAgreement,
    build_report,
)

router = APIRouter(prefix="/validation", tags=["validation"])


class ValidationRequest(BaseModel):
    """Paired observations to aggregate. Both lists may be empty."""

    measurements: list[MeasurementObservation] = Field(default_factory=list)
    recommendations: list[RecommendationObservation] = Field(default_factory=list)


class ValidationResponse(BaseModel):
    """Aggregated agreement, plus a plain statement of what it is worth.

    ``status`` is not decoration. While no observations exist it says so
    explicitly, so an interface cannot accidentally present an empty report as
    a passing one.
    """

    status: str
    has_data: bool
    subject_count: int
    measurement_sites: list[MetricSummary]
    size_agreement: SizeAgreement | None
    reportable: bool = Field(
        description="Whether any site has enough observations to quote a figure."
    )


@router.post(
    "/summarise",
    response_model=ValidationResponse,
    summary="Aggregate estimate-versus-reference observations",
)
def summarise(request: ValidationRequest = Body(...)) -> ValidationResponse:
    report = build_report(request.measurements, request.recommendations)
    return ValidationResponse(
        status=report.status,
        has_data=report.has_data,
        subject_count=report.subject_count,
        measurement_sites=list(report.measurement_sites),
        size_agreement=report.size_agreement,
        reportable=any(s.is_reportable for s in report.measurement_sites),
    )


@router.get(
    "/status",
    response_model=ValidationResponse,
    summary="What is known about this system's accuracy",
)
def status() -> ValidationResponse:
    """The honest default: nothing has been validated.

    This endpoint holds no data on purpose. It is here so that "what is the
    accuracy?" has an answer in the API, and that answer is currently "unknown,
    and here is why".
    """
    report = build_report([], [])
    return ValidationResponse(
        status=report.status,
        has_data=False,
        subject_count=0,
        measurement_sites=[],
        size_agreement=None,
        reportable=False,
    )
