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

| | Chest ease, regular fit |
|---|---|
| Woven shirt | 14–22 cm |
| Knit top | 4–12 cm |

Applying woven targets to a knit would oversize the recommendation by up to
two sizes. This is the single most common failure mode in ease-based
recommenders, and it is why `garment_class` is a required field rather than an
optional hint.

---

## 4. Fit intent

Intent shifts the target band without changing its width or its penalties.

| Dimension group | Slim | Regular | Relaxed |
|---|---|---|---|
| Girths (chest, waist, hem, cuff) | −6 cm | 0 | +8 cm |
| Shoulder | −1 cm | 0 | +2 cm |
| Lengths (sleeve, body) | 0 | 0 | 0 |

Lengths do not move: wanting a slim fit does not mean wanting short sleeves.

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
rank every size by final score
drop any that were vetoed
best remaining size wins
```

If nothing remains, the recommendation is **empty** rather than a least-bad
guess. Telling someone a garment does not come in their size is more useful
than sending them a shirt that will not fit.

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

## 12. What is not claimed

- No accuracy figure. The engine has not been validated against real wearers'
  judgements of fit.
- No cloth physics. The garment shell is the body's own cross-sections scaled
  to the garment's circumference.
- The ease bands are convention, not measurement. They are the first thing a
  validation study would tune.
