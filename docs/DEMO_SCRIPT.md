# Demonstration script

A walkthrough for the progress demonstration. Roughly 8 minutes of material
with the questions likely to follow.

The structure is deliberate: **lead with the claim the project exists to
make**, not with the technology. Anyone can show a 3D avatar. Very few systems
can explain why two people with the same chest measurement need different
sizes.

---

## Before you start

```bash
npm run dev
```

Then check three things, in this order:

1. **http://127.0.0.1:8000/api/health** — look at `uptime_seconds`. If it is
   larger than the time since your last code change, you are running a stale
   server. Restart.
2. **http://127.0.0.1:5173** — the page loads and the avatar appears.
3. Click any garment. If the fit panel appears, the whole chain is live.

Have ready:

- The barcode numbers below, on a second device or printed
- A tape measure, if you plan to show calibration
- Your two photographs already on the machine, if you plan to show capture

> **Do not demonstrate photo capture live for the first time.** Try it
> beforehand. If it works on your photographs, keep it in. If the segmentation
> is poor on the day's lighting, use the demonstration bodies instead — the
> rest of the system is identical either way.

---

## The script

### 1 · Open on the claim, not the technology *(30 seconds)*

> "A size chart maps your chest measurement to a letter. The problem is that
> two people with exactly the same chest can need different sizes — and a
> chart has no way to know that. This system does, because it compares
> geometry rather than looking up a label."

Leave the page on the default view. Do not touch anything yet.

---

### 2 · The headline: same chest, different answer *(90 seconds)*

Click **Reference** under *Demonstration bodies*, then **Classic Oxford
Shirt**.

> "This is a 175 cm body with a 100 cm chest. The system recommends L."

Point at the **Compare sizes** grid.

> "And here is why — L is the only column that is green the whole way down."

Now click **Broad shoulders**.

> "Same 100 cm chest. Only the shoulders are wider — 48 cm instead of 46."

The recommendation changes to **XL**.

> "The recommendation moved a full size, on a body whose chest measurement did
> not change at all. A size chart keyed on chest cannot produce that answer."

**This is the moment the project earns its keep.** Do not rush it.

If you have time, click **Long torso** as well: identical girths to the
reference, only the lengths differ, and it also moves to XL.

---

### 3 · Why this size, in the system's own numbers *(90 seconds)*

Scroll to **Fit analysis** and expand the **Shoulder** row.

> "Every number here is the actual calculation, not a description of it. Your
> shoulder, the garment's shoulder, the difference, the target range, and the
> reason that range is what it is."

Point at the **CRITICAL** tag.

> "Shoulder is a hard constraint. A tailor can let out a chest; they cannot
> move a shoulder seam. So a size that is wrong here is rejected outright,
> however well it scores elsewhere — which is what stops the system drifting
> towards always recommending the largest size, the classic failure of
> ease-based recommenders."

Then **Why not the other sizes**.

> "And each rejected size says what was wrong with it, in centimetres."

---

### 4 · Cross-brand translation *(60 seconds)*

Scroll to **The same body, across brands**.

> "Same body, every brand in the catalogue. Medium in one, Large in another,
> Extra-Large in a third. There is no conversion table anywhere in this
> system — every brand is scored against the same body with the same engine,
> so the equivalence falls out of the measurements and stays correct as the
> catalogue grows."

---

### 5 · The 3D body *(60 seconds)*

Rotate the avatar. Toggle **sections** on.

> "This is not a decorative model standing next to the numbers. The body is
> built from cross-sections — an ellipse at the chest, the waist, the hip —
> and those same cross-sections are what the fit engine compares the garment
> against. The picture and the numbers are the same data, so they cannot
> disagree."

Toggle **garment** on, then click through **S → M → L → XL** in the fit panel.

> "The colour is the per-region fit, and the gap between body and shell is the
> calculated ease. Watch the chest go red on S."

Change a measurement in the panel — set chest to 115.

> "And the body changes, because it has to. The avatar *is* the measurement
> model."

---

### 6 · Scanning a garment *(45 seconds)*

In **Scan a garment**, type `8901234500028` and press Look up.

> "That is Meridian's Oxford in Medium — the size someone is physically
> holding in a shop."

The fit panel opens on **M**, but the recommendation says **L**.

> "You are holding M. You want L. That is the whole product in one screen."

Say this explicitly:

> "A retail barcode contains no measurements — it is only an identifier. The
> scan looks it up in our catalogue. If a code is unknown, the system says the
> garment is not catalogued, not that the scan failed."

---

### 7 · Honesty *(45 seconds)*

This section wins marks. Do not skip it.

Point at the **DEMO DATA** badge and the confidence bar.

