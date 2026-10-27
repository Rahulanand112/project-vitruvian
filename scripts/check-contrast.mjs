/**
 * Check every colour token against WCAG 2.1 AA contrast.
 *
 *   node scripts/check-contrast.mjs
 *
 * Why this is a script and not a one-off check: contrast is the kind of thing
 * that passes on the day it is measured and quietly fails the next time
 * somebody nudges a hex value to make a panel look better. Tokens are read
 * straight out of `index.css`, so the check cannot drift from what the app
 * actually renders.
 *
 * **Two palettes.** The workspace is near-neutral and the brand screens
 * (welcome, onboarding) are violet, and each has its own backgrounds. A flat
 * check that measured every token against every background was only ever
 * right for one of them: it reported brand text failing against a workspace
 * surface it is never drawn on, which is noise, and would have missed brand
 * text failing against the surface it *is* drawn on, which is the thing worth
 * catching. Each palette is therefore checked against its own grounds.
 *
 * The thresholds are the published ones: 4.5:1 for normal text, 3:1 for large
 * text and non-text UI.
 *
 * This measures contrast. It is not an accessibility audit - it says nothing
 * about focus order, labels, motion or screen-reader behaviour.
 */
import { readFile } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const REPO_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const CSS = join(REPO_ROOT, 'frontend', 'src', 'index.css')

/**
 * Each palette: the grounds its text is drawn on, and the text drawn on them.
 *
 * Listed explicitly rather than inferred from names, because the whole point
 * is to assert which token appears on which surface. A token that moves
 * between palettes should have to say so here.
 */
const PALETTES = [
  {
    name: 'workspace',
    backgrounds: ['canvas', 'surface', 'surface-raised'],
    text: [
      'ink',
      'ink-muted',
      'ink-faint',
      'accent',
      'fit-excellent',
      'fit-good',
      'fit-borderline',
      'fit-poor',
      'fit-critical',
      'verified',
      'estimated',
      'unverified',
    ],
    ui: ['control'],
  },
  {
    name: 'brand (welcome and onboarding)',
    backgrounds: ['brand-canvas', 'brand-surface', 'brand-raised'],
    text: ['ink', 'ink-muted', 'ink-faint', 'brand', 'brand-rose', 'brand-cyan'],
    ui: ['control'],
  },
]

/**
 * Tokens that carry no text and bound no control.
 *
 * WCAG 1.4.11 asks for contrast on the parts of a component needed to
 * identify it, not on every line drawn. Panel dividers separate regions that
 * are already distinguished by background and position; `brand-deep` and
 * `accent-soft` are gradient stops and washes that sit *behind* text rather
 * than being text.
 */
const DECORATIVE = new Set([
  'border',
  'border-strong',
  'accent-soft',
  'brand-border',
  'brand-deep',
])

function channel(value) {
  const c = value / 255
  return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
}

function luminance(hex) {
  const h = hex.replace('#', '')
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16))
  return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)
}

function ratio(a, b) {
  const [x, y] = [luminance(a), luminance(b)]
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05)
}

const css = await readFile(CSS, 'utf8')
const tokens = new Map()
for (const match of css.matchAll(/--color-([a-z0-9-]+):\s*(#[0-9a-fA-F]{6});/g)) {
  tokens.set(match[1], match[2])
}

if (tokens.size === 0) {
  console.error('No --color- tokens found. Has index.css moved?')
  process.exit(1)
}

// Every token has to be accounted for, or one can be added and silently never
// checked - which is exactly how the first contrast failure got in.
const accounted = new Set(DECORATIVE)
for (const palette of PALETTES) {
  for (const name of [...palette.backgrounds, ...palette.text, ...palette.ui]) {
    accounted.add(name)
  }
}
const unaccounted = [...tokens.keys()].filter((name) => !accounted.has(name))

const failures = []

for (const palette of PALETTES) {
  const backgrounds = palette.backgrounds.filter((name) => tokens.has(name))
  if (backgrounds.length === 0) continue

  console.log(`\n${palette.name}\n`)
  console.log(
    `  ${'token'.padEnd(16)}${backgrounds.map((b) => b.padStart(17)).join('')}`,
  )
  console.log(`  ${'-'.repeat(16 + 17 * backgrounds.length)}`)

  for (const name of [...palette.text, ...palette.ui]) {
    const hex = tokens.get(name)
    if (!hex) continue
    const required = palette.ui.includes(name) ? 3 : 4.5

    let row = `  ${name.padEnd(16)}`
    for (const background of backgrounds) {
      const value = ratio(hex, tokens.get(background))
      const ok = value >= required
      row += `${(value.toFixed(2) + (ok ? '  ' : ' !')).padStart(17)}`
      if (!ok) {
        failures.push({ palette: palette.name, name, background, value: +value.toFixed(2), required })
      }
    }
    console.log(row)
  }
}

console.log('\n  ! = below the threshold for that token (4.5 for text, 3 for UI-only)\n')

if (unaccounted.length > 0) {
  console.error(
    `${unaccounted.length} token(s) are in neither a palette nor the decorative ` +
      `list, so nothing checks them:\n`,
  )
  for (const name of unaccounted) console.error(`  ${name}`)
  console.error('\nAdd each to a palette in this script, or to DECORATIVE if it carries no text.')
  process.exit(1)
}

if (failures.length > 0) {
  console.error(`${failures.length} token/background pair(s) below AA:\n`)
  for (const f of failures) {
    console.error(
      `  [${f.palette}] ${f.name} on ${f.background}: ${f.value}:1, needs ${f.required}:1`,
    )
  }
  process.exit(1)
}

console.log('Every token meets AA against the backgrounds it is drawn on.')
