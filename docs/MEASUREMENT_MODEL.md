# Measurement model

How Project Vitruvian turns two photographs into body measurements, and what
that process can and cannot be trusted to do.

---

## 1. The pipeline

```
front + side photograph  (never leaves the browser)
   │
   ├─ MediaPipe Pose Landmarker  ──▶ 33 landmarks, each with a visibility score
   └─ MediaPipe Selfie Segmenter ──▶ person-probability mask
                                        │
                          silhouette width profile
                          (torso width at 201 heights)
   ═══════════ only numbers cross to the server ═══════════
                                        │
   stated height ──▶ centimetres per pixel
                                        │
   landmarks ──▶ body levels ──▶ widths (front) + depths (side)
                                        │
                             elliptical girths
                                        │
                    measurements, each with a method and a confidence
```

---

## 2. Scale calibration

Everything rests on one number the user types: their height.

```
centimetres per pixel = height_cm / subject_pixel_height
```

`subject_pixel_height` is the distance from the topmost to the bottommost row
of the segmentation mask — the crown of the head to the soles of the feet.
The mask is used rather than landmarks because MediaPipe has no landmark at
the top of the head.

**Assumptions this makes**, all of which the capture guidance asks for and the
quality assessment checks:

- the subject is standing upright and fully in frame
- the camera is square to them, not above or below
- the subject is far enough away that perspective foreshortening is small

**Consequence:** an error in the stated height scales *every* measurement
proportionally. A user who overstates their height by 3% gets a chest
measurement 3% too large. This is why the interface calls height "the
calibration input" rather than just another field.

---

## 3. Isolating the torso

A row scan across the mask returns the full width of everything at that
height — including the arms. For a person standing with their arms down, the
chest row measures roughly 20 cm wider than their chest.

The extractor instead measures **the run of foreground pixels containing the
body's midline**, where the midline is the mean x of the shoulder and hip
landmarks. When the arms are held slightly away from the body there is a gap
of background between arm and torso, so the run terminates at the torso edge.

This is why the capture instructions ask for arms held away from the sides —
it is not a stylistic preference, it is the condition that makes the chest
measurable. When the extractor detects that the torso run occupies more than
92% of the row's total foreground, it concludes the arms have merged and warns
the user.

Between the legs the midline falls on background; there the extractor takes
the widest run in the row instead of reporting zero.

---

## 4. Girth from width and depth

A body cross-section is modelled as an ellipse: width from the front view,
depth from the side view. Its circumference is the ellipse's perimeter, for
which there is no closed form, so **Ramanujan's second approximation** is used:

```
P ≈ π · [ 3(a + b) − √((3a + b)(a + 3b)) ]
```

where `a` and `b` are the semi-axes. Its error is below one part in 10⁷ for
the aspect ratios a torso produces — negligible beside the error in the
inputs.

This technique is **established, not novel to this project**. See Aslam et
al., *Automatic measurement of anthropometric dimensions using frontal and
lateral silhouettes*, IET Computer Vision 11(6), 2017, where the ellipse model
is reported as the shape model with the smallest mean absolute error against
manual measurement.

### The shape coefficient

A torso is not an ellipse. The back is flatter than the front, and the waist
section is closer to a rounded rectangle. A per-site coefficient `k` absorbs
that difference:

```
girth = k · P(width/2, depth/2)
```

`k` defaults to **1.0** — the pure geometric result, with no correction
applied — so an uncalibrated system reports what the model actually says
rather than a number tuned to look right.

### Personal calibration

Given one real tape measurement, `k` is solved for that person:

```
k = measured_girth / P(width/2, depth/2)
```

and applied to **all** their cross-sections. This is a far better use of a
single tape measurement than overwriting one value: the discrepancy it reveals
is a property of the person, not of the site they happened to measure.

Worked example, from the reference capture:

```
Uncalibrated chest estimate : 99.6 cm
Tape measurement            : 103.5 cm
Solved shape coefficient    : 1.0388

SITE       BEFORE    AFTER    DELTA
Chest        99.6    103.5     +3.9
Waist        88.6     92.0     +3.4
Hip          96.8    100.5     +3.8
```

