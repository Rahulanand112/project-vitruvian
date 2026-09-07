import { useCallback, useEffect, useRef, useState } from 'react'

import { Panel } from '@/components/ui/Panel'
import { extractView, type ExtractionResult } from '@/features/capture/extract'
import { analyseImage, NoPersonDetectedError } from '@/features/capture/mediapipe'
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
 * a bad mask.
 */

interface ViewState {
  bitmap: ImageBitmap
  result: ExtractionResult
}

/** Draw the photo with the measured torso widths and landmarks over it. */
function CapturePreview({ state }: { state: ViewState }) {
  const canvasRef = useRef<HTMLCanvasElement>(null)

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

    // Landmarks the measurement engine depends on.
    context.fillStyle = '#f0b849'
    for (const index of [11, 12, 13, 14, 15, 16, 23, 24]) {
      const point = capture.landmarks[index]
      if (!point) continue
      context.beginPath()
      context.arc(point.x * width, point.y * height, 2.5, 0, Math.PI * 2)
      context.fill()
    }
  }, [state])

  return (
    <canvas
      ref={canvasRef}
      width={260}
      className="w-full rounded-md border border-border bg-canvas"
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
}: {
  view: 'front' | 'side'
  label: string
  hint: string
  state: ViewState | null
  busy: boolean
  onFile: (view: 'front' | 'side', file: File) => void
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
          <CapturePreview state={state} />
        </div>
      )}
    </div>
  )
}

export function CapturePanel() {
  const heightCm = useProfile((s) => s.heightCm)
  const applyCapture = useProfile((s) => s.applyCapture)

  const [front, setFront] = useState<ViewState | null>(null)
  const [side, setSide] = useState<ViewState | null>(null)
  const [busy, setBusy] = useState<'front' | 'side' | 'estimating' | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [status, setStatus] = useState<string | null>(null)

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
        const result = extractView(view, landmarks, mask, bitmap.width, bitmap.height)

        const next: ViewState = { bitmap, result }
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

  const estimate = useCallback(async () => {
    if (!front) return
    setBusy('estimating')
    setError(null)

    const submission: CaptureSubmission = {
      height_cm: heightCm,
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
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'The measurement failed.')
    } finally {
      setBusy(null)
    }
  }, [front, side, heightCm, applyCapture])

  const warnings = [
    ...(front?.result.warnings ?? []),
    ...(side?.result.warnings ?? []),
  ]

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
        />
        <ViewSlot
          view="side"
          label="Side"
          hint="turned 90°"
          state={side}
          busy={busy !== null}
          onFile={(view, file) => void handleFile(view, file)}
        />
      </div>

      {busy && busy !== 'estimating' && (
        <p className="mt-3 text-sm text-ink-muted">
          Analysing the {busy} photograph&hellip; the models load once, which can take a
          few seconds.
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
