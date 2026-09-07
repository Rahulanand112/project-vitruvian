# Garment measurement protocol

How to measure a real shirt so its numbers can enter the catalogue as
`PHYSICALLY_MEASURED` rather than `SYNTHETIC_DEMO`.

**What you need:** a tape measure, a flat table or floor, and 2–3 shirts.
**Time:** about 10 minutes per shirt.

---

## Before you start

1. **Lay the shirt flat**, face up, on a hard flat surface. Not on a bed.
2. **Smooth out wrinkles** and make sure the shirt is not stretched or bunched.
3. **Button it** if it has buttons, including the collar button.
4. **Line up the side seams** so the shirt is symmetric. If the front and back
   are twisted relative to each other the chest measurement will read wide.
5. Measure in **centimetres**, to the nearest 0.5 cm.

Everything below is a **flat** measurement — measured across the garment as it
lies, not around it. The system doubles flat widths itself. Do not double them
yourself; that is the single most common way this goes wrong.

---

## The six measurements

### 1. Chest width — `chest_width`
Find the bottom of the armhole on each side. Measure **straight across the
shirt from one armhole bottom to the other**, keeping the tape parallel to the
hem.

> Typical adult men's M: 52–56 cm

### 2. Waist width — `waist_width`
Measure straight across the shirt at its **narrowest point**, usually about
halfway between the armhole and the hem. If the shirt has no taper, measure at
the midpoint between chest and hem.

> Typical adult men's M: 49–53 cm

### 3. Hem width — `hem_width`
Measure straight across the **very bottom opening** of the shirt.

> Typical adult men's M: 51–55 cm

### 4. Shoulder width — `shoulder_width`
Find the point where the shoulder seam meets the sleeve seam on each side.
Measure **across the back** from one of those points to the other, following
the shirt's surface rather than lifting the tape into the air.

> Typical adult men's M: 44–46 cm
> This is the measurement the system treats as a hard constraint, so it is
> worth taking care over.

### 5. Sleeve length — `sleeve_length`
From the point where the shoulder seam meets the sleeve seam, measure **along
the top of the sleeve** to the end of the cuff.

- For a **long-sleeve** shirt, record this.
- For a **short-sleeve** shirt, **skip it.** A 22 cm sleeve is not comparable
  to an arm length, and the system will refuse to compare them.

> Typical adult men's M, long sleeve: 60–63 cm

### 6. Body length — `body_length`
From the **highest point of the shoulder** (where the shoulder seam meets the
collar), measure straight down the front to the bottom hem.

> Typical adult men's M: 71–75 cm

---

## Optional, if you have time

### Collar / neck width — `neck_width`
With the collar buttoned, measure across the collar from the centre of the
button to the centre of the buttonhole. **Flat, not around.**

> Typical adult men's M: 19.5–20.5 cm

### Cuff / sleeve opening — `cuff_width`
Measure straight across the sleeve opening.

---

## What to send back

For **each shirt**, send:

```
Brand:          (as printed on the label)
Product name:   (or a description, e.g. "blue checked casual shirt")
Size label:     (as printed, e.g. M, L, 40)
Long or short sleeve:
Fabric:         (copy the composition from the care label, e.g. "100% cotton"
                 or "97% cotton, 3% elastane")
Knit or woven:  (a t-shirt is knit; a button-up shirt is almost always woven)
Barcode:        (the EAN/UPC number under the barcode, if the tag is still on)

chest_width:    ___ cm
waist_width:    ___ cm
hem_width:      ___ cm
shoulder_width: ___ cm
sleeve_length:  ___ cm   (skip for short sleeve)
body_length:    ___ cm
neck_width:     ___ cm   (optional)
cuff_width:     ___ cm   (optional)
```

The fabric composition matters: it sets the stretch figure, and stretch is the
one fabric property that changes the fit calculation.

---

## Also useful: your own measurements

Two tape measurements of yourself turn the body profile from fully estimated
into partly verified, and give the system something to calibrate against.

- **Chest** — around the fullest part, tape level and snug but not tight,
  arms relaxed at your sides, measured after breathing out normally.
- **Waist** — around your natural waist, the narrowest point, usually just
  above the navel.

These are entered as `TAPE_MEASURED` and override the estimates.

---

## Why this matters

Every measurement in the catalogue carries a provenance label that is shown in
the interface. Right now the seeded brands are marked `SYNTHETIC_DEMO`, and the
system reports its garment-data confidence as 0% because of it — correctly.

Measured shirts enter as `PHYSICALLY_MEASURED`, and the confidence figure rises
because there is now a real reason for it to. That is the difference between a
demo that shows a number and a demo that can defend it.
