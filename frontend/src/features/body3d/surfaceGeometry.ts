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

/** Smootherstep: zero first and second derivatives at both ends. */
function smootherstep(t: number): number {
  return t * t * t * (t * (t * 6 - 15) + 10)
}

/**
 * Insert interpolated rings between the supplied ones.
 *
 * The backend already interpolates girths for anatomical plausibility; this
 * is a second, purely visual pass that removes the faceting between adjacent
 * outlines. It interpolates the sampled points directly, so it cannot change
 * any measured girth - it only adds intermediate geometry.
 */
export function subdivideSurface(rings: SurfaceRing[], steps = 3): SurfaceRing[] {
  if (rings.length < 2 || steps < 1) return rings

  const dense: SurfaceRing[] = []
  for (let i = 0; i < rings.length - 1; i++) {
    const lower = rings[i]!
    const upper = rings[i + 1]!
    dense.push(lower)

    const count = Math.min(lower.points.length, upper.points.length)
    for (let s = 1; s <= steps; s++) {
      const t = s / (steps + 1)
      const eased = smootherstep(t)
      const points: [number, number][] = []
      for (let p = 0; p < count; p++) {
        const [lx, lz] = lower.points[p]!
        const [ux, uz] = upper.points[p]!
        points.push([lx + (ux - lx) * eased, lz + (uz - lz) * eased])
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
