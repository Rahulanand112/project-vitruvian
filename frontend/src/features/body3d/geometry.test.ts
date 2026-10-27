import * as THREE from 'three'
import { describe, expect, it } from 'vitest'

import {
  buildControlRings,
  buildSkeleton,
  expandColours,
  loftRings,
  subdivideRings,
  type Ring,
} from '@/features/body3d/geometry'
import type { BodyModel, CrossSection } from '@/lib/types'

/**
 * The geometry that turns measurements into the body on screen.
 *
 * This is where the project's central claim is kept or lost. The avatar is
 * not an illustration chosen to look human; it is a surface lofted through
 * the same cross-sections the fit engine scores garments against. If a
 * measurement can change without the body changing, the picture and the
 * numbers have come apart, and everything the interface says about
 * "measurement-driven" stops being true.
 *
 * So these tests are mostly about *correspondence* rather than about shapes
 * looking right: a girth goes in, and the ring that comes out has to be the
 * one that girth describes.
 */

const CM_TO_M = 0.01

function section(
  site: CrossSection['site'],
  heightFraction: number,
  widthCm: number,
  depthCm: number,
): CrossSection {
  return {
    site,
    label: site,
    height_fraction: heightFraction,
    width_cm: widthCm,
    depth_cm: depthCm,
    girth_cm: Math.PI * (widthCm + depthCm) * 0.5,
    source: 'derived',
    shape_coefficient: 1,
  }
}

function model(overrides: Partial<BodyModel> = {}): BodyModel {
  return {
    height_cm: 175,
    shoulder_width_cm: 46,
    upper_arm_girth_cm: 32,
    sections: [
      section('chest_girth', 0.24, 32, 23),
      section('waist_girth', 0.38, 29, 22),
      section('hip_girth', 0.5, 34, 25),
    ],
    ...overrides,
  } as BodyModel
}

// ---------------------------------------------------------------------------
// Control rings
// ---------------------------------------------------------------------------

describe('buildControlRings', () => {
  it('takes each ring straight from the measurement it came from', () => {
    // The correspondence, asserted directly. A ring's width in metres is its
    // section's width in centimetres, and nothing else.
    const rings = buildControlRings(model())
    const chest = rings.find((r) => r.site === 'chest_girth')

    expect(chest).toBeDefined()
    expect(chest!.width).toBeCloseTo(32 * CM_TO_M, 6)
    expect(chest!.depth).toBeCloseTo(23 * CM_TO_M, 6)
  })

  it('places a ring by its height fraction, measured down from the crown', () => {
    const rings = buildControlRings(model())
    const chest = rings.find((r) => r.site === 'chest_girth')!
    expect(chest.y).toBeCloseTo(1.75 * (1 - 0.24), 6)
  })

  it('moves the body when a measurement moves', () => {
    // The property the whole project rests on. If this can fail, the avatar
    // is decoration.
    const narrow = buildControlRings(model())
    const broad = buildControlRings(
      model({
        sections: [
          section('chest_girth', 0.24, 44, 23),
          section('waist_girth', 0.38, 29, 22),
          section('hip_girth', 0.5, 34, 25),
        ],
      } as Partial<BodyModel>),
    )

    const widthAt = (rings: Ring[], site: string) =>
      rings.find((r) => r.site === site)!.width

    expect(widthAt(broad, 'chest_girth')).toBeGreaterThan(
      widthAt(narrow, 'chest_girth'),
    )
    // And only that level moved.
    expect(widthAt(broad, 'hip_girth')).toBeCloseTo(widthAt(narrow, 'hip_girth'), 6)
  })

  it('returns rings bottom-up, so the loft runs one way', () => {
    const rings = buildControlRings(model())
    for (let i = 1; i < rings.length; i++) {
      expect(rings[i]!.y).toBeGreaterThanOrEqual(rings[i - 1]!.y)
    }
  })

  it('adds shoulder and crotch rings that are not measurements', () => {
    // They close the torso top and bottom. Marked by having no `site`, so
    // nothing downstream can mistake one for something that was measured.
    const rings = buildControlRings(model())
    const derived = rings.filter((r) => r.site === undefined)

    expect(derived).toHaveLength(2)
    expect(rings.filter((r) => r.site !== undefined)).toHaveLength(3)
  })

  it('omits the shoulder ring when no shoulder was measured', () => {
    const rings = buildControlRings(model({ shoulder_width_cm: null } as never))
    expect(rings.filter((r) => r.site === undefined)).toHaveLength(1)
  })
})

