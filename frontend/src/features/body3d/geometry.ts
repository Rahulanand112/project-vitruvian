import * as THREE from 'three'

import type { BodyModel, CrossSection } from '@/lib/types'

/**
 * Building the avatar from the measurement model.
 *
 * The torso is a surface lofted through the same elliptical cross-sections
 * the fit engine compares garments against. Nothing here is decorative
 * geometry chosen to look human: every ring's width and depth comes from a
 * measurement, so changing a measurement visibly changes the body, and the
 * shape on screen is the shape being reasoned about.
 *
 * All values are converted to metres, since a 1.75-unit-tall body sits
 * comfortably in a default Three.js camera frustum.
 */

const CM_TO_M = 0.01

export interface Ring {
  /** Height above the floor, in metres. */
  y: number
  /** Side-to-side extent, in metres. */
  width: number
  /** Front-to-back extent, in metres. */
  depth: number
  /** The measurement site this ring came from, where it came from one. */
  site?: CrossSection['site']
}

/**
 * Rings the model does not measure but the silhouette needs.
 *
 * The shoulder is a linear span rather than a girth, so it has no
 * cross-section of its own; without it the torso would rise straight from the
 * chest to the neck and read as a cylinder. The crotch ring closes the torso
 * where the legs begin.
 *
 * Both are marked by their absence of a `site`, so nothing downstream
 * mistakes them for measurements.
 */
const SHOULDER_HEIGHT_FRACTION = 0.19
const CROTCH_HEIGHT_FRACTION = 0.55
const SHOULDER_DEPTH_OF_CHEST = 0.86
const CROTCH_WIDTH_OF_HIP = 0.88

/** Interpolated rings inserted between each measured pair. */
const SUBDIVISIONS = 7

/** Smootherstep: zero first and second derivatives at both ends. */
function smootherstep(t: number): number {
  return t * t * t * (t * (t * 6 - 15) + 10)
}

function ringFromSection(section: CrossSection, heightM: number): Ring {
  return {
    y: heightM * (1 - section.height_fraction),
    width: section.width_cm * CM_TO_M,
    depth: section.depth_cm * CM_TO_M,
    site: section.site,
  }
}

/**
 * Assemble the torso's control rings, top to bottom, then return them ordered
 * bottom-up so the loft runs in a consistent direction.
 */
export function buildControlRings(model: BodyModel): Ring[] {
  const heightM = model.height_cm * CM_TO_M
  const rings: Ring[] = model.sections.map((section) => ringFromSection(section, heightM))

  const chest = model.sections.find((s) => s.site === 'chest_girth')
  const hip = model.sections.find((s) => s.site === 'hip_girth')

  if (chest && model.shoulder_width_cm) {
    rings.push({
      y: heightM * (1 - SHOULDER_HEIGHT_FRACTION),
      width: model.shoulder_width_cm * CM_TO_M,
      depth: chest.depth_cm * SHOULDER_DEPTH_OF_CHEST * CM_TO_M,
    })
  }

  if (hip) {
    rings.push({
      y: heightM * (1 - CROTCH_HEIGHT_FRACTION),
      width: hip.width_cm * CROTCH_WIDTH_OF_HIP * CM_TO_M,
      depth: hip.depth_cm * CROTCH_WIDTH_OF_HIP * CM_TO_M,
    })
  }

  return rings.sort((a, b) => a.y - b.y)
}

/**
 * Insert interpolated rings so the lofted surface is smooth.
 *
 * Linear interpolation would give the torso visible creases at every measured
 * level; smootherstep eases into and out of each one.
 */
export function subdivideRings(rings: Ring[], subdivisions = SUBDIVISIONS): Ring[] {
  if (rings.length < 2) return rings

  const dense: Ring[] = []
  for (let i = 0; i < rings.length - 1; i++) {
    const lower = rings[i]!
    const upper = rings[i + 1]!
    dense.push(lower)

    for (let step = 1; step <= subdivisions; step++) {
      const t = step / (subdivisions + 1)
      const eased = smootherstep(t)
      dense.push({
        y: lower.y + (upper.y - lower.y) * t,
        width: lower.width + (upper.width - lower.width) * eased,
        depth: lower.depth + (upper.depth - lower.depth) * eased,
      })
    }
  }
  dense.push(rings[rings.length - 1]!)
  return dense
}

/**
 * Loft a closed surface through a stack of elliptical rings.
 *
 * `ringColours`, when supplied, is one colour per *control* ring and is
 * interpolated down the surface as vertex colours. That is how the fit
 * heatmap is drawn: the colours come from the same per-region fit scores
 * shown in the numbers, so the picture cannot say something different.
 */
