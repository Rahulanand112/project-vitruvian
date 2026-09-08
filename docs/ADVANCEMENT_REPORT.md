# 3D body + garment advancement — final report

Work carried out on `feat/advanced-3d-geometry`, merged to `master` as
`94ebd9f`. This report covers what changed, what was already there, what is
solid, what is provisional, and what it cost.

---

## 1. What was already present before this work

Worth stating plainly, because a report that implies everything is new is a
misleading report.

- The measurement pipeline: browser-side MediaPipe pose and segmentation,
  scale calibration, silhouette widths, elliptical girth estimation with
  per-measurement confidence.
- The fit engine in full: ease bands per garment class and fit intent,
  stretch-as-relief material handling, weighted scoring, the critical-shoulder
  veto, verdict capping by worst dimension, and the complete computation
  trace.
- Size recommendation and cross-brand translation.
- A 3D body view, lofted through **elliptical** cross-sections, with a garment
  shell and a per-region colour.
- The whole trace-as-interface idea, and the client-side privacy split.

The fit engine's arithmetic is **unchanged by this work**. That was
deliberate.

## 2. What is newly implemented

### Backend

| Component | What it does |
|---|---|
| `geometry.py` (extended) | Superellipse point, perimeter by numerical integration over 720 samples, and axis solving for a target girth |
| `bodymodel/surface.py` | Per-level shape table with written rationales, asymmetric superelliptical outline sampling, body surface assembly, garment shell, clearance field |
| `fit/geometry.py` | Reduces a clearance field to reportable per-region facts, including which direction the narrowest gap faces |
| `services/geometry.py` | Builds one body surface per request and reuses it across every size |
| `api/routes/surface.py` | `POST /api/bodymodel/surface` returning body, garment and clearance together, sampled identically so they are comparable |
| `fit/trace.py` | `ClearanceSummary` / `RegionClearance` on the result |
| `fit/engine.py` | `analyse_size` and `analyse_garment` accept an optional clearance, injected via a lookup |

### Frontend

| Component | What it does |
|---|---|
| `surfaceGeometry.ts` | Lofts server-sampled outlines, centripetal Catmull-Rom subdivision, continuous clearance colour ramp with height interpolation |
| `BodyView.tsx` | Rewritten to render from surfaces rather than recomputing ellipses in the browser; per-vertex clearance colouring; rebalanced lighting |
| `FitPanel.tsx` | "Where it sits closest" section |

### The representation change

Sections were ellipses. They are now **asymmetric superellipses**: an exponent
per level flattens the sides (a waist is closer to a rounded rectangle than an
ellipse) and a `front_ratio` splits the depth about the body axis (a chest
projects further forward than the back projects behind).

The invariant survived intact: **every outline is scaled until its perimeter
equals the measured girth.** Shape parameters decide what a section looks
like; they never decide how big it is.

### The clearance field, and the decision not to score it

Both surfaces are sampled at the same angular resolution about the same axis,
and the body radius is subtracted from the garment radius at every angle of
every level.

The design decision that matters most here is that **clearance does not affect
the fit score.** It is computed from the same girths the ease figures come
from — mean clearance is ease / 2π, asserted to within 0.05 cm — so scoring it
would count one measurement twice while looking like independent
corroboration. `test_clearance_does_not_change_the_score` asserts the scores
are identical with and without geometry attached.

What it genuinely adds is **direction**. "+16 cm of chest ease" is one number
for a whole circumference. The clearance field can say the narrowest part of
that gap is 1.7 cm and faces the front, because the chest projects forward
more than the shirt does. The panel says so, and says in as many words that
the score is unchanged by it.

## 3. Defects found and fixed

Four were found by looking at the running application rather than by any test.

1. **Shoulder width fed in as a girth.** A span is not a circumference; it
   made the garment shell balloon. Removed from the clearance levels.
2. **Interpolation only between measured sections**, with the derived shoulder
   inserted afterwards, produced the girth sequence 39 → 59 → **115** → 79 →
   100 down the body, which rendered as a disc. Fixed by interpolating over
   the combined stack after sorting by height.
3. **Collar included in the garment shell.** It interpolated 41 cm at the
   collar up to 116 cm at the chest straight through the shoulders, painting a
   false red band across a garment that fits.
