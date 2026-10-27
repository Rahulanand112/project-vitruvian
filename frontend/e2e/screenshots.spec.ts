import { expect, test, type Page } from '@playwright/test'
import { mkdir } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

/**
 * Capture the application as it actually renders.
 *
 * Run with `npm run screenshots`. These are documentation, not assertions -
 * they go into `docs/screenshots/` so a reader can see the finished product
 * without installing anything, and so a reviewer can check that what the
 * report describes is what the app does.
 *
 * Both body types, at a desktop width and a phone width, because "it works
 * for women too" and "it works on a phone" are both claims this release makes
 * and neither is checkable from prose.
 */

const HERE = dirname(fileURLToPath(import.meta.url))
const OUT = resolve(HERE, '..', '..', 'docs', 'screenshots')

type BodyType = 'male' | 'female'

async function onboard(page: Page, name: string, bodyType: BodyType): Promise<void> {
  await page.goto('/')

  // The welcome screen is the landing page, not a step. It is skipped for
  // anybody who has already answered something, so it may or may not be here.
  const start = page.getByRole('button', { name: 'Measure me' })
  if (await start.isVisible().catch(() => false)) await start.click()
  await page.getByLabel('Your name').fill(name)
  await page.getByRole('button', { name: 'Continue' }).click()

  const body = page.getByRole('button', {
    name: bodyType === 'female' ? /^Women's/ : /^Men's/,
  })
  await body.click()
  await expect(body).toHaveAttribute('aria-pressed', 'true')
  await page.getByRole('button', { name: 'Continue' }).click()
  await page.getByRole('button', { name: 'Continue' }).click()

  const tshirt = page.getByRole('button', { name: /^T-Shirt/ })
  await expect(tshirt).toBeVisible()
  await tshirt.click()
  await page.getByRole('button', { name: 'Continue' }).click()
  await page.getByRole('button', { name: 'Continue' }).click()
  await page.getByRole('button', { name: 'Skip' }).click()
  await page.getByRole('button', { name: 'Start fitting' }).click()
  await expect(page).toHaveURL(/\/app$/)
}

const WIDTHS = [
  { label: '1440', width: 1440, height: 1000 },
  { label: '390', width: 390, height: 1400 },
] as const

test.describe('screenshots', () => {
  test.skip(
    () => process.env['CAPTURE_SCREENSHOTS'] !== '1',
    'Set CAPTURE_SCREENSHOTS=1 to write documentation images.',
  )

  for (const size of WIDTHS) {
    for (const bodyType of ['male', 'female'] as const) {
      test(`${bodyType} at ${size.label}px`, async ({ page }) => {
        await mkdir(OUT, { recursive: true })
        await page.setViewportSize({ width: size.width, height: size.height })

        if (bodyType === 'male') {
          // The landing page, before anything has been answered.
          await page.goto('/')
          await expect(page.getByRole('button', { name: 'Measure me' })).toBeVisible()
          await page.screenshot({ path: join(OUT, `welcome-${size.label}.png`) })

          await page.getByRole('button', { name: 'Measure me' }).click()
          await page.getByLabel('Your name').fill('Sam')
          await page.screenshot({ path: join(OUT, `onboarding-${size.label}.png`) })
        }

        await onboard(page, 'Sam', bodyType)

        // Pick a garment and let the body and the verdict settle.
        const products = page
          .getByRole('button')
          .filter({ hasText: /Cotton|jersey|poplin/ })
        await expect(products.first()).toBeVisible()
        await products.first().click()
        await expect(page.getByText('The verdict')).toBeVisible()
        // The 3D view is a WebGL canvas and arrives in its own chunk.
        await page.waitForTimeout(4000)

        await page.screenshot({
          path: join(OUT, `workspace-${bodyType}-${size.label}.png`),
          fullPage: size.label === '390',
        })
      })
    }
  }
})
