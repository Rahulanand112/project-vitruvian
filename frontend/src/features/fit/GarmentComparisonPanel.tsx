import { useQueries, useQuery } from '@tanstack/react-query'
import { useState } from 'react'

import { Panel } from '@/components/ui/Panel'
import { analyseFit, getProducts } from '@/lib/api'
import { cn } from '@/lib/cn'
import { useProfile } from '@/store/profile'
import type {
  AnalyseResponse,
  BodyProfileInput,
  FitClassification,
  FitVerdict,
  GarmentDimension,
} from '@/lib/types'

/**
 * Two garments, same body, side by side.
 *
 * The cross-brand table answers "what size am I in each brand?". This answers
 * the question that follows it: "which of these two should I actually buy?" -
 * which needs the dimensions laid against each other, not just the two
 * verdicts.
 *
 * Both analyses run through the same engine against the same profile, so the
 * comparison is like-for-like by construction.
 */

const CELL_TONE: Record<FitClassification, string> = {
  good: 'text-fit-excellent',
  tight: 'text-fit-borderline',
  loose: 'text-fit-borderline',
  too_tight: 'text-fit-critical',
  too_loose: 'text-fit-poor',
}

const VERDICT_TONE: Record<FitVerdict, string> = {
  excellent: 'text-fit-excellent',
  good: 'text-fit-good',
  acceptable: 'text-fit-borderline',
  poor: 'text-fit-poor',
  unsuitable: 'text-fit-critical',
}

function GarmentSelect({
  label,
  value,
  onChange,
  options,
}: {
  label: string
  value: number | null
  onChange: (id: number | null) => void
  options: { id: number; label: string }[]
}) {
  return (
    <label className="min-w-0 flex-1">
      <span className="mb-1 block text-xs uppercase tracking-wider text-ink-faint">
        {label}
      </span>
      <select
        value={value ?? ''}
        onChange={(event) =>
          onChange(event.target.value ? Number(event.target.value) : null)
        }
        className={cn(
          'w-full truncate rounded-md border border-border bg-canvas px-2 py-1.5',
          'text-sm text-ink focus:border-accent focus:outline-none',
        )}
      >
        <option value="">Choose a garment…</option>
        {options.map((option) => (
          <option key={option.id} value={option.id}>
            {option.label}
          </option>
        ))}
      </select>
    </label>
  )
}

