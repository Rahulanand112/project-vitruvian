"""Project Vitruvian - the presentation.

Told as a story: the problem, why the usual fix fails, the idea, then the
system layer by layer, then what is actually built, what is tested, and what
is honestly not yet known.
"""

from __future__ import annotations

import sys
from pathlib import Path

from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from deck_lib import (
    ACCENT, ACCENT_DK, BAD, BODY, GOOD, H, INK, LINE, M, MUTED, NAVY, SOFT, W,
    WARN, WHITE, bullets, card, content_slide, deck, notes, picture, rect,
    fit_picture, section_slide, stat, table, text, title_slide,
)

FIGS = Path(sys.argv[1])
OUT = Path(sys.argv[2])
prs = deck()
N = {"i": 0}


def num():
    N["i"] += 1
    return N["i"]


def content(title, **kw):
    return content_slide(prs, title, number=num(), **kw)


F = lambda name: FIGS / f"{name}.png"

# =========================================================================
# 1 — Title
# =========================================================================
s = title_slide(
    prs, "BCSE497J  ·  PROJECT-I", "Project Vitruvian",
    "A measurement-driven 3D body and garment model for explainable clothing "
    "fit analysis",
    "Rahul Anand  ·  B.Tech. Computer Science and Engineering  ·  September 2026",
    image=F("body-fit-good"))
notes(s, """
Open with the problem, not the technology.

"When you buy a shirt online, you're asked to choose a size — but a size label
isn't a measurement. A medium from one brand and a medium from another can be
several centimetres apart. Vitruvian is an attempt to replace that guess with
geometry."

Keep this slide up for about twenty seconds. The figure on the right is a live
render from the system — mention that it is not a stock image and not
AI-generated; every surface on it comes from measurements.
""")

# =========================================================================
# 2 — The problem
# =========================================================================
s = content("A size label is not a measurement", kicker="The problem")
card(s, M, Inches(1.75), Inches(3.75), Inches(2.05), "Same label, different garment",
     "A medium in one brand may be cut for a chest several centimetres "
     "different from a medium in another. Each brand drafts to its own block.")
card(s, Inches(4.79), Inches(1.75), Inches(3.75), Inches(2.05), "The buyer cannot check",
     "Nothing on the product page lets a shopper compare the garment's "
     "dimensions with their own. They are asked to infer size from a word.")
card(s, Inches(8.83), Inches(1.75), Inches(3.75), Inches(2.05), "So the garment goes back",
     "Size and fit are consistently the leading stated reason for returning "
     "clothing bought online — a logistics, cost and environmental burden.")
text(s, M, Inches(4.35), Inches(11.9), Inches(0.9),
     "This is an information failure, not a preference failure.",
     size=25, colour=INK, font="Cambria", bold=True)
text(s, M, Inches(5.05), Inches(11.9), Inches(1.4),
     "Had the buyer known the garment's chest measurement and their own, they "
     "could have decided correctly without ever seeing the garment. The data "
     "exists on both sides — it is simply never put in front of them in a "
     "comparable form.", size=16, colour=BODY, line=1.3)
notes(s, """
Land the framing hard here, because it justifies the whole approach.

"The important word is *information*. This isn't people being fussy about fit.
The garment has a chest measurement. The person has a chest measurement. Nobody
ever puts those two numbers side by side."

If asked for a return-rate figure: say that size and fit are consistently
reported as the leading reason, but that I'm deliberately not quoting a specific
percentage because figures vary widely by source and category and I haven't
verified one.
""")

# =========================================================================
# 3 — Why the usual fix fails
# =========================================================================
s = content("Why the usual fix does not fix it", kicker="Existing approaches")
text(s, M, Inches(1.7), Inches(11.9), Inches(0.5),
     "Commercial size advisors are collaborative: they infer your size from the "
     "purchase and return behaviour of shoppers judged similar to you.",
     size=17, colour=BODY, line=1.25)
rows = [
    ["Weakness", "Why it happens", "Consequence"],
    ["Cold start", "A new brand or product has no purchase history",
     "No answer at all until data accumulates"],
    ["No transfer", "The signal is bound to specific garments",
     "Knowing your size in one brand says little about another"],
    ["No explanation", "The model outputs a label, not a reason",
     "You cannot check the reasoning or correct a wrong input"],
]
table(s, M, Inches(2.65), Inches(11.9), rows, [18, 40, 42], size=13.5,
      row_h=Inches(0.58))
rect(s, M, Inches(5.35), Inches(11.9), Inches(1.05), SOFT, line=ACCENT)
text(s, Inches(0.95), Inches(5.56), Inches(11.4), Inches(0.8),
     "These are structural, not incidental. More data makes a collaborative "
     "model better at the sizes it has seen; it does not make it explainable, "
     "and it does not make it transfer.",
     size=15, colour=INK, line=1.25)
notes(s, """
This is the "research gap" slide in disguise. Don't disparage the commercial
services — they work well within their limits. The point is that their limits
are architectural.

Likely question: "Isn't collaborative filtering more accurate in practice?"
Honest answer: for a brand with a large transaction history, very possibly yes.
The geometric approach wins on cold start, on transfer to unseen garments, and
on explainability — and it can be checked by the user, which a learned
preference model cannot.
""")

# =========================================================================
# 4 — The idea
# =========================================================================
s = content("Fit is already a geometric quantity", kicker="The idea")
text(s, M, Inches(1.75), Inches(6.4), Inches(0.85),
     "Garment construction has the right concept already.",
     size=20, colour=INK, font="Cambria", bold=True, line=1.15)
text(s, M, Inches(2.72), Inches(6.4), Inches(2.4),
     "Ease is the difference between a garment's measurement and the body "
     "measurement it corresponds to. The ease appropriate to a garment is known "
     "per garment class — a tailored shirt is cut with less chest ease than "
     "a relaxed overshirt, and both are documented.\n\n"
     "If both quantities are in centimetres, fit becomes arithmetic rather than "
     "inference.", size=16, colour=BODY, line=1.3)