Two properties worth noting:

- **Width and depth are not altered.** They came from the silhouette and were
  not the source of the error. What `k` corrects is the assumption that the
  outline between them is an ellipse, so it is stored on the section and the
  girth becomes `k × P` rather than `P`.
- **Calibrating twice converges rather than compounding.** The coefficient is
  always solved against the *uncalibrated* geometry, so re-entering the same
  tape value is a no-op. This is covered by a test.

Exposed at `POST /api/measurement/calibrate`.

---

## 5. Where each measurement is taken

Body levels are expressed as fractions of the shoulder-to-hip distance, so
they transfer between people of different proportions.

Levels depend on the body type the capture declares.

| Level | Male | Female | Reasoning |
|---|---|---|---|
| Chest / bust | 0.20 | 0.17 | The fullest trunk level. Higher on a female body, where the fullness is carried at the bust point rather than spread across the upper chest |
| Waist | 0.68 | 0.62 | The natural waist. Higher on a female body, which narrows sooner below the bust |
| Hip | 1.08 | 1.14 | *Below* the hip landmarks, which mark the joint rather than the widest circumference. Lower on a female body |

These are **project assumptions informed by adult proportion**, not values
from an anthropometric survey. They are the constants a validation study
would tune, which is why they live in one module with their rationale
attached.

The shoulder correction and the assumed depth-to-width ratios follow the body
type too. The ratios are read from the body model's own section table rather
than kept separately, so a single-photograph capture and the rendered body
cannot come to disagree about the shape of the same person.

### The neck is deliberately not measured

A horizontal scan cannot separate the neck from the shoulders: the transition
happens over a few percent of body height, so any row sampled there includes
shoulder mass.

The precision pass was the right moment to re-check this, since sub-pixel
edges and band medians both made the width profile considerably more precise.
`tests/domain/test_neck_exclusion.py` measures the problem rather than
restating it, on a silhouette with a realistic neck-to-shoulder transition:

| Level | Width change per 1% of body height |
|---|---|
| Neck | 4.9 cm |
| Chest | 1.3 cm |
| Hip | 0.3 cm |
| Waist | 0.2 cm |

The neck sits at the foot of the steepest slope in the whole silhouette, and
the slope is **one-sided**: a level placed slightly high changes the width
hardly at all, while one placed slightly low picks up trapezius and then
shoulder. Half a percent of body height — under a centimetre on a 175 cm
subject, comfortably inside the error of placing a level from pose landmarks
— moves the neck girth by more than 10 cm, while the same displacement at
the chest costs under 3 cm.

Because the error is one-sided it is a **bias, not noise**, so neither
averaging more photographs nor measuring the edge more precisely removes it.
Precision about the wrong height is still the wrong answer.

Neck girth is therefore **not estimated at all**. Collar fit is skipped, with
a stated reason, unless the user enters a tape measurement. A skipped
dimension is worth more than a confidently wrong one.

---

## 6. Linear measurements

**Shoulder width** is the measurement the fit engine treats as a hard
constraint, and it needs two corrections before it is comparable to a shirt's
shoulder seam:

```
tailor_shoulder = (landmark_span + 5 cm) × 1.08
```

1. **+5 cm**: MediaPipe places its shoulder landmarks at the glenohumeral
   joint, roughly 2–3 cm inboard of the acromion on each side.
2. **×1.08**: a tape following the curve of the back travels further than a
   straight line through the body.

Two separate physical effects, applied in order. Collapsing them into a single
multiplier would scale the joint offset with body size, which is wrong.

> **Both constants are modelling assumptions, not measured values.** Because
> the shoulder can veto a size, an error here propagates into every
> recommendation. This is the single highest-value quantity to calibrate
> against a real tape measurement.

