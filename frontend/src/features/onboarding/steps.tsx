import { useQuery } from '@tanstack/react-query'
import { lazy, useState } from 'react'

import { Deferred } from '@/components/Deferred'
import { getGarmentTypes, getMeasurementRanges } from '@/lib/api'
import { cn } from '@/lib/cn'
import { SITE_LABELS, type BodyType, type FitIntent, type GarmentType } from '@/lib/types'
import { EDITABLE_SITES, useProfile } from '@/store/profile'

// MediaPipe is several megabytes and the first six questions are text, so
// the capture panel arrives only when the user reaches it.
const CapturePanel = lazy(() =>
  import('@/features/capture/CapturePanel').then((m) => ({ default: m.CapturePanel })),
)

/**
 * The individual questions onboarding asks.
 *
 * Each step is a small component that reads and writes the profile store
 * directly rather than accumulating answers and submitting them at the end.
 * That is deliberate: the store already knows how to keep a measurement's
 * provenance, how to rescale estimates when the height changes and what to
 * discard when the body type does, and routing the answers around it would
 * mean reimplementing all three somewhere with less reason to be careful.
 *
 * The consequence is that going back a step shows what you already said,
 * and changing it has exactly the effect it would have later on.
 */

export function Choice({
  selected,
  onClick,
  title,
  detail,
}: {
  selected: boolean
  onClick: () => void
  title: string
  detail?: string | undefined
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={selected}
      className={cn(
        'w-full rounded-panel border px-4 py-3 text-left transition-all',
        selected
          ? 'border-brand bg-brand/10 ring-1 ring-brand/30'
          : 'border-brand-border hover:border-brand/60 hover:bg-brand-raised',
      )}
    >
      <span className={cn('block text-sm', selected ? 'text-brand' : 'text-ink')}>
        {title}
      </span>
      {detail && (
        <span className="mt-0.5 block text-xs leading-relaxed text-ink-faint">{detail}</span>
      )}
    </button>
  )
}

// ---------------------------------------------------------------------------

export function NameStep() {
  const name = useProfile((s) => s.name)
  const setName = useProfile((s) => s.setName)

  return (
    <div className="space-y-3">
      <input
        type="text"
        value={name}
        autoFocus
        maxLength={40}
        placeholder="Your name"
        aria-label="Your name"
        onChange={(event) => setName(event.target.value)}
        className={cn(
          'w-full rounded-md border border-brand-border bg-brand-canvas px-3 py-2.5',
          'text-sm text-ink placeholder:text-ink-faint',
          'focus:border-brand focus:outline-none',
        )}
      />
      <p className="text-xs leading-relaxed text-ink-faint">
        Only so this page can address you. Your name is never sent to the server and
        never written to disk &mdash; it exists in this browser tab and nowhere else,
        and closing the tab is all it takes to be rid of it.
      </p>
    </div>
  )
}

// ---------------------------------------------------------------------------

const BODY_TYPES: { value: BodyType; title: string; detail: string }[] = [
  {
    value: 'male',
    title: "Men's",
    detail:
      'Chest as the fullest trunk level, a straighter waist, and the ease targets ' +
      "men's shirts and t-shirts are drafted to.",
  },
  {
    value: 'female',
    title: "Women's",
    detail:
      'Bust measured higher, a shaped and higher waist, the hip as the fullest ' +
      "level, and the closer ease targets women's garments are cut to.",
  },
]

export function BodyTypeStep() {
  const bodyType = useProfile((s) => s.bodyType)
  const setBodyType = useProfile((s) => s.setBodyType)

  return (
    <div className="space-y-3">
      <div className="space-y-2">
        {BODY_TYPES.map((option) => (
          <Choice
            key={option.value}
            selected={bodyType === option.value}
            onClick={() => setBodyType(option.value)}
            title={option.title}
            detail={option.detail}
          />
        ))}
      </div>
      <p className="text-xs leading-relaxed text-ink-faint">
        This picks a set of <em>modelling assumptions</em> &mdash; where each body level
        sits, how deep the trunk is at each one, and how much room a garment of each
        kind needs. It is not a claim about you. Every assumption here is overridden by
        a measurement you enter yourself, and the body drawn on screen always matches
        the girths you give it.
      </p>
    </div>
  )
}

// ---------------------------------------------------------------------------

