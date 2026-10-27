import { FitBadge, ProvenanceBadge } from '@/components/ui/Badge'
import { Panel } from '@/components/ui/Panel'
import { cn } from '@/lib/cn'
import {
  CONTACT_STATES,
  contactStateColour,
} from '@/features/body3d/surfaceGeometry'
import type {
  DeformationReport,
  FitDimensionResult,
  SizeFitResult,
  SizeRecommendation,
} from '@/lib/types'

/**
 * The fit result and its explanation.
 *
 * Everything shown here is read straight off the trace the engine returned.
 * There is no separate prose generator that could describe a computation
 * differently from how it actually ran - the sentences are assembled from the
 * same numbers in the table beside them.
 */

function EaseBar({ dimension }: { dimension: FitDimensionResult }) {
  const { ideal_min_cm: min, ideal_max_cm: max, effective_ease_cm: ease } = dimension

  // Show a window wider than the ideal band so deviation is visible, and
  // always wide enough to contain the actual value.
  const padding = Math.max((max - min) * 0.9, 4)
  const lo = Math.min(min - padding, ease - 1)
  const hi = Math.max(max + padding, ease + 1)
  const span = hi - lo || 1

  const pct = (value: number) => ((value - lo) / span) * 100

  return (
    <div className="relative h-1.5 w-full rounded-full bg-surface-raised">
      <div
        className="absolute h-full rounded-full bg-fit-excellent/25"
        style={{ left: `${pct(min)}%`, width: `${pct(max) - pct(min)}%` }}
        title={`Target ${min.toFixed(0)} to ${max.toFixed(0)} cm`}
      />
      <div
        className={cn(
          'absolute top-1/2 size-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full ring-2 ring-canvas',
          dimension.classification === 'good' ? 'bg-fit-excellent' : 'bg-fit-borderline',
          (dimension.classification === 'too_tight' || dimension.classification === 'too_loose') &&
            'bg-fit-critical',
        )}
        style={{ left: `${pct(ease)}%` }}
        title={`${ease >= 0 ? '+' : ''}${ease.toFixed(1)} cm`}
      />
    </div>
  )
}

function DimensionRow({ dimension }: { dimension: FitDimensionResult }) {
  return (
    <details className="group border-b border-border/60 last:border-0">
      <summary className="flex cursor-pointer list-none items-center gap-3 py-2.5">
        <div className="w-28 shrink-0">
          <p className="text-sm text-ink">{dimension.label}</p>
          {dimension.is_critical && (
            <p className="text-[10px] uppercase tracking-wider text-ink-faint">critical</p>
          )}
        </div>

        <div className="min-w-0 flex-1">
          <EaseBar dimension={dimension} />
        </div>

        <span className="tnum w-16 shrink-0 text-right font-mono text-sm text-ink">
          {dimension.effective_ease_cm >= 0 ? '+' : ''}
          {dimension.effective_ease_cm.toFixed(1)} cm
        </span>

        <FitBadge classification={dimension.classification} />
      </summary>

      <div className="space-y-2 pb-3 pl-1 text-xs text-ink-muted">
        <div className="grid grid-cols-2 gap-x-6 gap-y-1 font-mono">
          <span>your {dimension.label.toLowerCase()}</span>
          <span className="tnum text-right text-ink">
            {dimension.body_value_cm.toFixed(1)} cm
          </span>

          <span>garment (flat {dimension.garment_value_cm.toFixed(1)} cm)</span>
          <span className="tnum text-right text-ink">
            {dimension.garment_equivalent_cm.toFixed(1)} cm
          </span>

          <span>difference</span>
          <span className="tnum text-right text-ink">
            {dimension.raw_ease_cm >= 0 ? '+' : ''}
            {dimension.raw_ease_cm.toFixed(1)} cm
          </span>

          {dimension.stretch_allowance_cm > 0 && (
            <>
              <span>fabric stretch used</span>
              <span className="tnum text-right text-ink">
                +{dimension.stretch_allowance_cm.toFixed(1)} cm
              </span>
            </>
          )}

          <span>target range</span>
          <span className="tnum text-right text-ink">
            {dimension.ideal_min_cm.toFixed(0)} to {dimension.ideal_max_cm.toFixed(0)} cm
          </span>

          <span>score</span>
          <span className="tnum text-right text-ink">{dimension.score.toFixed(0)} / 100</span>
        </div>

        <p className="leading-relaxed">{dimension.rationale}</p>
        {dimension.stretch_capability_cm > 0 && (
          <p className="leading-relaxed text-ink-faint">{dimension.material_note}</p>
        )}
      </div>
    </details>
  )
}