**Sleeve length** is measured along the bend of the arm — shoulder to elbow to
wrist — not shoulder to wrist in a straight line, matching how a sleeve is
measured. Averaged over both arms where both are visible.

**Upper arm girth** is the weakest estimate the engine produces. The
silhouette profile follows the torso, so it carries no arm width; the value is
derived from upper-arm length by proportion and reported at 40% of the
capture's confidence. Its note says so.

---

## 7. Confidence

Five components, each computed from something observable:

| Component | Source | Weight |
|---|---|---|
| Landmark visibility | MediaPipe's own per-landmark scores, over the eight landmarks the engine uses | 3 |
| Pose squareness | Shoulder- and hip-line tilt from horizontal | 2 |
| Framing | Fraction of frame height the subject occupies | 2 |
| Depth source | Whether depth was measured or assumed | 2 |
| View consistency | Whether the two views agree on the subject's framed height | 1 |

They are combined as a **weighted geometric mean**, not an arithmetic one.
With an arithmetic mean, six good components outvote one bad one — a capture
whose landmarks were barely detected still reported 89% confidence. A
measurement is only as trustworthy as its weakest load-bearing input, and a
geometric mean has exactly that property: as any factor approaches zero, so
does the result.

A component that cannot be computed is reported as **unavailable** rather than
scored as either good or bad.

---

## 8. Degrading without a side view

With only a front photograph, depth is unknown. Rather than failing, the
engine assumes a depth-to-width ratio per level (chest 0.72, waist 0.78, hip
0.75), marks the method as `depth assumed`, notes that a side photograph would
replace the assumption, and multiplies confidence by 0.6.

Those ratios are **plausible values for an adult male torso chosen by this
project**, not survey data.

---

## 8b. Silhouette precision

Two properties of the width profile, both in
`frontend/src/features/capture/extract.ts`.

**Sub-pixel edges.** The segmenter returns a *confidence* mask, which
MediaPipe hands back at the input image's resolution after upsampling from the
model's own — verified in-browser: a 3024x4032 photograph yields a
3024x4032 mask. Each body edge therefore arrives as a ramp rather than a step.
Counting pixels above a threshold discards that ramp and rounds the edge
inward to the last pixel above 0.5; interpolating the crossing keeps it.

On a hard binary mask the interpolation returns exactly the pixel count it
replaces, so this is a strict refinement rather than a change of definition
— asserted directly, so nothing that worked before can move.

**Band medians.** Each of the 201 profile samples is the median of every mask
row in its slice, not the width of one row. The engine reads a single height
off this profile and turns it into a girth, so one bad row — a shadow, a
background object brushing the arm — would otherwise corrupt a measurement
outright. A median is unmoved by a minority of bad rows where a mean is not.
The band has a floor of three rows; a well-framed capture gives ten or more.

---

## 8c. Quality gating

Quality was always scored. Until Release 2 it was not **acted on**: a capture
whose `pose_squareness` or `view_consistency` scored zero took the geometric
mean to zero, and the engine still returned a full set of girths — each
with a method string and a confidence of 0.0 — which the application went
on to recommend a size from. Scoring the problem was never the gap.

Three hard floors, checked **per component rather than on the weighted
average**, because five good components outvote one that has failed and that
is exactly the capture which must not produce a number:

| Check | Floor | Why |
|---|---|---|
| `landmark_visibility` | 0.40 | Every level is placed from the shoulder and hip landmarks. If the model cannot see them, the levels are guesswork |
| `framing` | 0.35 | Too few pixels per centimetre to resolve a level. Precision cannot invent resolution that was never captured |
| `overall` | 0.35 | Catch-all, for captures that fail in no single way |

A capture below a floor is refused with the specific fault named and the
action that fixes it. Between the floor and 0.60 the result is returned marked
`provisional`, and the interface says the figures are rough.

For reference, measured on the synthetic fixtures: a clean two-view capture
scores 0.98, a clean front-only capture 0.86.

---

## 8d. Pose model choice