export function HeightStep() {
  const heightCm = useProfile((s) => s.heightCm)
  const setHeight = useProfile((s) => s.setHeight)
  const bodyType = useProfile((s) => s.bodyType)
  const [draft, setDraft] = useState<string | null>(null)
  const [problem, setProblem] = useState<string | null>(null)

  const ranges = useQuery({
    queryKey: ['measurement-ranges', bodyType],
    queryFn: () => getMeasurementRanges(bodyType),
    staleTime: Infinity,
  })
  const bounds = ranges.data?.find((entry) => entry.site === 'height')

  const commit = () => {
    if (draft === null) return
    const parsed = Number.parseFloat(draft)
    if (!Number.isFinite(parsed) || parsed <= 0) {
      setProblem('Enter your height in centimetres.')
      return
    }
    if (bounds && (parsed < bounds.min_cm || parsed > bounds.max_cm)) {
      setProblem(`Height must be between ${bounds.min_cm} and ${bounds.max_cm} cm.`)
      return
    }
    setProblem(null)
    setHeight(Math.round(parsed * 10) / 10)
    setDraft(null)
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2">
        <input
          type="number"
          autoFocus
          min={bounds?.min_cm ?? 100}
          max={bounds?.max_cm ?? 250}
          step={bounds?.step_cm ?? 1}
          value={draft ?? heightCm}
          aria-label="Your height in centimetres"
          aria-invalid={problem !== null}
          onChange={(event) => setDraft(event.target.value)}
          onFocus={() => setDraft(String(heightCm))}
          onBlur={commit}
          onKeyDown={(event) => {
            if (event.key === 'Enter') event.currentTarget.blur()
          }}
          className={cn(
            'tnum w-28 rounded-md border bg-brand-canvas px-3 py-2.5',
            'text-right font-mono text-sm text-ink focus:outline-none',
            problem !== null
              ? 'border-fit-critical focus:border-fit-critical'
              : 'border-brand-border focus:border-brand',
          )}
        />
        <span className="text-sm text-ink-faint">cm</span>
      </div>

      {problem && (
        <p role="alert" className="text-xs text-fit-poor">
          {problem}
        </p>
      )}

      <p className="text-xs leading-relaxed text-ink-faint">
        This is the only calibration there is. A photograph measures you in pixels, and
        your height is what turns those into centimetres &mdash; so an error here scales
        every other measurement by the same proportion. Worth being accurate about.
      </p>
    </div>
  )
}

// ---------------------------------------------------------------------------

export function GarmentTypeStep() {
  const bodyType = useProfile((s) => s.bodyType)
  const garmentType = useProfile((s) => s.garmentType)
  const setGarmentType = useProfile((s) => s.setGarmentType)

  const types = useQuery({
    queryKey: ['garment-types', bodyType],
    queryFn: () => getGarmentTypes(bodyType),
    staleTime: Infinity,
  })

  const CLASS_DETAIL: Record<string, string> = {
    woven_shirt:
      'A woven has no stretch of its own, so every bit of movement room has to be ' +
      'cut into it. Needs more room than you might expect.',
    knit_top:
      'A knit supplies its own give, so it is cut far closer. Applying shirt ' +
      'allowances to a t-shirt is how a recommender ends up a size too large.',
  }

  return (
    <div className="space-y-3">
      {types.isPending && <p className="text-sm text-ink-muted">Loading&hellip;</p>}
      {types.error && (
        <p className="text-sm text-fit-poor">
          The catalogue could not be reached. Is the backend running?
        </p>
      )}

      <div className="space-y-2">
        {(types.data ?? []).map((option) => (
          <Choice
            key={option.garment_type}
            selected={garmentType === option.garment_type}
            onClick={() => setGarmentType(option.garment_type as GarmentType)}
            title={option.label}
            detail={CLASS_DETAIL[option.garment_class]}
          />
        ))}
      </div>

      <p className="text-xs leading-relaxed text-ink-faint">
        How a garment is built decides how much room it needs, so this changes every
        target figure on the next page. You can switch at any time afterwards.
      </p>
    </div>
  )
}

// ---------------------------------------------------------------------------

const FITS: { value: FitIntent; title: string; detail: string }[] = [
  { value: 'slim', title: 'Slim', detail: 'Closer to the body than standard.' },
  { value: 'regular', title: 'Regular', detail: 'The room a garment is normally cut with.' },
  { value: 'relaxed', title: 'Relaxed', detail: 'Noticeably more room through the body.' },
]

