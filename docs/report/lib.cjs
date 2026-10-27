/**
 * Shared furniture for the BCSE497J Project-I report.
 *
 * Times New Roman throughout: 18 pt bold upper case for the title, 16 pt for
 * chapter headings, 12 pt body, 10 pt captions. Figure and table numbers are
 * given explicitly rather than counted, because they have to match the report
 * they were written for.
 */
const fs = require('node:fs')
const path = require('node:path')
const {
  AlignmentType,
  BorderStyle,
  HeadingLevel,
  ImageRun,
  PageBreak,
  Paragraph,
  ShadingType,
  Table,
  TableCell,
  TableRow,
  TextRun,
  VerticalAlign,
  WidthType,
} = require('docx')

const ROOT = path.join(__dirname, '..', '..')
const FIGURES = path.join(__dirname, 'figures')

const FONT = 'Times New Roman'
const MONO = 'Consolas'

// US Letter in DXA. 1440 DXA = 1 inch; the extra on the left is binding margin.
const PAGE = { width: 12240, height: 15840 }
const MARGIN = { top: 1440, bottom: 1440, left: 1800, right: 1080 }
const CONTENT = PAGE.width - MARGIN.left - MARGIN.right // 9360

// Line spacing in 240ths of a line.
const SINGLE = 240
const ONE_15 = 276
const ONE_5 = 360

/* ------------------------------------------------------------------ *
 * Text
 * ------------------------------------------------------------------ */

const run = (text, opts = {}) =>
  new TextRun({
    text,
    font: opts.mono ? MONO : FONT,
    // Word's built-in heading styles are blue; the report is black throughout,
    // so every run states its colour rather than inheriting one.
    color: opts.color ?? '000000',
    size: opts.size ?? 24,
    bold: Boolean(opts.bold),
    italics: Boolean(opts.italics),
    subScript: Boolean(opts.sub),
    superScript: Boolean(opts.sup),
  })

/** Body paragraph: 12 pt, justified, 1.15 spacing. */
const p = (text, opts = {}) =>
  new Paragraph({
    alignment: opts.align ?? AlignmentType.JUSTIFIED,
    spacing: { line: opts.line ?? ONE_15, after: opts.after ?? 160 },
    indent: opts.indent,
    children: Array.isArray(text) ? text : [run(text, opts)],
  })

const centre = (text, opts = {}) =>
  new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { line: opts.line ?? ONE_5, after: opts.after ?? 0 },
    children: Array.isArray(text) ? text : [run(text, opts)],
  })

const blank = (n = 1) =>
  Array.from({ length: n }, () => new Paragraph({ children: [run('')] }))

const pageBreak = () => new Paragraph({ children: [new PageBreak()] })

