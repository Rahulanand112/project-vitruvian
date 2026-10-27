import type { NormalizedLandmark } from '@mediapipe/tasks-vision'
import { describe, expect, it } from 'vitest'

import { extractView, median, SilhouetteError } from '@/features/capture/extract'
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

describe('sub-pixel edges', () => {
  /**
   * The segmenter returns a confidence mask, upsampled by MediaPipe from the
   * model's own resolution to the image's. Each body edge therefore arrives
   * as a ramp, not a step. Rounding that ramp to whole pixels throws away the
   * only sub-pixel information in the capture.
   */

  /** A torso whose edges ramp linearly over `ramp` pixels on each side. */
  function softMask(halfWidth: number, ramp: number): SilhouetteMask {
    const data = new Float32Array(WIDTH * HEIGHT)
    const centre = WIDTH / 2
    for (let y = 20; y <= 180; y++) {
      for (let x = 0; x < WIDTH; x++) {
        const offset = Math.abs(x - centre)
        const distanceOutside = offset - halfWidth
        let value: number
        if (distanceOutside <= 0) value = 1
        else if (distanceOutside >= ramp) value = 0
        else value = 1 - distanceOutside / ramp
        data[y * WIDTH + x] = value
      }
    }
    return { data, width: WIDTH, height: HEIGHT }
  }

  it('reproduces the whole-pixel count exactly on a hard mask', () => {
    // The guarantee that makes this a refinement rather than a redefinition:
    // nothing that worked before moves.
    const { capture } = extractView(
      'front',
      landmarks(),
      buildMask(standardBands()),
      WIDTH,
      HEIGHT,
    )
    const mid = capture.widths_px[Math.floor(capture.widths_px.length / 2)]!
    expect(mid).toBe(41) // 20 px either side of centre, plus the centre pixel
  })

  it('places a ramped edge where the confidence actually crosses', () => {
    // A 4 px ramp from offset 20. The last pixel above the threshold sits at
    // offset 21, so counting pixels gives a width of 43. The confidence
    // reaches 0.5 at offset 22, so the true width is 44. The whole point is
    // that these differ: the pixel count is not merely coarser, it is biased
    // inward by however far the edge sits past the last pixel above 0.5.
    const { capture } = extractView('front', landmarks(), softMask(20, 4), WIDTH, HEIGHT)
    const mid = capture.widths_px[Math.floor(capture.widths_px.length / 2)]!

    expect(mid).toBeCloseTo(44, 1)
    expect(mid).not.toBe(43)
  })

  it('resolves a difference finer than one pixel', () => {
    // Two bodies differing by less than a pixel must not measure the same.
    // This is the whole point: at typical framing a pixel is about a
    // millimetre of girth, and rounding discards it.
    const a = extractView('front', landmarks(), softMask(20, 4), WIDTH, HEIGHT)
    const b = extractView('front', landmarks(), softMask(20, 5), WIDTH, HEIGHT)

    const widthOf = (r: typeof a) =>
      r.capture.widths_px[Math.floor(r.capture.widths_px.length / 2)]!

    const difference = Math.abs(widthOf(a) - widthOf(b))
    expect(difference).toBeGreaterThan(0)
    expect(difference).toBeLessThan(2)
  })
})

describe('band medians', () => {
  /**
   * The engine reads one height off this profile and turns it into a girth,
   * so a single bad row at that height corrupts a measurement outright.
   */

  /** A uniform torso with a few rows corrupted to a much larger width. */
  function withBadRows(badRows: number[], badHalfWidth: number): SilhouetteMask {
    const data = new Float32Array(WIDTH * HEIGHT)
    const centre = WIDTH / 2
    for (let y = 20; y <= 180; y++) {
      const half = badRows.includes(y) ? badHalfWidth : 20
      for (let x = 0; x < WIDTH; x++) {
        if (Math.abs(x - centre) <= half) data[y * WIDTH + x] = 1
      }
    }
    return { data, width: WIDTH, height: HEIGHT }
  }

  it('is unmoved by a minority of corrupted rows', () => {
    // Row 100 claims the body is twice as wide - a shadow, or a background
    // object brushing the silhouette. The sample covering it must not follow.
    //
    // This mask is 200 rows, so the band is at its three-row floor and one bad
    // row is the most a median can absorb. A real capture has an order of
    // magnitude more rows per sample, and correspondingly more tolerance.
    const clean = extractView('front', landmarks(), withBadRows([], 20), WIDTH, HEIGHT)
    const noisy = extractView('front', landmarks(), withBadRows([100], 40), WIDTH, HEIGHT)

    const at = (r: typeof clean, y: number) => {
      const fraction = (y - 20) / 160
      const index = Math.round(fraction * (r.capture.widths_px.length - 1))
      return r.capture.widths_px[index]!
    }

    expect(at(noisy, 100)).toBeCloseTo(at(clean, 100), 1)
  })

  it('still follows a real change in width', () => {
    // Robustness must not become blindness: a body that genuinely narrows has
    // to show it, or the median would be hiding the signal with the noise.
    const { capture } = extractView(
      'front',
      landmarks(),
      buildMask([
        { from: 20, to: 100, torsoHalfWidth: 30 },
        { from: 101, to: 180, torsoHalfWidth: 10 },
      ]),
      WIDTH,
      HEIGHT,
    )

    const upper = capture.widths_px[Math.round(0.25 * (capture.widths_px.length - 1))]!
    const lower = capture.widths_px[Math.round(0.75 * (capture.widths_px.length - 1))]!
    expect(upper).toBeGreaterThan(55)
    expect(lower).toBeLessThan(25)
  })
})

describe('median', () => {
  it('takes the middle value, and the mean of the middle two when even', () => {
    expect(median([3, 1, 2])).toBe(2)
    expect(median([4, 1, 3, 2])).toBe(2.5)
    expect(median([])).toBe(0)
  })

  it('ignores an outlier that would move a mean', () => {
    expect(median([10, 10, 10, 10, 1000])).toBe(10)
  })
})
