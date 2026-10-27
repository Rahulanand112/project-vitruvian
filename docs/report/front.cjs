/**
 * Front matter: title page, declaration, certificate, acknowledgements,
 * contents, the lists of figures, tables, abbreviations and symbols, and the
 * abstract.
 *
 * Page numbers in the three listings come from docs/report/pages.json, which
 * is measured from the built document by pagenumbers.ps1 rather than guessed.
 */
const { AlignmentType, Paragraph } = require('docx')
const L = require('./lib.cjs')
const PAGES = require('./pages.json')
const { run, p, centre, blank, pageBreak, frontHeading, layoutTable, tocTable } = L

const TITLE = 'AI POWERED UNIVERSAL GARMENT FIT INTELLIGENCE PLATFORM'
const TITLE_SENTENCE = 'AI Powered Universal Garment Fit Intelligence Platform'

// Sorted by register number, as the template asks.
const TEAM = [
  { reg: '23BCE0262', name: 'VISHNU VARDHAN BODDU', proper: 'Vishnu Vardhan Boddu' },
  { reg: '23BCE0912', name: 'BHEEMAVARAPU RAHUL ANAND', proper: 'Bheemavarapu Rahul Anand' },
  { reg: '23BCE0915', name: 'VEEKSHITH GALI', proper: 'Veekshith Gali' },
]

const GUIDE = 'Dr. ANNY LEEMA A'
const GUIDE_PROPER = 'Dr. Anny Leema A'
const GUIDE_TITLE = 'Associate Professor Grade 1, Department of Database Systems'
const GUIDE_ID = '15698'
const DEAN = 'Dr. Jaisankar N'
const PROGRAMME = 'Computer Science and Engineering'
const SEMESTER = 'Fall Semester 2026-27'
const MONTH = 'October 2026'

/* ------------------------------------------------------------------ */

function titlePage() {
  return [
    centre('B.Tech. BCSE497J - Project-I', { bold: true, size: 28, after: 240 }),
    ...blank(1),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { line: L.ONE_5, after: 300 },
      children: [run(TITLE, { bold: true, size: 36 })],
    }),
    ...blank(1),
    centre('Submitted in partial fulfillment of the requirements for the degree of'),
    ...blank(1),
    centre('Bachelor of Technology', { bold: true, size: 28 }),
    centre('in'),
    centre(PROGRAMME, { bold: true, size: 28 }),
    ...blank(1),
    centre('by'),
    ...blank(1),
    layoutTable(
      TEAM.map((t) => [t.reg, t.name]),
      [0.32, 0.68],
      { align: AlignmentType.LEFT, size: 28 },
    ),
    ...blank(2),
    centre('Under the Supervision of', { bold: true, size: 28 }),
    ...blank(1),
    centre(GUIDE, { bold: true, size: 28 }),
    centre(GUIDE_TITLE),
    centre('School of Computer Science and Engineering (SCOPE)'),
    centre('Vellore Institute of Technology, Vellore'),
    ...blank(3),
    centre(MONTH, { bold: true }),
    pageBreak(),
  ]
}

function declaration() {
  return [
    frontHeading('DECLARATION'),
    ...blank(1),
    p(
      'We hereby declare that the project entitled "' +
        TITLE_SENTENCE +
        '" submitted by us, for the award of the degree of Bachelor of Technology in ' +
        PROGRAMME +
        ' to VIT, is a record of bonafide work carried out by us under the supervision of ' +
        GUIDE_PROPER +
        '.',
      { line: L.ONE_5 },
    ),
    p(
      'We further declare that the work reported in this project has not been submitted and will not be submitted, either in part or in full, for the award of any other degree or diploma in this institute or any other institute or university.',
      { line: L.ONE_5 },
    ),
    ...blank(5),
    p('Place : Vellore', { align: AlignmentType.LEFT, after: 80 }),
    p('Date   :', { align: AlignmentType.LEFT, after: 500 }),
    ...blank(2),
    new Paragraph({
      alignment: AlignmentType.RIGHT,
      spacing: { after: 160 },
      children: [run('Signature of the Candidates', { bold: true })],
    }),
    ...TEAM.map(
      (t) =>
        new Paragraph({
          alignment: AlignmentType.RIGHT,
          spacing: { after: 80, line: L.ONE_5 },
          children: [run(t.proper + ' (' + t.reg + ')')],
        }),
    ),
    pageBreak(),
  ]
}

