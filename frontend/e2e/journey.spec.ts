import { expect, test, type Page } from '@playwright/test'

/**
 * The whole thing, end to end: questions, a body, a garment, a verdict.
 *
 * Everything else in this repository tests a part. These tests are the only
 * ones that check the claims about the finished product - that both body
 * types reach a recommendation, that the privacy promises hold against a real
 * browser and a real network, and that the page fits on a phone.
 */

const SITE_LABEL = { male: 'Chest', female: 'Bust' } as const

type BodyType = keyof typeof SITE_LABEL

/**
 * Walk onboarding from the first question to the workspace.
 *
 * Each answer is asserted selected before moving on. The first version of
 * this helper fired clicks in sequence and trusted them, and when the garment
 * list arrived a moment late the click fell on nothing - leaving the default
 * garment type and a catalogue of shirts where the test expected t-shirts.
 * Five tests failed somewhere else entirely, which is exactly how long a
 * sequence of unverified clicks repays you.
 */
async function completeOnboarding(
  page: Page,
  { name, bodyType }: { name: string; bodyType: BodyType },
): Promise<void> {
  await page.goto('/')

  // The welcome screen is the landing page, not a step. It is skipped for
  // anybody who has already answered something, so it may or may not be here.
  const start = page.getByRole('button', { name: 'Measure me' })
  if (await start.isVisible().catch(() => false)) await start.click()

  await expect(page.getByText('What should I call you?')).toBeVisible()
  await page.getByLabel('Your name').fill(name)
  await page.getByRole('button', { name: 'Continue' }).click()

  const body = page.getByRole('button', {
    name: bodyType === 'female' ? /^Women's/ : /^Men's/,
  })
  await expect(body).toBeVisible()
  await body.click()
  await expect(body).toHaveAttribute('aria-pressed', 'true')
  await page.getByRole('button', { name: 'Continue' }).click()

  // Height: the default is accepted, so just move on.
  await expect(page.getByLabel('Your height in centimetres')).toBeVisible()
  await page.getByRole('button', { name: 'Continue' }).click()

  // Garment: the list is fetched, so wait for the option before clicking it.
  const tshirt = page.getByRole('button', { name: /^T-Shirt/ })
  await expect(tshirt).toBeVisible()
  await tshirt.click()
  await expect(tshirt).toHaveAttribute('aria-pressed', 'true')
  await page.getByRole('button', { name: 'Continue' }).click()

  // Fit, then photographs (skipped), then review.
  await expect(page.getByRole('button', { name: /^Regular/ })).toBeVisible()
  await page.getByRole('button', { name: 'Continue' }).click()
  await page.getByRole('button', { name: 'Skip' }).click()

  await expect(page.getByText('Does this look right?')).toBeVisible()
  await page.getByRole('button', { name: 'Start fitting' }).click()

  await expect(page).toHaveURL(/\/app$/)
  await expect(page.getByRole('heading', { name: `Hi ${name}` })).toBeVisible()
}

/** Choose the first garment in the catalogue and wait for a verdict. */
async function chooseFirstGarment(page: Page): Promise<void> {
  // Wait for the catalogue rather than racing it: the heading appears before
  // the products do.
  const products = page.getByRole('button').filter({ hasText: /Cotton|jersey|poplin/ })
  await expect(products.first()).toBeVisible()
  await products.first().click()
  await expect(page.getByText('The verdict')).toBeVisible()
}

// ---------------------------------------------------------------------------
// The journey, for both bodies
// ---------------------------------------------------------------------------

for (const bodyType of ['male', 'female'] as const) {
  test(`a ${bodyType} body goes from questions to a recommendation`, async ({ page }) => {
    await completeOnboarding(page, { name: 'Sam', bodyType })

    // The measurements are labelled for this body: bust, not chest.
    await expect(page.getByText(SITE_LABEL[bodyType], { exact: true }).first()).toBeVisible()

    await chooseFirstGarment(page)

    // A real recommendation, with a size and a verdict.
    const sizeText = page.locator('text=/Size [A-Z]+/').first()
    await expect(sizeText).toBeVisible()
  })
}

test('the garment catalogue is filtered to the chosen body', async ({ page }) => {
  await completeOnboarding(page, { name: 'Sam', bodyType: 'female' })

  // Men's formal and casual shirts must not appear in a women's wardrobe.
  await expect(page.getByText('Formal Shirt')).toHaveCount(0)
})

// ---------------------------------------------------------------------------
// The promises
// ---------------------------------------------------------------------------

