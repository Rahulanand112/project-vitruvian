import { useQueries, useQuery } from '@tanstack/react-query'
import { useState } from 'react'

import { Panel } from '@/components/ui/Panel'
import { ManualGarmentForm } from '@/features/fit/ManualGarmentForm'
import {
  emptyManualGarment,
  toInlineGarment,
  type ManualGarmentState,
} from '@/features/fit/manualGarment'
import { analyseFit, analyseInlineGarment, getProducts } from '@/lib/api'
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
 * Either side can be a catalogue garment or one the user types from the label
 * of something they are holding. Both run through the same engine against the
 * same profile, so the comparison is like-for-like by construction - and a
 * typed garment reports lower confidence than a measured one without anyone
 * having to remember to say so, because its provenance travels with it.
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

type Mode = 'catalogue' | 'manual'

interface SideState {
  mode: Mode
  productId: number | null
  manual: ManualGarmentState
}

const emptySide = (): SideState => ({
  mode: 'catalogue',
  productId: null,
  manual: emptyManualGarment(),
})

function ModeToggle({
  mode,
  onChange,
}: {
  mode: Mode
  onChange: (mode: Mode) => void
}) {
  return (
    <div className="flex gap-1">
      {(['catalogue', 'manual'] as const).map((option) => (
        <button
          key={option}
          type="button"
          aria-pressed={mode === option}
          onClick={() => onChange(option)}
          className={cn(
            'rounded-md border px-2 py-0.5 text-[11px] transition-colors',
            mode === option
              ? 'border-accent bg-accent/10 text-accent'
              : 'border-border text-ink-muted hover:border-border-strong',
          )}
        >
          {option === 'catalogue' ? 'From catalogue' : 'Type it in'}
        </button>
      ))}
    </div>
  )
}

