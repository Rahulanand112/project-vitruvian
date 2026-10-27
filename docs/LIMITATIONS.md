# Limitations and future work

An honest account of what this system does not do, what it has not proven, and
what would have to happen for its claims to strengthen.

Written plainly on purpose. An academic prototype's credibility comes from
knowing its own boundaries, and a limitation stated up front is worth more
than one an examiner finds.

---

## 1. Not validated against reality

**This is the central limitation.**

The measurement engine has been validated by *round trip against synthetic
silhouettes*: a body of known dimensions is rendered to a width profile and
recovered to within 0.5%. That proves the geometry is implemented correctly.
It proves nothing about real photographs of real people.

**No accuracy figure appears anywhere in the system or its interface**, because
none has been earned. Every value is labelled `estimated`, carries the method
that produced it, and can be overridden.

What a validation study would require:

- subjects measured by tape by a consistent operator, following a stated protocol
- captures under varied lighting, backgrounds and clothing
- error reported per site, with **bias and spread separated** — a systematic
  10 cm offset and a random ±10 cm scatter are different problems with
  different fixes
- confidence calibration checked: do low-confidence captures actually have
  larger errors? An uncalibrated confidence is worse than none.

---

## 2. Unvalidated constants

These are modelling assumptions. Each is documented where it lives, and each
is a candidate for calibration.

| Constant | Value | Effect if wrong |
|---|---|---|
| Shoulder acromion offset | +5 cm | **Highest impact.** The shoulder can veto a size, so an error here changes recommendations. |
| Back curvature factor | ×1.08 | Same path as above. |
| Body level fractions | chest 0.20, waist 0.68, hip 1.08 of shoulder→hip | Measures the wrong part of the body |
| Depth-to-width fallback | chest 0.72, waist 0.78, hip 0.75 | Only used without a side view; already low confidence |
| Ease bands | see FIT_ENGINE.md | Shifts every recommendation for that garment class |
| Fabric stretch figures | per fabric in the seed | Bounded by the 8 cm cap |
| Shape coefficient | 1.0 | Deliberately uncorrected until calibrated |

The single most valuable calibration input is **one tape measurement of the
user's shoulder width**, followed by chest and waist.

---

## 3. Capture constraints

The measurement is only as good as the photograph, and the photograph has
requirements the user must meet:

- **Arms must be held away from the body.** Otherwise the arm merges into the
  torso silhouette and the chest measures ~20 cm too wide. The system detects
  and warns about this, but cannot fix it.
- **Plain background, reasonable lighting.** Segmentation quality governs
  everything downstream.
- **Camera square to the subject**, at roughly chest height, far enough away
  that perspective distortion is small.
- **Stated height must be accurate.** It is the sole calibration, so an error
  scales every measurement proportionally.
- **Fitted clothing.** Loose clothing is segmented as body.

Untested: unusual body proportions, wheelchair users, subjects with limb
differences, and anyone whose pose the landmark model handles poorly.

---

## 4. Scope

Deliberately narrow, per the project brief.

| In scope | Out of scope |
|---|---|
| Men's woven shirts and knit tops | Trousers, dresses, outerwear, footwear |
| Adult male proportions | Female proportions, children |
| Upper-body fit | Lower-body fit |
| Single user, no accounts | Multi-user, persistence, authentication |

The body-level fractions and ease bands are calibrated for adult male
proportions. Applying the system to a female body would produce numbers, but
they would not be trustworthy — bust shaping alone makes the chest
cross-section a poorer ellipse.

---

## 5. What the visualisation is not

**The garment shell is not cloth simulation.** It is built from the
garment's own measured circumferences, sampled the same way the body is. There
is no draping, no gravity, no collision, no material behaviour. Between its
three anchor levels — chest, waist, hem — it is interpolated and then held
constant, which is why it renders with straight sides. That is a faithful
picture of what is known about the garment, not a prediction of how it hangs.

**The clearance field is a distance, not a force.** It reports the radial gap
between two surfaces in centimetres. It is not strain, pressure, contact
force, or any physical quantity, and nothing in the system models fabric
mechanics.

**Deformation is geometric, not physical.** Where the shell would pass through
the body it is pushed out to meet it, limited by the same stretch allowance
the fit engine scores with. That is all it is. There is no drape, gravity,
collision response or weave mechanics, and no physical constant of any kind —
no Young's modulus is used, assumed, or implied. The shell is drawn taut where
a stretchy garment would be taut, and left inside the body where a rigid one
genuinely would not close.

**The abdomen level is derived, not measured.** Its girth is the plain
waist-to-hip interpolation; no bulge factor is applied, because how far a
given abdomen exceeds that line is exactly what a measurement would have told
us and nothing measures it. What the level adds is a forward-biased shape, not
a circumference.

**The sleeve's upper girth is derived.** No garment dimension describes a
bicep circumference, so it is the wearer's upper-arm girth scaled by the room
the garment allows at the chest — one stated assumption over two measured
quantities. Without a recorded cuff width the sleeve is drawn straight rather
than tapered.

**Clearance adds direction, not evidence.** It is computed from the same
girths as the ease figures — mean clearance is ease / 2π — so it carries no
independent information about how well something fits, and the fit score is
arithmetically identical with and without it. What it genuinely adds is
*where* around the body a garment runs closest. Reporting it as if it
corroborated the score would be counting one measurement twice.

**The avatar is not a scan.** It is a parametric model built from estimated
measurements. It does not represent the user's actual shape beyond the
handful of dimensions measured, and deliberately does not attempt to look
photorealistic.

**No AI-generated try-on imagery** is produced anywhere.

---

## 6. Data limitations

