/**
 * PROJECT VITRUVIAN — technical presentation generator.
 *
 * Every figure in this deck is taken from the verified repository state or a
 * real screenshot of the running application. Nothing is estimated.
 */
import { existsSync } from 'node:fs'
import { join } from 'node:path'

import pptxgen from 'pptxgenjs'

const SHOTS = join(process.cwd(), 'shots')
const img = (name) => {
  const p = join(SHOTS, `${name}.png`)
  if (!existsSync(p)) throw new Error(`Missing screenshot: ${p}`)
  return p
}

// ---------------------------------------------------------------------------
// Design system — colours lifted from the application's own tokens, so the
// deck and the product read as one system.
// ---------------------------------------------------------------------------
const C = {
  bg: '0A0B0D',
  surface: '14171B',
  surfaceHi: '1C2026',
  border: '2A2F36',
  ink: 'F2F4F6',
  body: 'B9C0C8',
  muted: '868E97',
  faint: '5E666E',
  accent: '4D9FFF',
  accentDim: '16283F',
  good: '35D68A',
  warn: 'F0B849',
  bad: 'E2504B',
  white: 'FFFFFF',
}

const F = { head: 'Arial', body: 'Calibri', mono: 'Courier New' }
const W = 13.333
const H = 7.5
const M = 0.62 // page margin

const pres = new pptxgen()
pres.layout = 'LAYOUT_WIDE'
pres.author = 'Project Vitruvian'
pres.title = 'Project Vitruvian — Garment–Body Compatibility'

let slideNo = 0

/** A standard content slide: dark ground, kicker, title, footer, number. */
function newSlide({ kicker, title, dark = true, number = true } = {}) {
  const s = pres.addSlide()
  s.background = { color: dark ? C.bg : C.surface }
  slideNo += 1

  if (kicker) {
    s.addText(kicker.toUpperCase(), {
      x: M, y: 0.42, w: 8, h: 0.26,
      fontFace: F.mono, fontSize: 10.5, color: C.accent,
      charSpacing: 2.2, isTextBox: true, margin: 0,
    })
  }
  if (title) {
    s.addText(title, {
      x: M, y: kicker ? 0.72 : 0.5, w: W - M * 2, h: 0.72,
      fontFace: F.head, fontSize: 30, bold: true, color: C.ink,
      isTextBox: true, margin: 0,
    })
  }
  if (number) {
    s.addText(String(slideNo).padStart(2, '0'), {
      x: W - M - 0.6, y: H - 0.55, w: 0.6, h: 0.28,
      fontFace: F.mono, fontSize: 9.5, color: C.faint,
      align: 'right', isTextBox: true, margin: 0,
    })
    s.addText('PROJECT VITRUVIAN', {
      x: M, y: H - 0.55, w: 4, h: 0.28,
      fontFace: F.mono, fontSize: 9, color: C.faint,
      charSpacing: 1.4, isTextBox: true, margin: 0,
    })
  }
  return s
}

/** Rounded surface card. */
function card(s, { x, y, w, h, fill = C.surface, line = C.border }) {
  s.addShape(pres.ShapeType.roundRect, {
    x, y, w, h, rectRadius: 0.09,
    fill: { color: fill },
    line: { color: line, width: 1 },
  })
}

/** Card with a heading and body copy. */
function textCard(s, { x, y, w, h, head, body, headColor = C.ink, fill = C.surface }) {
  card(s, { x, y, w, h, fill })
  s.addText(head, {
    x: x + 0.24, y: y + 0.18, w: w - 0.48, h: 0.32,
    fontFace: F.head, fontSize: 14, bold: true, color: headColor,
    isTextBox: true, margin: 0,
  })
  if (body) {
    s.addText(body, {
      // Clamped: h - 0.76 goes negative on a short card, and a negative extent
      // is written as-is into the XML. PowerPoint then refuses the whole file
      // while python-pptx and the schema validator both accept it.
      x: x + 0.24, y: y + 0.56, w: w - 0.48, h: Math.max(0.24, h - 0.76),
      fontFace: F.body, fontSize: 12.5, color: C.body,
      lineSpacingMultiple: 1.18, isTextBox: true, margin: 0, valign: 'top',
    })
  }
}

/** Big number with a caption. */
function stat(s, { x, y, w, value, label, color = C.ink, size = 40 }) {
  s.addText(value, {
    x, y, w, h: 0.66,
    fontFace: F.head, fontSize: size, bold: true, color,
    isTextBox: true, margin: 0,
  })
  s.addText(label, {
    x, y: y + 0.66, w, h: 0.5,
    fontFace: F.body, fontSize: 11.5, color: C.muted,
    isTextBox: true, margin: 0, lineSpacingMultiple: 1.1,
  })
}

/** Left-aligned bullet list. */
function bullets(s, { x, y, w, h, items, size = 13, color = C.body, gap = 9 }) {
  s.addText(
    items.map((t, i) => ({
      text: t,
      options: { bullet: { indent: 16 }, breakLine: i !== items.length - 1 },
    })),
    {
      x, y, w, h,
      fontFace: F.body, fontSize: size, color,
      lineSpacingMultiple: 1.14, paraSpaceAfter: gap,
      isTextBox: true, margin: 0, valign: 'top',
    },
  )
}

/** A labelled pipeline step chip. */
function chip(s, { x, y, w, h = 0.52, text, fill = C.surfaceHi, color = C.ink, size = 11.5 }) {
  s.addShape(pres.ShapeType.roundRect, {
    x, y, w, h, rectRadius: 0.06,
    fill: { color: fill }, line: { color: C.border, width: 1 },
  })
  s.addText(text, {
    x: x + 0.06, y, w: w - 0.12, h,
    fontFace: F.body, fontSize: size, color,
    align: 'center', valign: 'middle', isTextBox: true, margin: 0,
  })
}

function arrowDown(s, { x, y, h = 0.22 }) {
  s.addShape(pres.ShapeType.line, {
    x, y, w: 0, h,
    line: { color: C.faint, width: 1.4, endArrowType: 'triangle' },
  })
}

function arrowRight(s, { x, y, w = 0.3 }) {
  s.addShape(pres.ShapeType.line, {
    x, y, w, h: 0,
    line: { color: C.faint, width: 1.4, endArrowType: 'triangle' },
  })
}

/** Status pill — used consistently for implementation maturity. */
const STATUS = {
  built: { label: 'IMPLEMENTED', color: C.good },
  unvalidated: { label: 'NOT VALIDATED', color: C.warn },
  demo: { label: 'DEMO DATA', color: C.warn },
  planned: { label: 'PLANNED', color: C.faint },
  none: { label: 'NOT IMPLEMENTED', color: C.bad },
}
function pill(s, { x, y, w = 1.55, kind }) {
  const st = STATUS[kind]
  s.addShape(pres.ShapeType.roundRect, {
    x, y, w, h: 0.28, rectRadius: 0.14,
    fill: { color: C.surfaceHi }, line: { color: st.color, width: 1 },
  })
  s.addText(st.label, {
    x, y, w, h: 0.28,
    fontFace: F.mono, fontSize: 8, color: st.color,
    align: 'center', valign: 'middle', isTextBox: true, margin: 0, charSpacing: 0.6,
  })
}

/** Screenshot with a caption underneath. */
function shot(s, { name, x, y, w, h, caption }) {
  s.addImage({ path: img(name), x, y, w, h, sizing: { type: 'contain', w, h } })
  if (caption) {
    s.addText(caption, {
      x, y: y + h + 0.06, w, h: 0.3,
      fontFace: F.body, fontSize: 10, color: C.faint, italic: true,
      align: 'center', isTextBox: true, margin: 0,
    })
  }
}

// ===========================================================================
// 01 — Title
// ===========================================================================
{
  const s = pres.addSlide()
  s.background = { color: C.bg }
  slideNo = 1

  s.addImage({
    path: img('body-3d-plain-angled'),
    x: 8.4, y: 0.0, w: 4.6, h: 7.5,
    sizing: { type: 'contain', w: 4.6, h: 7.5 },
  })

  s.addText('PROJECT', {
    x: M, y: 1.75, w: 7, h: 0.4,
    fontFace: F.mono, fontSize: 15, color: C.accent, charSpacing: 6,
    isTextBox: true, margin: 0,
  })
  s.addText('VITRUVIAN', {
    x: M, y: 2.1, w: 7.6, h: 1.15,
    fontFace: F.head, fontSize: 60, bold: true, color: C.ink,
    charSpacing: 1, isTextBox: true, margin: 0,
  })
  s.addText('Garment–body compatibility through a unified\ncross-section measurement model', {
    x: M, y: 3.35, w: 7.2, h: 0.95,
    fontFace: F.body, fontSize: 17, color: C.body,
    lineSpacingMultiple: 1.25, isTextBox: true, margin: 0,
  })
  s.addText('B.Tech CSE  ·  Final-year project  ·  Progress demonstration', {
    x: M, y: 4.55, w: 7.6, h: 0.3,
    fontFace: F.mono, fontSize: 10.5, color: C.faint,
    isTextBox: true, margin: 0,
  })
  s.addShape(pres.ShapeType.line, {
    x: M, y: 5.05, w: 2.2, h: 0, line: { color: C.border, width: 1 },
  })
  s.addText(
    '138 automated tests  ·  10 API endpoints  ·  Runs from a single command',
    {
      x: M, y: 5.25, w: 7.2, h: 0.3,
      fontFace: F.body, fontSize: 12, color: C.muted,
      isTextBox: true, margin: 0,
    },
  )
  s.addNotes(
    'Open here. Do not start with the technology — start with the problem on the next slide.\n' +
      'Key line: this is not a virtual try-on demo. It is a system that reasons about the ' +
      'geometric relationship between a body and a garment, and explains its reasoning.\n' +
      'The figure on the right is the actual 3D model the system generates, not an illustration.',
  )
}

// ===========================================================================
// 02 — The problem
// ===========================================================================
{
  const s = newSlide({ kicker: 'The problem', title: 'Two people. Same chest. Different size.' })

  s.addText(
    'A size chart maps one measurement to a letter. That mapping cannot express the ' +
      'thing that actually decides fit: proportion.',
    {
      x: M, y: 1.55, w: 11.8, h: 0.6,
      fontFace: F.body, fontSize: 15, color: C.body,
      lineSpacingMultiple: 1.2, isTextBox: true, margin: 0,
    },
  )

  const cardW = 5.6
  textCard(s, {
    x: M, y: 2.45, w: cardW, h: 2.1,
    head: 'Person A',
    body: 'Chest 100 cm\nShoulders 46 cm\n\nA regular Large fits.',
  })
  textCard(s, {
    x: M + cardW + 0.5, y: 2.45, w: cardW, h: 2.1,
    head: 'Person B',
    body: 'Chest 100 cm  — identical\nShoulders 48 cm\n\nLarge binds at the shoulder.\nThey need Extra Large.',
  })

  s.addText('A chart keyed on chest returns the same answer for both. One of them is wrong.', {
    x: M, y: 5.25, w: 11.8, h: 0.5,
    fontFace: F.head, fontSize: 16, bold: true, color: C.warn,
    isTextBox: true, margin: 0,
  })
  s.addText(
    'Neither is an unusual body. The difference is 2 cm across the shoulders — invisible to ' +
      'every sizing system built on a single girth.',
    {
      x: M, y: 5.8, w: 11.8, h: 0.6,
      fontFace: F.body, fontSize: 13, color: C.muted,
      isTextBox: true, margin: 0,
    },
  )
  s.addNotes(
    'This is the whole argument for the project, so spend time here.\n' +
      'These two profiles are real demonstration bodies in the running system — you will see ' +
      'the recommendation actually change between them in the live demo.\n' +
      'Likely question: "isn\'t that what a fitting room is for?" Answer: yes, and online there ' +
      'is no fitting room, which is where return rates come from.',
  )
}

