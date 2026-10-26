import { OrbitControls } from '@react-three/drei'
import { Canvas } from '@react-three/fiber'
import { useMemo } from 'react'
import * as THREE from 'three'

import { buildSkeleton } from '@/features/body3d/geometry'
import {
  clearanceColours,
  fitStateColours,
  loftSurface,
  subdivideSurface,
  surfaceHeightM,
} from '@/features/body3d/surfaceGeometry'
import type {
  BodyModel,
  ClearanceField,
  FitHeatmap,
  Seam,
  SleeveGeometry,
  Surface,
  SurfaceRing,
} from '@/lib/types'

/**
 * The 3D body.
 *
 * Every surface is generated from measurements — there is no imported mesh.
 * The torso is lofted through the asymmetric superelliptical outlines the
 * backend sampled, and coloured by the clearance field measured against those
 * same outlines. The picture and the numbers are therefore the same data.
 */

const NEUTRAL_BODY = '#6b7683'
const GARMENT_TINT = '#4d9fff'

function Torso({
  surface,
  heatmap,
  clearance,
}: {
  surface: Surface
  heatmap: FitHeatmap | null
  clearance: ClearanceField | null
}) {
  const geometry = useMemo(() => {
    const dense = subdivideSurface(surface.rings, 3)
    // Fit states when the backend supplied them, which is whenever a garment
    // is on the body. The raw clearance ramp remains only as the fallback for
    // an undressed body, where there is no band to judge against and the
    // honest thing to show is distance rather than a verdict.
    const colours = heatmap
      ? fitStateColours(dense, heatmap)
      : clearanceColours(dense, clearance)
    return loftSurface(dense, surfaceHeightM(surface), colours)
  }, [surface, heatmap, clearance])

  return (
    <mesh geometry={geometry}>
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
 * The garment, lofted from its own measured outlines.
 *
 * Not a scaled copy of the body: a shirt cut with a straight side seam does
 * not follow the wearer's waist, and this shows that. It remains a geometric
 * shell — no draping, gravity or collision response is simulated.
 */
function GarmentShell({ surface }: { surface: Surface }) {
  const geometry = useMemo(
    () => loftSurface(subdivideSurface(surface.rings, 3), surfaceHeightM(surface)),
    [surface],
  )

  return (
    <mesh geometry={geometry}>
      <meshStandardMaterial
        color={GARMENT_TINT}
        transparent
        opacity={0.2}
        roughness={0.9}
        side={THREE.DoubleSide}
        depthWrite={false}
      />
    </mesh>
  )
}

/**
 * The collar, drawn as its own ring rather than lofted into the torso.
 *
 * A collar is an opening around the neck, not a cross-section of the shirt.
 * Interpolating it into the torso once made the shell run from ~41 cm at the
 * neck to ~116 cm at the chest straight through the shoulders, painting a
 * false intersection across the whole upper body.
 */
function Collar({ ring, heightM }: { ring: SurfaceRing; heightM: number }) {
  const object = useMemo(() => {
    const y = heightM * (1 - ring.height_fraction)
    const points = ring.points.map(([x, z]) => new THREE.Vector3(x * 0.01, y, z * 0.01))
    points.push(points[0]!.clone())
    const geometry = new THREE.BufferGeometry().setFromPoints(points)
    return new THREE.LineLoop(
      geometry,
      new THREE.LineBasicMaterial({ color: GARMENT_TINT, transparent: true, opacity: 0.85 }),
    )
  }, [ring, heightM])

  return <primitive object={object} />
}

/**
 * A sleeve, lofted down the arm from the shoulder point.
 *
 * Its length is the garment's measured sleeve length and its cuff girth the
 * measured cuff where one is recorded. The upper girth is derived — no
 * garment dimension describes a bicep — so a sleeve is only drawn when the
 * wearer's upper-arm girth is known to derive it from.
 */
function Sleeve({ sleeve, heightM }: { sleeve: SleeveGeometry; heightM: number }) {
  const geometry = useMemo(() => {
    const positions: number[] = []
    const indices: number[] = []
    const segments = sleeve.rings[0]!.points.length

    // The sleeve hangs down and slightly outward from the shoulder point.
    const originX = sleeve.origin_x_cm * 0.01
    const drift = sleeve.side * 0.055

    sleeve.rings.forEach((ring, r) => {
      const t = r / Math.max(1, sleeve.rings.length - 1)
      const y = heightM * (1 - ring.height_fraction)
      const cx = originX + drift * t
      for (let s = 0; s < segments; s++) {
        const [x, z] = ring.points[s % ring.points.length]!
        positions.push(cx + x * 0.01, y, z * 0.01)
      }
    })

    for (let r = 0; r < sleeve.rings.length - 1; r++) {
      const base = r * segments
      const next = (r + 1) * segments
      for (let s = 0; s < segments; s++) {
        const s2 = (s + 1) % segments
        indices.push(base + s, next + s, base + s2)
        indices.push(base + s2, next + s, next + s2)
      }
    }

    const g = new THREE.BufferGeometry()
    g.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3))
    g.setIndex(indices)
    g.computeVertexNormals()
    return g
  }, [sleeve, heightM])

  return (
    <mesh geometry={geometry}>
      <meshStandardMaterial
        color={GARMENT_TINT}
        transparent
        opacity={0.2}
        roughness={0.9}
        side={THREE.DoubleSide}
        depthWrite={false}
      />
    </mesh>
  )
}

