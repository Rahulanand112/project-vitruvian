/**
 * Capture real screenshots of the running application for the deck.
 *
 * Drives the installed Chrome via puppeteer-core. SwiftShader is enabled so
 * the WebGL body actually renders in headless mode; without it the 3D panel
 * captures as an empty rectangle.
 */
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'

import puppeteer from 'puppeteer-core'

const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe'
const URL = 'http://127.0.0.1:8000/'
const OUT = join(process.cwd(), 'shots')
mkdirSync(OUT, { recursive: true })

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

const browser = await puppeteer.launch({
  executablePath: CHROME,
  headless: 'new',
  args: [
    '--enable-unsafe-swiftshader',
    '--use-gl=angle',
    '--use-angle=swiftshader',
    '--hide-scrollbars',
    '--no-sandbox',
  ],
  defaultViewport: { width: 1600, height: 1100, deviceScaleFactor: 2 },
})

const page = await browser.newPage()
await page.goto(URL, { waitUntil: 'networkidle2', timeout: 60000 })
await sleep(3500) // let the 3D scene draw

/** Click a button whose text contains `text`. */
async function click(text, wait = 2600) {
  const done = await page.evaluate((t) => {
    const b = [...document.querySelectorAll('button')].find((x) =>
      x.textContent.trim().includes(t),
    )
    if (!b) return false
    b.click()
    return true
  }, text)
  if (!done) console.warn(`  ! no button matching "${text}"`)
  await sleep(wait)
  return done
}

/**
 * Screenshot the <section> whose heading contains `heading`.
 *
 * `clip` is page-relative, so the viewport-relative rect from
 * getBoundingClientRect has to have the scroll offset added - without it the
 * capture lands on whatever happens to sit at those coordinates further up
 * the document.
 */
async function shotPanel(heading, name, padding = 0) {
  const box = await page.evaluate((h) => {
    const section = [...document.querySelectorAll('section')].find((s) =>
      s.querySelector('h2')?.textContent.toLowerCase().includes(h.toLowerCase()),
    )
    if (!section) return null
    const r = section.getBoundingClientRect()
    return {
      x: r.x + window.scrollX,
      y: r.y + window.scrollY,
      width: r.width,
      height: r.height,
    }
  }, heading)

  if (!box) {
    console.warn(`  ! no panel "${heading}"`)
    return false
  }

  await page.screenshot({
    path: join(OUT, `${name}.png`),
    captureBeyondViewport: true,
    clip: {
      x: Math.max(0, box.x - padding),
      y: Math.max(0, box.y - padding),
      width: box.width + padding * 2,
      height: box.height + padding * 2,
    },
  })
  console.log(`  ✓ ${name}.png  (${Math.round(box.width)}x${Math.round(box.height)})`)
  return true
}

/** Screenshot just the 3D canvas, cropped to the body. */
async function shotBody(name, { trim = 0.16 } = {}) {
  const box = await page.evaluate(() => {
    const canvas = document.querySelector('canvas')
    if (!canvas) return null
    const r = canvas.getBoundingClientRect()
    return {
      x: r.x + window.scrollX,
      y: r.y + window.scrollY,
      width: r.width,
      height: r.height,
    }
  })
  if (!box) {
    console.warn('  ! no canvas')
    return false
  }
  // The body occupies the middle of a tall viewport; trimming the empty
  // margins keeps it legible when placed on a slide.
  const cut = box.width * trim
  await page.screenshot({
    path: join(OUT, `${name}.png`),
    captureBeyondViewport: true,
    clip: {
      x: box.x + cut,
      y: box.y + box.height * 0.03,
      width: box.width - cut * 2,
      height: box.height * 0.94,
    },
  })
  console.log(`  ✓ ${name}.png (body)`) 
  return true
}

/** Rotate the model by dragging on the canvas, for a three-quarter view. */
async function rotateBody(dx = 120) {
  const box = await page.evaluate(() => {
    const c = document.querySelector('canvas')
    c.scrollIntoView({ block: 'center' })
    const r = c.getBoundingClientRect()
    return { cx: r.x + r.width / 2, cy: r.y + r.height / 2 }
  })
  await sleep(400)
  await page.mouse.move(box.cx, box.cy)
  await page.mouse.down()
  await page.mouse.move(box.cx + dx, box.cy, { steps: 20 })
  await page.mouse.up()
  await sleep(900)
}

async function shotViewport(name) {
  await page.screenshot({ path: join(OUT, `${name}.png`) })
  console.log(`  ✓ ${name}.png`)
}

console.log('\nCapturing:')

// --- 1. Whole application, default state -------------------------------
await page.evaluate(() => window.scrollTo(0, 0))
await sleep(600)
await shotViewport('app-overview')

// --- 2. Body model, no garment ----------------------------------------
await click('Reference', 900)
await sleep(1800)
await shotPanel('Your body', 'body-panel-plain')
await shotBody('body-3d-plain')
await rotateBody(110)
await shotBody('body-3d-plain-angled')

// --- 3. Good fit: green body + garment shell ---------------------------
await click('Classic Oxford Shirt')
await sleep(1600)
await shotBody('body-3d-fit-good')
await shotPanel('Your body', 'body-panel-fit-good')
await shotPanel('Fit analysis', 'fit-analysis')
await shotPanel('Compare sizes', 'compare-sizes')

// --- 4. Poor fit: red heatmap -----------------------------------------
const sizes = await page.evaluate(() =>
  [...document.querySelectorAll('button')]
    .map((b) => b.textContent.trim())
    .filter((t) => /^S\s*\d+$/.test(t)),
)
if (sizes.length) {
  await click(sizes[0], 1800)
  await sleep(1400)
  await shotBody('body-3d-fit-poor')
  await shotPanel('Your body', 'body-panel-fit-poor')
}

// --- 5. Cross-brand ----------------------------------------------------
await shotPanel('across brands', 'cross-brand')

// --- 6. Capture + measurement panels ----------------------------------
await shotPanel('Capture from photographs', 'capture-panel')
await shotPanel('Your measurements', 'measurements-panel')
await shotPanel('Scan a garment', 'barcode-panel')
await shotPanel('Choose a garment', 'catalogue-panel')

// --- 7. Two-garment comparison ----------------------------------------
await page.evaluate(() => {
  const selects = [...document.querySelectorAll('select')]
  const setValue = (el, value) => {
    const setter = Object.getOwnPropertyDescriptor(
      window.HTMLSelectElement.prototype,
      'value',
    ).set
    setter.call(el, value)
    el.dispatchEvent(new Event('change', { bubbles: true }))
  }
  if (selects.length >= 2) {
    const options = [...selects[0].options].filter((o) => o.value)
    if (options.length >= 2) {
      setValue(selects[0], options[0].value)
      setValue(selects[1], options[2] ? options[2].value : options[1].value)
    }
  }
})
await sleep(3200)
await shotPanel('Compare two garments', 'two-garment')

// --- 8. Broad-shoulders demonstration ---------------------------------
await click('Broad shoulders', 900)
await sleep(2600)
await shotPanel('Fit analysis', 'fit-broad-shoulders')

await browser.close()
console.log('\nDone.\n')