function certificate() {
  const names =
    TEAM.slice(0, -1)
      .map((t) => t.proper + ' (' + t.reg + ')')
      .join(', ') +
    ' and ' +
    TEAM[TEAM.length - 1].proper +
    ' (' +
    TEAM[TEAM.length - 1].reg +
    ')'

  return [
    frontHeading('CERTIFICATE'),
    ...blank(1),
    p(
      'This is to certify that the project entitled "' +
        TITLE_SENTENCE +
        '" submitted by ' +
        names +
        ', School of Computer Science and Engineering, VIT, for the award of the degree of Bachelor of Technology in ' +
        PROGRAMME +
        ', is a record of bonafide work carried out by them under my supervision during ' +
        SEMESTER +
        ', as per the VIT code of academic and research ethics.',
      { line: L.ONE_5 },
    ),
    p(
      'The contents of this report have not been submitted and will not be submitted either in part or in full, for the award of any other degree or diploma in this institute or any other institute or university. The project fulfills the requirements and regulations of the University and in my opinion meets the necessary standards for submission.',
      { line: L.ONE_5 },
    ),
    ...blank(3),
    p('Place : Vellore', { align: AlignmentType.LEFT, after: 80 }),
    p('Date   :', { align: AlignmentType.LEFT, after: 400 }),
    new Paragraph({
      alignment: AlignmentType.RIGHT,
      spacing: { after: 60 },
      children: [run('Signature of the Guide', { bold: true })],
    }),
    new Paragraph({
      alignment: AlignmentType.RIGHT,
      spacing: { after: 40 },
      children: [run(GUIDE_PROPER, { bold: true })],
    }),
    new Paragraph({
      alignment: AlignmentType.RIGHT,
      spacing: { after: 40 },
      children: [run(GUIDE_TITLE.split(', ')[0])],
    }),
    new Paragraph({
      alignment: AlignmentType.RIGHT,
      spacing: { after: 560 },
      children: [run('Employee ID: ' + GUIDE_ID)],
    }),
    ...blank(2),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 560 },
      children: [run('Examiner(s)', { bold: true })],
    }),
    ...blank(2),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 40 },
      children: [run('Head of the Department', { bold: true })],
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [run('B.Tech. ' + PROGRAMME)],
    }),
    pageBreak(),
  ]
}

function acknowledgements() {
  return [
    frontHeading('ACKNOWLEDGEMENTS'),
    ...blank(1),
    p(
      'We are grateful to the management of Vellore Institute of Technology for giving us the opportunity, the facilities and the freedom to take on a project of our own choosing. The way the university encourages students to build real systems rather than only study them made this work possible.',
      { line: L.ONE_5 },
    ),
    p(
      'We thank ' +
        DEAN +
        ', Dean of the School of Computer Science and Engineering (SCOPE), for his support and for the academic environment he has built in the school, where students are encouraged to attempt difficult problems and to think carefully about them.',
      { line: L.ONE_5 },
    ),
    p(
      'We thank the Head of the Department for the guidance and encouragement given to us throughout the programme, and for the reviews and feedback that kept the project on track.',
      { line: L.ONE_5 },
    ),
    p(
      'We are especially thankful to our guide, ' +
        GUIDE_PROPER +
        ', for her patient mentoring and honest feedback at every stage of the project. Her questions pushed us to justify our design decisions instead of simply making them, and her encouragement to be clear about what our system does and does not know shaped this report as much as the software.',
      { line: L.ONE_5 },
    ),
    p(
      'We also thank the open-source communities behind MediaPipe, FastAPI, React, three.js and the many other tools this project depends on, and our families and friends, who patiently stood in front of cameras, tried on shirts and listened to more about shoulder seams than anyone should have to.',
      { line: L.ONE_5 },
    ),
    ...blank(3),
    ...TEAM.map(
      (t) =>
        new Paragraph({
          alignment: AlignmentType.RIGHT,
          spacing: { after: 80, line: L.ONE_5 },
          children: [run(t.proper + ' (' + t.reg + ')', { bold: true })],
        }),
    ),
    pageBreak(),
  ]
}