// ---------------------------------------------------------------------------
// Subdivision
// ---------------------------------------------------------------------------

describe('subdivideRings', () => {
  const pair: Ring[] = [
    { y: 0, width: 0.2, depth: 0.2 },
    { y: 1, width: 0.4, depth: 0.4 },
  ]

  it('keeps the measured rings exactly where they were', () => {
    // Smoothing between levels must not move the levels themselves, or the
    // body would stop matching the girths it was built from.
    const dense = subdivideRings(pair, 3)
    expect(dense[0]).toEqual(pair[0])
    expect(dense[dense.length - 1]).toEqual(pair[1])
  })

  it('inserts the requested number of rings between each pair', () => {
    expect(subdivideRings(pair, 3)).toHaveLength(5)
    expect(subdivideRings(pair, 0)).toHaveLength(2)
  })

  it('spaces the inserted rings evenly in height', () => {
    const dense = subdivideRings(pair, 3)
    const gaps = dense.slice(1).map((r, i) => r.y - dense[i]!.y)
    for (const gap of gaps) expect(gap).toBeCloseTo(0.25, 6)
  })

  it('eases the width rather than ramping it linearly', () => {
    // Linear interpolation gives a visible crease at every measured level.
    // Smootherstep is symmetric, so the midpoint still lands on the average -
    // what differs is everywhere else.
    const dense = subdivideRings(pair, 3)
    const [, quarter, half] = dense

    expect(half!.width).toBeCloseTo(0.3, 6)
    expect(quarter!.width).toBeLessThan(0.25)
  })

  it('leaves a stack too short to interpolate alone', () => {
    expect(subdivideRings([], 3)).toEqual([])
    expect(subdivideRings([pair[0]!], 3)).toEqual([pair[0]])
  })
})

// ---------------------------------------------------------------------------
// Lofting
// ---------------------------------------------------------------------------

describe('loftRings', () => {
  const stack: Ring[] = [
    { y: 0, width: 0.3, depth: 0.2 },
    { y: 0.5, width: 0.35, depth: 0.22 },
    { y: 1, width: 0.3, depth: 0.2 },
  ]

  it('builds a surface with a vertex for every ring and segment', () => {
    const geometry = loftRings(stack, 8)
    const positions = geometry.getAttribute('position')
    expect(positions.count).toBe(stack.length * 8)
  })

  it('closes the surface around the body', () => {
    // The last segment has to join the first, or the torso has a seam down
    // one side that no amount of lighting hides.
    const segments = 8
    const geometry = loftRings(stack, segments)
    const position = geometry.getAttribute('position')

    const first = new THREE.Vector3().fromBufferAttribute(position, 0)
    const last = new THREE.Vector3().fromBufferAttribute(position, segments - 1)
    // Adjacent around the ring, so they are close but not identical - the
    // ring is closed by index wrapping rather than by a duplicated vertex.
    expect(first.distanceTo(last)).toBeLessThan(stack[0]!.width)
  })

  it('gives every vertex a normal', () => {
    const geometry = loftRings(stack, 8)
    expect(geometry.getAttribute('normal').count).toBe(
      geometry.getAttribute('position').count,
    )
  })

  it('returns an empty geometry rather than throwing on too few rings', () => {
    const geometry = loftRings([stack[0]!], 8)
    expect(geometry.getAttribute('position')).toBeUndefined()
  })

  it('carries ring colours onto the surface when supplied', () => {
    const colours = stack.map(() => new THREE.Color('#ff0000'))
    const geometry = loftRings(stack, 8, colours)
    expect(geometry.getAttribute('color')).toBeDefined()
  })

  it('leaves the surface untinted when no colours are supplied', () => {
    // The attribute is always written, so an undressed body has to come out
    // white rather than absent - white multiplies against the material to no
    // change at all. A non-white default here would tint every body that has
    // no garment on it, which looks like a verdict and is not one.
    const colour = loftRings(stack, 8).getAttribute('color')
    expect(colour).toBeDefined()
    for (let i = 0; i < colour!.count; i++) {
      expect(colour!.getX(i)).toBe(1)
      expect(colour!.getY(i)).toBe(1)
      expect(colour!.getZ(i)).toBe(1)
    }
  })
})

