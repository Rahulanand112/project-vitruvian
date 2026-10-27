/**
 * Build the BCSE497J Project-I report.
 *
 *   node docs/report/build.cjs
 *
 * The body is generated before the front matter so the lists of figures and
 * tables are built from what was actually emitted, rather than from a
 * hand-maintained list that goes stale the first time a figure moves.
 *
 * Page numbers in the contents come from pages.json, which pagenumbers.ps1
 * measures from the built document. Build, run that, paste, build again.
 *
 * To produce the PDF afterwards, on a machine with Word:
 *
 *   $w = New-Object -ComObject Word.Application
 *   $d = $w.Documents.Open('<abs path>.docx')
 *   $d.ExportAsFixedFormat('<abs path>.pdf', 17)
 */
const fs = require('node:fs')
const path = require('node:path')
const {
  AlignmentType,
  Document,
  Footer,
  LevelFormat,
  NumberFormat,
  PageNumber,
  Packer,
  Paragraph,
  TextRun,
} = require('docx')

const L = require('./lib.cjs')
const F = require('./front.cjs')
const { chapter1, chapter2, chapter3 } = require('./ch1_3.cjs')
const { chapter4, chapter5 } = require('./ch4_5.cjs')
const { chapter6, chapter7, chapter8, chapter9, appendixA } = require('./ch6_9.cjs')

const OUT = path.join(__dirname, 'BCSE497J_Project_I_Report.docx')

// Body first: the lists of figures and tables are built from what it emits.
const body = [
  ...chapter1(),
  ...chapter2(),
  ...chapter3(),
  ...chapter4(),
  ...chapter5(),
  ...chapter6(),
  ...chapter7(),
  ...chapter8(),
  ...chapter9(),
  ...appendixA(),
]

const front = [
  ...F.titlePage(),
  ...F.declaration(),
  ...F.certificate(),
  ...F.acknowledgements(),
  ...F.tableOfContents(),
  ...F.listOfFigures(),
  ...F.listOfTables(),
  ...F.listOfAbbreviations(),
  ...F.symbolsAndNotations(),
  ...F.abstract(),
]

const footer = new Footer({
  children: [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [
        new TextRun({ children: [PageNumber.CURRENT], font: L.FONT, size: 20 }),
      ],
    }),
  ],
})

const doc = new Document({
  creator: 'Project Vitruvian team',
  title: F.TITLE_SENTENCE,
  description: 'B.Tech. BCSE497J Project-I report',
  styles: {
    default: {
      document: {
        run: { font: L.FONT, size: 24 },
        paragraph: { spacing: { line: L.ONE_15 } },
      },
    },
  },
  numbering: {
    config: [
      {
        reference: L.BULLET,
        levels: [
          {
            level: 0,
            format: LevelFormat.BULLET,
            text: '•',
            alignment: AlignmentType.LEFT,
            style: { paragraph: { indent: { left: 560, hanging: 280 } } },
          },
        ],
      },
      {
        reference: L.NUMBERED,
        levels: [
          {
            level: 0,
            format: LevelFormat.DECIMAL,
            text: '%1.',
            alignment: AlignmentType.LEFT,
            style: { paragraph: { indent: { left: 620, hanging: 340 } } },
          },
        ],
      },
    ],
  },
  sections: [
    {
      properties: {
        page: {
          size: L.PAGE,
          margin: L.MARGIN,
          // Front matter takes roman numerals, as the template requires.
          pageNumbers: { start: 1, formatType: NumberFormat.LOWER_ROMAN },
        },
      },
      footers: { default: footer },
      children: front,
    },
    {
      properties: {
        page: {
          size: L.PAGE,
          margin: L.MARGIN,
          pageNumbers: { start: 1, formatType: NumberFormat.DECIMAL },
        },
      },
      footers: { default: footer },
      children: body,
    },
  ],
})

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(OUT, buf)
  console.log(
    'wrote ' + path.relative(process.cwd(), OUT) + ' (' + Math.round(buf.length / 1024) + ' kB)',
  )
  console.log('figures: ' + L.figureIndex.length + ', tables: ' + L.tableIndex.length)
})
