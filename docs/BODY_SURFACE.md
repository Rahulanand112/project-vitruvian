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
- **Derived** levels — the shoulder, placed at 19% of body height, its width
  from the shoulder measurement and its depth at 86% of the chest's; and the
  abdomen at 43.5%, between the waist and the hip.
- **Interpolated** levels — inserted between the above, two per gap, so the
  lofted surface has something to follow.

### The abdomen

Its girth is the plain waist-to-hip interpolation. **No bulge factor is
applied**, because how far a given abdomen exceeds that line is exactly what a
measurement would have told us, and nothing measures it.

What the level contributes is shape, not size. The same perimeter is
redistributed through the abdomen's own profile, whose forward bias (0.58) is
stronger than the waist above (0.52) or the hip below (0.47). On the reference
body that pushes the trunk 2.2 cm further forward at that height than a
straight waist-to-hip run would, which is visible in the clearance field at
the front of a shirt.

Section shape is interpolated between levels rather than inherited from the
one above. Inheriting it stepped the forward bias from 0.58 to 0.47 across a
single ring below the abdomen and creased the surface; blending drops the
largest step from 0.110 to 0.037.

Interpolation happens **over the combined stack, after sorting by height**.
That ordering was a bug once: interpolating only between measured sections and
then inserting the shoulder produced the girth sequence 39 → 59 → **115** →
79 → 100 down the body, which rendered as a disc. `test_surface.py` now
asserts that no ring's girth exceeds both of its neighbours.

## 4. The garment shell

Built by `build_garment_shell` from the garment's **own** measurements, not by
scaling the body. A shirt cut with a straight side seam does not follow the
wearer's waist, and the render shows that.

| Dimension recorded | What it shapes |
|---|---|
| chest / waist / hem width | the torso's girth at those levels |
| shoulder width | the width of the torso's top ring |
| body length | where the hem sits down the body |
| collar (neck width) | a ring at the neck opening |
| sleeve length | how far the sleeve runs down the arm |
| cuff width | the sleeve's girth at the wrist |

Two rules keep the shell honest.

**A span is not a girth.** The shoulder measurement sets the *width* of a ring
built from a width and a depth; its girth is then whatever its own outline
measures. Feeding it into the girth anchors once ballooned the shell across
the whole upper torso.

**A collar is an opening, not a cross-section.** It is drawn as a ring of its
own and never enters the torso loft. Interpolating it once ran the shell from
41 cm at the neck to 116 cm at the chest straight through the shoulders,
painting a false red band across a garment that fits. Both mistakes have
regression tests named after them.

The one derived quantity is the sleeve's upper girth: no garment dimension
describes a bicep, so it is the wearer's own upper-arm girth scaled by the
room the garment allows at the chest. A shirt cut 16% larger than the chest
gets a sleeve 16% larger than the arm. Without a recorded cuff width the
sleeve is drawn straight rather than tapered, because a taper constant would
be geometry the catalogue does not support.

Below the lowest measured girth the shell keeps that girth down to the hem,
which is why it renders with straight sides. That is a faithful picture of
what is known, not a simulation of drape — see [LIMITATIONS.md](LIMITATIONS.md).

## 4a. Material-aware deformation

A garment measured smaller than the body cannot actually pass through it.
Drawn as rigid geometry it does, and the picture then shows an impossible
object. So where the shell would intersect the body it is pushed out to meet
it — as far as the fabric could actually go, and no further.

The budget is not a new model. It is the same
`stretch_capability_cm(body_girth, fabric)` the fit engine already used to
decide how much shortfall a fabric absorbs, ceiling included. One material
model now drives both the arithmetic and the geometry.

Three consequences:

- **Only intersections deform.** A loose shirt does not inflate because it
  happens to be jersey.
- **The budget is finite and per level.** On the reference body a rigid poplin
  gives about 1 cm of girth and a jersey about 8 cm, so the poplin stays
  visibly inside the body where it is badly undersized — the honest picture of
  a garment that does not fit.
