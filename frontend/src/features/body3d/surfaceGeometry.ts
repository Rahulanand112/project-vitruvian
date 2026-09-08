import * as THREE from 'three'

import type { ClearanceField, Surface, SurfaceRing } from '@/lib/types'

/**
 * Building meshes from server-computed surfaces.
 *
 * The earlier renderer computed its own ellipses in the browser from four
 * girths. This one lofts the outlines the backend already sampled, which
 * matters for more than tidiness: the shape on screen is now exactly the
 * shape the clearance field was measured against, so the heatmap and the
 * geometry cannot disagree.
 *
 * Outlines arrive as [x, z] pairs in centimetres, centred on the body axis,
 * sampled at a fixed angular resolution shared by both surfaces.
 */

const CM_TO_M = 0.01

/** Convert a ring's height fraction to a world Y, measured from the feet. */
function ringY(ring: SurfaceRing, heightM: number): number {
  return heightM * (1 - ring.height_fraction)
}

/**
 * Centripetal Catmull-Rom interpolation, evaluated one coordinate at a time.
 *
 * This replaces the per-segment smootherstep that used to sit here.
 * Smootherstep has a zero derivative at *both* ends of every segment, so the
 * lofted surface flattened at each control ring and steepened between them.
 * That rendered as a horizontal terrace at every ring - clearly visible
 * across the shoulders, where the body widens from a 13 cm neck to a 46 cm
 * shoulder in about 8 cm of height. A spline is continuous in slope *through*
 * its control points, so the terracing disappears.
 *
 * The centripetal parameterisation is chosen over the uniform one because
 * uniform Catmull-Rom overshoots when control points are unevenly spaced, and
 * this stack is exactly that: outlines change by a few millimetres between
 * waist rings and by centimetres between shoulder rings. An overshoot would
 * render a bulge no measurement supports.
 */
function interpolateAxis(
  p: [number, number, number, number],
  k: [number, number, number, number],
  t: number,
): number {
  const lerp = (a: number, b: number, ta: number, tb: number, x: number): number =>
    tb === ta ? a : a + ((b - a) * (x - ta)) / (tb - ta)

  const x = k[1] + t * (k[2] - k[1])
  const a1 = lerp(p[0], p[1], k[0], k[1], x)
  const a2 = lerp(p[1], p[2], k[1], k[2], x)
  const a3 = lerp(p[2], p[3], k[2], k[3], x)
  const b1 = lerp(a1, a2, k[0], k[2], x)
  const b2 = lerp(a2, a3, k[1], k[3], x)
  return lerp(b1, b2, k[1], k[2], x)
}

/**
 * Knot spacing for the centripetal parameterisation.
 *
 * Spacing tracks how much the outline actually changes between two rings,
 * not how far apart they sit on the body, so a fast-changing region gets
 * proportionally more of the parameter range.
 */
function ringKnots(rings: SurfaceRing[]): number[] {
  const knots = [0]
  for (let i = 1; i < rings.length; i++) {
    const a = rings[i - 1]!.points
    const b = rings[i]!.points
    const count = Math.min(a.length, b.length)

    let total = 0
    for (let j = 0; j < count; j++) {
      const [ax, az] = a[j]!
      const [bx, bz] = b[j]!
      total += Math.hypot(bx - ax, bz - az)
    }
    const change = count > 0 ? total / count : 0
    knots.push(knots[i - 1]! + Math.max(Math.sqrt(change), 1e-4))
  }
  return knots
}

/** Clamp an index into a range, so the spline can reuse its end rings. */
function clampIndex(i: number, length: number): number {
  return Math.min(Math.max(i, 0), length - 1)
}

/**
 * Insert interpolated rings between the supplied ones.
 *
 * The backend already interpolates girths for anatomical plausibility; this
 * is a second, purely visual pass that removes the faceting between adjacent
 * outlines. It interpolates the sampled points directly, so it cannot change
 * any measured girth - it only adds intermediate geometry between rings the
 * backend produced.
 */
