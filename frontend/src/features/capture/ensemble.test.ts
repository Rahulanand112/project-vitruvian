import type { NormalizedLandmark } from '@mediapipe/tasks-vision'
import { describe, expect, it } from 'vitest'

import {
  combinePasses,
  LOAD_BEARING,
  stabilityFactor,
  STABLE_BELOW,
  unmirror,
  UNSTABLE_ABOVE,
} from '@/features/capture/ensemble'

/**
 * Asking the pose model whether it agrees with itself.
 *
 * The model reports a visibility score, which says how clearly it thinks it
 * can see a point. That is not the same question as whether the point is in
 * the right place, and only the second one matters for a measurement. Running
 * the image mirrored and comparing gives a figure derived from what the model
 * actually did rather than from its opinion of itself.
 */

function landmarks(
  overrides: Record<number, Partial<NormalizedLandmark>> = {},
): NormalizedLandmark[] {
  return Array.from({ length: 33 }, (_, index) => ({
    x: 0.5,
    y: index / 33,
    z: 0,
    visibility: 0.9,
    ...overrides[index],
  }))
}

describe('unmirror', () => {
  it('reflects every point back across the image', () => {
    const flipped = unmirror(landmarks({ 0: { x: 0.2 } }))
    expect(flipped[0]!.x).toBeCloseTo(0.8, 6)
  })

  it('swaps left and right back', () => {
    // Mirroring an image swaps the subject's sides. Without swapping the
    // indices back, every pair lands on the wrong side and the two passes
    // look wildly inconsistent when they actually agreed.
    const flipped = unmirror(landmarks({ 11: { x: 0.3 }, 12: { x: 0.7 } }))
    // Left shoulder was at 0.3; mirrored it is 0.7, and that is where the
    // right shoulder should now be read from.
    expect(flipped[11]!.x).toBeCloseTo(0.3, 6)
    expect(flipped[12]!.x).toBeCloseTo(0.7, 6)
  })

  it('is its own inverse', () => {
    const original = landmarks({ 11: { x: 0.31 }, 24: { x: 0.62 } })
    const twice = unmirror(unmirror(original))
    for (let i = 0; i < original.length; i++) {
      expect(twice[i]!.x).toBeCloseTo(original[i]!.x, 6)
    }
  })
})

describe('combinePasses', () => {
  it('takes the midpoint of two estimates', () => {
    const result = combinePasses(
      landmarks({ 11: { x: 0.40 } }),
      landmarks({ 11: { x: 0.50 } }),
    )
    expect(result.landmarks[11]!.x).toBeCloseTo(0.45, 6)
  })

  it('records how far apart the two passes were', () => {
    const result = combinePasses(
      landmarks({ 11: { x: 0.40 } }),
      landmarks({ 11: { x: 0.50 } }),
    )
    expect(result.landmarks[11]!.disagreement).toBeCloseTo(0.1, 6)
    expect(result.worstDisagreement).toBeCloseTo(0.1, 6)
  })

  it('takes the lower visibility of the two, not the better one', () => {
    // A point one pass could barely see is not made visible by the other
    // happening to find it.
    const result = combinePasses(
      landmarks({ 11: { visibility: 0.3 } }),
      landmarks({ 11: { visibility: 0.95 } }),
    )
    expect(result.landmarks[11]!.visibility).toBeCloseTo(0.3, 6)
  })

  it('measures disagreement only on the landmarks that carry a measurement', () => {
    // A wobbling ankle does not make a chest girth worse, and averaging it in
    // would understate a capture that was fine where it mattered.
    const unused = 0
    expect(LOAD_BEARING).not.toContain(unused)

    const noisyElsewhere = combinePasses(
      landmarks({ [unused]: { x: 0.1 } }),
      landmarks({ [unused]: { x: 0.9 } }),
    )
    expect(noisyElsewhere.meanDisagreement).toBe(0)
  })

  it('degrades to a single pass rather than failing', () => {
    // The mirrored pass is an improvement, not a requirement: it needs an
    // OffscreenCanvas, and a capture without one is still a capture.
    const single = combinePasses(landmarks(), null)
    expect(single.ensembled).toBe(false)
    expect(single.landmarks).toHaveLength(33)
    expect(single.meanDisagreement).toBe(0)
  })

  it('refuses to combine passes of different lengths', () => {
    const mismatched = combinePasses(landmarks(), landmarks().slice(0, 10))
    expect(mismatched.ensembled).toBe(false)
  })
})

describe('stabilityFactor', () => {
  it('leaves a capture the model placed twice the same way alone', () => {
    expect(stabilityFactor(0)).toBe(1)
    expect(stabilityFactor(STABLE_BELOW)).toBe(1)
  })

  it('cuts confidence hard when the two passes disagree', () => {
    // A shoulder placed 3% of the image apart means every level measured
    // from it is unstable, and a precise-looking girth derived from it would
    // be claiming more than the capture supports.
    expect(stabilityFactor(UNSTABLE_ABOVE)).toBeLessThan(0.4)
    expect(stabilityFactor(1)).toBeLessThan(0.4)
  })

  it('moves smoothly between the two, rather than off a cliff', () => {
    const middle = (STABLE_BELOW + UNSTABLE_ABOVE) / 2
    const factor = stabilityFactor(middle)
    expect(factor).toBeLessThan(1)
    expect(factor).toBeGreaterThan(stabilityFactor(UNSTABLE_ABOVE))

    // A hundredth of a percent must not change the character of a capture.
    expect(Math.abs(stabilityFactor(middle) - stabilityFactor(middle + 0.0001))).toBeLessThan(
      0.01,
    )
  })

  it('never reports more confidence than a single pass would have', () => {
    for (const d of [0, 0.001, 0.01, 0.05, 0.5]) {
      expect(stabilityFactor(d)).toBeLessThanOrEqual(1)
      expect(stabilityFactor(d)).toBeGreaterThan(0)
    }
  })
})
