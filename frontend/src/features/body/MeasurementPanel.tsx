import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useMemo, useState } from 'react'

import { SourceBadge } from '@/components/ui/Badge'
import { Panel } from '@/components/ui/Panel'
import { getMeasurementRanges, reviewProfile } from '@/lib/api'
import { cn } from '@/lib/cn'
import type {
  BodyProfileInput,
  BodySite,
  FitIntent,
  MeasurementRange,
  MeasurementWarning,
} from '@/lib/types'
import { DEMO_PROFILES } from '@/store/demoProfiles'
import {
  EDITABLE_SITES,
  sitesForRegion,
  useProfile,
  type HeightChange,
} from '@/store/profile'

const FIT_INTENTS: { value: FitIntent; label: string; detail: string }[] = [
  { value: 'slim', label: 'Slim', detail: 'Closer to the body' },
  { value: 'regular', label: 'Regular', detail: 'Conventional room' },
  { value: 'relaxed', label: 'Relaxed', detail: 'Generous through the body' },
]

function round1(value: number): number {
  return Math.round(value * 10) / 10
}

/** A number the field refuses, and why. Null when the value is usable. */
function rejection(value: number, bounds: MeasurementRange | undefined): string | null {
  if (!Number.isFinite(value) || value <= 0) return 'Enter a number in centimetres.'
  if (!bounds) return null
  if (value < bounds.min_cm || value > bounds.max_cm) {
    return `${bounds.label} must be between ${bounds.min_cm} and ${bounds.max_cm} cm.`
  }
  return null
}

function MeasurementRow({
  site,
  bounds,
  warnings,
}: {
  site: BodySite
  bounds: MeasurementRange | undefined
  warnings: MeasurementWarning[]
}) {
  const measurement = useProfile((s) => s.measurements[site])
  const setMeasurement = useProfile((s) => s.setMeasurement)
  const confirmMeasurement = useProfile((s) => s.confirmMeasurement)

  const [draft, setDraft] = useState<string | null>(null)
  const [refused, setRefused] = useState<string | null>(null)

  if (!measurement) return null

  const editing = draft !== null
  const displayed = editing ? draft : measurement.valueCm.toFixed(1)
  const label = bounds?.label ?? site.replace(/_/g, ' ')

  // The store is never given a value the API would refuse, and nothing the
  // user typed is silently altered to fit: the field says what is wrong and
  // keeps their number on screen so they can correct it.
  const commit = () => {
    if (draft === null) return
    const parsed = Number.parseFloat(draft)
    const problem = rejection(parsed, bounds)
    if (problem !== null) {
      setRefused(problem)
      return
    }
    setRefused(null)
    setMeasurement(site, round1(parsed))
    setDraft(null)
  }

  return (
    <div className="border-b border-border/60 py-2.5 last:border-0">
      <div className="flex items-center gap-3">
        <div className="min-w-0 flex-1">
          <p className="text-sm text-ink">{label}</p>
          <p className="truncate text-xs text-ink-faint" title={measurement.method}>
            {measurement.method}
          </p>
        </div>

        <SourceBadge source={measurement.source} />

        <div className="flex items-center gap-1">
          <input
            type="number"
            step={bounds?.step_cm ?? 0.5}
            min={bounds?.min_cm ?? 1}
            max={bounds?.max_cm ?? 400}
            value={displayed}
            onChange={(event) => setDraft(event.target.value)}
            onFocus={() => setDraft(measurement.valueCm.toFixed(1))}
            onBlur={commit}
            onKeyDown={(event) => {
              if (event.key === 'Enter') event.currentTarget.blur()
              if (event.key === 'Escape') {
                setDraft(null)
                setRefused(null)
                event.currentTarget.blur()
              }
            }}
            aria-label={`${label} in centimetres`}
            aria-invalid={refused !== null}
            aria-describedby={refused !== null ? `${site}-problem` : undefined}
            className={cn(
              'tnum w-20 rounded-md border bg-canvas px-2 py-1',
              'text-right font-mono text-sm text-ink focus:outline-none',
              refused !== null
                ? 'border-fit-critical focus:border-fit-critical'
                : 'border-border focus:border-accent',
            )}
          />
          <span className="w-5 text-xs text-ink-faint">cm</span>
        </div>

        {measurement.source === 'estimated' ? (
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
        ) : (
          <span className="w-[30px]" aria-hidden />
        )}
      </div>

      {refused !== null && (
        <p id={`${site}-problem`} role="alert" className="mt-1 text-xs text-fit-poor">
          {refused}
        </p>
      )}

      {refused === null &&
        warnings.map((warning) => (
          <p
            key={warning.message}
            className="mt-1 text-xs leading-relaxed text-ink-muted"
            title={warning.detail}
          >
            <span aria-hidden className="mr-1 text-accent">
              &#9651;
            </span>
            {warning.message}
          </p>
        ))}
    </div>
  )
}

