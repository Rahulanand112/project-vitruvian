/**
 * Resolve paths inside the backend virtual environment.
 *
 * Windows puts executables in `.venv/Scripts` with an `.exe` suffix; macOS and
 * Linux use `.venv/bin`. Every script that needs the project interpreter goes
 * through here so no platform check is duplicated.
 */
import { existsSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const REPO_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..')
export const BACKEND_DIR = join(REPO_ROOT, 'backend')
export const VENV_DIR = join(BACKEND_DIR, '.venv')

const isWindows = process.platform === 'win32'

/** Absolute path to an executable inside the venv (e.g. "python", "uvicorn"). */
export function venvBin(name) {
  const dir = isWindows ? 'Scripts' : 'bin'
  const file = isWindows ? `${name}.exe` : name
  return join(VENV_DIR, dir, file)
}

export const venvPython = () => venvBin('python')

export function assertVenvExists() {
  if (!existsSync(venvPython())) {
    console.error(
      '\n  The backend virtual environment is missing.\n' +
        '  Run:  npm run setup\n',
    )
    process.exit(1)
  }
}

export { REPO_ROOT }
