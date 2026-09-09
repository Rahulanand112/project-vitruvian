"""University project report, formatted to match the supplied reference.

Format is copied from BCSE497J_Project_I_Report.pdf, measured rather than
guessed: A4, Times New Roman throughout, 72 pt (1 inch) margins, chapter
headings bold 14 centred, sub-headings bold 13 flush left, body 12 pt on
16 pt leading, page number centred 38 pt from the foot, roman front matter
and arabic body.
"""

from __future__ import annotations

import sys
from pathlib import Path

from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

FIGS = Path(sys.argv[1])
OUT = Path(sys.argv[2])

pdfmetrics.registerFont(TTFont("Times", "C:/Windows/Fonts/times.ttf"))
pdfmetrics.registerFont(TTFont("Times-Bold", "C:/Windows/Fonts/timesbd.ttf"))
pdfmetrics.registerFont(TTFont("Times-Italic", "C:/Windows/Fonts/timesi.ttf"))
pdfmetrics.registerFont(TTFont("Times-BoldItalic", "C:/Windows/Fonts/timesbi.ttf"))
pdfmetrics.registerFontFamily("Times", normal="Times", bold="Times-Bold",
                              italic="Times-Italic", boldItalic="Times-BoldItalic")

PAGE_W, PAGE_H = A4
MARGIN = 72

body = ParagraphStyle("body", fontName="Times", fontSize=12, leading=16,
                      alignment=TA_JUSTIFY, spaceAfter=6)
chapter = ParagraphStyle("chapter", fontName="Times-Bold", fontSize=14, leading=18,
                         alignment=TA_CENTER, spaceBefore=0, spaceAfter=14)
sub = ParagraphStyle("sub", fontName="Times-Bold", fontSize=13, leading=16,
                     spaceBefore=10, spaceAfter=6)
subsub = ParagraphStyle("subsub", fontName="Times-Bold", fontSize=12, leading=15,
                        spaceBefore=8, spaceAfter=4)
bullet = ParagraphStyle("bullet", parent=body, leftIndent=22, bulletIndent=8,
                        spaceAfter=4, alignment=TA_JUSTIFY)
caption = ParagraphStyle("caption", fontName="Times", fontSize=11, leading=14,
                         alignment=TA_CENTER, spaceBefore=6, spaceAfter=12)
cover_c = ParagraphStyle("cover_c", fontName="Times", fontSize=13, leading=22,
                         alignment=TA_CENTER)
cover_b = ParagraphStyle("cover_b", fontName="Times-Bold", fontSize=13, leading=22,
                         alignment=TA_CENTER)
cover_t = ParagraphStyle("cover_t", fontName="Times-Bold", fontSize=16, leading=27,
                         alignment=TA_CENTER)
cover_i = ParagraphStyle("cover_i", fontName="Times-Italic", fontSize=13, leading=22,
                         alignment=TA_CENTER)
ref = ParagraphStyle("ref", fontName="Times", fontSize=12, leading=15,
                     leftIndent=26, firstLineIndent=-26, spaceAfter=8,
                     alignment=TA_JUSTIFY)

# Front matter is the cover (unnumbered), the abstract (i) and the contents
# (ii); the body then restarts at 1, exactly as the reference report does.
# Driven from the physical page index rather than a flowable, because a
# flowable fires after the page furniture for that page has already been
# drawn, which numbered the first body page as though it were front matter.
FRONT_MATTER_PAGES = 3
ROMAN = ["i", "ii", "iii", "iv"]


def cover_page(canvas, doc):
    """The cover carries no page number."""


def numbered(canvas, doc):
    page = canvas.getPageNumber()
    canvas.saveState()
    canvas.setFont("Times", 11)
    if page <= FRONT_MATTER_PAGES:
        label = ROMAN[page - 2]
    else:
        label = str(page - FRONT_MATTER_PAGES)
    canvas.drawCentredString(PAGE_W / 2, 38, label)
    canvas.restoreState()


def fig(name, width_mm, cap):
    """A figure with the reference's centred 'Fig. N. Caption' style."""
    path = FIGS / f"{name}.png"
    from PIL import Image as PILImage
    w, h = PILImage.open(path).size
    width = width_mm * mm
    return [Image(str(path), width=width, height=width * h / w),
            Paragraph(cap, caption)]


def bullets(items):
    return [Paragraph(t, bullet, bulletText="\u2022") for t in items]


