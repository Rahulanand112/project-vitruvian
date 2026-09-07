import type { NormalizedLandmark } from '@mediapipe/tasks-vision'

import type { SilhouetteMask } from '@/features/capture/mediapipe'
import type { LandmarkPoint, ViewCapture } from '@/lib/types'

/**
 * Turning a segmentation mask into a silhouette width profile.
 *
 * The measurement engine wants, for each height down the body, how wide the
 * *torso* is. A naive row scan gives the full extent of the mask, which at
 * chest height includes the arms - so a person standing with their arms down
 * would measure about 20 cm wider than they are.
 *
 * What is measured instead is the run of foreground pixels containing the
 * body's midline. Where the arms are held slightly away from the body there
 * is a gap of background between arm and torso, and the run stops at the
 * torso edge. This is why the capture guidance asks for arms held out: it is
 * not a stylistic preference, it is what makes the chest measurable.
 */

const FOREGROUND_THRESHOLD = 0.5
const PROFILE_SAMPLES = 201

/** A row must have at least this many foreground pixels to count as body. */
const MIN_RUN_PIXELS = 3

export class SilhouetteError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'SilhouetteError'
  }
}

interface Bounds {
  top: number
  bottom: number
}

function verticalBounds(mask: SilhouetteMask): Bounds {
  let top = -1
  let bottom = -1

  for (let y = 0; y < mask.height; y++) {
    let count = 0
    const rowStart = y * mask.width
    for (let x = 0; x < mask.width; x++) {
      if (mask.data[rowStart + x]! > FOREGROUND_THRESHOLD) count++
    }
    if (count >= MIN_RUN_PIXELS) {
      if (top === -1) top = y
      bottom = y
    }
  }

  if (top === -1 || bottom <= top) {
    throw new SilhouetteError(
      'The person could not be separated from the background. Try a plainer ' +
        'background, or better lighting.',
    )
  }
  return { top, bottom }
}

/**
 * The run of foreground containing `midlineX`.
 *
 * Falls back to the widest run in the row when the midline itself is
 * background - which happens between the legs, and would otherwise report a
 * width of zero.
 */
function runContainingMidline(
  mask: SilhouetteMask,
  y: number,
  midlineX: number,
): { start: number; end: number } | null {
  const rowStart = y * mask.width
  const isForeground = (x: number) => mask.data[rowStart + x]! > FOREGROUND_THRESHOLD

  const centre = Math.min(mask.width - 1, Math.max(0, Math.round(midlineX)))

  if (isForeground(centre)) {
    let start = centre
    let end = centre
    while (start > 0 && isForeground(start - 1)) start--
    while (end < mask.width - 1 && isForeground(end + 1)) end++
    return end - start + 1 >= MIN_RUN_PIXELS ? { start, end } : null
  }

  // Midline is background: take the widest run in this row instead.
  let best: { start: number; end: number } | null = null
  let runStart = -1
  for (let x = 0; x < mask.width; x++) {
    if (isForeground(x)) {
      if (runStart === -1) runStart = x
    } else if (runStart !== -1) {
      const candidate = { start: runStart, end: x - 1 }
      if (!best || candidate.end - candidate.start > best.end - best.start) best = candidate
      runStart = -1
    }
  }
  if (runStart !== -1) {
    const candidate = { start: runStart, end: mask.width - 1 }
    if (!best || candidate.end - candidate.start > best.end - best.start) best = candidate
  }

  return best && best.end - best.start + 1 >= MIN_RUN_PIXELS ? best : null
}

/** Total foreground pixels in a row, used to detect arms touching the torso. */
function rowForegroundCount(mask: SilhouetteMask, y: number): number {
  const rowStart = y * mask.width
  let count = 0
  for (let x = 0; x < mask.width; x++) {
    if (mask.data[rowStart + x]! > FOREGROUND_THRESHOLD) count++
  }
  return count
}

const LEFT_SHOULDER = 11
const RIGHT_SHOULDER = 12
const LEFT_HIP = 23
const RIGHT_HIP = 24

function midlineX(landmarks: NormalizedLandmark[], maskWidth: number): number {
  const points = [LEFT_SHOULDER, RIGHT_SHOULDER, LEFT_HIP, RIGHT_HIP]
    .map((index) => landmarks[index])
    .filter((point): point is NormalizedLandmark => point !== undefined)

  if (points.length === 0) {
    return maskWidth / 2
  }
  const mean = points.reduce((sum, point) => sum + point.x, 0) / points.length
  return mean * maskWidth
}

export interface ExtractionResult {
  capture: ViewCapture
  /** Client-side guidance; not sent to the server. */
  warnings: string[]
}

/**
 * Build a `ViewCapture` from one analysed photograph.
 *
 * Widths are reported in image pixels, and so are the subject bounds, so the
 * server can scale everything from the stated height without knowing anything
 * about the mask's own resolution.
 */
export function extractView(
  view: 'front' | 'side',
  landmarks: NormalizedLandmark[],
  mask: SilhouetteMask,
  imageWidth: number,
  imageHeight: number,
): ExtractionResult {
  const bounds = verticalBounds(mask)
  const verticalScale = imageHeight / mask.height
  const horizontalScale = imageWidth / mask.width

  const centre = midlineX(landmarks, mask.width)
  const subjectRows = bounds.bottom - bounds.top

  const widths: number[] = []
  for (let i = 0; i < PROFILE_SAMPLES; i++) {
    const fraction = i / (PROFILE_SAMPLES - 1)
    const y = Math.min(
      mask.height - 1,
      Math.max(0, Math.round(bounds.top + fraction * subjectRows)),
    )
    const run = runContainingMidline(mask, y, centre)
    widths.push(run ? (run.end - run.start + 1) * horizontalScale : 0)
  }

  const warnings: string[] = []

  // At chest height, compare the torso run against the row's total foreground.
  // If they are nearly equal the arms have merged into the torso, and the
  // chest measurement will read too wide.
  const chestRow = Math.round(bounds.top + 0.24 * subjectRows)
  const chestRun = runContainingMidline(mask, chestRow, centre)
  const chestTotal = rowForegroundCount(mask, chestRow)
  if (chestRun && chestTotal > 0) {
    const runPixels = chestRun.end - chestRun.start + 1
    if (runPixels / chestTotal > 0.92) {
      warnings.push(
        'Your arms look like they are touching your body. Hold them a little away ' +
          'from your sides so the chest can be measured separately from the arms.',
      )
    }
  }

  const framingFill = (subjectRows * verticalScale) / imageHeight
  if (framingFill < 0.55) {
    warnings.push(
      'You fill less than half the frame. Moving closer, or turning the phone ' +
        'upright, will make the measurements more precise.',
    )
  }

  const points: LandmarkPoint[] = landmarks.map((landmark, index) => ({
    index,
    x: landmark.x,
    y: landmark.y,
    z: landmark.z,
    // MediaPipe reports one visibility figure; presence is mirrored from it
    // rather than invented, and the backend weighs them together anyway.
    visibility: clampUnit(landmark.visibility),
    presence: clampUnit(landmark.visibility),
  }))

  return {
    capture: {
      view,
      image_width_px: imageWidth,
      image_height_px: imageHeight,
      subject_top_px: bounds.top * verticalScale,
      subject_bottom_px: Math.min(imageHeight, bounds.bottom * verticalScale),
      widths_px: widths,
      landmarks: points,
    },
    warnings,
  }
}

function clampUnit(value: number | undefined): number {
  if (value === undefined || !Number.isFinite(value)) return 0
  return Math.min(1, Math.max(0, value))
}
