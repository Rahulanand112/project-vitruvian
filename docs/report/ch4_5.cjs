/**
 * Chapters 4 and 5.
 */
const L = require('./lib.cjs')
const { run, p, chapter, h2, h3, bullet, figure, table, equation } = L

/* ================================================================== *
 * CHAPTER 4 - DESIGN APPROACH AND DETAILS
 * ================================================================== */

function chapter4() {
  return [
    ...chapter(4, 'Design Approach and Details'),

    h2('4.1', 'System Architecture'),
    p(
      'Figure 4.1 shows the overall architecture. The system is split into a client that runs in the browser and a server that holds the domain logic. The split is drawn so that the boundary between them doubles as the privacy boundary: everything to do with images happens on the client, and only numbers cross to the server.',
    ),
    ...figure('4.1', 'fig4-1.jpg', 'System architecture', 340),
    p([
      run('Client. ', { bold: true }),
      run(
        'The browser runs the onboarding flow, the workspace and the 3D view. When the user supplies photographs, MediaPipe’s pose landmarker and image segmenter process them locally. A silhouette extractor turns the person mask into a profile of body widths at 201 heights, and these numbers, together with the landmark coordinates, are what get sent to the server. The photographs themselves are discarded. The user’s profile lives in an in-memory store and disappears when the tab is closed, by design.',
      ),
    ]),
    p([
      run('Server. ', { bold: true }),
      run(
        'The backend is a FastAPI application whose routes are thin adapters over a pure domain layer. The domain layer has no web or database imports at all, so the whole fit engine can be tested from plain numbers. Its main parts are the measurement engine, the cross-section body model, the garment shell and deformation, the fit engine, the heatmap classifier and the recommendation logic. The catalogue is stored in SQLite and regenerated from a declarative seed file.',
      ),
    ]),
    p([
      run('The single geometry pipeline. ', { bold: true }),
      run(
        'The most important design rule is that the 3D view and the fit report are built by the same function, dressed_body() in services/geometry.py. Early in the project, the two were built separately and disagreed by up to 0.45 cm on a deep-chested test body, which was visible at the one decimal place the interface prints. Since then there has been one pipeline, and a regression test checks that both routes report identical clearance for male and female bodies.',
      ),
    ]),
    p('The server exposes 19 endpoints, listed in Table 4.1.'),
    ...table(
      '4.1',
      'API endpoints',
      ['Method', 'Path', 'Purpose'],
      [
        ['GET', '/api/health', 'Service health and runtime details'],
        ['GET', '/api/catalogue/brands', 'List brands'],
        ['GET', '/api/catalogue/products', 'List products, filterable by body type and garment type'],
        ['GET', '/api/catalogue/garment-types', 'Garment types offered for a body type'],
        ['GET', '/api/catalogue/products/{id}', 'Product detail with sizes and provenance'],
        ['GET', '/api/catalogue/barcode/{code}', 'Resolve a scanned barcode to a product and size'],
        ['GET', '/api/body/measurement-ranges', 'Accepted and typical bounds for each measurement'],
        ['POST', '/api/body/validate', 'Review a profile for typing mistakes and inconsistencies'],
        ['POST', '/api/measurement/estimate', 'Estimate measurements from a capture (numbers only)'],
        ['POST', '/api/measurement/calibrate', 'Calibrate the girth model from one tape measurement'],
        ['POST', '/api/bodymodel/sections', 'Cross-section model for a profile'],
        ['POST', '/api/bodymodel/surface', 'Body and garment surfaces, clearance and heatmap states'],
        ['POST', '/api/fit/analyse', 'Analyse every size of one catalogue product'],
        ['POST', '/api/fit/analyse-inline', 'Analyse a garment the user typed in (no database access)'],
        ['POST', '/api/fit/cross-brand', 'Best size in every catalogue product'],
        ['POST', '/api/fit/ideal-garment', 'Garment measurements that would fit this body'],
        ['GET', '/api/fit/fabric-choices', 'Stretch options for a typed-in garment'],
        ['GET', '/api/validation/status', 'Whether any accuracy figure may be reported'],
        ['POST', '/api/validation/summarise', 'Aggregate estimate-versus-tape observations'],
      ],
      [0.11, 0.37, 0.52],
      { size: 20 },
    ),
    p(
      'The catalogue database has five tables, shown in Table 4.2. Every garment measurement row carries a provenance value, and the seed file declares its own provenance in a notice block at the top.',
    ),
    ...table(
      '4.2',
      'Database tables',
      ['Table', 'Contents', 'Rows'],
      [
        ['fabric', 'Name, composition, stretch percentage, usable fraction, warp ratio, recovery, stiffness, knit flag', '8'],
        ['brand', 'Brand name and notes (all three brands are fictional)', '3'],
        ['product', 'Brand, name, garment class, garment type, body type, sleeve or leg style, fabric', '72'],
        ['product_size', 'Product, size label, sort order, barcode', '393'],
        ['garment_measurement', 'Size, dimension, value in centimetres, provenance, source, verification date', '2,832'],
      ],
      [0.2, 0.65, 0.15],
    ),

    h2('4.2', 'Design'),

    h3('4.2.1', 'Data Flow Diagram'),
    p(
      'Figure 4.2 is the context-level data flow diagram. The shopper supplies their details and photographs and receives measurements, a 3D body and a recommendation. A catalogue maintainer supplies garment measurements with their provenance. The name and the photographs are marked because they stay in the browser.',
    ),
    ...figure('4.2', 'fig4-2.jpg', 'Data flow diagram, level 0', 400),
    p(
      'Figure 4.3 breaks the system into six processes. Capture (1.0) runs in the browser and produces landmarks and width profiles. Measurement estimation (2.0) turns these into girths and lengths with confidences, which go into the profile store (D2) along with anything the user types. The body surface (3.0) and the garment shell (4.0) are built from the profile and the catalogue (D1). The fit is scored (5.0) and the heatmap classified (6.0), and both results go back to the shopper.',
    ),
    ...figure('4.3', 'fig4-3.jpg', 'Data flow diagram, level 1', 430),

    h3('4.2.2', 'Use Case Diagram'),
    p(
      'Figure 4.4 shows the use cases. The shopper is the main actor. Analysing a fit always includes choosing a garment, whether from the catalogue, by barcode or by typing it in. The catalogue maintainer adds garment data and, during a validation study, records tape measurements against the system’s estimates.',
    ),
    ...figure('4.4', 'fig4-4.jpg', 'Use case diagram', 400),

    h3('4.2.3', 'Class Diagram'),
    p(
      'Figure 4.5 shows the main domain classes. A BodyProfile holds a set of BodyMeasurement objects, each with its source and confidence. A Garment has several GarmentSize objects, each holding GarmentMeasurement values with their provenance, and is made of a Fabric. The profile is turned into a Surface of SurfaceRing outlines. The fit engine produces a SizeFitResult for each size, made of one FitDimensionResult per dimension, each scored against an EaseBand. A SizeRecommendation collects the results and the reasons. All of these are immutable Pydantic models.',
    ),
    ...figure('4.5', 'fig4-5.jpg', 'Class diagram of the domain model', 430),

    h3('4.2.4', 'Sequence Diagram'),
    p(
      'Figure 4.6 follows one complete interaction, from onboarding to the 3D result. Steps 3 to 5 happen entirely in the browser, and the photographs are discarded at step 5. Steps 10 and 15 call the same geometry pipeline, which is what guarantees that the fit report (step 13) and the 3D view (step 17) describe the same garment on the same body.',
    ),
    ...figure('4.6', 'fig4-6.jpg', 'Sequence diagram for a complete fit analysis', 430),
  ]
}

