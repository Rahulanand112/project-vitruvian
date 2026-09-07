import type { NormalizedLandmark } from '@mediapipe/tasks-vision'
import { describe, expect, it } from 'vitest'

import { extractView, SilhouetteError } from '@/features/capture/extract'
import type { SilhouetteMask } from '@/features/capture/mediapipe'

/**
 * Silhouette extraction, tested against masks built by hand.
 *
 * The behaviour that matters is separating the torso from the arms. A row
 * scan that takes the full extent of the mask measures a person with their
 * arms down as roughly 20 cm wider than they are, which would corrupt every
 * chest measurement - so it is tested directly rather than assumed.
 */

const WIDTH = 100
const HEIGHT = 200

interface Band {
  /** Inclusive row range. */
  from: number
  to: number
  /** Half-width of the torso, in pixels. */
  torsoHalfWidth: number
  /** When set, arms are drawn as separate blocks at this offset from centre. */
  arms?: { gap: number; width: number }
}

function buildMask(bands: Band[]): SilhouetteMask {
  const data = new Float32Array(WIDTH * HEIGHT)
  const centre = WIDTH / 2

  for (const band of bands) {
    for (let y = band.from; y <= band.to; y++) {
      for (let x = 0; x < WIDTH; x++) {
        const offset = Math.abs(x - centre)
        const inTorso = offset <= band.torsoHalfWidth
        const inArm =
          band.arms !== undefined &&
          offset >= band.torsoHalfWidth + band.arms.gap &&
          offset <= band.torsoHalfWidth + band.arms.gap + band.arms.width
        if (inTorso || inArm) {
          data[y * WIDTH + x] = 1
        }
      }
    }
  }

  return { data, width: WIDTH, height: HEIGHT }
}

function landmarks(): NormalizedLandmark[] {
  const points: NormalizedLandmark[] = []
  for (let index = 0; index < 33; index++) {
    points.push({ x: 0.5, y: 0.5, z: 0, visibility: 0.9 })
  }
  // Shoulders and hips define the midline; centred here.
  for (const index of [11, 12, 23, 24]) {
    points[index] = { x: 0.5, y: index < 20 ? 0.2 : 0.5, z: 0, visibility: 0.95 }
  }
  return points
}

/** A subject occupying rows 20..180, torso 20 px half-width. */
function standardBands(arms?: Band['arms']): Band[] {
  return [{ from: 20, to: 180, torsoHalfWidth: 20, ...(arms ? { arms } : {}) }]
}

describe('subject bounds', () => {
  it('finds the crown and the soles', () => {
    const { capture } = extractView(
      'front',
      landmarks(),
      buildMask(standardBands()),
      WIDTH,
      HEIGHT,
    )

    expect(capture.subject_top_px).toBeCloseTo(20, 0)
    expect(capture.subject_bottom_px).toBeCloseTo(180, 0)
  })

  it('scales bounds into image pixels', () => {
    // Mask is 100x200; the image is twice that, so bounds must double.
    const { capture } = extractView(
      'front',
      landmarks(),
      buildMask(standardBands()),
      WIDTH * 2,
      HEIGHT * 2,
    )

    expect(capture.subject_top_px).toBeCloseTo(40, 0)
    expect(capture.subject_bottom_px).toBeCloseTo(360, 0)
  })

  it('refuses a mask with no person in it', () => {
    const empty: SilhouetteMask = {
      data: new Float32Array(WIDTH * HEIGHT),
      width: WIDTH,
      height: HEIGHT,
    }

    expect(() => extractView('front', landmarks(), empty, WIDTH, HEIGHT)).toThrow(
      SilhouetteError,
    )
  })
})

describe('torso isolation', () => {
  it('measures the torso only, when the arms are held away from the body', () => {
    const withArms = buildMask(standardBands({ gap: 6, width: 5 }))
    const { capture } = extractView('front', landmarks(), withArms, WIDTH, HEIGHT)

    // Torso is 20 px either side of centre: 41 px across, arms excluded.
    const middle = capture.widths_px[Math.floor(capture.widths_px.length / 2)]!
    expect(middle).toBeCloseTo(41, 0)
  })

  it('would measure much wider if the arms were included', () => {
    // The same body, arms touching. This is the failure the gap prevents, and
    // the difference is large enough to change a size recommendation.
    const touching = buildMask(standardBands({ gap: 0, width: 5 }))
    const { capture } = extractView('front', landmarks(), touching, WIDTH, HEIGHT)

    const middle = capture.widths_px[Math.floor(capture.widths_px.length / 2)]!
    expect(middle).toBeGreaterThan(48)
  })

  it('warns when the arms have merged into the torso', () => {
    const touching = buildMask(standardBands({ gap: 0, width: 5 }))
    const { warnings } = extractView('front', landmarks(), touching, WIDTH, HEIGHT)

    expect(warnings.some((w) => w.includes('arms'))).toBe(true)
  })

  it('does not warn when there is a clear gap', () => {
    const separated = buildMask(standardBands({ gap: 6, width: 5 }))
    const { warnings } = extractView('front', landmarks(), separated, WIDTH, HEIGHT)

    expect(warnings.some((w) => w.includes('arms'))).toBe(false)
  })
})

describe('width profile', () => {
  it('samples evenly from crown to soles', () => {
    const { capture } = extractView(
      'front',
      landmarks(),
      buildMask(standardBands()),
      WIDTH,
      HEIGHT,
    )

    expect(capture.widths_px).toHaveLength(201)
    expect(capture.widths_px.every((w) => w >= 0)).toBe(true)
  })

  it('follows a body that changes width down its length', () => {
    const tapered = buildMask([
      { from: 20, to: 80, torsoHalfWidth: 25 }, // chest
      { from: 81, to: 130, torsoHalfWidth: 15 }, // waist
      { from: 131, to: 180, torsoHalfWidth: 22 }, // hip
    ])
    const { capture } = extractView('front', landmarks(), tapered, WIDTH, HEIGHT)

    const at = (fraction: number) =>
      capture.widths_px[Math.round(fraction * (capture.widths_px.length - 1))]!

    expect(at(0.2)).toBeGreaterThan(at(0.5)) // chest wider than waist
    expect(at(0.85)).toBeGreaterThan(at(0.5)) // hip wider than waist
  })

  it('scales widths into image pixels', () => {
    const { capture } = extractView(
      'front',
      landmarks(),
      buildMask(standardBands()),
      WIDTH * 3,
      HEIGHT,
    )

    const middle = capture.widths_px[Math.floor(capture.widths_px.length / 2)]!
    expect(middle).toBeCloseTo(41 * 3, 0)
  })
})

describe('landmarks', () => {
  it('passes all 33 through with clamped confidences', () => {
    const points = landmarks()
    points[0] = { x: 0.5, y: 0.1, z: 0, visibility: Number.NaN }

    const { capture } = extractView(
      'front',
      points,
      buildMask(standardBands()),
      WIDTH,
      HEIGHT,
    )

    expect(capture.landmarks).toHaveLength(33)
    expect(capture.landmarks[0]!.visibility).toBe(0)
    expect(
      capture.landmarks.every((p) => p.visibility >= 0 && p.visibility <= 1),
    ).toBe(true)
  })
})

describe('framing', () => {
  it('warns when the subject fills too little of the frame', () => {
    const small = buildMask([{ from: 80, to: 130, torsoHalfWidth: 10 }])
    const { warnings } = extractView('front', landmarks(), small, WIDTH, HEIGHT)

    expect(warnings.some((w) => w.includes('frame'))).toBe(true)
  })
})