rect(s, Inches(7.3), Inches(1.75), Inches(5.3), Inches(1.35), SOFT, line=LINE)
text(s, Inches(7.6), Inches(2.05), Inches(4.7), Inches(0.8),
     "ease  =  garment girth  −  body girth",
     size=20, colour=ACCENT_DK, font="Cambria", bold=True, align=PP_ALIGN.CENTER)
bullets(s, Inches(7.3), Inches(3.4), Inches(5.3), Inches(2.8), [
    "**No purchase history needed. **It works on a garment nobody has bought yet.",
    "**Transfers by construction. **It compares centimetres, never labels.",
    "**Explainable in full. **Every value is a measurement or a stated step.",
    "**Checkable. **The user can verify any number with a tape.",
], size=14.5)
notes(s, """
The pivot of the talk. Slow down here.

"Ease is not something I invented — it's the vocabulary tailors already use.
What's new isn't the concept, it's using it as the *computational* basis for a
recommendation instead of as a design guideline."

If asked what's novel: the integration. Silhouette anthropometry exists.
Ease-based fit assessment exists. What doesn't exist is one measured
representation serving the measurement, the picture and the fit calculation at
the same time — which is what makes the explanation trustworthy.
""")

# =========================================================================
# 5 — Section: the system
# =========================================================================
s = section_slide(prs, "PART ONE", "How the system works",
                  "From two photographs to an explained size, one layer at a time.")
notes(s, "Signpost. 'I'll walk the pipeline end to end, then come back to what's "
         "actually built and what isn't.'")

# =========================================================================
# 6 — Architecture
# =========================================================================
s = content("Two boundaries define the architecture", kicker="System architecture")
fit_picture(s, F("fig2-architecture"), M, Inches(1.55), Inches(11.9), Inches(4.75))
text(s, M, Inches(6.45), Inches(5.8), Inches(0.4),
     "The image never crosses the network boundary  ·  the framework never "
     "crosses the purity boundary.", size=14, colour=INK, bold=True)
notes(s, """
Two claims worth making explicitly:

1. Privacy is *structural*, not promised. Pose estimation and segmentation run
   in the browser as WebAssembly. What crosses the network is a list of numbers.
   The server's request schema has no field that can hold an image — so an
   image cannot be uploaded even by mistake. That's verifiable from the code.

2. The domain layer has no FastAPI and no SQLAlchemy imports, which is why the
   measurement model, the geometry and the fit engine can be tested from a
   dictionary of numbers rather than through HTTP.

If asked "why not server-side CV?" — accuracy would be similar; the privacy
property would be gone, and it's the property that makes people willing to
photograph themselves.
""")

# =========================================================================
# 7 — The single pipeline
# =========================================================================
s = content("One pipeline, so the picture and the numbers cannot disagree",
            kicker="System architecture")
fit_picture(s, F("fig-chain"), M, Inches(1.55), Inches(11.9), Inches(2.35))
rect(s, M, Inches(4.15), Inches(11.9), Inches(2.2), SOFT, line=WARN, width=Pt(1.5))
text(s, Inches(0.95), Inches(4.35), Inches(11.4), Inches(0.4),
     "A defect worth showing you", size=16, colour=WARN, font="Cambria", bold=True)
text(s, Inches(0.95), Inches(4.76), Inches(11.4), Inches(1.5),
     "Earlier, the 3D view and the fit panel each built their own body model. The "
     "view honoured the cross-sections a photograph had measured; the fit route "
     "rebuilt the body from population proportions and ignored them.\n\n"
     "On an average subject they differed by 0.03 cm — invisible. On a "
     "barrel-chested subject, 0.45 cm — visible at the one decimal place the "
     "interface prints. There is now one pipeline, and a test asserts the two "
     "routes return identical clearance.",
     size=14.5, colour=BODY, line=1.28)
notes(s, """
This slide is the best evidence of engineering judgement in the deck. Use it.

"The system's headline claim is that the picture and the numbers can't disagree.
So when I found they *could* — by less than half a centimetre, on an unusual
body — that wasn't a rounding issue. It was a defect in the claim."

Emphasise the second test: it proves the measured sections actually change the
answer. Without it, both routes could agree by both being wrong.
""")

# =========================================================================
# 8 — Capture
# =========================================================================
s = content("Measuring a body from two photographs", kicker="Input and capture")
fit_picture(s, F("fig-cv"), Inches(0.7), Inches(1.6), Inches(7.6), Inches(3.6))
bullets(s, Inches(8.6), Inches(1.75), Inches(4.0), Inches(4.4), [
    "**33 landmarks **and a body mask, both from MediaPipe running as "
    "WebAssembly in the browser.",
    "**One calibration input: **the subject's stated height sets the "
    "pixel-to-centimetre scale.",
    "**Torso isolation **measures the foreground run containing the body "
    "midline, so arms are excluded from a chest width.",
    "**Every measurement is editable **and carries its own confidence and "
    "method string.",
], size=14)
text(s, Inches(8.6), Inches(5.75), Inches(4.0), Inches(0.9),
     "Without a side view the system still measures, but depth is assumed rather "
     "than observed — and the confidence and method say so.",
     size=13, colour=MUTED, italic=True, line=1.25)
notes(s, """
Demo hook: this is the panel I'll show live if there's time.

Worth mentioning one bug, because it shows the value of adversarial tests: an
early version computed pose tilt as atan2(dy, dx). When the shoulder line ran
right-to-left, dx was negative and the angle came out near 180° — so every
well-posed capture was flagged as badly tilted. The fix is atan2(|dy|, |dx|).

Also worth saying: neck girth is deliberately NOT estimated from the silhouette.
An early version did and was ~10 cm out, because the silhouette at neck height
includes the jaw and trapezius. Rather than invent a correction factor, the
estimate was removed.
""")