/**
 * Where the garment sits closest to the body.
 *
 * This is the one thing the ease table cannot say. An ease of +16 cm at the
 * chest is a single number for a whole circumference; the clearance field
 * measures the gap at every angle, so it can name the direction in which the
 * garment runs nearest. It carries no extra information about *how much* room
 * there is - it is computed from the same girths - which is why it is
 * reported beside the score rather than folded into it.
 */
/**
 * What the fabric had to do to get on.
 *
 * Shown only when the shell actually moved. A garment measured smaller than
 * the body cannot pass through it, so where it would, it is pushed out — as
 * far as the fabric's own stretch allows and no further. Rigid cloth
 * therefore stays visibly inside the body where it is badly undersized, which
 * is the honest picture of a garment that does not fit.
 */
/** "a", "a and b", "a, b and c" — so the generated sentences read as prose. */
function joinLevels(labels: string[]): string {
  const names = labels.map((l) => l.toLowerCase())
  if (names.length <= 1) return names[0] ?? ''
  return `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}`
}

function DeformationSection({ report }: { report: DeformationReport | null }) {
  if (!report) return null

  // Interpolated rings keep the surface smooth; naming one would present a
  // rendering artefact as a place the shirt does not fit.
  const named = report.rings.filter((r) => r.origin !== 'interpolated')
  const moved = named.filter((r) => r.stretch_used_cm > 0.01)
  if (moved.length === 0) return null

  const stuck = named.filter((r) => r.intersecting_after)
  const used = report.rings.reduce((sum, r) => sum + r.stretch_used_cm, 0)

  return (
    <div className="mt-3 rounded-md border border-border bg-canvas px-3 py-2.5">
      <div className="flex items-baseline justify-between">
        <span className="text-xs uppercase tracking-wider text-ink-faint">
          How the fabric sits
        </span>
        <span className="tnum font-mono text-xs text-ink-muted">
          {used.toFixed(1)} cm taken up
        </span>
      </div>

      <p className="mt-1.5 text-[11px] leading-relaxed text-ink-faint">
        This size is narrower than the body at the{' '}
        <span className="text-ink-muted">{joinLevels(moved.map((r) => r.label))}</span>, so
        the shell is drawn stretched onto the body rather than passing through it.{' '}
        {report.fabric_name} is treated as giving{' '}
        {(report.effective_stretch * 100).toFixed(0)}% of its girth comfortably — the
        same figure the score above uses.
      </p>

      {stuck.length > 0 && (
        <p className="mt-1.5 text-[11px] leading-relaxed text-fit-poor">
          Even fully stretched it does not clear the body at the{' '}
          {joinLevels(stuck.map((r) => r.label))}.
        </p>
      )}

      {report.recovery < 0.85 && (
        <p className="mt-1.5 text-[11px] leading-relaxed text-ink-faint">
          This fabric recovers about {(report.recovery * 100).toFixed(0)}% of what it
          stretches, so a garment worn at this tension is likely to stay slightly
          stretched rather than return to its measured size.
        </p>
      )}
    </div>
  )
}

