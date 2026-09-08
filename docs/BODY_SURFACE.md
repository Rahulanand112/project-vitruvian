# The body and garment surfaces

How measurements become geometry, and how geometry becomes a clearance field.

This document covers the layer added in the 3D advancement work:
`app/domain/bodymodel/surface.py` on the server and
`features/body3d/surfaceGeometry.ts` in the browser.

---

## 1. Why sections are not ellipses any more

The original model treated every body level as an ellipse. That is a fair
approximation of a neck and a poor one of a waist, which is flatter-sided and
wider than it is deep, and a poor one of a chest, which projects further
forward of the spine than the back projects behind it.

Two changes address that.

### Superelliptical outlines

Each level is a **superellipse**:

```
|x/a|^n + |z/b|^n = 1
```

`n = 2` is an ellipse. Higher `n` flattens the sides towards a rounded
rectangle. The exponents used are per-level and each carries a written
rationale in `SHAPES`:

| Level | `n` | Why |
|---|---|---|
| Neck | 2.00 | Close to circular; an ellipse already fits |
| Shoulder | 2.50 | Broad and flat across |
| Chest | 2.30 | Rounded, slightly flattened at the back |
| Underbust | 2.35 | Narrower, less forward projection |
| Waist | 2.50 | The flattest-sided trunk section |
| Abdomen | 2.20 | Carries volume forward |
| Hip | 2.20 | Rounded, widest at the sides |

A superellipse has no closed-form perimeter, so it is integrated numerically
over 720 samples.

### Front/back asymmetry

Each section has a `front_ratio` splitting its depth about the body axis. The
chest is 0.56 — 56% of its depth in front of the axis — because the chest
projects forward while the back is comparatively flat. The abdomen is 0.58,
the strongest forward bias of any trunk section. The hip is 0.47, biased
backwards.

Front and back are sampled as two half-superellipses sharing a width, joined
on the left–right axis, so the section can be asymmetric front-to-back without
a discontinuity in width.

## 2. The invariant that survives all of it

**Every outline is scaled until its perimeter equals the measured girth.**

`scale_outline_to_girth` does this unconditionally, after the shape has been
constructed. So the exponent and the front ratio decide *what the section
looks like*; they never decide *how big it is*. A chest measured at 100 cm
renders as an outline of perimeter 100 cm, whatever shape parameters are in
force.

This is what lets the same object serve measurement, rendering and fit at
once. Change the shape table and the picture changes; the girths do not.

## 3. Which levels exist

The stack combines:

- **Measured** levels — neck, chest, waist, hip — one per body measurement
  actually supplied.
- **One derived** level — the shoulder, placed at 19% of body height, its
  width from the shoulder measurement and its depth at 86% of the chest's.
- **Interpolated** levels — inserted between the above, two per gap, so the
  lofted surface has something to follow.

Interpolation happens **over the combined stack, after sorting by height**.
That ordering was a bug once: interpolating only between measured sections and
then inserting the shoulder produced the girth sequence 39 → 59 → **115** →
79 → 100 down the body, which rendered as a disc. `test_surface.py` now
asserts that no ring's girth exceeds both of its neighbours.

## 4. The garment surface

Built by `build_garment_surface` from the garment's **own** measurements, not
by scaling the body. A shirt cut with a straight side seam does not follow the
wearer's waist, and the render shows that.

Only three dimensions anchor it: chest, waist and hem. Two exclusions are
deliberate and were both mistakes at some point:

- **Shoulder width is a span, not a circumference.** Feeding it in as a girth
  made the shell balloon across the shoulders.
- **Collar is a girth, but a neck girth.** Including it interpolated 41 cm at
  the collar up to 116 cm at the chest straight through the shoulder region,
  painting a false red band across a garment that fits. There is a regression
  test named after exactly this.

Between and beyond those anchors the shell is interpolated and then held
constant, which is why it renders with straight sides. That is a faithful
picture of what is known, not a simulation of drape — see
[LIMITATIONS.md](LIMITATIONS.md).

## 5. The clearance field

`clearance_between` samples both surfaces at the same angular resolution about
the same axis and subtracts, ray by ray:

```
clearance(level, angle) = garment_radius - body_radius
```

A negative value means the garment outline passes inside the body outline.

**This is a geometric distance between two surfaces. It is not a strain, a
pressure, a contact force, or any physical quantity.** Nothing here models
fabric behaviour.

### What it adds, and what it does not

The clearance field is computed from the same girths the ease figures come
from. Relationship, for a level with ease `E`:

```
mean clearance ≈ E / 2π
```

which `test_fit_geometry.py` asserts to within 0.05 cm. So clearance carries
**no independent information about magnitude**. Using it to adjust a fit score
would count one measurement twice while looking like corroboration.

What it does add is **direction**. An ease of +16 cm at the chest is one
number for a whole circumference. The clearance field can say the narrowest
part of that gap sits at the front, at 1.7 cm, because the chest projects
forward more than the shirt does.

That is why the fit engine accepts a `ClearanceSummary` and reports it, but
the score is arithmetically identical with and without it — asserted by
`test_clearance_does_not_change_the_score`.

Only levels corresponding to a real body site are summarised. The field also
contains rings interpolated for rendering, and naming "chest-waist-1" in an
explanation would present a rendering artefact as an anatomical finding.

## 6. Rendering

`loftSurface` builds one closed mesh through the stack with per-vertex
colours, so the heatmap varies *around* a level as well as down the body —
which is what makes it a clearance field rather than a per-region label.

Two details worth recording because both were defects first:

**The colour ramp is continuous.** Discrete bands were tried and produced
stair-stepping that the eye reads as features of the body rather than of the
scale.

**Subdivision uses centripetal Catmull-Rom, not an ease curve.** The first
version eased each segment with smootherstep, which has a zero derivative at
*both* ends — so the surface flattened at every control ring and steepened
between them, rendering a horizontal terrace at each ring. It was most visible
across the shoulders, where the body goes from a 13 cm-wide neck to a 46 cm
shoulder in about 8 cm of height. A spline is continuous in slope *through*
its control points. Measured on that segment, slope uniformity improved from
14× to 4.3×.

The centripetal parameterisation is used rather than the uniform one because
uniform Catmull-Rom overshoots when control points are unevenly spaced, and
this stack is exactly that. An overshoot would render a body wider than any
measurement supports, which the "does not overshoot" test forbids.

Interpolated rings are inserted *between* the backend's rings and never
replace them: `subdivideSurface` is asserted to leave every original outline
byte-identical. A renderer that quietly moves a measured ring is showing a
body nobody measured.
