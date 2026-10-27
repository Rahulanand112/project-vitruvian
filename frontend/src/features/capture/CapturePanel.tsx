import type { NormalizedLandmark } from '@mediapipe/tasks-vision'
import { useCallback, useEffect, useRef, useState } from 'react'

import { Panel } from '@/components/ui/Panel'
import { extractView, type ExtractionResult } from '@/features/capture/extract'
import {
  analyseImage,
  NoPersonDetectedError,
  type SilhouetteMask,
} from '@/features/capture/mediapipe'
import { estimateMeasurements } from '@/lib/api'
import { cn } from '@/lib/cn'
import type { CaptureSubmission, ViewCapture } from '@/lib/types'
import { useProfile } from '@/store/profile'

/**
 * Body capture.
 *
 * Photographs are decoded, analysed and discarded in the browser. Nothing is
 * uploaded: what reaches the server is the width profile and the landmark
 * coordinates, which is why this panel can promise what it promises.
 *
 * The preview draws the silhouette the extractor actually measured, rather
 * than a progress spinner. If the segmentation went wrong, the user can see
 * that it went wrong instead of being handed a confident number derived from
 * a bad mask - and, since the precision pass, can drag the landmark that went
 * wrong back onto their body rather than only being told about it.
 */

/**
 * Landmarks the measurement depends on, and can therefore be corrected.
 *
 * Deliberately not all 33. A draggable ankle would invite the user to spend
 * effort on something no measurement reads, and every handle on screen makes
 * the ones that matter harder to grab.
 */
const CORRECTABLE: { index: number; label: string }[] = [
  { index: 11, label: 'left shoulder' },
  { index: 12, label: 'right shoulder' },
  { index: 13, label: 'left elbow' },
  { index: 14, label: 'right elbow' },
  { index: 15, label: 'left wrist' },
  { index: 16, label: 'right wrist' },
  { index: 23, label: 'left hip' },
  { index: 24, label: 'right hip' },
]

const GRAB_RADIUS_PX = 14

interface ViewState {
  bitmap: ImageBitmap
  /** Kept so a corrected landmark can be re-measured without re-running the models. */
  mask: SilhouetteMask
  landmarks: NormalizedLandmark[]
  /** Indices the user has positioned themselves. */
  corrected: ReadonlySet<number>
  result: ExtractionResult
}

function rebuild(
  view: 'front' | 'side',
  bitmap: ImageBitmap,
  mask: SilhouetteMask,
  landmarks: NormalizedLandmark[],
  corrected: ReadonlySet<number>,
): ViewState {
  return {
    bitmap,
    mask,
    landmarks,
    corrected,
    result: extractView(view, landmarks, mask, bitmap.width, bitmap.height),
  }
}

/** Draw the photo with the measured torso widths and landmarks over it. */
function CapturePreview({
  state,
  onMove,
}: {
  state: ViewState
  onMove: (index: number, x: number, y: number) => void
}) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [dragging, setDragging] = useState<number | null>(null)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const context = canvas.getContext('2d')
    if (!context) return

    const { bitmap, result } = state
    const capture = result.capture

    const width = canvas.width
    const height = Math.round((bitmap.height / bitmap.width) * width)
    canvas.height = height

    const scale = width / capture.image_width_px

    context.clearRect(0, 0, width, height)
    context.globalAlpha = 0.55
    context.drawImage(bitmap, 0, 0, width, height)
    context.globalAlpha = 1

    // The measured torso width at a sample of heights. These are the exact
    // numbers sent to the server, drawn where they were taken.
    const top = capture.subject_top_px * scale
    const bottom = capture.subject_bottom_px * scale
    const samples = capture.widths_px.length
    const centreX = width / 2

    context.strokeStyle = '#4d9fff'
    context.lineWidth = 1
    for (let i = 0; i < samples; i += 8) {
      const w = capture.widths_px[i]! * scale
      if (w <= 0) continue
      const y = top + (i / (samples - 1)) * (bottom - top)
      context.beginPath()
      context.moveTo(centreX - w / 2, y)
      context.lineTo(centreX + w / 2, y)
      context.stroke()
    }

    // Subject bounds: the crown and soles the height calibration uses.
    context.strokeStyle = '#35d68a'
    context.lineWidth = 1.5
    context.setLineDash([4, 4])
    for (const y of [top, bottom]) {
      context.beginPath()
      context.moveTo(0, y)
      context.lineTo(width, y)
      context.stroke()
    }
    context.setLineDash([])

    // Landmarks the measurement engine depends on. A corrected one is drawn
    // differently, so the user can see which the model placed and which they
    // did - and so can tell at a glance whether a correction survived.
    for (const { index } of CORRECTABLE) {
      const point = capture.landmarks[index]
      if (!point) continue
      const x = point.x * width
      const y = point.y * height
      const isCorrected = state.corrected.has(index)

      context.beginPath()
      context.arc(x, y, dragging === index ? 6 : 4, 0, Math.PI * 2)
      context.fillStyle = isCorrected ? '#35d68a' : '#f0b849'
      context.fill()
      context.lineWidth = 1.5
      context.strokeStyle = 'rgba(0,0,0,0.45)'
      context.stroke()
    }
  }, [state, dragging])

  /** Canvas-space position of a pointer event, in the canvas's own pixels. */
  const toCanvas = (event: React.PointerEvent<HTMLCanvasElement>) => {
    const canvas = event.currentTarget
    const rect = canvas.getBoundingClientRect()
    return {
      x: ((event.clientX - rect.left) / rect.width) * canvas.width,
      y: ((event.clientY - rect.top) / rect.height) * canvas.height,
      canvas,
    }
  }

  const nearest = (cx: number, cy: number, canvas: HTMLCanvasElement) => {
    let best: { index: number; distance: number } | null = null
    for (const { index } of CORRECTABLE) {
      const point = state.result.capture.landmarks[index]
      if (!point) continue
      const dx = point.x * canvas.width - cx
      const dy = point.y * canvas.height - cy
      const distance = Math.hypot(dx, dy)
      if (distance <= GRAB_RADIUS_PX && (!best || distance < best.distance)) {
        best = { index, distance }
      }
    }
    return best?.index ?? null
  }

  return (
    <canvas
      ref={canvasRef}
      width={260}
      className="w-full touch-none rounded-md border border-border bg-canvas"
      style={{ cursor: dragging === null ? 'default' : 'grabbing' }}
      onPointerDown={(event) => {
        const { x, y, canvas } = toCanvas(event)
        const index = nearest(x, y, canvas)
        if (index === null) return
        setDragging(index)
        canvas.setPointerCapture(event.pointerId)
      }}
      onPointerMove={(event) => {
        if (dragging === null) return
        const { x, y, canvas } = toCanvas(event)
        onMove(
          dragging,
          Math.min(1, Math.max(0, x / canvas.width)),
          Math.min(1, Math.max(0, y / canvas.height)),
        )
      }}
      onPointerUp={(event) => {
        if (dragging !== null) event.currentTarget.releasePointerCapture(event.pointerId)
        setDragging(null)
      }}
      onPointerCancel={() => setDragging(null)}
    />
  )
}

