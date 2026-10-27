import {
  FilesetResolver,
  ImageSegmenter,
  PoseLandmarker,
  type NormalizedLandmark,
} from '@mediapipe/tasks-vision'

import {
  combinePasses,
  stabilityFactor,
  unmirror,
} from '@/features/capture/ensemble'

/**
 * Pose and segmentation inference, running in the browser.
 *
 * This is where the project's privacy claim is actually kept: the models run
 * here, on the user's machine, and the photographs never leave it. What
 * crosses to the server is landmark coordinates and a silhouette width
 * profile - numbers, not pixels.
 *
 * Assets are served from the app's own origin (see `npm run fetch:models`)
 * rather than a CDN, so a demo cannot fail because a third-party host is
 * unreachable.
 */

const WASM_PATH = '/mediapipe-wasm'
const SEGMENTER_MODEL = '/models/selfie_segmenter.tflite'

/**
 * Which pose variant to run.
 *
 * MediaPipe publishes three, in increasing size: lite, full and heavy. This
 * project uses `full` and has **not measured** whether `heavy` places
 * landmarks any better, because measuring that needs photographs of people
 * whose real measurements are known, and this project has none. The option is
 * here so the comparison can be run rather than argued about; the default is
 * not a claim that `full` is as good.
 *
 * What *is* measured is the cost: `heavy` is 29.2 MB against 9.0 MB, and its
 * inference is slower in proportion. Since a capture is a handful of
 * single-image calls that the user waits on once, latency is close to
 * irrelevant here - the download is the real price.
 *
 * Set `VITE_POSE_MODEL=heavy` and run `npm run fetch:models -- --all`.
 */
const POSE_VARIANT = import.meta.env['VITE_POSE_MODEL'] === 'heavy' ? 'heavy' : 'full'
const POSE_MODEL = `/models/pose_landmarker_${POSE_VARIANT}.task`

/** Which pose variant is in use, for the capture panel to report. */
export const poseVariant = (): string => POSE_VARIANT

export class ModelLoadError extends Error {
  constructor(cause: unknown) {
    super(
      'The pose models could not be loaded. Run "npm run fetch:models" to download them.',
    )
    this.name = 'ModelLoadError'
    this.cause = cause
  }
}

export interface VisionModels {
  pose: PoseLandmarker
  segmenter: ImageSegmenter
}

let loading: Promise<VisionModels> | null = null

/**
 * Load both models once and reuse them.
 *
 * Loading costs several seconds and ~9 MB, so it is done lazily on first use
 * and the promise is cached - concurrent callers share one load rather than
 * starting two.
 */
export function loadModels(): Promise<VisionModels> {
  loading ??= createModels().catch((error: unknown) => {
    // Clear the cache so a later attempt can retry rather than replaying the
    // rejected promise forever.
    loading = null
    throw new ModelLoadError(error)
  })
  return loading
}

async function createModels(): Promise<VisionModels> {
  const vision = await FilesetResolver.forVisionTasks(WASM_PATH)

  // GPU delegate where available; the integrated graphics this is developed
  // on handles it comfortably. A CPU fallback keeps the app usable on
  // machines where WebGL is unavailable or blocked.
  const withDelegate = async <T>(
    create: (delegate: 'GPU' | 'CPU') => Promise<T>,
  ): Promise<T> => {
    try {
      return await create('GPU')
    } catch {
      return await create('CPU')
    }
  }

  const pose = await withDelegate((delegate) =>
    PoseLandmarker.createFromOptions(vision, {
      baseOptions: { modelAssetPath: POSE_MODEL, delegate },
      runningMode: 'IMAGE',
      numPoses: 1,
      minPoseDetectionConfidence: 0.5,
      minPosePresenceConfidence: 0.5,
    }),
  )

  const segmenter = await withDelegate((delegate) =>
    ImageSegmenter.createFromOptions(vision, {
      baseOptions: { modelAssetPath: SEGMENTER_MODEL, delegate },
      runningMode: 'IMAGE',
      outputConfidenceMasks: true,
      outputCategoryMask: false,
    }),
  )

  return { pose, segmenter }
}