# =========================================================================
# 9 — Girth maths
# =========================================================================
s = content("From two silhouettes to a circumference", kicker="Measurement model")
rect(s, M, Inches(1.7), Inches(11.9), Inches(1.15), SOFT, line=LINE)
text(s, M, Inches(2.02), Inches(11.9), Inches(0.6),
     "P  ≈  π [ 3(a + b) − √( (3a + b)(a + 3b) ) ]",
     size=24, colour=ACCENT_DK, font="Cambria", bold=True, align=PP_ALIGN.CENTER)
card(s, M, Inches(3.15), Inches(3.75), Inches(1.75), "What a and b are",
     "a is half the frontal width; b is half the lateral depth. The front "
     "photograph gives one, the side photograph gives the other.")
card(s, Inches(4.79), Inches(3.15), Inches(3.75), Inches(1.75), "Why this formula",
     "Ramanujan's second approximation for an ellipse perimeter — accurate "
     "to better than one part in a million over the range a human trunk occupies.")
card(s, Inches(8.83), Inches(3.15), Inches(3.75), Inches(1.75), "What it is not",
     "A trunk is not an ellipse. A shape coefficient corrects for that; it "
     "defaults to 1.0 and moves only when a user supplies a tape measurement.")
text(s, M, Inches(5.3), Inches(11.9), Inches(1.1),
     "Confidence is a weighted geometric mean of landmark visibility, pose "
     "squareness, framing and whether a side view existed — geometric, not "
     "arithmetic, so that one unreliable component cannot be averaged away by "
     "three good ones.", size=15, colour=BODY, line=1.3)
notes(s, """
If asked why the geometric mean: with an arithmetic mean, one component at 0.3
alongside three at 0.95 still averages to about 0.79 — and the interface would
report a confident measurement resting on an unreliable input. A geometric mean
is dominated by its weakest term, which is right when the components are
load-bearing rather than interchangeable.

Don't over-claim the formula. Ramanujan's approximation is exact enough that its
error is irrelevant here; the real error is in the *ellipse assumption*, and the
shape coefficient is how that's acknowledged.
""")

# =========================================================================
# 10 — Section: body
# =========================================================================
s = section_slide(prs, "PART TWO", "The 3D body",
                  "One representation serving measurement, visualisation and fit "
                  "at the same time.")

# =========================================================================
# 11 — Cross-section model
# =========================================================================
s = content("The body is a stack of measured cross-sections", kicker="3D body")
picture(s, F("body-sections"), Inches(0.75), Inches(1.55), height=Inches(5.1),
        frame=False)
rows = [
    ["Level", "Origin", "Where its girth comes from"],
    ["Neck", "measured", "User-entered — not estimated from the silhouette"],
    ["Shoulder", "derived", "Shoulder-width measurement; depth 86% of chest"],
    ["Chest", "measured", "Silhouette width and depth"],
    ["Underbust", "derived", "Interpolated chest → waist"],
    ["Waist", "measured", "Silhouette width and depth"],
    ["Abdomen", "derived", "Interpolated waist → hip"],
    ["Hip", "measured", "Silhouette width and depth"],
]
table(s, Inches(4.6), Inches(1.7), Inches(8.0), rows, [20, 20, 60], size=12.5,
      row_h=Inches(0.42))
text(s, Inches(4.6), Inches(5.35), Inches(8.0), Inches(1.3),
     "Sections are asymmetric superellipses, not ellipses: an exponent flattens "
     "the sides, and a front ratio lets a chest project further forward than the "
     "back projects behind. 19 rings, sampled at 64 angles each.",
     size=14, colour=BODY, line=1.28)
notes(s, """
The key point is that this is ONE structure doing three jobs — measurement,
picture, and fit comparison. Most systems have three separate things.

Note the honesty of the "derived" rows. The abdomen and underbust add no girth
the system didn't already have: each perimeter is the plain interpolation
between the measured levels either side. Deliberately no belly bulge factor —
how far a given abdomen exceeds that line is exactly what a measurement would
have told us, and nothing measures it. What they contribute is *shape*.
""")

# =========================================================================
# 12 — The invariant
# =========================================================================
s = content("The invariant everything rests on", kicker="3D body")
rect(s, M, Inches(1.8), Inches(11.9), Inches(1.5), SOFT, line=ACCENT, width=Pt(2))
text(s, Inches(1.0), Inches(2.1), Inches(11.3), Inches(1.0),
     "Every outline is scaled until its perimeter equals the measured girth.",
     size=25, colour=ACCENT_DK, font="Cambria", bold=True, align=PP_ALIGN.CENTER)
card(s, M, Inches(3.65), Inches(5.75), Inches(2.35), "What this means",
     "The shape parameters decide what a section LOOKS like. They never decide "
     "how BIG it is. A chest measured at 100 cm renders as an outline of "
     "perimeter 100 cm, whatever the exponents say.", size=15)
card(s, Inches(6.87), Inches(3.65), Inches(5.7), Inches(2.35), "Why it mattered",
     "The representation was sharpened three times during the project — "
     "ellipses to superellipses, added asymmetry, added derived levels. Not one "
     "fit result needed revalidating, because none of it could change a girth.",
     size=15)
notes(s, """
If you remember one slide, remember this one. It is the property that makes the
whole system defensible.

A superellipse has no closed-form perimeter, so it's integrated numerically over
720 samples and then scaled to hit the measured girth exactly. That scaling step
is what separates "a model informed by measurements" from "a model that IS the
measurements".

This is also the answer to "why not SMPL-X" — which I'll come to.
""")

# =========================================================================
# 13 — Rendering quality
# =========================================================================
s = content("Two defects only visible by looking", kicker="3D body")
picture(s, F("body-plain"), Inches(1.5), Inches(1.6), height=Inches(4.7),
        caption="19 rings, tapered limbs from measured arm girth")
rect(s, Inches(5.6), Inches(1.7), Inches(7.0), Inches(2.15), SOFT, line=WARN,
     width=Pt(1.5))
text(s, Inches(5.85), Inches(1.92), Inches(6.5), Inches(0.35), "Terraced shoulders",
     size=15, colour=WARN, font="Cambria", bold=True)
