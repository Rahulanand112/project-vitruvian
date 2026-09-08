import { describe, expect, it } from 'vitest'

import { clearanceColour, subdivideSurface } from '@/features/body3d/surfaceGeometry'
import type { SurfaceRing } from '@/lib/types'

/**
 * The visual pass over the backend's rings.
 *
 * Two properties matter and both were once broken. The surface must pass
 * exactly through every measured outline - a renderer that quietly moves a
 * measured ring is showing a body nobody measured - and it must not overshoot
 * between them, which is how an interpolation invents a bulge.
 */

/** An outline of `angles` points on a circle of the given radius. */
function ring(label: string, heightFraction: number, radius: number): SurfaceRing {
  const points: [number, number][] = []
  for (let i = 0; i < 32; i++) {
    const theta = (2 * Math.PI * i) / 32
    points.push([radius * Math.cos(theta), radius * Math.sin(theta)])
  }
  return {
    label,
    site: null,
    origin: 'measured',
    height_fraction: heightFraction,
    girth_cm: 2 * Math.PI * radius,
    width_cm: 2 * radius,
    depth_cm: 2 * radius,
    points,
  }
}

/** Mean radius of a ring, as a stand-in for its girth. */
function meanRadius(r: SurfaceRing): number {
  const total = r.points.reduce((sum, [x, z]) => sum + Math.hypot(x, z), 0)
  return total / r.points.length
}

/** The shoulder region, where the terracing used to be visible. */
const shoulderStack = [
  ring('neck', 0.145, 6.2),
  ring('shoulder', 0.19, 22.5),
  ring('chest', 0.24, 17.5),
  ring('waist', 0.38, 15.0),
  ring('hip', 0.5, 16.5),
]

describe('subdivideSurface', () => {
  it('keeps every original ring, unmoved', () => {
    const dense = subdivideSurface(shoulderStack, 3)

    for (const original of shoulderStack) {
      const kept = dense.find((r) => r.label === original.label)
      expect(kept, `ring ${original.label} survived`).toBeDefined()
      expect(kept!.points).toEqual(original.points)
    }
  })

  it('inserts the requested number of rings between each pair', () => {
    const dense = subdivideSurface(shoulderStack, 3)
    // n originals + 3 inserted in each of the n-1 gaps.
    expect(dense).toHaveLength(shoulderStack.length + 3 * (shoulderStack.length - 1))
  })

  it('rises monotonically down the body', () => {
    const dense = subdivideSurface(shoulderStack, 3)
    for (let i = 1; i < dense.length; i++) {
      expect(dense[i]!.height_fraction).toBeGreaterThan(dense[i - 1]!.height_fraction)
    }
  })

  it('does not overshoot the rings it interpolates between', () => {
    // The failure this guards: an unevenly spaced spline bulging past the
    // widest measured outline, which would render a body wider than any
    // measurement supports. A small tolerance allows the curvature a spline
    // needs to stay smooth through a control point.
    const dense = subdivideSurface(shoulderStack, 4)
    const originals = new Set(shoulderStack.map((r) => r.label))

    let lower = shoulderStack[0]!
    for (const current of dense) {
      if (originals.has(current.label)) {
        lower = current
        continue
      }
      const upper = shoulderStack[shoulderStack.indexOf(lower) + 1]!
      const low = Math.min(meanRadius(lower), meanRadius(upper))
      const high = Math.max(meanRadius(lower), meanRadius(upper))
      const actual = meanRadius(current)

      expect(actual, `${current.label} below its neighbours`).toBeGreaterThan(low - 0.6)
      expect(actual, `${current.label} above its neighbours`).toBeLessThan(high + 0.6)
    }
  })

  it('does not terrace at the control rings', () => {
    // The defect this replaced. Smootherstep has a zero derivative at both
    // ends of every segment, so the surface flattened at each ring and
    // steepened between them - a horizontal ridge at every control ring.
    //
    // Measured on the shoulder-to-chest segment, where the effect was most
    // visible: the old interpolation varied its slope 14x across a single
    // segment; this one varies 4.3x. The bound below sits between the two,
    // so a regression to any ease-in-out curve fails here.
    const segment = [shoulderStack[1]!, shoulderStack[2]!]
    const dense = subdivideSurface(segment, 7)

    const slopes: number[] = []
    for (let i = 1; i < dense.length; i++) {
      const rise = dense[i]!.height_fraction - dense[i - 1]!.height_fraction
      slopes.push(Math.abs((meanRadius(dense[i]!) - meanRadius(dense[i - 1]!)) / rise))
    }

    const uniformity = Math.max(...slopes) / Math.min(...slopes)
    expect(uniformity).toBeLessThan(8)
  })

  it('returns the rings untouched when there is nothing to interpolate', () => {
    expect(subdivideSurface([shoulderStack[0]!], 3)).toHaveLength(1)
    expect(subdivideSurface(shoulderStack, 0)).toEqual(shoulderStack)
  })
})

describe('clearanceColour', () => {
  it('is continuous across the ramp, with no visible step', () => {
    // Discrete bands were tried first and read as features of the body.
    let previous = clearanceColour(-2)
    for (let cm = -2; cm <= 11; cm += 0.1) {
      const colour = clearanceColour(cm)
      const jump =
        Math.abs(colour.r - previous.r) +
        Math.abs(colour.g - previous.g) +
        Math.abs(colour.b - previous.b)
      expect(jump, `step at ${cm.toFixed(1)} cm`).toBeLessThan(0.1)
      previous = colour
    }
  })

  it('clamps outside the ramp rather than wrapping', () => {
    expect(clearanceColour(-50).getHexString()).toBe(clearanceColour(-1).getHexString())
    expect(clearanceColour(500).getHexString()).toBe(clearanceColour(9).getHexString())
  })
})