export function GarmentComparisonPanel({ profile }: { profile: BodyProfileInput }) {
  const [left, setLeft] = useState<number | null>(null)
  const [right, setRight] = useState<number | null>(null)

  const bodyType = useProfile((s) => s.bodyType)
  const products = useQuery({
    queryKey: ['products', bodyType],
    queryFn: () => getProducts({ bodyType }),
  })

  const analyses = useQueries({
    queries: [left, right].map((id) => ({
      queryKey: ['analysis', profile, id],
      queryFn: () => analyseFit(profile, id!),
      enabled: id !== null,
    })),
  })

  const options = (products.data ?? []).map((product) => ({
    id: product.id,
    label: `${product.brand} — ${product.name}`,
  }))

  const [a, b] = analyses.map((query) => query.data as AnalyseResponse | undefined)
  const both = a && b

  // Rows are the dimensions the two garments have in common; anything only one
  // of them records cannot be compared and would be misleading shown as a gap.
  const shared: { key: GarmentDimension; label: string }[] = []
  if (both) {
    const inB = new Set(b.recommendation.best_result?.dimensions.map((d) => d.dimension))
    for (const dimension of a.recommendation.best_result?.dimensions ?? []) {
      if (inB.has(dimension.dimension)) {
        shared.push({ key: dimension.dimension, label: dimension.label })
      }
    }
  }

  const cell = (response: AnalyseResponse, key: GarmentDimension) => {
    const found = response.recommendation.best_result?.dimensions.find(
      (d) => d.dimension === key,
    )
    if (!found) return <span className="text-ink-faint">—</span>
    return (
      <span className={cn('tnum font-mono text-xs', CELL_TONE[found.classification])}>
        {found.effective_ease_cm >= 0 ? '+' : ''}
        {found.effective_ease_cm.toFixed(1)}
      </span>
    )
  }

  return (
    <Panel
      title="Compare two garments"
      subtitle="Both scored against the same body, by the same engine"
    >
      <div className="flex gap-3">
        <GarmentSelect label="Garment A" value={left} onChange={setLeft} options={options} />
        <GarmentSelect label="Garment B" value={right} onChange={setRight} options={options} />
      </div>

      {(left !== null || right !== null) && !both && (
        <p className="mt-3 text-sm text-ink-muted">
          {analyses.some((q) => q.isPending)
            ? 'Analysing…'
            : 'Choose a garment on both sides to compare them.'}
        </p>
      )}

      {both && (
        <>
          <table className="mt-4 w-full text-sm">
            <thead>
              <tr className="border-b border-border text-left">
                <th className="pb-2 pr-3 text-xs font-normal uppercase tracking-wider text-ink-faint">
                  Dimension
                </th>
                <th className="pb-2 px-2 text-right text-xs font-normal uppercase tracking-wider text-ink-faint">
                  A
                </th>
                <th className="pb-2 pl-2 text-right text-xs font-normal uppercase tracking-wider text-ink-faint">
                  B
                </th>
              </tr>
            </thead>
            <tbody>
              <tr className="border-b border-border/50">
                <td className="py-2 pr-3 text-xs text-ink-faint">Recommended size</td>
                <td className="py-2 px-2 text-right font-mono text-ink">
                  {a.recommendation.recommended_size ?? '—'}
                </td>
                <td className="py-2 pl-2 text-right font-mono text-ink">
                  {b.recommendation.recommended_size ?? '—'}
                </td>
              </tr>

              {shared.map((dimension) => (
                <tr key={dimension.key} className="border-b border-border/50">
                  <td className="py-1.5 pr-3 text-xs text-ink-muted">{dimension.label}</td>
                  <td className="py-1.5 px-2 text-right">{cell(a, dimension.key)}</td>
                  <td className="py-1.5 pl-2 text-right">{cell(b, dimension.key)}</td>
                </tr>
              ))}

              <tr className="border-b border-border/50">
                <td className="py-2 pr-3 text-xs uppercase tracking-wider text-ink-faint">
                  Fit
                </td>
                {[a, b].map((response, index) => {
                  const verdict = response.recommendation.best_result?.verdict
                  return (
                    <td
                      key={index}
                      className={cn(
                        'py-2 text-right text-xs',
                        index === 0 ? 'px-2' : 'pl-2',
                        verdict ? VERDICT_TONE[verdict] : 'text-ink-faint',
                      )}
                    >
                      {verdict ?? 'no size fits'}
                    </td>
                  )
                })}
              </tr>

              <tr>
                <td className="py-2 pr-3 text-xs uppercase tracking-wider text-ink-faint">
                  Score
                </td>
                {[a, b].map((response, index) => (
                  <td
                    key={index}
                    className={cn(
                      'tnum py-2 text-right font-mono text-sm text-ink',
                      index === 0 ? 'px-2' : 'pl-2',
                    )}
                  >
                    {response.recommendation.best_result?.final_score.toFixed(0) ?? '—'}
                  </td>
                ))}
              </tr>
            </tbody>
          </table>

          <div className="mt-3 space-y-1.5">
            {[a, b].map((response, index) => (
              <p key={index} className="text-xs leading-relaxed text-ink-muted">
                <span className="text-ink">{index === 0 ? 'A' : 'B'}</span> &mdash;{' '}
                {response.recommendation.headline}
              </p>
            ))}
          </div>
        </>
      )}
    </Panel>
  )
}