function ClearanceSection({ result }: { result: SizeFitResult }) {
  const clearance = result.clearance
  if (!clearance || clearance.regions.length === 0) return null

  return (
    <div className="mt-4">
      <div className="mb-2 flex items-baseline justify-between">
        <h3 className="text-xs uppercase tracking-wider text-ink-faint">
          Where it sits closest
        </h3>
        <span className="text-[10px] text-ink-faint">
          {clearance.angles} directions per level
        </span>
      </div>

      <div className="space-y-1.5">
        {clearance.regions.map((region) => {
          const state = CONTACT_STATES.find((s) => s.state === region.state)
          return (
            <div
              key={region.label}
              className="flex flex-wrap items-baseline gap-x-2.5 gap-y-0.5 text-xs"
            >
              <span
                aria-hidden
                className="mt-0.5 size-2 shrink-0 rounded-full"
                style={{ background: `#${contactStateColour(region.state).getHexString()}` }}
              />
              <span className="w-16 shrink-0 text-ink">{region.label}</span>
              <span className="tnum w-16 shrink-0 font-mono text-ink-muted">
                {region.minimum_cm.toFixed(1)} cm
              </span>
              <span className="w-28 shrink-0 text-ink-muted">{state?.label ?? region.state}</span>
              <span className="min-w-0 basis-full leading-relaxed text-ink-faint sm:basis-auto">
                narrowest at {region.tightest_direction}
                {region.tight_fraction > 0.02 && (
                  <span> &middot; {(region.tight_fraction * 100).toFixed(0)}% of the way round</span>
                )}
                {region.deformed && (
                  <span className="text-ink-muted"> &middot; fabric stretched here</span>
                )}
              </span>
            </div>
          )
        })}
      </div>

      {/* One legend for the whole system: the 3D surface, these rows and the
          written report all use these colours at these distances. */}
      <div className="mt-2.5 flex flex-wrap items-center gap-x-3 gap-y-1">
        {CONTACT_STATES.map((s) => (
          <span key={s.state} className="flex items-center gap-1 text-[10px] text-ink-faint">
            <span
              aria-hidden
              className="size-1.5 rounded-full"
              style={{ background: `#${s.colour.getHexString()}` }}
            />
            {s.label}
            {s.upTo !== null && <span className="tnum font-mono"> &lt;{s.upTo}cm</span>}
          </span>
        ))}
      </div>

      <p className="mt-2 text-[11px] leading-relaxed text-ink-faint">
        Radial gap between the body surface and the garment shell, measured from the
        same cross-sections drawn in the 3D view. These are geometric distances, not
        fabric pressure &mdash; and because they come from the same girths as the ease
        figures above, they describe <em>where</em> the garment is close, not how well
        it fits. The score is unchanged by them.
      </p>
    </div>
  )
}


function ConfidenceRow({ result }: { result: SizeFitResult }) {
  const c = result.confidence
  const parts = [
    { label: 'your measurements', value: c.body_measurement_confidence },
    { label: 'garment data', value: c.garment_data_confidence },
    { label: 'dimensions covered', value: c.coverage },
  ]

  return (
    <div className="mt-4 rounded-md border border-border bg-canvas px-3 py-2.5">
      <div className="flex items-baseline justify-between">
        <span className="text-xs uppercase tracking-wider text-ink-faint">Confidence</span>
        <span className="tnum font-mono text-sm text-ink">{(c.overall * 100).toFixed(0)}%</span>
      </div>
      <div className="mt-2 grid grid-cols-3 gap-3">
        {parts.map((part) => (
          <div key={part.label}>
            <div className="h-1 rounded-full bg-surface-raised">
              <div
                className="h-full rounded-full bg-accent/70"
                style={{ width: `${part.value * 100}%` }}
              />
            </div>
            <p className="mt-1 text-[10px] leading-tight text-ink-faint">
              {part.label} {(part.value * 100).toFixed(0)}%
            </p>
          </div>
        ))}
      </div>
      {c.garment_data_confidence < 0.5 && (
        <p className="mt-2 text-[11px] leading-relaxed text-ink-faint">
          Garment confidence is low because this product&rsquo;s measurements are
          demonstration data rather than a measured garment or a published size chart.
        </p>
      )}
    </div>
  )
}