text(s, Inches(5.85), Inches(2.32), Inches(6.5), Inches(1.4),
     "Interpolation used smootherstep, which has zero derivative at BOTH ends — "
     "so the surface flattened at every ring and steepened between them. "
     "Replaced with a centripetal Catmull-Rom spline: slope uniformity on the "
     "shoulder segment went from 14× to 4.3×.",
     size=13.5, colour=BODY, line=1.25)
rect(s, Inches(5.6), Inches(4.05), Inches(7.0), Inches(2.15), SOFT, line=WARN,
     width=Pt(1.5))
text(s, Inches(5.85), Inches(4.27), Inches(6.5), Inches(0.35), "A mismatched arm",
     size=15, colour=WARN, font="Cambria", bold=True)
text(s, Inches(5.85), Inches(4.67), Inches(6.5), Inches(1.4),
     "The renderer sized the arm as a fraction of chest width while the fit "
     "engine scored the measured upper-arm girth. The two described different "
     "arms — so a sleeve built to the measurement looked baggy on an arm that "
     "was never that size. The arm now comes from the measurement.",
     size=13.5, colour=BODY, line=1.25)
notes(s, """
Both of these were found by *looking at the render*, not by a failing test. Say
that plainly — it's a real methodological point about where tests help and where
they don't.

The terracing number is measurable and worth quoting: 14× to 4.3× slope
uniformity on the shoulder segment. My first regression test for it didn't
actually discriminate — smootherstep passed it too — so I measured both
implementations and rewrote the test around the real signature.
""")

# =========================================================================
# 14 — Section: garment
# =========================================================================
s = section_slide(prs, "PART THREE", "The 3D garment",
                  "Built from the garment's own measurements. What cannot be "
                  "anchored to a recorded dimension is not drawn.")

# =========================================================================
# 15 — Garment shell
# =========================================================================
s = content("Every part traces to a recorded dimension", kicker="3D garment")
picture(s, F("body-fit-good"), Inches(0.85), Inches(1.55), height=Inches(5.1),
        frame=False)
rows = [
    ["Dimension recorded", "What it shapes"],
    ["Chest / waist / hem width", "Torso girth at those levels"],
    ["Shoulder width", "Width of the top ring — never a girth"],
    ["Body length", "Where the hem sits down the body"],
    ["Collar", "A ring of its own at the neck opening"],
    ["Sleeve length", "How far the sleeve runs down the arm"],
    ["Cuff width", "The sleeve's girth at the wrist"],
]
table(s, Inches(4.9), Inches(1.7), Inches(7.7), rows, [38, 62], size=13,
      row_h=Inches(0.45))
text(s, Inches(4.9), Inches(5.05), Inches(7.7), Inches(1.5),
     "The shell is split into the front and back panels it would be cut from, "
     "and five seam kinds are traced — shoulder, side, armhole, hem and "
     "collar. This is not a pattern: no darts, no seam allowances, no "
     "grainlines, because none of those are recorded anywhere.",
     size=14, colour=BODY, line=1.28)
notes(s, """
Two rules here were mistakes first, and both are worth telling:

1. A shoulder measurement is a seam-to-seam SPAN, not a circumference. Fed in as
   a girth it ballooned the shell across the whole upper torso.

2. A collar is an opening, not a cross-section of the torso tube. Interpolating
   it once ran the shell from 41 cm at the neck to 116 cm at the chest straight
   through the shoulders — painting a false red band across a garment that
   fitted perfectly.

Both now have regression tests named after them.
""")

# =========================================================================
# 16 — Material
# =========================================================================
s = content("Material, described honestly", kicker="Material model")
rows = [
    ["Parameter", "Range", "What it means", "Used by"],
    ["stretch_pct", "0–1", "Comfortable elongation across the fabric width",
     "Score and geometry"],
    ["warp_stretch_ratio", "0–1", "Lengthwise give as a fraction of that",
     "Explanation, ride-up"],
    ["usable_stretch_fraction", "0–1", "How much of it may count towards fit",
     "Score and geometry"],
    ["recovery", "0–1", "How completely it returns after stretching",
     "Reported only"],
    ["stiffness", "0–1", "Resistance to being pulled into a shape", "Geometry only"],
]
table(s, M, Inches(1.7), Inches(11.9), rows, [24, 9, 45, 22], size=13,
      row_h=Inches(0.48))
rect(s, M, Inches(4.75), Inches(11.9), Inches(1.55), SOFT, line=ACCENT, width=Pt(1.5))
text(s, Inches(0.95), Inches(4.98), Inches(11.4), Inches(0.35),
     "No fabricated physics", size=16, colour=ACCENT_DK, font="Cambria", bold=True)
text(s, Inches(0.95), Inches(5.38), Inches(11.4), Inches(0.85),
     "There is no Young's modulus in this system and no claim to one. Every "
     "number is a normalised parameter in a stated range, chosen per fabric class, "
     "with its reasoning recorded alongside it. That is an honest model — a "
     "fabricated modulus would look more scientific and be worth less than nothing.",
     size=14.5, colour=BODY, line=1.28)
notes(s, """
Expect a question here: "why not use real fabric mechanics?"

Answer: because I don't have measured fabric data, and inventing a modulus to
look rigorous would be worse than a normalised model that says what it is. If
someone hands me an instrumented fabric dataset, these parameters are exactly the
place it would go — the model is shaped to receive it.

The distinction between "used by score", "used by geometry" and "reported only"
matters: it stops descriptive fields quietly acquiring authority they haven't
earned.
""")

# =========================================================================
# 17 — Deformation
# =========================================================================
s = content("The same garment, in two fabrics", kicker="Deformation")
fit_picture(s, F("fig-deformation"), M, Inches(1.5), Inches(11.9), Inches(2.55))
rows = [
    ["Garment", "Fabric", "Peak tension", "Girth used", "Ride-up"],
    ["Oxford shirt, L", "Cotton oxford (1%)", "0.00", "0.00 cm", "0.00 cm"],
    ["Oxford shirt, S", "Cotton oxford (1%)", "1.00", "3.91 cm", "0.56 cm"],
    ["Stretch tee, M", "Cotton-elastane jersey (14%)", "0.66", "24.83 cm", "2.61 cm"],
]
table(s, M, Inches(4.3), Inches(11.9), rows, [22, 30, 16, 16, 16], size=13,
      row_h=Inches(0.46))