MediaPipe publishes three pose variants. This project uses `full` (9.0 MB).
`heavy` (29.2 MB) can be fetched with `npm run fetch:models -- --all` and
selected with `VITE_POSE_MODEL=heavy`.

**No accuracy comparison between them has been made**, because making one
needs photographs of people whose real measurements are known and this project
has none — the same reason no accuracy figure appears anywhere else.
`frontend/src/features/capture/modelBench.ts` is a committed harness that
measures what can be measured and reports what cannot: with no person in the
frame the landmark stage never runs, so it marks its own latency figure
unrepresentative rather than letting it be quoted.

Measured: `heavy` is a 3.2x download. First load including transfer was 263 ms
against 1034 ms; from the browser cache both sat near 400 ms, so nearly all of
the gap is transfer — paid once per visitor, on whatever connection they
have.

The default is therefore unchanged. That is a decision about a known cost
against an unmeasured benefit, not a finding that `full` is as good.

---

## 8e. Measuring a leg

Until the extractor could separate the two legs there was no way to measure a
thigh at all, and the reason is worth stating because it is not obvious.

The width profile follows the run of silhouette containing the body's
**midline**. That is correct for a torso. Below the crotch the midline is the
*gap between the legs*, so the fallback took the widest run in the row and
called it the body - which measures one leg and labels it the whole person.

The extractor now returns every run in a row. Where two runs of comparable
width are present they are a pair of legs, and one leg's width is recorded.
Where the legs are touching there is a single wide run and no honest way to
halve it, so the profile carries a **gap** rather than a number, and the
engine returns nothing for that level.

A zero is not a leg with no width. Conflating the two would report an ankle
girth of zero on somebody standing with their feet together.

| Level | Fraction of standing height | Depth-to-width assumed |
|---|---|---|
| Thigh | 0.58 | 0.92 |
| Knee | 0.73 | 0.88 |
| Ankle | 0.93 | 0.78 |

Leg girths are reported at markedly lower confidence than trunk girths, and
the reason is structural rather than cautious: **a side photograph cannot
supply a leg's depth**, because in profile the two legs overlap completely.
There is no second view to fall back to, so the ratio is an assumption with no
measured alternative. With no leg profile at all the engine estimates nothing
rather than guessing from the hip.

---

## 8f. Asking the model twice

A pose model reports a visibility score. That says how clearly it thinks it
can see a point; it says nothing about whether the point is in the right
place. Those are different questions and only the second matters for a
measurement.

Each photograph is therefore run through the pose model twice: once as given,
once horizontally mirrored with the result flipped back and the left/right
landmark indices swapped. A pose model is not symmetric - it is trained on
photographs of people, and people are photographed in habitual ways - so the
two passes disagree slightly.

The midpoint is taken as the estimate. The distance between the passes is kept
as a **stability figure**, and it lowers the confidence of everything measured
from an unstable landmark, on a linear ramp between 0.4% and 3% of image size.

What this is and is not:

* It is test-time augmentation, a standard technique and not a clever one.
* It reduces **variance**. It cannot remove **bias**: if both passes are wrong
  in the same direction they will agree confidently, and the stability figure
  will say the capture was fine.
* It is therefore reported rather than folded invisibly into a score, and it
  degrades to a single pass where `OffscreenCanvas` is unavailable.

No claim is made that this produces exact landmarks. It produces more stable
ones, and an honest signal about when they are not.

---

## 9. Validation status

**The engine has been validated by round trip against synthetic silhouettes**:
a body of known dimensions is rendered to a width profile and recovered to
within 0.5%. That proves the geometry is implemented correctly.

**It has not been validated against real photographs or real bodies.** No
accuracy figure is claimed anywhere in the system or its interface, because
none has been earned. A validation study would need:

- a sample of subjects measured by tape by a consistent operator
- captures under varied lighting, backgrounds and clothing
- error reported per measurement site, with bias and spread separated
- confidence calibration checked — do low-confidence captures actually have
  larger errors?

Until then, every value is labelled `estimated`, carries the method that
produced it, and can be overridden by the user.