export function FitPanel({
  recommendation,
  selectedSize,
  onSelectSize,
  deformation = null,
}: {
  recommendation: SizeRecommendation
  selectedSize: string | null
  onSelectSize: (size: string) => void
  deformation?: DeformationReport | null
}) {
  const shown =
    recommendation.all_results.find((r) => r.size_label === selectedSize) ??
    recommendation.best_result ??
    recommendation.all_results[0]

  if (!shown) {
    return (
      <Panel title="Fit analysis">
        <p className="text-sm text-ink-muted">No size could be analysed for this garment.</p>
      </Panel>
    )
  }

  const provenance = shown.dimensions[0]?.garment_provenance

  return (
    <Panel
      title="Fit analysis"
      subtitle={`${recommendation.brand} ${recommendation.product}`}
      actions={provenance ? <ProvenanceBadge provenance={provenance} /> : undefined}
    >
      {/* Recommendation */}
      <div className="mb-4">
        {recommendation.recommended_size ? (
          <div className="flex items-baseline gap-3">
            <span className="text-xs uppercase tracking-wider text-ink-faint">Recommended</span>
            <span className="text-2xl font-light text-ink">
              Size {recommendation.recommended_size}
            </span>
          </div>
        ) : (
          <p className="text-sm text-fit-poor">No size of this garment suits your measurements.</p>
        )}
        <p className="mt-1.5 text-sm leading-relaxed text-ink-muted">
          {recommendation.headline}
        </p>
      </div>

      {/* Size selector */}
      <div className="mb-4 flex flex-wrap gap-1.5">
        {recommendation.all_results.map((result) => {
          const isShown = result.size_label === shown.size_label
          const isBest = result.size_label === recommendation.recommended_size
          return (
            <button
              key={result.size_label}
              type="button"
              onClick={() => onSelectSize(result.size_label)}
              className={cn(
                'rounded-md border px-3 py-1.5 text-sm transition-colors',
                isShown
                  ? 'border-accent bg-accent/10 text-accent'
                  : 'border-border text-ink-muted hover:border-border-strong',
                result.veto_applied && 'line-through decoration-fit-critical/70',
              )}
              title={
                result.veto_applied && result.veto_reason
                  ? result.veto_reason
                  : `Score ${result.final_score.toFixed(0)}`
              }
            >
              {result.size_label}
              {isBest && <span className="ml-1.5 text-fit-excellent">&bull;</span>}
              <span className="tnum ml-2 font-mono text-xs opacity-60">
                {result.final_score.toFixed(0)}
              </span>
            </button>
          )
        })}
      </div>

      {shown.veto_applied && shown.veto_reason && (
        <p className="mb-3 rounded-md border border-fit-critical/30 bg-fit-critical/5 px-3 py-2 text-xs leading-relaxed text-fit-poor">
          {shown.veto_reason}
        </p>
      )}

      {/* Per-dimension breakdown */}
      <div>
        {shown.dimensions.map((dimension) => (
          <DimensionRow key={dimension.dimension} dimension={dimension} />
        ))}
      </div>

      {shown.skipped.length > 0 && (
        <div className="mt-3 space-y-1">
          {shown.skipped.map((skipped) => (
            <p key={skipped.dimension} className="text-xs text-ink-faint">
              <span className="text-ink-muted">{skipped.dimension.replace(/_/g, ' ')}</span> not
              assessed &mdash; {skipped.reason}
            </p>
          ))}
        </div>
      )}

      <ClearanceSection result={shown} />

      <DeformationSection report={deformation} />

      <ConfidenceRow result={shown} />

      {/* Why not the others */}
      {recommendation.rejected.length > 0 && (
        <div className="mt-4">
          <h3 className="mb-2 text-xs uppercase tracking-wider text-ink-faint">
            Why not the other sizes
          </h3>
          <div className="space-y-1.5">
            {recommendation.rejected.map((rejected) => (
              <div key={rejected.size_label} className="flex gap-3 text-xs">
                <span className="tnum w-8 shrink-0 font-mono text-ink">
                  {rejected.size_label}
                </span>
                <span className="leading-relaxed text-ink-muted">{rejected.reason}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </Panel>
  )
}