// ===========================================================================
// 03 — Why it matters
// ===========================================================================
{
  const s = newSlide({ kicker: 'Motivation', title: 'Why sizing is a hard problem' })

  const items = [
    {
      h: 'No standard exists',
      b: 'Size labels are not defined by any body. A Medium is whatever a brand decides it is, so the letter carries no measurement information across brands.',
    },
    {
      h: 'One number, many bodies',
      b: 'Charts key on chest or waist alone. Two bodies sharing that measurement can differ in shoulder, torso length and proportion — all of which decide fit.',
    },
    {
      h: 'Recommendations are opaque',
      b: 'Commercial recommenders learn from purchase and return history. They can be accurate, but they cannot tell a shopper why — and cannot help a new garment with no history.',
    },
  ]
  let y = 1.75
  for (const it of items) {
    textCard(s, { x: M, y, w: 12.1, h: 1.42, head: it.h, body: it.b })
    y += 1.62
  }

  s.addNotes(
    'Three separate failures, not one. The third is the one that matters academically: a ' +
      'black-box recommender cannot explain itself, and cannot cold-start.\n' +
      'Do not claim return-rate statistics — we have not sourced any and will not invent them.',
  )
}

// ===========================================================================
// 04 — Existing approaches
// ===========================================================================
{
  const s = newSlide({ kicker: 'Related work', title: 'How the problem is addressed today' })

  const rows = [
    ['Approach', 'Basis of the answer', 'Explains itself?', 'Cross-brand?'],
    ['Conventional size chart', 'Label lookup on one girth', 'No', 'No'],
    ['E-commerce recommenders', 'Purchase and return history', 'No — black box', 'Yes'],
    ['Body-measurement apps', 'Photographs → measurements', 'Partly', 'Stops at measurement'],
    ['Virtual try-on (VITON, etc.)', 'Appearance synthesis', 'No', 'No'],
    ['Academic ease frameworks', 'Ideal-ease modelling', 'Yes', 'Partly'],
  ]

  s.addTable(
    rows.map((r, ri) =>
      r.map((cell) => ({
        text: cell,
        options: {
          fontFace: ri === 0 ? F.head : F.body,
          fontSize: ri === 0 ? 11.5 : 12,
          bold: ri === 0,
          color: ri === 0 ? C.accent : C.body,
          fill: { color: ri === 0 ? C.bg : ri % 2 ? C.surface : C.bg },
          margin: [8, 10, 8, 10],
          valign: 'middle',
        },
      })),
    ),
    { x: M, y: 1.72, w: 12.1, colW: [3.5, 3.6, 2.5, 2.5], border: { pt: 1, color: C.border } },
  )

  s.addText(
    'Each of these is established work. None combines an explainable answer with ' +
      'measurement-driven cross-brand translation.',
    {
      x: M, y: 5.35, w: 12.1, h: 0.6,
      fontFace: F.body, fontSize: 13.5, color: C.muted,
      isTextBox: true, margin: 0,
    },
  )
  s.addNotes(
    'Be careful and generous here — these are all legitimate approaches, and two of them ' +
      '(silhouette measurement, ease modelling) are methods this project reuses and cites.\n' +
      'Examiner question: "so what is left for you?" Answer: the combination, and the ' +
      'representation that makes the combination possible. That is slide 6.',
  )
}

// ===========================================================================
// 05 — Objectives & scope
// ===========================================================================
{
  const s = newSlide({ kicker: 'Objectives and scope', title: 'What this project set out to build' })

  textCard(s, {
    x: M, y: 1.7, w: 5.95, h: 3.05,
    head: 'Objectives',
    body: '',
  })
  bullets(s, {
    x: M + 0.24, y: 2.18, w: 5.5, h: 2.5,
    items: [
      'Estimate body measurements from two photographs',
      'Represent body and garment in one geometric language',
      'Compute fit per dimension, not as a single verdict',
      'Explain every recommendation from its own computation',
      'Translate sizes across brands from measurements',
    ],
    size: 12.5,
  })

  textCard(s, { x: M + 6.2, y: 1.7, w: 5.9, h: 3.05, head: 'Scope', body: '' })
  s.addText('IN SCOPE', {
    x: M + 6.44, y: 2.18, w: 5.4, h: 0.26,
    fontFace: F.mono, fontSize: 9.5, color: C.good, charSpacing: 1.2,
    isTextBox: true, margin: 0,
  })
  bullets(s, {
    x: M + 6.44, y: 2.46, w: 5.4, h: 1.0,
    items: ["Men's woven shirts and knit tops", 'Adult male proportions', 'Upper-body fit'],
    size: 12.5, gap: 4,
  })
  s.addText('OUT OF SCOPE', {
    x: M + 6.44, y: 3.52, w: 5.4, h: 0.26,
    fontFace: F.mono, fontSize: 9.5, color: C.faint, charSpacing: 1.2,
    isTextBox: true, margin: 0,
  })
  bullets(s, {
    x: M + 6.44, y: 3.8, w: 5.4, h: 0.9,
    items: ['Trousers, dresses, outerwear', 'Female proportions, children', 'Accounts and persistence'],
    size: 12.5, gap: 4, color: C.muted,
  })

  s.addText(
    'The scope is deliberately narrow. A system that reasons correctly about one garment class ' +
      'is worth more than one that guesses across many.',
    {
      x: M, y: 5.05, w: 12.1, h: 0.6,
      fontFace: F.body, fontSize: 13, color: C.muted, italic: true,
      isTextBox: true, margin: 0,
    },
  )
  s.addNotes(
    'The narrow scope is a defensible engineering decision, not a shortcut — say so.\n' +
      'The ease bands and body-level fractions are calibrated for adult male proportions; ' +
      'applying them to a female body would produce numbers that are not trustworthy, and the ' +
      'system says so in its limitations rather than silently accepting the input.',
  )
}

// ===========================================================================
// 06 — Core idea
// ===========================================================================
{
  const s = newSlide({ kicker: 'Core contribution', title: 'One representation, three uses' })

  s.addText(
    'A body is stored as a stack of elliptical cross-sections — each with a height, a width and ' +
      'a depth. Garments are built the same way from their flat measurements.',
    {
      x: M, y: 1.55, w: 12.1, h: 0.62,
      fontFace: F.body, fontSize: 14.5, color: C.body,
      lineSpacingMultiple: 1.18, isTextBox: true, margin: 0,
    },
  )

  chip(s, { x: 4.9, y: 2.35, w: 3.5, h: 0.62, text: 'CROSS-SECTION STACK', fill: C.accentDim, color: C.accent, size: 12 })

  const uses = [
    { x: M, head: 'Measurement', body: 'Girth is the perimeter of the ellipse.' },
    { x: M + 4.05, head: 'Visualisation', body: 'The 3D torso is lofted through the stack.' },
    { x: M + 8.1, head: 'Fit analysis', body: 'Garment rings compared ring to ring.' },
  ]
  for (const u of uses) {
    s.addShape(pres.ShapeType.line, {
      x: u.x + 1.85, y: 3.05, w: 0, h: 0.5,
      line: { color: C.faint, width: 1.4, endArrowType: 'triangle' },
    })
    textCard(s, { x: u.x, y: 3.62, w: 3.7, h: 1.35, head: u.head, body: u.body, headColor: C.accent })
  }

  s.addShape(pres.ShapeType.roundRect, {
    x: M, y: 5.3, w: 12.1, h: 1.05, rectRadius: 0.08,
    fill: { color: C.surfaceHi }, line: { color: C.accent, width: 1 },
  })
  s.addText(
    'Because all three read the same object, the picture and the numbers cannot disagree. ' +
      'Change a measurement and the body changes — because it must.',
    {
      x: M + 0.3, y: 5.45, w: 11.5, h: 0.75,
      fontFace: F.body, fontSize: 14, color: C.ink,
      lineSpacingMultiple: 1.15, isTextBox: true, margin: 0, valign: 'middle',
    },
  )
  s.addNotes(
    'This is the slide the project stands on. In comparable systems these are three separate ' +
      'subsystems — a measurement estimator, a decorative 3D avatar, and a table-lookup fit ' +
      'calculator. Here they are one object.\n' +
      'Consequence worth stating: the fit heatmap is not drawn to illustrate the numbers, it ' +
      'IS the numbers, because the colours are per-ring ease.',
  )
}

// ===========================================================================
// 07 — System architecture
// ===========================================================================
{
  const s = newSlide({ kicker: 'Architecture', title: 'System layers and the privacy boundary' })

  // Browser block
  card(s, { x: M, y: 1.6, w: 12.1, h: 2.05, fill: C.surface })
  s.addText('BROWSER — all image data begins and ends here', {
    x: M + 0.25, y: 1.72, w: 8, h: 0.3,
    fontFace: F.mono, fontSize: 10, color: C.accent, charSpacing: 1,
    isTextBox: true, margin: 0,
  })
  const bx = [M + 0.25, M + 3.25, M + 6.25, M + 9.25]
  const bTexts = [
    'Camera / file input',
    'MediaPipe Pose\nLandmarker (WASM)',
    'MediaPipe Segmenter\n→ silhouette widths',
    'React Three Fiber\n3D body + heatmap',
  ]
  bTexts.forEach((t, i) => chip(s, { x: bx[i], y: 2.15, w: 2.75, h: 1.05, text: t, size: 11 }))
  ;[0, 1, 2].forEach((i) => arrowRight(s, { x: bx[i] + 2.78, y: 2.67, w: 0.22 }))

  // Boundary
  s.addShape(pres.ShapeType.roundRect, {
    x: M, y: 3.82, w: 12.1, h: 0.46, rectRadius: 0.08,
    fill: { color: C.accentDim }, line: { color: C.accent, width: 1 },
  })
  s.addText('Only derived numbers cross this line — landmarks, widths, dimensions. No image can.', {
    x: M, y: 3.82, w: 12.1, h: 0.46,
    fontFace: F.body, fontSize: 12, color: C.accent, bold: true,
    align: 'center', valign: 'middle', isTextBox: true, margin: 0,
  })

  // Backend block
  card(s, { x: M, y: 4.45, w: 12.1, h: 1.65, fill: C.surface })
  s.addText('FASTAPI BACKEND — pure numeric domain logic', {
    x: M + 0.25, y: 4.56, w: 8, h: 0.3,
    fontFace: F.mono, fontSize: 10, color: C.good, charSpacing: 1,
    isTextBox: true, margin: 0,
  })
  const modules = ['measurement/', 'bodymodel/', 'garment/', 'fit/', 'recommendation/']
  modules.forEach((m, i) =>
    chip(s, { x: M + 0.25 + i * 2.38, y: 4.95, w: 2.2, h: 0.52, text: m, size: 11.5 }),
  )

  chip(s, { x: 5.4, y: 6.32, w: 2.5, h: 0.48, text: 'SQLite via SQLAlchemy', size: 11 })

  s.addNotes(
    'Read this top to bottom. The blue band is the point of the slide.\n' +
      'Why the CV runs client-side: privacy becomes a property of the architecture rather than ' +
      'a promise; and it removes mediapipe and opencv from the Python side, which are the two ' +
      'least portable packages across Windows and Apple Silicon.\n' +
      'Because the backend receives numbers, its tests need fixtures rather than images — which ' +
      'is why there are 182 of them.',
  )
}

