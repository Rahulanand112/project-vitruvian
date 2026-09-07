/**
 * One-command project setup, identical on Windows and macOS.
 *
 *   npm run setup
 *
 * Creates the backend virtual environment with Python 3.11, installs backend
 * and frontend dependencies, and creates .env from the template if missing.
 */
import { spawnSync } from 'node:child_process'
import { copyFileSync, existsSync } from 'node:fs'
import { join } from 'node:path'

import { BACKEND_DIR, REPO_ROOT, venvPython, VENV_DIR } from './venv.mjs'

const REQUIRED_PY = '3.11'

function run(command, args, options = {}) {
  console.log(`\n> ${command} ${args.join(' ')}`)
  const result = spawnSync(command, args, { stdio: 'inherit', ...options })
  if (result.status !== 0) {
    console.error(`\nFailed: ${command} ${args.join(' ')}`)
    process.exit(result.status ?? 1)
  }
}

/** Find a Python 3.11 launcher on either platform. */
function findPython() {
  const candidates =
    process.platform === 'win32'
      ? [['py', ['-3.11']], ['python3.11', []], ['python', []]]
      : [['python3.11', []], ['python3', []], ['python', []]]

  for (const [bin, prefix] of candidates) {
    const probe = spawnSync(bin, [...prefix, '--version'], { encoding: 'utf8' })
    if (probe.status === 0 && probe.stdout.includes(REQUIRED_PY)) {
      return { bin, prefix }
    }
  }

  console.error(
    `\n  Python ${REQUIRED_PY} was not found.\n` +
      '  Windows:  winget install Python.Python.3.11\n' +
      '  macOS:    brew install python@3.11\n' +
      '  (The macOS system Python 3.9 is not supported.)\n',
  )
  process.exit(1)
}

console.log('Project Vitruvian - setup\n' + '='.repeat(30))

if (!existsSync(VENV_DIR)) {
  const { bin, prefix } = findPython()
  run(bin, [...prefix, '-m', 'venv', VENV_DIR])
} else {
  console.log('\nVirtual environment already present - reusing it.')
}

run(venvPython(), ['-m', 'pip', 'install', '--upgrade', 'pip', '--quiet'])
run(venvPython(), ['-m', 'pip', 'install', '-r', join(BACKEND_DIR, 'requirements-dev.txt')])

run('npm', ['install'], { cwd: join(REPO_ROOT, 'frontend'), shell: process.platform === 'win32' })

const envFile = join(REPO_ROOT, '.env')
if (!existsSync(envFile)) {
  copyFileSync(join(REPO_ROOT, '.env.example'), envFile)
  console.log('\nCreated .env from .env.example')
}

console.log('\nSetup complete. Start the app with:  npm run dev\n')
