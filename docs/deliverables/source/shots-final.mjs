/** Screenshots for the three deliverables, from the running application. */
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import puppeteer from 'puppeteer-core'

const OUT = process.argv[2]
mkdirSync(OUT, { recursive: true })
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

const browser = await puppeteer.launch({
  executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe',
  headless: 'new',
  args: ['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader','--hide-scrollbars','--no-sandbox'],
  defaultViewport: { width: 1500, height: 1250, deviceScaleFactor: 2 },
})
const page = await browser.newPage()
const problems = []
page.on('pageerror', (e) => problems.push('' + e))
page.on('console', (m) => { if (m.type() === 'error') problems.push(m.text()) })

await page.goto('http://127.0.0.1:8000/', { waitUntil: 'networkidle2', timeout: 60000 })
await sleep(5000)

const click = (x) => page.evaluate((t) => {
  const b = [...document.querySelectorAll('button')].find((y) => y.textContent.trim().includes(t))
  if (b) b.click(); return !!b
}, x)

const pickSize = (l) => page.evaluate((label) => {
  const s = [...document.querySelectorAll('section')].find((x) => x.querySelector('h2')?.textContent.includes('Fit analysis'))
  if (!s) return false
  const b = [...s.querySelectorAll('button')].find((x) => /^[A-Z]+/.exec(x.textContent.trim())?.[0] === label && x.className.includes('rounded'))
  if (b) b.click(); return !!b
}, l)

async function shot(name, heading, maxH = 3000) {
  const box = await page.evaluate((h) => {
    const s = [...document.querySelectorAll('section')].find((x) => x.querySelector('h2')?.textContent.toLowerCase().includes(h.toLowerCase()))
    if (!s) return null
    s.scrollIntoView({ block: 'center' })
    const r = s.getBoundingClientRect()
    return { x: r.x + scrollX, y: r.y + scrollY, w: r.width, h: r.height }
  }, heading)
  if (!box) { problems.push('no panel ' + heading); return }
  await sleep(700)
  await page.screenshot({ path: join(OUT, name + '.png'),
    clip: { x: box.x, y: box.y, width: box.w, height: Math.min(box.h, maxH) } })
  console.log('  ' + name)
}

/** Just the 3D canvas, trimmed of empty margin. */
async function shotBody(name, trim = 0.18) {
  await page.evaluate(() => document.querySelector('canvas').scrollIntoView({ block: 'center' }))
  await sleep(700)
  const r = await page.evaluate(() => { const c = document.querySelector('canvas').getBoundingClientRect(); return { x: c.x + scrollX, y: c.y + scrollY, w: c.width, h: c.height } })
  const cut = r.w * trim
  await page.screenshot({ path: join(OUT, name + '.png'),
    clip: { x: r.x + cut, y: r.y + r.h * 0.02, width: r.w - cut * 2, height: r.h * 0.96 } })
  console.log('  ' + name)
}

async function orbit(dx) {
  await page.evaluate(() => document.querySelector('canvas').scrollIntoView({ block: 'center' }))
  await sleep(500)
  const r = await page.evaluate(() => { const c = document.querySelector('canvas').getBoundingClientRect(); return { x: c.x, y: c.y, w: c.width, h: c.height } })
  const cx = r.x + r.w / 2, cy = r.y + r.h / 2
  await page.mouse.move(cx, cy); await page.mouse.down()
  await page.mouse.move(cx + dx, cy, { steps: 14 }); await page.mouse.up()
  await sleep(1400)
}

// ---- whole application ---------------------------------------------------
await page.evaluate(() => window.scrollTo(0, 0)); await sleep(700)
await page.screenshot({ path: join(OUT, 'app-overview.png') })
console.log('  app-overview')

// ---- capture + measurement ----------------------------------------------
await shot('capture-panel', 'Capture from photographs')
await shot('measurements-panel', 'Your measurements')
await shot('barcode-panel', 'Scan a garment')
await shot('catalogue-panel', 'Choose a garment')
await shot('validation-panel', 'Check the measurements')

// ---- body alone ----------------------------------------------------------
await click('Reference'); await sleep(2600)
await shotBody('body-plain')
await orbit(300); await shotBody('body-side'); await orbit(-300)
await click('sections'); await sleep(1500)
await shotBody('body-sections')
await click('sections'); await sleep(1200)

// ---- dressed: recommended size ------------------------------------------
await click('Classic Oxford Shirt'); await sleep(3600)
await shotBody('body-fit-good')
await shot('fit-analysis', 'Fit analysis')
await shot('compare-sizes', 'Compare sizes')
await shot('cross-brand', 'across brands')

// ---- tight size ----------------------------------------------------------
await pickSize('S'); await sleep(2900)
await shotBody('body-fit-tight')
await shot('fit-analysis-tight', 'Fit analysis')

// ---- knit: different material -------------------------------------------
await click('Stretch Fitted Tee'); await sleep(3600)
await sleep(1200); await pickSize('M'); await sleep(2900)
await shotBody('body-knit')
await shot('fit-analysis-knit', 'Fit analysis')

// ---- another body --------------------------------------------------------
await click('Broad shoulders'); await sleep(3200)
await shotBody('body-broad')
await shot('fit-broad', 'Fit analysis')
await click('Reference'); await sleep(2600)

await shot('two-garment', 'Compare two garments')

await browser.close()
console.log(problems.length ? '\nPROBLEMS:\n  ' + [...new Set(problems)].join('\n  ') : '\nno runtime errors')
