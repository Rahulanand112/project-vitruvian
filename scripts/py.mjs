/**
 * Run a module with the project interpreter from any platform.
 *
 *   node scripts/py.mjs -m pytest
 *
 * Commands run with `backend/` as the working directory so pytest, ruff and
 * mypy resolve `app` and `tests` without extra configuration.
 */
import { spawn } from 'node:child_process'

import { assertVenvExists, BACKEND_DIR, venvPython } from './venv.mjs'

assertVenvExists()

const child = spawn(venvPython(), process.argv.slice(2), {
  cwd: BACKEND_DIR,
  stdio: 'inherit',
})

child.on('exit', (code) => process.exit(code ?? 0))