def table(rows, widths, *, header=True, size=11):
    style = [
        ("FONTNAME", (0, 0), (-1, -1), "Times"),
        ("FONTSIZE", (0, 0), (-1, -1), size),
        ("LEADING", (0, 0), (-1, -1), size + 3),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.5, "#000000"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if header:
        style.append(("FONTNAME", (0, 0), (-1, 0), "Times-Bold"))
    data = [[Paragraph(c, ParagraphStyle("c", fontName="Times", fontSize=size,
                                         leading=size + 3)) for c in row] for row in rows]
    if header:
        data[0] = [Paragraph(c, ParagraphStyle("h", fontName="Times-Bold", fontSize=size,
                                               leading=size + 3)) for c in rows[0]]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1 if header else 0)
    t.setStyle(TableStyle(style))
    return t


def _toc(rows):
    """Contents table, sized so the whole list fits on one page.

    Default table padding adds twelve points to every row, which pushed a
    thirty-three row contents list onto a second page and broke the front
    matter numbering.
    """
    data = [[Paragraph(c, ParagraphStyle(
        "t", fontName="Times-Bold" if i == 0 else "Times", fontSize=11.5, leading=14,
        alignment=TA_CENTER if j != 1 else 0))
        for j, c in enumerate(row)] for i, row in enumerate(rows)]
    t = Table(data, colWidths=[45, 330, 76])
    t.setStyle(TableStyle([
        ("TOPPADDING", (0, 0), (-1, -1), 1.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return t


# ---------------------------------------------------------------------------
story: list = []

# ---- Cover ---------------------------------------------------------------
story += [
    Spacer(1, 14),
    Paragraph("BCSE497J - Project-I", ParagraphStyle(
        "k", fontName="Times-Bold", fontSize=14, leading=20, alignment=TA_CENTER)),
    Spacer(1, 30),
    Paragraph("PROJECT VITRUVIAN: A MEASUREMENT-DRIVEN 3D BODY AND "
              "GARMENT MODEL FOR EXPLAINABLE CLOTHING FIT ANALYSIS", cover_t),
    Spacer(1, 30),
    Paragraph("23BCE0912", cover_b),
    Paragraph("RAHUL ANAND BHEEMAVARAPU", cover_b),
    Spacer(1, 6),
    Paragraph("23BCE0915", cover_b),
    Paragraph("VEEKSHITH GALI", cover_b),
    Spacer(1, 6),
    Paragraph("23BCE0262", cover_b),
    Paragraph("VISHNU VARDHAN BODDU", cover_b),
    Spacer(1, 34),
    Paragraph("Under the Supervision of", cover_c),
    Spacer(1, 8),
    Paragraph("DR. ANNY LEEMA A", cover_b),
    Paragraph("Associate Professor Sr.", cover_i),
    Spacer(1, 10),
    Paragraph("School of Computer Science and Engineering (SCOPE)", cover_c),
    Spacer(1, 18),
    Paragraph("B.Tech.", cover_b),
    Paragraph("in", cover_i),
    Paragraph("Computer Science and Engineering", cover_b),
    Spacer(1, 16),
    Paragraph("School of Computer Science and Engineering", cover_b),
    Spacer(1, 34),
    Paragraph("September 2026", cover_b),
    NextPageTemplate("numbered"),
    PageBreak(),
]

# ---- Abstract ------------------------------------------------------------
story += [
    Paragraph("ABSTRACT", chapter),
    Paragraph(
        "Clothing sold online is described by a size label, but a size label is not a "
        "measurement. The same nominal size differs materially between brands, and a "
        "shopper has no reliable way to know whether a garment will fit before it "
        "arrives. Existing size-recommendation services largely infer a size from the "
        "purchase and return history of other customers, which requires a large "
        "transaction record, does not transfer to an unseen brand, and cannot explain "
        "its own answer.", body),
    Paragraph(
        "This project proposes Project Vitruvian, a measurement-driven system that "
        "analyses garment fit geometrically rather than statistically. Body "
        "measurements are estimated from two photographs using pose estimation and "
        "silhouette segmentation executed entirely in the browser, so that no image is "
        "ever transmitted to a server. The measurements drive a stack of anatomical "
        "cross-sections modelled as asymmetric superelliptical outlines, from which a "
        "three-dimensional body surface is generated. A garment shell is constructed "
        "independently from the garment's own recorded dimensions, and the radial "
        "distance between the two surfaces is measured at every angle of every level "
        "to produce a clearance field.", body),
    Paragraph(
        "A normalised material model describes each fabric by its crosswise stretch, "
        "the proportion of that stretch available along its length, its recovery and "
        "its stiffness. Where a garment is measured smaller than the body, the shell "
        "is displaced outward as far as that material budget permits, so that a rigid "
        "woven and an elastane knit of identical dimensions produce visibly different "
        "geometry. Fit is scored per dimension against garment-class ease bands, "
        "aggregated with a critical-dimension veto, and reported together with the "
        "complete intermediate computation, so that every figure shown to the user is "
        "traceable to a measurement.", body),
    Paragraph(
        "The prototype implements the full chain from photograph to explained size "
        "recommendation, including cross-brand translation, and is verified by 299 "
        "automated tests with static type checking and linting enforced. The system "
        "has not yet been validated against tape measurements of real subjects or "
        "real garments; a validation framework computing error, bias, spread and "
        "size-agreement is implemented and reports that no such data has been "
        "collected. No accuracy figure is therefore claimed.", body),
    Spacer(1, 10),
    Paragraph("<b>Keywords:</b> garment fit; anthropometry; pose estimation; "
              "cross-section body model; superellipse; clearance field; explainable "
              "recommendation; size translation.", body),
    PageBreak(),
]

# ---- Table of contents ---------------------------------------------------
toc_rows = [
    ["Sl.No", "Contents", "Page No."],
    ["", "Abstract", "i"],
    ["1.", "INTRODUCTION", "1"],
    ["", "1.1 Background", "1"],
    ["", "1.2 Motivation", "1"],
    ["", "1.3 Scope of the Project", "2"],
    ["2.", "PROJECT DESCRIPTION AND GOALS", "3"],
    ["", "2.1 Literature Review", "3"],
    ["", "2.2 Research Gap", "4"],
    ["", "2.3 Objectives", "4"],
    ["", "2.4 Problem Statement", "5"],
    ["", "2.5 Project Plan", "5"],
    ["3.", "TECHNICAL SPECIFICATION", "6"],
    ["", "3.1 Requirements", "6"],
    ["", "3.1.1 Functional", "6"],
    ["", "3.1.2 Non-Functional", "7"],
    ["", "3.2 Feasibility Study", "7"],
    ["", "3.2.1 Technical Feasibility", "7"],
    ["", "3.2.2 Economic Feasibility", "8"],
    ["", "3.2.3 Social Feasibility", "8"],
    ["", "3.3 System Specification", "8"],
    ["", "3.3.1 Hardware Specification", "8"],
    ["", "3.3.2 Software Specification", "9"],
    ["4.", "DESIGN APPROACH AND DETAILS", "10"],
    ["", "4.1 System Architecture", "10"],
    ["", "4.2 Design", "11"],
    ["", "4.2.1 Data Flow Diagram", "11"],
    ["", "4.2.2 Use Case Diagram", "12"],
    ["", "4.2.3 Class Diagram", "13"],
    ["", "4.2.4 Sequence Diagram", "14"],
    ["", "4.3 Implementation Status and Verification", "15"],
    ["5.", "REFERENCES", "16"],
]
story += [
    Paragraph("TABLE OF CONTENTS", chapter),
    _toc(toc_rows),
    PageBreak(),
]

# ---- 1 Introduction ------------------------------------------------------
story += [Paragraph("1. INTRODUCTION", chapter), Paragraph("1.1 Background", sub)]
story += [
    Paragraph(
        "Clothing is sold under size labels that carry no fixed physical meaning. A "
        "garment marked medium by one brand may correspond to a chest circumference "
        "several centimetres different from a medium sold by another, because each "
        "brand cuts to its own block and to its own assumed customer. The label is a "
        "marketing convenience rather than a measurement, and the shopper is left to "
        "infer physical dimensions from a word.", body),
    Paragraph(
        "The consequence is visible in online retail return rates, where size and fit "
        "are consistently reported as the dominant reason for returning apparel. Each "
        "return carries a logistics cost, a processing cost, and an environmental cost, "
        "and the underlying cause is an information gap rather than a preference: the "
        "buyer could have decided correctly had the physical dimensions of the garment "
        "and of their own body been available and comparable.", body),
    Paragraph(
        "Two technical developments make a measurement-based alternative practical. "
        "Pose estimation and human segmentation models now run at interactive speed "
        "inside a web browser through WebAssembly, so a body can be measured from "
        "ordinary photographs without specialised hardware and without transmitting "
        "images. Separately, the relationship between a body measurement and a "
        "garment measurement is well understood in garment construction as ease, the "
        "difference between the two, and is documented per garment class. Combining "
        "the two allows fit to be computed rather than predicted from other people's "
        "purchase histories.", body),
    Paragraph("1.2 Motivation", sub),
    Paragraph(
        "Commercial size-recommendation services are predominantly collaborative: they "
        "infer a size for one shopper from the purchases and returns of shoppers judged "
        "similar. This approach has three structural weaknesses. It requires a large "
        "transaction history before it produces any answer, so it fails for a new brand "
        "or a new product. It transfers poorly across brands, because the historical "
        "signal is tied to specific garments. And it cannot explain itself: the output "
        "is a size label with no account of which body dimension drove the decision.", body),
    Paragraph(
        "A geometric approach has the opposite properties. It needs no purchase history, "
        "works on an unseen garment provided its dimensions are recorded, transfers "
        "across brands by construction because it compares centimetres rather than "
        "labels, and is explainable in full because every intermediate quantity is a "
        "measurement or a stated arithmetic step. The motivation for this project is to "
        "establish how far such an approach can be taken with commodity hardware, and "
        "to build the system in a way that never presents an estimate as a measurement.", body),
    Paragraph("1.3 Scope of the Project", sub),
    Paragraph(
        "This project covers men's upper-body garments, specifically woven shirts and "
        "knitted t-shirts. Within that scope the system implements: browser-side body "
        "capture from a front and a side photograph; measurement estimation with a "
        "per-measurement confidence and an editable value; a three-dimensional body "
        "model generated from those measurements; a garment model generated from "
        "catalogue dimensions; a normalised material model; material-aware garment "
        "deformation; measurement of the clearance between body and garment; a fit "
        "engine producing per-dimension and aggregate scores; size recommendation and "
        "cross-brand translation; and a complete computation trace rendered as the "
        "user-facing explanation.", body),
    Paragraph(
        "Explicitly outside the scope of this phase are women's and children's "
        "garments, trousers and other lower-body garments, photorealistic virtual "
        "try-on, cloth simulation of drape and gravity, learned parametric body models "
        "such as SMPL-X, and any claim of measured accuracy. Accuracy claims are "
        "excluded because no validation study against tape measurements has been "
        "carried out; the infrastructure to conduct and report one is implemented and "
        "described in Section 4.3.", body),
    PageBreak(),
]

# ---- 2 Project description and goals -------------------------------------
story += [
    Paragraph("2. PROJECT DESCRIPTION AND GOALS", chapter),
    Paragraph("2.1 Literature Review", sub),
    Paragraph(
        "Aslam et al. (2017) [1] demonstrated that body circumferences can be recovered "
        "from silhouette images by modelling each anatomical level as an ellipse whose "
        "semi-axes are taken from the frontal width and the lateral depth, establishing "
        "the two-view silhouette approach on which the measurement stage of this "
        "project is based.", body),
    Paragraph(
        "Loper et al. (2015) [2] introduced SMPL, a learned parametric human body model "
        "whose shape and pose are controlled by a small number of coefficients, and "
        "which has become the standard representation in three-dimensional human "
        "reconstruction. Pavlakos et al. (2019) [3] extended it to SMPL-X with "
        "articulated hands and an expressive face, and demonstrated fitting to a single "
        "image by optimisation.", body),
    Paragraph(
        "Bazarevsky et al. (2020) [4] presented BlazePose, an on-device pose estimation "
        "architecture producing 33 body landmarks in real time on mobile hardware; it "
        "is the model used, through the MediaPipe Tasks runtime, for the landmarking "
        "stage of this project.", body),
    Paragraph(
        "Han et al. (2018) [5] proposed VITON, an image-based virtual try-on network "
        "that synthesises an image of a person wearing a target garment. Subsequent "
        "work in this direction optimises visual realism of the synthesised image "
        "rather than the dimensional correctness of the fit, and does not produce a "
        "quantitative fit assessment.", body),
    Paragraph(
        "Liu et al. (2019) [6] surveyed three-dimensional garment simulation and "
        "virtual fitting, distinguishing physically based cloth simulation, which "
        "models drape and collision at significant computational cost, from geometric "
        "approaches that reason about the relationship between garment and body "
        "dimensions directly.", body),
    Paragraph(
        "Ashdown and DeLong (1995) [7] studied perceptual fit judgement across a range "
        "of garment eases, providing the empirical basis for treating fit as a range of "
        "acceptable ease rather than a single target value, and for the observation "
        "that a garment perceived as too tight is judged more harshly than one equally "
        "far into being too loose.", body),
    PageBreak(),
    Paragraph("2.2 Research Gap", sub),
    Paragraph(
        "The reviewed work divides into three groups that do not meet. Silhouette "
        "anthropometry recovers body measurements but stops there, producing no "
        "garment comparison. Learned body models such as SMPL-X produce a convincing "
        "three-dimensional body but replace a measured circumference with one regressed "
        "from a shape space, and carry a licence restricting use to non-commercial "
        "research. Image-based virtual try-on produces a persuasive picture without any "
        "quantitative statement about whether the garment fits, and cannot say which "
        "dimension is responsible when it does not.", body),
    Paragraph(
        "Commercial size recommendation, meanwhile, is collaborative rather than "
        "geometric, and is therefore unable to explain its output or to transfer to an "
        "unseen brand. The gap addressed by this project is a system in which one "
        "measured representation serves the measurement, the visualisation and the fit "
        "computation simultaneously, so that the picture shown to the user and the "
        "number reported to them are provably the same data.", body),
    Paragraph("2.3 Objectives", sub),
]
story += bullets([
    "Estimate upper-body measurements from a front and a side photograph using "
    "browser-resident pose estimation and segmentation, such that no image is "
    "transmitted to any server.",
    "Represent the body as a stack of anatomical cross-sections whose outlines are "
    "scaled so that the perimeter of each equals the girth it was derived from.",
    "Construct a three-dimensional garment shell from the garment's own recorded "
    "dimensions, including shoulder, sleeve, collar and body length.",
    "Model fabric with normalised, documented parameters for crosswise stretch, "
    "lengthwise stretch ratio, recovery and stiffness, without asserting physical "
    "constants that have not been measured.",
    "Displace the garment shell against the body according to that material model, "
    "so that garments of identical dimensions in different fabrics differ "
    "geometrically.",
    "Measure the clearance between body and garment surfaces at every angle of every "
    "level and classify it into named contact states.",
    "Produce a per-dimension and aggregate fit assessment, a recommended size, and a "
    "cross-brand size translation, each accompanied by the full computation trace.",
    "Implement a validation framework capable of reporting measurement error and "
    "size-recommendation agreement, and report honestly that no validation data has "
    "yet been collected.",
])
story += [
    PageBreak(),
    Paragraph("2.4 Problem Statement", sub),
    Paragraph(
        "Given two photographs of a subject and a catalogue of garments described by "
        "flat measurements and fabric properties, determine which size of a given "
        "garment best fits the subject, quantify how well it fits at each body region, "
        "and present the reasoning in terms the wearer can check. The system must not "
        "present an estimated quantity as a measured one, must not require the image "
        "to leave the client device, and must remain executable on commodity laptop "
        "hardware without a dedicated graphics processor.", body),
    Paragraph("2.5 Project Plan", sub),
    Paragraph(
        "The project was executed in the sequence shown in Fig. 1. Work proceeded from "
        "the measurement and fit foundations, through progressively richer geometric "
        "representation, to the material and validation layers. The final task, a "
        "measurement study using real garments and real subjects, is planned and not "
        "yet complete; it is shown separately in the figure for that reason.", body),
    Spacer(1, 6),
]
story += fig("fig1-gantt", 150, "Fig. 1. Project Plan Gantt Chart")
story += [PageBreak()]

# ---- 3 Technical specification -------------------------------------------
story += [
    Paragraph("3. TECHNICAL SPECIFICATION", chapter),
    Paragraph("3.1 Requirements", sub),
    Paragraph("3.1.1 Functional", subsub),
]
story += bullets([
    "Accept a front photograph and an optional side photograph from a camera or file, "
    "processed entirely within the browser.",
    "Detect 33 body landmarks and a body segmentation mask from each photograph.",
    "Derive silhouette widths and depths at normalised body heights, and isolate the "
    "torso from the arms in the segmentation mask.",
    "Calibrate the pixel-to-centimetre scale from the subject's stated height.",
    "Estimate chest, waist, hip, shoulder width, sleeve length, upper-arm girth and "
    "torso length, each with a computed confidence and a stated method.",
    "Permit the user to review and override any estimated measurement.",
    "Generate a three-dimensional body surface from the resulting measurements.",
    "Generate a garment shell from a catalogue entry, comprising torso, shoulder yoke, "
    "sleeves, collar and hem.",
    "Displace the garment shell against the body according to the fabric's stretch "
    "budget.",
    "Compute the radial clearance between body and garment at every sampled angle and "
    "classify it into contact states.",
    "Score each garment dimension against the ease band for its garment class and fit "
    "intent, and aggregate the scores with a critical-dimension veto.",
    "Recommend a size, and report why each rejected size was rejected.",
    "Translate a recommendation across brands using measurements rather than labels.",
    "Resolve a garment from a scanned barcode.",
    "Compare two sizes, and two different garments, side by side.",
    "Aggregate validation observations into error, bias, spread and size agreement.",
])
story += [
    PageBreak(),
    Paragraph("3.1.2 Non-Functional", subsub),
]
story += bullets([
    "No photograph shall be transmitted from the client device; only derived scalar "
    "quantities may cross the network boundary.",
    "No body measurement shall be persisted server-side.",
    "A complete fit analysis of one garment across all its sizes shall complete within "
    "200 ms on the reference hardware.",
    "The system shall execute without a CUDA-capable graphics processor.",
    "Every displayed measurement shall carry its provenance and confidence.",
    "No accuracy figure shall be reported unless supported by recorded observations.",
    "The domain layer shall contain no web-framework or database imports, so that it "
    "is testable in isolation.",
    "Static type checking in strict mode and linting shall pass without error on both "
    "the backend and the frontend.",
])
story += [
    Paragraph("3.2 Feasibility Study", sub),
    Paragraph("3.2.1 Technical Feasibility", subsub),
]
story += bullets([
    "Pose estimation and segmentation are provided by MediaPipe Tasks Vision compiled "
    "to WebAssembly, which executes in the browser on integrated graphics without a "
    "dedicated accelerator.",
    "The geometric computation is closed-form or numerically integrated arithmetic; "
    "the heaviest operation is superellipse sampling, which is cached and measured at "
    "well under a millisecond per outline.",
    "The complete software stack, comprising FastAPI, SQLAlchemy, SQLite, React and "
    "Three.js, is open source and imposes no proprietary platform dependency.",
    "Measured performance on the reference laptop is 19.1 ms median for a four-size "
    "fit analysis, confirming the 200 ms non-functional target with a wide margin.",
])
story += [
    Paragraph("3.2.2 Economic Feasibility", subsub),
    Paragraph(
        "The prototype requires no purchased hardware beyond a laptop and a camera "
        "already available to the developer, and no paid service. All dependencies are "
        "open-source and permissively licensed. The principal economic cost of moving "
        "beyond the prototype is the manual measurement of real garments: approximately "
        "ten minutes of tape work per size, which is the labour that converts the "
        "system's garment-data confidence from zero to a usable figure. The alternative "
        "of licensing a learned body model such as SMPL-X was evaluated and rejected, "
        "in part because its licence prohibits commercial use.", body),
    Paragraph("3.2.3 Social Feasibility", subsub),
    Paragraph(
        "Body images and body measurements are sensitive personal data. The system is "
        "designed so that photographs never leave the client device and no body "
        "measurement is persisted on the server, which removes the principal privacy "
        "objection to photograph-based measurement rather than mitigating it. The "
        "claim is structurally verifiable: the server's request schema has no field "
        "capable of carrying an image. Reduced return rates carry a corresponding "
        "environmental benefit, although the magnitude of that benefit is not claimed "
        "here because it has not been measured.", body),
    Paragraph("3.3 System Specification", sub),
    Paragraph("3.3.1 Hardware Specification", subsub),
    Spacer(1, 4),
    table([
        ["Component", "Specification"],
        ["Processor", "Intel Core i9-13900H, 14 cores / 20 threads"],
        ["Memory", "16 GB LPDDR5"],
        ["Graphics", "Intel Iris Xe integrated; no dedicated GPU, no CUDA"],
        ["Storage", "256 GB NVMe SSD"],
        ["Camera", "Any device camera or supplied image file"],
        ["Secondary platform", "Apple MacBook Air M4, 16 GB unified memory"],
    ], [45, 105]),
    PageBreak(),
    Paragraph("3.3.2 Software Specification", subsub),
    Spacer(1, 4),
    table([
        ["Layer", "Technology"],
        ["Frontend", "React 19, TypeScript 6 (strict), Vite 8, Tailwind CSS 4"],
        ["3D rendering", "Three.js 0.185 with React Three Fiber 9.7 and drei"],
        ["Client-side CV", "MediaPipe Tasks Vision (WebAssembly): Pose Landmarker "
                           "(Full) and Selfie Segmenter"],
        ["Client state", "zustand for profile state; TanStack Query for server state"],
        ["Backend", "Python 3.11, FastAPI 0.141, Pydantic 2.13"],
        ["Persistence", "SQLAlchemy 2.0 over SQLite"],
        ["Barcode", "@zxing/browser"],
        ["Testing", "pytest (backend), Vitest (frontend)"],
        ["Quality gates", "ruff, mypy in strict mode, oxlint, tsc --noEmit"],
        ["Environment", "Node 20+, Git; runs on Windows 11 and macOS"],
    ], [42, 108]),
    PageBreak(),
]

# ---- 4 Design ------------------------------------------------------------
story += [
    Paragraph("4. DESIGN APPROACH AND DETAILS", chapter),
    Paragraph("4.1 System Architecture", sub),
    Paragraph(
        "The system follows a layered architecture divided by a privacy boundary, shown "
        "in Fig. 2. Above the boundary, inside the browser, photographs are converted to "
        "landmarks, silhouette widths and quality metrics by MediaPipe models running as "
        "WebAssembly. Only these derived scalar quantities cross the boundary; the image "
        "itself never does, and the server's request schema contains no field able to "
        "accept one.", body),
    Paragraph(
        "Below the boundary, the FastAPI application separates a pure domain layer from "
        "the transport and persistence layers. The domain layer contains no framework "
        "imports, which allows the measurement model, the geometry and the fit engine to "
        "be tested from plain numbers. Within it, the measurement package performs scale "
        "calibration and girth estimation; the body-model package builds cross-sections, "
        "sampled surfaces, the garment shell and the deformation pass; the fit package "
        "computes ease, applies material relief, scores each dimension and aggregates "
        "with a veto; and the recommendation package ranks sizes and translates across "
        "brands.", body),
    Paragraph(
        "A single service module composes these into one pipeline. Both the endpoint "
        "that supplies the three-dimensional view and the endpoint that supplies the fit "
        "analysis call the same function, so the geometry behind the picture and the "
        "geometry behind the numbers are the same objects. An earlier design in which "
        "the two endpoints constructed their own body models produced a discrepancy of "
        "up to 0.45 cm on a deep-chested subject, which is visible at the precision the "
        "interface prints; the single pipeline removes that possibility by construction "
        "and a regression test asserts the two agree exactly.", body),
    Spacer(1, 4),
]
story += fig("fig2-architecture", 150, "Fig. 2. System Architecture")
story += [
    PageBreak(),
    Paragraph("4.2 Design", sub),
    Paragraph("4.2.1 Data Flow Diagram", subsub),
    Paragraph(
        "Fig. 3 presents a Level-1 Data Flow Diagram. The Wearer external entity supplies "
        "photographs to the capture process (1.0), which produces body measurements held "
        "only for the duration of the session (D1). The geometry process (2.0) reads "
        "those measurements together with garment dimensions drawn from the catalogue "
        "database (D3) and produces the body surface, the garment shell and the "
        "clearance field (D2). The fit process (3.0) scores the result and ranks the "
        "sizes, and the explanation process (4.0) renders the recommendation, the "
        "heatmap and the reasons back to the wearer.", body),
    Spacer(1, 4),
]
story += fig("fig3-dfd", 148, "Fig. 3. Data Flow Diagram")
story += [
    PageBreak(),
    Paragraph("4.2.2 Use Case Diagram", subsub),
    Paragraph(
        "Fig. 4 shows the primary actor, the Wearer, and the secondary actor, the "
        "Catalogue maintainer. The Wearer captures a body from photographs, reviews and "
        "corrects the resulting measurements, analyses fit for a garment, inspects the "
        "three-dimensional fit and heatmap, compares sizes and brands, and may record a "
        "validation observation. Analysing fit includes seeing the resulting "
        "three-dimensional view, since both are produced by the same pipeline. Scanning "
        "a barcode extends garment selection rather than replacing it. The Catalogue "
        "maintainer measures garments and enters them with their provenance.", body),
    Spacer(1, 4),
]
story += fig("fig4-usecase", 142, "Fig. 4. Use Case Diagram")
story += [
    PageBreak(),
    Paragraph("4.2.3 Class Diagram", subsub),
    Paragraph(
        "Fig. 5 shows the core entities. A Brand aggregates many Products; a Fabric is "
        "shared by many Products and carries the normalised material parameters. Each "
        "Product has many ProductSize records, each of which holds many "
        "GarmentMeasurement records, and each measurement carries its own provenance "
        "so that a value transcribed from a size chart is never confused with one taken "
        "with a tape. The BodyProfile and the SizeFitResult are drawn with dashed "
        "connectors because they are computed in memory and deliberately never "
        "persisted: body measurements are personal data, and the system's privacy "
        "position depends on not storing them.", body),
    Spacer(1, 4),
]
story += fig("fig5-class", 150, "Fig. 5. Class Diagram")
story += [
    PageBreak(),
    Paragraph("4.2.4 Sequence Diagram", subsub),
    Paragraph(
        "Fig. 6 traces one complete analysis. The Wearer supplies photographs to the "
        "browser, which runs pose estimation and segmentation locally and posts only the "
        "derived landmarks and widths to the measurement endpoint. The returned "
        "measurements, together with the cross-sections the capture measured, are posted "
        "to the fit endpoint, which invokes the geometry pipeline to build the body "
        "surface, the garment shell, the deformation and the clearance field before the "
        "fit engine scores them. The three-dimensional view is then requested from the "
        "surface endpoint, which returns the same geometry the fit analysis was computed "
        "against.", body),
    Spacer(1, 4),
]
story += fig("fig6-sequence", 150, "Fig. 6. Sequence Diagram")
story += [
    PageBreak(),
    Paragraph("4.3 Implementation Status and Verification", sub),
    Paragraph(
        "The design described above is implemented and executable. Verification is by "
        "automated test, static analysis and inspection of the running application; the "
        "figures below are the values recorded at the time of writing and are not "
        "estimates.", body),
    Spacer(1, 4),
    table([
        ["Verification", "Result"],
        ["Backend tests (pytest)", "268 passed"],
        ["Frontend tests (Vitest)", "31 passed"],
        ["Static type checking", "mypy strict, 51 source files, no issues; "
                                 "tsc --noEmit clean"],
        ["Linting", "ruff and oxlint, no findings"],
        ["Frontend build", "Succeeds"],
        ["API endpoints", "12, all exercised and returning 200"],
        ["Interface checks", "36 of 36 passed, with no console, page or network errors"],
        ["Fit analysis latency", "19.1 ms median, 21.3 ms at the 95th percentile"],
    ], [50, 100]),
    Spacer(1, 8),
    Paragraph(
        "Two limitations are stated explicitly because they bound what the above "
        "demonstrates. First, all 154 garment measurements currently in the catalogue "
        "are synthetic demonstration data, recorded with the provenance "
        "SYNTHETIC_DEMO; the system consequently reports a garment-data confidence of "
        "zero, which is the correct and intended behaviour rather than a defect. "
        "Second, no validation study has been conducted against tape measurements of "
        "real subjects. The validation framework is implemented and computes mean "
        "absolute error, bias, spread and size agreement, and requires at least five "
        "observations of a site before it will describe a figure as reportable; queried "
        "today it returns that the system's accuracy is unknown and that no figure "
        "should be quoted. Passing tests demonstrate that the system computes what it "
        "was designed to compute; they do not demonstrate that those computations "
        "correspond to reality, and no such claim is made.", body),
    PageBreak(),
]

# ---- 5 References --------------------------------------------------------
story += [
    Paragraph("5. REFERENCES", chapter),
    Paragraph("Journals", sub),
    Paragraph("[1] S. Aslam, F. Ahmad, and M. A. Iqbal, \u201cAutomatic measurement of "
              "anthropometric dimensions using frame sequences,\u201d <i>IET Computer "
              "Vision</i>, vol. 11, no. 6, pp. 431\u2013438, Sep. 2017.", ref),
    Paragraph("[2] M. Loper, N. Mahmood, J. Romero, G. Pons-Moll, and M. J. Black, "
              "\u201cSMPL: A Skinned Multi-Person Linear Model,\u201d <i>ACM "
              "Transactions on Graphics</i>, vol. 34, no. 6, pp. 1\u201316, Nov. 2015.", ref),
    Paragraph("[3] G. Pavlakos, V. Choutas, N. Ghorbani, T. Bolkart, A. A. A. Osman, "
              "D. Tzionas, and M. J. Black, \u201cExpressive Body Capture: 3D Hands, "
              "Face, and Body from a Single Image,\u201d in <i>Proc. IEEE/CVF Conf. on "
              "Computer Vision and Pattern Recognition (CVPR)</i>, 2019, "
              "pp. 10975\u201310985.", ref),
    Paragraph("[4] V. Bazarevsky, I. Grishchenko, K. Raveendran, T. Zhu, F. Zhang, and "
              "M. Grundmann, \u201cBlazePose: On-device Real-time Body Pose "
              "tracking,\u201d <i>arXiv preprint arXiv:2006.10204</i>, Jun. 2020.", ref),
    Paragraph("[5] X. Han, Z. Wu, Z. Wu, R. Yu, and L. S. Davis, \u201cVITON: An "
              "Image-based Virtual Try-on Network,\u201d in <i>Proc. IEEE/CVF Conf. on "
              "Computer Vision and Pattern Recognition (CVPR)</i>, 2018, "
              "pp. 7543\u20137552.", ref),
    Paragraph("[6] K. Liu, J. Zeng, P. Tao, J. Yang, and X. Wang, \u201cA review of "
              "the application of virtual fitting technology and 3D garment "
              "simulation,\u201d <i>International Journal of Clothing Science and "
              "Technology</i>, vol. 31, no. 2, 2019.", ref),
    Paragraph("[7] S. P. Ashdown and M. DeLong, \u201cPerception testing of apparel "
              "ease variation,\u201d <i>Applied Ergonomics</i>, vol. 26, no. 1, "
              "pp. 47\u201354, Feb. 1995.", ref),
    Paragraph("Standards", sub),
    Paragraph("[8] International Organization for Standardization, <i>ISO 8559-1:2017 "
              "Size designation of clothes \u2014 Part 1: Anthropometric definitions "
              "for body measurement</i>. Geneva: ISO, 2017.", ref),
]


class Report(BaseDocTemplate):
    def __init__(self, path):
        super().__init__(path, pagesize=A4,
                         leftMargin=MARGIN, rightMargin=MARGIN,
                         topMargin=MARGIN, bottomMargin=MARGIN,
                         title="Project Vitruvian - Project-I Report",
                         author="Rahul Anand Bheemavarapu, Veekshith Gali, Vishnu Vardhan Boddu")
        frame = Frame(MARGIN, MARGIN, PAGE_W - 2 * MARGIN, PAGE_H - 2 * MARGIN,
                      id="body", leftPadding=0, rightPadding=0,
                      topPadding=0, bottomPadding=0)
        self.addPageTemplates([
            PageTemplate(id="cover", frames=[frame], onPage=cover_page),
            PageTemplate(id="numbered", frames=[frame], onPage=numbered),
        ])


def run():
    Report(str(OUT)).build(story)


run()
print(f"wrote {OUT}")