/** A copy of the person-probability mask, safe to use after inference. */
export interface SilhouetteMask {
  data: Float32Array
  width: number
  height: number
}

export class NoPersonDetectedError extends Error {
  constructor() {
    super(
      'No person was detected in this photograph. Make sure your whole body is ' +
        'visible, well lit, and against a background you contrast with.',
    )
    this.name = 'NoPersonDetectedError'
  }
}

export interface InferenceResult {
  landmarks: NormalizedLandmark[]
  mask: SilhouetteMask
  /**
   * How far apart the two pose passes placed the measurement landmarks, as a
   * fraction of image size, and what that does to confidence.
   *
   * Reported rather than folded silently into a number, because a capture the
   * model could not place twice the same way should say so.
   */
  stability: {
    meanDisagreement: number
    worstDisagreement: number
    factor: number
    ensembled: boolean
  }
}

/** Draw the image mirrored, so the pose model can be asked a second time. */
function mirrorOf(image: ImageBitmap | HTMLImageElement): OffscreenCanvas | null {
  const width = 'width' in image ? image.width : 0
  const height = 'height' in image ? image.height : 0
  if (!width || !height) return null

  try {
    const canvas = new OffscreenCanvas(width, height)
    const context = canvas.getContext('2d')
    if (!context) return null
    context.translate(width, 0)
    context.scale(-1, 1)
    context.drawImage(image as CanvasImageSource, 0, 0)
    return canvas
  } catch {
    // OffscreenCanvas is not everywhere. A single pass is still a valid
    // capture; it just reports no stability figure.
    return null
  }
}

/** Run both models over one image. */
export async function analyseImage(
  image: ImageBitmap | HTMLImageElement,
): Promise<InferenceResult> {
  const { pose, segmenter } = await loadModels()

  const poseResult = pose.detect(image)
  const primary = poseResult.landmarks[0]
  if (!primary || primary.length === 0) {
    throw new NoPersonDetectedError()
  }

  // A second pass on the mirrored image. A pose model is not symmetric, so
  // the two disagree slightly - the midpoint is a better estimate than
  // either, and the distance between them is a stability figure derived from
  // the model's own behaviour rather than its opinion of itself.
  let mirroredLandmarks: NormalizedLandmark[] | null = null
  const mirror = mirrorOf(image)
  if (mirror) {
    try {
      const flipped = pose.detect(mirror as unknown as ImageBitmap).landmarks[0]
      if (flipped && flipped.length === primary.length) {
        mirroredLandmarks = unmirror(flipped)
      }
    } catch {
      // The mirrored pass is an improvement, not a requirement.
    }
  }

  const ensemble = combinePasses(primary, mirroredLandmarks)
  const landmarks = ensemble.landmarks

  const mask = await new Promise<SilhouetteMask>((resolve, reject) => {
    segmenter.segment(image, (result) => {
      const confidence = result.confidenceMasks?.[0]
      if (!confidence) {
        reject(new NoPersonDetectedError())
        return
      }

      // The mask is released when this callback returns, so the pixels must
      // be copied out here rather than referenced later.
      const copied = new Float32Array(confidence.getAsFloat32Array())
      resolve({ data: copied, width: confidence.width, height: confidence.height })
    })
  })

  return {
    landmarks,
    mask,
    stability: {
      meanDisagreement: ensemble.meanDisagreement,
      worstDisagreement: ensemble.worstDisagreement,
      factor: stabilityFactor(ensemble.meanDisagreement),
      ensembled: ensemble.ensembled,
    },
  }
}

/** Release the models. Called when the capture flow is finished with them. */
export function disposeModels(): void {
  const pending = loading
  loading = null
  if (!pending) return

  void pending
    .then(({ pose, segmenter }) => {
      pose.close()
      segmenter.close()
    })
    .catch(() => {
      // Nothing to release if loading failed.
    })
}
