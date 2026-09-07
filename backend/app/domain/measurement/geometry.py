"""Geometric primitives for turning pixels into centimetres.

Two ideas do most of the work:

**Scale calibration.** The subject's known standing height, divided by their
height in pixels, gives centimetres per pixel. Every other length follows from
that one ratio, which is why the height the user types matters more than any
other input they give.

**Elliptical girth.** A body cross-section is approximated as an ellipse whose
width comes from the front view and whose depth comes from the side view. The
circumference is then the ellipse's perimeter. This is an established
photogrammetric technique - see Aslam et al., *Automatic measurement of
anthropometric dimensions using frontal and lateral silhouettes*, IET Computer
Vision 11(6), 2017 - and the ellipse model is reported there as the shape model
with the smallest mean absolute error against manual measurement.

It remains an approximation. A torso is not an ellipse: the back is flatter
than the front and the section is closer to a rounded rectangle at the waist.
The per-site shape coefficient below exists to absorb that difference, and is
the quantity a personal calibration would solve for.
"""

from __future__ import annotations

import math

MIN_PIXEL_HEIGHT = 50.0
"""Below this the subject occupies too little of the frame to measure from."""


class CalibrationError(ValueError):
    """The image cannot be converted to real-world units."""


def centimetres_per_pixel(height_cm: float, subject_pixel_height: float) -> float:
    """Scale factor from the subject's known height.

    Assumes the subject stands upright, square to the camera, fully in frame,
    and far enough away that perspective foreshortening is small. Those
    assumptions are checked separately and reported as capture quality; this
    function only does the arithmetic.
    """
    if height_cm <= 0:
        raise CalibrationError("height must be positive")
    if subject_pixel_height < MIN_PIXEL_HEIGHT:
        raise CalibrationError(
            f"subject is only {subject_pixel_height:.0f} px tall; "
            f"at least {MIN_PIXEL_HEIGHT:.0f} px is needed to measure reliably"
        )
    return height_cm / subject_pixel_height


def ellipse_perimeter(semi_major: float, semi_minor: float) -> float:
    """Perimeter of an ellipse, via Ramanujan's second approximation.

        P = pi * [ 3(a+b) - sqrt((3a+b)(a+3b)) ]

    Accurate to better than one part in 10^7 for the aspect ratios a human
    torso produces, which is far below the error in the inputs. There is no
    closed form for an ellipse perimeter, so an approximation is required;
    this one is chosen because its error is negligible relative to the
    measurement noise it is fed.
    """
    if semi_major < 0 or semi_minor < 0:
        raise ValueError("ellipse semi-axes must be non-negative")
    if semi_major == 0 and semi_minor == 0:
        return 0.0

    a, b = semi_major, semi_minor
    return math.pi * (3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b)))


def girth_from_width_and_depth(
    width_cm: float,
    depth_cm: float,
    shape_coefficient: float = 1.0,
) -> float:
    """Estimate a body circumference from a front width and a side depth.

    ``shape_coefficient`` scales the elliptical estimate to account for the
    cross-section not being a true ellipse. It defaults to 1.0 - the pure
    geometric result, with no fudge applied - so an uncalibrated system
    reports what the model actually says rather than a tuned number.
    """
    if width_cm <= 0 or depth_cm <= 0:
        raise ValueError("width and depth must be positive to form a cross-section")
    if shape_coefficient <= 0:
        raise ValueError("shape coefficient must be positive")

    return shape_coefficient * ellipse_perimeter(width_cm / 2.0, depth_cm / 2.0)


def solve_shape_coefficient(
    width_cm: float, depth_cm: float, measured_girth_cm: float
) -> float:
    """Recover the shape coefficient from one real tape measurement.

    This is the personal-calibration step: given a silhouette and the girth a
    tape actually reads, solve for the factor that reconciles them. The result
    can then be applied to that person's other cross-sections, which is a far
    better use of a single tape measurement than simply overwriting one value.
    """
    geometric = girth_from_width_and_depth(width_cm, depth_cm, shape_coefficient=1.0)
    if geometric <= 0:
        raise ValueError("cannot calibrate against a zero-perimeter cross-section")
    if measured_girth_cm <= 0:
        raise ValueError("measured girth must be positive")
    return measured_girth_cm / geometric


def distance_2d(ax: float, ay: float, bx: float, by: float) -> float:
    """Straight-line distance between two points."""
    return math.hypot(bx - ax, by - ay)


def polyline_length(points: list[tuple[float, float]]) -> float:
    """Total length along a sequence of points.

    Used for limb lengths, which bend: an arm's length is shoulder to elbow
    plus elbow to wrist, not shoulder to wrist in a straight line.
    """
    if len(points) < 2:
        return 0.0
    return sum(
        distance_2d(*points[index], *points[index + 1]) for index in range(len(points) - 1)
    )