/**
 * What the last height change did.
 *
 * Height is the calibration input, so changing it moves every value that was
 * derived from it - and leaves alone every value the user supplied. Saying
 * which is which is the whole purpose of this note: without it, a column of
 * numbers quietly changes and the one number the user typed appears not to
 * have, with no explanation for either.
 */
function HeightChangeNote({
  change,
  labelFor,
  onDismiss,
}: {
  change: HeightChange
  labelFor: (site: BodySite) => string
  onDismiss: () => void
}) {
  const names = (sites: BodySite[]) =>
    sites.map((site) => labelFor(site).toLowerCase()).join(', ')

  const parts: string[] = []
  if (change.scaled.length > 0) {
    parts.push(`Scaled ${names(change.scaled)} by the change in height`)
  }
  if (change.recomputed.length > 0) {
    parts.push(
      `${change.scaled.length > 0 ? 'rebuilt' : 'Rebuilt'} ` +
        `${names(change.recomputed)} from typical proportions`,
    )
  }

  return (
    <div className="mb-4 rounded-panel border border-accent/30 bg-accent/5 px-3 py-2.5">
      <div className="flex items-start justify-between gap-3">
        <p className="text-xs leading-relaxed text-ink-muted">
          <span className="text-ink">
            Height {change.fromCm} &rarr; {change.toCm} cm.
          </span>{' '}
          {parts.length > 0 ? `${parts.join(', and ')}.` : 'Nothing was derived from it.'}
          {change.kept.length > 0 && (
            <>
              {' '}
              Left {names(change.kept)} exactly as you gave{' '}
              {change.kept.length === 1 ? 'it' : 'them'} &mdash; a value you measured is
              not something a proportion can improve on.
            </>
          )}
        </p>
        <button
          type="button"
          onClick={onDismiss}
          aria-label="Dismiss the height change note"
          className="shrink-0 rounded px-1 text-xs text-ink-faint hover:text-ink"
        >
          &times;
        </button>
      </div>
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

export function MeasurementPanel({ profile }: { profile: BodyProfileInput }) {
  const heightCm = useProfile((s) => s.heightCm)
  const setHeight = useProfile((s) => s.setHeight)
  const fitIntent = useProfile((s) => s.fitIntent)
  const setFitIntent = useProfile((s) => s.setFitIntent)
  const captureResult = useProfile((s) => s.captureResult)
  const bodyType = useProfile((s) => s.bodyType)
  const region = useProfile((s) => s.garmentRegion)
  const heightChange = useProfile((s) => s.heightChange)
  const clearHeightChange = useProfile((s) => s.clearHeightChange)

  const [heightDraft, setHeightDraft] = useState<string | null>(null)
  const [heightRefused, setHeightRefused] = useState<string | null>(null)

  // Bounds and labels follow the body type, so a female profile is asked for
  // a bust rather than a chest, and held to its own typical range.
  const ranges = useQuery({
    queryKey: ['measurement-ranges', bodyType],
    queryFn: () => getMeasurementRanges(bodyType),
    staleTime: Infinity,
  })

  const review = useQuery({
    queryKey: ['profile-review', profile],
    queryFn: () => reviewProfile(profile),
    // A review of a profile the API refused tells us nothing new: the field
    // that refused it is already saying so.
    retry: false,
    // The key changes on every committed edit. Without this the warnings blink
    // out and back on each one, which reads as the system changing its mind.
    placeholderData: keepPreviousData,
  })

  const boundsFor = useMemo(() => {
    const map = new Map<BodySite, MeasurementRange>()
    for (const entry of ranges.data ?? []) map.set(entry.site, entry)
    return map
  }, [ranges.data])

  const labelFor = (site: BodySite) =>
    boundsFor.get(site)?.label ?? site.replace(/_/g, ' ')

  const warningsFor = useMemo(() => {
    const map = new Map<BodySite, MeasurementWarning[]>()
    for (const warning of review.data?.warnings ?? []) {
      for (const site of warning.sites) {
        map.set(site, [...(map.get(site) ?? []), warning])
      }
    }
    return map
  }, [review.data])

  const heightBounds = boundsFor.get('height')

  // The half of the body the chosen garment is scored against leads, and the
  // other follows rather than disappearing - a body has both halves whatever
  // is in the basket, and somebody may want to correct a measurement before
  // they have decided what to buy.
  const leading = sitesForRegion(region)
  const trailing = EDITABLE_SITES.filter((site) => !leading.includes(site))
  const GROUPS = [
    {
      title: region === 'lower' ? 'Lower body' : 'Upper body',
      sites: leading,
      leads: true,
    },
    {
      title: region === 'lower' ? 'Upper body' : 'Lower body',
      sites: trailing,
      leads: false,
    },
  ].filter((group) => group.sites.length > 0)

  const commitHeight = () => {
    if (heightDraft === null) return
    const parsed = Number.parseFloat(heightDraft)
    const problem = rejection(parsed, heightBounds)
    if (problem !== null) {
      setHeightRefused(problem)
      return
    }
    setHeightRefused(null)
    setHeight(round1(parsed))
    setHeightDraft(null)
  }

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

      {heightChange && (
        <HeightChangeNote
          change={heightChange}
          labelFor={labelFor}
          onDismiss={clearHeightChange}
        />
      )}

      <div className="mb-4 flex items-end gap-4">
        <label className="flex-1">
          <span className="mb-1 block text-xs uppercase tracking-wider text-ink-faint">
            Height
          </span>
          <div className="flex items-center gap-1">
            <input
              type="number"
              min={heightBounds?.min_cm ?? 100}
              max={heightBounds?.max_cm ?? 250}
              step={heightBounds?.step_cm ?? 1}
              value={heightDraft ?? heightCm}
              onChange={(event) => setHeightDraft(event.target.value)}
              onFocus={() => setHeightDraft(String(heightCm))}
              onBlur={commitHeight}
              onKeyDown={(event) => {
                if (event.key === 'Enter') event.currentTarget.blur()
                if (event.key === 'Escape') {
                  setHeightDraft(null)
                  setHeightRefused(null)
                  event.currentTarget.blur()
                }
              }}
              aria-label="Height in centimetres"
              aria-invalid={heightRefused !== null}
              className={cn(
                'tnum w-24 rounded-md border bg-canvas px-2 py-1.5',
                'text-right font-mono text-sm text-ink focus:outline-none',
                heightRefused !== null
                  ? 'border-fit-critical focus:border-fit-critical'
                  : 'border-border focus:border-accent',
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

      {heightRefused !== null && (
        <p role="alert" className="-mt-2 mb-3 text-xs text-fit-poor">
          {heightRefused}
        </p>
      )}

      {GROUPS.map((group) => (
        <div key={group.title} className="mb-4 last:mb-0">
          <p className="mb-1 text-xs uppercase tracking-wider text-ink-faint">
            {group.title}
            {group.leads && (
              <span className="ml-2 normal-case tracking-normal text-accent">
                what your garment is measured against
              </span>
            )}
          </p>
          {group.sites.map((site) => (
            <MeasurementRow
              key={site}
              site={site}
              bounds={boundsFor.get(site)}
              warnings={warningsFor.get(site) ?? []}
            />
          ))}
        </div>
      ))}

      <p className="mt-4 text-xs leading-relaxed text-ink-faint">
        Height is the calibration input &mdash; every estimated measurement is scaled from
        it, so it is worth getting right. Change it and the estimates follow; values you
        typed stay exactly as you entered them. The bounds each field accepts come from
        the server, so this form and the engine agree on what is a measurement and what
        is a typing mistake.
      </p>
    </Panel>
  )
}