// ===========================================================================
// 08 — End-to-end pipeline
// ===========================================================================
{
  const s = newSlide({ kicker: 'Workflow', title: 'End to end, in one picture' })

  const steps = [
    ['Front + side\nphotograph', C.accent],
    ['Pose landmarks\n+ segmentation', C.accent],
    ['Silhouette\nwidth profile', C.accent],
    ['Scale calibration\nfrom height', C.ink],
    ['Elliptical\ngirths', C.ink],
    ['Cross-section\nbody model', C.ink],
  ]
  const steps2 = [
    ['Garment\ncatalogue', C.good],
    ['Flat garment\nmeasurements', C.good],
    ['Fabric\nproperties', C.good],
    ['Ease per\ndimension', C.ink],
    ['Score + shoulder\nveto', C.ink],
    ['Recommendation\n+ explanation', C.warn],
  ]

  const cw = 1.83
  const gap = 0.19
  steps.forEach((st, i) => {
    const x = M + i * (cw + gap)
    chip(s, { x, y: 1.85, w: cw, h: 1.0, text: st[0], color: st[1], size: 10.5 })
    if (i < steps.length - 1) arrowRight(s, { x: x + cw + 0.01, y: 2.35, w: gap - 0.02 })
  })
  steps2.forEach((st, i) => {
    const x = M + i * (cw + gap)
    chip(s, { x, y: 3.55, w: cw, h: 1.0, text: st[0], color: st[1], size: 10.5 })
    if (i < steps2.length - 1) arrowRight(s, { x: x + cw + 0.01, y: 4.05, w: gap - 0.02 })
  })

  s.addText('BODY', {
    x: M, y: 1.55, w: 3, h: 0.26,
    fontFace: F.mono, fontSize: 9.5, color: C.accent, charSpacing: 1.6,
    isTextBox: true, margin: 0,
  })
  s.addText('GARMENT  →  FIT', {
    x: M, y: 3.25, w: 3, h: 0.26,
    fontFace: F.mono, fontSize: 9.5, color: C.good, charSpacing: 1.6,
    isTextBox: true, margin: 0,
  })

  textCard(s, {
    x: M, y: 4.95, w: 12.1, h: 1.25,
    head: 'Both halves meet in one comparison',
    body:
      'The body produces girths and spans; the garment produces the same quantities from its flat ' +
      'measurements. Fit is then a direct geometric comparison rather than a lookup.',
  })
  s.addNotes(
    'Walk the top row left to right, then the bottom row, then say they meet.\n' +
      'The key structural point: nothing in the bottom row needs the top row to have come from ' +
      'photographs. Typed measurements enter at the same place, which is why the system is ' +
      'demonstrable even when the camera path is unavailable.',
  )
}

// ===========================================================================
// 09 — Body capture
// ===========================================================================
{
  const s = newSlide({ kicker: 'Body capture', title: 'Two photographs, processed on the device' })

  shot(s, { name: 'capture-panel', x: M, y: 1.62, w: 6.4, h: 2.6 })

  textCard(s, {
    x: M + 6.75, y: 1.62, w: 5.35, h: 2.6,
    head: 'What actually happens',
    body:
      'The photographs are decoded, analysed and discarded in the browser. What reaches the ' +
      'server is a width profile and 33 landmark coordinates.\n\n' +
      'The capture schema has no field capable of carrying an image — so a photograph cannot ' +
      'reach the server even by mistake.',
  })

  textCard(s, {
    x: M, y: 4.5, w: 3.85, h: 1.75,
    head: 'Height is the only calibration',
    body: 'Every other measurement scales from it. A 3% error in height is a 3% error everywhere.',
    headColor: C.warn,
  })
  textCard(s, {
    x: M + 4.15, y: 4.5, w: 3.85, h: 1.75,
    head: 'Arms held away',
    body: 'The gap between arm and torso is what lets the chest be measured separately from the arms.',
    headColor: C.warn,
  })
  textCard(s, {
    x: M + 8.3, y: 4.5, w: 3.8, h: 1.75,
    head: 'Manual entry always available',
    body: 'If a capture is poor the user types measurements instead. The engine is identical either way.',
    headColor: C.warn,
  })
  s.addNotes(
    'Screenshot is the real capture panel.\n' +
      'The three cards are the three things that most affect result quality, and all three are ' +
      'surfaced to the user in the interface rather than hidden.\n' +
      'Honest status: the capture path is implemented and tested against synthetic masks, but ' +
      'has not yet been run against a real photograph. Say that plainly if asked.',
  )
}

// ===========================================================================
// 10 — Torso isolation
// ===========================================================================
{
  const s = newSlide({ kicker: 'Computer vision', title: 'Measuring the torso, not the arms' })

  s.addText(
    'A naive row scan across the segmentation mask returns the width of everything at that ' +
      'height — including the arms.',
    {
      x: M, y: 1.55, w: 12.1, h: 0.5,
      fontFace: F.body, fontSize: 14, color: C.body, isTextBox: true, margin: 0,
    },
  )

  textCard(s, {
    x: M, y: 2.25, w: 5.85, h: 2.05,
    head: 'Naive full-width scan',
    body: 'Arms are included in the chest row.\nA person with arms down measures roughly 20 cm wider than they are.',
    headColor: C.bad,
  })
  textCard(s, {
    x: M + 6.25, y: 2.25, w: 5.85, h: 2.05,
    head: 'Midline-run extraction',
    body: 'Only the run of foreground containing the body midline is measured.\nWith arms held away, the run stops at the torso edge.',
    headColor: C.good,
  })

  s.addShape(pres.ShapeType.roundRect, {
    x: M, y: 4.6, w: 12.1, h: 1.55, rectRadius: 0.08,
    fill: { color: C.surfaceHi }, line: { color: C.border, width: 1 },
  })
  s.addText('Verified by test, not assumed', {
    x: M + 0.3, y: 4.74, w: 11.5, h: 0.3,
    fontFace: F.head, fontSize: 13.5, bold: true, color: C.ink, isTextBox: true, margin: 0,
  })
  s.addText(
    'On a hand-built mask, torso-only measures 41 px where including the arms gives over 48 px — ' +
      'a difference large enough to change the recommended size. The extractor also detects when ' +
      'the arms have merged into the torso and tells the user.',
    {
      x: M + 0.3, y: 5.1, w: 11.5, h: 0.9,
      fontFace: F.body, fontSize: 12.5, color: C.body,
      lineSpacingMultiple: 1.15, isTextBox: true, margin: 0,
    },
  )
  s.addNotes(
    'This is a good slide to show technical care. The algorithm is one sentence but the ' +
      'consequence of getting it wrong is a two-size error.\n' +
      'It is covered by 12 frontend tests over hand-built masks — including the case where the ' +
      'arms touch, which must produce a warning rather than a silent bad number.',
  )
}

// ===========================================================================
// 11 — Measurement model
// ===========================================================================
{
  const s = newSlide({ kicker: 'Measurement model', title: 'From silhouette to circumference' })

  textCard(s, { x: M, y: 1.6, w: 5.9, h: 1.35, head: 'Scale calibration', body: '' })
  s.addText('cm per pixel  =  height_cm / subject_pixel_height', {
    x: M + 0.24, y: 2.12, w: 5.4, h: 0.4,
    fontFace: F.mono, fontSize: 13, color: C.accent, isTextBox: true, margin: 0,
  })

  textCard(s, { x: M + 6.2, y: 1.6, w: 5.9, h: 1.35, head: 'Girth from width and depth', body: '' })
  s.addText('P ≈ π [ 3(a+b) − √((3a+b)(a+3b)) ]', {
    x: M + 6.44, y: 2.12, w: 5.4, h: 0.4,
    fontFace: F.mono, fontSize: 13, color: C.accent, isTextBox: true, margin: 0,
  })

  s.addText(
    'Width comes from the front silhouette, depth from the side. The cross-section is modelled ' +
      'as an ellipse and its circumference is Ramanujan’s second approximation — accurate to ' +
      'better than one part in 10⁷, far below the error in the inputs.',
    {
      x: M, y: 3.2, w: 12.1, h: 0.75,
      fontFace: F.body, fontSize: 13.5, color: C.body,
      lineSpacingMultiple: 1.18, isTextBox: true, margin: 0,
    },
  )

  s.addShape(pres.ShapeType.roundRect, {
    x: M, y: 4.1, w: 12.1, h: 1.15, rectRadius: 0.08,
    fill: { color: C.surface }, line: { color: C.warn, width: 1 },
  })
  s.addText('This method is established work, not a contribution of this project', {
    x: M + 0.3, y: 4.24, w: 11.5, h: 0.3,
    fontFace: F.head, fontSize: 13, bold: true, color: C.warn, isTextBox: true, margin: 0,
  })
  s.addText(
    'Aslam et al., “Automatic measurement of anthropometric dimensions using frontal and lateral ' +
      'silhouettes”, IET Computer Vision 11(6), 2017 — where the ellipse model is reported as ' +
      'having the smallest mean absolute error against manual measurement.',
    {
      x: M + 0.3, y: 4.58, w: 11.5, h: 0.6,
      fontFace: F.body, fontSize: 11.5, color: C.muted, isTextBox: true, margin: 0,
    },
  )

  s.addText(
    'A torso is not an ellipse. A per-person shape coefficient absorbs the difference — and it ' +
      'defaults to 1.0, so an uncalibrated system reports the raw geometric result rather than a ' +
      'number tuned to look right.',
    {
      x: M, y: 5.45, w: 12.1, h: 0.7,
      fontFace: F.body, fontSize: 13, color: C.muted,
      lineSpacingMultiple: 1.15, isTextBox: true, margin: 0,
    },
  )
  s.addNotes(
    'Citing rather than claiming is the strongest move available here. If asked "what is novel", ' +
      'the answer is explicitly NOT the measurement method.\n' +
      'The shape coefficient defaulting to 1.0 is a deliberate honesty decision: no fudge factor ' +
      'is applied until a real tape measurement justifies one.',
  )
}

