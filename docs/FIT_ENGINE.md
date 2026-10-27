# Fit engine

How a garment size is compared against a body, scored, and explained.

Everything here is a **project-defined modelling choice** informed by
garment-construction convention. None of it is derived from a validated study,
and the system says so wherever it shows a number.

---

## 1. Sign convention

```
ease = garment − body
```

Positive means room. This holds for every dimension, including lengths, so a
single sign convention explains the whole engine.

---

## 2. Pairing

Each garment dimension is compared against one body measurement, in one of
three ways:

| Garment dimension | Body measurement | Comparison |
|---|---|---|
| Chest width | Chest girth | circumference |
| Waist width | Waist girth | circumference |
| Hem width | Hip girth | circumference |
| Shoulder width | Shoulder width | linear |
| Sleeve length | Sleeve length | length |
| Body length | Shoulder→hip | length |
| Neck width | Neck girth | circumference |
| Cuff width | Upper arm girth | circumference |

**Flat widths are half-circumferences.** A shirt measuring 54 cm pit-to-pit
has a chest circumference of 108 cm. The doubling happens in the engine and is
never stored, so catalogue values match how garments are actually measured and
published. Doubling twice is the most common way this calculation goes wrong.

Comparisons that would be nonsense are suppressed rather than scored: a
short sleeve is ~22 cm and an arm is ~60 cm, so `sleeve_length` is skipped for
any garment whose sleeve style is not `long`.

---

## 3. Garment class

A woven shirt and a knit t-shirt fitting the same body have very different
measurements, because a knit borrows ease from its own stretch and is cut far
closer.

| | Men's | Women's |
|---|---|---|
| Woven shirt, chest/bust | 14–22 cm | 10–18 cm |
| Knit top, chest/bust | 4–12 cm | 2–10 cm |

Applying woven targets to a knit would oversize the recommendation by up to
two sizes. This is the single most common failure mode in ease-based
recommenders, and it is why `garment_class` is a required field rather than an
optional hint.

### Body type

Bands are selected by `(body_type, garment_class, dimension, fit_intent)`.
Two structural differences drive every women's figure, and both come from
drafting convention rather than from a validated study:

1. **A bust needs less ease than a male chest.** The men's chest band is
   generous partly because a man's chest and waist are close in girth, so a
   straight-cut shirt must clear the larger of the two. A women's shirt is
   shaped through the body, so the bust band can be tighter without binding.
2. **The waist is a shaped dimension, not a formality.** On a men's shirt the
   waist band is wide and lightly weighted because shirts are often cut
   straight. On a women's shirt it is narrower and carries more weight
   (0.8 against 0.6), because a shirt that does not follow the waist reads as
   the wrong garment rather than merely a loose one.

A garment records the body it is cut for. Scoring a women's shirt against a
male profile is refused with 422 rather than computed: the arithmetic would
run perfectly happily and the answer would mean nothing.

### Garment type versus garment class

`GarmentClass` is the engineering fact that decides ease — a woven has no
give, a knit does. `GarmentType` is the word on the label. A formal shirt and
a casual shirt are both woven shirts and are scored identically, but they are
listed and shopped for separately. Keeping them apart means the fit engine
never has to know what a garment is called, and the interface never has to
know how it is scored.

---

## 3b. The lower body

A trouser is not a shirt rotated, and the bands say so.

A shirt hangs from the shoulders and only has to clear the body. A trouser is
**supported** by the waist and the seat, which changes what fitting means:

| | Shirt chest | Trouser waistband |
|---|---|---|
| Ideal ease, regular fit | 14-22 cm | 1-3 cm |
| Tight penalty | 9 / cm | 20 / cm |
| Loose penalty | 3 / cm | 14 / cm |
| Can veto | no | **yes** |

The waistband is the trouser's critical dimension, the way the shoulder is a
shirt's. It is the one place where *both* failures are immediate - too tight
will not fasten, too loose will not stay up - so it is scored steeply in both
directions, and nothing else compensates for either.

The full set, with the thinking behind each:

