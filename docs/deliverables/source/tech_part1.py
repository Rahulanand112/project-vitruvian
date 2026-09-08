"""Sections 1-8 of the comprehensive technical document."""

from build_technical import *  # noqa: F403
from build_technical import (
    ACCENT, COL_W, Paragraph, PageBreak, Spacer, Table, TableStyle,
    NextPageTemplate, box, bullets, cap, chapter, code, eq, fig, h1, h2, para, table,
)


def build():
    story: list = []
    S = Spacer

    story += [S(1, 1), NextPageTemplate("main"), PageBreak()]

    # ---- Contents --------------------------------------------------------
    story += [
        Paragraph("Contents", h1), S(1, 2),
        Table([[""]], colWidths=[COL_W], rowHeights=[1.4],
              style=TableStyle([("BACKGROUND", (0, 0), (-1, -1), ACCENT)])),
        S(1, 12),
    ]
    contents = [
        ("1", "The problem, and why it is a geometry problem"),
        ("2", "System architecture and the single pipeline"),
        ("3", "Capture: measuring a body from two photographs"),
        ("4", "The cross-section body model"),
        ("5", "From cross-sections to a 3D surface"),
        ("6", "The garment: shell, panels and seams"),
        ("7", "The material model"),
        ("8", "Material-aware deformation"),
        ("9", "Body-garment interaction: clearance and contact"),
        ("10", "The fit engine"),
        ("11", "Recommendation, cross-brand translation and explanation"),
        ("12", "Data, provenance and the database"),
        ("13", "API surface"),
        ("14", "Testing, verification and performance"),
        ("15", "Validation: what is not yet known"),
        ("16", "Limitations and future research"),
    ]
    story += table([[n, t] for n, t in contents], [8, 92],
                   header=False, zebra=False, size=10.5)
    story += [PageBreak()]

    # ---- 1 ---------------------------------------------------------------
    story += chapter(1, "The problem, and why it is a geometry problem",
        "A size label is not a measurement. This section sets out why that is the "
        "root cause of apparel returns, why the dominant commercial response cannot "
        "fix it, and what changes if fit is computed from centimetres instead.")
    story += [
        Paragraph("1.1 What goes wrong", h2),
        para("A garment marked <i>medium</i> by one brand may be cut for a chest several "
             "centimetres different from a medium sold by another. Each brand drafts to "
             "its own block and its own assumed customer, and the label is a marketing "
             "convenience rather than a physical quantity. A shopper choosing online is "
             "therefore asked to infer dimensions from a word."),
        para("The visible consequence is the return. Size and fit are consistently the "
             "leading stated reason for returning clothing bought online. What makes this "
             "worth attacking is that it is an <i>information</i> failure rather than a "
             "preference failure: had the buyer known the garment's chest measurement and "
             "their own, they could have decided correctly without ever seeing it."),
        Paragraph("1.2 Why the usual fix does not fix it", h2),
        para("Commercial size advisors are predominantly collaborative. They infer a size "
             "for one shopper from the purchase and return behaviour of shoppers judged "
             "similar. This has three weaknesses, and they are structural rather than "
             "incidental:"),
    ]
    story += bullets([
        "<b>Cold start.</b> A new brand or a new product has no history, so there is "
        "nothing to infer from.",
        "<b>No transfer.</b> The signal is bound to specific garments. Knowing a shopper "
        "takes a medium in one brand says little about another whose block differs.",
        "<b>No explanation.</b> The output is a label. It cannot say which body dimension "
        "drove the decision, so the shopper cannot check the reasoning or correct a "
        "wrong input.",
    ])
    story += [
        Paragraph("1.3 The geometric alternative", h2),
        para("Garment construction already has the right concept. <b>Ease</b> is the "
             "difference between a garment's measurement and the body measurement it "
             "corresponds to, and the ease appropriate to a garment is known per garment "
             "class: a tailored shirt is cut with less chest ease than a relaxed "
             "overshirt, and both are documented. If both quantities are in centimetres, "
             "fit becomes arithmetic."),
        para("That reframing gives the opposite properties to the collaborative approach. "
             "It needs no purchase history. It works on an unseen garment provided its "
             "dimensions are recorded. It transfers across brands by construction, "
             "because it compares centimetres and never labels. And it is explainable in "
             "full, because every intermediate value is either a measurement or a stated "
             "arithmetic step."),
    ]
    story += box("The claim this project actually makes",
        "Vitruvian does not claim to reconstruct a person. It claims that a small number "
        "of measured girths, used honestly, can drive a body representation, a garment "
        "representation and a fit calculation <i>simultaneously</i> — and that "
        "because all three read the same numbers, the picture on screen and the figure in "
        "the report cannot disagree. That single property is what the rest of this "
        "document is about.")
    story += [PageBreak()]

    # ---- 2 ---------------------------------------------------------------
    story += chapter(2, "System architecture and the single pipeline",
        "Two boundaries define this system: a privacy boundary the image never "
        "crosses, and a purity boundary the framework never crosses. A third property "
        "— one geometry pipeline serving both the picture and the numbers — "
        "was learned the hard way and is now enforced by test.")
    story += [fig("fig2-architecture", 168,
                  "Figure 2.1 — System architecture. Photographs are reduced to "
                  "scalars inside the browser; only those cross the network boundary.")]
    story += [
        Paragraph("2.1 The privacy boundary", h2),
        para("Pose estimation and segmentation run in the browser as WebAssembly. What "
             "leaves the client is a list of landmark coordinates, silhouette widths at "
             "normalised heights, the stated height, and quality metrics. The photograph "
             "does not leave, and this is verifiable rather than promised: the server's "
             "request schema has no field capable of carrying an image, so one cannot be "
             "uploaded even by mistake."),
        para("Nothing about the body is persisted server-side either. A profile arrives, "
             "is analysed, and is gone when the request ends. The database holds "
             "garments, not people."),
        Paragraph("2.2 The purity boundary", h2),
        para("<font face='Mono' size='9'>app/domain/</font> contains no FastAPI and no "
             "SQLAlchemy imports. The measurement model, the geometry and the fit engine "
             "are pure functions over plain data, which is why they can be tested from a "
             "dictionary of numbers rather than through HTTP. Transport and persistence "
             "sit outside it and depend inward."),
        Paragraph("2.3 One pipeline, not two", h2),
        para("The endpoint that draws the 3D view and the endpoint that reports the fit "
             "both call <font face='Mono' size='9'>services/geometry.dressed_body()</font>. "
             "They did not always. In an earlier build each constructed its own body "
             "model: the surface route honoured the cross-sections a photograph had "
             "measured, while the fit route rebuilt the body from population depth "
             "proportions and ignored them."),
    ]
    story += box("A 0.45 cm disagreement, and why it mattered",
        "On an average subject the two routes differed by 0.03 cm — invisible. On a "
        "barrel-chested subject they differed by <b>0.45 cm</b>, which is visible at the "
        "one decimal place the interface prints. The system's headline claim is that the "
        "picture and the numbers cannot disagree, so a discrepancy of any size was a "
        "defect in the claim rather than in the arithmetic. There is now one constructor "
        "and one pipeline, and a regression test asserts the two routes return "
        "<i>identical</i> clearance — not close, identical — with a second test "
        "proving the measured sections actually change the answer, so the two cannot pass "
        "by both being wrong.", tone="warn")
    story += [fig("fig-chain", 172,
                  "Figure 2.2 — The computation chain. Every stage reads the stage "
                  "before it; nothing is recomputed independently.")]
    story += [PageBreak()]

    # ---- 3 ---------------------------------------------------------------
    story += chapter(3, "Capture: measuring a body from two photographs",
        "What the camera gives is pixels. What the fit engine needs is centimetres. "
        "This section covers the conversion, and the several places it can go wrong.")
    story += [fig("fig-cv", 165, "Figure 3.1 — The client-side capture pipeline.")]
    story += [
        Paragraph("3.1 Inputs and models", h2),
        para("Two photographs: a front view, and optionally a side view. Two models, both "
             "MediaPipe Tasks Vision compiled to WebAssembly and served from the "
             "application itself: the Pose Landmarker (Full), giving 33 body landmarks "
             "with per-landmark visibility, and the Selfie Segmenter, giving a body mask."),
        para("Without the side view the system still produces measurements, but depth "
             "must be assumed from population proportions rather than observed. The "
             "confidence drops accordingly and the method string records that the depth "
             "was assumed — the interface never presents the two cases as equivalent."),
        Paragraph("3.2 Scale calibration", h2),
        para("One input sets the scale: the subject's stated height. The pixel span from "
             "the topmost to the bottommost body pixel gives the conversion."),
        Paragraph("s = H<sub>cm</sub> / P<sub>px</sub>", eq),
        para("where <i>H</i> is stated height in centimetres and <i>P</i> the subject's "
             "vertical pixel span. A subject occupying too small a fraction of the frame "
             "is rejected rather than measured badly, because the per-pixel error then "
             "dominates."),
        Paragraph("3.3 Torso isolation", h2),
        para("A naive silhouette width at chest height measures the arms as well as the "
             "chest. The extraction therefore measures the <b>foreground run containing "
             "the body midline</b> rather than the full extent of the mask at that row. "
             "Where the arm is separated from the torso by a gap of background, the run "
             "stops at the gap and the arm is excluded."),
    ]
    story += box("Failure found by testing, not by reasoning",
        "An early version computed pose tilt as "
        "<font face='Mono' size='9'>atan2(dy, dx)</font>. When the shoulder line ran "
        "right-to-left, <i>dx</i> was negative and the angle came out near 180°, so "
        "every well-posed capture was flagged as badly tilted. The fix — "
        "<font face='Mono' size='9'>atan2(|dy|, |dx|)</font> — is trivial; the "
        "lesson is that quality metrics need adversarial tests as much as the "
        "measurements do.", tone="warn")
    story += [
        Paragraph("3.4 Girth from width and depth", h2),
        para("A body level is modelled as an ellipse whose semi-axes are half the frontal "
             "width and half the lateral depth. Its perimeter uses Ramanujan's second "
             "approximation, accurate to better than one part in a million over the "
             "eccentricity range a human trunk occupies:"),
        Paragraph("P ≈ π [ 3(a+b) − √((3a+b)(a+3b)) ]", eq),
        para("with <i>a</i> the semi-width and <i>b</i> the semi-depth, both in "
             "centimetres. A shape coefficient then corrects for the fact that a real "
             "trunk is not an ellipse; it defaults to 1.0 and is adjusted by tape "
             "calibration when the user supplies one."),
        Paragraph("3.5 Confidence", h2),
        para("Every measurement carries a confidence in [0, 1] computed from observable "
             "quantities: landmark visibility, pose squareness, framing, and whether a "
             "side view was available. These are combined as a <b>weighted geometric "
             "mean</b>, not an arithmetic one."),
    ]
    story += box("Why the geometric mean",
        "With an arithmetic mean, one component at 0.3 alongside three at 0.95 still "
        "averages to about 0.79, and the interface would have reported a confident "
        "measurement resting on an unreliable input. A geometric mean is dominated by its "
        "weakest term, which is the correct behaviour when the components are "
        "load-bearing rather than interchangeable: if the landmarks are unreliable, "
        "nothing downstream can be trusted regardless of how well the subject was framed.")
    story += [
        Paragraph("3.6 What is deliberately not measured", h2),
        para("Neck girth is <b>not</b> estimated from the silhouette. An earlier version "
             "did, and produced values roughly 10 cm too large, because the neck's "
             "silhouette width at that height includes the jaw and the trapezius. Rather "
             "than apply a correction factor with nothing behind it, the estimate was "
             "removed: the neck is a value the user enters, or the collar dimension is "
             "simply not scored."),
        PageBreak(),
    ]

    # ---- 4 ---------------------------------------------------------------
    story += chapter(4, "The cross-section body model",
        "One representation serving measurement, visualisation and fit at once. This "
        "section defines it and states the invariant that keeps it honest.")
    story += [
        Paragraph("4.1 The stack", h2),
        para("The body is a stack of horizontal cross-sections, each with a height as a "
             "fraction of stature, a width, a depth and a girth. Four levels are measured "
             "(neck, chest, waist, hip); three are derived (shoulder, underbust, "
             "abdomen); the rest are interpolated purely so the lofted surface has "
             "something to follow."),
    ]
    story += table([
        ["Level", "Height frac.", "Origin", "Source of girth"],
        ["Neck", "0.145", "measured", "User-entered; not estimated from silhouette"],
        ["Shoulder", "0.190", "derived", "Shoulder-width measurement; depth 86% of chest"],
        ["Chest", "0.240", "measured", "Silhouette width and depth"],
        ["Underbust", "0.295", "derived", "Interpolated chest→waist"],
        ["Waist", "0.380", "measured", "Silhouette width and depth"],
        ["Abdomen", "0.435", "derived", "Interpolated waist→hip"],
        ["Hip", "0.500", "measured", "Silhouette width and depth"],
    ], [17, 15, 16, 52])
    story += [
        Paragraph("4.2 Section shape: superellipses", h2),
        para("A trunk is not an ellipse. Its sides are flatter, and a waist is closer to "
             "a rounded rectangle. Each level is therefore a <b>superellipse</b>:"),
        Paragraph("|x/a|<sup>n</sup> + |z/b|<sup>n</sup> = 1", eq),
        para("with <i>n</i> = 2 recovering the ellipse and higher <i>n</i> flattening the "
             "sides. Sections are additionally <b>front/back asymmetric</b>: a "
             "<i>front_ratio</i> splits the depth about the body axis, so a chest can "
             "project further forward than the back projects behind. Front and back are "
             "sampled as two half-superellipses sharing a width."),
    ]
    story += table([
        ["Level", "n", "front_ratio", "Reasoning"],
        ["Neck", "2.00", "0.50", "Close to circular; an ellipse already fits"],
        ["Shoulder", "2.50", "0.50", "Broad and flat across"],
        ["Chest", "2.30", "0.56", "Projects forward; the back is comparatively flat"],
        ["Underbust", "2.35", "0.54", "Narrower, less forward projection"],
        ["Waist", "2.50", "0.52", "The flattest-sided trunk section"],
        ["Abdomen", "2.20", "0.58", "Carries volume forward"],
        ["Hip", "2.20", "0.47", "Rounded, biased backwards"],
    ], [14, 8, 14, 64])
    story += box("The measurability invariant",
        "A superellipse has no closed-form perimeter, so it is integrated numerically "
        "over 720 samples and then <b>scaled until its perimeter equals the measured "
        "girth</b>. This is the constraint the whole system rests on: the shape "
        "parameters decide what a section <i>looks like</i>; they never decide how "
        "<i>big</i> it is. A chest measured at 100 cm renders as an outline of perimeter "
        "100 cm whatever the exponents say. That is what allowed the representation to be "
        "sharpened repeatedly without revalidating a single fit result.")
    story += [
        Paragraph("4.3 The derived levels", h2),
        para("The abdomen and underbust add <b>no girth the system did not already "
             "have</b> — each perimeter is the plain interpolation between the "
             "measured levels either side. Deliberately no bulge factor is applied: how "
             "far a given abdomen exceeds the waist-to-hip line is exactly what a "
             "measurement would have told us, and nothing measures it."),
        para("What they contribute is <i>shape</i>. The same interpolated perimeter is "
             "redistributed through a forward-biased profile, so on the reference body "
             "the trunk projects 2.2 cm further forward at the abdomen than a straight "
             "waist-to-hip run would — visible in the clearance field at the front "
             "of a shirt."),
        PageBreak(),
    ]

    # ---- 5 ---------------------------------------------------------------
    story += chapter(5, "From cross-sections to a 3D surface",
        "Lofting the outlines, and two rendering defects that were only visible by "
        "looking.")
    story += [
        Paragraph("5.1 Lofting", h2),
        para("Each ring is sampled at 64 angles. The renderer lofts the outlines the "
             "backend produced rather than recomputing its own, which matters for more "
             "than tidiness: the shape on screen is exactly the shape the clearance was "
             "measured against, so the heatmap and the geometry cannot disagree."),
        Paragraph("5.2 Interpolation between rings", h2),
        para("The frontend inserts rings between the backend's for smoothness. The first "
             "implementation eased each segment with <i>smootherstep</i>, which has zero "
             "derivative at <b>both</b> ends — so the surface flattened at every "
             "control ring and steepened between them, rendering a horizontal terrace at "
             "each ring."),
    ]
    story += box("Measured, not guessed",
        "The terracing was worst across the shoulders, where the body widens from a 13 cm "
        "neck to a 46 cm shoulder in about 8 cm of height. Replacing smootherstep with a "
        "<b>centripetal Catmull-Rom</b> spline — continuous in slope <i>through</i> "
        "its control points — took slope uniformity on that segment from <b>14× "
        "to 4.3×</b>. The centripetal parameterisation is used rather than the "
        "uniform one because uniform Catmull-Rom overshoots on unevenly spaced controls, "
        "and this stack is exactly that; an overshoot would draw a body wider than any "
        "measurement supports. Tests assert both no-overshoot and no-terracing, and that "
        "every original ring survives byte-identical.", tone="warn")
    story += [
        Paragraph("5.3 Limbs", h2),
        para("Arms and legs are tapered tubes through a few radii rather than uniform "
             "capsules. The bicep radius comes from the <b>measured</b> upper-arm girth; "
             "the taper towards wrist and ankle is a stated proportion, because nothing "
             "in this system measures a wrist. An earlier version sized the arm as a "
             "fraction of chest width while the fit engine scored the real arm "
             "measurement — so a sleeve built to the measurement looked baggy on an "
             "arm that was never that size."),
        PageBreak(),
    ]
    return story