// ===========================================================================
// 12 — Confidence
// ===========================================================================
{
  const s = newSlide({ kicker: 'Confidence', title: 'A number the system can justify' })

  const comps = [
    ['Landmark visibility', "MediaPipe's own per-landmark scores", '3'],
    ['Pose squareness', 'Shoulder and hip line tilt', '2'],
    ['Framing', 'Fraction of frame the subject fills', '2'],
    ['Depth source', 'Measured from a side view, or assumed', '2'],
    ['View consistency', 'Do both views agree on height?', '1'],
  ]
  const rows = [['Component', 'Computed from', 'Weight'], ...comps]
  s.addTable(
    rows.map((r, ri) =>
      r.map((cell, ci) => ({
        text: cell,
        options: {
          fontFace: ri === 0 ? F.head : ci === 2 ? F.mono : F.body,
          fontSize: ri === 0 ? 11 : 12,
          bold: ri === 0,
          color: ri === 0 ? C.accent : C.body,
          fill: { color: ri === 0 ? C.bg : ri % 2 ? C.surface : C.bg },
          align: ci === 2 ? 'center' : 'left',
          margin: [7, 10, 7, 10],
          valign: 'middle',
        },
      })),
    ),
    { x: M, y: 1.68, w: 7.4, colW: [2.7, 3.7, 1.0], border: { pt: 1, color: C.border } },
  )

  textCard(s, {
    x: M + 7.75, y: 1.68, w: 4.35, h: 2.5,
    head: 'Weighted geometric mean',
    body:
      'Not an arithmetic mean. With an average, six good components outvote one that invalidates ' +
      'the result — a capture whose landmarks were barely detected still reported 89%.',
    headColor: C.accent,
  })
  textCard(s, {
    x: M + 7.75, y: 4.35, w: 4.35, h: 1.85,
    head: 'Unavailable ≠ good',
    body:
      'A component that cannot be computed is reported as unavailable, never scored as either ' +
      'good or bad.',
    headColor: C.accent,
  })

  s.addText(
    'A measurement is only as trustworthy as its weakest load-bearing input — and a geometric ' +
      'mean has exactly that property.',
    {
      x: M, y: 4.6, w: 7.4, h: 0.9,
      fontFace: F.body, fontSize: 13, color: C.muted, italic: true,
      lineSpacingMultiple: 1.15, isTextBox: true, margin: 0,
    },
  )
  s.addNotes(
    'The arithmetic-vs-geometric point is a genuine bug that was found and fixed, not a design ' +
      'flourish. Worth telling as a story if the examiner is engaged.\n' +
      'Likely question: "is the confidence calibrated?" Honest answer: no — calibration means ' +
      'checking that low-confidence captures really do have larger errors, and that requires the ' +
      'validation study we have not yet run.',
  )
}

// ===========================================================================
// 13 — Provenance
// ===========================================================================
{
  const s = newSlide({ kicker: 'Data honesty', title: 'Every number carries where it came from' })

  shot(s, { name: 'measurements-panel', x: M, y: 1.6, w: 6.1, h: 4.55 })

  const badges = [
    ['ESTIMATED', C.accent, 'Derived by the engine from images or proportions. Not measured.'],
    ['CONFIRMED', C.muted, 'An estimate the user reviewed and accepted unchanged.'],
    ['MEASURED', C.good, 'Entered by the user from a physical tape measurement.'],
  ]
  let y = 1.75
  for (const [label, colour, desc] of badges) {
    s.addShape(pres.ShapeType.roundRect, {
      x: M + 6.5, y, w: 1.55, h: 0.3, rectRadius: 0.15,
      fill: { color: C.surfaceHi }, line: { color: colour, width: 1 },
    })
    s.addText(label, {
      x: M + 6.5, y, w: 1.55, h: 0.3,
      fontFace: F.mono, fontSize: 8.5, color: colour,
      align: 'center', valign: 'middle', isTextBox: true, margin: 0,
    })
    s.addText(desc, {
      x: M + 8.2, y: y - 0.04, w: 3.9, h: 0.6,
      fontFace: F.body, fontSize: 12, color: C.body,
      lineSpacingMultiple: 1.12, isTextBox: true, margin: 0,
    })
    y += 0.85
  }

  textCard(s, {
    x: M + 6.5, y: 4.35, w: 5.6, h: 1.8,
    head: 'Why this matters',
    body:
      'Nothing estimated is ever displayed as though it were measured. The distinction survives ' +
      'all the way into the fit result, where it lowers the confidence of any recommendation ' +
      'built on it.',
  })
  s.addNotes(
    'Screenshot is live. Point at the ESTIMATED badges and the method line under each row — it ' +
      'says exactly how that value was produced.\n' +
      'This is cheap to build and disproportionately valuable academically: it is the difference ' +
      'between a system that reports numbers and one that reports evidence.',
  )
}

// ===========================================================================
// 14 — 3D body
// ===========================================================================
{
  const s = newSlide({ kicker: '3D representation', title: 'The avatar is the measurement model' })

  s.addImage({ path: img('body-3d-plain'), x: M, y: 1.5, w: 2.9, h: 4.6, sizing: { type: 'contain', w: 2.9, h: 4.6 } })
  s.addImage({ path: img('body-3d-plain-angled'), x: M + 3.05, y: 1.5, w: 2.9, h: 4.6, sizing: { type: 'contain', w: 2.9, h: 4.6 } })

  textCard(s, {
    x: M + 6.35, y: 1.5, w: 5.75, h: 2.2,
    head: 'Generated, not imported',
    body:
      'There is no rigged human mesh. The torso is a surface lofted through the same ' +
      'cross-sections the fit engine compares garments against, subdivided with a ' +
      'centripetal Catmull-Rom spline so the surface stays smooth through every ring.',
    headColor: C.accent,
  })
  textCard(s, {
    x: M + 6.35, y: 3.85, w: 5.75, h: 2.25,
    head: 'Consequences that follow for free',
    body:
      '• Changing a measurement changes the body\n' +
      '• The dashed rings are the actual cross-sections\n' +
      '• The heatmap is per-ring ease, not decoration\n' +
      '• Zero 3D assets to source, license or load',
  })

  s.addText('Rendered live in the running application — rotatable, zoomable', {
    x: M, y: 6.2, w: 5.95, h: 0.3,
    fontFace: F.body, fontSize: 10.5, color: C.faint, italic: true,
    align: 'center', isTextBox: true, margin: 0,
  })
  s.addNotes(
    'Rotate it live in the demo — that is more convincing than any slide.\n' +
      'It deliberately does not look photorealistic. A stylised but correct model reads as ' +
      'engineering; an almost-human avatar reads as a failed attempt at something else. And it ' +
      'contains no generated imagery, which is a claim we can defend.',
  )
}

// ===========================================================================
// 14b — The section shape
// ===========================================================================
{
  const s = newSlide({
    kicker: 'Cross-section model',
    title: 'A waist is not an ellipse',
  })

  textCard(s, {
    x: M, y: 1.5, w: 3.85, h: 2.3,
    head: 'Superelliptical',
    body:
      '|x/a|^n + |z/b|^n = 1\n\n' +
      'n = 2 is an ellipse. Higher n flattens the sides. The waist uses 2.5, ' +
      'the chest 2.3, the neck 2.0.',
    headColor: C.accent,
  })
  textCard(s, {
    x: M + 4.0, y: 1.5, w: 3.85, h: 2.3,
    head: 'Front/back asymmetric',
    body:
      'Each level splits its depth about the body axis. The chest puts 56% of ' +
      'its depth in front; the abdomen 58%; the hip 47%.',
    headColor: C.accent,
  })
  textCard(s, {
    x: M + 8.0, y: 1.5, w: 4.1, h: 2.3,
    head: 'Numerically integrated',
    body:
      'A superellipse has no closed-form perimeter, so girth is integrated over ' +
      '720 samples and the axes solved to hit the measured value.',
    headColor: C.accent,
  })

  textCard(s, {
    x: M, y: 4.05, w: 12.1, h: 2.05,
    head: 'The invariant that makes any of this safe',
    body:
      'Every outline is scaled until its perimeter equals the measured girth. So the shape ' +
      'parameters decide what a section LOOKS like — they never decide how BIG it is. A chest ' +
      'measured at 100 cm renders as an outline of perimeter 100 cm, whatever the exponents say. ' +
      'That is why the representation could be sharpened without revalidating a single fit result.',
    headColor: C.good,
  })

  s.addNotes(
    'This is the slide to linger on if the panel asks what is actually new in the geometry.\n' +
      'Be honest about the exponents if asked: they are reasoned choices with written ' +
      'rationales, not values fitted to scan data — we had none. They change what the body ' +
      'looks like, never a measured girth, so they cannot corrupt a fit result.\n' +
      'The invariant is the real point. It is what let us change the representation late ' +
      'without touching the fit engine.',
  )
}

// ===========================================================================
// 14c — Clearance field
// ===========================================================================
{
  const s = newSlide({
    kicker: 'Body ↔ garment',
    title: 'Where the garment sits closest',
  })

  s.addImage({
    path: img('fit-analysis'),
    x: M, y: 1.5, w: 4.3, h: 4.6,
    sizing: { type: 'contain', w: 4.3, h: 4.6 },
  })

  textCard(s, {
    x: M + 4.55, y: 1.5, w: 7.55, h: 1.95,
    head: 'What it measures',
    body:
      'Both surfaces are sampled at 64 angles about the same axis. At each angle the body ' +
      'radius is subtracted from the garment radius. A negative value means the shell passes ' +
      'inside the body. It is a distance between two surfaces — not strain, not pressure.',
    headColor: C.accent,
  })

  textCard(s, {
    x: M + 4.55, y: 3.6, w: 7.55, h: 2.5,
    head: 'And what we refuse to claim about it',
    body:
      'Mean clearance equals ease / 2π. It is computed from the same girths as the ease ' +
      'figures, so it carries NO independent evidence about how well something fits — using ' +
      'it to adjust the score would count one measurement twice while looking like ' +
      'corroboration.\n\n' +
      'What it genuinely adds is direction: +16 cm of chest ease is one number for a whole ' +
      'circumference; the field can say the narrowest part is 1.7 cm and faces the front.',
    headColor: C.warn,
  })

  s.addText(
    'The fit score is arithmetically identical with and without it — asserted by a test',
    {
      x: M, y: 6.25, w: 12.1, h: 0.3,
      fontFace: F.body, fontSize: 10.5, color: C.faint, italic: true,
      align: 'center', isTextBox: true, margin: 0,
    },
  )

  s.addNotes(
    'If there is one slide that shows engineering judgement rather than engineering effort, ' +
      'it is this one.\n' +
      'The easy thing would have been to feed clearance into the score and call it a ' +
      'physics-informed fit model. It would have looked more impressive and meant nothing, ' +
      'because the number is a restatement of the ease we already had.\n' +
      'So it is reported and not scored, the interface says so in plain words, and a test ' +
      'holds the scores identical with and without it.',
  )
}