test('the name never leaves the browser', async ({ page }) => {
  const NAME = 'Zephyrine'
  const leaked: string[] = []

  page.on('request', (request) => {
    const url = request.url()
    if (!url.includes('/api/')) return
    const body = request.postData() ?? ''
    if (url.includes(NAME) || body.includes(NAME)) leaked.push(`${request.method()} ${url}`)
  })

  await completeOnboarding(page, { name: NAME, bodyType: 'male' })
  await chooseFirstGarment(page)

  expect(leaked, 'the name appeared in a request').toEqual([])

  // It is on screen, so this is a real absence rather than a name never used.
  await expect(page.getByRole('heading', { name: `Hi ${NAME}` })).toBeVisible()
})

test('nothing is written to browser storage', async ({ page }) => {
  await completeOnboarding(page, { name: 'Sam', bodyType: 'male' })
  await chooseFirstGarment(page)

  const stored = await page.evaluate(() => ({
    local: Object.keys(localStorage),
    session: Object.keys(sessionStorage),
    cookies: document.cookie,
  }))

  expect(stored.local).toEqual([])
  expect(stored.session).toEqual([])
  expect(stored.cookies).toBe('')
})

test('no image is ever uploaded', async ({ page }) => {
  // The capture runs in the browser and sends scalars. Checked by watching
  // for any request carrying an image content type or a multipart body, which
  // is how one would have to leave.
  const uploads: string[] = []
  page.on('request', (request) => {
    const type = request.headers()['content-type'] ?? ''
    if (type.startsWith('image/') || type.includes('multipart/form-data')) {
      uploads.push(`${request.method()} ${request.url()} (${type})`)
    }
  })

  await completeOnboarding(page, { name: 'Sam', bodyType: 'male' })
  await chooseFirstGarment(page)

  expect(uploads).toEqual([])
})

test('no accuracy figure is claimed anywhere on the page', async ({ page }) => {
  // The project reports confidence and provenance, never accuracy, because
  // none has been measured. This is the claim that would be easiest to let
  // slip back in through a stray label.
  await completeOnboarding(page, { name: 'Sam', bodyType: 'male' })
  await chooseFirstGarment(page)

  const text = (await page.locator('body').innerText()).toLowerCase()
  expect(text).not.toMatch(/\baccuracy\b/)
  expect(text).not.toMatch(/\baccurate to\b/)
  expect(text).not.toMatch(/\b\d+(\.\d+)?\s*%\s*accura/)
})

// ---------------------------------------------------------------------------
// It fits on the screen
// ---------------------------------------------------------------------------

test('the page never scrolls sideways', async ({ page }) => {
  await completeOnboarding(page, { name: 'Sam', bodyType: 'male' })
  await chooseFirstGarment(page)

  // Expand everything, so the tables and detail rows are all rendered.
  //
  // Re-queried each time rather than collected up front: expanding one
  // section re-renders the column, which detaches every handle taken before
  // it. Collecting them once and clicking through the list fails on the
  // second click, and says "element is not attached" rather than anything
  // about sections.
  for (let guard = 0; guard < 10; guard++) {
    const collapsed = page.locator('button[aria-expanded="false"]').first()
    if ((await collapsed.count()) === 0) break
    await collapsed.click()
    await page.waitForTimeout(100)
  }
  await page.waitForTimeout(500)

  const { scrollWidth, clientWidth } = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    clientWidth: document.documentElement.clientWidth,
  }))

  expect(scrollWidth, 'content is wider than the viewport').toBeLessThanOrEqual(
    clientWidth + 1,
  )
})

test('the layout survives a 360px phone', async ({ page }) => {
  // Narrower than any project this size usually bothers with, and still a
  // real device width. Checked separately from the viewport projects so the
  // narrowest case is always exercised.
  await page.setViewportSize({ width: 360, height: 740 })
  await completeOnboarding(page, { name: 'Sam', bodyType: 'male' })

  const { scrollWidth, clientWidth } = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    clientWidth: document.documentElement.clientWidth,
  }))
  expect(scrollWidth).toBeLessThanOrEqual(clientWidth + 1)
})

// ---------------------------------------------------------------------------
// The guard
// ---------------------------------------------------------------------------

test('the workspace cannot be reached without answering', async ({ page }) => {
  await page.goto('/app')
  await expect(page).toHaveURL(/\/$/)
  // Redirected to the start, which for a first visit is the welcome screen.
  await expect(page.getByRole('button', { name: 'Measure me' })).toBeVisible()
})

test('the welcome screen leads with the claim, not the technology', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toContainText(/fit you/i)
  await expect(page.getByText(/never leave this device/i)).toBeVisible()
})
