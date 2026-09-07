import { useCallback, useState } from 'react'

import { Panel } from '@/components/ui/Panel'
import { calibrate } from '@/lib/api'
import { cn } from '@/lib/cn'
import type { CalibrationResponse } from '@/lib/types'
import { useProfile } from '@/store/profile'

/**
 * Personal calibration.
 *
 * The girth estimate is the perimeter of an ellipse fitted to the silhouette.
 * A torso is not an ellipse — the back is flatter than the front — and by how
 * much varies from person to person.
 *
 * So rather than simply overwriting the chest measurement with what the tape
 * said, this solves the factor reconciling the two and applies it to the
 * other cross-sections as well. One tape measurement improves several
 * estimates instead of replacing one, which is a much better return on the
 * minute it takes the user.
 */
export function CalibrationPanel() {
  const sections = useProfile((s) => s.measuredSections)
  const applyCalibration = useProfile((s) => s.applyCalibration)

  const [value, setValue] = useState('')
  const [result, setResult] = useState<CalibrationResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const run = useCallback(async () => {
    const measured = Number.parseFloat(value)
    if (!Number.isFinite(measured) || measured <= 0) return

    setBusy(true)
    setError(null)
    try {
      const response = await calibrate(sections, 'chest_girth', measured)
      applyCalibration(response.corrected_sections, response.corrections)
      setResult(response)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Calibration failed.')
    } finally {
      setBusy(false)
    }
  }, [value, sections, applyCalibration])

  // Only meaningful once a capture has produced real width/depth pairs.
  if (sections.length === 0) return null

  return (
    <Panel
      title="Calibrate with a tape measure"
      subtitle="One real measurement improves all of them"
    >
      <div className="flex gap-2">
        <label className="flex-1">
          <span className="mb-1 block text-xs uppercase tracking-wider text-ink-faint">
            Your actual chest, measured
          </span>
          <div className="flex items-center gap-1">
            <input
              type="number"
              step="0.5"
              min="40"
              max="200"
              value={value}
              onChange={(event) => setValue(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === 'Enter') void run()
              }}
              placeholder="e.g. 102"
              aria-label="Measured chest girth in centimetres"
              className={cn(
                'tnum w-28 rounded-md border border-border bg-canvas px-2 py-1.5',
                'text-right font-mono text-sm text-ink placeholder:text-ink-faint',
                'focus:border-accent focus:outline-none',
              )}
            />
            <span className="text-xs text-ink-faint">cm</span>
          </div>
        </label>

        <button
          type="button"
          disabled={busy || !value.trim()}
          onClick={() => void run()}
          className={cn(
            'self-end rounded-md border px-3 py-1.5 text-sm transition-colors',
            value.trim() && !busy
              ? 'border-accent bg-accent/10 text-accent hover:bg-accent/20'
              : 'cursor-not-allowed border-border text-ink-faint',
          )}
        >
          {busy ? 'Calibrating…' : 'Calibrate'}
        </button>
      </div>

      {error && <p className="mt-3 text-sm text-fit-poor">{error}</p>}

      {result && (
        <div className="mt-4 space-y-3">
          <div className="rounded-md border border-border bg-canvas px-3 py-2.5">
            <div className="flex items-baseline justify-between">
              <span className="text-xs uppercase tracking-wider text-ink-faint">
                Shape coefficient
              </span>
              <span className="tnum font-mono text-sm text-ink">
                {result.shape_coefficient.toFixed(3)}
              </span>
            </div>
            <p className="mt-2 text-xs leading-relaxed text-ink-muted">
              {result.explanation}
            </p>
          </div>

          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border text-left">
                <th className="pb-1.5 text-xs font-normal uppercase tracking-wider text-ink-faint">
                  Measurement
                </th>
                <th className="pb-1.5 text-right text-xs font-normal uppercase tracking-wider text-ink-faint">
                  Before
                </th>
                <th className="pb-1.5 text-right text-xs font-normal uppercase tracking-wider text-ink-faint">
                  After
                </th>
              </tr>
            </thead>
            <tbody>
              {result.corrections.map((correction) => (
                <tr key={correction.site} className="border-b border-border/50 last:border-0">
                  <td className="py-1.5 text-ink">{correction.label}</td>
                  <td className="tnum py-1.5 text-right font-mono text-xs text-ink-faint">
                    {correction.before_cm.toFixed(1)}
                  </td>
                  <td className="tnum py-1.5 text-right font-mono text-xs text-ink">
                    {correction.after_cm.toFixed(1)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <p className="mt-4 text-xs leading-relaxed text-ink-faint">
        Girths are estimated as the perimeter of an ellipse fitted to your silhouette.
        A body is not an ellipse, and by how much differs from person to person &mdash;
        so one real measurement reveals your correction and applies it to the rest,
        rather than fixing a single number and leaving the others wrong in the same way.
      </p>
    </Panel>
  )
}