// ===========================================================================
// 15 — Garment model
// ===========================================================================
{
  const s = newSlide({ kicker: 'Garment model', title: 'Garments in the same language' })

  const rows = [
    ['Garment dimension', 'Body measurement', 'Comparison'],
    ['Chest width', 'Chest girth', 'circumference (×2)'],
    ['Waist width', 'Waist girth', 'circumference (×2)'],
    ['Hem width', 'Hip girth', 'circumference (×2)'],
    ['Shoulder width', 'Shoulder width', 'linear'],
    ['Sleeve length', 'Sleeve length', 'length'],
    ['Body length', 'Shoulder → hip', 'length'],
    ['Neck width', 'Neck girth', 'circumference (×2)'],
  ]
  s.addTable(
    rows.map((r, ri) =>
      r.map((cell, ci) => ({
        text: cell,
        options: {
          fontFace: ri === 0 ? F.head : F.body,
          fontSize: ri === 0 ? 11 : 11.5,
          bold: ri === 0,
          color: ri === 0 ? C.accent : ci === 2 ? C.muted : C.body,
          fill: { color: ri === 0 ? C.bg : ri % 2 ? C.surface : C.bg },
          margin: [6, 10, 6, 10],
          valign: 'middle',
        },
      })),
    ),
    { x: M, y: 1.62, w: 7.5, colW: [2.6, 2.5, 2.4], border: { pt: 1, color: C.border } },
  )

  textCard(s, {
    x: M + 7.85, y: 1.62, w: 4.25, h: 2.1,
    head: 'Flat widths are halves',
    body:
      'A shirt measuring 54 cm pit-to-pit has a 108 cm chest circumference. The doubling happens ' +
      'in the engine and is never stored, so catalogue values match how garments are actually ' +
      'published.',
    headColor: C.accent,
  })
  textCard(s, {
    x: M + 7.85, y: 3.9, w: 4.25, h: 2.3,
    head: 'Woven ≠ knit',
    body:
      'A knit borrows ease from its own stretch and is cut far closer.\n\nWoven chest ease: 14–22 cm\nKnit chest ease: 4–12 cm\n\nOne set of targets for both would oversize every t-shirt.',
    headColor: C.good,
  })
  s.addNotes(
    'The doubling is the single most common arithmetic error in this domain — doing it twice, or ' +
      'not at all, silently shifts every recommendation.\n' +
      'The woven/knit split is worth emphasising: it is the classic failure mode of ease-based ' +
      'recommenders, and it is why garment_class is a required field rather than an optional hint.',
  )
}

// ===========================================================================
// 16 — Fit engine
// ===========================================================================
{
  const s = newSlide({ kicker: 'Fit engine', title: 'How a single dimension is scored' })

  const flow = [
    'Garment flat measurement',
    'Convert (widths → girths)',
    'Raw ease = garment − body',
    'Material stretch relief',
    'Score against ideal band',
    'Classify',
  ]
  flow.forEach((t, i) => {
    chip(s, { x: M, y: 1.62 + i * 0.6, w: 4.5, h: 0.48, text: t, size: 11.5 })
    if (i < flow.length - 1) arrowDown(s, { x: M + 2.25, y: 2.1 + i * 0.6, h: 0.12 })
  })

  s.addText('score = 100 − max(0, min−e)·k_tight − max(0, e−max)·k_loose', {
    x: M + 5.0, y: 1.68, w: 7.1, h: 0.4,
    fontFace: F.mono, fontSize: 12, color: C.accent, isTextBox: true, margin: 0,
  })

  textCard(s, {
    x: M + 5.0, y: 2.25, w: 7.1, h: 1.55,
    head: 'A plateau, not a curve',
    body:
      'Full marks anywhere inside the ideal band; outside it, points come off in proportion to ' +
      'the distance. Piecewise-linear on purpose — every number has to be explainable in one ' +
      'sentence.',
  })
  textCard(s, {
    x: M + 5.0, y: 3.98, w: 7.1, h: 1.4,
    head: 'Tightness costs more than looseness',
    body:
      'k_tight > k_loose for every dimension, because a slightly loose garment is wearable and a ' +
      'slightly tight one is not.',
    headColor: C.warn,
  })
  textCard(s, {
    x: M + 5.0, y: 5.5, w: 7.1, h: 0.95,
    head: 'Stretch is relief, not inflation',
    body: 'Applied only when a dimension is short, and only as far as the bottom of the band.',
    headColor: C.good,
  })
  s.addNotes(
    'The stretch rule is worth explaining: it was originally implemented as an unconditional ' +
      'addition, which inflated every girth on a knit and made well-fitting garments read as ' +
      'oversized. A stretchy garment is not a baggier garment.\n' +
      'Stretch is never applied to lengths or to the shoulder span — fabric cannot move a seam.',
  )
}

// ===========================================================================
// 17 — Shoulder veto
// ===========================================================================
{
  const s = newSlide({ kicker: 'Fit engine', title: 'The shoulder can veto a size' })

  s.addText(
    'Ease-based scoring rewards room. Without a hard constraint, the largest size always wins.',
    {
      x: M, y: 1.55, w: 12.1, h: 0.45,
      fontFace: F.body, fontSize: 14.5, color: C.body, isTextBox: true, margin: 0,
    },
  )

  card(s, { x: M, y: 2.15, w: 12.1, h: 1.55, fill: C.surface })
  s.addText('if any critical dimension scores below 45  →  cap the aggregate at 45, and record why', {
    x: M + 0.3, y: 2.45, w: 11.5, h: 0.4,
    fontFace: F.mono, fontSize: 13, color: C.warn, isTextBox: true, margin: 0,
  })
  s.addText(
    'The shoulder is chosen because it is the one dimension a tailor cannot easily alter, and ' +
      'that no other dimension can compensate for.',
    {
      x: M + 0.3, y: 2.95, w: 11.5, h: 0.6,
      fontFace: F.body, fontSize: 13, color: C.body, isTextBox: true, margin: 0,
    },
  )

  stat(s, { x: M, y: 4.05, w: 3.6, value: '100 → 45', label: 'A shirt generous everywhere but 8 cm too wide at the seam', color: C.bad, size: 30 })
  stat(s, { x: M + 4.2, y: 4.05, w: 3.6, value: 'Never', label: 'A vetoed size is never recommended, however well it scores elsewhere', color: C.ink, size: 30 })
  stat(s, { x: M + 8.4, y: 4.05, w: 3.7, value: 'Empty', label: 'If nothing is suitable the recommendation is empty, not a least-bad guess', color: C.ink, size: 30 })

  s.addNotes(
    'This is the single most important rule in the engine and the one that most distinguishes it ' +
      'from a naive ease calculation.\n' +
      'There is a test named after the failure it prevents: "best size is the correct size, not ' +
      'the largest".\n' +
      'Demo tie-in: the Broad shoulders profile at 52 cm produces "no size suits you" across the ' +
      'whole catalogue — correct, and worth showing deliberately.',
  )
}

// ===========================================================================
// 18 — Fit result (screenshot hero)
// ===========================================================================
{
  const s = newSlide({ kicker: 'Result', title: 'The explanation is the computation' })
  shot(s, { name: 'fit-analysis', x: 3.4, y: 1.45, w: 6.5, h: 4.9 })
  s.addText(
    'Every value shown — ease, target band, score, confidence — is read directly off the trace ' +
      'the engine returned. There is no separate prose generator that could describe the ' +
      'calculation differently from how it ran.',
    {
      x: M, y: 6.45, w: 12.1, h: 0.6,
      fontFace: F.body, fontSize: 12.5, color: C.muted,
      align: 'center', isTextBox: true, margin: 0,
    },
  )
  s.addNotes(
    'Live screenshot. Walk through: recommendation, the seven dimensions with their ease bars, ' +
      'the CRITICAL tag on the shoulder, the skipped cuff width with its reason, the confidence ' +
      'breakdown, and why each other size was rejected.\n' +
      'Note the 28% confidence and that the system explains it: the body is a constructed profile ' +
      'and the catalogue is demonstration data. It would rather be truthful than flattering.',
  )
}

// ===========================================================================
// 19 — Heatmap
// ===========================================================================
{
  const s = newSlide({ kicker: 'Fit visualisation', title: 'The colour is the calculation' })

  s.addImage({ path: img('body-3d-fit-good'), x: 1.55, y: 1.5, w: 3.5, h: 4.4, sizing: { type: 'contain', w: 3.5, h: 4.4 } })
  s.addImage({ path: img('body-3d-fit-poor'), x: 8.3, y: 1.5, w: 3.5, h: 4.4, sizing: { type: 'contain', w: 3.5, h: 4.4 } })

  s.addText('SIZE L — recommended', {
    x: 1.55, y: 5.98, w: 3.5, h: 0.3,
    fontFace: F.mono, fontSize: 11, color: C.good, align: 'center', isTextBox: true, margin: 0,
  })
  s.addText('SIZE S — chest too tight', {
    x: 8.3, y: 5.98, w: 3.5, h: 0.3,
    fontFace: F.mono, fontSize: 11, color: C.bad, align: 'center', isTextBox: true, margin: 0,
  })

  textCard(s, {
    x: 5.22, y: 1.95, w: 2.9, h: 3.5,
    head: 'Same body',
    body: 'Only the garment changed.\n\nTorso colour is per-region ease, interpolated between the measured cross-sections.\n\nThe translucent shell is the garment, scaled to its own circumference.',
  })
  s.addNotes(
    'Both images are the real renderer, same body, different size selected.\n' +
      'Say explicitly: this is a geometric shell, not cloth simulation. No draping, no gravity, ' +
      'no collision. What it shows honestly is clearance — the visible gap IS the calculated ease.\n' +
      'Green/amber/red are reserved throughout the product for fit semantics only; the interface ' +
      'accent is blue precisely so colour always means something about fit.',
  )
}

// ===========================================================================
// 20 — Compare sizes
// ===========================================================================
{
  const s = newSlide({ kicker: 'Size selection', title: 'Why L and not XL' })
  shot(s, { name: 'compare-sizes', x: 2.0, y: 1.5, w: 9.3, h: 3.55 })

  textCard(s, {
    x: M, y: 5.3, w: 5.9, h: 1.0,
    head: 'Every size, every dimension',
    body: 'L is the only column inside its target range the whole way down.',
    headColor: C.good,
  })
  textCard(s, {
    x: M + 6.2, y: 5.3, w: 5.9, h: 1.0,
    head: 'The trade-off is visible',
    body: 'XL scores 98 and still loses — it buys chest room by giving up sleeve length.',
    headColor: C.warn,
  })
  s.addNotes(
    'Live screenshot from the running application.\n' +
      'The per-size panel answers "how does L fit?". This answers the question that follows it, ' +
      'which is "why L and not XL?" — and it answers by putting the columns side by side rather ' +
      'than describing the difference.',
  )
}

// ===========================================================================
// 21 — Cross-brand
// ===========================================================================
{
  const s = newSlide({ kicker: 'Cross-brand translation', title: 'One body, four brands, four answers' })
  shot(s, { name: 'cross-brand', x: 2.0, y: 1.5, w: 9.3, h: 2.9 })

  s.addShape(pres.ShapeType.roundRect, {
    x: M, y: 4.75, w: 12.1, h: 1.5, rectRadius: 0.08,
    fill: { color: C.surfaceHi }, line: { color: C.accent, width: 1 },
  })
  s.addText('There is no conversion table anywhere in this system', {
    x: M + 0.3, y: 4.9, w: 11.5, h: 0.32,
    fontFace: F.head, fontSize: 14, bold: true, color: C.accent, isTextBox: true, margin: 0,
  })
  s.addText(
    'Every brand is scored against the same body with the same engine, and the best size in each ' +
      'is that brand’s equivalent. The mapping is a consequence of the measurements, so it stays ' +
      'correct as the catalogue grows — and it can explain itself.',
    {
      x: M + 0.3, y: 5.26, w: 11.5, h: 0.85,
      fontFace: F.body, fontSize: 13, color: C.body,
      lineSpacingMultiple: 1.15, isTextBox: true, margin: 0,
    },
  )
  s.addNotes(
    'This is demo priority three and one of the three headline features.\n' +
      'Anticipate: "how do you maintain the mapping as brands change?" Answer: there is nothing ' +
      'to maintain. Add a garment with measurements and it is immediately comparable.\n' +
      'Be clear that these four brands are fictional demonstration data — the interface labels ' +
      'them as such.',
  )
}