/** CHAPTER n, then the title, on a fresh page. */
const chapter = (number, title) => [
  new Paragraph({
    alignment: AlignmentType.CENTER,
    heading: HeadingLevel.HEADING_1,
    spacing: { before: 0, after: 200, line: ONE_5 },
    pageBreakBefore: true,
    children: [run('CHAPTER ' + number, { bold: true, size: 32 })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { after: 320, line: ONE_5 },
    children: [run(title.toUpperCase(), { bold: true, size: 32 })],
  }),
]

const h2 = (number, title) =>
  new Paragraph({
    heading: HeadingLevel.HEADING_2,
    spacing: { before: 280, after: 160, line: ONE_15 },
    children: [run(number + ' ' + title, { bold: true, size: 28 })],
  })

const h3 = (number, title) =>
  new Paragraph({
    heading: HeadingLevel.HEADING_3,
    spacing: { before: 240, after: 140, line: ONE_15 },
    children: [run(number + ' ' + title, { bold: true, size: 24 })],
  })

const frontHeading = (text) =>
  new Paragraph({
    alignment: AlignmentType.CENTER,
    heading: HeadingLevel.HEADING_1,
    spacing: { after: 320, line: ONE_5 },
    children: [run(text, { bold: true, size: 32 })],
  })

const BULLET = 'vitruvian-bullet'
const NUMBERED = 'vitruvian-numbered'

const bullet = (text, level = 0) =>
  new Paragraph({
    numbering: { reference: BULLET, level },
    spacing: { line: ONE_15, after: 100 },
    alignment: AlignmentType.JUSTIFIED,
    children: Array.isArray(text) ? text : [run(text)],
  })

const numbered = (text) =>
  new Paragraph({
    numbering: { reference: NUMBERED, level: 0 },
    spacing: { line: ONE_15, after: 100 },
    alignment: AlignmentType.JUSTIFIED,
    children: Array.isArray(text) ? text : [run(text)],
  })

/**
 * A display equation, centred, with its number against the right margin.
 * A right-aligned tab stop puts the number where IEEE and the School both
 * expect it, without a table.
 */
const equation = (body, number) =>
  new Paragraph({
    alignment: AlignmentType.LEFT,
    spacing: { before: 160, after: 160, line: ONE_15 },
    tabStops: [
      { type: 'center', position: Math.floor(CONTENT / 2) },
      { type: 'right', position: CONTENT },
    ],
    children: [
      run('\t'),
      run(body, { italics: true }),
      run('\t'),
      run('(' + number + ')'),
    ],
  })

/* ------------------------------------------------------------------ *
 * Figures
 * ------------------------------------------------------------------ */

const figureIndex = []
const tableIndex = []

function pngSize(buf) {
  return { width: buf.readUInt32BE(16), height: buf.readUInt32BE(20) }
}

/** Read a JPEG's dimensions from its first start-of-frame marker. */
function jpgSize(buf) {
  let i = 2
  while (i < buf.length) {
    if (buf[i] !== 0xff) {
      i += 1
      continue
    }
    const marker = buf[i + 1]
    // SOF0..SOF15, excluding the DHT/JPG/DAC markers that share the range.
    if (marker >= 0xc0 && marker <= 0xcf && marker !== 0xc4 && marker !== 0xc8 && marker !== 0xcc) {
      return { height: buf.readUInt16BE(i + 5), width: buf.readUInt16BE(i + 7) }
    }
    i += 2 + buf.readUInt16BE(i + 2)
  }
  throw new Error('no SOF marker found')
}

/**
 * A figure with its caption below it, as the template requires.
 * `label` is given rather than counted, so the numbering matches the source
 * report even when a figure moves.
 */
function figure(label, file, caption, widthPt = 400) {
  const full = path.isAbsolute(file) ? file : path.join(FIGURES, file)
  const data = fs.readFileSync(full)
  const ext = path.extname(full).toLowerCase()
  const type = ext === '.png' ? 'png' : 'jpg'
  const dims = type === 'png' ? pngSize(data) : jpgSize(data)
  const height = Math.round((widthPt * dims.height) / dims.width)

  figureIndex.push({ label, caption })
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 200, after: 80 },
      children: [
        new ImageRun({ type, data, transformation: { width: widthPt, height } }),
      ],
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 240 },
      children: [run('Fig. ' + label + '  ' + caption, { size: 20 })],
    }),
  ]
}

/* ------------------------------------------------------------------ *
 * Tables
 * ------------------------------------------------------------------ */

const HAIRLINE = { style: BorderStyle.SINGLE, size: 4, color: '000000' }
const CELL_BORDERS = { top: HAIRLINE, bottom: HAIRLINE, left: HAIRLINE, right: HAIRLINE }

function cell(text, opts = {}) {
  const { bold = false, width, align = AlignmentType.LEFT, shade = null, size = 21 } = opts
  return new TableCell({
    width: { size: width, type: WidthType.DXA },
    borders: CELL_BORDERS,
    verticalAlign: VerticalAlign.CENTER,
    shading: shade ? { type: ShadingType.CLEAR, fill: shade, color: 'auto' } : undefined,
    margins: { top: 50, bottom: 50, left: 90, right: 90 },
    children: String(text)
      .split('\n')
      .map(
        (lineText) =>
          new Paragraph({
            alignment: align,
            spacing: { line: SINGLE, after: 0 },
            children: [run(lineText, { bold, size })],
          }),
      ),
  })
}

/**
 * A table with its caption above it, as the template requires.
 * `widths` are fractions of the content width and should sum to 1.
 */