function ViewSlot({
  view,
  label,
  hint,
  state,
  busy,
  onFile,
  onMove,
}: {
  view: 'front' | 'side'
  label: string
  hint: string
  state: ViewState | null
  busy: boolean
  onFile: (view: 'front' | 'side', file: File) => void
  onMove: (view: 'front' | 'side', index: number, x: number, y: number) => void
}) {
  const inputId = `capture-${view}`

  return (
    <div className="flex-1">
      <label
        htmlFor={inputId}
        className={cn(
          'block cursor-pointer rounded-md border border-dashed px-3 py-2 text-center transition-colors',
          state ? 'border-fit-excellent/40' : 'border-border hover:border-accent',
          busy && 'pointer-events-none opacity-60',
        )}
      >
        <span className="block text-sm text-ink">{label}</span>
        <span className="block text-xs text-ink-faint">{state ? 'replace' : hint}</span>
      </label>
      <input
        id={inputId}
        type="file"
        accept="image/*"
        capture="environment"
        className="sr-only"
        onChange={(event) => {
          const file = event.target.files?.[0]
          if (file) onFile(view, file)
          event.target.value = ''
        }}
      />

      {state && (
        <div className="mt-2">
          <CapturePreview
            state={state}
            onMove={(index, x, y) => onMove(view, index, x, y)}
          />
        </div>
      )}
    </div>
  )
}