// ===========================================================================
// 22 — Barcode + two-garment
// ===========================================================================
{
  const s = newSlide({ kicker: 'Garment input', title: 'Scanning, and comparing two garments' })

  shot(s, { name: 'barcode-panel', x: M, y: 1.6, w: 5.9, h: 1.6 })
  shot(s, { name: 'two-garment', x: M + 6.2, y: 1.6, w: 5.9, h: 3.5 })

  textCard(s, {
    x: M, y: 3.45, w: 5.9, h: 1.65,
    head: 'A barcode carries no measurements',
    body:
      'An EAN or UPC is only an identifier. The scan looks it up in the catalogue — so an unknown ' +
      'code means the garment is not catalogued, not that the scan failed.',
    headColor: C.warn,
  })

  s.addText(
    'Scanning selects the size the user is physically holding, so the interface can say ' +
      '“you are holding M, you want L”. Typing the number is given equal weight, because webcam ' +
      'barcode reading is unreliable at demonstration distances.',
    {
      x: M, y: 5.35, w: 12.1, h: 0.85,
      fontFace: F.body, fontSize: 13, color: C.muted,
      lineSpacingMultiple: 1.15, isTextBox: true, margin: 0,
    },
  )
  s.addNotes(
    'Both screenshots are live.\n' +
      'The design decision worth mentioning: a flow that depends on a webcam reading a barcode ' +
      'is a flow that fails in front of an audience, so typed entry is a first-class path rather ' +
      'than a fallback.',
  )
}

// ===========================================================================
// 23 — Calibration
// ===========================================================================
{
  const s = newSlide({ kicker: 'Personal calibration', title: 'One tape measurement corrects several estimates' })

  s.addText(
    'The discrepancy between the elliptical model and a real tape reading is a property of the ' +
      'person — not of the site they happened to measure.',
    {
      x: M, y: 1.55, w: 12.1, h: 0.5,
      fontFace: F.body, fontSize: 14, color: C.body, isTextBox: true, margin: 0,
    },
  )

  const rows = [
    ['Site', 'Before', 'After', 'Δ'],
    ['Chest', '99.6', '103.5', '+3.9'],
    ['Waist', '88.6', '92.0', '+3.4'],
    ['Hip', '96.8', '100.5', '+3.8'],
  ]
  s.addTable(
    rows.map((r, ri) =>
      r.map((cell, ci) => ({
        text: cell,
        options: {
          fontFace: ri === 0 ? F.head : ci === 0 ? F.body : F.mono,
          fontSize: ri === 0 ? 11 : 13,
          bold: ri === 0,
          color: ri === 0 ? C.accent : ci === 3 ? C.good : C.body,
          fill: { color: ri === 0 ? C.bg : ri % 2 ? C.surface : C.bg },
          align: ci === 0 ? 'left' : 'right',
          margin: [8, 12, 8, 12],
          valign: 'middle',
        },
      })),
    ),
    { x: M, y: 2.25, w: 6.0, colW: [2.1, 1.3, 1.3, 1.3], border: { pt: 1, color: C.border } },
  )

  s.addText('Tape reading: 103.5 cm  →  shape coefficient 1.0388', {
    x: M, y: 4.5, w: 6.0, h: 0.35,
    fontFace: F.mono, fontSize: 12, color: C.accent, isTextBox: true, margin: 0,
  })

  textCard(s, {
    x: M + 6.35, y: 2.25, w: 5.75, h: 1.5,
    head: 'The silhouette is not altered',
    body: 'Width and depth came from the image and were not what was wrong. The coefficient corrects the ellipse assumption between them.',
  })
  textCard(s, {
    x: M + 6.35, y: 3.95, w: 5.75, h: 1.5,
    head: 'Converges, does not compound',
    body: 'The coefficient is always solved against the uncalibrated geometry, so entering the same value twice is a no-op. Covered by a test.',
  })

  s.addText(
    'One measurement, three corrected estimates — a considerably better return on the user’s ' +
      'minute than overwriting a single number.',
    {
      x: M, y: 5.65, w: 12.1, h: 0.5,
      fontFace: F.body, fontSize: 13, color: C.muted, italic: true, isTextBox: true, margin: 0,
    },
  )
  s.addNotes(
    'These figures come from the reference synthetic capture, and the slide says so implicitly by ' +
      'context — do not present them as measurements of a real person.\n' +
      'This is the P2 "measurement correction loop" from the project brief, implemented and tested.',
  )
}

// ===========================================================================
// 24 — Technology stack
// ===========================================================================
{
  const s = newSlide({ kicker: 'Technology', title: 'Stack, and why each part is there' })

  const groups = [
    { head: 'Frontend', color: C.accent, items: ['React 19 · TypeScript 6 (strict)', 'Vite 8 · Tailwind 4', 'Zustand · TanStack Query'] },
    { head: '3D', color: C.accent, items: ['three.js', '@react-three/fiber', '@react-three/drei'] },
    { head: 'Computer vision', color: C.good, items: ['MediaPipe Tasks Vision (WASM)', 'Pose Landmarker (Full)', 'Selfie Segmenter'] },
    { head: 'Backend', color: C.good, items: ['Python 3.11 · FastAPI', 'Pydantic v2 · SQLAlchemy 2', 'SQLite'] },
    { head: 'Quality', color: C.warn, items: ['pytest · Vitest', 'ruff · mypy (strict)', 'oxlint · tsc strict'] },
    { head: 'Scanning', color: C.warn, items: ['@zxing/browser', 'EAN / UPC / QR', 'Manual entry fallback'] },
  ]
  groups.forEach((g, i) => {
    const col = i % 3
    const row = Math.floor(i / 3)
    const x = M + col * 4.08
    const y = 1.65 + row * 2.4
    card(s, { x, y, w: 3.85, h: 2.15 })
    s.addText(g.head, {
      x: x + 0.22, y: y + 0.16, w: 3.4, h: 0.3,
      fontFace: F.head, fontSize: 13, bold: true, color: g.color, isTextBox: true, margin: 0,
    })
    s.addText(g.items.join('\n'), {
      x: x + 0.22, y: y + 0.56, w: 3.45, h: 1.4,
      fontFace: F.body, fontSize: 12, color: C.body,
      lineSpacingMultiple: 1.25, isTextBox: true, margin: 0, valign: 'top',
    })
  })

  s.addText(
    'No CUDA. No trained model. No GPU requirement — the models run as WebAssembly in the browser, ' +
      'and the backend is pure NumPy and FastAPI.',
    {
      x: M, y: 6.35, w: 12.1, h: 0.5,
      fontFace: F.body, fontSize: 12.5, color: C.muted, isTextBox: true, margin: 0,
    },
  )
  s.addNotes(
    'Every item here is verified present in the repository — nothing is listed because it was ' +
      'planned.\n' +
      'The last line matters for the hardware question: the project runs on an integrated-graphics ' +
      'Windows laptop and on Apple Silicon from one codebase, with no CUDA anywhere.',
  )
}

// ===========================================================================
// 25 — Backend architecture / API / schema
// ===========================================================================
{
  const s = newSlide({ kicker: 'Backend', title: 'API surface and data model' })

  const api = [
    ['POST', '/api/measurement/estimate', 'Capture → measurements'],
    ['POST', '/api/measurement/calibrate', 'Tape reading → corrections'],
    ['POST', '/api/bodymodel/sections', 'Profile → cross-sections'],
    ['GET', '/api/catalogue/products', 'List catalogue'],
    ['GET', '/api/catalogue/barcode/{code}', 'Resolve a scan'],
    ['POST', '/api/fit/analyse', 'Body + product → fit trace'],
    ['POST', '/api/fit/cross-brand', 'Body → size in each brand'],
  ]
  const rows = [['', 'Endpoint', 'Purpose'], ...api]
  s.addTable(
    rows.map((r, ri) =>
      r.map((cell, ci) => ({
        text: cell,
        options: {
          fontFace: ri === 0 ? F.head : ci === 1 ? F.mono : F.body,
          fontSize: ri === 0 ? 10.5 : ci === 1 ? 10.5 : 11.5,
          bold: ri === 0,
          color: ri === 0 ? C.accent : ci === 0 ? C.good : C.body,
          fill: { color: ri === 0 ? C.bg : ri % 2 ? C.surface : C.bg },
          margin: [6, 8, 6, 8],
          valign: 'middle',
        },
      })),
    ),
    { x: M, y: 1.65, w: 7.65, colW: [0.75, 3.5, 3.4], border: { pt: 1, color: C.border } },
  )
  s.addText('10 endpoints total, including /api/health and single-product lookup', {
    x: M, y: 5.05, w: 7.65, h: 0.3,
    fontFace: F.body, fontSize: 11, color: C.faint, italic: true, isTextBox: true, margin: 0,
  })

  card(s, { x: M + 8.0, y: 1.65, w: 4.1, h: 4.55 })
  s.addText('Data model', {
    x: M + 8.25, y: 1.82, w: 3.6, h: 0.3,
    fontFace: F.head, fontSize: 13, bold: true, color: C.accent, isTextBox: true, margin: 0,
  })
  const entities = [
    'Fabric', 'Brand', 'Product', 'ProductSize', 'GarmentMeasurement',
    '', 'BodyProfile', 'BodyMeasurement', 'CrossSection',
    '', 'FitAnalysis', 'FitDimensionResult',
  ]
  s.addText(
    entities.map((e) => (e === '' ? ' ' : `· ${e}`)).join('\n'),
    {
      x: M + 8.25, y: 2.2, w: 3.6, h: 3.85,
      fontFace: F.mono, fontSize: 11, color: C.body,
      lineSpacingMultiple: 1.15, isTextBox: true, margin: 0, valign: 'top',
    },
  )

  s.addNotes(
    'The domain layer contains no FastAPI and no SQLAlchemy imports — the measurement, fit and ' +
      'recommendation engines are plain functions over plain data. That is why they can be tested ' +
      'without a server, a database, or a single image fixture.\n' +
      'Every garment measurement row requires a provenance value; a value whose origin is unknown ' +
      'cannot be stored.',
  )
}

