import { defineConfig, devices } from '@playwright/test'

/**
 * End-to-end tests against the real application.
 *
 * The unit tests mock the workspace, three.js and MediaPipe, because none of
 * those is what they are about. These run the whole thing: a real backend, a
 * real catalogue, a real browser, and a body walked through onboarding into a
 * recommendation. They are the only place the claims about the finished
 * product are actually checked end to end.
 *
 * The backend is assumed to be running (`npm run dev` at the repo root), and
 * the dev server is started here if it is not already up. `reuseExistingServer`
 * matters on Windows, where the model-fetch script and the Vite watcher fight
 * over the same files if two servers are started.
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
    url: 'http://127.0.0.1:5173',
    reuseExistingServer: true,
    timeout: 120_000,
  },
})
