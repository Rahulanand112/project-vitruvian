/**
 * Vendor the MediaPipe assets the browser needs.
 *
 *   node scripts/fetch-models.mjs
 *
 * Two kinds of asset are handled:
 *
 *   1. Model files (~10 MB total), downloaded from Google's model store.
 *   2. The WebAssembly runtime, copied out of node_modules.
 *
 * Both are served from the app's own origin rather than a CDN. A demo that
 * depends on a third-party CDN being reachable is a demo that can fail in the
 * room, and the models are git-ignored so the repository stays small.
 *
 * Downloads are skipped when the file already exists and is non-empty.
 *
 * Run this with the dev server stopped. The WebAssembly runtime is copied
 * into a directory Vite watches, and on Windows overwriting a file that the
 * watcher holds open raises EBUSY and takes the dev server down with it.
 */
import { createWriteStream } from 'node:fs'
import { cp, mkdir, stat, unlink } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { Readable } from 'node:stream'
import { pipeline } from 'node:stream/promises'
import { fileURLToPath } from 'node:url'

const REPO_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const FRONTEND = join(REPO_ROOT, 'frontend')
const MODEL_DIR = join(FRONTEND, 'public', 'models')
const WASM_DEST = join(FRONTEND, 'public', 'mediapipe-wasm')
const WASM_SRC = join(FRONTEND, 'node_modules', '@mediapipe', 'tasks-vision', 'wasm')

/**
 * Pinned to explicit model versions. "latest" would mean the numbers this
 * project reports could change without a code change, which is not acceptable
 * for a system that has to explain where its measurements came from.
 */
const OPTIONAL = new Set(['pose_landmarker_heavy.task'])

/**
 * Optional models are fetched only with `--all`.
 *
 * The heavy pose model is three times the size of the one the app uses by
 * default, and no accuracy comparison between them has been made by this
 * project - there are no ground-truth photographs to make one with. Shipping
 * it by default would be paying a known cost for an unmeasured benefit. It is
 * listed here so the comparison can be run (see docs/MEASUREMENT_MODEL.md),
 * not because it is recommended.
 */
const MODELS = [
  {
    file: 'pose_landmarker_full.task',
    url: 'https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task',
    purpose: '33 body landmarks with world coordinates',
    licence: 'Apache-2.0',
  },
  {
    file: 'pose_landmarker_heavy.task',
    url: 'https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_heavy/float16/1/pose_landmarker_heavy.task',
    purpose: 'optional: the largest pose variant, for comparison only',
    licence: 'Apache-2.0',
  },
  {
    // The binary person/background segmenter, not the multiclass model.
    // Silhouette extraction only needs the outline, and this is ~60x smaller
    // (250 KB against 15.6 MB) with correspondingly faster inference on
    // integrated graphics. The multiclass model's per-body-part classes would
    // add nothing here, since every class inside the outline is still body.
    file: 'selfie_segmenter.tflite',
    url: 'https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter/float16/latest/selfie_segmenter.tflite',
    purpose: 'person silhouette for width and depth extraction',
    licence: 'Apache-2.0',
  },
]

async function exists(path) {
  try {
    const info = await stat(path)
    return info.size > 0
  } catch {
    return false
  }
}

function megabytes(bytes) {
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

async function download({ file, url, purpose }) {
  const destination = join(MODEL_DIR, file)

  if (await exists(destination)) {
    const info = await stat(destination)
    console.log(`  ${file} — already present (${megabytes(info.size)})`)
    return
  }

  process.stdout.write(`  ${file} — downloading… `)
  const response = await fetch(url)
  if (!response.ok || !response.body) {
    throw new Error(`failed to download ${file}: HTTP ${response.status}`)
  }

  try {
    await pipeline(Readable.fromWeb(response.body), createWriteStream(destination))
  } catch (error) {
    // A partial file is worse than no file: it would be served to the browser
    // and fail at model-load time with a confusing error.
    await unlink(destination).catch(() => {})
    throw error
  }

  const info = await stat(destination)
  console.log(`${megabytes(info.size)}  (${purpose})`)
}

async function main() {
  console.log('MediaPipe assets\n' + '='.repeat(40))

  await mkdir(MODEL_DIR, { recursive: true })

  if (!(await exists(join(WASM_SRC, 'vision_wasm_internal.wasm')))) {
    console.error('\n  @mediapipe/tasks-vision is not installed. Run: npm run setup\n')
    process.exit(1)
  }

  console.log('\nModels:')
  const wanted = process.argv.includes('--all')
    ? MODELS
    : MODELS.filter((model) => !OPTIONAL.has(model.file))

  for (const model of wanted) {
    await download(model)
  }
  if (wanted.length < MODELS.length) {
    console.log(
      `  skipped ${MODELS.length - wanted.length} optional model(s); ` +
        `pass --all to fetch them`,
    )
  }

  console.log('\nWebAssembly runtime:')
  await cp(WASM_SRC, WASM_DEST, { recursive: true })
  console.log(`  copied to public/mediapipe-wasm`)

  console.log('\nDone. Assets are git-ignored and served from the app origin.\n')
}

main().catch((error) => {
  console.error(`\n  ${error.message}\n`)
  process.exit(1)
})