- **Deformation never touches the score.** The fit engine reads measurements.
  What moves here is the drawing and the clearance reported with it.

The girth a push actually costs is **measured on the outline, not estimated**.
An earlier version priced it as `mean radial deficit × 2π`, which is exact
only for a circle and only when every angle moves; on a superellipse a uniform
0.5 cm push adds about 3.05 cm rather than 3.14, so the estimate could
authorise spending more than the fabric had.

There is no cloth simulation here: no drape, no gravity, no collision
response, no weave mechanics, and no physical constant. No Young's modulus is
used, assumed, or implied.

## 5. The clearance field

`clearance_between` samples both surfaces (the garment after deformation) at the same angular resolution about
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

## 5b. Body type

Every shape constant in this document comes in two sets. The body type
selects which, and it is a selection of **modelling assumptions**, not a claim
about any individual — two people of the same body type still get entirely
different bodies, because every outline is scaled to *their* girths.

What differs:

| | Men's | Women's |
|---|---|---|
| Bust/chest level, from shoulder to hip | 0.20 | 0.17 |
| Waist level | 0.68 | 0.62 |
| Hip level | 1.08 | 1.14 |
| Chest depth-to-width | 0.72 | 0.80 |
| Waist depth-to-width | 0.78 | 0.76 |
| Hip depth-to-width | 0.75 | 0.72 |
| Shoulder depth of chest | 0.86 | 0.80 |

The depth-to-width ratios matter most visually: they decide the width/depth
split when only a girth is known, so they are what makes a typed-in female
profile render as a female silhouette rather than a narrow male one. The
shoulder being notably shallower relative to the bust below it is what stops
the shoulders reading as a male yoke.

The same table is read by the measurement engine when no side photograph was
supplied. It used to keep its own copy of the three male numbers, which meant
a single-photograph capture and the rendered body could silently disagree
about the shape of the same person — and that the women's ratios existed in
one place and were unreachable from the other.

---

## 5c. The fit heatmap

The 3D body is coloured by **how each level compares with its own ease band**,
not by absolute distance from the garment.

This was the central defect Release 2 set out to fix. The view used to colour
by the radial gap against fixed thresholds — under 0.4 cm "contact", under
1.2 cm "close" — while the engine scored each dimension against a band that
depends on the garment's class, the wearer's body type and their fit intent. A
knit tee with +4 cm of chest ease is *good* to the engine, because the knit
band starts at 4 cm, but its mean gap is about 0.64 cm, so the picture painted
a warning colour beside a passing verdict. The project's central claim is that
the picture and the numbers cannot disagree; a colour scale that ignored the
band broke it.

Three things make the agreement structural rather than coincidental:

**Both sides call the same functions.** The heatmap classifies with
`scoring.classify()` against the band `config.band_for()` returns — the same
two calls the engine makes.

**A level's verdict is a girth difference.** Not the most common per-angle
state: a garment shell is rounder than the body it covers, so a majority of
angles can sit tighter than the ring's average while the ring is comfortably
in band. The verdict comes from `shell girth − body girth`, which is exactly
the subtraction the engine performs, so the two agree to floating-point
precision rather than to within a tolerance.

**The radial-to-girth conversion is exact.** Converting a per-angle gap back
into a girth ease uses

```
E_local(theta) = c(theta) * G_body / r_body(theta)
```

and **not** `2*pi*mean_radius`. The latter is exact only for a circle, and
these sections are deliberately not circles — the error reached 2.5 cm of
apparent ease on the trunk, enough to colour a level two states from its
score.

Levels between the measured ones are coloured too, and carry their governing
level's band. They are not listed in the legend, because listing them would
imply the engine measured something there.

The palette is warm-to-cool with a neutral midpoint rather than red-to-green:
those are the two hues most often confused, and they would have sat at the two
extremes of the scale. Every state is captioned in words as well.

---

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