| Dimension | Compared against | Weight | Why |
|---|---|---|---|
| Waistband | Waist girth | 1.0, critical | Has to grip. Both failures immediate |
| Seat | Hip girth | 0.9 | Carries the garment with the band; takes the strain when seated |
| Thigh | Thigh girth | 0.8 | The dimension most often responsible for a trouser that fits at the waist and cannot be worn - and invisible to a chart listing waist and inseam |
| Inseam | Inseam | 0.8 | The figure most people already know for themselves |
| Rise | Rise | 0.5 | Decides where the trouser sits. Two trousers with identical waist and inseam fit differently if their rises differ |
| Knee | Knee girth | 0.4 | Clears the joint when seated; beyond that, styling |
| Leg opening | Ankle girth | 0.25 | Only has to pass over the foot |

### Knit bottoms

Joggers get their own table rather than a modifier on the woven one, because
an elasticated waistband is drafted **under** the body measurement and
stretched on. Its band therefore starts at -4 cm, which no woven waistband
would, and its penalties are half the woven ones because the elastic absorbs
error a gripping band cannot.

### What a short does not have

`LegStyle` suppresses the inseam and knee comparisons on shorts, exactly as
`SleeveStyle` suppresses sleeve length on a short sleeve, and for the same
reason: a 30 cm short against a 78 cm inseam would report a catastrophic
misfit on a perfectly ordinary garment. A suppressed dimension is reported
with its reason, never silently dropped.

---

## 4. Fit intent

Intent shifts the target band without changing its width or its penalties.

| Dimension group | Slim | Regular | Relaxed |
|---|---|---|---|
| Trunk girths (chest, waist, hem, cuff) | −6 cm | 0 | +8 cm |
| Shoulder | −1 cm | 0 | +2 cm |
| Leg girths (seat, thigh, knee, leg opening) | −3 cm | 0 | +4 cm |
| **Waistband** | **0** | **0** | **0** |
| Lengths (sleeve, body, inseam, rise) | 0 | 0 | 0 |

Lengths do not move: wanting a slim fit does not mean wanting short sleeves,
or short trousers.

**Leg girths move half as far as trunk girths.** A thigh band is 4-12 cm where
a shirt chest is 14-22; there is simply less room in a leg to give away, and
shifting by the trunk figure would push a slim fit straight through the bottom
of the band and call every slim trouser too tight.

**The waistband does not move at all.** It has to grip whatever fit was asked
for. A relaxed trouser is relaxed through the seat and the leg; it is not
falling down, and nobody asking for a relaxed fit means that.

---

## 5. Material adjustment

A **geometric allowance model, not a cloth simulation**. Nothing here models
drape, weave mechanics or stress. It answers one narrow question: how much of
a shortfall in girth can this fabric absorb before the wearer notices?

```
capability = min(body_girth × stretch_pct × usable_fraction, 8 cm)
```

Three rules keep it honest:

1. **Circumference only.** Never applied to lengths or to the shoulder span. A
   jersey does not make a short sleeve reach the wrist, and it does not move a
   shoulder seam back to the shoulder point.

2. **Relief, not inflation.** Stretch is a capability, not extra fabric. It is
   drawn on only when a dimension is short of its target, and only as far as
   the bottom of the ideal band:

   ```
   applied = raw_ease ≥ ideal_min ? 0 : min(capability, ideal_min − raw_ease)
   ```

   > This was originally implemented as an unconditional addition, which
   > inflated every girth on a stretch fabric and made well-fitting knits read
   > as oversized. The bug is recorded here because the corrected form is the
   > point: a stretchy garment is not a baggier garment.

3. **Comfortable, not maximum.** `usable_fraction` defaults to 0.5, discounting
   the fabric's full elongation. A garment stretched to its limit closes, but
   nobody would call it a fit.

The 8 cm ceiling stops the allowance growing with body size to the point where
it could rescue a genuinely undersized garment.

---

## 6. Scoring one dimension

A **plateau with linear shoulders**:

```
score = 100 − max(0, ideal_min − e)·k_tight − max(0, e − ideal_max)·k_loose
        clamped to [0, 100]
```