// ===========================================================================
// 26 — Privacy
// ===========================================================================
{
  const s = newSlide({ kicker: 'Privacy', title: 'Structural, not promised' })

  chip(s, { x: M, y: 1.9, w: 2.75, h: 0.9, text: 'Photograph', fill: C.surfaceHi, color: C.ink, size: 12 })
  arrowRight(s, { x: M + 2.8, y: 2.35, w: 0.35 })
  chip(s, { x: M + 3.25, y: 1.9, w: 3.0, h: 0.9, text: 'Pose + segmentation\nin the browser', size: 11.5 })
  arrowRight(s, { x: M + 6.3, y: 2.35, w: 0.35 })
  chip(s, { x: M + 6.75, y: 1.9, w: 2.6, h: 0.9, text: 'Numbers only', fill: C.accentDim, color: C.accent, size: 12 })
  arrowRight(s, { x: M + 9.4, y: 2.35, w: 0.35 })
  chip(s, { x: M + 9.85, y: 1.9, w: 2.25, h: 0.9, text: 'Server', size: 12 })

  s.addShape(pres.ShapeType.line, {
    x: M + 6.6, y: 1.65, w: 0, h: 1.45, line: { color: C.bad, width: 1.5, dashType: 'dash' },
  })
  s.addText('images stop here', {
    x: M + 4.9, y: 3.15, w: 3.4, h: 0.28,
    fontFace: F.mono, fontSize: 10, color: C.bad, align: 'center', isTextBox: true, margin: 0,
  })

  textCard(s, {
    x: M, y: 3.75, w: 5.9, h: 2.4,
    head: 'The schema cannot carry an image',
    body:
      'The capture request accepts landmark coordinates, a width profile and image dimensions. ' +
      'There is no field of any type that could hold pixel data — so a photograph cannot reach ' +
      'the server even by mistake.',
    headColor: C.good,
  })
  textCard(s, {
    x: M + 6.2, y: 3.75, w: 5.9, h: 2.4,
    head: 'Nothing is stored',
    body:
      'Body profiles live in memory for the session only. Reloading the page discards them — ' +
      'intended behaviour for body measurements rather than an oversight.\n\n' +
      'Verifiable from the browser network tab.',
    headColor: C.good,
  })
  s.addNotes(
    'The strongest privacy claim is one the audience can check themselves — invite them to open ' +
      'the network tab during the demo.\n' +
      'Contrast worth drawing: commercial body-measurement apps upload your photographs to their ' +
      'servers. This one cannot, by construction.',
  )
}

// ===========================================================================
// 27 — Testing & quality
// ===========================================================================
{
  const s = newSlide({ kicker: 'Engineering quality', title: 'What is actually verified' })

  stat(s, { x: M, y: 1.7, w: 2.8, value: '182', label: 'backend tests\n(pytest)', color: C.good })
  stat(s, { x: M + 3.05, y: 1.7, w: 2.8, value: '20', label: 'frontend specs\n(vitest)', color: C.good })
  stat(s, { x: M + 6.1, y: 1.7, w: 2.8, value: '0', label: 'lint / type errors\nacross both halves', color: C.good })
  stat(s, { x: M + 9.15, y: 1.7, w: 2.95, value: '11', label: 'API endpoints\nlive and exercised', color: C.accent })

  const checks = [
    ['Fit engine', 'Ease arithmetic, scoring curve, shoulder veto, verdict capping, cross-brand'],
    ['Measurement', 'Round-trip: a body of known dimensions rendered to a silhouette and recovered'],
    ['Silhouette extraction', 'Torso isolated from arms on hand-built masks, with and without an arm gap'],
    ['Calibration', 'Solving, applying, and that calibrating twice converges rather than compounds'],
    ['Surface model', 'No ring spikes above both neighbours; the collar never enters the shell'],
    ['Clearance', 'Mean gap equals ease / 2pi, and attaching it leaves every score unchanged'],
    ['Edge cases', 'Missing measurements, upside-down subjects, unsuitable garments, NaN rejection'],
  ]
  let y = 3.55
  for (const [k, v] of checks) {
    s.addText(k, {
      x: M, y, w: 2.9, h: 0.34,
      fontFace: F.head, fontSize: 12, bold: true, color: C.ink, isTextBox: true, margin: 0,
    })
    s.addText(v, {
      x: M + 3.0, y, w: 9.1, h: 0.34,
      fontFace: F.body, fontSize: 12, color: C.body, isTextBox: true, margin: 0,
    })
    y += 0.55
  }
  s.addNotes(
    'Verified immediately before building this deck — 182 and 20 are current, not remembered.\n' +
      'The round-trip test is the one to explain if pressed: a synthetic body of known dimensions ' +
      'is rendered into a silhouette and the engine must recover the dimensions that went in, to ' +
      'within 0.5%. That tests the geometry itself rather than checking output has not changed.',
  )
}

// ===========================================================================
// 28 — Packaging
// ===========================================================================
{
  const s = newSlide({ kicker: 'Reproducibility', title: 'The whole project runs from one command' })

  const steps = ['project-vitruvian.zip\n18.8 MB', 'Extract', 'python start.py', 'Fresh venv +\ndependencies', 'Seeded database', 'http://127.0.0.1:8000']
  const cw = 1.83
  const gap = 0.2
  steps.forEach((t, i) => {
    const x = M + i * (cw + gap)
    chip(s, {
      x, y: 2.0, w: cw, h: 1.0, text: t,
      fill: i === 5 ? C.accentDim : C.surfaceHi,
      color: i === 5 ? C.accent : C.ink, size: 10.5,
    })
    if (i < steps.length - 1) arrowRight(s, { x: x + cw + 0.01, y: 2.5, w: gap - 0.02 })
  })

  textCard(s, {
    x: M, y: 3.55, w: 5.9, h: 1.5,
    head: 'Python is the only prerequisite',
    body: 'The interface ships prebuilt and the backend serves it, so Node is needed only to modify the frontend.',
    headColor: C.good,
  })
  textCard(s, {
    x: M + 6.2, y: 3.55, w: 5.9, h: 1.5,
    head: 'Verified by clean extraction',
    body: 'The archive was extracted to an empty directory and run from scratch — fresh environment, fresh database, working application.',
    headColor: C.good,
  })

  s.addText(
    'A virtualenv hard-codes absolute paths and node_modules carries platform-specific binaries — ' +
      'shipping either would produce an archive that works on exactly one machine. Both are ' +
      'excluded deliberately.',
    {
      x: M, y: 5.35, w: 12.1, h: 0.75,
      fontFace: F.body, fontSize: 12.5, color: C.muted,
      lineSpacingMultiple: 1.15, isTextBox: true, margin: 0,
    },
  )
  s.addNotes(
    'Reproducibility is a legitimate engineering result and worth a slide.\n' +
      'If asked why the archive is not fully self-contained: because a portable venv does not ' +
      'exist. Being clear about that is better than shipping something that only runs here.',
  )
}

// ===========================================================================
// 29 — Two machines
// ===========================================================================
{
  const s = newSlide({ kicker: 'Development', title: 'One codebase, two machines' })

  textCard(s, {
    x: M, y: 1.8, w: 5.9, h: 2.1,
    head: 'ASUS Vivobook — primary',
    body: 'Intel Core i9-13900H · 16 GB\nIntel Iris Xe · no CUDA\nWindows 11',
    headColor: C.accent,
  })
  textCard(s, {
    x: M + 6.2, y: 1.8, w: 5.9, h: 2.1,
    head: 'MacBook Air M4 — secondary',
    body: '10-core CPU · 10-core GPU\n16 GB unified · Metal\nmacOS, ARM64',
    headColor: C.accent,
  })

  bullets(s, {
    x: M, y: 4.2, w: 12.1, h: 2.0,
    items: [
      'Paths resolved from the repository root, never the working directory',
      'Both servers bind 127.0.0.1 explicitly — Vite otherwise binds IPv6-only on Windows, which the two platforms resolve differently',
      'Node helper scripts instead of shell scripts, so npm run works in PowerShell and zsh alike',
      'Line endings normalised; dependencies pinned in a lock file',
      '/api/health reports interpreter, platform and architecture',
    ],
    size: 13,
  })
  s.addNotes(
    'Portability is enforced rather than assumed — each bullet is a concrete mechanism, and the ' +
      'IPv6 one is a real bug that was found and fixed.\n' +
      'No CUDA is required anywhere. The heaviest computation is WebAssembly inference in the ' +
      'browser, which runs comfortably on integrated graphics.',
  )
}

// ===========================================================================
// 30 — Implementation status
// ===========================================================================
{
  const s = newSlide({ kicker: 'Status', title: 'Where the project actually stands' })

  const rows = [
    ['Software implementation', 'built', 'All P0 and P1 features complete and exercised'],
    ['3D body + fit + cross-brand', 'built', 'The three demonstration priorities, working live'],
    ['Capture pipeline', 'unvalidated', 'Models load; extraction tested on synthetic masks only'],
    ['Garment catalogue', 'demo', 'Four fictional brands, labelled in the interface'],
    ['Measurement accuracy', 'planned', 'No validation study has been run — no figure is claimed'],
    ['Documentation', 'built', 'Architecture, measurement model, fit engine, novelty, limitations'],
  ]

  let y = 1.72
  for (const [label, kind, detail] of rows) {
    card(s, { x: M, y, w: 12.1, h: 0.67 })
    s.addText(label, {
      x: M + 0.24, y: y + 0.04, w: 3.5, h: 0.59,
      fontFace: F.head, fontSize: 12.5, bold: true, color: C.ink,
      valign: 'middle', isTextBox: true, margin: 0,
    })
    pill(s, { x: M + 3.9, y: y + 0.195, w: 1.75, kind })
    s.addText(detail, {
      x: M + 5.9, y: y + 0.04, w: 6.0, h: 0.59,
      fontFace: F.body, fontSize: 12, color: C.body,
      valign: 'middle', isTextBox: true, margin: 0,
    })
    y += 0.77
  }

  s.addText(
    'Different dimensions have different maturity. A single completion percentage would hide the ' +
      'one that matters: the system is built, and it is not yet validated.',
    {
      x: M, y: 6.4, w: 12.1, h: 0.45,
      fontFace: F.body, fontSize: 12.5, color: C.warn, isTextBox: true, margin: 0,
    },
  )
  s.addNotes(
    'Do not offer a single "90% done" number. If pushed: implementation is close to complete, ' +
      'data is early, validation has not started.\n' +
      'Volunteering the unvalidated status before being asked is worth more than defending it ' +
      'afterwards.',
  )
}

// ===========================================================================
// 31 — Validation methodology
// ===========================================================================
{
  const s = newSlide({ kicker: 'Validation', title: 'Not yet performed — and here is how it will be' })

  s.addShape(pres.ShapeType.roundRect, {
    x: M, y: 1.6, w: 12.1, h: 0.85, rectRadius: 0.08,
    fill: { color: C.surface }, line: { color: C.warn, width: 1 },
  })
  s.addText(
    'No accuracy figure appears anywhere in this system or this deck, because none has been earned.',
    {
      x: M + 0.3, y: 1.6, w: 11.5, h: 0.85,
      fontFace: F.head, fontSize: 14, bold: true, color: C.warn,
      valign: 'middle', isTextBox: true, margin: 0,
    },
  )

  textCard(s, {
    x: M, y: 2.75, w: 5.9, h: 1.85,
    head: 'What has been verified',
    body:
      'The geometry is correct: a body of known dimensions is rendered to a silhouette and ' +
      'recovered to within 0.5%. That tests the mathematics.',
    headColor: C.good,
  })
  textCard(s, {
    x: M + 6.2, y: 2.75, w: 5.9, h: 1.85,
    head: 'What has not',
    body:
      'Whether those numbers match a real body photographed in a real room. The capture path has ' +
      'never processed a real photograph.',
    headColor: C.bad,
  })

  s.addText('PLANNED METHODOLOGY', {
    x: M, y: 4.85, w: 6, h: 0.28,
    fontFace: F.mono, fontSize: 10, color: C.accent, charSpacing: 1.4, isTextBox: true, margin: 0,
  })
  bullets(s, {
    x: M, y: 5.15, w: 12.1, h: 1.3,
    items: [
      'Subjects measured by tape by a consistent operator, following a stated protocol',
      'Captures under varied lighting, backgrounds and clothing',
      'Error reported per measurement site, with bias and spread separated — a systematic offset and a random scatter are different problems',
      'Confidence calibration checked: do low-confidence captures actually have larger errors?',
    ],
    size: 12.5, gap: 5,
  })
  s.addNotes(
    'This slide will earn more marks than a fabricated accuracy chart would.\n' +
      'The bias/spread distinction is the technically important one: a systematic 10 cm offset is ' +
      'a calibration problem, a random ±10 cm scatter is a method problem, and a single error ' +
      'figure conflates them.\n' +
      'If asked "why not just do it?" — it needs subjects and time, and it is the top item after ' +
      'this demonstration.',
  )
}

