import type { NormalizedLandmark } from '@mediapipe/tasks-vision'

/**
 * Running the pose model twice and asking whether it agrees with itself.
 *
 * A single inference gives one answer and a confidence the model assigns to
 * its own output. That confidence says how visible the model thinks a point
 * is; it says nothing about whether the point is in the right place. Those
 * are different questions, and the second one is the one that matters for a
 * measurement.
 *
 * So the image is run twice: once as given, once mirrored, with the result
 * flipped back. A pose model is not symmetric - it is trained on photographs
 * of people, and people are photographed in habitual ways - so the two passes
 * disagree slightly, and *where* they disagree is informative. The midpoint
 * is a better estimate than either, and the distance between them is a
 * stability figure derived from the model's actual behaviour rather than from
 * its opinion of itself.
 *
 * This is test-time augmentation, which is a standard technique and not a
 * clever one. What it is not is a way of making landmarks exact: it reduces
 * variance, it cannot remove bias, and if both passes are wrong in the same
 * direction they will agree confidently. The stability figure is reported
 * rather than folded invisibly into a score, so a capture that the model is
 * unsure about says so.
 */

/**
 * MediaPipe's left/right landmark pairs.
 *
 * Mirroring an image swaps the subject's left and right, so the landmark
 * indices have to be swapped back or every pair ends up on the wrong side -
 * which would look like a enormous disagreement rather than a mirrored image.
 */
const MIRROR_PAIRS: readonly (readonly [number, number])[] = [
  [1, 4],
  [2, 5],
  [3, 6],
  [7, 8],
  [9, 10],
  [11, 12],
  [13, 14],
  [15, 16],
  [17, 18],
  [19, 20],
  [21, 22],
  [23, 24],
  [25, 26],
  [27, 28],
  [29, 30],
  [31, 32],
]

/** Landmarks a measurement actually depends on. */
export const LOAD_BEARING = [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28] as const

export interface EnsembleLandmark extends NormalizedLandmark {
  /**
   * How far the two passes placed this point apart, as a fraction of image
   * width. Zero means they agreed exactly.
   */
  disagreement: number
}

export interface EnsembleResult {
  landmarks: EnsembleLandmark[]
  /** Mean disagreement across the load-bearing landmarks. */
  meanDisagreement: number
  /** The worst single load-bearing landmark. */
  worstDisagreement: number
  /** False when only one pass succeeded, so the figures above are not meaningful. */
  ensembled: boolean
}

/** Undo a horizontal mirror: reflect x, then swap the left/right indices. */
export function unmirror(landmarks: NormalizedLandmark[]): NormalizedLandmark[] {
  const reflected = landmarks.map((point) => ({ ...point, x: 1 - point.x }))
  const out = [...reflected]
  for (const [left, right] of MIRROR_PAIRS) {
    const a = reflected[left]
    const b = reflected[right]
    if (a && b) {
      out[left] = b
      out[right] = a
    }
  }
  return out
}

/**
 * Combine two passes into one estimate, with their disagreement attached.
 *
 * The midpoint rather than a weighted blend: with two samples there is
 * nothing to weight by that is not itself an output of the thing being
 * checked. Visibility is taken as the lower of the two, because a point one
 * pass could barely see is not made visible by the other happening to find it.
 */
export function combinePasses(
  primary: NormalizedLandmark[],
  mirrored: NormalizedLandmark[] | null,
): EnsembleResult {
  if (!mirrored || mirrored.length !== primary.length) {
    return {
      landmarks: primary.map((point) => ({ ...point, disagreement: 0 })),
      meanDisagreement: 0,
      worstDisagreement: 0,
      ensembled: false,
    }
  }

  const landmarks: EnsembleLandmark[] = primary.map((point, index) => {
    const other = mirrored[index]!
    const dx = point.x - other.x
    const dy = point.y - other.y
    return {
      x: (point.x + other.x) / 2,
      y: (point.y + other.y) / 2,
      z: ((point.z ?? 0) + (other.z ?? 0)) / 2,
      visibility: Math.min(point.visibility ?? 0, other.visibility ?? 0),
      disagreement: Math.hypot(dx, dy),
    }
  })

  const measured = LOAD_BEARING.map((index) => landmarks[index]?.disagreement ?? 0)
  const mean = measured.reduce((sum, d) => sum + d, 0) / (measured.length || 1)

  return {
    landmarks,
    meanDisagreement: mean,
    worstDisagreement: Math.max(0, ...measured),
    ensembled: true,
  }
}

/**
 * Turn disagreement into a confidence multiplier.
 *
 * A capture whose two passes place a shoulder 2% of the image apart has told
 * us something the model's own visibility score did not: that the position is
 * unstable. That has to lower the confidence of everything measured from it,
 * or the system would report a precise-looking girth derived from a level it
 * could not place twice the same way.
 *
 * Linear between the two thresholds rather than a cliff, so a capture does
 * not change character over a hundredth of a percent.
 */
export const STABLE_BELOW = 0.004
export const UNSTABLE_ABOVE = 0.03

export function stabilityFactor(meanDisagreement: number): number {
  if (meanDisagreement <= STABLE_BELOW) return 1
  if (meanDisagreement >= UNSTABLE_ABOVE) return 0.35
  const span = UNSTABLE_ABOVE - STABLE_BELOW
  const through = (meanDisagreement - STABLE_BELOW) / span
  return 1 - through * 0.65
}