/* ------------------------------------------------------------------ */

const S = PAGES.sections
const CONTENTS = [
  ['', 'Abstract', PAGES.front.ABSTRACT, true],
  ['1.', 'INTRODUCTION', S['1'], true],
  ['', '      1.1 Background', S['1.1'], false],
  ['', '      1.2 Motivations', S['1.2'], false],
  ['', '      1.3 Scope of the Project', S['1.3'], false],
  ['2.', 'PROJECT DESCRIPTION AND GOALS', S['2'], true],
  ['', '      2.1 Literature Review', S['2.1'], false],
  ['', '            2.1.1 Size Recommendation from Purchase Behaviour', S['2.1.1'], false],
  ['', '            2.1.2 Body Measurement from Images', S['2.1.2'], false],
  ['', '            2.1.3 Pose Estimation and Parametric Body Models', S['2.1.3'], false],
  ['', '            2.1.4 Virtual Try-On', S['2.1.4'], false],
  ['', '            2.1.5 Garment Ease and Interpretable Fit', S['2.1.5'], false],
  ['', '      2.2 Research Gap', S['2.2'], false],
  ['', '      2.3 Objectives', S['2.3'], false],
  ['', '      2.4 Problem Statement', S['2.4'], false],
  ['', '      2.5 Project Plan', S['2.5'], false],
  ['3.', 'TECHNICAL SPECIFICATION', S['3'], true],
  ['', '      3.1 Requirements', S['3.1'], false],
  ['', '            3.1.1 Functional Requirements', S['3.1.1'], false],
  ['', '            3.1.2 Non-Functional Requirements', S['3.1.2'], false],
  ['', '      3.2 Feasibility Study', S['3.2'], false],
  ['', '            3.2.1 Technical Feasibility', S['3.2.1'], false],
  ['', '            3.2.2 Economic Feasibility', S['3.2.2'], false],
  ['', '            3.2.3 Social Feasibility', S['3.2.3'], false],
  ['', '      3.3 System Specification', S['3.3'], false],
  ['', '            3.3.1 Hardware Specification', S['3.3.1'], false],
  ['', '            3.3.2 Software Specification', S['3.3.2'], false],
  ['4.', 'DESIGN APPROACH AND DETAILS', S['4'], true],
  ['', '      4.1 System Architecture', S['4.1'], false],
  ['', '      4.2 Design', S['4.2'], false],
  ['', '            4.2.1 Data Flow Diagram', S['4.2.1'], false],
  ['', '            4.2.2 Use Case Diagram', S['4.2.2'], false],
  ['', '            4.2.3 Class Diagram', S['4.2.3'], false],
  ['', '            4.2.4 Sequence Diagram', S['4.2.4'], false],
  ['5.', 'METHODOLOGY AND TESTING', S['5'], true],
  ['', '      5.1 Module Description', S['5.1'], false],
  ['', '            5.1.1 Onboarding and Profile Module', S['5.1.1'], false],
  ['', '            5.1.2 Browser Capture Module', S['5.1.2'], false],
  ['', '            5.1.3 Measurement Engine', S['5.1.3'], false],
  ['', '            5.1.4 Cross-Section Body Model', S['5.1.4'], false],
  ['', '            5.1.5 Garment Shell and Material Model', S['5.1.5'], false],
  ['', '            5.1.6 Fit Engine', S['5.1.6'], false],
  ['', '            5.1.7 Heatmap Classifier', S['5.1.7'], false],
  ['', '            5.1.8 Recommendation, Cross-Brand Translation and Garment Comparison', S['5.1.8'], false],
  ['', '            5.1.9 Ideal Garment Measurements', S['5.1.9'], false],
  ['', '            5.1.10 Catalogue Generation', S['5.1.10'], false],
  ['', '      5.2 Testing', S['5.2'], false],
  ['', '            5.2.1 Test Strategy and Results', S['5.2.1'], false],
  ['', '            5.2.2 Representative Test Cases', S['5.2.2'], false],
  ['', '            5.2.3 What the Tests Do Not Show', S['5.2.3'], false],
  ['6.', 'PROJECT DEMONSTRATION', S['6'], true],
  ['', '      6.1 Running the Application', S['6.1'], false],
  ['', '      6.2 Welcome and Onboarding', S['6.2'], false],
  ['', '      6.3 The Workspace', S['6.3'], false],
  ['', '      6.4 Fit Analysis and "Why This Size?"', S['6.4'], false],
  ['', '      6.5 The 3D Body and Heatmap', S['6.5'], false],
  ['', '      6.6 Comparing Sizes and Ideal Measurements', S['6.6'], false],
  ['', '      6.7 Measuring a Garment You Own', S['6.7'], false],
  ['', '      6.8 Comparing Two Garments and Brands', S['6.8'], false],
  ['', '      6.9 Mobile Layout', S['6.9'], false],
  ['7.', 'RESULT AND DISCUSSION', S['7'], true],
  ['', '      7.1 Functional Results', S['7.1'], false],
  ['', '      7.2 Performance', S['7.2'], false],
  ['', '      7.3 Test Results', S['7.3'], false],
  ['', '      7.4 Discussion', S['7.4'], false],
  ['', '      7.5 Cost Analysis', S['7.5'], false],
  ['8.', 'CONCLUSION', S['8'], true],
  ['9.', 'REFERENCES', S['9'], true],
  ['', 'APPENDIX A - SAMPLE CODE', S['A'], true],
]

