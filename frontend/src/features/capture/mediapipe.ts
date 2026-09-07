import {
  FilesetResolver,
  ImageSegmenter,
  PoseLandmarker,
  type NormalizedLandmark,
} from '@mediapipe/tasks-vision'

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
const POSE_MODEL = '/models/pose_landmarker_full.task'
const SEGMENTER_MODEL = '/models/selfie_segmenter.tflite'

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
}

/** Run both models over one image. */
export async function analyseImage(
  image: ImageBitmap | HTMLImageElement,
): Promise<InferenceResult> {
  const { pose, segmenter } = await loadModels()

  const poseResult = pose.detect(image)
  const landmarks = poseResult.landmarks[0]
  if (!landmarks || landmarks.length === 0) {
    throw new NoPersonDetectedError()
  }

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

  return { landmarks, mask }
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
