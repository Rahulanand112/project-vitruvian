import { useState } from 'react'

import { SourceBadge } from '@/components/ui/Badge'
import { Panel } from '@/components/ui/Panel'
import { cn } from '@/lib/cn'
import { SITE_LABELS, type BodySite, type FitIntent } from '@/lib/types'
import { DEMO_PROFILES } from '@/store/demoProfiles'
import { EDITABLE_SITES, useProfile } from '@/store/profile'

const FIT_INTENTS: { value: FitIntent; label: string; detail: string }[] = [
  { value: 'slim', label: 'Slim', detail: 'Closer to the body' },
  { value: 'regular', label: 'Regular', detail: 'Conventional room' },
  { value: 'relaxed', label: 'Relaxed', detail: 'Generous through the body' },
]

function MeasurementRow({ site }: { site: BodySite }) {
  const measurement = useProfile((s) => s.measurements[site])
  const setMeasurement = useProfile((s) => s.setMeasurement)
  const confirmMeasurement = useProfile((s) => s.confirmMeasurement)

  const [draft, setDraft] = useState<string | null>(null)

  if (!measurement) return null

  const editing = draft !== null
  const displayed = editing ? draft : measurement.valueCm.toFixed(1)

  const commit = () => {
    if (draft === null) return
    const parsed = Number.parseFloat(draft)
    if (Number.isFinite(parsed) && parsed > 0 && parsed <= 400) {
      setMeasurement(site, parsed)
    }
    setDraft(null)
  }

  return (
    <div className="flex items-center gap-3 border-b border-border/60 py-2.5 last:border-0">
      <div className="min-w-0 flex-1">
        <p className="text-sm text-ink">{SITE_LABELS[site]}</p>
        <p className="truncate text-xs text-ink-faint" title={measurement.method}>
          {measurement.method}
        </p>
      </div>

      <SourceBadge source={measurement.source} />

      <div className="flex items-center gap-1">
        <input
          type="number"
          step="0.5"
          min="1"
          max="400"
          value={displayed}
          onChange={(event) => setDraft(event.target.value)}
          onFocus={() => setDraft(measurement.valueCm.toFixed(1))}
          onBlur={commit}
          onKeyDown={(event) => {
            if (event.key === 'Enter') event.currentTarget.blur()
            if (event.key === 'Escape') {
              setDraft(null)
              event.currentTarget.blur()
            }
          }}
          aria-label={`${SITE_LABELS[site]} in centimetres`}
          className={cn(
            'tnum w-20 rounded-md border border-border bg-canvas px-2 py-1',
            'text-right font-mono text-sm text-ink',
            'focus:border-accent focus:outline-none',
          )}
        />
        <span className="w-5 text-xs text-ink-faint">cm</span>
      </div>

      {measurement.source === 'estimated' && (
        <button
          type="button"
          onClick={() => confirmMeasurement(site)}
          title="Accept this estimate as correct"
          className={cn(
            'rounded-md border border-border px-2 py-1 text-xs text-ink-muted',
            'transition-colors hover:border-accent hover:text-accent',
          )}
        >
          OK
        </button>
      )}
    </div>
  )
}

function DemoProfiles() {
  const applyDemoProfile = useProfile((s) => s.applyDemoProfile)
  const activeId = useProfile((s) => s.demoProfileId)

  return (
    <div className="mb-4 border-b border-border pb-4">
      <p className="mb-1.5 text-xs uppercase tracking-wider text-ink-faint">
        Demonstration bodies
      </p>
      <div className="flex flex-wrap gap-1.5">
        {DEMO_PROFILES.map((demo) => (
          <button
            key={demo.id}
            type="button"
            title={`${demo.summary}. ${demo.demonstrates}`}
            onClick={() => applyDemoProfile(demo)}
            className={cn(
              'rounded-md border px-2.5 py-1 text-xs transition-colors',
              activeId === demo.id
                ? 'border-accent bg-accent/10 text-accent'
                : 'border-border text-ink-muted hover:border-border-strong',
            )}
          >
            {demo.name}
          </button>
        ))}
      </div>
      <p className="mt-2 text-xs leading-relaxed text-ink-faint">
        Constructed bodies, not real people. Each varies from the reference in one
        respect, so you can see the recommendation respond to proportion rather than
        to size alone.
      </p>
    </div>
  )
}

export function MeasurementPanel() {
  const heightCm = useProfile((s) => s.heightCm)
  const setHeight = useProfile((s) => s.setHeight)
  const fitIntent = useProfile((s) => s.fitIntent)
  const setFitIntent = useProfile((s) => s.setFitIntent)
  const captureResult = useProfile((s) => s.captureResult)

  return (
    <Panel
      title="Your measurements"
      subtitle={
        captureResult
          ? 'Estimated from your photographs. Correct anything that looks wrong.'
          : 'Starting proportions for your height. Enter your own to improve the result.'
      }
    >
      <DemoProfiles />

      <div className="mb-4 flex items-end gap-4">
        <label className="flex-1">
          <span className="mb-1 block text-xs uppercase tracking-wider text-ink-faint">
            Height
          </span>
          <div className="flex items-center gap-1">
            <input
              type="number"
              min="100"
              max="250"
              step="1"
              value={heightCm}
              onChange={(event) => {
                const parsed = Number.parseFloat(event.target.value)
                if (Number.isFinite(parsed)) setHeight(parsed)
              }}
              className={cn(
                'tnum w-24 rounded-md border border-border bg-canvas px-2 py-1.5',
                'text-right font-mono text-sm text-ink focus:border-accent focus:outline-none',
              )}
            />
            <span className="text-xs text-ink-faint">cm</span>
          </div>
        </label>

        <div className="flex-1">
          <span className="mb-1 block text-xs uppercase tracking-wider text-ink-faint">
            Preferred fit
          </span>
          <div className="flex gap-1">
            {FIT_INTENTS.map((intent) => (
              <button
                key={intent.value}
                type="button"
                title={intent.detail}
                onClick={() => setFitIntent(intent.value)}
                className={cn(
                  'flex-1 rounded-md border px-2 py-1.5 text-xs transition-colors',
                  fitIntent === intent.value
                    ? 'border-accent bg-accent/10 text-accent'
                    : 'border-border text-ink-muted hover:border-border-strong',
                )}
              >
                {intent.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div>
        {EDITABLE_SITES.map((site) => (
          <MeasurementRow key={site} site={site} />
        ))}
      </div>

      <p className="mt-4 text-xs leading-relaxed text-ink-faint">
        Height is the calibration input &mdash; every estimated measurement is scaled from
        it, so it is worth getting right. Values you type are treated as measured and
        override the estimates.
      </p>
    </Panel>
  )
}