The seeded catalogue is **four fictional brands with constructed
measurements**, marked `SYNTHETIC_DEMO` throughout. Real brand names are
deliberately not used with invented numbers, because that would misrepresent
actual companies' sizing.

The consequence is visible and intended: the system reports garment-data
confidence of 0% on its own demo catalogue. Real data enters as
`PHYSICALLY_MEASURED` (tape-measured garments) or `OFFICIAL_SIZE_CHART`
(transcribed from a published guide with its source URL recorded).

---

## 7. Engineering limitations

- **No migrations.** Schema changes need the database recreating. Fine while
  the shape is still moving; not fine later.
- **Nothing is persisted between sessions.** Body profiles live in memory and
  are lost on reload. This is intended for personal data, but means no history
  and no correction loop across sessions.
- **Frontend bundle is ~326 kB gzipped**, dominated by Three.js. Acceptable for
  a local demo, would want code-splitting for the web.
- **`TestClient` deprecation warning** from Starlette wanting `httpx2`. Cosmetic.
- **Single-process SQLite.** Correct for a prototype, not for concurrency.

---

## 8. Future work

**Would most improve credibility**

1. Validation study against tape measurements (§1)
2. Calibrating the shoulder constants (§2)
3. Real garment data replacing the synthetic catalogue

**Would most improve the product**

4. Personal calibration loop persisted across sessions — the endpoint exists,
   the storage does not
5. Fit feedback: let a user report how a garment actually fitted, and use it
   to tune the bands
6. Female proportions and lower-body garments
7. Multiple captures averaged, to reduce single-photograph variance

**Would most improve the engineering**

8. Database migrations
9. Code-splitting the 3D bundle
10. Mobile capture flow with live pose guidance rather than a static photograph

---

## 9. Summary of claims

| Claim | Status |
|---|---|
| Measurements are estimates from a documented geometric model | ✅ stated everywhere |
| The geometry is implemented correctly | ✅ round-trip tested |
| Measurements are accurate to within X cm | ❌ **not claimed** |
| Fit reasoning is explainable and traceable | ✅ the trace is the interface |
| The fit model matches real wearers' judgements | ❌ **not claimed** |
| Cross-brand equivalence is measurement-driven | ✅ no mapping table exists |
| Photographs never leave the device | ✅ structural — no field can carry one |
| Cloth behaviour is simulated | ❌ **explicitly not** |
| The catalogue describes real products | ❌ **explicitly not** — labelled demo data |

---

## Release 2 additions, and what they did not fix

Release 2 added women's bodies, a corrected heatmap, guided onboarding, a
typed-in garment and a precision pass over the capture. None of it changes the
central limitation: **nothing here has been validated against a real body.**

Specific things worth knowing about the new work:

**The women's model is a set of assumptions, not a study.** Bust, waist and
hip level positions, depth-to-width ratios, shoulder corrections and ease bands
for women's garments are all stated modelling choices drawn from garment-
drafting convention. They live beside the men's ones in the same files so a
validation study can correct both. A woman using this system gets a model built
for her shape rather than a men's model with different labels — which is
better, and still unvalidated.

**The catalogue is entirely synthetic.** Three fictional brands, 39 products,
every measurement marked `SYNTHETIC_DEMO` with a provenance weight of exactly
zero. The system therefore reports 0% garment-data confidence on its own
catalogue, which is correct and deliberate. Real brand names are never used
with invented numbers.

**A typed-in garment is only as good as the typing.** Measurements entered by
hand are marked `USER_ENTERED` (weight 0.4) and the stretch answer maps to a
preset fabric, which is an assumption about a class of cloth rather than a
measurement of the garment in the user's hands. Both are reported.

**The neck is still not measured.** Re-checked during the precision pass and
still excluded: the neck sits on a one-sided gradient about four times steeper
than the chest's, so the error is a bias rather than noise and no amount of
precision removes it. See [MEASUREMENT_MODEL.md](MEASUREMENT_MODEL.md).

**The pose model has not been compared.** `heavy` is available and unmeasured
against `full`; comparing them needs photographs of people whose measurements
are known, which this project does not have.

**A reload loses everything.** Nothing is persisted — not the name, not the
measurements, not the photographs. That is a deliberate consequence of keeping
body data off the disk, and it is a real usability cost, not an oversight.

---

## The lower body, and the capture work that came with it

**Leg girths are assumed in depth, with no fallback.** A trunk depth can be
measured from a side photograph. A leg's cannot: in profile the two legs
overlap completely, so there is no second view, and the depth-to-width ratio
is a stated assumption with no measured alternative. Leg measurements are
reported at lower confidence for that reason and not out of caution.

**Legs that touch cannot be measured.** The extractor needs two separate runs
of silhouette in a row to identify one leg. Where somebody stands with their
feet together it writes a gap, the engine returns nothing for that level, and
the interface says so - which is right, but it means a trouser verdict depends
on how the subject stood.

**The 3D view draws no trouser.** The legs are plain cylinders. A trouser gets
a complete verdict, per-dimension breakdown and clearance figures, but no
garment shell is rendered over the legs, so the heatmap covers the trunk only.

**Running the pose model twice reduces variance, not bias.** The mirrored
second pass gives a more stable estimate and an honest stability figure. If
both passes are wrong in the same direction they will agree confidently, and
the figure will report the capture as fine. It is not a route to exact
landmarks and is not presented as one.

**The women's lower-body constants are convention, not data.** The
waist-to-seat ratio a women's trouser is drafted around, the thigh and knee
proportions and the leg depth ratios are all stated modelling choices, sitting
beside the men's ones so a single study could correct both.