function tableOfContents() {
  return [
    frontHeading('TABLE OF CONTENTS'),
    tocTable([['Sl.No', 'Contents', 'Page No.', true], ...CONTENTS]),
    pageBreak(),
  ]
}

function listOfFigures() {
  return [
    frontHeading('LIST OF FIGURES'),
    tocTable([
      ['Figure No.', 'Title', 'Page No.', true],
      ...L.figureIndex.map((f) => [f.label, f.caption, PAGES.figures[f.label] ?? '', false]),
    ]),
    pageBreak(),
  ]
}

function listOfTables() {
  return [
    frontHeading('LIST OF TABLES'),
    tocTable([
      ['Table No.', 'Title', 'Page No.', true],
      ...L.tableIndex.map((t) => [t.label, t.caption, PAGES.tables[t.label] ?? '', false]),
    ]),
    pageBreak(),
  ]
}

const ABBREVIATIONS = [
  ['3D', 'Three-Dimensional'],
  ['API', 'Application Programming Interface'],
  ['CPU', 'Central Processing Unit'],
  ['CV', 'Computer Vision'],
  ['DFD', 'Data Flow Diagram'],
  ['E2E', 'End-to-End'],
  ['FR', 'Functional Requirement'],
  ['GPU', 'Graphics Processing Unit'],
  ['HTTP', 'Hypertext Transfer Protocol'],
  ['ISO', 'International Organization for Standardization'],
  ['JSON', 'JavaScript Object Notation'],
  ['ms', 'Millisecond'],
  ['NaN', 'Not a Number'],
  ['NFR', 'Non-Functional Requirement'],
  ['ORM', 'Object-Relational Mapping'],
  ['p95', '95th Percentile'],
  ['RAM', 'Random Access Memory'],
  ['REST', 'Representational State Transfer'],
  ['SMPL', 'Skinned Multi-Person Linear model'],
  ['SQL', 'Structured Query Language'],
  ['SSD', 'Solid-State Drive'],
  ['UI', 'User Interface'],
  ['VTON', 'Virtual Try-On'],
  ['WASM', 'WebAssembly'],
  ['WCAG', 'Web Content Accessibility Guidelines'],
  ['WebGL', 'Web Graphics Library'],
]

function listOfAbbreviations() {
  return [
    frontHeading('LIST OF ABBREVIATIONS'),
    layoutTable(ABBREVIATIONS, [0.22, 0.78], {
      bold: false,
      size: 24,
      align: AlignmentType.LEFT,
      line: L.ONE_15,
    }),
    pageBreak(),
  ]
}