> "The system reports **28%** confidence here — and it breaks down exactly
> why. The body is a constructed profile, not a measurement. The catalogue is
> demonstration data, so garment-data confidence is zero. Those brands are
> fictional: we did not put invented measurements under a real company's name,
> because that would misrepresent their sizing."

Then say where it goes:

> "Photograph a real body and that rises to about 58%. Add a tape-measured
> garment and it reaches 88%. The number is low because the data is weak, and
> the system would rather say so than flatter itself."

The exact arithmetic, if asked:

| Path | body × 0.5 | garment × 0.3 | coverage × 0.2 | total |
|---|---|---|---|---|
| Demonstration profile | 0.20 | 0.00 | 0.875 | **28%** |
| Real capture, demo catalogue | 0.80 | 0.00 | 0.875 | **58%** |
| Real capture, measured garment | 0.80 | 1.00 | 0.875 | **88%** |

Point at the **ESTIMATED** badges.

> "Every measurement carries where it came from. Nothing estimated is ever
> displayed as though it were measured, and there is no accuracy figure
> anywhere in this system — because we have not run the study that would earn
> one."

---

### 8 · Close *(30 seconds)*

> "The measurement method and the ease model are both published work, which we
> cite rather than claim. What is ours is the integration: one geometric
> representation shared by the measurement, the visualisation and the fit
> reasoning — and an explanation that is the computation itself rather than a
> description of it."

---

## Barcodes

| Brand | Product | S | M | L | XL |
|---|---|---|---|---|---|
| Meridian | Classic Oxford Shirt | 8901234500011 | **8901234500028** | 8901234500035 | 8901234500042 |
| Meridian | Stretch Twill Shirt | — | 8901234500059 | 8901234500066 | 8901234500073 |
| Northfield | Tailored Poplin Shirt | 8907654300014 | 8907654300021 | 8907654300038 | 8907654300045 |
| Kestrel | Relaxed Overshirt | 8905555100017 | **8905555100024** | 8905555100031 | 8905555100048 |
| Aria | Everyday Crew Tee | 8903333200010 | 8903333200027 | 8903333200034 | 8903333200041 |
| Aria | Stretch Fitted Tee | — | 8903333200058 | 8903333200065 | 8903333200072 |

Bold are the two used in the script.

---

## Questions you should expect

**"How accurate are the measurements?"**
> "We don't claim a figure, because we haven't run the study that would
> justify one. The geometry is verified by round trip — a body of known
> dimensions is rendered to a silhouette and recovered to within half a
> percent — but that tests the maths, not the photographs. Every value is
> labelled estimated and can be corrected."

This is a better answer than a number, and it is the true one.

**"Isn't this just a size chart with extra steps?"**
> "A chart maps one measurement to a letter. This compares seven dimensions,
> weights them, applies a hard constraint on the shoulder, and adjusts for
> fabric stretch. The Broad shoulders profile is the proof — same chest,
> different answer."

**"Why not use AI to generate the try-on image?"**
> "Because it would look convincing without being informative. A generated
> image cannot tell you the chest has 5 cm of room. Our shell is geometric,
> and the gap you see is the number the engine calculated."

**"Where does the garment data come from?"**
> "Right now, demonstration data, and the interface says so. Real data enters
> two ways: garments we tape-measure ourselves, or measurements transcribed
> from a brand's published size guide with the source URL recorded. Every row
> carries its provenance."

**"What happens if the photo is bad?"**
> "The capture quality is scored from five observable components and combined
> geometrically, so one bad component drags the whole figure down rather than
> being averaged away. The user gets specific guidance — stand square, move
> back, hold your arms out — and manual entry is always available."

**"Why is the neck missing from the fit analysis?"**
> "Because a horizontal scan of a silhouette cannot separate the neck from the
> shoulders — it came out about 10 cm too large, which scored collar fit at
> zero on every size. We removed it rather than show a confident wrong number.
> If you tape-measure your neck, collar fit comes back."

That last answer is worth volunteering if the conversation allows it. Knowing
what your system cannot do is the thing that distinguishes an engineer from a
student with a demo.

---

## If something goes wrong

| Symptom | Cause | Fix |
|---|---|---|
| Panels load but no fit result | Backend down | Check `/api/health`; restart `npm run dev` |
| Changes not appearing | Stale server — auto-reload is off by design | Restart the backend |
| 3D area blank | WebGL context lost | Reload the page |
| Camera scan won't read | Common; webcams struggle at this distance | Type the number — it is in the table above |
| Photo capture finds no person | Segmentation failed on the background | Switch to a demonstration body; say so plainly and move on |

**If the live capture fails, do not debug it in front of the examiner.** Say
"the capture path needs better lighting than this room has — here is the same
pipeline running on a stored profile", and continue. The measurement engine is
identical either way; only its input changed.