text(s, M, Inches(6.3), Inches(11.9), Inches(0.6),
     "Measured on the same body. Identical geometry inputs; only the fabric "
     "differs. Deformation moves vertices — it does not merely change a score.",
     size=14, colour=MUTED, italic=True)
notes(s, """
The headline: material genuinely moves geometry. Before this, a rigid woven and
a stretch knit with identical measurements produced byte-identical meshes.

Three rules keep it honest:
 - Only intersections deform. A loose shirt does not inflate for being jersey.
 - The budget is finite and comes from the SAME function the fit score uses —
   one material model, not two that could drift.
 - Deformation never touches the score. What moves is the drawing.

If asked "is this cloth simulation?" — no, and say so firmly. No drape, no
gravity, no collision response, no weave mechanics. It is a geometric correction
budgeted by a material model.
""")

# =========================================================================
# 18 — Clearance
# =========================================================================
s = content("Measuring the gap between two surfaces", kicker="Body–garment interaction")
fit_picture(s, F("fig-clearance"), Inches(0.8), Inches(1.55), Inches(5.2),
            Inches(2.8))
fit_picture(s, F("fig-contact"), Inches(6.4), Inches(1.55), Inches(6.2), Inches(1.6))
text(s, Inches(6.4), Inches(3.25), Inches(6.2), Inches(1.1),
     "Each angle is classified into a named contact state. A level is described "
     "by its tightest point, not its average — a level loose almost all the "
     "way round with one intersection is a level with a problem.",
     size=14, colour=BODY, line=1.28)
rect(s, M, Inches(4.62), Inches(11.9), Inches(1.75), SOFT, line=ACCENT, width=Pt(1.5))
text(s, Inches(0.95), Inches(4.84), Inches(11.4), Inches(0.35),
     "What clearance adds — and what it does not",
     size=16, colour=ACCENT_DK, font="Cambria", bold=True)
text(s, Inches(0.95), Inches(5.24), Inches(11.4), Inches(1.05),
     "Mean clearance ≈ ease / 2π. It comes from the same girths as the ease "
     "figures, so it carries no independent evidence about magnitude — and "
     "scoring it would count one measurement twice. What it genuinely adds is "
     "direction: the narrowest part of a +16 cm chest ease is 1.7 cm, and it "
     "faces the front.", size=14.5, colour=BODY, line=1.28)
notes(s, """
This is the slide where intellectual honesty is most visible, and examiners
notice it.

The easy thing would have been to feed clearance into the score and call the
system "physics-informed". It would have looked more impressive and meant
nothing, because the number is a restatement of the ease already counted.

So it's reported and not scored, the interface says so in plain words, and a
test asserts the scores are arithmetically identical with and without geometry
attached.
""")

# =========================================================================
# 19 — Section: intelligence
# =========================================================================
s = section_slide(prs, "PART FOUR", "Fit intelligence",
                  "Scoring, the veto, and why the explanation cannot drift from "
                  "the computation.")

# =========================================================================
# 20 — Scoring
# =========================================================================
s = content("Scoring, and the veto that stops it drifting", kicker="Fit engine")
fit_picture(s, F("fig-scoring"), Inches(0.7), Inches(1.6), Inches(6.9), Inches(3.2))
bullets(s, Inches(7.8), Inches(1.75), Inches(4.8), Inches(3.0), [
    "**Plateau curve. **100 inside the ideal band, falling linearly outside it.",
    "**Asymmetric. **Tight is penalised harder than loose — a garment that "
    "binds is unwearable; one slightly loose is merely not ideal.",
    "**Per garment class and fit intent. **A slim shirt and a relaxed overshirt "
    "have different bands.",
], size=14)
rect(s, Inches(7.8), Inches(4.55), Inches(4.8), Inches(1.8), SOFT, line=ACCENT)
text(s, Inches(8.05), Inches(4.76), Inches(4.3), Inches(0.35), "The shoulder veto",
     size=15, colour=ACCENT_DK, font="Cambria", bold=True)
text(s, Inches(8.05), Inches(5.14), Inches(4.3), Inches(1.1),
     "Without it the arithmetic drifts to the largest size: a shirt far too wide "
     "across the shoulders still scores well on chest, waist and hem. A failing "
     "critical dimension caps the aggregate at 45.",
     size=13.5, colour=BODY, line=1.25)
notes(s, """
The veto is the single most important piece of the scoring design, and it's
worth explaining why the shoulder specifically.

The shoulder cannot be altered by the wearer, and it cannot be relieved by
fabric stretch — it's a span, not a girth. So a shoulder that's wrong makes the
garment unwearable in a way a slightly wrong waist does not. A plain weighted
mean lets three good dimensions outvote the one that matters.

Also mention: the verdict is capped by the worst single dimension, so an average
can't hide one unwearable measurement.
""")

# =========================================================================
# 21 — Explanation
# =========================================================================
s = content("The explanation is the computation, rendered", kicker="Explainability")
picture(s, F("fit-analysis"), Inches(0.85), Inches(1.55), height=Inches(5.15))
bullets(s, Inches(6.4), Inches(1.7), Inches(6.2), Inches(3.3), [
    "**Per-dimension trace. **Body value and source, garment value and "
    "provenance, raw ease, stretch drawn on, effective ease, band, score, weight.",
    "**Regional detail. **Contact state at each level, how far round the "
    "tightness runs, and whether the fabric had to stretch there.",
    "**Skipped dimensions are stated **with a reason — a result from three of "
    "seven dimensions is a different claim from one using all seven.",
    "**Every rejected size **gets a sentence explaining what ruled it out.",
], size=14)
rect(s, Inches(6.4), Inches(5.05), Inches(6.2), Inches(1.3), SOFT, line=ACCENT)
text(s, Inches(6.65), Inches(5.25), Inches(5.7), Inches(0.95),
     "There is no prose generator that could describe the maths differently from "
     "how it ran, because there is only one of them. No language model is "
     "involved anywhere in producing an explanation.",
     size=14, colour=INK, line=1.25)