const SYMBOLS = [
  ['e', 'Ease: garment measurement minus the corresponding body measurement (cm)'],
  ['e′', 'Effective ease after stretch relief (cm)'],
  ['eₘᵢₙ, eₘₐₓ', 'Lower and upper limits of an ease band (cm)'],
  ['Gᵍ, Gᵇ', 'Garment-equivalent girth and body girth (cm)'],
  ['H', 'Stated standing height (cm)'],
  ['hₚₓ', 'Height of the person in the image (pixels)'],
  ['ρ', 'Scale factor, centimetres per pixel'],
  ['a, b', 'Semi-axes of a cross-section: half width and half depth (cm)'],
  ['P', 'Perimeter of a cross-section (cm)'],
  ['n', 'Superellipse exponent (n = 2 is an ellipse)'],
  ['k', 'Personal shape coefficient from tape calibration'],
  ['s, u', 'Fabric stretch fraction and usable fraction of that stretch'],
  ['c', 'Stretch capability of a fabric at a level (cm, at most 8 cm)'],
  ['α', 'Stretch relief actually applied (cm)'],
  ['S', 'Dimension score, 0 to 100'],
  ['pₜ, pₗ', 'Penalty per centimetre when tight and when loose'],
  ['wᵢ', 'Weight of dimension i in the aggregate score'],
  ['mᵢ, hᵢ', 'Midpoint and half-width of the band of dimension i'],
  ['δ', 'Band offset used to break ties, 0 (centred) to 1 (at an edge)'],
  ['θ', 'Angle around a cross-section'],
  ['c(θ), r(θ)', 'Radial clearance and body radius at angle θ (cm)'],
]

function symbolsAndNotations() {
  return [
    frontHeading('SYMBOLS AND NOTATIONS'),
    layoutTable(SYMBOLS, [0.2, 0.8], {
      bold: false,
      size: 24,
      align: AlignmentType.LEFT,
      line: L.ONE_15,
    }),
    pageBreak(),
  ]
}

function abstract() {
  return [
    frontHeading('ABSTRACT'),
    p(
      'Buying clothes online usually means choosing a size label, but a size label is not a measurement. Brands disagree about what "M" means, size charts reduce the body to one or two numbers, and size and fit are consistently reported as the leading reason clothing is returned. Existing tools either predict a label from purchase history, which cannot explain itself, or estimate body measurements, which stop short of saying whether a particular garment will fit.',
    ),
    p(
      'This project, the AI Powered Universal Garment Fit Intelligence Platform (developed under the name Project Vitruvian), treats fit as a geometric question. The user gives their height and, optionally, a front and a side photograph. Pose estimation and person segmentation run entirely in the web browser using MediaPipe, so the photographs never leave the device; only derived numbers reach the server, whose request schema has no field that could carry an image. From the silhouette the system estimates chest or bust, waist and hip girths, shoulder width, sleeve length and leg measurements, each with a stated confidence that the user can review and correct.',
    ),
    p(
      'The body and the garment are both represented as stacks of anatomical cross-sections. Body sections are asymmetric superellipses, each scaled so that its perimeter equals the measured girth, which means the same object serves measurement, 3D visualisation and fit scoring, and the picture cannot contradict the numbers. Fit is scored per dimension as ease (garment minus body) against target bands that depend on the garment’s construction, the body type it is cut for and the wearer’s preferred fit. The scoring curve penalises tightness more than looseness, a critical shoulder or waistband dimension can veto a size, and ties between sizes are broken in favour of the one centred in its bands. Fabric stretch is modelled as bounded relief rather than extra room. A 3D heatmap uses the same bands as the score.',
    ),
    p(
      'The system supports men’s and women’s bodies, shirts, T-shirts, trousers, jeans, shorts and joggers, a demonstration catalogue of 72 products from three fictional brands with Indian-familiar product names, cross-brand size translation and the comparison of a user’s own garment with a catalogue one. It is backed by 509 backend, 194 frontend and 22 end-to-end tests, and a full fit analysis takes about 27 ms on a laptop without a GPU. Every garment value carries its provenance, and no accuracy figure is reported anywhere, because the system has not yet been validated against tape measurements of real people; that study is the main item of future work.',
    ),
    ...blank(1),
    p(
      [
        run('Keywords: ', { bold: true }),
        run(
          'garment fit, size recommendation, anthropometry, pose estimation, cross-section body model, explainable systems, privacy',
        ),
      ],
    ),
  ]
}

module.exports = {
  TITLE,
  TITLE_SENTENCE,
  TEAM,
  titlePage,
  declaration,
  certificate,
  acknowledgements,
  tableOfContents,
  listOfFigures,
  listOfTables,
  listOfAbbreviations,
  symbolsAndNotations,
  abstract,
}
