"""Sections 6-16 of the comprehensive technical document."""

from build_technical import (
    PageBreak, Paragraph, Spacer, box, bullets, cap, chapter, code, eq, fig,
    h2, para, table,
)


def build():
    story: list = []
    S = Spacer

    # ---- 6 ---------------------------------------------------------------
    story += chapter(6, "The garment: shell, panels and seams",
        "Built from the garment's own measurements, never by scaling the body. What "
        "cannot be anchored to a recorded dimension is not drawn.")
    story += table([
        ["Dimension recorded", "What it shapes"],
        ["Chest / waist / hem width", "The torso's girth at those levels, doubled: a "
         "flat width is half a circumference"],
        ["Shoulder width", "The <i>width</i> of the torso's top ring — never a girth"],
        ["Body length", "Where the hem sits: shoulder height + length / stature"],
        ["Collar (neck width)", "A ring of its own at the neck opening"],
        ["Sleeve length", "How far the sleeve runs down the arm"],
        ["Cuff width", "The sleeve's girth at the wrist. Without it the sleeve is drawn "
         "straight rather than tapered, because a taper constant would be geometry the "
         "catalogue does not support"],
    ], [30, 70])
    story += [Paragraph("6.1 Two rules that were once mistakes", h2)]
    story += box("A span is not a girth; a collar is not a cross-section",
        "<b>Shoulder width</b> is a seam-to-seam span across the top of the garment. Fed "
        "into the girth anchors it once ballooned the shell across the whole upper torso. "
        "It now sets the <i>width</i> of a ring built from a width and a depth, whose "
        "girth is whatever its own outline measures.<br/><br/>"
        "<b>The collar</b> is an opening around the neck, not a section of the torso "
        "tube. Interpolating it once ran the shell from 41 cm at the neck to 116 cm at "
        "the chest straight through the shoulders, painting a false red band across a "
        "garment that fitted. It is now drawn as a ring of its own and never enters the "
        "torso loft. Both mistakes have regression tests named after them.", tone="warn")
    story += [
        Paragraph("6.2 The one derived quantity", h2),
        para("No garment dimension describes a bicep circumference, so the sleeve's upper "
             "girth is derived: the wearer's own upper-arm girth scaled by the room the "
             "garment allows at the chest."),
        Paragraph("G<sub>sleeve</sub> = G<sub>arm</sub> × "
                  "( G<sub>garment chest</sub> / G<sub>body chest</sub> )", eq),
        para("A shirt cut 16% larger than the chest therefore gets a sleeve 16% larger "
             "than the arm. That is one stated assumption over two measured quantities, "
             "and the interface says so. Without an upper-arm measurement no sleeve is "
             "drawn at all."),
        Paragraph("6.3 Panels and seams", h2),
        para("The shell is split into the front and back panels it would be cut from, at "
             "the wearer's left and right — where a side seam falls on an unshaped "
             "shirt. Five seam kinds are traced (shoulder, side, armhole, hem, collar), "
             "each carrying the measurement that placed it."),
        para("This is <b>not</b> a pattern. Real patterns have darts, ease distributed "
             "unevenly around a curve, seam allowances and grainlines. None of that is "
             "recorded anywhere in this system, so none of it is drawn."),
        PageBreak(),
    ]

    # ---- 7 ---------------------------------------------------------------
    story += chapter(7, "The material model",
        "Normalised parameters with stated meanings — not physical constants, and "
        "not pretending to be.")
    story += box("No fabricated physics",
        "There is no Young's modulus in this system, no elastic tensor, and no claim to "
        "one. Every material number is a value in a stated range with a stated meaning, "
        "chosen per fabric class and recorded with its reasoning in the fabric's "
        "<font face='Mono' size='9'>source_note</font>. That is an honest model. A "
        "fabricated modulus would look more scientific and be worth less than nothing.")
    story += table([
        ["Parameter", "Range", "Meaning", "Used by"],
        ["stretch_pct", "0–1", "Comfortable elongation across the fabric width "
         "(weft). Rigid poplin ≈ 0.02; cotton jersey ≈ 0.18; 5% elastane "
         "≈ 0.28", "Score and geometry"],
        ["warp_stretch_ratio", "0–1", "Lengthwise give as a fraction of the "
         "crosswise figure. Wovens ≈ 0.2, knits ≈ 0.6",
         "Explanation and ride-up"],
        ["usable_stretch_fraction", "0–1", "How much of the available stretch may "
         "count towards fit. A garment at its limit closes but does not fit",
         "Score and geometry"],
        ["recovery", "0–1", "How completely the fabric returns to shape after "
         "stretching", "Reported only"],
        ["stiffness", "0–1", "Resistance to being pulled into a shape: 0 drapes "
         "like jersey, 1 holds form like crisp poplin", "Geometry only"],
        ["gsm, is_knit, composition", "—", "Descriptive", "Displayed only"],
    ], [22, 10, 48, 20])
    story += [
        Paragraph("7.1 Anisotropy, and what it is allowed to do", h2),
        para("Woven cloth gives noticeably more across its width than along its length. A "
             "garment's girth wraps the body across the weft, while its length runs along "
             "the warp, so the two use different figures."),
        para("Crucially, lengthwise stretch is <b>not</b> counted towards fit. Pulling a "
             "garment down drags it off the shoulder rather than making it reach further; "
             "a jersey does not make a short sleeve reach the wrist. The warp figure "
             "therefore explains <i>why no relief is given</i> — the interface says "
             "that a fabric gives about 60% as much along its length but that lengthwise "
             "stretch is not counted towards fit — rather than supplying any."),
        PageBreak(),
    ]

    # ---- 8 ---------------------------------------------------------------
    story += chapter(8, "Material-aware deformation",
        "Where the shell would pass through the body, it is pushed out — as far "
        "as the fabric could actually go, and no further.")
    story += [fig("fig-deformation", 172, "Figure 8.1 — The deformation pass.")]
    story += [
        Paragraph("8.1 Why deform at all", h2),
        para("A garment measured smaller than the body cannot pass through it. Drawn as "
             "rigid geometry it does exactly that, and the picture then shows an "
             "impossible object. Fabric that stretches would instead sit <i>on</i> the "
             "body, taut, having given up some of its slack."),
        Paragraph("8.2 The budget", h2),
        Paragraph("budget = G<sub>body</sub> × stretch_pct × "
                  "usable_stretch_fraction,   capped at 8 cm", eq),
        para("This is not a new model. It is the same "
             "<font face='Mono' size='9'>stretch_capability_cm()</font> the fit engine "
             "has always used to decide how much shortfall a fabric absorbs, ceiling "
             "included. Reusing it is the point: geometry and score now draw on one "
             "material model rather than two that could drift apart."),
        Paragraph("8.3 Three rules", h2),
    ]
    story += bullets([
        "<b>Only intersections deform.</b> Where the garment already clears the body it "
        "is left exactly where its measurements put it. A loose shirt does not inflate "
        "because it happens to be jersey.",
        "<b>The budget is finite and per level.</b> A rigid poplin gives about 1 cm of "
        "girth on a 100 cm chest; a jersey about 8 cm after the ceiling. The poplin "
        "therefore stays visibly inside the body where it is badly undersized — the "
        "honest picture of a garment that does not fit.",
        "<b>Deformation never touches the score.</b> The fit engine reads measurements. "
        "What moves here is the drawing, and the clearance reported with it.",
    ])
    story += [
        Paragraph("8.4 Stiffness", h2),
        para("A stiff fabric will not follow a sharp change in the body's outline; it "
             "bridges across it. The deficit profile around each ring is therefore "
             "smoothed by an amount set by stiffness — a circular moving average "
             "whose width grows with the parameter. This is a geometric analogy for "
             "bending resistance, not a bending model: no stiffness modulus exists here "
             "and none is implied. It is what makes a crisp poplin sit differently from a "
             "soft jersey at identical measurements."),
        Paragraph("8.5 Spending the budget exactly", h2),
    ]
    story += box("Measured, not estimated",
        "An earlier version priced a push as <i>mean radial deficit × 2π</i>. "
        "That is exact only for a circle and only when every angle moves, and here "
        "neither holds: on a superellipse a uniform 0.5 cm push adds about 3.05 cm rather "
        "than 3.14, roughly 3% less. The estimate could therefore authorise spending more "
        "than the fabric had. The implementation now <b>measures</b> the perimeter the "
        "push actually produces and bisects for the largest share the budget covers, "
        "seeded with the linear estimate.", tone="warn")
    story += [
        Paragraph("8.6 Ride-up", h2),
        para("Fabric pulled taut around the chest has to find that width somewhere, and "
             "where it cannot give lengthwise it takes the length. A tight t-shirt rides "
             "up."),
        Paragraph("ride-up = L<sub>garment</sub> × (stretch used) × "
                  "(1 − warp_stretch_ratio)", eq),
        para("One stated principle rather than a fitted coefficient: a fabric giving "
             "equally in both directions steals nothing; one giving nothing lengthwise "
             "gives up all of it. Note which way this falls out — per centimetre "
             "stretched a high warp ratio rides up <i>less</i>, but a jersey stretches "
             "much further before reaching the same tension, so in absolute terms the "
             "stretch tee rides up more than the woven shirt."),
        S(1, 4),
    ]
    story += table([
        ["Garment", "Fabric", "Stretch", "Peak tension", "Girth used", "Ride-up"],
        ["Oxford shirt, size L", "Cotton oxford", "1%", "0.00", "0.00 cm", "0.00 cm"],
        ["Oxford shirt, size S", "Cotton oxford", "1%", "1.00", "3.91 cm", "0.56 cm"],
        ["Stretch tee, size M", "Cotton-elastane jersey", "14%", "0.66", "24.83 cm",
         "2.61 cm"],
    ], [21, 25, 11, 15, 14, 14])
    story += [Paragraph("Table 8.1 — Measured deformation on the reference body. "
                        "Identical geometry inputs; only the fabric differs.", cap)]
    story += [PageBreak()]

    # ---- 9 ---------------------------------------------------------------
    story += chapter(9, "Body–garment interaction: clearance and contact",
        "The measured relationship between two surfaces, and an honest account of "
        "what it does and does not tell us.")
    story += [fig("fig-clearance", 118,
                  "Figure 9.1 — Clearance is the radial gap between the two "
                  "outlines, measured at every sampled angle.")]
    story += [
        Paragraph("9.1 Definition", h2),
        para("Both surfaces are sampled at the same angular resolution about the same "
             "axis, so the comparison is ray by ray:"),
        Paragraph("c(level, θ) = r<sub>garment</sub>(level, θ) − "
                  "r<sub>body</sub>(level, θ)", eq),
        para("A negative value means the garment outline passes inside the body outline. "
             "This is a <b>geometric distance between two surfaces</b> — not a "
             "strain, a pressure, or a contact force. Nothing here models fabric "
             "mechanics."),
    ]
    story += box("What clearance adds, and what it does not",
        "Clearance is computed from the same girths the ease figures come from. For a "
        "level with ease <i>E</i>, mean clearance ≈ <i>E</i> / 2π — "
        "asserted by test to within 0.05 cm. It therefore carries <b>no independent "
        "information about magnitude</b>, and using it to adjust a fit score would count "
        "one measurement twice while looking like corroboration.<br/><br/>"
        "What it genuinely adds is <b>direction</b>. A chest ease of +16 cm is one number "
        "for a whole circumference; the clearance field can say the narrowest part of "
        "that gap is 1.7 cm and faces the front. That is why the engine accepts a "
        "clearance summary and reports it, while the score is arithmetically identical "
        "with and without it — asserted by a test.")
    story += [
        Paragraph("9.2 Contact states", h2),
        para("Each angle is classified into a named state. A level is described by its "
             "<b>tightest</b> point, not its average: a level loose almost all the way "
             "round with one intersection is a level with a problem, not a loose level."),
        S(1, 2),
    ]
    story += [fig("fig-contact", 155,
                  "Figure 9.2 — Contact-state bands over radial clearance. The 3D "
                  "surface, the panel rows and the written report read these same "
                  "thresholds.")]
    story += [
        Paragraph("9.3 Sleeve contact", h2),
        para("Sleeves are checked against the arm inside them and the torso beside them. "
             "The torso test is lateral rather than a full mesh intersection: both parts "
             "are surfaces of revolution about parallel axes, so their relationship at a "
             "given height is settled by comparing extents. Calling that general collision "
             "detection would overstate what is computed."),
    ]
    story += box("A metric that was wrong until it was looked at",
        "The first version reported any sleeve-torso overlap as a fault, and duly flagged "
        "every size of a well-fitting shirt. That overlap <i>is</i> the armhole — "
        "every set-in sleeve has one. It is now named "
        "<font face='Mono' size='9'>armhole_overlap_cm</font> for what it measures, and "
        "the only genuine fault the test can detect is a sleeve reaching past the body's "
        "centre line.", tone="warn")
    story += [PageBreak()]

    # ---- 10 --------------------------------------------------------------
    story += chapter(10, "The fit engine",
        "Pure arithmetic over plain data, with every intermediate value retained.")
    story += [
        Paragraph("10.1 The per-dimension pipeline", h2),
        code("""garment flat measurement
  -> comparable quantity      (widths doubled to girths)
  -> raw ease = garment - body
  -> stretch relief           (circumferences only, bounded)
  -> effective ease
  -> scored against the ease band for this class and intent
  -> classified"""),
        Paragraph("10.2 Ease and stretch relief", h2),
        Paragraph("E<sub>raw</sub> = G<sub>garment</sub> − G<sub>body</sub>", eq),
        para("Stretch is <b>relief, not inflation</b>. The allowance is zero when the "
             "garment already has enough room — otherwise a jersey would score as "
             "too loose purely for being stretchy — and is capped at the amount "
             "needed to reach the bottom of the ideal band, so stretch can lift a tight "
             "garment into an acceptable fit but never past it into a loose one."),
        Paragraph("A = min( capability, max(0, ideal<sub>min</sub> − "
                  "E<sub>raw</sub>) )", eq),
        Paragraph("E<sub>eff</sub> = E<sub>raw</sub> + A", eq),
    ]
    story += box("This was wrong first",
        "The original implementation applied the capability unconditionally, inflating "
        "every girth on a stretch fabric. Well-fitting knits consequently read as "
        "oversized: a knit waist with +12 cm of ease was scored as +20 cm. Relief-only is "
        "the correction.", tone="warn")
    story += [
        Paragraph("10.3 Scoring", h2),
        para("Each dimension is scored on a plateau curve: 100 inside the ideal band, "
             "falling linearly outside it, with an <b>asymmetric penalty</b> — "
             "tight is penalised harder than loose, because a garment that binds is "
             "unwearable while one slightly loose is merely not ideal."),
        S(1, 2),
    ]
    story += [fig("fig-scoring", 150,
                  "Figure 10.1 — The scoring curve for chest on a woven shirt at "
                  "regular intent. The band is the target; the asymmetry is deliberate.")]
    story += [
        Paragraph("10.4 Aggregation and the veto", h2),
        para("Dimension scores combine as a weighted mean, then two corrections apply. A "
             "<b>critical-dimension veto</b> caps the aggregate at 45 when a critical "
             "dimension fails, and the <b>verdict is capped by the worst single "
             "dimension</b> so that an average cannot hide one unwearable measurement."),
    ]
    story += box("Why the veto exists",
        "Without it the arithmetic drifts towards the largest size. A garment far too wide "
        "across the shoulders scores well on chest, waist and hem, and a plain weighted "
        "mean lets those three outvote the one that makes the garment unwearable. The "
        "shoulder is the critical dimension for a shirt because it cannot be altered by "
        "the wearer and cannot be relieved by fabric stretch — it is a span, not a "
        "girth.")
    story += [
        Paragraph("10.5 Confidence", h2),
        para("Confidence combines body-measurement quality (weight 0.5), garment-data "
             "provenance (0.3) and dimensional coverage (0.2). Garment provenance is "
             "weighted by <i>source</i> rather than by mere presence:"),
        S(1, 2),
    ]
    story += table([
        ["Provenance", "Tier", "Weight", "Meaning"],
        ["PHYSICALLY_MEASURED", "3", "1.00", "A tape on the actual garment"],
        ["OFFICIAL_SIZE_CHART", "2", "0.80", "The brand's published chart. Describes the "
         "pattern, not the garment: cutting and finishing move real dimensions away "
         "from it"],
        ["USER_ENTERED", "1", "0.40", "Someone measured something; nothing here verified "
         "how"],
        ["SYNTHETIC_DEMO", "0", "0.00", "Constructed for demonstration. Contributes "
         "nothing, by design"],
    ], [26, 8, 10, 56])
    story += [PageBreak()]

    # ---- 11 --------------------------------------------------------------
    story += chapter(11, "Recommendation, cross-brand translation and explanation",
        "Choosing a size, translating it across brands, and rendering the reasoning.")
    story += [
        Paragraph("11.1 Choosing", h2),
        para("Every size is analysed and ranked. A size that triggered a critical veto is "
             "never recommended even if it is the highest scoring available. If nothing "
             "is suitable the recommendation is <b>empty rather than a least-bad "
             "guess</b> — telling someone the garment does not come in their size is "
             "more useful than sending them a shirt that will not fit."),
        para("Sizes that cannot be compared at all are omitted rather than reported as a "
             "bad fit. “We cannot tell” and “it does not fit” are "
             "different answers, and the interface keeps them different."),
        Paragraph("11.2 Cross-brand translation", h2),
        para("The same body is analysed against every brand's own measurements. Because "
             "the comparison is in centimetres, the answer to “I am a medium "
             "— what am I here?” never assumes a medium is a medium. Two "
             "brands' mediums routinely resolve to different labels, which is the point."),
        Paragraph("11.3 The trace as the interface", h2),
    ]
    story += box("One computation, not two",
        "The explanation is not generated <i>about</i> the computation — it "
        "<b>is</b> the computation's intermediate state, rendered. There is no prose "
        "generator that could describe the maths differently from how it ran, because "
        "there is only one of them. If the interface says a chest ease is 6.2 cm, that "
        "number is <font face='Mono' size='9'>effective_ease_cm</font> on the chest "
        "result; change the engine and the sentence changes with it. No language model is "
        "involved anywhere in producing an explanation.")
    story += [
        para("Each dimension reports its body value and source, its garment value and "
             "provenance, raw ease, stretch capability and how much was drawn on, "
             "effective ease, the ideal band and why that band is what it is, the score, "
             "the weight and the classification. Skipped dimensions are recorded with a "
             "reason rather than silently dropped, because a result computed from three "
             "of seven dimensions is a different claim from one computed from all seven."),
        S(1, 4),
    ]
    story += [fig("fit-analysis", 112,
                  "Figure 11.1 — The fit panel. Every figure shown is read from the "
                  "trace object; nothing is restated or rounded independently.")]
    story += [PageBreak()]

    # ---- 12 --------------------------------------------------------------
    story += chapter(12, "Data, provenance and the database",
        "What is stored, what is deliberately not, and why the catalogue currently "
        "scores zero.")
    story += [
        Paragraph("12.1 Schema", h2),
        para("SQLite through SQLAlchemy 2.0. Five tables: fabric, brand, product, "
             "product_size and garment_measurement. Every measurement row carries its own "
             "provenance, source URL and verification date, so a value transcribed from a "
             "size chart is never confused with one taken with a tape."),
        S(1, 2),
    ]
    story += table([
        ["Table", "Rows", "Notes"],
        ["fabric", "5", "Normalised material parameters, with reasoning in source_note"],
        ["brand", "4", "All fictional; no real brand is named with invented measurements"],
        ["product", "6", "Woven shirts and knit tees"],
        ["product_size", "23", "Each with a barcode"],
        ["garment_measurement", "154", "All SYNTHETIC_DEMO at present"],
    ], [22, 10, 68])
    story += box("Why the catalogue is fictional",
        "Putting invented numbers under a real brand's name would misrepresent that "
        "company's sizing to anyone reading the output. The catalogue therefore uses four "
        "invented brands, and every measurement is marked "
        "<font face='Mono' size='9'>SYNTHETIC_DEMO</font>, which carries a confidence "
        "weight of exactly zero.<br/><br/>"
        "The consequence is that the running system reports <b>0% garment-data confidence "
        "and 28% overall</b>. That is the correct and intended behaviour, not a defect: "
        "the system is accurately reporting that it is working from demonstration data. "
        "Tape-measuring real garments is the single change that would move it.")
    story += [
        Paragraph("12.2 What is not stored", h2),
        para("No photograph, and no body measurement. A body profile exists for the "
             "duration of one request. This is why "
             "<font face='Mono' size='9'>BodyProfile</font> and "
             "<font face='Mono' size='9'>SizeFitResult</font> appear in the class diagram "
             "with dashed connectors: they are computed, not persisted."),
        PageBreak(),
    ]

    # ---- 13 --------------------------------------------------------------
    story += chapter(13, "API surface",
                     "Twelve endpoints. All exercised, all returning 200.")
    story += table([
        ["Method", "Endpoint", "Purpose"],
        ["GET", "/api/health", "Liveness, uptime and runtime detail"],
        ["GET", "/api/catalogue/brands", "List brands"],
        ["GET", "/api/catalogue/products", "List products"],
        ["GET", "/api/catalogue/products/{id}", "One product with its sizes and fabric"],
        ["GET", "/api/catalogue/barcode/{code}", "Resolve a scanned barcode to a size"],
        ["POST", "/api/measurement/estimate", "Landmarks and widths to measurements"],
        ["POST", "/api/measurement/calibrate", "Correct sections against a tape "
         "measurement"],
        ["POST", "/api/bodymodel/sections", "Profile to cross-section stack"],
        ["POST", "/api/bodymodel/surface", "Body surface, garment shell, clearance, "
         "deformation, seams"],
        ["POST", "/api/fit/analyse", "Full fit analysis with trace, for every size"],
        ["POST", "/api/fit/cross-brand", "Translate a size across the catalogue"],
        ["POST", "/api/validation/summarise", "Aggregate estimate-versus-tape "
         "observations"],
    ], [10, 34, 56])
    story += [
        para("Domain errors raise <font face='Mono' size='9'>ValueError</font> and are "
             "mapped to HTTP 422 — the request is answerable in principle but not "
             "with the data supplied — while a missing product is a 404. That "
             "distinction matters to a client deciding whether to retry or to ask the "
             "user for more input."),
        PageBreak(),
    ]

    # ---- 14 --------------------------------------------------------------
    story += chapter(14, "Testing, verification and performance",
        "What the numbers are, and what they do and do not establish.")
    story += table([
        ["Gate", "Result"],
        ["Backend tests (pytest)", "268 passed"],
        ["Frontend tests (Vitest)", "31 passed"],
        ["ruff", "All checks passed"],
        ["mypy (strict)", "51 source files, no issues"],
        ["oxlint", "Clean"],
        ["tsc --noEmit", "Clean"],
        ["Frontend build", "Succeeds"],
        ["Application startup", "OK"],
        ["Interface checks", "36 of 36, with no console, page or network errors"],
    ], [40, 60])
    story += [Paragraph("14.1 What the tests actually protect", h2)]
    story += bullets([
        "<b>Measurability.</b> Every outline's perimeter equals the girth it was built "
        "from.",
        "<b>Cross-route consistency.</b> The 3D view and the fit panel return "
        "<i>identical</i> clearance, and a second test proves measured sections change "
        "the answer, so the two cannot agree by both being wrong.",
        "<b>Score invariance.</b> Attaching clearance leaves every score arithmetically "
        "unchanged.",
        "<b>No invented anatomy.</b> Interpolated rendering rings are never named in an "
        "explanation.",
        "<b>Material really moves geometry.</b> Identical measurements in different "
        "fabrics produce different vertices.",
        "<b>Budget bounds.</b> Deformation never exceeds the fabric's stretch capability.",
        "<b>Round-trip.</b> A synthetic body of known dimensions is rendered to a "
        "silhouette and recovered.",
    ])
    story += [
        Paragraph("14.2 Performance", h2),
        para("Measured on the reference laptop (Intel Core i9-13900H, 16 GB, integrated "
             "graphics, no CUDA), median of 25 requests:"),
        S(1, 2),
    ]
    story += table([
        ["Operation", "Median", "95th percentile"],
        ["POST /api/fit/analyse — 4 sizes, full geometry", "19.1 ms", "21.3 ms"],
        ["POST /api/bodymodel/surface — shell and deformation", "8.8 ms", "10.5 ms"],
        ["POST /api/fit/cross-brand — 6 products", "8.0 ms", "10.1 ms"],
    ], [56, 22, 22])
    story += box("Profiled, not guessed",
        "The first optimisation attempt targeted the bisection loop in the deformation "
        "pass and achieved essentially nothing: 80.9 ms became 79.0 ms. Profiling showed "
        "the real cost was <font face='Mono' size='9'>section_outline()</font> — "
        "174,000 superellipse point evaluations per analysis, each with two fractional "
        "powers, mostly recomputing identical unit shapes. Caching the unit outline (the "
        "girth is applied afterwards, so the measurability invariant is untouched) took "
        "the analysis to <b>19.1 ms, a 4.2× improvement</b>. The plausible fix and "
        "the correct fix were not the same one.")
    story += [PageBreak()]

    # ---- 15 --------------------------------------------------------------
    story += chapter(15, "Validation: what is not yet known",
        "The most important section in this document, and the shortest to summarise: "
        "the system's accuracy is unknown.")
    story += box("The current status, quoted from the API",
        "“No validation data has been collected. This system's measurement accuracy "
        "and size-recommendation accuracy are therefore unknown, and no figure for either "
        "should be quoted.”<br/><br/>"
        "That is the literal response of "
        "<font face='Mono' size='9'>GET /api/validation/status</font> today.",
        tone="warn")
    story += [
        Paragraph("15.1 Four different things", h2),
        para("These are routinely conflated, and this project keeps them separate:"),
    ]
    story += table([
        ["Term", "What it means here", "Status"],
        ["Demonstration", "The system runs and produces output on constructed data",
         "Done"],
        ["Testing", "Automated checks that the code computes what it was designed to",
         "299 tests passing"],
        ["Validation", "Comparison of system output against independent ground truth",
         "<b>Not started</b>"],
        ["Real-world accuracy", "How well it performs for actual users on actual garments",
         "<b>Unknown</b>"],
    ], [18, 52, 30])
    story += [
        Paragraph("15.2 What the framework computes", h2),
        para("Implemented and tested, waiting on data: mean absolute error, bias, spread "
             "(the sample standard deviation of the signed error), largest absolute "
             "error, mean absolute percentage error, and size-recommendation agreement as "
             "exact-match and within-one-size rates."),
    ]
    story += box("Bias and mean absolute error answer different questions",
        "A method reading 3 cm high on half its subjects and 3 cm low on the other half "
        "has a bias of <b>zero</b> and a mean absolute error of <b>3 cm</b>: unbiased and "
        "unreliable. A report showing only the first would flatter it, so this one shows "
        "both.<br/><br/>"
        "Two further deliberate choices: spread is reported as <i>undefined</i> rather "
        "than 0.00 for a single observation, because one point has no spread and printing "
        "zero would imply perfect consistency; and a site needs <b>five</b> observations "
        "before any figure is described as reportable. Two observations produce a mean "
        "and a standard deviation that are arithmetically valid and evidentially "
        "worthless.")
    story += [Paragraph("15.3 How to run a study", h2)]
    story += bullets([
        "Capture front and side photographs and record the system's estimates.",
        "Tape-measure the same sites, ideally by someone who has not seen the estimates.",
        "Record each pair with an opaque subject identifier — never a name, since "
        "body measurements are personal data.",
        "Aggregate through the validation panel or "
        "<font face='Mono' size='9'>POST /api/validation/summarise</font>.",
    ])
    story += [
        para("A result would establish how well <i>this</i> pipeline recovers <i>these</i> "
             "measurements on <i>those</i> subjects under the study's capture conditions. "
             "It would establish nothing about subjects unlike the sample, and this "
             "project's model is built for adult male proportions only. A study of ten "
             "subjects is a pilot, not a validation, and should be described as one."),
        PageBreak(),
    ]

    # ---- 16 --------------------------------------------------------------
    story += chapter(16, "Limitations and future research",
        "Stated plainly, so that nothing here is mistaken for something it is not.")
    story += [Paragraph("16.1 Limitations", h2)]
    story += table([
        ["Area", "Limitation"],
        ["Validation", "No study conducted. Accuracy unknown; no figure claimed"],
        ["Garment data", "All 154 measurements synthetic; garment confidence 0%"],
        ["Population", "Adult male proportions only. A female body would produce numbers, "
         "but bust shaping alone makes the chest cross-section a poorer model"],
        ["Shape parameters", "Superellipse exponents and front ratios are reasoned with "
         "written rationales, not fitted to scan data. They change appearance, never a "
         "measured girth"],
        ["Cloth behaviour", "No drape, gravity, collision response or weave mechanics. "
         "Deformation is geometric"],
        ["Collision", "Lateral extent comparison, not general mesh intersection"],
        ["Pose", "A single standing A-stance. No pose variation"],
        ["Garment types", "Upper body only: woven shirts and knit tees"],
        ["Construction", "Panels and seams are traced, but there are no darts, seam "
         "allowances or grainlines, because none are recorded"],
    ], [20, 80])
    story += [
        Paragraph("16.2 On SMPL-X, and why it was declined twice", h2),
        para("SMPL-X was evaluated at two separate stages and rejected both times. The "
             "reasoning is not that our model looks better — it does not. It is that "
             "this system's claim is that it compares <i>measured</i> quantities, and "
             "fitting a learned shape space replaces a measured girth with a regressed "
             "one. That is an upgrade in everything a viewer looks at and a downgrade in "
             "the one number the fit engine depends on."),
        para("The second evaluation strengthened rather than weakened the argument, "
             "because by then the measurability invariant carried more: seven trunk "
             "levels, a garment anchored at six dimensions, and a deformation budget "
             "spent against a measured girth. Every one of those would become an estimate "
             "downstream of the shape coefficients. Licensing is a secondary but real "
             "constraint — non-commercial research and education only, with model "
             "files not redistributable. And SMPL-X would not improve the garment side at "
             "all, which is half the system."),
        para("If pose ever becomes a requirement, the recommended shape is SMPL-X as an "
             "<i>optional renderer</i>, fitted under the constraint that its girths match "
             "the measured ones, labelled as a visualisation rather than a "
             "reconstruction, and never read by the fit engine."),
        Paragraph("16.3 Future research", h2),
    ]
    story += table([
        ["Direction", "What it would require", "Status"],
        ["Real-garment validation study", "Tape measurements of real garments and "
         "subjects", "Framework built; data outstanding"],
        ["Parametric body models", "Constrained SMPL-X fitting that preserves measured "
         "girths", "Investigated; deliberately deferred"],
        ["Cloth simulation", "A drape and collision solver", "Not started"],
        ["Differentiable physics", "Gradient-based fit optimisation", "Not started"],
        ["Photorealistic try-on", "Diffusion-based VTON and neural rendering",
         "Not started"],
        ["Female and lower-body garments", "New anatomical section models and ease bands",
         "Not started"],
    ], [26, 44, 30])
    story += box("The most valuable next step is not code",
        "The system's largest weakness is not its geometry. It is that the catalogue is "
        "fictional, which is why it honestly reports 0% garment-data confidence. "
        "Tape-measuring two or three real shirts, and one real body, would move that "
        "figure further than any further modelling work — and it is the one thing no "
        "amount of code can supply.")
    story += [
        S(1, 14),
        Paragraph("Prepared from build 329fe12. Every figure quoted in this document was "
                  "measured on the running system at the time of writing; none is an "
                  "estimate or a projection.", cap),
    ]
    return story
