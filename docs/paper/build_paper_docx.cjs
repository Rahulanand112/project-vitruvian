/**
 * Build the Word version of the IEEE paper.
 *
 *   node docs/paper/build_paper_docx.cjs
 *
 * The LaTeX source in `vitruvian_ieee.tex` is the authoritative version and
 * the one to submit; this exists so the paper can be read and marked up by
 * somebody without a TeX installation. The two are written from the same
 * text, so if one is edited the other needs the same edit - there is no
 * conversion step keeping them in sync, deliberately, because a conversion
 * from LaTeX that silently drops a table is worse than two files that are
 * obviously separate.
 *
 * Two-column from the abstract onwards, as IEEE conference format requires,
 * with the title block spanning both columns.
 *
 * To produce the PDF afterwards, on a machine with Word installed:
 *
 *   powershell -Command "$w = New-Object -ComObject Word.Application;  *     $w.Visible = $false;  *     $d = $w.Documents.Open('<abs path>.docx');  *     $d.ExportAsFixedFormat('<abs path>.pdf', 17);  *     $d.Close(); $w.Quit()"
 *
 * LibreOffice (`soffice --headless --convert-to pdf`) does the same job and is
 * the better option on a machine without Word. Neither is wired into an npm
 * script, because a conversion that depends on which office suite happens to
 * be installed is not something to hide behind `npm run`.
 */
const fs = require('node:fs')
const path = require('node:path')
const {
  AlignmentType,
  Document,
  HeadingLevel,
  LevelFormat,
  Packer,
  Paragraph,
  SectionType,
  ShadingType,
  Table,
  TableCell,
  TableRow,
  TextRun,
  WidthType,
  BorderStyle,
} = require('docx')

const OUT = path.join(__dirname, 'Project_Vitruvian_IEEE_Paper.docx')

// US Letter in DXA, which is what IEEE templates use.
const PAGE = { width: 12240, height: 15840 }
const MARGIN = { top: 1080, bottom: 1440, left: 1080, right: 1080 }

const FONT = 'Times New Roman'

// ---------------------------------------------------------------------------
// Small builders. Keeping these tiny makes the document body below readable
// as prose rather than as a wall of options.
// ---------------------------------------------------------------------------

const body = (text, options = {}) =>
  new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    spacing: { after: 100 },
    indent: options.noIndent ? undefined : { firstLine: 240 },
    children: [new TextRun({ text, font: FONT, size: 20 })],
  })

const heading = (text, level = 1) =>
  new Paragraph({
    spacing: { before: 220, after: 110 },
    alignment: level === 1 ? AlignmentType.CENTER : AlignmentType.LEFT,
    children: [
      new TextRun({
        text,
        font: FONT,
        size: 20,
        bold: level > 1,
        allCaps: level === 1,
        italics: level === 2,
      }),
    ],
  })

const bullet = (text) =>
  new Paragraph({
    numbering: { reference: 'paper-bullets', level: 0 },
    alignment: AlignmentType.JUSTIFIED,
    spacing: { after: 60 },
    children: [new TextRun({ text, font: FONT, size: 20 })],
  })

/** A lead-in phrase in bold, then the rest of the sentence. */
const leadIn = (lead, rest) =>
  new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    spacing: { after: 100 },
    indent: { firstLine: 240 },
    children: [
      new TextRun({ text: lead, font: FONT, size: 20, bold: true }),
      new TextRun({ text: rest, font: FONT, size: 20 }),
    ],
  })

const quote = (text) =>
  new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    spacing: { before: 100, after: 100 },
    indent: { left: 240, right: 240 },
    children: [new TextRun({ text, font: FONT, size: 19, italics: true })],
  })

const reference = (n, text) =>
  new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    spacing: { after: 60 },
    indent: { left: 280, hanging: 280 },
    children: [new TextRun({ text: `[${n}] ${text}`, font: FONT, size: 18 })],
  })

/** A two or three column table with a caption above it, IEEE style. */
function captionedTable(caption, header, rows) {
  const columns = header.length
  const total = 4600
  const widths = Array.from({ length: columns }, (_, i) =>
    i === 0 ? Math.round(total * 0.46) : Math.round((total * 0.54) / (columns - 1)),
  )

  const cell = (text, opts = {}) =>
    new TableCell({
      width: { size: widths[opts.index ?? 0], type: WidthType.DXA },
      shading: opts.head
        ? { type: ShadingType.CLEAR, fill: 'EFEFEF' }
        : undefined,
      margins: { top: 40, bottom: 40, left: 80, right: 80 },
      children: [
        new Paragraph({
          alignment: (opts.index ?? 0) === 0 ? AlignmentType.LEFT : AlignmentType.CENTER,
          children: [
            new TextRun({ text, font: FONT, size: 18, bold: Boolean(opts.head) }),
          ],
        }),
      ],
    })

  return [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 180, after: 80 },
      children: [
        new TextRun({ text: caption, font: FONT, size: 18, allCaps: true }),
      ],
    }),
    new Table({
      width: { size: total, type: WidthType.DXA },
      columnWidths: widths,
      rows: [
        new TableRow({
          children: header.map((text, index) => cell(text, { head: true, index })),
        }),
        ...rows.map(
          (row) =>
            new TableRow({
              children: row.map((text, index) => cell(text, { index })),
            }),
        ),
      ],
    }),
    new Paragraph({ spacing: { after: 160 }, children: [] }),
  ]
}