4. **Terraced shoulders.** `subdivideSurface` eased each segment with
   smootherstep, which has a zero derivative at *both* ends — so the surface
   flattened at every control ring and steepened between them, giving a
   horizontal ridge per ring. Most visible where the body goes from a 13 cm
   neck to a 46 cm shoulder in about 8 cm of height. Replaced with centripetal
   Catmull-Rom. Slope uniformity on that segment improved from 14× to 4.3×.

Plus two smaller ones: discrete colour bands produced stair-stepping that read
as features of the body (replaced with a continuous ramp), and the rear fill
light was less than half the key light and strongly blue, leaving the back of
the heatmap too dark to distinguish red from green — one camera drag away.

## 4. What is provisional

Stated so nobody mistakes a plausible number for a validated one.

- **The shape table is unvalidated.** The exponents (2.0–2.5) and front ratios
  (0.47–0.58) are reasoned choices with written rationales, not fitted
  parameters. No scan data was used to derive them and none was available.
  They change what the body looks like, not any measured girth, so they cannot
  corrupt the fit result — but they are not evidence about human anatomy.
- **The derived shoulder level** sits at 19% of body height with depth at 86%
  of the chest's. Both are assumptions.
- **The garment shell between anchor levels** is interpolated and then held
  constant, which is why it renders with straight sides.
- **Clearance is a distance, not a force.** It is not strain, pressure, or
  contact force. Nothing here models fabric mechanics.

## 5. Technologies introduced

**None.** No new runtime dependency was added on either side. The superellipse
work is `math`; the spline is arithmetic. This was a deliberate constraint:
the project still runs on the ASUS without CUDA and on the M4, and the install
is unchanged.

## 6. Tests

| | Before | After |
|---|---|---|
| Backend | 126 | **182** |
| Frontend | 12 | **20** |

New backend coverage: superellipse geometry, surface assembly, the ring-spike
regression, the collar-exclusion regression, clearance summarisation,
direction naming including the wrap at 355°, the ease/2π agreement, and the
score-invariance property.

New frontend coverage: rings survive subdivision byte-identical, no
overshoot, no terracing, monotonic height, and colour-ramp continuity.

`ruff`, strict `mypy`, `oxlint` and `tsc` are clean.

## 7. Performance

Measured on the ASUS (i9-13900H, no CUDA), median of 30 requests:

| Operation | Median | p95 |
|---|---|---|
| `POST /api/fit/analyse` (now includes clearance) | 9.6 ms | 11.0 ms |
| `POST /api/bodymodel/surface`, body only | 3.7 ms | 4.1 ms |
| `POST /api/bodymodel/surface`, body + garment | 7.6 ms | 9.2 ms |
| `analyse_garment` without geometry | 0.2 ms | 0.3 ms |
| `analyse_garment` with clearance | 2.3 ms | 3.0 ms |
| `build_body_surface`, 64 angles | 1.1 ms | 1.2 ms |

Geometry adds about **2 ms** to a full four-size analysis. The fit response
grew to roughly 40 KB because it now carries per-region clearance for every
size. Neither is close to mattering at this scale, and the body surface is
built once per request rather than once per size.

## 8. Visual verification

Nineteen views were captured from the running application after the merge and
inspected: body alone from three angles, the garment shell, tight / normal /
loose fits, the shell toggled off, section rings, a knit and a woven, three
different body presets, the size comparison and the cross-brand panel, and the
heatmap from front and back.

Spot checks against theory: size S reports −0.2 cm at the chest and renders
red there; size L reports +1.7 cm and renders amber-to-teal; mean clearance
matches ease / 2π.

## 9. Recommended next step

**Get real measurements into it.** The system's largest weakness is not its
geometry — it is that the catalogue is four fictional brands marked
`SYNTHETIC_DEMO`, which is why it honestly reports 0% garment-data confidence
and 28% overall. Tape-measuring two or three real shirts, and one real body,
would move the confidence figure more than any further modelling work, and it
is the one thing no amount of code can supply.

After that, in order:

1. **Limb and armhole geometry.** Arms are still capsules and the shoulder
   region is the crudest part of the body. This is a sectioning problem, not a
   model-class problem, and would improve the render more per hour than
   anything else.
2. **Do not adopt SMPL-X as the body representation** — see
   [SMPL_INVESTIGATION.md](SMPL_INVESTIGATION.md). If visual quality becomes
   the priority, add it as an optional renderer constrained to hit the
   measured girths, and never let the fit engine read from it.
3. **Drape** is the honest gap on the garment side, and neither the current
   shell nor SMPL-X addresses it. It needs a cloth simulator, which is a
   different project.
