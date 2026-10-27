import { keepPreviousData, useQuery } from '@tanstack/react-query'

import { Panel } from '@/components/ui/Panel'
import { getGarmentTypes, getIdealGarment } from '@/lib/api'
import { cn } from '@/lib/cn'
import type { BodyProfileInput, GarmentTarget } from '@/lib/types'
import { useProfile } from '@/store/profile'

/**
 * What a garment that fits you would measure.
 *
 * This is the fit engine run backwards. Everywhere else the user brings a
 * garment and asks how it fits; here they bring nothing and are told what to
 * look for on a size chart.
 *
 * Every figure comes from the backend, from the same `band_for()` the
 * recommendation is scored against. Nothing on this page computes an ease or
 * a target: a copy of the ease rules in TypeScript would be free to drift,
 * and it would drift in the most damaging possible place - a user reading a
 * verdict on one panel and, beside it, the numbers that contradict it.
 */

const FIT_LABEL: Record<string, string> = {
  slim: 'slim',
  regular: 'regular',
  relaxed: 'relaxed',
}

function signed(value: number): string {
  return `${value >= 0 ? '+' : '−'}${Math.abs(value)}`
}

/**
 * One dimension, and the arithmetic that produced it.
 *
 * The derivation is spelled out on the second line rather than hidden in a
 * tooltip. It is three numbers and one operation, and a reader who can see
 * them can check the target against their own tape - which is the difference
 * between a figure they can act on and one they have to take on trust.
 */
function TargetRow({ target }: { target: GarmentTarget }) {
  return (
    <div
      className="border-b border-border/60 py-2 last:border-0"
      title={target.rationale}
    >
      <div className="flex items-baseline justify-between gap-3">
        <span className="flex items-baseline gap-1 text-xs text-ink">
          {target.label}
          {target.is_critical && (
            <span
              className="text-accent"
              title="A critical dimension: no other measurement can compensate for it."
              aria-label="critical dimension"
            >
              *
            </span>
          )}
        </span>
        <span className="tnum shrink-0 font-mono text-sm text-ink">
          {target.flat_min_cm.toFixed(1)}&ndash;{target.flat_max_cm.toFixed(1)} cm
        </span>
      </div>

      <p className="tnum mt-0.5 text-[11px] leading-relaxed text-ink-faint">
        {target.body_label.toLowerCase()} {target.body_value_cm.toFixed(1)} cm{' '}
        {signed(target.ease_min_cm)} to {signed(target.ease_max_cm)} cm of room
        {target.is_half_measure && ', halved for a flat measurement'}
      </p>
    </div>
  )
}

export function IdealGarmentPanel({ profile }: { profile: BodyProfileInput }) {
  const bodyType = useProfile((s) => s.bodyType)
  const chosen = useProfile((s) => s.garmentType)
  const setGarmentType = useProfile((s) => s.setGarmentType)

  const types = useQuery({
    queryKey: ['garment-types', bodyType],
    queryFn: () => getGarmentTypes(bodyType),
    staleTime: Infinity,
  })

  // The choice lives in the store, so switching it here is the same switch
  // onboarding made and the top bar reports. A type chosen for the other body
  // type would be refused by the API, so the selection only holds while it is
  // still on offer.
  const offered = types.data ?? []
  const active =
    offered.find((option) => option.garment_type === chosen)?.garment_type ??
    offered[0]?.garment_type ??
    null

  const ideal = useQuery({
    queryKey: ['ideal-garment', profile, active],
    queryFn: () => getIdealGarment(profile, active!),
    enabled: active !== null,
    // Keyed on the profile, so every committed measurement refetches. Holding
    // the previous table keeps the figures from emptying out mid-edit.
    placeholderData: keepPreviousData,
  })

  const targets = ideal.data?.targets
  const fit = FIT_LABEL[profile.fit_intent] ?? profile.fit_intent

  return (
    <Panel
      title={`Ideal garment measurements for your ${fit} fit`}
      subtitle="What to look for on a size chart, before you pick anything"
      actions={
        offered.length > 1 ? (
          <div className="flex flex-wrap gap-1">
            {offered.map((option) => (
              <button
                key={option.garment_type}
                type="button"
                onClick={() => setGarmentType(option.garment_type)}
                aria-pressed={active === option.garment_type}
                className={cn(
                  'rounded-md border px-2 py-1 text-xs transition-colors',
                  active === option.garment_type
                    ? 'border-accent bg-accent/10 text-accent'
                    : 'border-border text-ink-muted hover:border-border-strong',
                )}
              >
                {option.label}
              </button>
            ))}
          </div>
        ) : undefined
      }
    >
      {ideal.isPending && active !== null && (
        <p className="text-sm text-ink-muted">Working out the targets&hellip;</p>
      )}

      {ideal.error && (
        <p className="text-sm text-fit-poor">
          The targets could not be computed. Is the backend running?
        </p>
      )}

      {targets && (
        <>
          <div className="mb-1 flex items-baseline justify-between gap-3 text-[10px] uppercase tracking-wider text-ink-faint">
            <span>Dimension</span>
            <span>Measured flat on the garment</span>
          </div>

          <div>
            {targets.targets.map((target) => (
              <TargetRow key={target.dimension} target={target} />
            ))}
          </div>

          {targets.missing.length > 0 && (
            <div className="mt-3 rounded-md border border-border bg-canvas px-3 py-2">
              <p className="text-xs text-ink-muted">
                No target for{' '}
                {targets.missing.map((m) => m.label.toLowerCase()).join(', ')}: this
                garment is scored on{' '}
                {targets.missing.length === 1 ? 'it' : 'them'}, but your profile has no{' '}
                {targets.missing.map((m) => m.body_label.toLowerCase()).join(', ')} to add
                the room to.
              </p>
            </div>
          )}

          <p className="mt-3 text-xs leading-relaxed text-ink-faint">{targets.note}</p>
        </>
      )}
    </Panel>
  )
}