export function subdivideSurface(rings: SurfaceRing[], steps = 3): SurfaceRing[] {
  if (rings.length < 2 || steps < 1) return rings

  const knots = ringKnots(rings)
  const dense: SurfaceRing[] = []

  for (let i = 0; i < rings.length - 1; i++) {
    const lower = rings[i]!
    const upper = rings[i + 1]!
    dense.push(lower)

    // The spline needs a ring either side of the segment; at the ends the
    // outermost ring stands in for the missing neighbour, which makes the
    // first and last segments behave like a natural end condition rather
    // than curling away from the body.
    const before = rings[clampIndex(i - 1, rings.length)]!
    const after = rings[clampIndex(i + 2, rings.length)]!
    const k: [number, number, number, number] = [
      knots[clampIndex(i - 1, rings.length)]!,
      knots[i]!,
      knots[i + 1]!,
      knots[clampIndex(i + 2, rings.length)]!,
    ]

    const count = Math.min(lower.points.length, upper.points.length)
    for (let s = 1; s <= steps; s++) {
      const t = s / (steps + 1)
      const points: [number, number][] = []

      for (let j = 0; j < count; j++) {
        const b = before.points[j % before.points.length]!
        const l = lower.points[j]!
        const u = upper.points[j]!
        const a = after.points[j % after.points.length]!
        points.push([
          interpolateAxis([b[0], l[0], u[0], a[0]], k, t),
          interpolateAxis([b[1], l[1], u[1], a[1]], k, t),
        ])
      }

      dense.push({
        ...lower,
        label: `${lower.label}~${s}`,
        site: null,
        origin: 'interpolated',
        height_fraction:
          lower.height_fraction + (upper.height_fraction - lower.height_fraction) * t,
        points,
      })
    }
  }

  dense.push(rings[rings.length - 1]!)
  return dense
}

/**
 * Loft a closed surface through a stack of sampled outlines.
 *
 * `vertexColours` supplies one colour per ring per point, so the fit heatmap
 * can vary *around* a level as well as down the body — which is what makes it
 * a clearance field rather than a per-region label.
 */
export function loftSurface(
  rings: SurfaceRing[],
  heightM: number,
  vertexColours?: (THREE.Color | null)[][],
): THREE.BufferGeometry {
  const geometry = new THREE.BufferGeometry()
  if (rings.length < 2) return geometry

  const segments = rings[0]!.points.length
  const positions: number[] = []
  const colours: number[] = []
  const indices: number[] = []

  for (let r = 0; r < rings.length; r++) {
    const ring = rings[r]!
    const y = ringY(ring, heightM)
    const ringColours = vertexColours?.[r]

    for (let s = 0; s < segments; s++) {
      const [x, z] = ring.points[s % ring.points.length]!
      positions.push(x * CM_TO_M, y, z * CM_TO_M)

      const colour = ringColours?.[s] ?? null
      if (colour) colours.push(colour.r, colour.g, colour.b)
      else colours.push(1, 1, 1)
    }
  }

  for (let r = 0; r < rings.length - 1; r++) {
    const base = r * segments
    const next = (r + 1) * segments
    for (let s = 0; s < segments; s++) {
      const s2 = (s + 1) % segments
      indices.push(base + s, next + s, base + s2)
      indices.push(base + s2, next + s, next + s2)
    }
  }

  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3))
  geometry.setAttribute('color', new THREE.Float32BufferAttribute(colours, 3))
  geometry.setIndex(indices)
  // Computed rather than derived analytically: the outlines are superelliptical
  // and asymmetric, so a closed-form normal is no longer a one-liner.
  geometry.computeVertexNormals()
  return geometry
}

// ---------------------------------------------------------------------------
// Clearance colouring
// ---------------------------------------------------------------------------

/**
 * Clearance thresholds, in centimetres of radial gap.
 *
 * These are presentation bands over a measured quantity, not fit verdicts —
 * the fit engine decides what fits. They exist so the viewer can see *where*
 * a garment runs close, at a glance.
 */
export const CLEARANCE_STOPS: { cm: number; colour: THREE.Color }[] = [
  { cm: -1.0, colour: new THREE.Color('#e2504b') }, // intersecting
  { cm: 0.0, colour: new THREE.Color('#f4704f') }, // touching
  { cm: 1.0, colour: new THREE.Color('#f0b849') }, // very close
  { cm: 2.5, colour: new THREE.Color('#35d68a') }, // comfortable
  { cm: 5.0, colour: new THREE.Color('#4d9fff') }, // roomy
  { cm: 9.0, colour: new THREE.Color('#7f5af0') }, // loose
]

