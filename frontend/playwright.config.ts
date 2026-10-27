import { defineConfig, devices } from '@playwright/test'
import { fileURLToPath } from 'node:url'

/**
 * End-to-end tests against the real application.
 *
 * The unit tests mock the workspace, three.js and MediaPipe, because none of
 * those is what they are about. These run the whole thing: a real backend, a
 * real catalogue, a real browser, and a body walked through onboarding into a
 * recommendation. They are the only place the claims about the finished
 * product are actually checked end to end.
 *
 * The whole stack is started from the repo root, so `npm run test:e2e` works
 * from cold. Running only the frontend was a trap: Vite comes up, Playwright
 * calls it ready, and every test then fails with a proxy error about port
 * 8000 rather than anything to do with the test.
 *
 * The readiness check therefore asks for `/api/health` *through* the proxy,
 * which is the only request that proves both halves are actually up.
 * `reuseExistingServer` keeps a stack you already have running, which also
 * matters on Windows, where the model-fetch script and the Vite watcher fight
 * over the same files if two are started.
 */
export default defineConfig({
  testDir: './e2e',
  // Generous: the first test pays for a cold Vite transform of three.js.
  timeout: 60_000,
  expect: { timeout: 15_000 },
  fullyParallel: false,
  workers: 1,
  reporter: process.env['CI'] ? 'list' : [['list'], ['html', { open: 'never' }]],

  use: {
    baseURL: 'http://127.0.0.1:5173',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },

  projects: [
    {
      name: 'desktop',
      use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } },
    },
    {
      // 390px is an iPhone 14; the layout is checked down to 360 in the
      // overflow test, which is the narrowest phone still in common use.
      name: 'mobile',
      use: { ...devices['Pixel 7'], viewport: { width: 390, height: 844 } },
    },
  ],

  webServer: {
    command: 'npm run dev',
    cwd: fileURLToPath(new URL('..', import.meta.url)),
    url: 'http://127.0.0.1:5173/api/health',
    reuseExistingServer: true,
    timeout: 180_000,
    stdout: 'ignore',
  },
})