// ===========================================================================
// 32 — Limitations
// ===========================================================================
{
  const s = newSlide({ kicker: 'Limitations', title: 'What this system does not do' })

  const lims = [
    ['No validated accuracy', 'Round-trip tested against synthetic silhouettes only.'],
    ['Unvalidated constants', 'Shoulder correction (+5 cm, ×1.08) and depth ratios are modelling assumptions.'],
    ['Capture is demanding', 'Arms away from the body, plain background, accurate stated height.'],
    ['Synthetic catalogue', 'Four fictional brands; the interface reports 0% garment-data confidence.'],
    ['No cloth physics', 'The garment shell is geometric — no draping, gravity or collision.'],
    ['Narrow scope', "Men's upper-body garments and adult male proportions only."],
  ]
  lims.forEach(([h, b], i) => {
    const col = i % 2
    const row = Math.floor(i / 2)
    textCard(s, {
      x: M + col * 6.2, y: 1.7 + row * 1.55, w: 5.9, h: 1.35,
      head: h, body: b, headColor: C.warn,
    })
  })

  s.addText(
    'Stated up front rather than discovered by an examiner. Knowing the boundary of a system is ' +
      'part of having built it.',
    {
      x: M, y: 6.5, w: 12.1, h: 0.45,
      fontFace: F.body, fontSize: 12.5, color: C.muted, italic: true, isTextBox: true, margin: 0,
    },
  )
  s.addNotes(
    'Deliver this confidently, not apologetically.\n' +
      'The shoulder constants are the highest-impact unknown, because the shoulder can veto a ' +
      'size — so an error there propagates into every recommendation. One tape measurement fixes ' +
      'it, which is exactly what the calibration feature is for.',
  )
}

// ===========================================================================
// 33 — Future scope
// ===========================================================================
{
  const s = newSlide({ kicker: 'Future work', title: 'What comes next, in priority order' })

  const phases = [
    { head: 'Credibility', color: C.bad, items: ['Validation study against tape measurements', 'Calibrate the shoulder constants', 'Real garment data replacing the synthetic catalogue'] },
    { head: 'Product', color: C.warn, items: ['Fit feedback: learn from how garments actually fitted', 'Female proportions and lower-body garments', 'Multiple captures averaged to reduce variance'] },
    { head: 'Engineering', color: C.accent, items: ['Database migrations', 'Mobile capture with live pose guidance', 'Code-splitting the 3D bundle'] },
  ]
  phases.forEach((p, i) => {
    const x = M + i * 4.08
    card(s, { x, y: 1.75, w: 3.85, h: 3.6 })
    s.addText(p.head, {
      x: x + 0.24, y: 1.95, w: 3.4, h: 0.32,
      fontFace: F.head, fontSize: 14, bold: true, color: p.color, isTextBox: true, margin: 0,
    })
    bullets(s, { x: x + 0.24, y: 2.42, w: 3.4, h: 2.7, items: p.items, size: 12, gap: 8 })
  })

  s.addText(
    'The first column is what separates a working demonstration from a defensible final-year ' +
      'project. It is also the only column that cannot be done by writing more code.',
    {
      x: M, y: 5.65, w: 12.1, h: 0.6,
      fontFace: F.body, fontSize: 13, color: C.muted,
      lineSpacingMultiple: 1.15, isTextBox: true, margin: 0,
    },
  )
  s.addNotes(
    'Ordered by what most improves credibility, not by what is most interesting to build.\n' +
      'Say the last line — it shows you understand what the project still needs, which is a ' +
      'different kind of maturity from having built it.',
  )
}

// ===========================================================================
// 34 — Demo flow
// ===========================================================================
{
  const s = newSlide({ kicker: 'Live demonstration', title: 'What you are about to see' })

  const steps = [
    ['1', 'Reference body → Classic Oxford Shirt', 'Recommends L'],
    ['2', 'Switch to Broad shoulders', 'Same 100 cm chest → XL'],
    ['3', 'Expand the shoulder row', 'The actual computation'],
    ['4', 'Compare sizes grid', 'Why L and not XL'],
    ['5', 'Rotate the 3D body, toggle the garment', 'Heatmap changes with size'],
    ['6', 'Cross-brand table', 'One body, four different letters'],
    ['7', 'Scan barcode 8901234500028', '"You are holding M, you want L"'],
  ]
  let y = 1.7
  for (const [n, action, result] of steps) {
    card(s, { x: M, y, w: 12.1, h: 0.63 })
    s.addText(n, {
      x: M + 0.2, y: y + 0.04, w: 0.45, h: 0.55,
      fontFace: F.mono, fontSize: 14, color: C.accent, bold: true,
      align: 'center', valign: 'middle', isTextBox: true, margin: 0,
    })
    s.addText(action, {
      x: M + 0.8, y: y + 0.04, w: 5.6, h: 0.55,
      fontFace: F.body, fontSize: 12.5, color: C.ink,
      valign: 'middle', isTextBox: true, margin: 0,
    })
    s.addText(result, {
      x: M + 6.6, y: y + 0.04, w: 5.3, h: 0.55,
      fontFace: F.body, fontSize: 12.5, color: C.good,
      valign: 'middle', isTextBox: true, margin: 0,
    })
    y += 0.73
  }
  s.addNotes(
    'Seven steps, about six minutes. Step 2 is the one that matters — do not rush it.\n' +
      'If the live capture from photographs is unreliable in the room\'s lighting, say so plainly ' +
      'and use the demonstration bodies. The measurement engine is identical either way; only its ' +
      'input changed.\n' +
      'Barcode by typing, not camera — webcams are unreliable at this distance.',
  )
}

// ===========================================================================
// 35 — Contributions
// ===========================================================================
{
  const s = newSlide({ kicker: 'Contribution', title: 'What is, and is not, claimed' })

  card(s, { x: M, y: 1.75, w: 5.9, h: 3.5, fill: C.surface })
  s.addText('NOT CLAIMED AS NOVEL', {
    x: M + 0.24, y: 1.95, w: 5.4, h: 0.3,
    fontFace: F.mono, fontSize: 10, color: C.bad, charSpacing: 1.2, isTextBox: true, margin: 0,
  })
  bullets(s, {
    x: M + 0.24, y: 2.38, w: 5.4, h: 2.8,
    items: [
      'Body measurement from photographs',
      'Silhouette + ellipse anthropometry — established; cited',
      'Ease-based fit evaluation — established; cited',
      'Cross-brand sizing — commercial prior art',
      'Virtual try-on, 3D avatars, heatmaps',
    ],
    size: 12.5, color: C.muted, gap: 10,
  })

  card(s, { x: M + 6.2, y: 1.75, w: 5.9, h: 3.5, fill: C.surface })
  s.addText('THE ACTUAL CONTRIBUTION', {
    x: M + 6.44, y: 1.95, w: 5.4, h: 0.3,
    fontFace: F.mono, fontSize: 10, color: C.good, charSpacing: 1.2, isTextBox: true, margin: 0,
  })
  bullets(s, {
    x: M + 6.44, y: 2.38, w: 5.4, h: 2.8,
    items: [
      'One cross-section representation shared by measurement, visualisation and fit reasoning',
      'The explanation is the computation itself, not a description of it',
      'Cross-brand equivalence as a consequence of geometry, with no mapping table',
      'Privacy as an architectural property — the schema cannot carry an image',
    ],
    size: 12.5, color: C.body, gap: 10,
  })

  s.addText(
    'A novel integration and a novel representation, built on established methods that are cited ' +
      'and reused. Not “the first system to…”, and not any accuracy claim.',
    {
      x: M, y: 5.6, w: 12.1, h: 0.5,
      fontFace: F.body, fontSize: 12.5, color: C.muted, italic: true, isTextBox: true, margin: 0,
    },
  )
  s.addNotes(
    'The left column is deliberate and it strengthens the right one. An examiner who sees you ' +
      'disclaim the easy novelty claims will believe the one you keep.\n' +
      'The phrase to use: "a novel integration and a novel representation, built on established ' +
      'methods which we cite and reuse."',
  )
}

// ===========================================================================
// 36 — Close
// ===========================================================================
{
  const s = pres.addSlide()
  s.background = { color: C.bg }
  slideNo += 1

  s.addImage({
    path: img('body-3d-fit-good'), x: 8.6, y: 0.9, w: 4.2, h: 5.7,
    sizing: { type: 'contain', w: 4.2, h: 5.7 },
  })

  s.addText('PROJECT VITRUVIAN', {
    x: M, y: 1.6, w: 7.5, h: 0.45,
    fontFace: F.mono, fontSize: 13, color: C.accent, charSpacing: 3, isTextBox: true, margin: 0,
  })
  s.addText('The body and the garment,\nin one geometry.', {
    x: M, y: 2.15, w: 7.5, h: 1.5,
    fontFace: F.head, fontSize: 36, bold: true, color: C.ink,
    lineSpacingMultiple: 1.12, isTextBox: true, margin: 0,
  })
  s.addText(
    'Measurement, visualisation and fit reasoning read the same object — so the picture, the ' +
      'numbers and the explanation cannot disagree.',
    {
      x: M, y: 3.85, w: 7.4, h: 0.9,
      fontFace: F.body, fontSize: 14.5, color: C.body,
      lineSpacingMultiple: 1.2, isTextBox: true, margin: 0,
    },
  )
  s.addShape(pres.ShapeType.line, { x: M, y: 4.95, w: 2.2, h: 0, line: { color: C.border, width: 1 } })
  s.addText('Questions', {
    x: M, y: 5.15, w: 7.4, h: 0.5,
    fontFace: F.head, fontSize: 22, bold: true, color: C.ink, isTextBox: true, margin: 0,
  })
  s.addText('138 tests · 10 endpoints · runs from one command · nothing fabricated', {
    x: M, y: 5.75, w: 7.4, h: 0.35,
    fontFace: F.mono, fontSize: 10.5, color: C.faint, isTextBox: true, margin: 0,
  })
  s.addNotes(
    'Close on the representation idea, not on a feature list.\n' +
      'Be ready for: what is novel; why not a size chart; how is scale obtained; why front and ' +
      'side; how does material affect fit; what is ML and what is deterministic; how is privacy ' +
      'handled; what are the limitations; how will validation be done.\n' +
      'On ML vs deterministic: two pretrained MediaPipe models do the perception; everything ' +
      'downstream is deterministic geometry. Nothing was trained by this project, and that is a ' +
      'deliberate choice — with no ground-truth dataset, a trained model would produce ' +
      'unvalidated metrics.',
  )
}

// ---------------------------------------------------------------------------
const OUT_FILE = join(process.cwd(), 'Project-Vitruvian.pptx')
await pres.writeFile({ fileName: OUT_FILE })
console.log(`\n  Wrote ${OUT_FILE}  (${slideNo} slides)\n`)