const UNKNOWN = new THREE.Color('#6b7683')

/**
 * The named contact states, and the colour each is anchored at.
 *
 * The continuous ramp above is what the surface is actually painted with —
 * banding reads as features of the body rather than of the scale. These
 * anchors exist so the legend and the written report use the same colours the
 * gradient passes through at those distances, rather than a second palette
 * that could drift from it.
 */
export const CONTACT_STATES: {
  state: string
  label: string
  upTo: number | null
  colour: THREE.Color
}[] = [
  { state: 'intersecting', label: 'Cannot close', upTo: 0.0, colour: clearanceColour(-0.6) },
  { state: 'contact', label: 'Against the body', upTo: 0.4, colour: clearanceColour(0.2) },
  { state: 'close', label: 'Very close', upTo: 1.2, colour: clearanceColour(0.8) },
  { state: 'normal', label: 'Comfortable', upTo: 5.0, colour: clearanceColour(3.0) },
  { state: 'loose', label: 'Roomy', upTo: null, colour: clearanceColour(7.0) },
]

/** Colour for a named contact state, for legends and per-region badges. */
export function contactStateColour(state: string): THREE.Color {
  const found = CONTACT_STATES.find((s) => s.state === state)
  return (found ? found.colour : UNKNOWN).clone()
}

/**
 * Colour for one radial clearance value, on a continuous ramp.
 *
 * Discrete bands were tried first and produced visible stair-stepping across
 * the surface — the eye reads the band edges as features of the body rather
 * than of the scale. Interpolating between stops keeps the same reference
 * points while letting the gradient carry the detail.
 */
export function clearanceColour(cm: number): THREE.Color {
  const stops = CLEARANCE_STOPS
  if (cm <= stops[0]!.cm) return stops[0]!.colour.clone()
  if (cm >= stops[stops.length - 1]!.cm) return stops[stops.length - 1]!.colour.clone()

  for (let i = 0; i < stops.length - 1; i++) {
    const lower = stops[i]!
    const upper = stops[i + 1]!
    if (cm >= lower.cm && cm <= upper.cm) {
      const t = (cm - lower.cm) / (upper.cm - lower.cm)
      return lower.colour.clone().lerp(upper.colour, t)
    }
  }
  return UNKNOWN.clone()
}

/**
 * Build per-vertex colours for a body surface from a clearance field.
 *
 * Levels the garment does not cover keep a neutral colour rather than being
 * coloured as though they were measured — a shirt says nothing about the legs.
 */
export function clearanceColours(
  rings: SurfaceRing[],
  clearance: ClearanceField | null,
): (THREE.Color | null)[][] {
  if (!clearance) return rings.map((r) => r.points.map(() => UNKNOWN))

  // Clearance is reported at measured levels; every ring between them takes a
  // value interpolated by height, so the gradient runs smoothly down the body
  // instead of stepping at each measured level.
  const known = clearance.rings
    .map((r) => ({ height: r.height_fraction, values: r.clearances_cm }))
    .sort((a, b) => a.height - b.height)

  if (known.length === 0) return rings.map((r) => r.points.map(() => UNKNOWN))

  const sampleAt = (height: number, index: number): number | null => {
    if (height < known[0]!.height || height > known[known.length - 1]!.height) return null
    for (let i = 0; i < known.length - 1; i++) {
      const lower = known[i]!
      const upper = known[i + 1]!
      if (height >= lower.height && height <= upper.height) {
        const span = upper.height - lower.height
        const t = span === 0 ? 0 : (height - lower.height) / span
        const a = lower.values[index % lower.values.length]!
        const b = upper.values[index % upper.values.length]!
        return a + (b - a) * t
      }
    }
    return known[known.length - 1]!.values[index % known[known.length - 1]!.values.length]!
  }

  return rings.map((ring) =>
    ring.points.map((_, index) => {
      const value = sampleAt(ring.height_fraction, index)
      return value === null ? UNKNOWN : clearanceColour(value)
    }),
  )
}

/** Metres of body height, for camera framing and ring placement. */
export function surfaceHeightM(surface: Surface): number {
  return surface.height_cm * CM_TO_M
}
