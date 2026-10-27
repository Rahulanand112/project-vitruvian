import { FilesetResolver, PoseLandmarker } from '@mediapipe/tasks-vision'

/**
 * Compare the pose model variants on cost, and say plainly what it cannot compare.
 *
 * Run it from the browser console on a page of this app:
 *
 *     const { comparePoseModels } = await import('/src/features/capture/modelBench.ts')
 *     console.table(await comparePoseModels())
 *
 * and with your own photographs, which never leave the page:
 *
 *     console.table(await comparePoseModels({ image: myImageBitmap }))
 *
 * **What this measures:** download size, model load time, and - given a
 * photograph with a person in it - median inference latency per image, on
 * whatever machine runs it.
 *
 * On the placeholder scene, with nobody to find, the landmark stage never
 * runs and the latency figure means nothing; the report says so rather than
 * letting the number be quoted. Load time and size are measured either way.
 *
 * Measured on the development machine: `full` is 9.0 MB, `heavy` is 29.2 MB.
 * First load, including the download, was 263 ms against 1034 ms. Loaded
 * again from the browser cache both sat near 400 ms, so almost all of that
 * gap is transfer rather than initialisation - which is the figure that
 * matters, because it is paid once per visitor on whatever connection they
 * have. `loadMs` therefore means different things on a cold and a warm run,
 * and a run worth quoting is one with the cache cleared.
 *
 * A 3.2x download for a benefit this harness cannot weigh, which is why the
 * default is unchanged.
 *
 * **What this does not measure: accuracy.** Deciding whether `heavy` places
 * landmarks better than `full` needs photographs of people whose real
 * measurements are known, and this project has none - which is the same
 * reason it reports no accuracy figure anywhere else. With an `image`
 * supplied this reports how far apart the two variants place the landmarks
 * that matter, which is a measure of *disagreement*, not of correctness: it
 * can tell you the choice matters for a given photograph, and cannot tell you
 * which one to believe.
 *
 * This exists because the alternative was an argument. The project already
 * carries one set of performance figures that nobody could reproduce; a
 * committed harness is how that is not repeated.
 */

export type PoseVariant = 'full' | 'heavy'

/** Landmarks every measurement depends on. Disagreement elsewhere is noise. */
const LOAD_BEARING = [11, 12, 13, 14, 15, 16, 23, 24]

export interface PoseModelReport {
  variant: PoseVariant
  sizeMB: number | null
  loadMs: number
  medianInferenceMs: number
  landmarksFound: boolean
  /**
   * Whether `medianInferenceMs` describes a real capture.
   *
   * False when no person was detected. The pose task is two stages - detect a
   * person, then refine 33 landmarks on them - and the second never runs when
   * the first finds nothing. The timing then covers detection alone and
   * understates a real capture, by an amount that is itself the thing being
   * compared. Supply an `image` containing a person for a figure worth
   * quoting.
   */
  inferenceRepresentative: boolean
  /**
   * Mean distance from the other variant's landmarks, as a percentage of
   * image diagonal. Null unless an image with a detectable person was given
   * and both variants found one.
   */
  meanDisagreementPct: number | null
}

function placeholderScene(width = 1200, height = 1600): ImageBitmap {
  const canvas = new OffscreenCanvas(width, height)
  const context = canvas.getContext('2d')!
  const sky = context.createLinearGradient(0, 0, 0, height)
  sky.addColorStop(0, '#dfe6ee')
  sky.addColorStop(1, '#aab6c4')
  context.fillStyle = sky
  context.fillRect(0, 0, width, height)
  return canvas.transferToImageBitmap()
}

async function sizeMB(url: string): Promise<number | null> {
  try {
    const response = await fetch(url, { method: 'HEAD' })
    const length = Number(response.headers.get('content-length'))
    return Number.isFinite(length) && length > 0 ? +(length / 1048576).toFixed(1) : null
  } catch {
    return null
  }
}

function median(values: number[]): number {
  const sorted = [...values].sort((a, b) => a - b)
  const middle = sorted.length >> 1
  return sorted.length % 2 === 1
    ? sorted[middle]!
    : (sorted[middle - 1]! + sorted[middle]!) / 2
}

export async function comparePoseModels(
  options: { image?: ImageBitmap | HTMLImageElement; runs?: number } = {},
): Promise<PoseModelReport[]> {
  const runs = options.runs ?? 12
  // Only a scene we made ourselves is ours to release; a caller's image is
  // theirs and may well be drawn on screen.
  const placeholder = options.image ? null : placeholderScene()
  const image = options.image ?? placeholder!
  const vision = await FilesetResolver.forVisionTasks('/mediapipe-wasm')

  const reports: PoseModelReport[] = []
  const landmarksByVariant = new Map<PoseVariant, { x: number; y: number }[]>()

  for (const variant of ['full', 'heavy'] as const) {
    const url = `/models/pose_landmarker_${variant}.task`

    const startedLoad = performance.now()
    let pose: PoseLandmarker
    try {
      pose = await PoseLandmarker.createFromOptions(vision, {
        baseOptions: { modelAssetPath: url, delegate: 'GPU' },
        runningMode: 'IMAGE',
        numPoses: 1,
      })
    } catch {
      // Not downloaded. `npm run fetch:models -- --all` fetches the optional
      // ones; skipping is the honest result rather than a zero.
      continue
    }
    const loadMs = performance.now() - startedLoad

    // Warm-up, discarded: the first call pays for shader compilation and
    // would otherwise land in the sample and dominate it.
    const warm = pose.detect(image)
    const found = warm.landmarks.length > 0
    if (found && warm.landmarks[0]) {
      landmarksByVariant.set(
        variant,
        warm.landmarks[0].map((point) => ({ x: point.x, y: point.y })),
      )
    }

    const samples: number[] = []
    for (let i = 0; i < runs; i++) {
      const started = performance.now()
      pose.detect(image)
      samples.push(performance.now() - started)
    }
    pose.close()

    reports.push({
      variant,
      sizeMB: await sizeMB(url),
      loadMs: Math.round(loadMs),
      medianInferenceMs: +median(samples).toFixed(1),
      landmarksFound: found,
      inferenceRepresentative: found,
      meanDisagreementPct: null,
    })
  }

  const full = landmarksByVariant.get('full')
  const heavy = landmarksByVariant.get('heavy')
  if (full && heavy) {
    const distances = LOAD_BEARING.map((index) => {
      const a = full[index]
      const b = heavy[index]
      if (!a || !b) return null
      return Math.hypot(a.x - b.x, a.y - b.y)
    }).filter((value): value is number => value !== null)

    if (distances.length > 0) {
      // Normalised coordinates, so this is already a fraction of the frame.
      const mean = distances.reduce((sum, d) => sum + d, 0) / distances.length
      for (const report of reports) {
        report.meanDisagreementPct = +(mean * 100).toFixed(2)
      }
    }
  }

  placeholder?.close()
  return reports
}
