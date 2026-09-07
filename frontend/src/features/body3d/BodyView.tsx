import { OrbitControls } from '@react-three/drei'
import { Canvas } from '@react-three/fiber'
import { useMemo } from 'react'
import * as THREE from 'three'

import {
  buildControlRings,
  buildSkeleton,
  expandColours,
  loftRings,
  type Ring,
  subdivideRings,
} from '@/features/body3d/geometry'
import type { BodyModel, FitClassification, SizeFitResult } from '@/lib/types'

/**
 * The 3D body.
 *
 * Every surface is generated from the measurement model - there is no imported
 * mesh. That is deliberate: the avatar is the geometry the fit engine reasons
 * over, made visible, rather than an artist's impression standing next to the
 * numbers. Change a measurement and the body changes, because it must.
 */

/** Fit colours. Green, amber and red are reserved for exactly this. */
const FIT_COLOURS: Record<FitClassification, string> = {
  good: '#35d68a',
  tight: '#f0b849',
  loose: '#f0b849',
  too_tight: '#e2504b',
  too_loose: '#f4704f',
}

const NEUTRAL_BODY = '#6b7683'
const GARMENT_TINT = '#4d9fff'

/** Which fit dimension governs each body cross-section. */
const SITE_TO_DIMENSION: Record<string, string> = {
  chest_girth: 'chest_width',
  waist_girth: 'waist_width',
  hip_girth: 'hem_width',
  neck_girth: 'neck_width',
}

function classificationFor(
  site: string | undefined,
  fit: SizeFitResult | null,
): FitClassification | null {
  if (!site || !fit) return null
  const dimension = SITE_TO_DIMENSION[site]
  if (!dimension) return null
  return fit.dimensions.find((d) => d.dimension === dimension)?.classification ?? null
}

function Torso({ model, fit }: { model: BodyModel; fit: SizeFitResult | null }) {
  const geometry = useMemo(() => {
    const control = buildControlRings(model)
    const colours = control.map((ring) => {
      const classification = classificationFor(ring.site, fit)
      return classification
        ? new THREE.Color(FIT_COLOURS[classification])
        : new THREE.Color(NEUTRAL_BODY)
    })
    return loftRings(subdivideRings(control), 48, expandColours(colours))
  }, [model, fit])

  return (
    <mesh geometry={geometry} castShadow>
      <meshStandardMaterial
        vertexColors
        roughness={0.62}
        metalness={0.05}
        side={THREE.DoubleSide}
      />
    </mesh>
  )
}

/**
 * The garment, drawn as the body's own cross-sections scaled up to the
 * garment's circumference.
 *
 * This is a geometric shell, not a cloth simulation, and it is not pretending
 * to be one: no draping, no gravity, no collision. What it shows honestly is
 * clearance - the visible gap between body and garment at each level *is* the
 * ease the fit engine calculated.
 */
function GarmentShell({ model, fit }: { model: BodyModel; fit: SizeFitResult }) {
  const geometry = useMemo(() => {
    const control = buildControlRings(model)

    const scaled: Ring[] = control.map((ring) => {
      const dimension = ring.site ? SITE_TO_DIMENSION[ring.site] : undefined
      const result = dimension
        ? fit.dimensions.find((d) => d.dimension === dimension)
        : undefined

      if (!result || !ring.site) {
        return ring
      }

      // Same aspect ratio, scaled to the garment's circumference. Perimeter
      // scales linearly with size, so the ratio of girths is the scale factor.
      const factor = result.garment_equivalent_cm / result.body_value_cm
      return { ...ring, width: ring.width * factor, depth: ring.depth * factor }
    })

    // Carry the scale of the nearest scaled ring onto the unmeasured ones
    // (shoulder, crotch) so the shell does not pinch back to the body there.
    const smoothed: Ring[] = []
    for (let index = 0; index < scaled.length; index++) {
      const ring = scaled[index]!
      const original = control[index]!

      if (ring.site) {
        smoothed.push(ring)
        continue
      }

      const previous = smoothed[smoothed.length - 1]
      const previousOriginal = index > 0 ? control[index - 1] : undefined
      const factor =
        previous && previousOriginal ? previous.width / previousOriginal.width : 1

      smoothed.push({
        ...ring,
        width: original.width * factor,
        depth: original.depth * factor,
      })
    }

    return loftRings(subdivideRings(smoothed), 48)
  }, [model, fit])

  return (
    <mesh geometry={geometry}>
      <meshStandardMaterial
        color={GARMENT_TINT}
        transparent
        opacity={0.22}
        roughness={0.9}
        side={THREE.DoubleSide}
        depthWrite={false}
      />
    </mesh>
  )
}

