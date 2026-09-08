"""Diagrams for the Vitruvian deliverables.

Drawn with matplotlib so they are vector-crisp at print size and share one
visual language: thin rules, Times lettering, no colour beyond a restrained
accent. Every box corresponds to something that exists in the repository.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 9,
    "axes.linewidth": 0.6,
})

INK = "#1a1a1a"
LINE = "#444444"
FILL = "#f4f6f8"
ACCENT = "#1f4e79"
ACCENT_FILL = "#e8eff6"
MUTED = "#6b7683"

NL = chr(10)  # newline for multi-line labels, kept explicit


def canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, *, fill=FILL, edge=LINE, size=8.5, bold=False, radius=1.2):
    ax.add_patch(mpatches.FancyBboxPatch(
        (x, y), w, h, boxstyle=f"round,pad=0,rounding_size={radius}",
        linewidth=0.8, edgecolor=edge, facecolor=fill, zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=size, color=INK, zorder=3,
            fontweight="bold" if bold else "normal", linespacing=1.35)


def band(ax, x, y, w, h, title, *, fill="#ffffff", edge="#c9d1d9"):
    ax.add_patch(mpatches.FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0,rounding_size=1.2",
        linewidth=0.8, edgecolor=edge, facecolor=fill, zorder=1, linestyle="--"))
    ax.text(x + 1.6, y + h - 2.4, title, ha="left", va="center",
            fontsize=8, color=MUTED, style="italic", zorder=3)


def arrow(ax, x1, y1, x2, y2, *, label=None, style="-|>", colour=LINE, dashed=False):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), zorder=4,
                arrowprops=dict(arrowstyle=style, color=colour, linewidth=0.8,
                                shrinkA=0, shrinkB=0,
                                linestyle="--" if dashed else "-"))
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 1.6, label, ha="center", va="bottom",
                fontsize=7.2, color=MUTED, zorder=5)


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=260, bbox_inches="tight",
                facecolor="white", pad_inches=0.06)
    plt.close(fig)
    print(f"  {name}")


# ---------------------------------------------------------------------------
# Fig 1 — Project plan (Gantt)
# ---------------------------------------------------------------------------
def gantt():
    tasks = [
        ("Requirements and discovery", 0, 1),
        ("Measurement model and fit engine", 1, 3),
        ("Client-side CV pipeline", 2, 2),
        ("Cross-section body model", 3, 2),
        ("Superelliptical surfaces, clearance field", 4, 2),
        ("Garment shell: yoke, sleeves, collar, hem", 5, 2),
        ("Material model and deformation", 6, 2),
        ("Contact states and regional fit", 7, 2),
        ("Validation framework", 8, 1),
        ("Documentation and evaluation", 8, 2),
        ("Real-garment measurement study", 10, 2),
    ]
    fig, ax = plt.subplots(figsize=(7.4, 3.5))
    for i, (name, start, span) in enumerate(reversed(tasks)):
        y = i
        planned = start + span > 10
        ax.barh(y, span, left=start, height=0.55,
                color="#ffffff" if planned else ACCENT_FILL,
                edgecolor=ACCENT if not planned else MUTED,
                linewidth=0.9, hatch="///" if planned else None, zorder=3)
        ax.text(start + span + 0.14, y, name, va="center", ha="left", fontsize=8.2, color=INK)

    ax.set_yticks([])
    ax.set_xlim(0, 23)
    ax.set_xticks(range(0, 13))
    ax.set_xticklabels([f"W{i}" for i in range(0, 13)], fontsize=7.5)
    ax.set_xlabel("Project week", fontsize=8.5)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_linewidth(0.6)
    ax.grid(axis="x", linewidth=0.35, color="#dddddd", zorder=0)
    ax.legend(handles=[
        mpatches.Patch(facecolor=ACCENT_FILL, edgecolor=ACCENT, label="Completed"),
        mpatches.Patch(facecolor="white", edgecolor=MUTED, hatch="///", label="Planned"),
    ], loc="upper right", fontsize=7.5, frameon=False,
       bbox_to_anchor=(1.0, 1.06), ncol=2)
    save(fig, "fig1-gantt")


# ---------------------------------------------------------------------------
# Fig 2 — System architecture
# ---------------------------------------------------------------------------
def architecture():
    fig, ax = canvas(9.2, 6.4)

    band(ax, 2, 70, 96, 27, "BROWSER  —  images never leave this boundary")
    box(ax, 5, 84, 20, 9, "Camera / file\ninput", size=8)
    box(ax, 28, 84, 22, 9, "MediaPipe Pose\nLandmarker (WASM)", size=8)
    box(ax, 53, 84, 22, 9, "MediaPipe\nsegmentation", size=8)
    box(ax, 78, 84, 17, 9, "Silhouette\nwidths", size=8)
    box(ax, 5, 72.5, 43, 9, "React 19 + TypeScript UI\nzustand · TanStack Query", size=8)
    box(ax, 52, 72.5, 43, 9, "React Three Fiber renderer\nbody · garment · seams · heatmap",
        size=8)
    arrow(ax, 25, 88.5, 28, 88.5)
    arrow(ax, 50, 88.5, 53, 88.5)
    arrow(ax, 75, 88.5, 78, 88.5)

    ax.plot([2, 98], [66.0, 66.0], color=ACCENT, linewidth=1.0,
            linestyle=(0, (4, 3)), zorder=1)
    ax.text(50, 67.4, "only derived scalars cross this boundary  ·  no image is ever uploaded",
            ha="center", fontsize=7.6, color=ACCENT, style="italic")
    # Labels sit beside the arrows rather than centred on them; centred, they
    # printed straight through the boundary rule.
    arrow(ax, 26, 72.5, 26, 58.5)
    ax.text(28, 62.0, "landmarks, widths,\nheight, quality", ha="left", va="center",
            fontsize=7.2, color=MUTED, linespacing=1.3)
    arrow(ax, 74, 58.5, 74, 72.5, colour=ACCENT)
    ax.text(72, 62.0, "surfaces, clearance,\nfit trace", ha="right", va="center",
            fontsize=7.2, color=MUTED, linespacing=1.3)

    band(ax, 2, 19, 96, 39, "FASTAPI  —  app/domain contains no framework imports")
    box(ax, 5, 46, 20, 9, "measurement/\ncalibration, girth", size=8)
    box(ax, 27, 46, 20, 9, "bodymodel/\ncross-sections", size=8)
    box(ax, 49, 46, 22, 9, "bodymodel/surface\noutlines, clearance", size=8)
    box(ax, 73, 46, 22, 9, "bodymodel/\ngarment_shell", size=8)

    box(ax, 5, 33, 20, 9, "bodymodel/\ndeformation", size=8)
    box(ax, 27, 33, 20, 9, "fit/\nease, scoring, veto", size=8)
    box(ax, 49, 33, 22, 9, "recommendation\ncross-brand", size=8)
    box(ax, 73, 33, 22, 9, "validation\nerror metrics", size=8)

    box(ax, 5, 22, 90, 8, "services/geometry.py  —  the single pipeline both routes call",
        fill=ACCENT_FILL, edge=ACCENT, size=8.4, bold=True)

    box(ax, 30, 8, 40, 8, "SQLite via SQLAlchemy 2.0\nbrands · products · sizes · measurements · fabrics", size=8)
    arrow(ax, 50, 22, 50, 16)

    save(fig, "fig2-architecture")


# ---------------------------------------------------------------------------
# Fig 3 — Data flow diagram (Level 1)
# ---------------------------------------------------------------------------
def dfd():
    fig, ax = canvas(9.4, 6.0)

    def entity(x, y, w, h, text):
        ax.add_patch(mpatches.Rectangle((x, y), w, h, linewidth=1.0,
                                        edgecolor=INK, facecolor="white", zorder=2))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8.4, zorder=3)

    def process(x, y, r, num, text):
        ax.add_patch(mpatches.Ellipse((x, y), r * 2.5, r * 2.0, linewidth=0.9,
                                      edgecolor=ACCENT, facecolor=ACCENT_FILL, zorder=2))
        ax.text(x, y + r * 0.48, num, ha="center", va="center", fontsize=8.2,
                color=ACCENT, fontweight="bold", zorder=3)
        ax.text(x, y - r * 0.24, text, ha="center", va="center", fontsize=7.6,
                zorder=3, linespacing=1.3)

    def store(x, y, w, label, name):
        ax.add_patch(mpatches.Rectangle((x, y), w, 5.6, linewidth=0.9,
                                        edgecolor=LINE, facecolor=FILL, zorder=2))
        ax.plot([x + 5.5, x + 5.5], [y, y + 5.6], color=LINE, linewidth=0.9, zorder=3)
        ax.text(x + 2.75, y + 2.8, label, ha="center", va="center", fontsize=7.4, zorder=3)
        ax.text(x + 5.5 + (w - 5.5) / 2, y + 2.8, name, ha="center", va="center",
                fontsize=7.4, zorder=3)

    def tag(x, y, text, ha="center"):
        ax.text(x, y, text, ha=ha, va="center", fontsize=7.0, color=MUTED, zorder=6)

    entity(2, 76, 16, 8, "Wearer")
    entity(2, 30, 16, 9, "Garment" + NL + "catalogue")

    process(37, 80, 9.0, "1.0", "Capture and" + NL + "measure body")
    process(37, 46, 9.0, "2.0", "Build body and" + NL + "garment geometry")
    process(76, 76, 9.0, "3.0", "Analyse fit and" + NL + "rank sizes")
    process(76, 32, 9.0, "4.0", "Explain and" + NL + "visualise")

    store(24, 62, 26, "D1", "Body profile (in-session)")
    store(60, 54, 32, "D2", "Clearance and deformation")
    store(2, 6, 32, "D3", "Catalogue database")

    arrow(ax, 18, 80, 25, 80)
    tag(21.5, 82.2, "photographs")

    arrow(ax, 37, 71, 37, 67.6)
    tag(38.5, 69.3, "measurements", ha="left")

    arrow(ax, 37, 62, 37, 55)
    arrow(ax, 18, 36, 27, 42)
    tag(20.5, 40.5, "dimensions", ha="left")

    arrow(ax, 48, 50, 65, 70)
    tag(54.5, 62.0, "surfaces", ha="left")

    arrow(ax, 76, 67, 76, 59.6)
    tag(77.5, 63.3, "clearance", ha="left")

    arrow(ax, 76, 54, 76, 41)
    tag(77.5, 47.5, "fit trace", ha="left")

    arrow(ax, 65, 30, 19, 32)
    tag(44, 34.0, "size, reasons and heatmap")

    arrow(ax, 20, 9, 33, 38)
    tag(29.5, 20.0, "garment" + NL + "measurements", ha="left")

    save(fig, "fig3-dfd")


# ---------------------------------------------------------------------------
# Fig 4 — Use case diagram
# ---------------------------------------------------------------------------
def use_case():
    fig, ax = canvas(8.6, 5.8)

    def actor(x, y, name):
        ax.add_patch(mpatches.Circle((x, y + 7), 1.8, fill=False, linewidth=0.9, edgecolor=INK))
        ax.plot([x, x], [y + 5.2, y + 1.4], color=INK, linewidth=0.9)
        ax.plot([x - 2.6, x + 2.6], [y + 4.0, y + 4.0], color=INK, linewidth=0.9)
        ax.plot([x, x - 2.2], [y + 1.4, y - 2.2], color=INK, linewidth=0.9)
        ax.plot([x, x + 2.2], [y + 1.4, y - 2.2], color=INK, linewidth=0.9)
        ax.text(x, y - 6.4, name, ha="center", va="top", fontsize=8.2, linespacing=1.3)

    def usecase(x, y, w, text):
        ax.add_patch(mpatches.Ellipse((x, y), w, 9, linewidth=0.85,
                                      edgecolor=ACCENT, facecolor="white", zorder=2))
        ax.text(x, y, text, ha="center", va="center", fontsize=7.6, zorder=3)

    ax.add_patch(mpatches.Rectangle((22, 6), 58, 88, linewidth=0.8,
                                    edgecolor=LINE, facecolor="none", linestyle="-"))
    ax.text(51, 90.5, "Project Vitruvian", ha="center", fontsize=8.6, style="italic", color=MUTED)

    actor(10, 55, "Wearer")
    actor(91, 46, "Catalogue" + NL + "maintainer")

    usecase(43, 80, 34, "Capture body from photographs")
    usecase(43, 66, 34, "Review and correct measurements")
    usecase(43, 52, 34, "Analyse fit for a garment")
    usecase(43, 38, 34, "See the 3D fit and heatmap")
    usecase(43, 24, 34, "Compare sizes and brands")
    usecase(43, 12, 34, "Record a validation observation")
    usecase(70, 66, 22, "Scan a barcode")
    usecase(70, 24, 22, "Measure a garment")

    for y in (80, 66, 52, 38, 24, 12):
        arrow(ax, 13.5, 55, 26, y, style="-")
    arrow(ax, 87.5, 46, 81, 26, style="-")
    arrow(ax, 87.5, 46, 81, 64, style="-")

    # Relationship labels sit clear of the ellipses they connect.
    arrow(ax, 43, 47.5, 43, 42.5, style="-|>", dashed=True)
    ax.text(44.5, 45, "«include»", fontsize=6.9, color=MUTED, ha="left")
    arrow(ax, 62, 63, 52, 57, style="-|>", dashed=True)
    ax.text(57.5, 61.5, "«extend»", fontsize=6.9, color=MUTED, ha="left")

    save(fig, "fig4-usecase")


# ---------------------------------------------------------------------------
# Fig 5 — Class diagram
# ---------------------------------------------------------------------------
def class_diagram():
    fig, ax = canvas(9.6, 7.0)

    ROW = 5.2          # generous enough that no attribute is clipped
    HEAD = 6.4

    def cls(x, y, w, name, attrs):
        """Draw a class box upward from its bottom-left corner."""
        h = HEAD + ROW * len(attrs) + 1.6
        ax.add_patch(mpatches.Rectangle((x, y), w, h, linewidth=0.9,
                                        edgecolor=LINE, facecolor="white", zorder=2))
        ax.add_patch(mpatches.Rectangle((x, y + h - HEAD), w, HEAD, linewidth=0.9,
                                        edgecolor=LINE, facecolor=ACCENT_FILL, zorder=3))
        ax.text(x + w / 2, y + h - HEAD / 2, name, ha="center", va="center",
                fontsize=8.0, fontweight="bold", zorder=4)
        for i, a in enumerate(attrs):
            ax.text(x + 1.8, y + h - HEAD - 2.8 - i * ROW, a, ha="left", va="center",
                    fontsize=7.0, zorder=4)
        return {"x": x, "y": y, "w": w, "h": h}

    def edge(a, b, *, ma="1", mb="*", label=""):
        """Join two boxes with a straight line and multiplicities."""
        ax1 = a["x"] + a["w"] / 2
        bx1 = b["x"] + b["w"] / 2
        if a["y"] > b["y"] + b["h"]:
            y1, y2 = a["y"], b["y"] + b["h"]
        else:
            y1, y2 = a["y"] + a["h"], b["y"]
        ax.plot([ax1, bx1], [y1, y2], color=LINE, linewidth=0.8, zorder=1)
        ax.text(ax1 + 1.2, y1 + (-2.4 if y1 > y2 else 1.4), ma, fontsize=6.8, color=MUTED)
        ax.text(bx1 + 1.2, y2 + (1.4 if y1 > y2 else -2.4), mb, fontsize=6.8, color=MUTED)
        if label:
            ax.text((ax1 + bx1) / 2 + 1.4, (y1 + y2) / 2, label,
                    fontsize=6.9, color=MUTED, style="italic")

    # Positions computed from the box heights rather than eyeballed: a class
    # box is HEAD + ROW per attribute, and an earlier layout overlapped
    # ProductSize into GarmentMeasurement by seven units.
    def height(n):
        return HEAD + ROW * n + 1.6

    gap = 6.0
    product_y = 96 - height(3)
    size_y = product_y - gap - height(3)
    meas_y = size_y - gap - height(5)

    brand = cls(2, product_y, 22, "Brand", ["name", "size_system", "notes"])
    fabric = cls(70, 96 - height(6), 28, "Fabric",
                 ["stretch_pct", "warp_stretch_ratio", "usable_stretch_fraction",
                  "recovery", "stiffness", "is_knit"])
    product = cls(33, product_y, 26, "Product",
                  ["name", "garment_class", "sleeve_style"])
    size = cls(33, size_y, 26, "ProductSize", ["size_label", "barcode", "sort_order"])
    meas = cls(31, meas_y, 30, "GarmentMeasurement",
               ["dimension", "value_cm", "provenance", "source_url", "verified_at"])
    profile = cls(2, size_y, 24, "BodyProfile",
                  ["height_cm", "fit_intent", "measurements"])
    result = cls(70, meas_y + 6, 28, "SizeFitResult",
                 ["dimensions", "final_score", "verdict", "confidence", "clearance"])

    edge(brand, product)
    edge(fabric, product)
    edge(product, size)
    edge(size, meas)

    # BodyProfile and SizeFitResult are computed, not persisted: joined with a
    # dashed line so the diagram does not imply they are tables.
    ax.plot([26, 33], [size_y + height(3) / 2, size_y + height(3) / 2],
            color=MUTED, linewidth=0.8, linestyle=(0, (3, 2)), zorder=1)
    ax.plot([61, 70], [meas_y + 18, meas_y + 18],
            color=MUTED, linewidth=0.8, linestyle=(0, (3, 2)), zorder=1)
    ax.text(63, meas_y + 19.6, "analysed into", fontsize=6.9, color=MUTED, style="italic")
    ax.text(50, 99, "solid: persisted relational entities    ·    dashed: computed in memory",
            ha="center", fontsize=7.4, color=MUTED, style="italic")

    save(fig, "fig5-class")


# ---------------------------------------------------------------------------
# Fig 6 — Sequence diagram
# ---------------------------------------------------------------------------
def sequence():
    fig, ax = canvas(10.0, 6.6)
    actors = [
        (9, "Wearer"),
        (26, "Browser UI"),
        (43, "MediaPipe\n(WASM)"),
        (60, "FastAPI\nroutes"),
        (77, "geometry\npipeline"),
        (91, "fit engine"),
    ]
    for x, name in actors:
        ax.add_patch(mpatches.Rectangle((x - 7.4, 90), 14.8, 7, linewidth=0.9,
                                        edgecolor=LINE, facecolor=ACCENT_FILL, zorder=3))
        ax.text(x, 93.5, name, ha="center", va="center", fontsize=7.6, zorder=4)
        ax.plot([x, x], [90, 6], color=MUTED, linewidth=0.6,
                linestyle=(0, (2, 2.4)), zorder=1)

    steps = [
        (9, 26, 84, "front and side photographs"),
        (26, 43, 78, "detect pose and silhouette"),
        (43, 26, 72, "landmarks and widths"),
        (26, 60, 66, "POST /measurement/estimate"),
        (60, 26, 60, "measurements + confidence"),
        (26, 60, 53, "POST /fit/analyse (+ measured sections)"),
        (60, 77, 47, "dressed_body()"),
        (77, 77, 41, "build surface, shell, deform, clearance"),
        (77, 91, 35, "clearance summary"),
        (91, 60, 29, "scores, verdict, trace"),
        (60, 26, 23, "recommendation + full trace"),
        (26, 60, 17, "POST /bodymodel/surface"),
        (60, 26, 11, "same geometry, for the 3D view"),
        (26, 9, 6, "size, heatmap and reasons"),
    ]
    for x1, x2, y, label in steps:
        if x1 == x2:
            ax.annotate("", xy=(x1 + 4, y - 2.2), xytext=(x1, y),
                        arrowprops=dict(arrowstyle="-", color=LINE, linewidth=0.8))
            ax.annotate("", xy=(x1, y - 4.4), xytext=(x1 + 4, y - 2.2),
                        arrowprops=dict(arrowstyle="-|>", color=LINE, linewidth=0.8))
            ax.text(x1 + 5.5, y - 1.6, label, fontsize=6.9, va="center", color=INK)
        else:
            arrow(ax, x1, y, x2, y)
            ax.text((x1 + x2) / 2, y + 1.3, label, ha="center", fontsize=6.9, color=INK)

    save(fig, "fig6-sequence")


# ---------------------------------------------------------------------------
# Extra diagrams for the technical document
# ---------------------------------------------------------------------------
def pipeline_chain():
    fig, ax = canvas(9.4, 2.5)
    stages = [
        "Body\nmeasurements", "3D body\nsurface", "Garment\ndimensions",
        "Garment shell\n(torso, sleeves,\ncollar)", "Material\nproperties",
        "Deformation", "Clearance\nfield", "Fit engine", "Heatmap and\nrecommendation",
    ]
    w, gap = 9.4, 1.8
    x = 1.5
    for i, s in enumerate(stages):
        accent = i in (3, 5, 6)
        box(ax, x, 34, w, 32, s, size=6.9,
            fill=ACCENT_FILL if accent else FILL,
            edge=ACCENT if accent else LINE)
        if i < len(stages) - 1:
            arrow(ax, x + w, 50, x + w + gap, 50)
        x += w + gap
    ax.text(50, 20, "one pipeline: services/geometry.dressed_body — the 3D view and the fit "
                    "panel read the same objects",
            ha="center", fontsize=7.6, color=ACCENT, style="italic")
    save(fig, "fig-chain")


def cv_pipeline():
    fig, ax = canvas(9.0, 3.2)
    band(ax, 2, 30, 62, 58, "BROWSER")
    box(ax, 5, 62, 17, 18, "Front and side\nphotographs", size=7.6)
    box(ax, 25, 62, 17, 18, "Pose landmarker\n33 landmarks", size=7.6)
    box(ax, 45, 62, 17, 18, "Selfie segmenter\nbody mask", size=7.6)
    box(ax, 25, 36, 17, 18, "Midline-run\ntorso isolation", size=7.6)
    box(ax, 45, 36, 17, 18, "Widths at\nnormalised heights", size=7.6)
    box(ax, 70, 48, 26, 20, "Scale calibration\nheight / pixel span", size=7.6,
        fill=ACCENT_FILL, edge=ACCENT)
    box(ax, 70, 20, 26, 20, "Elliptical girth\nP = pi[3(a+b) - sqrt((3a+b)(a+3b))]",
        size=7.2, fill=ACCENT_FILL, edge=ACCENT)
    arrow(ax, 22, 71, 25, 71)
    arrow(ax, 42, 71, 45, 71)
    arrow(ax, 53, 62, 53, 54)
    arrow(ax, 45, 45, 42, 45)
    arrow(ax, 62, 45, 70, 40)
    arrow(ax, 62, 71, 70, 62)
    arrow(ax, 83, 48, 83, 40)
    ax.text(50, 10, "Only the derived scalars leave the browser. No photograph is uploaded.",
            ha="center", fontsize=7.6, color=ACCENT, style="italic")
    save(fig, "fig-cv")


def deformation_diagram():
    fig, ax = canvas(9.0, 3.4)
    box(ax, 3, 62, 22, 24, "Garment shell\nfrom measurements", size=7.8)
    box(ax, 30, 62, 22, 24, "Radial deficit\nper angle per level", size=7.8)
    box(ax, 57, 62, 20, 24, "Stiffness relaxes\nthe profile", size=7.8,
        fill=ACCENT_FILL, edge=ACCENT)
    box(ax, 30, 24, 22, 24, "Stretch budget\nbody girth x stretch\nx usable fraction",
        size=7.4, fill=ACCENT_FILL, edge=ACCENT)
    box(ax, 57, 24, 20, 24, "Bisect to the share\nthe budget covers", size=7.8)
    box(ax, 81, 43, 17, 24, "Deformed shell\n+ tension, residual,\nride-up", size=7.4,
        fill=ACCENT_FILL, edge=ACCENT)
    arrow(ax, 25, 74, 30, 74)
    arrow(ax, 52, 74, 57, 74)
    arrow(ax, 67, 62, 67, 48)
    arrow(ax, 52, 36, 57, 36)
    arrow(ax, 77, 36, 81, 48)
    ax.text(50, 12, "The budget is the same stretch_capability_cm() the fit score uses: "
                    "one material model, not two.",
            ha="center", fontsize=7.6, color=ACCENT, style="italic")
    save(fig, "fig-deformation")


def clearance_diagram():
    fig, ax = canvas(6.6, 3.4)
    import numpy as np

    th = np.linspace(0, 2 * np.pi, 400)
    def superellipse(a, b, n, cx=50, cy=50, s=1.0):
        x = a * np.sign(np.cos(th)) * np.abs(np.cos(th)) ** (2 / n)
        y = b * np.sign(np.sin(th)) * np.abs(np.sin(th)) ** (2 / n)
        return cx + x * s, cy + y * s

    bx, by = superellipse(26, 19, 2.3)
    gx, gy = superellipse(31, 24, 2.1)
    ax.plot(bx, by, color=INK, linewidth=1.3, zorder=3)
    ax.plot(gx, gy, color=ACCENT, linewidth=1.3, zorder=3)
    ax.fill(np.concatenate([gx, bx[::-1]]), np.concatenate([gy, by[::-1]]),
            color=ACCENT_FILL, zorder=1)

    for angle in (0.35, 1.35, 2.6, 4.0, 5.3):
        i = int(angle / (2 * np.pi) * 400)
        ax.plot([bx[i], gx[i]], [by[i], gy[i]], color=MUTED, linewidth=0.7,
                linestyle=(0, (1.5, 1.5)), zorder=4)

    ax.text(50, 78, "garment outline", ha="center", fontsize=8, color=ACCENT)
    ax.text(50, 50, "body outline", ha="center", fontsize=8, color=INK)
    ax.text(50, 14, "clearance = garment radius − body radius, at every angle",
            ha="center", fontsize=8, color=MUTED, style="italic")
    save(fig, "fig-clearance")


def scoring_curve():
    fig, ax = plt.subplots(figsize=(6.4, 2.9))
    import numpy as np
    ease = np.linspace(-6, 34, 500)
    lo, hi = 14.0, 22.0
    k_tight, k_loose = 9.0, 4.5
    score = np.where(ease < lo, 100 - k_tight * (lo - ease),
             np.where(ease > hi, 100 - k_loose * (ease - hi), 100.0))
    score = np.clip(score, 0, 100)

    ax.axvspan(lo, hi, color=ACCENT_FILL, zorder=0)
    ax.plot(ease, score, color=ACCENT, linewidth=1.6, zorder=3)
    ax.axhline(45, color=MUTED, linewidth=0.7, linestyle="--", zorder=2)
    ax.text(33.6, 47, "critical-veto ceiling", ha="right", fontsize=7.4, color=MUTED)
    ax.text((lo + hi) / 2, 104, "ideal band", ha="center", fontsize=7.8, color=ACCENT)
    ax.annotate("tight is penalised\nharder than loose", xy=(8, 46), xytext=(-4, 20),
                fontsize=7.4, color=INK,
                arrowprops=dict(arrowstyle="->", color=MUTED, linewidth=0.7))
    ax.set_xlabel("Effective ease (cm)", fontsize=8.4)
    ax.set_ylabel("Dimension score", fontsize=8.4)
    ax.set_ylim(0, 112)
    ax.set_xlim(-6, 34)
    ax.tick_params(labelsize=7.6)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(linewidth=0.3, color="#e4e4e4", zorder=0)
    fig.tight_layout()
    save(fig, "fig-scoring")


def contact_scale():
    fig, ax = plt.subplots(figsize=(6.6, 1.5))
    bands = [
        ("Cannot close", -1.5, 0.0, "#e2504b"),
        ("Touching", 0.0, 0.4, "#f4704f"),
        ("Very close", 0.4, 1.2, "#f0b849"),
        ("Comfortable", 1.2, 5.0, "#35d68a"),
        ("Roomy", 5.0, 8.0, "#4d9fff"),
    ]
    for name, lo, hi, colour in bands:
        ax.barh(0, hi - lo, left=lo, height=0.5, color=colour, edgecolor="white", linewidth=0.8)
        # Narrow bands get their label dropped below, so neighbours cannot
        # collide at the sizes these figures are printed at.
        offset = -0.52 if (hi - lo) > 1.0 else -0.78
        ax.text((lo + hi) / 2, offset, name, ha="center", fontsize=7.3, color=INK)
        if lo > -1.5:
            ax.text(lo, 0.42, f"{lo:g}", ha="center", fontsize=6.9, color=MUTED)
    ax.set_xlim(-1.5, 8)
    ax.set_ylim(-1.05, 0.65)
    ax.set_yticks([])
    ax.set_xlabel("Radial clearance (cm)", fontsize=8.2)
    ax.tick_params(labelsize=7.4)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    save(fig, "fig-contact")


print("diagrams:")
gantt()
architecture()
dfd()
use_case()
class_diagram()
sequence()
pipeline_chain()
cv_pipeline()
deformation_diagram()
clearance_diagram()
scoring_curve()
contact_scale()
print("done")
