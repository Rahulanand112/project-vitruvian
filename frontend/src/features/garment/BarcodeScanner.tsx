import { BrowserMultiFormatReader, type IScannerControls } from '@zxing/browser'
import { useCallback, useEffect, useRef, useState } from 'react'

import { Panel } from '@/components/ui/Panel'
import { ApiError, resolveBarcode } from '@/lib/api'
import { cn } from '@/lib/cn'
import type { BarcodeResolution } from '@/lib/types'

/**
 * Scanning a garment's code.
 *
 * An important thing this panel is careful *not* to imply: a retail barcode
 * does not contain garment measurements. An EAN or UPC is only an identifier.
 * All the scan does is look that identifier up in the catalogue - and when it
 * is not there, the message says so plainly rather than blaming the scan.
 *
 * Typing the number is offered alongside the camera and given equal weight.
 * Barcode reading from a webcam is unreliable at demo distances, and a flow
 * that depends on it would be a flow that fails in front of an audience.
 */

interface Props {
  onResolved: (resolution: BarcodeResolution) => void
}

export function BarcodeScanner({ onResolved }: Props) {
  const videoRef = useRef<HTMLVideoElement>(null)
  const controlsRef = useRef<IScannerControls | null>(null)

  const [scanning, setScanning] = useState(false)
  const [code, setCode] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const stop = useCallback(() => {
    controlsRef.current?.stop()
    controlsRef.current = null
    setScanning(false)
  }, [])

  // Releasing the camera on unmount is not optional: the indicator light
  // staying on after the panel closes is alarming, and correctly so.
  useEffect(() => stop, [stop])

  const lookup = useCallback(
    async (value: string) => {
      const trimmed = value.trim()
      if (!trimmed) return

      setBusy(true)
      setError(null)
      try {
        const resolution = await resolveBarcode(trimmed)
        onResolved(resolution)
        setCode('')
        stop()
      } catch (caught) {
        setError(
          caught instanceof ApiError && caught.status === 404
            ? caught.detail
            : 'The code could not be looked up. Is the backend running?',
        )
      } finally {
        setBusy(false)
      }
    },
    [onResolved, stop],
  )

  const startScanning = useCallback(async () => {
    setError(null)
    setScanning(true)

    try {
      const reader = new BrowserMultiFormatReader()
      const controls = await reader.decodeFromVideoDevice(
        undefined,
        videoRef.current ?? undefined,
        (result) => {
          if (result) void lookup(result.getText())
        },
      )
      controlsRef.current = controls
    } catch {
      setScanning(false)
      setError(
        'The camera could not be opened. You can type the number under the barcode instead.',
      )
    }
  }, [lookup])

  return (
    <Panel title="Scan a garment" subtitle="Point at the barcode, or type the number">
      <div className="flex gap-2">
        <input
          value={code}
          onChange={(event) => setCode(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'Enter') void lookup(code)
          }}
          placeholder="e.g. 8901234500035"
          aria-label="Barcode number"
          className={cn(
            'tnum min-w-0 flex-1 rounded-md border border-border bg-canvas px-3 py-1.5',
            'font-mono text-sm text-ink placeholder:text-ink-faint',
            'focus:border-accent focus:outline-none',
          )}
        />
        <button
          type="button"
          disabled={busy || !code.trim()}
          onClick={() => void lookup(code)}
          className={cn(
            'rounded-md border px-3 py-1.5 text-sm transition-colors',
            code.trim() && !busy
              ? 'border-accent bg-accent/10 text-accent hover:bg-accent/20'
              : 'cursor-not-allowed border-border text-ink-faint',
          )}
        >
          {busy ? 'Looking up…' : 'Look up'}
        </button>
        <button
          type="button"
          onClick={() => (scanning ? stop() : void startScanning())}
          className={cn(
            'rounded-md border px-3 py-1.5 text-sm transition-colors',
            scanning
              ? 'border-fit-critical/40 text-fit-poor'
              : 'border-border text-ink-muted hover:border-border-strong',
          )}
        >
          {scanning ? 'Stop' : 'Camera'}
        </button>
      </div>

      {scanning && (
        <video
          ref={videoRef}
          className="mt-3 w-full rounded-md border border-border bg-canvas"
          style={{ maxHeight: 220 }}
        >
          <track kind="captions" />
        </video>
      )}

      {error && <p className="mt-3 text-sm leading-relaxed text-fit-poor">{error}</p>}

      <p className="mt-3 text-xs leading-relaxed text-ink-faint">
        A retail barcode is only an identifier &mdash; it carries no measurements. The
        scan looks the code up in this catalogue, so an unknown code means the garment
        has not been catalogued yet, not that the scan failed.
      </p>
    </Panel>
  )
}
