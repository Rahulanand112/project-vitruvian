/**
 * Start the FastAPI development server using the project interpreter.
 *
 * Auto-reload is **off by default**, deliberately. On this project's Windows
 * setup uvicorn's reloader detects a change, logs "Reloading...", and then
 * never starts the replacement worker - so the old process keeps serving old
 * code indefinitely. That failure is silent: the server answers normally, it
 * just answers with the previous version, which is far more costly to debug
 * than restarting by hand.
 *
 * Pass --watch to opt in:
 *
 *     node scripts/dev-backend.mjs --watch
 */
import { spawn } from 'node:child_process'

import { assertVenvExists, BACKEND_DIR, venvPython } from './venv.mjs'

assertVenvExists()

const watch = process.argv.includes('--watch')

const args = ['-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8000']
if (watch) args.push('--reload')

if (!watch) {
  console.log('Backend starting without auto-reload. Restart to pick up changes.')
}

const child = spawn(venvPython(), args, { cwd: BACKEND_DIR, stdio: 'inherit' })

child.on('exit', (code) => process.exit(code ?? 0))