export function CapturePanel() {
  const heightCm = useProfile((s) => s.heightCm)
  const bodyType = useProfile((s) => s.bodyType)
  const applyCapture = useProfile((s) => s.applyCapture)

  const [front, setFront] = useState<ViewState | null>(null)
  const [side, setSide] = useState<ViewState | null>(null)
  const [busy, setBusy] = useState<'front' | 'side' | 'estimating' | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [status, setStatus] = useState<string | null>(null)
  const [hedge, setHedge] = useState<string[] | null>(null)

  // Decoded bitmaps hold GPU memory; release them when replaced or unmounted.
  useEffect(() => () => front?.bitmap.close(), [front])
  useEffect(() => () => side?.bitmap.close(), [side])

  const handleFile = useCallback(
    async (view: 'front' | 'side', file: File) => {
      setBusy(view)
      setError(null)
      setStatus(null)

      try {
        const bitmap = await createImageBitmap(file)
        const { landmarks, mask } = await analyseImage(bitmap)
        const next = rebuild(view, bitmap, mask, landmarks, new Set())
        if (view === 'front') setFront(next)
        else setSide(next)
      } catch (caught) {
        setError(
          caught instanceof NoPersonDetectedError
            ? caught.message
            : caught instanceof Error
              ? caught.message
              : 'That image could not be processed.',
        )
      } finally {
        setBusy(null)
      }
    },
    [],
  )

  /**
   * Move one landmark, and re-measure from it.
   *
   * The mask is kept in memory precisely so this does not re-run the models:
   * a drag has to feel immediate or the user cannot tell what they are
   * adjusting. Everything downstream is recomputed, including the body
   * midline - which is what decides where the torso run is taken, so dragging
   * a shoulder genuinely changes the measurement rather than only the drawing.
   *
   * A corrected landmark is marked fully visible. The model's visibility score
   * is its confidence that it could *see* the point; once the user has put it
   * where it belongs, that uncertainty is gone, and carrying the model's doubt
   * forward would keep penalising a capture the user has just fixed.
   */
  const moveLandmark = useCallback(
    (view: 'front' | 'side', index: number, x: number, y: number) => {
      const update = (state: ViewState | null): ViewState | null => {
        if (!state) return state
        const landmarks = state.landmarks.map((point, i) =>
          i === index ? { ...point, x, y, visibility: 1 } : point,
        )
        const corrected = new Set(state.corrected)
        corrected.add(index)
        return rebuild(view, state.bitmap, state.mask, landmarks, corrected)
      }

      if (view === 'front') setFront(update)
      else setSide(update)
    },
    [],
  )

  const estimate = useCallback(async () => {
    if (!front) return
    setBusy('estimating')
    setError(null)
    setHedge(null)

    const submission: CaptureSubmission = {
      height_cm: heightCm,
      body_type: bodyType,
      front: front.result.capture as ViewCapture,
      side: side ? (side.result.capture as ViewCapture) : null,
    }

    try {
      const result = await estimateMeasurements(submission)
      applyCapture(result)
      setStatus(
        `Measurements updated from ${side ? 'both photographs' : 'the front photograph'}. ` +
          `Capture quality ${(result.quality.overall * 100).toFixed(0)}%.`,
      )
      setHedge(result.gate.provisional ? result.gate.reasons : null)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'The measurement failed.')
    } finally {
      setBusy(null)
    }
  }, [front, side, heightCm, bodyType, applyCapture])

  const warnings = [
    ...(front?.result.warnings ?? []),
    ...(side?.result.warnings ?? []),
  ]
  const correctedCount = (front?.corrected.size ?? 0) + (side?.corrected.size ?? 0)

  return (
    <Panel
      title="Capture from photographs"
      subtitle="Processed on this device. Your photos are never uploaded."
    >
      <div className="flex gap-3">
        <ViewSlot
          view="front"
          label="Front"
          hint="facing the camera"
          state={front}
          busy={busy !== null}
          onFile={(view, file) => void handleFile(view, file)}
          onMove={moveLandmark}
        />
        <ViewSlot
          view="side"
          label="Side"
          hint="turned 90°"
          state={side}
          busy={busy !== null}
          onFile={(view, file) => void handleFile(view, file)}
          onMove={moveLandmark}
        />
      </div>

      {busy && busy !== 'estimating' && (
        <p className="mt-3 text-sm text-ink-muted">
          Analysing the {busy} photograph&hellip; the models load once, which can take a
          few seconds.
        </p>
      )}

      {(front || side) && (
        <p className="mt-3 text-xs leading-relaxed text-ink-faint">
          Drag any marker onto the right spot if the model put it in the wrong place.
          The shoulder markers matter most: they set the body&rsquo;s midline and every
          level is measured from them.
          {correctedCount > 0 && (
            <>
              {' '}
              <span className="text-fit-excellent">
                {correctedCount} corrected
              </span>{' '}
              &mdash; shown in green.
            </>
          )}
        </p>
      )}

      {error && <p className="mt-3 text-sm text-fit-poor">{error}</p>}

      {warnings.length > 0 && (
        <ul className="mt-3 space-y-1">
          {[...new Set(warnings)].map((warning) => (
            <li key={warning} className="text-xs leading-relaxed text-fit-borderline">
              {warning}
            </li>
          ))}
        </ul>
      )}

      {status && <p className="mt-3 text-sm text-fit-excellent">{status}</p>}

      {hedge && hedge.length > 0 && (
        <div className="mt-2 rounded-md border border-fit-borderline/40 bg-fit-borderline/5 px-3 py-2">
          <p className="text-xs text-ink">
            These are rough figures &mdash; the capture was usable but weak.
          </p>
          <ul className="mt-1 space-y-0.5">
            {hedge.map((reason) => (
              <li key={reason} className="text-xs leading-relaxed text-ink-muted">
                {reason}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="mt-4 flex items-center gap-3">
        <button
          type="button"
          disabled={!front || busy !== null}
          onClick={() => void estimate()}
          className={cn(
            'rounded-md border px-3 py-1.5 text-sm transition-colors',
            front && busy === null
              ? 'border-accent bg-accent/10 text-accent hover:bg-accent/20'
              : 'cursor-not-allowed border-border text-ink-faint',
          )}
        >
          {busy === 'estimating' ? 'Estimating…' : 'Estimate my measurements'}
        </button>
        {!side && front && (
          <span className="text-xs text-ink-faint">
            A side photo measures your depth instead of assuming it.
          </span>
        )}
      </div>

      <p className="mt-4 text-xs leading-relaxed text-ink-faint">
        Stand straight, square to the camera, with your whole body in frame and your arms
        held slightly away from your sides &mdash; the gap between arm and body is what
        lets the chest be measured separately from the arms. Your stated height is the
        only calibration, so it is worth getting right.
      </p>
    </Panel>
  )
}