function Side({
  label,
  state,
  onChange,
  options,
}: {
  label: string
  state: SideState
  onChange: (next: SideState) => void
  options: { id: number; label: string }[]
}) {
  return (
    <div className="min-w-0 flex-1 space-y-2">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs uppercase tracking-wider text-ink-faint">{label}</span>
        <ModeToggle mode={state.mode} onChange={(mode) => onChange({ ...state, mode })} />
      </div>

      {state.mode === 'catalogue' ? (
        <select
          value={state.productId ?? ''}
          aria-label={`${label}, from the catalogue`}
          onChange={(event) =>
            onChange({
              ...state,
              productId: event.target.value ? Number(event.target.value) : null,
            })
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
      ) : (
        <ManualGarmentForm
          state={state.manual}
          onChange={(manual) => onChange({ ...state, manual })}
        />
      )}
    </div>
  )
}

export function GarmentComparisonPanel({ profile }: { profile: BodyProfileInput }) {
  const [left, setLeft] = useState<SideState>(emptySide)
  const [right, setRight] = useState<SideState>(emptySide)

  const bodyType = useProfile((s) => s.bodyType)
  const garmentType = useProfile((s) => s.garmentType)

  const products = useQuery({
    queryKey: ['products', bodyType],
    queryFn: () => getProducts({ bodyType }),
  })

  const sides = [left, right]
  const analyses = useQueries({
    queries: sides.map((side) => {
      if (side.mode === 'catalogue') {
        return {
          queryKey: ['analysis', profile, side.productId],
          queryFn: () => analyseFit(profile, side.productId!),
          enabled: side.productId !== null,
        }
      }
      const garment = toInlineGarment(side.manual, garmentType)
      return {
        queryKey: ['analysis-inline', profile, garment],
        queryFn: () => analyseInlineGarment(profile, garment!),
        enabled: garment !== null,
        retry: false,
      }
    }),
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

  const nameOf = (response: AnalyseResponse) =>
    `${response.recommendation.brand} ${response.recommendation.product}`.trim()

  /**
   * Which one to buy, and the honest answer when there isn't one.
   *
   * The margin matters as much as the winner. Two garments four points apart
   * are not meaningfully different given every input is an estimate, and
   * announcing a victor there would be reading precision into noise - so
   * below a threshold this says they are level rather than picking.
   */
  const verdict = (() => {
    if (!both) return null
    const scoreA = a.recommendation.best_result?.final_score ?? null
    const scoreB = b.recommendation.best_result?.final_score ?? null

    if (scoreA === null && scoreB === null) {
      return { text: 'Neither one has a size that suits your measurements.', tone: 'poor' }
    }
    if (scoreA === null) return { text: `Better choice for you: ${nameOf(b)}`, tone: 'good' }
    if (scoreB === null) return { text: `Better choice for you: ${nameOf(a)}`, tone: 'good' }

    const gap = Math.abs(scoreA - scoreB)
    if (gap < 5) {
      return {
        text:
          'These two fit you about equally well. Choose on cut, colour or price ' +
          '— the measurements cannot separate them.',
        tone: 'neutral',
      }
    }
    const winner = scoreA > scoreB ? a : b
    return {
      text: `Better choice for you: ${nameOf(winner)}`,
      tone: 'good',
    }
  })()

  const anyManual = sides.some((side) => side.mode === 'manual')
  const failed = analyses.find((query) => query.error)

  return (
    <Panel
      title="Compare two garments"
      subtitle="Both scored against the same body, by the same engine"
    >
      <div className="flex flex-col gap-4 sm:flex-row">
        <Side label="Garment A" state={left} onChange={setLeft} options={options} />
        <Side label="Garment B" state={right} onChange={setRight} options={options} />
      </div>

      {failed && (
        <p className="mt-3 text-sm text-fit-poor">
          {failed.error instanceof Error
            ? failed.error.message
            : 'That garment could not be scored.'}
        </p>
      )}

      {!both && !failed && (
        <p className="mt-3 text-sm text-ink-muted">
          {analyses.some((q) => q.isPending && q.fetchStatus !== 'idle')
            ? 'Analysing…'
            : 'Set up a garment on both sides to compare them.'}
        </p>
      )}

      {both && (
        <>
          {verdict && (
            <p
              className={cn(
                'mt-4 rounded-md border px-3 py-2 text-sm',
                verdict.tone === 'good' && 'border-fit-excellent/40 bg-fit-excellent/5 text-ink',
                verdict.tone === 'neutral' && 'border-border bg-canvas text-ink-muted',
                verdict.tone === 'poor' && 'border-fit-critical/30 bg-fit-critical/5 text-fit-poor',
              )}
            >
              {verdict.text}
            </p>
          )}

          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left">
                  <th className="pb-2 pr-3 text-xs font-normal uppercase tracking-wider text-ink-faint">
                    Dimension
                  </th>
                  <th className="px-2 pb-2 text-right text-xs font-normal uppercase tracking-wider text-ink-faint">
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
                  <td className="px-2 py-2 text-right font-mono text-ink">
                    {a.recommendation.recommended_size ?? '—'}
                  </td>
                  <td className="py-2 pl-2 text-right font-mono text-ink">
                    {b.recommendation.recommended_size ?? '—'}
                  </td>
                </tr>

                {shared.map((dimension) => (
                  <tr key={dimension.key} className="border-b border-border/50">
                    <td className="py-1.5 pr-3 text-xs text-ink-muted">{dimension.label}</td>
                    <td className="px-2 py-1.5 text-right">{cell(a, dimension.key)}</td>
                    <td className="py-1.5 pl-2 text-right">{cell(b, dimension.key)}</td>
                  </tr>
                ))}

                <tr className="border-b border-border/50">
                  <td className="py-2 pr-3 text-xs uppercase tracking-wider text-ink-faint">
                    Fit
                  </td>
                  {[a, b].map((response, index) => {
                    const v = response.recommendation.best_result?.verdict
                    return (
                      <td
                        key={index}
                        className={cn(
                          'py-2 text-right text-xs',
                          index === 0 ? 'px-2' : 'pl-2',
                          v ? VERDICT_TONE[v] : 'text-ink-faint',
                        )}
                      >
                        {v ?? 'no size fits'}
                      </td>
                    )
                  })}
                </tr>

                <tr className="border-b border-border/50">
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

                <tr>
                  <td className="py-2 pr-3 text-xs uppercase tracking-wider text-ink-faint">
                    Data
                  </td>
                  {[a, b].map((response, index) => {
                    const confidence =
                      response.recommendation.best_result?.confidence
                        .garment_data_confidence ?? null
                    return (
                      <td
                        key={index}
                        className={cn(
                          'tnum py-2 text-right font-mono text-xs text-ink-muted',
                          index === 0 ? 'px-2' : 'pl-2',
                        )}
                      >
                        {confidence === null ? '—' : `${(confidence * 100).toFixed(0)}%`}
                      </td>
                    )
                  })}
                </tr>
              </tbody>
            </table>
          </div>

          <div className="mt-3 space-y-1.5">
            {[a, b].map((response, index) => (
              <p key={index} className="text-xs leading-relaxed text-ink-muted">
                <span className="text-ink">{index === 0 ? 'A' : 'B'}</span> &mdash;{' '}
                {response.recommendation.headline}
              </p>
            ))}
          </div>

          {anyManual && (
            <p className="mt-3 text-xs leading-relaxed text-ink-faint">
              A garment you typed in is scored from numbers nobody checked, so its data
              confidence is lower than a garment measured with a tape. That is the figure
              in the last row, not a judgement about your typing.
            </p>
          )}
        </>
      )}
    </Panel>
  )
}
