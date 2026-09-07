import { Panel } from '@/components/ui/Panel'
import { cn } from '@/lib/cn'
import type { FitClassification, GarmentDimension, SizeRecommendation } from '@/lib/types'

/**
 * Every size against every dimension, in one grid.
 *
 * The per-size panel answers "how does L fit?". This answers the question a
 * shopper actually has, which is "why L and not XL?" - and it answers it by
 * putting the two columns next to each other so the trade-off is visible
 * rather than described.
 *
 * Cells show effective ease, coloured by classification. The colours come from
 * the same fit results as the numbers beside them.
 */

const CELL_TONE: Record<FitClassification, string> = {
  good: 'text-fit-excellent bg-fit-excellent/10',
  tight: 'text-fit-borderline bg-fit-borderline/10',
  loose: 'text-fit-borderline bg-fit-borderline/10',
  too_tight: 'text-fit-critical bg-fit-critical/10',
  too_loose: 'text-fit-poor bg-fit-poor/10',
}

export function SizeComparisonPanel({
  recommendation,
  selectedSize,
  onSelectSize,
}: {
  recommendation: SizeRecommendation
  selectedSize: string | null
  onSelectSize: (size: string) => void
}) {
  const results = recommendation.all_results
  if (results.length < 2) return null

  // Dimensions are collected across every size rather than taken from the
  // first: a size missing a measurement should leave a gap in its own column,
  // not remove the row for everyone.
  const dimensions: { key: GarmentDimension; label: string }[] = []
  const seen = new Set<GarmentDimension>()
  for (const result of results) {
    for (const dimension of result.dimensions) {
      if (!seen.has(dimension.dimension)) {
        seen.add(dimension.dimension)
        dimensions.push({ key: dimension.dimension, label: dimension.label })
      }
    }
  }

  // Present in catalogue order rather than score order, so the columns read
  // small-to-large the way a size run does.
  const ordered = [...results].sort((a, b) => {
    const order = ['XS', 'S', 'M', 'L', 'XL', 'XXL', '3XL']
    const ai = order.indexOf(a.size_label)
    const bi = order.indexOf(b.size_label)
    if (ai === -1 || bi === -1) return a.size_label.localeCompare(b.size_label)
    return ai - bi
  })

  return (
    <Panel
      title="Compare sizes"
      subtitle="Effective ease in centimetres, against each dimension's target"
    >
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr>
              <th className="pb-2 pr-3 text-left text-xs font-normal uppercase tracking-wider text-ink-faint">
                Dimension
              </th>
              {ordered.map((result) => {
                const isBest = result.size_label === recommendation.recommended_size
                return (
                  <th key={result.size_label} className="pb-2 text-center">
                    <button
                      type="button"
                      onClick={() => onSelectSize(result.size_label)}
                      className={cn(
                        'w-full rounded-md border px-2 py-1 transition-colors',
                        result.size_label === selectedSize
                          ? 'border-accent bg-accent/10 text-accent'
                          : 'border-transparent text-ink hover:border-border-strong',
                      )}
                    >
                      <span className="block text-sm">{result.size_label}</span>
                      {isBest && (
                        <span className="block text-[9px] uppercase tracking-wider text-fit-excellent">
                          best
                        </span>
                      )}
                      {result.veto_applied && (
                        <span className="block text-[9px] uppercase tracking-wider text-fit-critical">
                          vetoed
                        </span>
                      )}
                    </button>
                  </th>
                )
              })}
            </tr>
          </thead>

          <tbody>
            {dimensions.map((dimension) => (
              <tr key={dimension.key} className="border-t border-border/50">
                <td className="py-1.5 pr-3 text-xs text-ink-muted">{dimension.label}</td>
                {ordered.map((result) => {
                  const cell = result.dimensions.find((d) => d.dimension === dimension.key)
                  if (!cell) {
                    return (
                      <td
                        key={result.size_label}
                        className="py-1.5 text-center text-xs text-ink-faint"
                        title="Not recorded for this size"
                      >
                        —
                      </td>
                    )
                  }
                  return (
                    <td key={result.size_label} className="px-1 py-1.5">
                      <span
                        className={cn(
                          'tnum block rounded px-1.5 py-1 text-center font-mono text-xs',
                          CELL_TONE[cell.classification],
                        )}
                        title={`Target ${cell.ideal_min_cm.toFixed(0)} to ${cell.ideal_max_cm.toFixed(0)} cm · ${cell.classification.replace(/_/g, ' ')}`}
                      >
                        {cell.effective_ease_cm >= 0 ? '+' : ''}
                        {cell.effective_ease_cm.toFixed(1)}
                      </span>
                    </td>
                  )
                })}
              </tr>
            ))}

            <tr className="border-t border-border">
              <td className="py-2 pr-3 text-xs uppercase tracking-wider text-ink-faint">
                Score
              </td>
              {ordered.map((result) => (
                <td
                  key={result.size_label}
                  className="tnum py-2 text-center font-mono text-sm text-ink"
                >
                  {result.final_score.toFixed(0)}
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>

      <p className="mt-3 text-xs leading-relaxed text-ink-faint">
        Green sits inside the target range for that dimension, amber is outside it, red
        is far outside. A vetoed size failed on a dimension no other can compensate for,
        and is never recommended however well it scores elsewhere.
      </p>
    </Panel>
  )
}