export function loftRings(
  rings: Ring[],
  segments = 48,
  ringColours?: (THREE.Color | null)[],
): THREE.BufferGeometry {
  if (rings.length < 2) {
    return new THREE.BufferGeometry()
  }

  const positions: number[] = []
  const normals: number[] = []
  const colours: number[] = []
  const indices: number[] = []

  for (let r = 0; r < rings.length; r++) {
    const ring = rings[r]!
    const a = ring.width / 2
    const b = ring.depth / 2
    const colour = ringColours?.[r] ?? null

    for (let s = 0; s < segments; s++) {
      const theta = (s / segments) * Math.PI * 2
      const cos = Math.cos(theta)
      const sin = Math.sin(theta)

      positions.push(a * cos, ring.y, b * sin)

      // Ellipse normal: the gradient of (x/a)^2 + (z/b)^2, normalised.
      const nx = cos / Math.max(a, 1e-6)
      const nz = sin / Math.max(b, 1e-6)
      const length = Math.hypot(nx, nz) || 1
      normals.push(nx / length, 0, nz / length)

      if (colour) {
        colours.push(colour.r, colour.g, colour.b)
      } else {
        colours.push(1, 1, 1)
      }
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

  const geometry = new THREE.BufferGeometry()
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3))
  geometry.setAttribute('normal', new THREE.Float32BufferAttribute(normals, 3))
  geometry.setAttribute('color', new THREE.Float32BufferAttribute(colours, 3))
  geometry.setIndex(indices)
  return geometry
}

/**
 * Spread control-ring colours across the subdivided stack.
 *
 * Subdivision multiplies the ring count, so a colour supplied per measured
 * ring has to be carried onto the interpolated ones between them. Colours are
 * blended so a region's fit fades into its neighbour rather than banding.
 */
export function expandColours(
  controlColours: (THREE.Color | null)[],
  subdivisions = SUBDIVISIONS,
): (THREE.Color | null)[] {
  if (controlColours.length < 2) return controlColours

  const expanded: (THREE.Color | null)[] = []
  for (let i = 0; i < controlColours.length - 1; i++) {
    const lower = controlColours[i] ?? null
    const upper = controlColours[i + 1] ?? null
    expanded.push(lower)

    for (let step = 1; step <= subdivisions; step++) {
      const t = step / (subdivisions + 1)
      if (lower && upper) {
        expanded.push(lower.clone().lerp(upper, t))
      } else {
        expanded.push(t < 0.5 ? lower : upper)
      }
    }
  }
  expanded.push(controlColours[controlColours.length - 1] ?? null)
  return expanded
}

/** Where the limbs and head attach, derived from the same model. */
export interface Skeleton {
  headCentreY: number
  headRadius: number
  shoulderY: number
  shoulderHalfSpan: number
  armLength: number
  hipY: number
  hipHalfSpan: number
  legLength: number
  upperArmRadius: number
  thighRadius: number
}

export function buildSkeleton(model: BodyModel): Skeleton {
  const heightM = model.height_cm * CM_TO_M
  const chest = model.sections.find((s) => s.site === 'chest_girth')
  const hip = model.sections.find((s) => s.site === 'hip_girth')

  const shoulderSpan = (model.shoulder_width_cm ?? 44) * CM_TO_M
  const hipWidth = (hip?.width_cm ?? 34) * CM_TO_M

  // The arm is drawn from its measured girth when the profile has one. It
  // used to be a fraction of chest width, which meant the fit engine scored a
  // 32 cm arm while the renderer drew a 22 cm one — so a sleeve built to the
  // measurement looked baggy on an arm that was never that size. Falling back
  // to the chest proportion only when nothing was measured.
  const armRadiusM =
    model.upper_arm_girth_cm != null && model.upper_arm_girth_cm > 0
      ? (model.upper_arm_girth_cm / (2 * Math.PI)) * CM_TO_M
      : (chest?.width_cm ?? 36) * CM_TO_M * 0.075

  // Head height is about one seventh of stature in adult proportion; the
  // radius is half of that, slightly narrowed so it does not read as a ball.
  const headRadius = (heightM / 7.5) * 0.5

  return {
    headCentreY: heightM - headRadius * 1.25,
    headRadius,
    shoulderY: heightM * (1 - SHOULDER_HEIGHT_FRACTION),
    shoulderHalfSpan: shoulderSpan / 2,
    armLength: (model.sleeve_length_cm ?? 60) * CM_TO_M,
    hipY: heightM * (1 - CROTCH_HEIGHT_FRACTION),
    hipHalfSpan: hipWidth / 4,
    legLength: heightM * CROTCH_HEIGHT_FRACTION,
    upperArmRadius: armRadiusM,
    thighRadius: hipWidth * 0.19,
  }
}