// ---------------------------------------------------------------------------
// The title block, which spans both columns.
// ---------------------------------------------------------------------------

const AUTHORS = [
  ['Bheemavarapu Rahul Anand', 'bheemavarapu.rahul2023@vitstudent.ac.in'],
  ['Vishnu Vardhan Boddu', 'Vishnuvardhan.boddu2023@vitstudent.ac.in'],
  ['Veekshith Gali', 'veekshith.gali2023@vitstudent.ac.in'],
]

const NO_BORDER = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' }
const NO_BORDERS = {
  top: NO_BORDER,
  bottom: NO_BORDER,
  left: NO_BORDER,
  right: NO_BORDER,
  insideHorizontal: NO_BORDER,
  insideVertical: NO_BORDER,
}

/**
 * One author's block: name, school, institution, city, email.
 *
 * Laid out as a borderless table rather than a three-column section, because
 * the body below already switches to two columns and one continuous section
 * cannot hold two different column counts. A table gives the three
 * side-by-side blocks IEEE format expects without disturbing that.
 */
function authorCell(name, email, width) {
  const line = (text, opts = {}) =>
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 20 },
      children: [
        new TextRun({
          text,
          font: FONT,
          size: opts.size ?? 20,
          italics: Boolean(opts.italics),
          color: opts.link ? '0563C1' : undefined,
          underline: opts.link ? {} : undefined,
        }),
      ],
    })

  return new TableCell({
    width: { size: width, type: WidthType.DXA },
    borders: NO_BORDERS,
    margins: { top: 0, bottom: 0, left: 60, right: 60 },
    children: [
      line(name, { size: 22, italics: true }),
      line('School of Computer Science and Engineering'),
      line('Vellore Institute of Technology'),
      line('Vellore, India'),
      line(email, { link: true }),
    ],
  })
}

const AUTHOR_WIDTH = Math.floor(
  (PAGE.width - MARGIN.left - MARGIN.right) / AUTHORS.length,
)

const titleBlock = [
  new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { after: 200 },
    children: [
      new TextRun({
        text:
          'Measuring the Gap, Not the Label: A Unified Cross-Section Model ' +
          'for Garment–Body Fit Prediction from Consumer Photographs',
        font: FONT,
        size: 48,
      }),
    ],
  }),
  new Table({
    width: { size: AUTHOR_WIDTH * AUTHORS.length, type: WidthType.DXA },
    columnWidths: AUTHORS.map(() => AUTHOR_WIDTH),
    borders: NO_BORDERS,
    rows: [
      new TableRow({
        children: AUTHORS.map(([name, email]) =>
          authorCell(name, email, AUTHOR_WIDTH),
        ),
      }),
    ],
  }),
  new Paragraph({ spacing: { after: 240 }, children: [] }),
]

// ---------------------------------------------------------------------------
// The paper.
// ---------------------------------------------------------------------------

