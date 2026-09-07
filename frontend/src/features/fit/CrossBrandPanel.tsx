import { useQuery } from '@tanstack/react-query'

import { Panel } from '@/components/ui/Panel'
import { crossBrand } from '@/lib/api'
import { cn } from '@/lib/cn'
import type { BodyProfileInput, FitVerdict } from '@/lib/types'

/**
 * Cross-brand size translation.
 *
 * The comparison is not a mapping table. Each brand's sizes are scored against
 * the same body with the same engine, and the winner is reported - so the
 * equivalence is a consequence of the measurements and stays correct as the
 * catalogue grows.
 */

const VERDICT_TONE: Record<FitVerdict, string> = {
  excellent: 'text-fit-excellent',
  good: 'text-fit-good',
  acceptable: 'text-fit-borderline',
  poor: 'text-fit-poor',
  unsuitable: 'text-fit-critical',
}

export function CrossBrandPanel({ profile }: { profile: BodyProfileInput }) {
  const { data, isPending, error } = useQuery({
    queryKey: ['cross-brand', profile],
    queryFn: () => crossBrand(profile),
  })

  return (
    <Panel
      title="The same body, across brands"
      subtitle="Best size in every catalogue product"
    >
      {isPending && <p className="text-sm text-ink-muted">Comparing&hellip;</p>}
      {error && <p className="text-sm text-fit-poor">Comparison failed.</p>}

      {data && (
        <>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left">
                  <th className="pb-2 pr-3 text-xs font-normal uppercase tracking-wider text-ink-faint">
                    Brand
                  </th>
                  <th className="pb-2 pr-3 text-xs font-normal uppercase tracking-wider text-ink-faint">
                    Product
                  </th>
                  <th className="pb-2 pr-3 text-right text-xs font-normal uppercase tracking-wider text-ink-faint">
                    Size
                  </th>
                  <th className="pb-2 pr-3 text-right text-xs font-normal uppercase tracking-wider text-ink-faint">
                    Chest ease
                  </th>
                  <th className="pb-2 text-right text-xs font-normal uppercase tracking-wider text-ink-faint">
                    Fit
                  </th>
                </tr>
              </thead>
              <tbody>
                {data.equivalents.map((equivalent) => (
                  <tr
                    key={`${equivalent.brand}-${equivalent.product}`}
                    className="border-b border-border/50 last:border-0"
                  >
                    <td className="py-2 pr-3 text-ink">{equivalent.brand}</td>
                    <td className="py-2 pr-3 text-ink-muted">{equivalent.product}</td>
                    <td className="tnum py-2 pr-3 text-right font-mono text-ink">
                      {equivalent.size_label ?? '—'}
                    </td>
                    <td className="tnum py-2 pr-3 text-right font-mono text-xs text-ink-muted">
                      {equivalent.chest_ease_cm === null
                        ? '—'
                        : `${equivalent.chest_ease_cm >= 0 ? '+' : ''}${equivalent.chest_ease_cm.toFixed(1)}`}
                    </td>
                    <td
                      className={cn(
                        'py-2 text-right text-xs',
                        VERDICT_TONE[equivalent.verdict],
                      )}
                    >
                      {equivalent.verdict}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <p className="mt-3 text-xs leading-relaxed text-ink-muted">{data.explanation}</p>
        </>
      )}
    </Panel>
  )
}
