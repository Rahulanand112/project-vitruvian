/** Start the FastAPI development server using the project interpreter. */
import { spawn } from 'node:child_process'

import { assertVenvExists, BACKEND_DIR, venvPython } from './venv.mjs'

assertVenvExists()

const child = spawn(
  venvPython(),
  ['-m', 'uvicorn', 'app.main:app', '--reload', '--host', '127.0.0.1', '--port', '8000'],
  { cwd: BACKEND_DIR, stdio: 'inherit' },
)

child.on('exit', (code) => process.exit(code ?? 0))