/** Head, arms and legs: context so the torso reads as a body. */
function Limbs({ model }: { model: BodyModel }) {
  const s = useMemo(() => buildSkeleton(model), [model])
  const material = <meshStandardMaterial color={NEUTRAL_BODY} roughness={0.62} />

  const arm = (side: 1 | -1) => (
    <mesh
      key={`arm-${side}`}
      position={[side * (s.shoulderHalfSpan + s.upperArmRadius * 0.4), s.shoulderY - s.armLength / 2, 0]}
      rotation={[0, 0, side * 0.06]}
    >
      <capsuleGeometry args={[s.upperArmRadius, s.armLength * 0.86, 4, 16]} />
      {material}
    </mesh>
  )

  const leg = (side: 1 | -1) => (
    <mesh key={`leg-${side}`} position={[side * s.hipHalfSpan, s.legLength / 2, 0]}>
      <capsuleGeometry args={[s.thighRadius, s.legLength * 0.82, 4, 16]} />
      {material}
    </mesh>
  )

  return (
    <group>
      <mesh position={[0, s.headCentreY, 0]}>
        <sphereGeometry args={[s.headRadius, 32, 24]} />
        <meshStandardMaterial color={NEUTRAL_BODY} roughness={0.62} />
      </mesh>
      {arm(1)}
      {arm(-1)}
      {leg(1)}
      {leg(-1)}
    </group>
  )
}

/** The measured cross-sections, drawn as outlines. */
function SectionRings({ model }: { model: BodyModel }) {
  // Built as THREE objects and mounted with <primitive> rather than R3F's
  // <line> element: in React 19's JSX types that name resolves to SVGLineElement,
  // so the intrinsic element will not accept a geometry prop.
  const lines = useMemo(() => {
    const heightM = model.height_cm * 0.01
    const material = new THREE.LineBasicMaterial({
      color: '#9fc9ff',
      transparent: true,
      opacity: 0.85,
    })

    return model.sections.map((section) => {
      const points: THREE.Vector3[] = []
      const a = section.width_cm * 0.005
      const b = section.depth_cm * 0.005
      const y = heightM * (1 - section.height_fraction)
      for (let i = 0; i <= 64; i++) {
        const t = (i / 64) * Math.PI * 2
        points.push(new THREE.Vector3(a * Math.cos(t), y, b * Math.sin(t)))
      }
      const geometry = new THREE.BufferGeometry().setFromPoints(points)
      return { site: section.site, object: new THREE.Line(geometry, material) }
    })
  }, [model])

  return (
    <group>
      {lines.map((ring) => (
        <primitive key={ring.site} object={ring.object} />
      ))}
    </group>
  )
}

export interface BodyViewProps {
  model: BodyModel
  fit?: SizeFitResult | null
  showGarment?: boolean
  showSections?: boolean
  className?: string
}

export function BodyView({
  model,
  fit = null,
  showGarment = false,
  showSections = false,
  className,
}: BodyViewProps) {
  const heightM = model.height_cm * 0.01

  // Frame the whole body with a little margin. At a vertical field of view of
  // `fov`, the visible height at distance d is 2*d*tan(fov/2); solving for the
  // distance that fits the body keeps the framing correct for any height.
  const fov = 34
  const distance = (heightM * 1.12) / (2 * Math.tan((fov * Math.PI) / 360))

  return (
    <div className={className}>
      <Canvas
        camera={{ position: [0, 0, distance], fov }}
        dpr={[1, 1.75]}
        gl={{ antialias: true }}
      >
        <color attach="background" args={['#0a0b0d']} />

        {/* Three lights rather than an HDR environment: an environment map is
            a large download and buys little on a matte, untextured surface.
            Key from the front right, cool fill from behind left to separate the
            silhouette from the background, and a low ambient so the unlit side
            does not go black. */}
        <ambientLight intensity={0.5} />
        <directionalLight position={[2.5, 3.5, 3]} intensity={1.9} />
        <directionalLight position={[-3, 1.5, -2.5]} intensity={0.85} color="#7fa8ff" />
        <directionalLight position={[0, -2, 1.5]} intensity={0.25} color="#ffffff" />

        <group position={[0, -heightM / 2, 0]}>
          <Torso model={model} fit={fit} />
          <Limbs model={model} />
          {showSections && <SectionRings model={model} />}
          {showGarment && fit && <GarmentShell model={model} fit={fit} />}
        </group>

        <OrbitControls
          enablePan={false}
          target={[0, 0, 0]}
          minDistance={1.0}
          maxDistance={distance * 1.8}
          minPolarAngle={Math.PI * 0.12}
          maxPolarAngle={Math.PI * 0.88}
        />
      </Canvas>
    </div>
  )
}