export function FitIntentStep() {
  const fitIntent = useProfile((s) => s.fitIntent)
  const setFitIntent = useProfile((s) => s.setFitIntent)

  return (
    <div className="space-y-3">
      <div className="space-y-2">
        {FITS.map((option) => (
          <Choice
            key={option.value}
            selected={fitIntent === option.value}
            onClick={() => setFitIntent(option.value)}
            title={option.title}
            detail={option.detail}
          />
        ))}
      </div>
      <p className="text-xs leading-relaxed text-ink-faint">
        This moves the <em>target</em>, not your body. Choosing relaxed does not make
        you larger; it means a garment needs more room before it counts as fitting you.
      </p>
    </div>
  )
}

// ---------------------------------------------------------------------------

export function PhotosStep() {
  return (
    <div className="space-y-3">
      <Deferred label="Loading the camera tools…" minHeight="12rem">
        <CapturePanel />
      </Deferred>
      <p className="text-xs leading-relaxed text-ink-faint">
        Optional. Skip this and you will start from typical proportions for your height,
        which you can correct by hand on the next screen &mdash; a tape measurement you
        type beats anything a photograph can estimate.
      </p>
    </div>
  )
}

// ---------------------------------------------------------------------------

export function ReviewStep() {
  const profile = useProfile()
  const measurements = profile.measurements

  // Labels follow the body type, so a woman reviewing her profile is shown a
  // bust rather than a chest. Fetched from the same endpoint the measurement
  // panel uses, because the alternative is a second naming table here that
  // would eventually disagree with it.
  const ranges = useQuery({
    queryKey: ['measurement-ranges', profile.bodyType],
    queryFn: () => getMeasurementRanges(profile.bodyType),
    staleTime: Infinity,
  })
  const labelFor = (site: (typeof EDITABLE_SITES)[number]) =>
    ranges.data?.find((entry) => entry.site === site)?.label ?? SITE_LABELS[site]

  const sourceLabel: Record<string, string> = {
    estimated: 'estimated',
    user_confirmed: 'confirmed',
    tape_measured: 'you typed it',
  }

  const summary: { term: string; value: string; capitalise?: boolean }[] = [
    { term: 'Name', value: profile.name || '—' },
    {
      term: 'Body model',
      value: profile.bodyType === 'female' ? "Women's" : "Men's",
    },
    { term: 'Height', value: `${profile.heightCm} cm` },
    {
      term: 'Shopping for',
      value: profile.garmentType ? profile.garmentType.replace(/_/g, ' ') : '—',
      capitalise: true,
    },
    { term: 'Preferred fit', value: profile.fitIntent, capitalise: true },
    {
      term: 'Measurements',
      value: profile.captureResult
        ? 'from your photographs'
        : 'typical for your height',
    },
  ]

  return (
    <div className="space-y-3">
      <dl className="space-y-1.5 rounded-panel border border-brand-border bg-brand-canvas px-3 py-2.5">
        {summary.map((row) => (
          <div
            key={row.term}
            className="flex items-baseline justify-between gap-3 text-xs"
          >
            <dt className="text-ink-faint">{row.term}</dt>
            <dd className={cn('text-right text-ink', row.capitalise && 'capitalize')}>
              {row.value}
            </dd>
          </div>
        ))}
      </dl>

      <div className="rounded-panel border border-brand-border">
        {EDITABLE_SITES.map((site) => {
          const measurement = measurements[site]
          if (!measurement) return null
          return (
            <div
              key={site}
              className="flex items-baseline justify-between gap-3 border-b border-brand-border/60 px-3 py-1.5 text-xs last:border-0"
            >
              <span className="text-ink-muted">{labelFor(site)}</span>
              <span className="tnum font-mono text-ink">
                {measurement.valueCm.toFixed(1)} cm
                <span className="ml-2 text-ink-faint">
                  {sourceLabel[measurement.source]}
                </span>
              </span>
            </div>
          )
        })}
      </div>

      <p className="text-xs leading-relaxed text-ink-faint">
        Nothing here has been sent anywhere yet, and your name and photographs never
        will be. When you continue, the measurements alone go to the fit engine to be
        compared against garments; they are analysed and discarded, never stored.
      </p>
    </div>
  )
}
