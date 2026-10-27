/**
 * Capture the documentation screenshots in docs/screenshots/.
 *
 *   node scripts/screenshots.mjs
 *
 * A script rather than an npm one-liner because setting an environment
 * variable inline is not portable between cmd, PowerShell and sh, and this
 * repository is developed on Windows and assumed to run elsewhere.
 *
 * The capture tests skip themselves unless CAPTURE_SCREENSHOTS is set, so a
 * normal `npm run test:e2e` does not rewrite committed images.
 */
import { spawn } from 'node:child_process'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const REPO_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const FRONTEND = join(REPO_ROOT, 'frontend')

// `shell: true` on Windows: spawning `npx.cmd` without it raises EINVAL,
// because a .cmd is a shell script rather than an executable.
const child = spawn('npx playwright test screenshots --project=desktop', {
  cwd: FRONTEND,
  stdio: 'inherit',
  shell: true,
  env: { ...process.env, CAPTURE_SCREENSHOTS: '1' },
})

child.on('exit', (code) => process.exit(code ?? 1))