// ---------------------------------------------------------------------------
// Colour expansion
// ---------------------------------------------------------------------------

describe('expandColours', () => {
  it('produces one colour per ring after subdivision', () => {
    const control = [new THREE.Color('#000000'), new THREE.Color('#ffffff')]
    expect(expandColours(control, 3)).toHaveLength(5)
    expect(subdivideRings(
      [
        { y: 0, width: 0.2, depth: 0.2 },
        { y: 1, width: 0.2, depth: 0.2 },
      ],
      3,
    )).toHaveLength(5)
  })

  it('blends between neighbours rather than banding', () => {
    const expanded = expandColours(
      [new THREE.Color('#000000'), new THREE.Color('#ffffff')],
      3,
    )
    const middle = expanded[2]!
    expect(middle.r).toBeGreaterThan(0)
    expect(middle.r).toBeLessThan(1)
  })

  it('snaps to the nearer neighbour when one side has no colour', () => {
    // A level with no fit verdict must not be blended into a false one.
    const expanded = expandColours([null, new THREE.Color('#ffffff')], 3)
    expect(expanded[1]).toBeNull()
    expect(expanded[3]).not.toBeNull()
  })

  it('leaves a list too short to interpolate alone', () => {
    expect(expandColours([], 3)).toEqual([])
  })
})

// ---------------------------------------------------------------------------
// Skeleton
// ---------------------------------------------------------------------------

describe('buildSkeleton', () => {
  it('draws the arm from its measured girth', () => {
    // This was a real defect: the arm radius used to be a fraction of chest
    // width, so the engine scored a 32 cm arm while the renderer drew a 22 cm
    // one - and a sleeve cut to the measurement looked baggy on an arm that
    // was never that size.
    const skeleton = buildSkeleton(model({ upper_arm_girth_cm: 32 } as never))
    expect(skeleton.upperArmRadius).toBeCloseTo((32 / (2 * Math.PI)) * CM_TO_M, 6)
  })

  it('falls back to a chest proportion only when nothing was measured', () => {
    const measured = buildSkeleton(model({ upper_arm_girth_cm: 32 } as never))
    const assumed = buildSkeleton(model({ upper_arm_girth_cm: null } as never))
    expect(assumed.upperArmRadius).not.toBeCloseTo(measured.upperArmRadius, 4)
    expect(assumed.upperArmRadius).toBeGreaterThan(0)
  })

  it('scales the head with stature', () => {
    const short = buildSkeleton(model({ height_cm: 150 }))
    const tall = buildSkeleton(model({ height_cm: 200 }))
    expect(tall.headRadius).toBeGreaterThan(short.headRadius)
  })

  it('puts the shoulders above the hips', () => {
    const skeleton = buildSkeleton(model())
    expect(skeleton.shoulderY).toBeGreaterThan(skeleton.hipY)
    expect(skeleton.legLength).toBeGreaterThan(0)
    expect(skeleton.armLength).toBeGreaterThan(0)
  })

  it('takes the shoulder span from the measurement', () => {
    const narrow = buildSkeleton(model({ shoulder_width_cm: 40 }))
    const broad = buildSkeleton(model({ shoulder_width_cm: 52 }))
    expect(broad.shoulderHalfSpan).toBeGreaterThan(narrow.shoulderHalfSpan)
  })
})