Full marks anywhere inside the band; outside it, points come off in proportion
to the distance, at a rate that differs by direction.

`k_tight > k_loose` for every dimension, because the two failures are not
symmetric: a garment that is slightly loose is wearable, and one that is
slightly tight is not.

Piecewise-linear rather than smooth, deliberately. Every number has to be
explainable in one sentence — *"you are 3 cm below the band and each
centimetre costs 9 points"* is such a sentence; the output of a Gaussian is
not.

### Bands (woven shirt, regular fit)

| Dimension | Ideal ease | k_tight | k_loose | Weight | Critical |
|---|---|---|---|---|---|
| Chest | 14–22 cm | 9 | 3 | 1.0 | |
| Shoulder | 0–2.5 cm | 18 | 12 | 1.0 | ✔ |
| Sleeve length | −1 to 2 cm | 8 | 5 | 0.7 | |
| Waist | 12–26 cm | 7 | 2 | 0.6 | |
| Body length | 14–26 cm | 6 | 2.5 | 0.5 | |
| Collar | 1.5–4 cm | 12 | 4 | 0.4 | |
| Hem | 12–30 cm | 5 | 1.5 | 0.3 | |
| Cuff | 3–12 cm | 6 | 1.5 | 0.25 | |

Each band carries a written `rationale` in the source, and that string travels
into the fit trace — so any target the interface shows can be traced back to a
stated reason.

### Classification

Boundaries are **derived from the scoring curve** rather than set separately,
so the label and the number can never disagree. A dimension is `TOO_TIGHT`
exactly when it has lost more than 25 points to tightness.

---

## 7. Aggregation

```
S = Σ(wᵢ · scoreᵢ) / Σ wᵢ        over dimensions actually present
```

Clamped to [0, 100] — a mean of values that are each exactly 100.0 can land on
100.00000000000001 in binary floating point and fail validation.

### The shoulder veto

```
if any critical dimension scores < 45:
    S = min(S, 45)
    record the reason
```

**This is the most important rule in the engine.** Ease-based scoring rewards
room, so without it a garment that is far too wide across the shoulders — but
generous everywhere else — outscores one that actually fits. That is how these
systems drift towards always recommending the largest size.

The shoulder is chosen because it is the one dimension a tailor cannot easily
alter and that no other dimension can compensate for. A vetoed size is never
recommended, even when it is the highest-scoring option available.

### Verdict capping

The qualitative verdict is held down to what the worst single dimension
allows:

| Worst dimension | Verdict can be at best |
|---|---|
| all good | Excellent |
| any tight / loose | Good |
| any too tight / too loose | Acceptable |

A weighted average can hide a bad dimension: a shirt whose chest is genuinely
too tight still averages 87 if six other dimensions are perfect, and calling
that "excellent" is not something a wearer would agree with. The numeric score
is left as computed — only the word is capped.

---

## 8. Coverage and confidence

Fit confidence is separate from the fit score and never multiplied into it.

| Component | Meaning | Weight |
|---|---|---|
| Body measurement confidence | Weighted mean over the measurements used | 0.5 |
| Garment data confidence | Fraction of dimensions from a verified source | 0.3 |
| Coverage | Dimensions scored ÷ dimensions this garment class expects | 0.2 |

A dimension that cannot be scored is recorded in `skipped` with a reason, not
silently dropped. A result computed from three of seven dimensions is a
different claim from one computed from all seven, and the interface has to be
able to say so.

When the catalogue entry is demonstration data, garment confidence is 0 and
the interface explains why — which is why the seeded demo currently reports
around 57% overall rather than a comfortable number.

---

## 9. Recommendation

```
rank every size by (final score desc, band offset asc)
drop any that were vetoed
best remaining size wins
```

If nothing remains, the recommendation is **empty** rather than a least-bad
guess. Telling someone a garment does not come in their size is more useful
than sending them a shirt that will not fit.

### Breaking a tie

The scoring curve is a plateau: anywhere inside a band scores full marks, so
two neighbouring sizes routinely both score **exactly 100** and the score has
no opinion between them. Sorting on score alone left the winner to whichever
size happened to arrive first — the same arbitrary choice as picking at
random, only harder to notice.

