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
 *
 * Two things here exist to make the number stable rather than merely correct
 * on average, because the engine reads a single height off this profile and
 * turns it into a girth:
 *
 * **Sub-pixel edges.** The segmenter returns a *confidence* mask, and
 * MediaPipe hands it back at the input image's resolution after upsampling
 * from the model's own. The result is a soft ramp across each body edge
 * rather than a step. Counting pixels above a threshold throws that ramp
 * away and rounds the edge to whole pixels; interpolating the crossing keeps
 * it. On a hard binary mask the interpolation returns exactly the pixel count
 * it replaces, so this is a strict refinement and not a change of definition.
 *
 * **Band medians.** Each reported sample is the median of every mask row in
 * its slice, not the width of one row. A single row is as noisy as the worst
 * pixel in it: one shadow, one background object brushing the arm, and the
 * chest girth moves. A median over a band is unmoved by a minority of bad
 * rows, which a mean would not be.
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
 * Where, between two samples, the confidence crosses the threshold.
 *
 * `a` is the inside pixel and `b` the outside one. With a binary mask this
 * returns the midpoint between them, which is the same half-pixel the old
 * whole-pixel count implied - so nothing shifts on a hard mask.
 */
function crossing(xInside: number, vInside: number, xOutside: number, vOutside: number): number {
  const span = vInside - vOutside
  if (!Number.isFinite(span) || Math.abs(span) < 1e-9) {
    return (xInside + xOutside) / 2
  }
  const t = (vInside - FOREGROUND_THRESHOLD) / span
  return xInside + Math.min(1, Math.max(0, t)) * (xOutside - xInside)
}

interface Run {
  /** Sub-pixel left and right edges, and the width between them. */
  left: number
  right: number
  width: number
  /** The whole-pixel span, for the arm-contact check. */
  pixels: number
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
): Run | null {
  const rowStart = y * mask.width
  const at = (x: number) => mask.data[rowStart + x]!
  const isForeground = (x: number) => at(x) > FOREGROUND_THRESHOLD

  const refine = (start: number, end: number): Run | null => {
    if (end - start + 1 < MIN_RUN_PIXELS) return null
    // At the image border there is no outside pixel to interpolate against,
    // so the edge stays where the whole-pixel count would have put it.
    const left = start > 0 ? crossing(start, at(start), start - 1, at(start - 1)) : start - 0.5
    const right =
      end < mask.width - 1 ? crossing(end, at(end), end + 1, at(end + 1)) : end + 0.5
    return { left, right, width: right - left, pixels: end - start + 1 }
  }

  const centre = Math.min(mask.width - 1, Math.max(0, Math.round(midlineX)))

  if (isForeground(centre)) {
    let start = centre
    let end = centre
    while (start > 0 && isForeground(start - 1)) start--
    while (end < mask.width - 1 && isForeground(end + 1)) end++
    return refine(start, end)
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

  return best ? refine(best.start, best.end) : null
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

/**
 * The middle value, or the mean of the middle two.
 *
 * Deliberately not a mean. The failure this guards against is a *minority of
 * badly wrong rows* - a shadow misread as body, a chair leg touching the
 * silhouette - and a mean moves with those while a median does not.
 */
export function median(values: number[]): number {
  if (values.length === 0) return 0
  const sorted = [...values].sort((a, b) => a - b)
  const middle = sorted.length >> 1
  return sorted.length % 2 === 1
    ? sorted[middle]!
    : (sorted[middle - 1]! + sorted[middle]!) / 2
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

  // Each sample owns a slice of the subject; every mask row in that slice
  // votes, and the median wins.
  //
  // The floor is one row either side rather than zero. On a well-framed
  // capture the slices are ten or more rows deep and the floor never binds,
  // but on a small mask it would otherwise collapse to a single row - and a
  // single row is exactly the case this is here to protect against. Three
  // rows is the smallest band in which a median can outvote anything.
  const rowsPerSample = subjectRows / (PROFILE_SAMPLES - 1)
  const halfBand = Math.max(1, Math.floor(rowsPerSample / 2))

  const widths: number[] = []
  for (let i = 0; i < PROFILE_SAMPLES; i++) {
    const fraction = i / (PROFILE_SAMPLES - 1)
    const centreRow = bounds.top + fraction * subjectRows

    const sampled: number[] = []
    for (let offset = -halfBand; offset <= halfBand; offset++) {
      const y = Math.round(centreRow) + offset
      if (y < bounds.top || y > bounds.bottom) continue
      const run = runContainingMidline(mask, y, centre)
      if (run) sampled.push(run.width)
    }

    widths.push(sampled.length > 0 ? median(sampled) * horizontalScale : 0)
  }

  const warnings: string[] = []

  // At chest height, compare the torso run against the row's total foreground.
  // If they are nearly equal the arms have merged into the torso, and the
  // chest measurement will read too wide.
  const chestRow = Math.round(bounds.top + 0.24 * subjectRows)
  const chestRun = runContainingMidline(mask, chestRow, centre)
  const chestTotal = rowForegroundCount(mask, chestRow)
  if (chestRun && chestTotal > 0) {
    if (chestRun.pixels / chestTotal > 0.92) {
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
