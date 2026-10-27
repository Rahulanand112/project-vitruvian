# Demonstration script

A walkthrough of the finished system. Roughly 9 minutes of material with the
questions likely to follow.

The structure is deliberate: **lead with the claim the project exists to
make**, not with the technology. Anyone can show a 3D avatar. Very few systems
can explain why two people with the same chest measurement need different
sizes, and fewer still will tell you what they do not know.

---

## Before you start

```bash
npm run dev
```

Then check three things, in this order:

1. **http://127.0.0.1:8000/api/health** — look at `uptime_seconds`. If it is
   larger than the time since your last code change, you are running a stale
   server. Restart.
2. **http://127.0.0.1:5173** — the first question appears.
3. Walk the questions once and click a garment. If a verdict appears, the
   whole chain is live.

Have ready:

- The barcode numbers below, on a second device or printed
- A tape measure, if you plan to show calibration
- Your two photographs already on the machine, if you plan to show capture

> **Do not demonstrate photo capture live for the first time.** Try it
> beforehand. If it works on your photographs, keep it in. If the segmentation
> is poor in the day's lighting, type the measurements instead — the rest of
> the system is identical either way.

> **A reload restarts the questions.** Nothing about a person is stored, by
> design. If you need to jump straight back to the workspace mid-demo, use
> *Edit profile* rather than reloading, which keeps every answer.

---

## The script

### 1 · Open on the claim, not the technology *(30 seconds)*

> "A size chart maps your chest measurement to a letter. The problem is that
> two people with exactly the same chest can need different sizes — and a
> chart has no way to know that. This system does, because it compares
> geometry rather than looking up a label."

The welcome screen is already saying this; let it. Point at the three cards
rather than reading them out.

> "Note the third one. It tells you what it does not know, on the first
> screen, before asking for anything."

Click **Measure me**.

---

### 2 · The questions, and what they are actually for *(60 seconds)*

Type a name.

> "That stays in this browser tab. It is never sent to the server and never
> written to disk — there is no field in the API that could carry it."

Continue. On the body model question:

> "This is not an identity question. It selects a set of modelling
> assumptions: where the bust sits relative to the shoulder, how deep the
> trunk is at the waist, how much room a women's shirt is cut with. Every one
> of them is overridden the moment you type a real measurement."

Pick **Women's** — it is the more interesting path and the one most systems
skip. Continue through height, pick **T-Shirt**, pick **Regular**, and skip
the photographs.

On the review screen, point at the measurement list:

> "Bust, not chest. Hip wider than bust. That is a different body model, not
> a men's one with the labels changed."

Click **Start fitting**.

---

### 3 · The headline: same bust, different answer *(90 seconds)*

Open **Your body** and set the bust to **95**. Note the recommended size.

Now change **shoulder** by 3 cm and leave the bust alone.

> "Same bust. Different answer. A size chart keyed on bust cannot see this,
> because the shoulder is the one dimension a tailor cannot easily alter and
> no other dimension can compensate for — so it can veto a size outright."

---

### 4 · Why this size, in the system's own numbers *(90 seconds)*

Open the verdict panel.

> "Every dimension, with the ease in centimetres, the target band it was
> scored against, and the reason that band is what it is. Nothing here is a
> black box — the rationale string in the source travels into this table."

Point at a dimension that was skipped.

> "And where it could not compare something, it says so rather than guessing.
> 'We did not measure this' and 'this fits' are different answers."

Open **Ideal garment measurements**.

> "This is the engine run backwards. Given your body and the fit you asked
> for, here is what a t-shirt that fits you would measure on a size chart.
> The derivation is on the second line so you can check it against a tape."

---

### 5 · The 3D body *(75 seconds)*

Rotate the avatar. Toggle **sections** on.

> "This is not a decorative model standing next to the numbers. The body is
> built from cross-sections — the bust, the waist, the hip — and those same
> cross-sections are what the fit engine compares the garment against."

Toggle **garment** on and click through the sizes.

> "The colour of each level is its fit verdict, scored against the same ease
> band the recommendation used. Not distance from the garment — the band. A
> stretchy tee sitting 6 mm off the body is a *good* fit, and the old version
> of this view painted it as a warning."

Change the bust to 115.

> "And the body changes, because it has to. The avatar *is* the measurement
> model."

---

### 6 · Compare two garments, including one you own *(75 seconds)*

Open **Go further → Compare two garments**. Pick a catalogue garment on the
left. Switch the right to **Type it in** and enter a chest width.

> "That is something off the label of a shirt in your wardrobe. Same engine,
> same body, same bands — so the comparison is like for like."

Point at the **Data** row.

> "And it says which of the two it trusts more. A garment somebody typed in
> scores 40% on garment-data confidence; one measured with a tape scores
> 100%. Nothing you type here is stored — that endpoint has no database
> connection at all."

---

### 6b · Trousers, where the rules are different *(60 seconds)*

Use **Edit profile**, change the garment to **Jeans**, and continue through.

> "Watch what the questions do: it now asks for a thigh, a knee and an
> inseam, and leads with them. And the verdict changes character."

Pick a pair of jeans.

> "The waistband is the critical dimension here, the way the shoulder is on a
> shirt - too tight will not fasten, too loose will not stay up, and nothing
> else compensates for either. So it is scored steeply in both directions and
> can veto a size outright."

Worth saying, because it is the part people assume:

> "A trouser is not a shirt rotated. A shirt hangs from the shoulders and only
> has to clear the body. A trouser is held up by the waist and the seat, and
> the ease is an order of magnitude smaller - one to three centimetres at the
> waistband against fourteen to twenty-two at a shirt chest. Using shirt
> allowances on a trouser would recommend something two sizes too big."

---

### 7 · Scanning a garment *(45 seconds)*

Click **Scan a barcode instead** and type `8902000000169`.

> "That is Indigo Lane's Fitted Cotton Shirt in Medium — the size someone is
> physically holding, not the size we would recommend. The system shows that
> size first, then tells them whether it fits."

Worth saying explicitly:

> "A real retail barcode carries no measurements. It identifies a product, and
> this looks it up in a catalogue we built. Nothing is being decoded from the
> number itself."

---

### 8 · Honesty *(60 seconds)*

This is the section that distinguishes the project. Do not rush it.

> "Every garment in this catalogue is fictional and every measurement in it is
> invented, so the system reports **zero percent** garment-data confidence on
> its own data. That is not a bug I have not got round to — it is what the
> provenance weights produce when the data is synthetic, and the number would
> rise the moment somebody put a tape around a real shirt."

> "There is no accuracy figure anywhere in this system, because nobody has
> ever checked a measurement it produced against a tape on a real person. The
> validation study that would produce one is written up in
> `docs/VALIDATION.md`. I would rather show you a system that knows what it
> has not proved."

If asked about the neck:

> "It does not estimate neck girth. A horizontal scan at the neck sits on the
> steepest slope in the whole silhouette — about five centimetres of width per
> one percent of body height, against one for the chest — and the slope is
> one-sided, so the error is a bias rather than noise. More photographs would
> not fix it. Collar fit is skipped with a stated reason instead."

---

### 9 · Close *(30 seconds)*

> "The body model, the 3D view and the fit calculation are three views of one
> geometry. The ellipse fitted to your bust to estimate its circumference is
> the ring rendered on screen is the ring the garment's chest is measured
> against. That is why the picture and the numbers cannot disagree — not
> because they are kept in sync, but because they are the same object."

---

## Barcodes

Three brands, 39 products, every size scannable. A useful selection:

| Brand | Product | Body | first | middle | last |
|---|---|---|---|---|---|
| Indigo Lane | Regular Fit Formal Shirt | men's | 8902000000137 | **8902000000139** | 8902000000141 |
| Indigo Lane | Regular Fit Round-Neck T-Shirt | men's | 8902000000152 | **8902000000154** | 8902000000156 |
| Indigo Lane | Regular Fit Chinos | men's | 8902000000203 | **8902000000206** | 8902000000208 |
| Indigo Lane | Fitted Cotton Shirt | women's | 8902000000167 | **8902000000169** | 8902000000171 |

Bold is the middle size of each run. Codes run consecutively through a product's sizes, so neighbouring numbers are neighbouring sizes. Codes run consecutively through each
product's size run, so neighbouring numbers are neighbouring sizes.

> The scanner only lists garments cut for the body type you chose. Scanning a
> men's shirt against a women's profile is refused with an explanation, not
> scored — the ease targets are drafted for a different body, so a number
> would mean nothing.

---

## Questions you should expect

**"How accurate is it?"**

> "Unknown, and deliberately so. No measurement this produces has been checked
> against a tape on a real person, so no figure is claimed anywhere in the
> system or its documentation. What I can tell you is that the geometry
> recovers a known synthetic body to within 0.5%, and that every value carries
> its own confidence and where it came from."

**"Why not use a 3D body model like SMPL?"**

> "Explicitly out of scope, and written up in `docs/SMPL_INVESTIGATION.md`. A
> learned body model would give a prettier avatar whose measurements I could
> not explain. This one is built from the measurements, so changing one
> changes the body in a way you can predict."

**"Does it work for women?"**

> "Yes, and it is a different model rather than relabelled. Different level
> positions, different depth-to-width ratios, different shoulder correction
> and different ease bands — all of them stated assumptions from drafting
> convention, all of them sitting next to the men's ones in the same files so
> one validation study can correct both."

**"What happens to my photographs?"**

> "They are decoded and analysed in your browser and never leave it. The API
> has no field that could carry an image, so a photograph cannot reach the
> server even by mistake. What is sent is a list of widths and some landmark
> coordinates."

**"Could I use this on a real shop's catalogue?"**

> "The provenance system is built for exactly that — a transcribed size chart
> scores 0.8 against a tape-measured garment's 1.0, and the confidence you see
> moves accordingly. What I will not do is put invented numbers under a real
> brand's name, because that would misrepresent a company's sizing."

**"Why does a reload lose everything?"**

> "Because there is nowhere to keep a name and a set of body measurements that
> would not also be somewhere to lose them. It is a real cost and I took it
> deliberately."

---

## If something goes wrong

| Symptom | Do this |
|---|---|
| The questions reappear mid-demo | You reloaded. Walk them again — it is twenty seconds — or use *Edit profile* next time, which keeps every answer and skips the welcome screen |
| A trouser shows no garment on the 3D body | Expected. The legs are rendered as plain cylinders and no trouser shell is drawn yet; the verdict and the per-dimension breakdown are complete |
| No garments listed | The body type and garment filter may have no overlap. Click **All kinds** |
| The 3D view stays blank | It loads in its own chunk; give it a moment. If it persists, the backend is probably down — check the banner |
| A capture is refused | Read the message; it names the specific fault. Fall back to typing the measurements |
| Everything is slow on first click | Three.js and MediaPipe download on first use. Click through once before the demo starts |