const content = [
  new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    spacing: { after: 120 },
    children: [
      new TextRun({ text: 'Abstract—', font: FONT, size: 20, bold: true, italics: true }),
      new TextRun({
        text:
          'Online apparel is returned far more often than any other category, and size and fit ' +
          'are consistently the leading cause. Most automated remedies predict a size label from ' +
          'purchase histories or from a small set of body measurements, which means they can ' +
          'reproduce a retailer’s sizing conventions but cannot explain why a particular garment ' +
          'will or will not fit a particular person. We describe Project Vitruvian, a system that ' +
          'answers the second question by comparing geometry. The body and the garment are both ' +
          'represented as a stack of anatomical cross-sections, and fit is the signed difference ' +
          'between corresponding girths, scored against ease targets that depend on how the garment ' +
          'is constructed, which body it is cut for, and how close to the body the wearer wants it. ' +
          'The same cross-sections drive the measurement estimate, the three-dimensional rendering ' +
          'and the fit score, so the visualisation cannot contradict the numbers printed beside it. ' +
          'Body measurements are estimated in the browser from two photographs using an on-device ' +
          'pose model and a silhouette segmenter; no image crosses the network boundary, which is ' +
          'enforced by a request schema with no field capable of carrying one. We place particular ' +
          'emphasis on what the system declines to do: measurements it cannot take reliably are ' +
          'skipped with a stated reason rather than estimated, captures below a quality floor are ' +
          'refused rather than scored, every figure carries the provenance of the data behind it, ' +
          'and no accuracy figure is reported anywhere because none has yet been earned. We report ' +
          'the system’s design, its implementation, its measured latency, and an explicit account ' +
          'of what remains unvalidated.',
        font: FONT,
        size: 20,
      }),
    ],
  }),
  new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    spacing: { after: 200 },
    children: [
      new TextRun({ text: 'Keywords—', font: FONT, size: 20, bold: true, italics: true }),
      new TextRun({
        text:
          'anthropometry, apparel fit, pose estimation, on-device inference, e-commerce, ' +
          'measurement uncertainty, human-centred computing',
        font: FONT,
        size: 20,
        italics: true,
      }),
    ],
  }),

  heading('I.  Introduction'),
  body(
    'A size chart is a lookup table. It maps a chest measurement to a letter, and in doing so it ' +
      'throws away everything else about the body. Two people with identical chest girths can have ' +
      'shoulders four centimetres apart, and the narrower-shouldered of the two will swim in the ' +
      'shirt the chart recommends to both. The chart has no way to know this, because it was never ' +
      'given the information.',
    { noIndent: true },
  ),
  body(
    'The consequences are expensive. Industry surveys place the online apparel return rate in the ' +
      'region of one quarter of all orders, with size and fit cited as the leading cause by a ' +
      'majority of retailers [1]. Estimates vary considerably with methodology—some ' +
      'transaction-level studies report figures nearer twenty per cent, while consumer surveys ' +
      'asking why an item was returned attribute a far larger share to fit—but the direction is ' +
      'not in dispute, and neither is the fact that fit dominates.',
  ),
  body(
    'A natural response is to estimate more of the body. A considerable literature now exists on ' +
      'recovering anthropometric measurements from images, and the reported errors are small: a ' +
      'convolutional model trained on synthetic renders recovers eight measurements to within ' +
      'roughly 21 mm on average [2], and silhouette-regression approaches report mean absolute ' +
      'errors below 5 mm on synthetic data [3], [4]. More recent work applies vision transformers ' +
      'to the same problem with gender-specific training [5].',
  ),
  body(
    'These numbers deserve a caveat that is easy to lose. They are almost all obtained on ' +
      'synthetic imagery, where the ground truth is exact by construction, the lighting is ' +
      'controlled, and the subject wears nothing that obscures the silhouette. The problem of ' +
      'recovering a three-dimensional body from a single photograph is underconstrained [2], and ' +
      'the gap between a synthetic benchmark and a bathroom mirror is not a detail.',
  ),
  body(
    'More importantly, a measurement is not an answer. Knowing someone’s chest is 102 cm does not ' +
      'say whether a particular shirt will fit them, because that depends on how much room the ' +
      'shirt was cut with, whether the fabric gives, whether the shoulder seam lands where it ' +
      'should, and what the wearer considers comfortable. Systems that stop at the measurement ' +
      'have solved the easier half of the problem.',
  ),

  heading('A.  Contributions', 2),
  body('This paper describes a system built around four commitments.', { noIndent: true }),
  leadIn(
    'One geometry. ',
    'The body model, the three-dimensional view and the fit calculation are three readings of a ' +
      'single object rather than three subsystems that must be kept in agreement. The ellipse ' +
      'fitted to a chest to estimate its circumference is the ring rendered on screen, and is the ' +
      'ring the garment’s chest measurement is compared against. A consequence worth stating ' +
      'plainly: the picture cannot disagree with the numbers, because they are not two things.',
  ),
  leadIn(
    'Ease as the unit of fit. ',
    'Fit is scored as the difference between a garment dimension and the body dimension it ' +
      'corresponds to, against a target band that depends on the garment’s construction class, ' +
      'the body type it is cut for, and the wearer’s stated preference. A woven shirt and a knit ' +
      't-shirt fitting the same body differ by roughly ten centimetres at the chest; treating them ' +
      'with one set of targets is, we argue, the single most common way an ease-based recommender ' +
      'goes wrong.',
  ),
  leadIn(
    'Privacy by construction rather than by policy. ',
    'Pose estimation and silhouette extraction run in the browser. The server’s request schema ' +
      'contains no field capable of carrying an image, so a photograph cannot reach it even ' +
      'through programmer error. No body data is persisted anywhere.',
  ),
  leadIn(
    'Reporting what is not known. ',
    'The system refuses captures below a quality floor, skips measurements it cannot take reliably ' +
      'and says why, weights its confidence by the provenance of the data rather than by its ' +
      'presence, and reports no accuracy figure—because none has been measured. We consider this ' +
      'last point a contribution and not an omission, and Section VI argues the case.',
  ),

  heading('II.  Related Work'),
  heading('A.  Pose and shape estimation', 2),
  body(
    'On-device pose estimation has become practical. BlazePose [7] produces 33 body keypoints at ' +
      'over 30 frames per second on a mid-range phone, pairing a detector with a tracker and ' +
      'combining heatmap supervision with direct coordinate regression. We use its successor ' +
      'through the MediaPipe Tasks framework, in single-image mode, for landmark localisation only.',
    { noIndent: true },
  ),
  body(
    'Parametric body models such as SMPL [8] represent the body as a learned low-dimensional shape ' +
      'space, and a substantial body of work fits them to images. We considered and deliberately ' +
      'did not use this approach. A learned body model would produce a more convincing avatar ' +
      'whose measurements we could not explain: the mapping from shape coefficients to a chest ' +
      'circumference is implicit, so a user asking why the system thinks their chest is a given ' +
      'size could only be told that the network said so. Our avatar is constructed from the ' +
      'measurements rather than fitted to the image, which makes every dimension on screen ' +
      'traceable to an observation and a stated assumption. For a system whose central claim is ' +
      'explicability, that trade is worth making.',
  ),
  heading('B.  Measurement extraction', 2),
  body(
    'Direct regression of anthropometric measurements from silhouettes or point clouds is well ' +
      'explored [2]–[5], with a parallel line of work estimating body part volumes [6]. Our ' +
      'approach is deliberately simpler and more classical: we fit a superelliptical cross-section ' +
      'at each anatomical level, taking its width from the frontal silhouette and its depth from ' +
      'the profile silhouette, and compute the girth as the perimeter of that outline. The ' +
      'advantage is not accuracy, and we do not claim it is. It is that every step is a stated ' +
      'geometric operation on an observed quantity, so an error can be localised to a particular ' +
      'assumption.',
    { noIndent: true },
  ),
  heading('C.  Fit and size recommendation', 2),
  body(
    'Commercial size recommendation is largely behavioural: it infers a size from what similar ' +
      'customers kept. This works at scale and fails exactly where it matters, on the atypical ' +
      'body that the aggregate does not describe. Recent academic work has moved towards ' +
      'interpretable, measurement-driven fit evaluation, weighting body segments and drawing on ' +
      'garment ease theory, though evaluation has so far used 3D body scans rather than consumer ' +
      'photographs [9]. Surveys of virtual try-on note that systems which show how a specific size ' +
      'of a specific garment will fit remain scarce [10], and image-based try-on work that does ' +
      'account for size generally adjusts a segmentation map rather than reasoning about ease [11].',
    { noIndent: true },
  ),
  body(
    'Our anatomical definitions follow ISO 8559-1 [12], which specifies where each body measurement ' +
      'is taken and why—a standard we found more useful as a discipline than as a source of ' +
      'numbers, since it defines the measurement but not the allowance a garment needs over it.',
  ),

  heading('III.  The Cross-Section Model'),
  heading('A.  Representation', 2),
  body(
    'A body is represented as an ordered stack of horizontal cross-sections, each placed at a ' +
      'fraction of the distance between the shoulder line and the hip line, and each described by ' +
      'a closed outline. Early versions used ellipses. Real trunk sections are not elliptical—they ' +
      'are flatter at the back than the front, and flatter still at the waist—so the current model ' +
      'uses an asymmetric superellipse with a per-level exponent and a front-to-back ratio.',
    { noIndent: true },
  ),
  body(
    'The representation obeys one invariant, which we state as a rule because every part of the ' +
      'system depends on it:',
  ),
  quote(
    'The measurability invariant. Every outline is scaled until its perimeter equals the measured ' +
      'girth. Shape parameters determine appearance; they never determine magnitude.',
  ),
  body(
    'This means a user who enters a chest measurement of 104 cm sees a body whose chest perimeter ' +
      'is 104 cm, whatever the system assumes about its shape. The assumptions move the ' +
      'silhouette; they cannot move the number. Without this rule, a change to a cosmetic constant ' +
      'would silently change a measurement, and the system’s explanations would stop being true.',
  ),
  heading('B.  Anatomical levels', 2),
  body(
    'Levels are expressed as fractions of the shoulder-to-hip span rather than as absolute ' +
      'heights, so they transfer between people of different proportions. Two sets exist, selected ' +
      'by body type, and they differ in ways that follow garment-drafting convention: on a female ' +
      'body the fullest trunk level sits higher and is carried forward at the bust rather than ' +
      'spread across the upper chest; the natural waist is higher and more defined; and the hip, ' +
      'not the chest, is the widest trunk level.',
    { noIndent: true },
  ),
  body(
    'We are explicit that these are modelling assumptions rather than survey values. They sit in a ' +
      'single module beside their rationales so that a validation study would have one place to ' +
      'correct, and so that nobody reading the code mistakes a convention for a measurement.',
  ),
  heading('C.  What is deliberately not measured', 2),
  body(
    'The system does not estimate neck girth from a photograph, and the reason illustrates the ' +
      'general principle. A horizontal scan at neck height sits on the steepest gradient in the ' +
      'entire silhouette: we measure the width changing by roughly 4.9 cm per one per cent of ' +
      'standing height there, against 1.3 cm at the chest and under 0.3 cm at the waist and hip. ' +
      'Worse, the gradient is one-sided—above the neck level the silhouette is essentially flat, ' +
      'and below it the trapezius climbs towards the shoulders—so an error in placing the level ' +
      'can only ever add width.',
    { noIndent: true },
  ),
  body(
    'A one-sided error is a bias, not noise. Averaging more photographs does not remove it, and ' +
      'neither does measuring the edge more precisely. Collar fit is therefore not assessed unless ' +
      'the user supplies a tape measurement. We re-examined this conclusion after improving the ' +
      'silhouette precision and found it unchanged, which is recorded as a test rather than as a ' +
      'comment.',
  ),

  heading('IV.  Measurement from Photographs'),
  heading('A.  Pipeline', 2),
  body(
    'The user supplies their standing height and one or two photographs. In the browser, a pose ' +
      'model locates 33 landmarks and a segmentation model produces a person-probability mask. ' +
      'Height calibrates the pixel scale. Anatomical levels are located from the shoulder and hip ' +
      'landmarks; widths are read from the frontal silhouette and depths, where a profile ' +
      'photograph was supplied, from the side. Girths follow from the cross-section perimeter. ' +
      'Only derived scalars are transmitted.',
    { noIndent: true },
  ),
  heading('B.  Sub-pixel silhouette edges', 2),
  body(
    'The segmenter returns a confidence mask, which the framework upsamples to the input ' +
      'resolution; we verified that a 3024 × 4032 photograph yields a mask of the same size. Each ' +
      'body edge therefore arrives as a ramp rather than a step. Thresholding at 0.5 and counting ' +
      'pixels discards that ramp and biases the edge inward to the last pixel above the threshold. ' +
      'We instead locate the crossing by linear interpolation between the adjacent samples. On a ' +
      'hard binary mask this returns exactly the pixel count it replaces, so the change is a strict ' +
      'refinement rather than a redefinition—a property we assert in a test, since it is the kind ' +
      'of thing that is easy to believe and easy to get wrong.',
    { noIndent: true },
  ),
  heading('C.  Band medians', 2),
  body(
    'Each of the 201 profile samples is the median of every mask row in its slice, not the width ' +
      'of a single row. The engine reads one height off this profile and converts it to a girth, so ' +
      'a single corrupted row—a shadow, a background object brushing the arm—would otherwise ' +
      'propagate directly into a measurement. A median is unmoved by a minority of bad rows; a mean ' +
      'is not.',
    { noIndent: true },
  ),
  heading('D.  Asking the model twice', 2),
  body(
    'A pose model reports a visibility score for each landmark. That score expresses how clearly ' +
      'the model believes it can see the point. It does not express whether the point is in the ' +
      'right place, and only the second question matters for a measurement.',
    { noIndent: true },
  ),
  body(
    'Each photograph is therefore processed twice: once as given, and once horizontally mirrored ' +
      'with the result reflected back and the left/right landmark indices exchanged. Pose models ' +
      'are not symmetric, having been trained on photographs of people taken in habitual ways, so ' +
      'the two passes disagree slightly. We take the midpoint as the estimate and retain the ' +
      'distance between the passes as a stability figure, which attenuates the confidence of every ' +
      'measurement derived from an unstable landmark.',
  ),
  body(
    'This is test-time augmentation, and we claim nothing more for it. It reduces variance; it ' +
      'cannot remove bias. If both passes are wrong in the same direction they will agree ' +
      'confidently and the stability figure will report the capture as sound. For that reason the ' +
      'figure is surfaced rather than folded silently into a score.',
  ),
  heading('E.  Separating the legs', 2),
  body(
    'Trouser fit depends on the thigh, and until recently our pipeline could not measure one. The ' +
      'width profile follows the run of silhouette containing the body’s midline, which is correct ' +
      'for a torso. Below the crotch, the midline is the gap between the legs, so the fallback took ' +
      'the widest run in the row and treated it as the body—measuring one leg and labelling it the ' +
      'whole person.',
    { noIndent: true },
  ),
  body(
    'The extractor now returns every run in a row. Where two runs of comparable width are present ' +
      'they are a pair of legs and one leg’s width is recorded; where the legs touch there is a ' +
      'single wide run and no principled way to halve it, so the profile carries a gap and the ' +
      'engine returns nothing for that level. A zero is not a leg of zero width, and conflating the ' +
      'two would report an ankle girth of zero for a subject standing with their feet together.',
  ),
  body(
    'Leg girths are reported at markedly lower confidence than trunk girths for a structural reason ' +
      'rather than a cautious one: a profile photograph cannot supply a leg’s depth, because in ' +
      'profile the two legs overlap completely. There is no second view to fall back on, so the ' +
      'depth-to-width ratio is an assumption with no measured alternative.',
  ),
  heading('F.  Quality gating', 2),
  body(
    'Capture quality is computed from observable quantities: landmark visibility over the ' +
      'load-bearing points, the tilt of the shoulder and hip lines, the fraction of the frame the ' +
      'subject occupies, the agreement between the two views on the subject’s height, and whether ' +
      'a depth measurement was available at all. These are combined by a weighted geometric mean, ' +
      'so that a single failed component drives the result towards zero—a measurement is only as ' +
      'trustworthy as its weakest load-bearing input.',
    { noIndent: true },
  ),
  body(
    'Crucially, the floors are applied per component rather than to the aggregate. Five sound ' +
      'components outvote one that has failed, and that is precisely the capture which must not ' +
      'produce a number. A capture whose landmarks the model could barely locate is refused with ' +
      'the specific fault named; between the floor and a higher threshold the result is returned ' +
      'marked provisional, and the interface says so.',
  ),

  heading('V.  The Fit Engine'),
  heading('A.  Ease bands', 2),
  body(
    'For each garment dimension the engine computes e = g − b, where g is the garment dimension ' +
      'converted to a comparable quantity (flat widths are half-circumferences and are doubled) and ' +
      'b is the corresponding body measurement. Positive e is room.',
    { noIndent: true },
  ),
  body(
    'Each dimension is scored against a target band selected by the tuple (body type, garment ' +
      'class, dimension, fit intent). The scoring curve is a plateau: full marks anywhere inside ' +
      'the band, then a linear penalty outside it, with the tight penalty exceeding the loose ' +
      'penalty for every dimension because the two failures are not symmetric. A garment that is ' +
      'slightly loose is wearable; one that is slightly tight is not.',
  ),
  ...captionedTable(
    'Table I.  Chest or Waistband Ease, Regular Fit (cm)',
    ['Garment class', "Men's", "Women's"],
    [
      ['Woven shirt (chest/bust)', '14–22', '10–18'],
      ['Knit top (chest/bust)', '4–12', '2–10'],
      ['Woven bottoms (waistband)', '1–3', '1–3'],
      ['Knit bottoms (waistband)', '−4–2', '−4–2'],
    ],
  ),
  body(
    'The knit waistband band begins below zero, which no woven band would: an elasticated ' +
      'waistband is cut under the body measurement and stretched onto it. Recording that as ' +
      'negative ease rather than as a special case keeps one scoring rule for every garment.',
    { noIndent: true },
  ),
  heading('B.  Upper and lower body', 2),
  body(
    'A trouser is not a shirt rotated. A shirt hangs from the shoulders and need only clear the ' +
      'body; a trouser is supported by the waist and seat. The consequences run through the whole ' +
      'table. Ease is an order of magnitude smaller. The waistband becomes the critical ' +
      'dimension—the only one where both failures are immediate, since too tight will not fasten ' +
      'and too loose will not stay up—and it can veto a size outright, as the shoulder does on a ' +
      'shirt.',
    { noIndent: true },
  ),
  body(
    'Fit intent is also treated differently below the waist. Leg girths shift half as far as trunk ' +
      'girths, because a thigh band spans 4–12 cm where a shirt chest spans 14–22; shifting by the ' +
      'trunk figure would push a slim fit through the bottom of the band. The waistband does not ' +
      'shift at all. A relaxed trouser is relaxed through the seat and leg; it is not falling down.',
  ),
  heading('C.  Material as relief, not inflation', 2),
  body(
    'Fabric stretch is modelled as a bounded allowance a = min(c, max(0, e_min − e)), where c is ' +
      'the fabric’s usable stretch capability. The allowance is zero when the garment already has ' +
      'enough room, and is capped at the amount needed to reach the bottom of the band. Stretch can ' +
      'therefore lift a tight garment into an acceptable fit but can never make a garment baggier ' +
      'than its measurements.',
    { noIndent: true },
  ),
  body(
    'An earlier version applied the capability unconditionally and was wrong: it inflated every ' +
      'girth on a stretch fabric, which made well-fitting knits read as oversized. We record the ' +
      'correction here because the error is natural and its symptom is not obviously a bug.',
  ),
  body(
    'No physical constants appear anywhere in the material model. Every parameter is a normalised ' +
      'value in a stated range with a stated meaning, chosen per fabric class. We regard a ' +
      'fabricated Young’s modulus as worse than an honest parameterisation, since it invites a ' +
      'reader to believe a measurement was made.',
  ),
  heading('D.  Aggregation and the tie-break', 2),
  body(
    'Dimension scores are combined as a weighted mean, with a critical dimension able to cap the ' +
      'aggregate. Without this cap, a garment far too wide across the shoulders scores well on ' +
      'chest, waist and hem, and the arithmetic drifts towards always recommending the largest ' +
      'size.',
    { noIndent: true },
  ),
  body(
    'Because the scoring curve is a plateau, neighbouring sizes frequently score exactly 100, and ' +
      'the score then has no opinion between them. Earlier versions resolved such ties by list ' +
      'order, which is an arbitrary choice made harder to notice by being invisible. We now prefer ' +
      'the size sitting nearest the centre of its bands, measured as a weighted mean distance from ' +
      'each band’s midpoint normalised by its half-width.',
  ),
  body(
    'The justification is specific to this system rather than a general preference for middles. ' +
      'Every body measurement here is an estimate carrying a stated confidence, so the meaningful ' +
      'question between two sizes that both fit is which one still fits if the measurement is ' +
      'somewhat wrong—and that is the centred one, which has room to drift either way before ' +
      'leaving the band.',
  ),

  heading('VI.  Reporting What Is Not Known'),
  heading('A.  Provenance-weighted confidence', 2),
  body(
    'Every garment measurement carries its origin, and each origin carries a weight: physically ' +
      'measured with a tape, 1.0; transcribed from a published size chart, 0.8; entered by a user, ' +
      '0.4; constructed for demonstration, 0.0.',
    { noIndent: true },
  ),
  body(
    'The final weight is the point. Our demonstration catalogue is entirely invented—three ' +
      'fictional brands, 72 products—so the system reports zero per cent garment-data confidence ' +
      'on its own data. This is not a defect awaiting attention. It is what the weights produce ' +
      'when the data is synthetic, and it rises the moment somebody measures a real garment. We use ' +
      'fictional brands deliberately: attaching invented measurements to a real company’s name ' +
      'would misrepresent that company’s sizing.',
  ),
  heading('B.  Refusal as a feature', 2),
  body('Three mechanisms let the system decline rather than guess.', { noIndent: true }),
  bullet(
    'Measurements it cannot take reliably are not taken. Neck girth is the standing example; leg ' +
      'measurements are omitted when the legs could not be separated.',
  ),
  bullet(
    'Captures below the quality floor are refused with the specific fault named and the corrective ' +
      'action stated, rather than scored at low confidence.',
  ),
  bullet(
    'Dimensions that cannot be compared are reported as skipped, with a reason. “We did not compare ' +
      'this” and “this fits” are different statements, and collapsing them turns the first into ' +
      'the second.',
  ),
  heading('C.  No accuracy figure', 2),
  body(
    'The system claims no accuracy anywhere, in its interface or its documentation, and an ' +
      'automated test asserts that the word does not appear attached to a number in the running ' +
      'application or the principal documents.',
    { noIndent: true },
  ),
  body(
    'The reason is simple: no measurement the system has produced has been checked against a tape ' +
      'on a real person. The geometry has been validated by round trip against synthetic ' +
      'silhouettes, recovering a body of known dimensions to within 0.5 per cent, which establishes ' +
      'that the implementation is correct. It establishes nothing about a photograph of a human ' +
      'being.',
  ),
  body(
    'We consider the absence of a number more useful than an unearned one. A reported accuracy ' +
      'invites a reader to calibrate their trust, and a figure obtained on synthetic data ' +
      'calibrates it wrongly.',
  ),

  heading('VII.  Implementation'),
  body(
    'The backend is Python 3.11 with FastAPI and Pydantic, with the domain logic written as pure ' +
      'functions over plain data and no framework imports, so the entire fit engine is testable ' +
      'from a dictionary of numbers. The frontend is React with TypeScript in strict mode, ' +
      'rendering through React Three Fiber. Pose and segmentation run as WebAssembly in the browser.',
    { noIndent: true },
  ),
  body(
    'Table II reports median and 95th-percentile latency over 30 in-process requests after a ' +
      'discarded warm-up, measured by a committed script that asserts an HTTP 200 before timing ' +
      'anything—a precaution adopted after an earlier ad-hoc measurement was found to be timing ' +
      'rejected requests.',
  ),
  ...captionedTable(
    'Table II.  Endpoint Latency (ms), 30 Runs After Warm-Up',
    ['Endpoint', 'Median', 'p95'],
    [
      ['Fit analysis, 5 sizes', '27.1', '32.8'],
      ['Body surface with garment and heatmap', '53.2', '62.6'],
      ['Body surface only', '19.6', '23.0'],
      ['Cross-brand, whole catalogue', '231.0', '352.3'],
      ['Cross-section stack', '11.2', '13.7'],
    ],
  ),
  body(
    'These are latencies on one development machine and say nothing about accuracy. The ' +
      'cross-brand figure scales with catalogue size and roughly doubled when the catalogue grew ' +
      'from 39 to 72 products, which is the expected behaviour for an exhaustive comparison and the ' +
      'first thing we would index if the catalogue grew further.',
    { noIndent: true },
  ),
  body(
    'The initial download is 217 kB gzipped. The three-dimensional renderer, the pose models and ' +
      'the barcode decoder are loaded on demand, since none is needed to answer a question and ' +
      'loading them eagerly meant the onboarding questionnaire pulling down a WebGL renderer it ' +
      'never used.',
  ),
  body(
    'The implementation is covered by 509 backend tests, 194 frontend tests and 13 end-to-end ' +
      'browser tests exercising both body types at desktop and phone widths. Static analysis runs ' +
      'in strict mode on both halves, and colour contrast is checked against WCAG AA by a script ' +
      'that reads the design tokens from the stylesheet, so the check cannot drift from what is ' +
      'rendered.',
  ),

  heading('VIII.  Limitations'),
  body('We state these plainly because the paper’s argument depends on it.', { noIndent: true }),
  bullet(
    'Nothing has been validated against a real body. This is the single largest gap and no amount ' +
      'of further implementation closes it.',
  ),
  bullet(
    'The capture pipeline has never processed a real photograph. It is exercised against synthetic ' +
      'silhouettes only. The recently added leg extraction and mirror ensemble are in that same ' +
      'untested path.',
  ),
  bullet(
    'The catalogue is synthetic, with provenance weight zero, so the system reports zero ' +
      'garment-data confidence on its own data.',
  ),
  bullet(
    'The modelling constants are convention, not data. Level positions, depth-to-width ratios, the ' +
      'shoulder correction and every ease band are stated assumptions drawn from garment-drafting ' +
      'practice. The women’s constants are the least examined of these.',
  ),
  bullet(
    'No trouser shell is rendered. A trouser receives a complete verdict and per-dimension ' +
      'breakdown, but the legs are drawn as plain cylinders, so the fit heatmap covers the trunk ' +
      'only.',
  ),
  bullet(
    'Nothing is persisted. Neither the name, nor the measurements, nor the photographs. Reloading ' +
      'the page starts again. This is a deliberate consequence of keeping body data off disk and a ' +
      'genuine usability cost.',
  ),

  heading('IX.  Future Work'),
  body(
    'The immediate priority is a validation study: a sample of subjects measured by tape by a ' +
      'consistent operator, captures under varied lighting, backgrounds and clothing, and error ' +
      'reported per measurement site with bias and spread separated rather than combined into a ' +
      'single number. We would also check whether the confidence figures are calibrated—whether ' +
      'captures the system marks as poor do in fact have larger errors—since a confidence that ' +
      'does not track error is worse than none.',
    { noIndent: true },
  ),
  body(
    'Beyond that: transcribing real published size charts, which the provenance system already ' +
      'supports; comparing the available pose model variants, for which a harness exists but which ' +
      'requires subjects of known dimensions; and rendering a garment shell over the legs.',
  ),

  heading('X.  Conclusion'),
  body(
    'We have described a garment fit system built on a single geometric representation shared by ' +
      'its measurement, visualisation and scoring stages, with ease targets that depend on how a ' +
      'garment is made rather than on what it is called, and with a consistent policy of declining ' +
      'to answer where it cannot answer well.',
    { noIndent: true },
  ),
  body(
    'The engineering claim we would defend is modest and specific: a fit system whose picture and ' +
      'numbers are derived from one object cannot show a user a contradiction, and a system that ' +
      'weights its confidence by provenance will report zero on invented data without anyone having ' +
      'to remember to say so.',
  ),
  body(
    'The claim we explicitly do not make is that it measures people accurately. We do not know ' +
      'whether it does. We have tried to build something that will say so clearly if it turns out ' +
      'not to.',
  ),

  heading('Acknowledgment'),
  body(
    'The authors thank the project supervisor for guidance throughout, and acknowledge the ' +
      'maintainers of the open-source pose estimation and segmentation models on which the capture ' +
      'pipeline depends.',
    { noIndent: true },
  ),

  heading('References'),
  reference(
    1,
    'Coresight Research, “The true cost of apparel returns: Alarming return rates require ' +
      'loss-minimization solutions,” industry report, 2023.',
  ),
  reference(
    2,
    'Y. Gonzalez Tejeda and H. A. Mayer, “A neural anthropometer learning from body dimensions ' +
      'computed on human 3D meshes,” arXiv preprint arXiv:2110.04064, 2021.',
  ),
  reference(
    3,
    'D. Skorvankova, A. Riecicky, and M. Madaras, “Automatic estimation of anthropometric human ' +
      'body measurements,” in Proc. 17th Int. Joint Conf. Computer Vision, Imaging and Computer ' +
      'Graphics Theory and Applications (VISIGRAPP), 2022.',
  ),
  reference(
    4,
    'A. Riecicky, D. Skorvankova, and M. Madaras, “Inception network for anthropometric body ' +
      'measurements estimation from structured point clouds,” in Proc. Spring Conf. Computer ' +
      'Graphics, 2022, doi:10.1145/3563137.3563164.',
  ),
  reference(
    5,
    '“AnthroFormer3D: Automating 3D body measurement extraction via vision transformers using a ' +
      'novel dataset,” in Lecture Notes in Computer Science, Springer, 2025, ' +
      'doi:10.1007/978-3-032-04968-1_30.',
  ),
  reference(
    6,
    'Y. Gonzalez Tejeda and H. A. Mayer, “VolNet: Estimating human body part volumes from a ' +
      'single RGB image,” arXiv preprint arXiv:2107.02259, 2021.',
  ),
  reference(
    7,
    'V. Bazarevsky, I. Grishchenko, K. Raveendran, T. Zhu, F. Zhang, and M. Grundmann, ' +
      '“BlazePose: On-device real-time body pose tracking,” arXiv preprint arXiv:2006.10204, 2020.',
  ),
  reference(
    8,
    'M. Loper, N. Mahmood, J. Romero, G. Pons-Moll, and M. J. Black, “SMPL: A skinned ' +
      'multi-person linear model,” ACM Trans. Graphics, vol. 34, no. 6, pp. 1–16, 2015.',
  ),
  reference(
    9,
    '“An interpretable multi-dimensional fit evaluation framework for online apparel size ' +
      'recommendation,” Textiles, vol. 6, no. 3, 2025, doi:10.3390/textiles6030075.',
  ),
  reference(
    10,
    '“A survey on virtual try-ons and human body dimension measurement,” EAI Endorsed ' +
      'Transactions, 2022, doi:10.4108/eai.16-4-2022.2318169.',
  ),
  reference(
    11,
    '“Image-based virtual try-on system with clothing-size adjustment,” arXiv preprint ' +
      'arXiv:2302.14197, 2023.',
  ),
  reference(
    12,
    'Size Designation of Clothes—Part 1: Anthropometric Definitions for Body Measurement, ISO ' +
      'Standard 8559-1:2017, International Organization for Standardization, Geneva, Switzerland, ' +
      '2017.',
  ),
]

const doc = new Document({
  numbering: {
    config: [
      {
        reference: 'paper-bullets',
        levels: [
          {
            level: 0,
            format: LevelFormat.BULLET,
            text: '•',
            alignment: AlignmentType.LEFT,
            style: { paragraph: { indent: { left: 280, hanging: 180 } } },
          },
        ],
      },
    ],
  },
  sections: [
    {
      // The title block spans the full width, as IEEE format requires.
      properties: { page: { size: PAGE, margin: MARGIN } },
      children: titleBlock,
    },
    {
      // Everything from the abstract on is two-column.
      properties: {
        type: SectionType.CONTINUOUS,
        page: { size: PAGE, margin: MARGIN },
        column: { count: 2, space: 420, equalWidth: true },
      },
      children: content,
    },
  ],
})

Packer.toBuffer(doc).then((buffer) => {
  fs.writeFileSync(OUT, buffer)
  const kb = Math.round(buffer.length / 1024)
  console.log(`wrote ${path.relative(process.cwd(), OUT)} (${kb} kB)`)
})
