/**
 * Build a distributable archive of the project.
 *
 *   npm run package
 *
 * Produces `dist/project-vitruvian.zip` containing everything needed to run
 * the application with one command and nothing else installed but Python.
 *
 * What is included and why:
 *
 * - `frontend/dist` — the interface, already built. This is what removes the
 *   Node.js requirement for someone who only wants to *run* the project.
 * - `backend` source, tests and the pinned lock file.
 * - `frontend` source, so the archive is the whole project rather than a
 *   binary drop. It is a coursework submission; the source is the point.
 * - the seeded database, so the first run has a catalogue immediately.
 *
 * What is excluded:
 *
 * - `node_modules` and `.venv` — neither is portable. A virtualenv hard-codes
 *   absolute paths, and `node_modules` contains platform-specific native
 *   binaries, so shipping them would produce an archive that works on exactly
 *   one machine.
 * - `frontend/public/models` — the MediaPipe assets, ~44 MB, already present
 *   in `frontend/dist`. A developer who wants to run the Vite dev server gets
 *   them back with `npm run fetch:models`.
 */

import { spawnSync } from 'node:child_process'
import { existsSync, mkdirSync, rmSync, statSync } from 'node:fs'
import { join } from 'node:path'

import { REPO_ROOT } from './venv.mjs'

// `--with-history` keeps .git in the archive, so the project can move to
// another machine with its full commit history intact and no remote needed.
const WITH_HISTORY = process.argv.includes('--with-history')

const OUT_DIR = join(REPO_ROOT, 'dist')
const STAGE = join(OUT_DIR, 'project-vitruvian')
const ARCHIVE = join(
  OUT_DIR,
  WITH_HISTORY ? 'project-vitruvian-full.zip' : 'project-vitruvian.zip',
)

/**
 * Directory names excluded wherever they appear.
 *
 * Names, not paths, on purpose: `node_modules` exists at the repository root
 * *and* under `frontend`, and excluding only the root one means quietly
 * copying tens of thousands of files into the archive.
 */
const EXCLUDE_NAMES = [
  'node_modules',
  '.venv',
  ...(WITH_HISTORY ? [] : ['.git']),
  '__pycache__',
  '.pytest_cache',
  '.mypy_cache',
  '.ruff_cache',
  '.vite',
]

/** Excluded at one specific location only. */
const EXCLUDE_PATHS = [
  // The output directory itself. `frontend/dist` is a different path and is
  // deliberately kept - it is what removes the Node requirement.
  'dist',
  'frontend/public/models',
  'frontend/public/mediapipe-wasm',
]

function run(command, args, options = {}) {
  const result = spawnSync(command, args, { stdio: 'inherit', cwd: REPO_ROOT, ...options })
  if (result.status !== 0) {
    console.error(`\nFailed: ${command} ${args.join(' ')}`)
    process.exit(result.status ?? 1)
  }
}

function humanSize(path) {
  const bytes = statSync(path).size
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

// The archive is only useful if the interface inside it is current, so the
// build is part of packaging rather than a step to remember beforehand.
console.log('\n  Building the frontend...')
run('npm', ['--prefix', 'frontend', 'run', 'build'], {
  shell: process.platform === 'win32',
})

if (!existsSync(join(REPO_ROOT, 'frontend', 'dist', 'index.html'))) {
  console.error('\n  The frontend build produced no index.html. Stopping.')
  process.exit(1)
}

console.log('\n  Staging files...')
rmSync(STAGE, { recursive: true, force: true })
mkdirSync(STAGE, { recursive: true })

// robocopy on Windows, rsync elsewhere: both understand directory excludes,
// which keeps the staging step a single call rather than a manual file walk.
if (process.platform === 'win32') {
  // Bare names match at any depth; joined paths match one location only.
  const excludeDirs = [
    ...EXCLUDE_NAMES.flatMap((name) => ['/XD', name]),
    ...EXCLUDE_PATHS.flatMap((path) => ['/XD', join(REPO_ROOT, path)]),
  ]
  const result = spawnSync(
    'robocopy',
    [REPO_ROOT, STAGE, '/E', '/NFL', '/NDL', '/NJH', '/NJS', '/NP', ...excludeDirs],
    { stdio: 'inherit', cwd: REPO_ROOT },
  )
  // robocopy exits 0-7 for success; 8 and above are real failures.
  if ((result.status ?? 0) >= 8) {
    console.error('\n  Staging failed.')
    process.exit(1)
  }
} else {
  const excludes = [...EXCLUDE_NAMES, ...EXCLUDE_PATHS].flatMap((name) => [
    '--exclude',
    name,
  ])
  run('rsync', ['-a', ...excludes, `${REPO_ROOT}/`, `${STAGE}/`])
}

console.log('  Compressing...')
rmSync(ARCHIVE, { force: true })

if (process.platform === 'win32') {
  // ZipFile.CreateFromDirectory rather than Compress-Archive: the latter takes
  // many minutes on an archive this size, where this takes seconds.
  run('powershell', [
    '-NoProfile',
    '-Command',
    `Add-Type -AssemblyName System.IO.Compression.FileSystem; ` +
      `[System.IO.Compression.ZipFile]::CreateFromDirectory(` +
      `'${STAGE}', '${ARCHIVE}', ` +
      `[System.IO.Compression.CompressionLevel]::Optimal, $true)`,
  ])
} else {
  run('zip', ['-qr', ARCHIVE, 'project-vitruvian'], { cwd: OUT_DIR })
}

rmSync(STAGE, { recursive: true, force: true })

console.log(`\n  Done.  ${ARCHIVE}  (${humanSize(ARCHIVE)})`)
console.log('  To run it: unzip, then  python start.py\n')
