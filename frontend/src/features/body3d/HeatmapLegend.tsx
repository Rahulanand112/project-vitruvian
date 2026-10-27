import { FIT_LEGEND, fitStateHex, fitStateLabel } from '@/features/body3d/surfaceGeometry'
import type { FitHeatmap, HeatmapRing } from '@/lib/types'

/**
 * The key to the 3D colours, and what each level was judged against.
 *
 * Every state shown here was decided in the backend, against the same ease
 * band the fit engine scored that dimension with. Nothing on this page
 * classifies anything; it reads states and prints them.
 *
 * Colour is never the only carrier of meaning: each swatch is captioned, and
 * each level row states its dimension, its ease and its target range in
 * words and figures.
 */

function stateChip({ state, label }: { state: string; label: string }) {
  return (
    <span key={state} className="flex items-center gap-1.5 text-[10px] text-ink-faint">
      <span
        aria-hidden
        className="size-2 shrink-0 rounded-[2px] ring-1 ring-black/20"
        style={{ background: fitStateHex(state) }}
      />
      {label}
    </span>
  )
}

/** One body level: what governed it, how much room it has, and the target. */
function LevelRow({ ring }: { ring: HeatmapRing }) {
  const derived = ring.site === null
  const ease = ring.ring_ease_cm
  const title =
    `${ring.dimension_label}: ${ease >= 0 ? '+' : ''}${ease.toFixed(1)} cm of room, ` +
    `against a target of ${ring.ideal_min_cm} to ${ring.ideal_max_cm} cm` +
    (derived ? ` (governed by the ${ring.governed_by.toLowerCase()})` : '')

  return (
    <div
      className="flex flex-wrap items-baseline gap-x-2.5 gap-y-0.5 text-xs"
      title={title}
    >
      <span
        aria-hidden
        className="size-2 shrink-0 rounded-[2px] ring-1 ring-black/20"
        style={{ background: fitStateHex(ring.dominant_state) }}
      />
      <span className="w-20 shrink-0 text-ink">{ring.label}</span>
      <span className="w-24 shrink-0 text-ink-muted">{fitStateLabel(ring.dominant_state)}</span>
      <span className="tnum w-20 shrink-0 font-mono text-ink-muted">
        {ease >= 0 ? '+' : ''}
        {ease.toFixed(1)} cm
      </span>
      <span className="tnum font-mono text-ink-faint">
        target {ring.ideal_min_cm}&ndash;{ring.ideal_max_cm} cm
      </span>
      {ring.worst_state !== ring.dominant_state && (
        <span className="text-ink-faint">
          &middot; {fitStateLabel(ring.worst_state).toLowerCase()} in places
        </span>
      )}
    </div>
  )
}

export function HeatmapLegend({ heatmap }: { heatmap: FitHeatmap | null }) {
  if (!heatmap || heatmap.rings.length === 0) return null

  // Only the levels the engine scores directly. The derived rings between
  // them are coloured, and they carry their governing level's band, but
  // listing them would imply the engine measured something there.
  const scored = heatmap.rings.filter((r) => r.site !== null)

  return (
    <div className="mt-3 space-y-2.5">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
        {FIT_LEGEND.map((entry) => stateChip(entry))}
      </div>

      {scored.length > 0 && (
        <div className="space-y-1">
          {scored.map((ring) => (
            <LevelRow key={ring.label} ring={ring} />
          ))}
        </div>
      )}

      <p className="text-[11px] leading-relaxed text-ink-faint">
        Each level is coloured by how its room compares with the target for{' '}
        <em>this</em> garment class, your body type and your chosen fit &mdash; the same
        bands the size recommendation is scored against, so the picture and the figures
        cannot disagree. Levels between the measured ones take their target from the
        nearest level that was measured.
      </p>
    </div>
  )
}