The tie goes to the size nearest the middle of its bands, measured as
`band_offset`: the weighted mean of each dimension's distance from its band
midpoint, as a fraction of the band's half-width. Zero is perfectly centred,
one is at an edge.

The argument is specific to this system rather than a general preference for
middles. Every body measurement here is an **estimate** carrying a stated
confidence, so the real question between two sizes that both fit is which one
*still* fits if the measurement is a little wrong — and that is the centred
one, which has room to drift either way before it leaves the band.

Score always dominates. `band_offset` may only separate sizes the score
cannot.

Every size not chosen carries a written reason naming the limiting dimension
and its numbers.

---

## 10. Cross-brand translation

There is no mapping table, and that is the design.

```
for each product: run the fit engine against the same body
the best size in each is that brand's equivalent
```

Because every brand is scored against one body with one engine, equivalence is
a **consequence of the measurements** rather than a hand-maintained
correspondence. It stays correct as the catalogue grows, and it can explain
itself: chest ease is reported alongside each result as the common axis.

---

## 11. The trace

Every intermediate value is returned in the result:

```
body value · garment flat value · garment equivalent · raw ease ·
stretch capability · stretch applied · effective ease · target band ·
score · weight · classification · rationale · material note
```

The explanation shown to the user is **rendered from these fields**, not
generated alongside them. There is no second code path describing the
computation that could drift out of step with it. If the interface says "chest
ease 16.0 cm", that number is `effective_ease_cm` on the chest result.

---

## 12. Running the engine backwards

`domain/fit/targets.py` inverts the same arithmetic: given a body and a fit
intent, what would a garment that fits have to measure?

```
ideal garment girth = body measurement + ease band
flat measurement    = that girth / 2, for circumferences
```

Both steps are the engine's own. `band_for()` supplies the band, and the
halving undoes the doubling `analyse_size()` applies to flat widths. It is
computed server-side rather than in the interface because a second
implementation of the ease rules in TypeScript would be free to drift — and
it would drift in the most damaging possible place, with a user reading a
verdict on one panel and, beside it, the figures that contradict it.

Two honesty constraints travel with the figures:

* **A range, not a number.** The band is a plateau, so anywhere inside it
  scores full marks. Printing a single ideal figure would imply a precision
  the model does not have.
* **Stretch is not included.** The bands already differ by garment class, but
  a specific stretch fabric can also be cut under the bottom of its band and
  still be comfortable. No product is chosen here, so no fabric is known, and
  inventing a stretch figure to widen the range would be inventing a garment.

The test is the strong form: build a garment whose flat measurements are
exactly the targets, score it with the real engine, and it must come out 100
with every dimension `good` — at the bottom edge, the middle and the top
edge, for both body types, all three intents and both garment classes.

---

## 13. A garment the user typed in

`POST /fit/analyse-inline` scores a garment that is not in the catalogue —
something the user is holding, entered from its label.

**Nothing is written anywhere.** The route has no database session at all, so
a typed garment cannot reach the catalogue even by accident. It is built in
memory, scored, and discarded with the request, exactly as the body profile
already is.

The same engine, the same bands and the same body as the catalogue path, so a
typed garment and a catalogue one can be compared like for like. The only
difference travels in the *output* rather than the arithmetic: every
measurement is stamped `USER_ENTERED`, whose confidence weight is 0.4 against
a tape-measured garment's 1.0, so the result reports its own standing without
anyone having to remember to say so.

Stretch is asked as *"how stretchy is it"* and mapped to one of four fabric
presets. Each preset is a stated assumption about a class of cloth, not a
measurement of the garment in the user's hands, and the assumed figure is
published by the API so the interface can show what the answer committed to.

---

## 14. What is not claimed

- No accuracy figure. The engine has not been validated against real wearers'
  judgements of fit.
- No cloth physics. The garment shell is the body's own cross-sections scaled
  to the garment's circumference.
- The ease bands are convention, not measurement. They are the first thing a
  validation study would tune.