notes(s, """
Anticipate the question directly: "Does this use AI to write the explanation?"

No. The explanation is rendered from the trace object the engine returns. If the
interface says "chest ease 6.2 cm", that number IS effective_ease_cm on the chest
result. Change the engine and the sentence changes with it. There is no second
code path that could drift.

That's a deliberate design choice, and it's why the explanation can be trusted:
it cannot be wrong in a way the computation isn't also wrong.
""")

# =========================================================================
# 22 — Cross brand
# =========================================================================
s = content("The same body, across brands", kicker="Cross-brand recommendation")
picture(s, F("cross-brand"), Inches(0.85), Inches(1.6), width=Inches(6.5))
bullets(s, Inches(7.8), Inches(1.75), Inches(4.8), Inches(3.4), [
    "**A medium is not a medium. **Each brand is analysed against its own "
    "recorded measurements.",
    "**No label arithmetic. **The comparison is in centimetres throughout, so "
    "translation is a by-product rather than a feature bolted on.",
    "**Same trace. **Each brand's recommendation carries the same full "
    "explanation as a single-garment analysis.",
], size=14.5)
text(s, Inches(7.8), Inches(5.2), Inches(4.8), Inches(1.1),
     "This is what a geometric approach gets for free and a collaborative one "
     "cannot: an answer for a brand the system has never seen anyone buy.",
     size=14, colour=MUTED, italic=True, line=1.28)
notes(s, """
Tie back to slide 3. The cold-start and transfer weaknesses of collaborative
filtering simply don't arise here, because nothing about the method depends on
anyone having bought the garment before.

Demo note: this panel updates live when you change a body measurement — good
thing to show if the demo is going well.
""")

# =========================================================================
# 23 — Section: reality check
# =========================================================================
s = section_slide(prs, "PART FIVE", "What is actually built",
                  "Implementation status, verification, and an honest account of "
                  "what is not yet known.")

# =========================================================================
# 24 — Implementation status
# =========================================================================
s = content("Implemented and running", kicker="Implementation status")
stat(s, M, Inches(1.75), Inches(2.6), "268", "backend tests (pytest)")
stat(s, Inches(3.65), Inches(1.75), Inches(2.6), "31", "frontend tests (Vitest)")
stat(s, Inches(6.55), Inches(1.75), Inches(2.6), "12", "API endpoints, all exercised")
stat(s, Inches(9.45), Inches(1.75), Inches(3.1), "19.1 ms", "median full fit analysis")
rows = [
    ["Capability", "Status"],
    ["Browser-side capture, pose and segmentation", "Working"],
    ["Measurement estimation with confidence and manual override", "Working"],
    ["3D body: 19 rings, superelliptical, measurement-driven", "Working"],
    ["3D garment: torso, yoke, sleeves, collar, hem, panels, seams", "Working"],
    ["Material model and material-aware deformation", "Working"],
    ["Clearance field, contact states, regional fit", "Working"],
    ["Fit score, size recommendation, cross-brand translation", "Working"],
    ["Barcode scan, size comparison, two-garment comparison", "Working"],
    ["Validation framework (no data collected yet)", "Built, empty"],
]
table(s, M, Inches(3.5), Inches(11.9), rows, [72, 28], size=12.5,
      row_h=Inches(0.335))
notes(s, """
Quote these numbers exactly — they were measured at the time the deck was built,
not estimated.

Static gates all pass: ruff, mypy in strict mode over 51 source files, oxlint,
and tsc. Plus 36 of 36 interface checks with no console, page or network errors.

If asked about performance: 19.1 ms is on a laptop with no dedicated GPU and no
CUDA. It was 80.9 ms until I profiled it — my first optimisation attempt
targeted the wrong thing entirely and achieved nothing. The real cost was
174,000 superellipse evaluations per analysis, mostly recomputing identical
shapes. Caching them gave a 4.2× improvement.
""")

# =========================================================================
# 25 — Validation
# =========================================================================
s = content("What is not yet known", kicker="Validation")
rect(s, M, Inches(1.7), Inches(11.9), Inches(1.5), SOFT, line=BAD, width=Pt(2))
text(s, Inches(0.95), Inches(1.95), Inches(11.4), Inches(1.15),
     "“No validation data has been collected. This system's measurement "
     "accuracy and size-recommendation accuracy are therefore unknown, and no "
     "figure for either should be quoted.”",
     size=18, colour=INK, font="Cambria", italic=True, line=1.28)
text(s, Inches(0.95), Inches(3.05), Inches(11.4), Inches(0.3),
     "— the literal response of GET /api/validation/status today",
     size=12, colour=MUTED, italic=True)
rows = [
    ["Term", "What it means here", "Status"],
    ["Demonstration", "The system runs and produces output", "Done"],
    ["Testing", "Automated checks that it computes what it was designed to",
     "299 tests passing"],
    ["Validation", "Comparison against independent ground truth", "Not started"],
    ["Real-world accuracy", "How well it works for actual users and garments",
     "Unknown"],
]
table(s, M, Inches(3.6), Inches(11.9), rows, [20, 52, 28], size=13,
      row_h=Inches(0.52))
text(s, M, Inches(6.35), Inches(11.9), Inches(0.6),
     "The framework computes error, bias, spread and size agreement — and "
     "refuses to call anything reportable below five observations of a site.",
     size=14, colour=BODY)
notes(s, """
Do not rush this slide, and do not apologise for it. Being able to say clearly
what you have not established is a strength, and examiners test for it.

The four-way distinction is the point: demonstration, testing, validation and
real-world accuracy get conflated constantly, and this project keeps them apart.
299 passing tests demonstrate that the system computes what it was designed to
compute. They do not demonstrate that those computations correspond to reality.

If pushed for a number: refuse politely. "I could compute one from five
observations, but it would be arithmetically valid and evidentially worthless,
which is why the framework won't report it either."
""")

