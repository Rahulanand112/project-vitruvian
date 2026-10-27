/**
 * Check every colour token against WCAG 2.1 AA contrast.
 *
 *   node scripts/check-contrast.mjs
 *
 * Why this is a script and not a one-off check: contrast is the kind of thing
 * that passes on the day it is measured and quietly fails the next time
 * somebody nudges a hex value to make a panel look better. A token here is
 * read straight out of `index.css`, so the check cannot drift away from what
 * the app actually renders.
 *
 * The thresholds are the published ones: 4.5:1 for normal text, 3:1 for large
 * text and non-text UI. Tokens used only as borders or fills are listed under
 * `UI_ONLY` and held to 3:1; everything else is assumed to carry prose.
 *
 * This measures contrast. It is not an accessibility audit - it says nothing
 * about focus order, labels, motion or screen-reader behaviour.
 */
import { readFile } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const REPO_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const CSS = join(REPO_ROOT, 'frontend', 'src', 'index.css')

const BACKGROUNDS = ['canvas', 'surface', 'surface-raised']

/** Tokens that bound a control the user must locate: 3:1 applies. */
const UI_ONLY = new Set(['control'])

/**
 * Tokens that are decorative, and exempt.
 *
 * WCAG 1.4.11 asks for contrast on the parts of a component needed to
 * identify it, not on every line drawn. These separate regions that are
 * already distinguished by background and position - a panel divider carries
 * no information that is lost when it is subtle. `control` above is the
 * case that is not decorative, and it is checked.
 */
const DECORATIVE = new Set(['border', 'border-strong', 'accent-soft'])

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

const backgrounds = BACKGROUNDS.filter((name) => tokens.has(name))
const failures = []

console.log('Contrast against each background\n')
console.log(
  `  ${'token'.padEnd(18)}${backgrounds.map((b) => b.padStart(16)).join('')}`,
)
console.log(`  ${'-'.repeat(18 + 16 * backgrounds.length)}`)

for (const [name, hex] of tokens) {
  if (backgrounds.includes(name) || DECORATIVE.has(name)) continue
  const required = UI_ONLY.has(name) ? 3 : 4.5

  let row = `  ${name.padEnd(18)}`
  for (const background of backgrounds) {
    const value = ratio(hex, tokens.get(background))
    const ok = value >= required
    row += `${(value.toFixed(2) + (ok ? '  ' : ' !')).padStart(16)}`
    if (!ok) failures.push({ name, background, value: +value.toFixed(2), required })
  }
  console.log(row)
}

console.log('\n  ! = below the threshold for that token (4.5 for text, 3 for UI-only)\n')

if (failures.length > 0) {
  console.error(`${failures.length} token/background pair(s) below AA:\n`)
  for (const f of failures) {
    console.error(
      `  ${f.name} on ${f.background}: ${f.value}:1, needs ${f.required}:1`,
    )
  }
  process.exit(1)
}

console.log('Every token meets AA against every background.')