/**
 * A limb as a tapered tube through a few radii, rather than one capsule.
 *
 * A uniform capsule is the wrong shape for an arm or a leg: both narrow
 * markedly towards the wrist and ankle, and an arm has an elbow. The radii
 * come from measurements where measurements exist — the upper-arm girth sets
 * the bicep, the hip section sets the thigh — and the taper towards the
 * extremity is a stated proportion, because nothing measures a wrist here.
 */
function TaperedLimb({
  x,
  topY,
  length,
  radii,
  lean = 0,
  capTop = true,
}: {
  x: number
  topY: number
  length: number
  radii: number[]
  lean?: number
  /** False when the limb starts inside the torso, which covers its opening. */
  capTop?: boolean
}) {
  const geometry = useMemo(() => {
    const segments = 20
    const positions: number[] = []
    const indices: number[] = []

    for (let r = 0; r < radii.length; r++) {
      const t = r / (radii.length - 1)
      const y = topY - length * t
      const cx = x + lean * t
      for (let s = 0; s < segments; s++) {
        const theta = (2 * Math.PI * s) / segments
        positions.push(
          cx + radii[r]! * Math.cos(theta),
          y,
          radii[r]! * Math.sin(theta),
        )
      }
    }

    for (let r = 0; r < radii.length - 1; r++) {
      const base = r * segments
      const next = (r + 1) * segments
      for (let s = 0; s < segments; s++) {
        const s2 = (s + 1) % segments
        indices.push(base + s, next + s, base + s2)
        indices.push(base + s2, next + s, next + s2)
      }
    }

    const g = new THREE.BufferGeometry()
    g.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3))
    g.setIndex(indices)
    g.computeVertexNormals()
    return g
  }, [x, topY, length, radii, lean])

  return (
    <>
      <mesh geometry={geometry}>
        <meshStandardMaterial color={NEUTRAL_BODY} roughness={0.62} />
      </mesh>
      {/* Rounded caps so the tube does not end in an open disc. The top cap
          is skipped where the torso already closes it — drawn there it reads
          as a ball floating beside the shoulder. */}
      {capTop && (
        <mesh position={[x, topY, 0]}>
          <sphereGeometry args={[radii[0]!, 16, 12]} />
          <meshStandardMaterial color={NEUTRAL_BODY} roughness={0.62} />
        </mesh>
      )}
      <mesh position={[x + lean, topY - length, 0]}>
        <sphereGeometry args={[radii[radii.length - 1]!, 16, 12]} />
        <meshStandardMaterial color={NEUTRAL_BODY} roughness={0.62} />
      </mesh>
    </>
  )
}

/**
 * The garment's seams, drawn as lines over the shell.
 *
 * These are where the panels are joined, and every one is placed by a
 * measurement the catalogue records — no seam is drawn for the look of it.
 * They make the shell read as a garment with construction rather than a tube.
 */
const SEAM_COLOURS: Record<string, string> = {
  shoulder: '#9fc9ff',
  side: '#7fb2ff',
  armhole: '#c3a3ff',
  hem: '#8fd8ff',
  collar: '#4d9fff',
}

function Seams({ seams, heightM }: { seams: Seam[]; heightM: number }) {
  const objects = useMemo(
    () =>
      seams.map((seam) => {
        const points = seam.points.map(
          ([x, z, h]) => new THREE.Vector3(x * 0.01, heightM * (1 - h), z * 0.01),
        )
        const geometry = new THREE.BufferGeometry().setFromPoints(points)
        const material = new THREE.LineBasicMaterial({
          color: SEAM_COLOURS[seam.kind] ?? '#9fc9ff',
          transparent: true,
          opacity: 0.55,
        })
        // Closed paths (hem, armhole, collar) loop; seams that run down the
        // body do not.
        const closed = seam.kind === 'hem' || seam.kind === 'armhole' || seam.kind === 'collar'
        return {
          key: seam.label,
          object: closed
            ? new THREE.LineLoop(geometry, material)
            : new THREE.Line(geometry, material),
        }
      }),
    [seams, heightM],
  )

  return (
    <group>
      {objects.map((o) => (
        <primitive key={o.key} object={o.object} />
      ))}
    </group>
  )
}

