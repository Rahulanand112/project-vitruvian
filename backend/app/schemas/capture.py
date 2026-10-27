"""The contract between the browser and the measurement engine.

This schema is the privacy boundary made concrete. The browser runs pose
detection and segmentation locally and sends only what is written here:
landmark coordinates, a silhouette width profile, and image dimensions. There
is no field that can carry an image, so a photograph cannot reach the server
even by mistake.

Coordinates are normalised to the image (0-1) exactly as MediaPipe reports
them, and the silhouette profile is expressed in pixels, so the server can
reconstruct real-world sizes from the subject's stated height alone.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.enums import BodyType
from app.domain.values import Centimetres, UnitInterval

EXPECTED_LANDMARK_COUNT = 33
"""MediaPipe Pose returns exactly 33 landmarks."""

MIN_PROFILE_SAMPLES = 32
"""Below this the silhouette is too coarsely sampled to locate a body level."""


class LandmarkPoint(BaseModel):
    """One pose landmark as MediaPipe reports it."""

    model_config = ConfigDict(frozen=True)

    index: int = Field(ge=0, lt=EXPECTED_LANDMARK_COUNT)
    x: float = Field(
        description=(
            "Normalised to image width. May fall outside 0-1 when the model "
            "predicts a landmark just off-frame."
        )
    )
    y: float = Field(description="Normalised to image height.")
    z: float = Field(default=0.0, description="Relative depth; not used for measurement.")
    visibility: UnitInterval = Field(
        default=0.0, description="Model's confidence the landmark is visible."
    )
    presence: UnitInterval = Field(
        default=0.0, description="Model's confidence the landmark is in frame."
    )

    @property
    def in_frame(self) -> bool:
        return 0.0 <= self.x <= 1.0 and 0.0 <= self.y <= 1.0


class ViewCapture(BaseModel):
    """Everything extracted from one photograph."""

    model_config = ConfigDict(frozen=True)

    view: Literal["front", "side"]

    image_width_px: int = Field(gt=0, le=10000)
    image_height_px: int = Field(gt=0, le=10000)

    subject_top_px: float = Field(
        ge=0, description="Topmost row of the segmentation mask - the crown of the head."
    )
    subject_bottom_px: float = Field(
        gt=0, description="Bottommost row of the mask - the soles of the feet."
    )

    widths_px: list[float] = Field(
        min_length=MIN_PROFILE_SAMPLES,
        description=(
            "Silhouette width in pixels, sampled at evenly spaced heights between "
            "subject_top_px and subject_bottom_px. Index i corresponds to a height "
            "fraction of i/(n-1), so index 0 is the crown and the last index is the "
            "feet. Where the arms are separated from the torso, this is the width of "
            "the run containing the body midline, not the full extent of the mask."
        ),
    )

    landmarks: list[LandmarkPoint] = Field(min_length=EXPECTED_LANDMARK_COUNT)

    @model_validator(mode="after")
    def _check_geometry(self) -> ViewCapture:
        if self.subject_bottom_px <= self.subject_top_px:
            raise ValueError(
                "subject_bottom_px must be below subject_top_px "
                f"(got top={self.subject_top_px}, bottom={self.subject_bottom_px})"
            )
        if self.subject_bottom_px > self.image_height_px:
            raise ValueError("subject extends below the image")
        if any(width < 0 for width in self.widths_px):
            raise ValueError("silhouette widths cannot be negative")

        indices = {landmark.index for landmark in self.landmarks}
        if len(indices) != len(self.landmarks):
            raise ValueError("duplicate landmark indices")
        return self

    @property
    def subject_pixel_height(self) -> float:
        return self.subject_bottom_px - self.subject_top_px

    def landmark(self, index: int) -> LandmarkPoint | None:
        return next((point for point in self.landmarks if point.index == index), None)

    def width_at(self, height_fraction: float) -> float:
        """Silhouette width at a fraction of the way down the subject.

        Linearly interpolated between samples. Fractions outside 0-1 are
        clamped: a body level placed above the crown or below the feet is a
        modelling error, not something to extrapolate through.
        """
        samples = self.widths_px
        clamped = min(1.0, max(0.0, height_fraction))
        position = clamped * (len(samples) - 1)

        lower = int(position)
        if lower >= len(samples) - 1:
            return samples[-1]

        weight = position - lower
        return samples[lower] * (1.0 - weight) + samples[lower + 1] * weight


class CaptureSubmission(BaseModel):
    """A complete capture: the subject's height and one or two views."""

    model_config = ConfigDict(frozen=True)

    height_cm: Centimetres = Field(
        description="The subject's standing height. The single calibration input."
    )
    body_type: BodyType = Field(
        default=BodyType.MALE,
        description=(
            "Which set of anatomical level positions and depth proportions to "
            "measure against. A scalar naming a set of modelling assumptions, "
            "like every other field here - it carries no image and nothing "
            "about this person beyond the answer they gave."
        ),
    )
    front: ViewCapture
    side: ViewCapture | None = Field(
        default=None,
        description=(
            "Optional. Without it, circumferences cannot be measured and are "
            "instead estimated from population depth-to-width proportions, at "
            "markedly lower confidence."
        ),
    )

    @model_validator(mode="after")
    def _check_views(self) -> CaptureSubmission:
        if self.front.view != "front":
            raise ValueError("the front capture must be labelled 'front'")
        if self.side is not None and self.side.view != "side":
            raise ValueError("the side capture must be labelled 'side'")
        return self