function table(label, caption, header, rows, widths, opts = {}) {
  const cols = widths.map((w) => Math.floor(CONTENT * w))
  const size = opts.size ?? 21
  tableIndex.push({ label, caption })

  const headerRow = new TableRow({
    tableHeader: true,
    children: header.map((h, i) =>
      cell(h, { bold: true, width: cols[i], align: AlignmentType.CENTER, shade: 'E9E9E9', size }),
    ),
  })
  const bodyRows = rows.map(
    (r) =>
      new TableRow({
        children: r.map((c, i) =>
          cell(c, { width: cols[i], size, align: opts.centre ? AlignmentType.CENTER : AlignmentType.LEFT }),
        ),
      }),
  )

  return [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 240, after: 80 },
      children: [run('Table ' + label + '  ' + caption, { size: 20 })],
    }),
    new Table({
      width: { size: CONTENT, type: WidthType.DXA },
      columnWidths: cols,
      rows: [headerRow, ...bodyRows],
    }),
    new Paragraph({ spacing: { after: 240 }, children: [run('')] }),
  ]
}

const NO_BORDER = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' }
const NO_BORDERS = {
  top: NO_BORDER,
  bottom: NO_BORDER,
  left: NO_BORDER,
  right: NO_BORDER,
  insideHorizontal: NO_BORDER,
  insideVertical: NO_BORDER,
}

/** Borderless table, where columns are alignment rather than data. */
function layoutTable(rows, widths, opts = {}) {
  const cols = widths.map((w) => Math.floor(CONTENT * w))
  const { bold = true, size = 28, align = AlignmentType.CENTER, line = ONE_5 } = opts
  return new Table({
    width: { size: CONTENT, type: WidthType.DXA },
    columnWidths: cols,
    borders: NO_BORDERS,
    rows: rows.map(
      (r) =>
        new TableRow({
          children: r.map(
            (text, i) =>
              new TableCell({
                width: { size: cols[i], type: WidthType.DXA },
                borders: NO_BORDERS,
                margins: { top: 20, bottom: 20, left: 0, right: 80 },
                children: String(text)
                  .split('\n')
                  .map(
                    (t) =>
                      new Paragraph({
                        alignment: align,
                        spacing: { line, after: 0 },
                        children: [run(t, { bold, size })],
                      }),
                  ),
              }),
          ),
        }),
    ),
  })
}

/** A contents row: number, title, page. */
function tocTable(rows) {
  const cols = [
    Math.floor(CONTENT * 0.09),
    Math.floor(CONTENT * 0.76),
    Math.floor(CONTENT * 0.15),
  ]
  return new Table({
    width: { size: CONTENT, type: WidthType.DXA },
    columnWidths: cols,
    borders: NO_BORDERS,
    rows: rows.map(([sl, title, page, bold]) => {
      // 1.15 rather than 1.5: at 1.5 the list of figures runs to a second
      // page carrying four rows, which looks like an accident.
      const make = (text, align) =>
        new Paragraph({
          alignment: align,
          spacing: { line: ONE_15, after: 0 },
          children: [run(String(text), { bold: Boolean(bold) })],
        })
      return new TableRow({
        children: [
          new TableCell({
            width: { size: cols[0], type: WidthType.DXA },
            borders: NO_BORDERS,
            margins: { top: 20, bottom: 20, left: 0, right: 60 },
            children: [make(sl, AlignmentType.LEFT)],
          }),
          new TableCell({
            width: { size: cols[1], type: WidthType.DXA },
            borders: NO_BORDERS,
            margins: { top: 20, bottom: 20, left: 0, right: 60 },
            children: [make(title, AlignmentType.LEFT)],
          }),
          new TableCell({
            width: { size: cols[2], type: WidthType.DXA },
            borders: NO_BORDERS,
            margins: { top: 20, bottom: 20, left: 0, right: 0 },
            children: [make(page, AlignmentType.RIGHT)],
          }),
        ],
      })
    }),
  })
}

/** A run of source code, monospaced and unjustified. */
const code = (lines) =>
  lines.map(
    (lineText) =>
      new Paragraph({
        spacing: { line: SINGLE, after: 0 },
        indent: { left: 200 },
        children: [run(lineText || ' ', { mono: true, size: 17 })],
      }),
  )

module.exports = {
  FONT,
  MONO,
  PAGE,
  MARGIN,
  CONTENT,
  SINGLE,
  ONE_15,
  ONE_5,
  FIGURES,
  ROOT,
  BULLET,
  NUMBERED,
  NO_BORDERS,
  run,
  p,
  centre,
  blank,
  pageBreak,
  chapter,
  h2,
  h3,
  frontHeading,
  bullet,
  numbered,
  equation,
  figure,
  table,
  layoutTable,
  tocTable,
  code,
  figureIndex,
  tableIndex,
}