/* ================================================================== *
 * CHAPTER 5 - METHODOLOGY AND TESTING
 * ================================================================== */

function chapter5() {
  return [
    ...chapter(5, 'Methodology and Testing'),
    p(
      'This chapter describes how each part of the system works and then how we tested it. The order of the modules follows the order in which data moves through the system, from the first question the user answers to the colour of the 3D body.',
    ),

    h2('5.1', 'Module Description'),

    h3('5.1.1', 'Onboarding and Profile Module'),
    p(
      'The application opens on a welcome screen and then asks seven short questions, one per screen: the user’s name, which set of body proportions to use (men’s or women’s), height, the type of garment they are shopping for, their preferred fit (slim, regular or relaxed), an optional pair of photographs, and finally a review of everything entered. The workspace cannot be reached until onboarding is complete; a direct link to it sends the user back to the start.',
    ),
    p(
      'The name is used only to greet the user. It is held in the browser’s memory and has no field in any request the server accepts. The body type is described on screen as a choice of modelling assumptions, namely where each level of the body sits and how much room each kind of garment needs, rather than as a statement about the person.',
    ),
    p(
      'The profile store keeps every measurement together with its source. A value produced by the photographs is marked estimated, a value the user has looked at and accepted becomes user-confirmed, and a value the user has typed is tape-measured. The interface shows a badge for each, so a guess is never displayed as if it were a measurement.',
    ),
    p(
      'Height deserves a special mention. It is the only scale reference for the photographs, so every photo-derived measurement is proportional to it. When the user changes their height, the store rescales every estimated value by the ratio of the new height to the old one, which is exact because those values were computed from centimetres per pixel. Values the user typed or confirmed are left exactly as they were. Starting values for a user who skipped the photographs are recomputed from typical proportions for the new height.',
    ),

    h3('5.1.2', 'Browser Capture Module'),
    p(
      'When the user supplies photographs, two MediaPipe models run in the browser: the Pose Landmarker, which returns 33 body landmarks with a visibility score for each, and an image segmenter, which returns a person-probability mask. Neither the image nor the mask leaves the browser. The capture module turns them into a width profile: the width of the body at 201 evenly spaced heights between the top of the head and the soles of the feet.',
    ),
    p(
      'Measuring a width sounds trivial and is not. A plain scan across the mask at chest height would include the arms, adding roughly 20 cm to the chest. The extractor therefore measures only the run of foreground pixels that contains the body’s midline, taken as the mean horizontal position of the shoulder and hip landmarks. When the arms are held slightly away from the body, there is a strip of background between arm and torso and the run stops at the torso edge. This is why the capture instructions ask for arms held out. If the run takes up more than 92% of the row’s total foreground at chest height, the module concludes that the arms are touching the body and warns the user.',
    ),
    p('Four refinements were added during the second release:'),
    bullet([
      run('Sub-pixel edges. ', { bold: true }),
      run(
        'The segmenter returns a probability, so each body edge is a ramp rather than a step. Instead of counting whole pixels above 0.5, the extractor finds where the probability crosses 0.5 by linear interpolation between neighbouring pixels. On a hard black-and-white mask this gives exactly the old answer, which a test confirms.',
      ),
    ]),
    bullet([
      run('Band medians. ', { bold: true }),
      run(
        'Each of the 201 samples is the median width of all the mask rows in its slice, not the width of one row. A shadow or a chair leg touching the silhouette in a few rows would move an average but does not move a median.',
      ),
    ]),
    bullet([
      run('Mirror ensemble. ', { bold: true }),
      run(
        'Each photograph is processed twice, once as given and once flipped horizontally, with the left and right landmarks swapped back. The two passes disagree slightly because the pose model is not perfectly symmetric. The midpoint is used as the estimate and the disagreement is kept as a stability figure that lowers the confidence of any measurement built on an unstable landmark. This reduces random error. It cannot remove a bias that both passes share, and we say so in the interface.',
      ),
    ]),
    bullet([
      run('Separable legs. ', { bold: true }),
      run(
        'Below the crotch the midline falls in the gap between the legs. The extractor now returns every run in the row. Two runs of similar width are treated as two legs and one leg’s width is recorded. If the legs touch, there is no honest way to halve the single run, so that level is left empty rather than reported as zero.',
      ),
    ]),

    h3('5.1.3', 'Measurement Engine'),
    p(
      'The measurement engine runs on the server and turns the width profile and landmarks into body measurements. The first step is scale. The user’s stated height divided by the subject’s height in pixels gives the number of centimetres per pixel:',
    ),
    equation('ρ = H / hₚₓ', '5.1'),
    p(
      'where H is the stated height in centimetres and hₚₓ is the distance in pixels from the top to the bottom of the person mask. The mask is used because MediaPipe has no landmark at the top of the head. Any error in the stated height scales every measurement by the same proportion, so the interface calls height the calibration input rather than just another field.',
    ),
    p(
      'Next, the engine locates the body levels. Each level is placed at a fixed fraction of the distance from the shoulder line to the hip line, so the same rule works for people of different builds. The fractions differ between the two body types, as shown in Table 5.1. They are modelling assumptions taken from garment-drafting practice, not values from an anthropometric survey, and they are kept in one file with their reasoning so that a future validation study has one place to correct.',
    ),
    ...table(
      '5.1',
      'Body levels as a fraction of the shoulder-to-hip distance',
      ['Level', 'Men’s', 'Women’s', 'Reasoning'],
      [
        ['Chest / bust', '0.20', '0.17', 'The fullest trunk level; it sits higher on a female body, at the bust point'],
        ['Waist', '0.68', '0.62', 'The natural waist; higher and more defined on a female body'],
        ['Hip', '1.08', '1.14', 'Below the hip landmarks, which mark the joint rather than the widest part'],
      ],
      [0.18, 0.12, 0.13, 0.57],
    ),
    p(
      'At each level the engine reads the width from the front view and the depth from the side view, and treats the cross-section as an ellipse. The girth is the perimeter of that ellipse. An ellipse perimeter has no exact closed form, so we use Ramanujan’s second approximation [18]:',
    ),
    equation('P ≈ π [ 3(a + b) − √((3a + b)(a + 3b)) ]', '5.2'),
    p(
      'where a and b are half the width and half the depth. The error of this formula is far smaller than the error in the inputs. If no side photograph is given, the depth is assumed from a typical depth-to-width ratio for that level and body type, and the confidence of the result is reduced to show that a number was assumed rather than measured.',
    ),
    p(
      'A real torso is not an ellipse, so the engine allows a personal shape coefficient k that multiplies the elliptical girth. It is 1.0 by default, meaning no correction. If the user enters one tape measurement, k is solved for that person as the ratio of the tape value to the geometric value and applied to all their girths, because the mismatch between an ellipse and a real body is a property of the person, not of the one site they happened to measure.',
    ),
    p(
      'Shoulder width needs its own correction. MediaPipe places the shoulder landmarks at the ball of the shoulder joint, a few centimetres inside the bony point a tailor measures to, and a tape across the back follows a curve rather than a straight line. The engine applies the two effects separately for a men’s body:',
    ),
    equation('shoulder = (dₗₐₙₔₘₐᵣₖₛ + 5 cm) × 1.08', '5.3'),
    p(
      'The women’s correction is smaller. Both are stated assumptions. Because the shoulder can veto a size on its own, these two constants affect recommendations more than any others, which makes a single tape measurement of the shoulder the most useful calibration a user can provide.',
    ),
    p([
      run('What the engine refuses to measure. ', { bold: true }),
      run(
        'The engine does not estimate neck girth from photographs. We tried, and the result was consistently about 10 cm too large. A dedicated test now shows why: the neck sits at the foot of the steepest slope in the whole silhouette, where the width changes by about 4.9 cm for every 1% of body height, compared with 1.3 cm at the chest and 0.2 cm at the waist. Worse, the error is one-sided. Placing the level slightly too low picks up the trapezius and the shoulders, while placing it slightly too high changes almost nothing. A one-sided error is a bias, and averaging more photographs does not remove a bias. Collar fit is therefore skipped with a stated reason unless the user enters a neck measurement by tape.',
      ),
    ]),
    p([
      run('Capture quality. ', { bold: true }),
      run(
        'The engine scores each capture on five observable components, listed in Table 5.2, and combines them with a weighted geometric mean. A geometric mean is dominated by its weakest term, which is the right behaviour when every component matters. Each component also has its own hard floor. A capture whose landmarks were barely visible is refused with the specific problem named, even if the other four components are excellent. Captures with an overall quality below 0.60 are returned but marked provisional.',
      ),
    ]),
    ...table(
      '5.2',
      'Capture quality components',
      ['Component', 'Measured from', 'Weight'],
      [
        ['Landmark visibility', 'MediaPipe’s own visibility scores over the eight landmarks the engine uses', '3'],
        ['Pose squareness', 'Tilt of the shoulder line and the hip line from horizontal', '2'],
        ['Framing', 'Fraction of the image height the person occupies', '2'],
        ['Depth source', 'Whether depth was measured from a side view or assumed', '2'],
        ['View consistency', 'Whether the front and side views agree on the person’s height in frame', '1'],
      ],
      [0.22, 0.66, 0.12],
    ),
    p([
      run('Plausibility checks. ', { bold: true }),
      run(
        'Every measurement passes through three tiers of checks. Hard bounds reject obvious typing mistakes such as millimetres entered as centimetres. Typical bounds flag values outside the range the body model was designed around and ask the user to confirm them. Relationship checks warn when two values disagree in a way that usually means one was measured at the wrong place. Only the first tier ever rejects input.',
      ),
    ]),

    h3('5.1.4', 'Cross-Section Body Model'),
    p(
      'The body is represented as a stack of horizontal outlines, ordered from the crown downwards. The measured levels (chest or bust, waist, hip) come from the measurement engine. A shoulder ring is derived from the shoulder width, and underbust and abdomen rings are interpolated so that the trunk narrows and projects where a real one does.',
    ),
    p(
      'An ellipse is a poor model of a torso: the back is flatter than the front and the waist is closer to a rounded rectangle. Each outline is therefore an asymmetric superellipse, a member of the superquadric family of shapes [20],',
    ),
    equation('|x / a|ⁿ + |z / b|ⁿ = 1', '5.4'),
    p(
      'where n = 2 gives an ellipse and larger values give flatter sides. The front and back halves have different depths, set by a front ratio, so a chest can project forwards and a seat backwards. Each level has its own exponent and front ratio, and the women’s table has its own values: the bust projects further forward than a male chest, the waist is more defined and the hip is wider and shallower at the same girth. Figure 5.1 compares the men’s chest, waist and hip outlines with plain ellipses of the same girth.',
    ),
    ...figure('5.1', 'fig5-1.jpg', 'Superelliptical cross-sections (solid) against ellipses (dashed) of the same girth', 430),
    p([
      run('The rule that holds the whole model together is what we call the ', {}),
      run('measurability invariant', { bold: true }),
      run(
        ': every outline, whatever its shape, is scaled until its perimeter equals the girth it was built from. The shape parameters decide what the body looks like, but they cannot change a single measurement. A user who enters a 104 cm chest sees a body whose chest outline is exactly 104 cm round. A test checks this for every named shape of both body types. Without the rule, a change to a purely visual constant would silently change a number on screen, and the explanations would stop being true.',
      ),
    ]),
    p(
      'Profiling showed that sampling superellipse outlines dominated the cost of a fit analysis, at roughly 174,000 evaluations per request. Because the same unit shapes recur across every ring and every size, we cache the outline of each shape at unit width and scale it to the measured girth afterwards. This made the analysis about four times faster without touching the invariant, since the girth is still applied per level. Between rings, the 3D view uses centripetal Catmull-Rom interpolation [19], which replaced an earlier smoothstep curve that made the shoulders look stepped.',
    ),

    h3('5.1.5', 'Garment Shell and Material Model'),
    p(
      'The garment is built as its own set of outlines from its recorded measurements, not by inflating the body. A shirt’s chest, waist and hem widths become rings, its shoulder width sets the yoke, and its sleeve length and cuff width shape the sleeves. Flat measurements on a size chart describe half a circumference, so the system doubles them, in one place only, before comparing them with a body girth. Doubling twice is the most common way this calculation goes wrong, and it is covered by a test.',
    ),
    p(
      'Fabric enters the model in a deliberately limited way. Each fabric has a stretch percentage s and a usable fraction u (0.5 by default, meaning only half the fabric’s stretch is counted as comfortable). The capability c of a fabric to absorb a shortfall at a given body girth Gᵇ is:',
    ),
    equation('c = min( Gᵇ × s × u , 8 cm )', '5.5'),
    p(
      'The 8 cm cap keeps stretch corrective rather than decisive. Stretch is treated as relief, not as extra fabric. If the garment already has enough room, no stretch is applied. If it is short of the bottom of its target band, stretch is applied only as far as needed to reach that bottom:',
    ),
    equation('α = min( c , max(0 , eₘᵢₙ − e) )', '5.6'),
    p(
      'Our first version added stretch unconditionally and was wrong: it made every stretch garment look looser than its measurements, so well-fitting T-shirts were scored as oversized. We record the mistake because the symptom did not look like a bug. Stretch is also never applied to lengths or to shoulder width, since a stretchy fabric does not make a short sleeve reach the wrist.',
    ),
    p(
      'Where the garment shell would pass inside the body, a deformation step pushes it out to meet the body, but only as far as the same capability c allows. A rigid poplin shirt that is too small therefore stays visibly inside the body, which is the honest picture of a garment that will not close, while a jersey of the same size sits taut on the body. No physical constant such as a Young’s modulus is used anywhere; every material parameter is a normalised value with a stated meaning.',
    ),

    h3('5.1.6', 'Fit Engine'),
    p(
      'For each garment dimension, the fit engine looks up the body measurement it corresponds to (Table 5.3) and computes the ease:',
    ),
    equation('e = Gᵍ − Gᵇ', '5.7'),
    p(
      'where Gᵍ is the garment value converted to a comparable quantity and Gᵇ the body value. Positive ease means room. The same sign convention applies to every dimension, including lengths.',
    ),
    ...table(
      '5.3',
      'Garment dimensions and the body measurements they are compared with',
      ['Garment dimension', 'Body measurement', 'Comparison'],
      [
        ['Chest width (flat)', 'Chest or bust girth', 'Circumference (doubled)'],
        ['Waist width (flat)', 'Waist girth', 'Circumference (doubled)'],
        ['Hem width (flat)', 'Hip girth', 'Circumference (doubled)'],
        ['Shoulder width', 'Shoulder width', 'Linear span'],
        ['Sleeve length', 'Sleeve length (shoulder to elbow to wrist)', 'Length (long sleeves only)'],
        ['Body length', 'Shoulder to hip level', 'Length'],
        ['Collar width (flat)', 'Neck girth', 'Circumference (doubled)'],
        ['Cuff / sleeve opening (flat)', 'Upper-arm girth', 'Circumference (doubled)'],
        ['Waistband, seat, thigh, knee, leg opening', 'Waist, hip, thigh, knee and ankle girths', 'Circumference (bottoms)'],
        ['Inseam, rise', 'Inseam, rise', 'Length (bottoms)'],
      ],
      [0.35, 0.37, 0.28],
    ),
    p(
      'Each dimension is then scored against an ease band chosen by four things together: the body type, the garment class (woven shirt, knit top, woven bottoms or knit bottoms), the dimension and the wearer’s fit intent. Some of the regular-fit bands are shown in Table 5.4. Every band carries a written rationale that travels into the explanation shown to the user.',
    ),
    ...table(
      '5.4',
      'Selected ease bands for a regular fit (cm)',
      ['Dimension', 'Men’s', 'Women’s', 'Note'],
      [
        ['Woven shirt chest / bust', '14 to 22', '10 to 18', 'A woven has no give, so movement room must be cut in'],
        ['Knit top chest / bust', '4 to 12', '2 to 10', 'A knit supplies its own give and is cut far closer'],
        ['Woven shirt shoulder', '0 to 2.5', 'own band', 'Critical: can veto a size'],
        ['Woven shirt sleeve length', '−1 to 2', 'own band', 'Slightly long is acceptable; short is not'],
        ['Woven trouser waistband', '1 to 3', '1 to 3', 'Critical: too tight will not fasten, too loose will not stay up'],
        ['Knit (jogger) waistband', '−4 to 2', '−4 to 2', 'Elasticated bands are cut under the body and stretched on'],
      ],
      [0.27, 0.14, 0.14, 0.45],
    ),
    p(
      'The score for a dimension is a plateau with straight shoulders. Anywhere inside the band scores 100. Outside it, points are lost in proportion to the distance, at a rate that is always higher for tight than for loose, because a slightly loose garment can still be worn and a slightly tight one often cannot:',
    ),
    equation('S = clamp( 100 − pₜ · max(0, eₘᵢₙ − e′) − pₗ · max(0, e′ − eₘₐₓ) , 0 , 100 )', '5.8'),
    p(
      'Here e′ = e + α is the effective ease after stretch relief, and pₜ and pₗ are the tight and loose penalties per centimetre (9 and 3 for a men’s woven chest). A piecewise-linear curve was chosen over a smooth one on purpose, because every number has to be explainable in one sentence, such as "you are 3 cm below the band and each centimetre costs 9 points". Each dimension is also labelled too tight, tight, good, loose or too loose, with the boundary between tight and too tight set at a 25-point loss so that the label and the score can never disagree. Figure 5.2 plots the curve for a woven and a knit chest.',
    ),
    ...figure('5.2', 'fig5-2.jpg', 'The dimension scoring curve, verdict thresholds and veto ceiling', 420),
    p('Dimension scores are combined as a weighted mean. Three further rules then apply:'),
    bullet([
      run('Critical veto. ', { bold: true }),
      run(
        'If a critical dimension (the shoulder of a top or the waistband of a bottom) scores below 45, the size’s overall score is capped at 45 and the size is never recommended. Without this rule, an ease-based score always drifts towards the largest size, because a size that is far too wide at the shoulders still scores well at the chest, waist and hem.',
      ),
    ]),
    bullet([
      run('Verdict cap. ', { bold: true }),
      run(
        'The overall verdict word (excellent, good, acceptable, poor or unsuitable) cannot be better than the worst single dimension allows. A shirt with one genuinely tight dimension is never called excellent, even if its average is high.',
      ),
    ]),
    bullet([
      run('Tie-break. ', { bold: true }),
      run(
        'Because the curve is flat inside the band, neighbouring sizes often both score exactly 100. Before Release 2, the tie went to whichever size happened to be listed first. Now the tie goes to the size whose ease sits closest to the middle of its bands, weighted by importance (Equation 5.9). The argument is specific to this system: every body measurement is an estimate, so between two sizes that both fit, the better one is the one that still fits if the estimate is slightly wrong.',
      ),
    ]),
    equation('δ = Σ wᵢ · min(1, |eᵢ − mᵢ| / hᵢ) / Σ wᵢ', '5.9'),
    p(
      'where mᵢ and hᵢ are the midpoint and half-width of band i and wᵢ its weight. Sizes are sorted by score first and by δ second, so the tie-break never overrides a real difference in score.',
    ),
    p(
      'Fit intent shifts the bands without changing their width or penalties. Trunk girths move by −6 cm for slim and +8 cm for relaxed, the shoulder by −1 and +2 cm, and leg girths by half as much as trunk girths because a leg has less room to give away. The waistband and all lengths do not move at all: wanting a slim fit does not mean wanting short sleeves, and a relaxed trouser should not fall down.',
    ),
    p([
      run('Confidence and provenance. ', { bold: true }),
      run(
        'Each result carries a confidence made of three parts: the confidence of the body measurements (weight 0.5), the quality of the garment data (0.3) and the fraction of expected dimensions that could be compared (0.2). Garment data quality comes from the provenance of each value, using the weights in Table 5.5. Because the demonstration catalogue is entirely invented, the system reports 0% garment-data confidence on its own data. This is the intended result, and it will rise as soon as a real garment is measured.',
      ),
    ]),
    ...table(
      '5.5',
      'Provenance weights for garment data',
      ['Provenance', 'Weight', 'Meaning'],
      [
        ['Physically measured', '1.0', 'Measured with a tape on the actual garment'],
        ['Official size chart', '0.8', 'Transcribed from a published chart, with its source recorded'],
        ['User entered', '0.4', 'Typed in by a user; not verified'],
        ['Synthetic demo', '0.0', 'Constructed for demonstration; contributes nothing'],
      ],
      [0.26, 0.12, 0.62],
    ),

    h3('5.1.7', 'Heatmap Classifier'),
    p(
      'The heatmap colours each point on the body by how the garment fits there. In the first release it used fixed distance thresholds: a gap under 0.4 cm was "against the body", under 1.2 cm "very close", and so on, whatever the garment was. The fit engine, meanwhile, scored each dimension against a band that depended on the garment class, the body type and the fit intent. The two disagreed, and in the worst possible direction. A knit T-shirt with 4 cm of chest ease is a good fit to the engine, because the knit band starts at 4 cm, but its average radial gap is only about 0.64 cm, so the 3D body painted it as a warning next to a passing verdict.',
    ),
    p(
      'Release 2 fixed this by making the heatmap use the engine’s own bands and its own classification function. A radial gap has to be turned back into a girth ease before it can be compared with a band. A body section is not a circle, so the conversion uses the ring’s own girth and its local radius rather than 2π:',
    ),
    equation('Eₗₒᴄₐₗ(θ) = c(θ) × Gᵇₒᵈᵧ / rᵇₒᵈᵧ(θ)', '5.10'),
    p(
      'where c(θ) is the gap at angle θ and rᵇₒᵈᵧ(θ) the body radius at that angle. With this form, a garment that is a uniform scaling of the body reports exactly the engine’s ease at every angle, so the colours and the score agree by construction. A test checks that the dominant heatmap state at the chest, waist and hem matches the engine’s classification for every product in the catalogue, for both body types and all three fit intents. Another test confirms that the heatmap never changes the score. The heatmap shows where the room is, which a single ease figure cannot; it does not count the same measurement twice.',
    ),

    h3('5.1.8', 'Recommendation, Cross-Brand Translation and Garment Comparison'),
    p(
      'A recommendation runs the fit engine over every size of a garment, removes any vetoed or unsuitable sizes, and returns the best remaining size with a one-line headline, the full per-dimension trace and a reason for every rejected size. If no size is suitable, it says so instead of offering the least bad one.',
    ),
    p(
      'Cross-brand translation needs no special mechanism, which is the point of the design. Because every size of every brand is scored against the same body by the same engine, "which size of brand B matches my medium in brand A?" is answered simply by running the engine over brand B. There is no mapping table to maintain, and the answer stays correct as the catalogue grows.',
    ),
    p(
      'A user can also type in the flat measurements of a garment they own, choose how stretchy it is, and have it analysed exactly like a catalogue item. These values are marked as user-entered, so their data confidence is 40%. The route that handles typed garments has no database session at all, so a typed garment cannot be written into the catalogue even by a programming mistake. A test counts the catalogue before and after to confirm this. The two-garment comparison accepts any mix of catalogue and typed garments and lays their dimensions side by side.',
    ),

    h3('5.1.9', 'Ideal Garment Measurements'),
    p(
      'The fit engine normally runs forwards: given a garment and a body, how well do they fit? The ideal-garment module runs it backwards. Given the body and the fit intent, it reads the bands and reports the range of flat measurements a garment of each type would need, halving girths so the figures can be compared directly with a published size chart. Because the figures come from the same band function the engine uses, a garment built exactly from them scores 100, which a test checks at both edges of every band. A range is shown rather than a single number because anywhere inside the band scores full marks.',
    ),

    h3('5.1.10', 'Catalogue Generation'),
    p(
      'The demonstration catalogue is generated by a script rather than written by hand. It contains three fictional brands, Mehra & Co., Indigo Lane and Tashan Clothing, with product names that Indian shoppers will recognise, such as Slim Fit Formal Shirt, Regular Fit Round-Neck T-Shirt, Oversized T-Shirt, Fitted Cotton Shirt, Relaxed Fit Wide-Leg Trousers and Regular Fit Joggers. Each garment is built as "the body it was drafted for" plus "the ease of its cut", so a product called Slim Fit really does carry less ease than the Regular Fit beside it. The brands are deliberately cut about one size apart: Mehra & Co. is the reference, Indigo Lane is drafted about one size narrow and Tashan Clothing about one size full. This gives cross-brand translation something real to translate. The final catalogue has 72 products, 393 sizes and 2,832 measurements, all marked as demonstration data.',
    ),

    h2('5.2', 'Testing'),
    p(
      'Testing was treated as part of the design rather than an afterthought. Most behaviours described above have a test named after the claim it checks, for example test_tightness_is_penalised_harder_than_looseness or test_the_heatmap_agrees_with_the_engine, so the test list doubles as a specification. All test results in this section were re-run on the final code during the preparation of this report.',
    ),

    h3('5.2.1', 'Test Strategy and Results'),
    ...table(
      '5.6',
      'Test suites and results',
      ['Suite', 'Tool', 'What it covers', 'Tests', 'Result'],
      [
        ['Backend unit and integration', 'pytest', 'Domain logic (measurement, body model, fit engine, heatmap, targets, tie-break, body types) and all API routes against a seeded database', '509', 'All passed'],
        ['Frontend unit and component', 'Vitest + Testing Library', 'Silhouette extraction, mirror ensemble, profile store, geometry, onboarding flow, panels and forms', '194', 'All passed'],
        ['End-to-end', 'Playwright', 'Full journey for both body types in a real browser at 1440 px and 390 px, privacy promises, layout', '22', 'All passed'],
        ['Static analysis', 'ruff, mypy (strict), oxlint, tsc (strict)', 'Linting and type checking of both halves', '4 gates', 'Clean'],
        ['Colour contrast', 'Project script', 'Every colour token against WCAG 2.1 AA', 'All tokens', 'Pass'],
      ],
      [0.19, 0.17, 0.42, 0.11, 0.11],
      { size: 20 },
    ),
    p(
      'Figure 5.3 breaks the 509 backend tests down by area. The largest groups cover the body model and garment geometry, the fit engine and the measurement engine, which is where most of the reasoning lives.',
    ),
    ...figure('5.3', 'fig5-3.jpg', 'Backend tests by area', 420),

    h3('5.2.2', 'Representative Test Cases'),
    p(
      'Table 5.7 lists a selection of test cases with their inputs and expected results. Each corresponds to a real test in the repository.',
    ),
    ...table(
      '5.7',
      'Representative test cases',
      ['ID', 'Test', 'Input', 'Expected result', 'Status'],
      [
        ['TC01', 'Flat width is doubled', 'Garment chest 54 cm flat, body chest 100 cm', 'Ease = 108 − 100 = +8 cm', 'Pass'],
        ['TC02', 'Tightness penalised harder', 'Same distance below and above a band', 'Tight score lower than loose score', 'Pass'],
        ['TC03', 'Correct size, not largest', 'Reference body (100 cm chest) against the test shirt', 'L ranked first; oversized XL ranked below it', 'Pass'],
        ['TC04', 'Shoulder veto', 'Size L with a 54 cm shoulder on a 46 cm body', 'Veto applied, score capped at 45, not recommendable', 'Pass'],
        ['TC05', 'Stretch is relief, not inflation', 'Jersey shirt with enough room already', 'No stretch applied; not scored looser than a rigid shirt', 'Pass'],
        ['TC06', 'Heatmap agrees with engine', 'Every product × both body types × 3 intents', 'Dominant ring state equals engine classification', 'Pass'],
        ['TC07', 'Heatmap does not change score', 'Analysis with and without clearance', 'Identical scores', 'Pass'],
        ['TC08', 'Tie broken by centring', 'Two sizes both scoring 100', 'More centred size wins regardless of list order', 'Pass'],
        ['TC09', 'Two routes agree', 'Same body via fit route and surface route', 'Identical clearance figures', 'Pass'],
        ['TC10', 'Measurability invariant', 'Every named shape, both body types', 'Outline perimeter equals measured girth', 'Pass'],
        ['TC11', 'Neck is not estimated', 'Synthetic silhouette with realistic neck', 'No neck girth reported; collar skipped with reason', 'Pass'],
        ['TC12', 'Typed garment stays out of catalogue', 'Three typed-garment analyses', 'Catalogue row count unchanged', 'Pass'],
        ['TC13', 'Wrong body type refused', 'Women’s shirt against a male profile', 'HTTP 422 with explanation', 'Pass'],
        ['TC14', 'Ideal garment scores perfectly', 'Garment built from the target ranges', 'Score of 100 at both band edges', 'Pass'],
        ['TC15', 'Name never leaves browser', 'Full journey with a distinctive name (browser)', 'Name absent from every request', 'Pass'],
        ['TC16', 'No image uploaded', 'Full journey (browser)', 'No image or multipart request sent', 'Pass'],
        ['TC17', 'No accuracy claim', 'Text of the finished page (browser)', 'No accuracy figure anywhere', 'Pass'],
        ['TC18', 'Fits a 360 px phone', 'Workspace at 360 px width (browser)', 'No horizontal scrolling', 'Pass'],
      ],
      [0.07, 0.23, 0.3, 0.3, 0.1],
      { size: 19 },
    ),

    h3('5.2.3', 'What the Tests Do Not Show'),
    p(
      'It is important to be clear about what passing tests establish. The measurement geometry has been checked by round trip: a body of known size is drawn as a synthetic silhouette and recovered to within 0.5%. That proves the geometry is implemented correctly. It proves nothing about a real photograph of a real person in ordinary clothes and lighting, because no such photograph has yet been measured against a tape. The end-to-end tests check the user journey and the privacy promises, not measurement accuracy. Chapter 7 returns to this point.',
    ),
  ]
}

module.exports = { chapter4, chapter5 }
