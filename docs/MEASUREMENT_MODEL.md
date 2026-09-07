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

| Level | Fraction of shoulder→hip | Reasoning |
|---|---|---|
| Chest | 0.20 | The fullest part of the chest, the level a shirt's chest measurement corresponds to |
| Waist | 0.68 | The natural waist, above the hip bones |
| Hip | 1.08 | *Below* the hip landmarks, which mark the joint rather than the widest circumference |

These are **project assumptions informed by adult proportion**, not values
from an anthropometric survey. They are the constants a validation study
would tune, which is why they live in one module with their rationale
attached.

### The neck is deliberately not measured

A horizontal scan cannot separate the neck from the shoulders: the transition
happens over a few percent of body height, so any row sampled there includes
shoulder mass. The girth it produced was around 10 cm too large — enough to
score collar fit at zero on every size and drag recommendations a full size
down.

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