# =========================================================================
# 26 — Provenance
# =========================================================================
s = content("Why the system reports 28% confidence", kicker="Data provenance")
rows = [
    ["Provenance", "Weight", "Meaning"],
    ["PHYSICALLY_MEASURED", "1.00", "A tape on the actual garment"],
    ["OFFICIAL_SIZE_CHART", "0.80", "The brand's published chart — describes the "
     "pattern, not the garment"],
    ["USER_ENTERED", "0.40", "Someone measured something; nothing verified how"],
    ["SYNTHETIC_DEMO", "0.00", "Constructed for demonstration. Contributes nothing, "
     "by design"],
]
table(s, M, Inches(1.75), Inches(11.9), rows, [26, 12, 62], size=13.5,
      row_h=Inches(0.52))
rect(s, M, Inches(4.15), Inches(11.9), Inches(2.15), SOFT, line=ACCENT, width=Pt(1.5))
text(s, Inches(0.95), Inches(4.4), Inches(11.4), Inches(0.35),
     "All 154 catalogue measurements are SYNTHETIC_DEMO",
     size=16, colour=ACCENT_DK, font="Cambria", bold=True)
text(s, Inches(0.95), Inches(4.82), Inches(11.4), Inches(1.35),
     "Putting invented numbers under a real brand's name would misrepresent that "
     "company's sizing, so the catalogue uses four fictional brands. The "
     "consequence is that the system reports 0% garment-data confidence and 28% "
     "overall — which is correct behaviour, not a defect. It is accurately "
     "reporting that it is working from demonstration data.\n\n"
     "Tape-measuring real garments is the single change that would move it.",
     size=14.5, colour=BODY, line=1.28)
notes(s, """
Turn the low number into evidence of good design rather than a weakness.

"A system that showed 85% confidence on invented data would be lying to you.
This one shows 28%, and the reason is visible in the interface."

If asked why not use real brand data: I'd need to physically measure the
garments, or transcribe published charts. Transcribing a chart is legitimate —
provenance OFFICIAL_SIZE_CHART, weight 0.8 — but I haven't done it, and I'm not
going to put invented numbers under a real company's name.
""")

# =========================================================================
# 27 — SMPL-X
# =========================================================================
s = content("Why not SMPL-X?", kicker="Design decision")
text(s, M, Inches(1.7), Inches(11.9), Inches(0.55),
     "Evaluated twice, declined twice — and the second evaluation made the "
     "case stronger, not weaker.", size=18, colour=INK, line=1.25)
card(s, M, Inches(2.5), Inches(3.75), Inches(2.5), "What it would give",
     "A convincing, literature-standard body. Pose. Interoperability with "
     "essentially all published 3D human work.", size=14)
card(s, Inches(4.79), Inches(2.5), Inches(3.75), Inches(2.5), "What it would cost",
     "Fitting a learned shape space replaces a MEASURED girth with a REGRESSED "
     "one — a downgrade in exactly the number the fit engine depends on.",
     size=14, title_colour=BAD)
card(s, Inches(8.83), Inches(2.5), Inches(3.75), Inches(2.5), "And the licence",
     "Non-commercial research and education only; model files are not "
     "redistributable. It would encumber any later product path.", size=14)
rect(s, M, Inches(5.25), Inches(11.9), Inches(1.1), SOFT, line=ACCENT)
text(s, Inches(0.95), Inches(5.48), Inches(11.4), Inches(0.8),
     "If pose ever becomes a requirement: add SMPL-X as an optional renderer, "
     "constrained to hit the measured girths, labelled as a visualisation rather "
     "than a reconstruction — and never let the fit engine read from it.",
     size=15, colour=INK, line=1.28)
notes(s, """
Expect this question, so pre-empt it. Examiners who know the field will ask why
you didn't use the standard model.

The argument is not that our model looks better — it doesn't. It's that this
system's entire claim is that it compares MEASURED quantities. By the second
evaluation the measurability invariant carried more, not less: seven trunk
levels, a garment anchored at six dimensions, a deformation budget spent against
a measured girth. Every one would become an estimate downstream of the shape
coefficients.

And the clincher: SMPL-X would not improve the garment side at all — which is
half the system, and the half a fitting service actually sells.
""")

# =========================================================================
# 28 — Limitations
# =========================================================================
s = content("Limitations, stated plainly", kicker="Limitations")
rows = [
    ["Area", "Limitation"],
    ["Validation", "No study conducted. Accuracy unknown; no figure claimed"],
    ["Garment data", "All 154 measurements synthetic; garment confidence 0%"],
    ["Population", "Adult male proportions only"],
    ["Shape parameters", "Reasoned with written rationales, not fitted to scan data. "
     "They change appearance, never a measured girth"],
    ["Cloth behaviour", "No drape, gravity, collision response or weave mechanics"],
    ["Collision", "Lateral extent comparison, not general mesh intersection"],
    ["Pose", "A single standing A-stance"],
    ["Garment types", "Upper body only: woven shirts and knit tees"],
    ["Construction", "Seams are traced, but no darts, seam allowances or grainlines"],
]
table(s, M, Inches(1.75), Inches(11.9), rows, [22, 78], size=13,
      row_h=Inches(0.44))
text(s, M, Inches(6.4), Inches(11.9), Inches(0.5),
     "Every one of these is recorded in the code and the documentation, not only "
     "on this slide.", size=14, colour=MUTED, italic=True)
notes(s, """
Go through this at a steady pace. Do not skip it and do not soften it.

The most common examiner trap is a student who claims more than they built. The
counter is to state the limits before being asked — it makes everything else you
claimed more credible.

If asked "which limitation worries you most?" — the validation one, without
hesitation. Everything else is a scope decision; that one is a gap in evidence.
""")