/** Head, arms and legs: context so the torso reads as a body. */
function Limbs({ model }: { model: BodyModel }) {
  const s = useMemo(() => buildSkeleton(model), [model])

  // Arm: bicep from the measured girth, narrowing through the elbow to the
  // wrist. The proportions below the bicep are stated assumptions — no
  // measurement in this system describes a forearm or a wrist.
  const armRadii = [
    s.upperArmRadius * 1.02,
    s.upperArmRadius * 0.92,
    s.upperArmRadius * 0.8,
    s.upperArmRadius * 0.78,
    s.upperArmRadius * 0.66,
    s.upperArmRadius * 0.52,
  ]
  // A leg narrows from thigh to knee, then far less to the ankle. Tapering
  // smoothly all the way down instead made it read as a spindle.
  const legRadii = [
    s.thighRadius * 1.04,
    s.thighRadius * 0.94,
    s.thighRadius * 0.74,
    s.thighRadius * 0.62,
    s.thighRadius * 0.55,
    s.thighRadius * 0.5,
  ]

  return (
    <group>
      <mesh position={[0, s.headCentreY, 0]}>
        <sphereGeometry args={[s.headRadius, 32, 24]} />
        <meshStandardMaterial color={NEUTRAL_BODY} roughness={0.62} />
      </mesh>
      {[1, -1].map((side) => (
        <TaperedLimb
          key={`arm-${side}`}
          // Tucked slightly inside the shoulder line and started above it,
          // so the open top of the tube is hidden inside the shoulder mass.
          // Sitting it outside and below left a visible flat cut at the
          // armhole; capping it instead put a ball beside the shoulder.
          x={side * (s.shoulderHalfSpan - s.upperArmRadius * 0.18)}
          topY={s.shoulderY + s.upperArmRadius * 0.35}
          length={s.armLength + s.upperArmRadius * 0.35}
          radii={armRadii}
          lean={side * s.upperArmRadius * 0.5}
          capTop={false}
        />
      ))}
      {[1, -1].map((side) => (
        <TaperedLimb
          key={`leg-${side}`}
          x={side * s.hipHalfSpan}
          // Overlapped into the hip for the same reason as the arms.
          topY={s.legLength + s.thighRadius * 0.8}
          length={s.legLength + s.thighRadius * 0.8}
          radii={legRadii}
          lean={-side * s.hipHalfSpan * 0.1}
          capTop={false}
        />
      ))}
    </group>
  )
}

/** The measured cross-sections, drawn as outlines. */
function SectionRings({ surface }: { surface: Surface }) {
  // Built as THREE objects and mounted with <primitive> rather than R3F's
  // <line> element: in React 19's JSX types that name resolves to
  // SVGLineElement, so the intrinsic element will not accept a geometry prop.
  const lines = useMemo(() => {
    const heightM = surfaceHeightM(surface)
    const material = new THREE.LineBasicMaterial({
      color: '#9fc9ff',
      transparent: true,
      opacity: 0.8,
    })

    return surface.rings
      .filter((ring) => ring.origin === 'measured')
      .map((ring) => {
        const y = heightM * (1 - ring.height_fraction)
        const points = ring.points.map(
          ([x, z]) => new THREE.Vector3(x * 0.01, y, z * 0.01),
        )
        points.push(points[0]!.clone())
        const geometry = new THREE.BufferGeometry().setFromPoints(points)
        return { label: ring.label, object: new THREE.Line(geometry, material) }
      })
  }, [surface])

  return (
    <group>
      {lines.map((ring) => (
        <primitive key={ring.label} object={ring.object} />
      ))}
    </group>
  )
}

export interface BodyViewProps {
  model: BodyModel
  surface: Surface
  garmentSurface?: Surface | null
  collar?: SurfaceRing | null
  sleeves?: SleeveGeometry[]
  seams?: Seam[]
  clearance?: ClearanceField | null
  heatmap?: FitHeatmap | null
  showGarment?: boolean
  showSections?: boolean
  className?: string
}

export function BodyView({
  model,
  surface,
  garmentSurface = null,
  collar = null,
  sleeves = [],
  seams = [],
  clearance = null,
  heatmap = null,
  showGarment = false,
  showSections = false,
  className,
}: BodyViewProps) {
  const heightM = surfaceHeightM(surface)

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

        {/*
          Lit so the clearance colours read the same from every angle. The
          back fill used to be less than half the key light and strongly
          blue, which left the rear of the heatmap dark enough that a red
          band there was hard to distinguish from a green one - and the
          camera orbits freely, so that view is one drag away.
        */}
        <ambientLight intensity={0.62} />
        <directionalLight position={[2.5, 3.5, 3]} intensity={1.75} />
        <directionalLight position={[-3, 1.5, -2.5]} intensity={1.25} color="#a8c4ff" />
        <directionalLight position={[0, -2, 1.5]} intensity={0.25} color="#ffffff" />

        <group position={[0, -heightM / 2, 0]}>
          <Torso
            surface={surface}
            heatmap={showGarment ? heatmap : null}
            clearance={showGarment ? clearance : null}
          />
          <Limbs model={model} />
          {showSections && <SectionRings surface={surface} />}
          {showGarment && garmentSurface && <GarmentShell surface={garmentSurface} />}
          {showGarment && collar && <Collar ring={collar} heightM={heightM} />}
          {showGarment &&
            sleeves.map((sleeve) => (
              <Sleeve key={sleeve.side} sleeve={sleeve} heightM={heightM} />
            ))}
          {showGarment && seams.length > 0 && <Seams seams={seams} heightM={heightM} />}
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