# =========================================================================
# 29 — Future
# =========================================================================
s = content("Where this goes next", kicker="Future research")
rows = [
    ["Direction", "What it needs", "Status"],
    ["Real-garment validation study", "Tape measurements of real garments and subjects",
     "Framework built; data outstanding"],
    ["Constrained parametric bodies", "SMPL-X fitting that preserves measured girths",
     "Investigated; deliberately deferred"],
    ["Cloth simulation", "A drape and collision solver", "Not started"],
    ["Differentiable physics", "Gradient-based fit optimisation", "Not started"],
    ["Photorealistic try-on", "Diffusion-based VTON, neural rendering", "Not started"],
    ["Female and lower-body garments", "New section models and ease bands", "Not started"],
]
table(s, M, Inches(1.75), Inches(11.9), rows, [26, 44, 30], size=13,
      row_h=Inches(0.5))
rect(s, M, Inches(5.15), Inches(11.9), Inches(1.2), SOFT, line=ACCENT, width=Pt(1.5))
text(s, Inches(0.95), Inches(5.36), Inches(11.4), Inches(0.35),
     "The most valuable next step is not code",
     size=16, colour=ACCENT_DK, font="Cambria", bold=True)
text(s, Inches(0.95), Inches(5.76), Inches(11.4), Inches(0.5),
     "Tape-measuring two or three real shirts and one real body would move the "
     "confidence figure further than any further modelling — and it is the one "
     "thing no amount of code can supply.", size=14.5, colour=BODY, line=1.25)
notes(s, """
Be explicit that none of these is claimed as done. The right-hand column exists
precisely to prevent future work reading as current functionality.

The closing point is a good one to leave in the examiner's mind: I know exactly
what the next step is, and it's unglamorous. That reads as maturity.
""")

# =========================================================================
# 30 — Demo
# =========================================================================
s = content("Live demonstration", kicker="Demo")
picture(s, F("app-overview"), Inches(0.85), Inches(1.6), width=Inches(6.6))
steps = [
    "**1. **Pick a demonstration body, or capture from two photographs.",
    "**2. **Review the measurements — every one is editable and carries a "
    "confidence.",
    "**3. **Choose a garment. The 3D view and the fit panel update together.",
    "**4. **Switch size: watch the heatmap and the explanation change.",
    "**5. **Switch to the stretch tee — same body, different fabric behaviour.",
    "**6. **Cross-brand: the same body against every brand's own measurements.",
]
bullets(s, Inches(7.8), Inches(1.75), Inches(4.8), Inches(4.2), steps, size=14,
        gap=11)
text(s, Inches(7.8), Inches(5.55), Inches(4.8), Inches(0.8),
     "Everything runs locally: FastAPI on 127.0.0.1 serving the built frontend. "
     "No network dependency.", size=13, colour=MUTED, italic=True, line=1.25)
notes(s, """
Have the app already running before you start — don't start the server on stage.

Order matters: show the good fit FIRST so the audience sees green, then switch to
size S so the red is a contrast. If you show red first it just looks broken.

The single most convincing moment is switching between the woven shirt and the
stretch tee at similar tightness and pointing at the deformation panel text
changing. That's the material model doing visible work.

If the 3D view is slow to appear, keep talking — it's WebGL warming up, not a
failure.
""")

# =========================================================================
# 31 — Close
# =========================================================================
s = content("What Vitruvian is", kicker="Conclusion")
text(s, M, Inches(1.85), Inches(11.9), Inches(1.5),
     "A garment fit system that computes rather than predicts, and that can show "
     "you every step of its reasoning in centimetres you could check with a tape.",
     size=26, colour=INK, font="Cambria", line=1.25)
card(s, M, Inches(3.6), Inches(3.75), Inches(2.4), "One representation",
     "The same measured cross-sections serve the measurement, the 3D picture and "
     "the fit calculation — so the picture and the numbers cannot disagree.",
     size=14)
card(s, Inches(4.79), Inches(3.6), Inches(3.75), Inches(2.4), "Privacy by structure",
     "Photographs never leave the browser, and no body measurement is stored. "
     "The server has no field that could accept an image.", size=14)
card(s, Inches(8.83), Inches(3.6), Inches(3.75), Inches(2.4), "Honest about limits",
     "299 tests show it computes what it was designed to. They do not show it "
     "matches reality — and the system says so itself.", size=14)
notes(s, """
Close on the honesty point, not the technology. It's the most distinctive thing
about the project and the thing most likely to be remembered.

"I'd rather hand you a system that tells you it's working from demonstration data
than one that shows you a confident number it hasn't earned."

Then stop talking and take questions.
""")

# =========================================================================
# 32 — Q&A
# =========================================================================
s = prs.slides.add_slide(prs.slide_layouts[6])
rect(s, 0, 0, W, H, NAVY)
text(s, M, Inches(3.0), Inches(9.0), Inches(1.0), "Questions",
     size=44, colour=WHITE, font="Cambria", bold=True)
rect(s, M, Inches(4.3), Inches(1.1), Pt(3), ACCENT)
text(s, M, Inches(4.7), Inches(9.5), Inches(0.6),
     "Project Vitruvian  ·  Rahul Anand  ·  September 2026",
     size=15, colour=MUTED)
notes(s, """
Questions to be ready for:

Q: How accurate is it?
A: Unknown, and I won't quote a figure. The framework to measure it is built and
   reports that no data has been collected.

Q: Why not deep learning for the measurements?
A: MediaPipe is a learned model — it's doing the pose and segmentation. What I
   didn't do is learn the girth regression, because a geometric derivation from
   width and depth is explainable and a regression wouldn't be.

Q: Does it work for women?
A: No. The section model assumes adult male proportions; bust shaping alone makes
   the chest cross-section a poorer model. It would produce numbers, and they
   would not be trustworthy.

Q: What was the hardest bug?
A: The two routes disagreeing by 0.45 cm. It passed every test, looked fine on an
   average body, and was only visible on an unusual one.

Q: How long did it take?
A: Roughly twelve weeks, in the order shown in the project plan.
""")

prs.save(str(OUT))
print(f"wrote {OUT}  ({len(prs.slides._sldIdLst)} slides)")
