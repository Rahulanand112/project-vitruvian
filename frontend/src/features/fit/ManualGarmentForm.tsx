import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'

import { getFabricChoices } from '@/lib/api'
import { cn } from '@/lib/cn'
import {
  fieldsForRegion,
  type ManualGarmentState,
} from '@/features/fit/manualGarment'
import type { GarmentDimension } from '@/lib/types'
import { useProfile } from '@/store/profile'

/**
 * Describe a garment you are holding, so it can be scored like a catalogue one.
 *
 * The fields are exactly the ones a size chart prints, in the order it prints
 * them, and they are flat measurements because that is how a garment is
 * measured lying on a table. Nothing here asks for a girth: doubling the flat
 * width is the engine's job, and asking the user to do it is how half of them
 * would get it wrong.
 *
 * One size, not a size run. The question this answers is "does *this* one fit
 * me" - the garment is in their hands - and asking for a whole chart to answer
 * it would be asking for six times the typing to get the same sentence back.
 */

export function ManualGarmentForm({
  state,
  onChange,
}: {
  state: ManualGarmentState
  onChange: (next: ManualGarmentState) => void
}) {
  const garmentType = useProfile((s) => s.garmentType)
  const region = useProfile((s) => s.garmentRegion)
  const fields = fieldsForRegion(region)
  const [showAssumption, setShowAssumption] = useState(false)

  const fabrics = useQuery({
    queryKey: ['fabric-choices'],
    queryFn: getFabricChoices,
    staleTime: Infinity,
  })

  const chosenFabric = fabrics.data?.find((f) => f.value === state.fabric)

  const set = (patch: Partial<ManualGarmentState>) => onChange({ ...state, ...patch })
  const setValue = (dimension: GarmentDimension, raw: string) =>
    onChange({ ...state, values: { ...state.values, [dimension]: raw } })

  const filled = fields.filter(
    (f) => (state.values[f.dimension] ?? '').trim() !== '',
  ).length

  return (
    <div className="space-y-3">
      <div className="flex gap-2">
        <label className="min-w-0 flex-1">
          <span className="mb-1 block text-xs uppercase tracking-wider text-ink-faint">
            What is it
          </span>
          <input
            type="text"
            value={state.name}
            maxLength={60}
            placeholder="The blue one"
            onChange={(event) => set({ name: event.target.value })}
            className="w-full rounded-md border border-border bg-canvas px-2 py-1.5 text-sm text-ink placeholder:text-ink-faint focus:border-accent focus:outline-none"
          />
        </label>
        <label className="w-20 shrink-0">
          <span className="mb-1 block text-xs uppercase tracking-wider text-ink-faint">
            Size
          </span>
          <input
            type="text"
            value={state.sizeLabel}
            maxLength={10}
            onChange={(event) => set({ sizeLabel: event.target.value })}
            className="w-full rounded-md border border-border bg-canvas px-2 py-1.5 text-center text-sm text-ink focus:border-accent focus:outline-none"
          />
        </label>
      </div>

      <div>
        <span className="mb-1 block text-xs uppercase tracking-wider text-ink-faint">
          How stretchy is it
        </span>
        <div className="flex flex-wrap gap-1">
          {(fabrics.data ?? []).map((option) => (
            <button
              key={option.value}
              type="button"
              title={option.hint}
              aria-pressed={state.fabric === option.value}
              onClick={() => set({ fabric: option.value })}
              className={cn(
                'rounded-md border px-2 py-1 text-xs transition-colors',
                state.fabric === option.value
                  ? 'border-accent bg-accent/10 text-accent'
                  : 'border-border text-ink-muted hover:border-border-strong',
              )}
            >
              {option.label}
            </button>
          ))}
        </div>
        {chosenFabric && (
          <button
            type="button"
            onClick={() => setShowAssumption((v) => !v)}
            className="mt-1 text-left text-[11px] leading-relaxed text-ink-faint underline-offset-2 hover:underline"
          >
            {showAssumption
              ? `Assumes about ${(chosenFabric.stretch_pct * 100).toFixed(0)}% give across the ` +
                `fabric — a stated assumption about a class of cloth, not a measurement ` +
                `of your garment.`
              : 'What does this assume?'}
          </button>
        )}
      </div>

      <div>
        <span className="mb-1 block text-xs uppercase tracking-wider text-ink-faint">
          Measured flat, in centimetres
        </span>
        <div className="grid grid-cols-2 gap-2">
          {fields.map((field) => (
            <label key={field.dimension} className="min-w-0">
              <span className="block truncate text-xs text-ink-muted" title={field.hint}>
                {field.label}
              </span>
              <input
                type="number"
                inputMode="decimal"
                step="0.5"
                min="1"
                max="200"
                value={state.values[field.dimension] ?? ''}
                placeholder="—"
                aria-label={`${field.label} measured flat, in centimetres`}
                onChange={(event) => setValue(field.dimension, event.target.value)}
                className="tnum mt-0.5 w-full rounded-md border border-border bg-canvas px-2 py-1 text-right font-mono text-sm text-ink placeholder:text-ink-faint focus:border-accent focus:outline-none"
              />
            </label>
          ))}
        </div>
      </div>

      <p className="text-xs leading-relaxed text-ink-faint">
        {filled === 0
          ? region === 'lower'
            ? 'Fill in whatever the label gives you — the waistband alone is enough to start.'
            : 'Fill in whatever the label gives you — the chest alone is enough to start.'
          : `${filled} of ${fields.length} filled. Anything you leave blank is reported as not compared, never guessed.`}{' '}
        {!garmentType && 'Choose what you are shopping for first.'}
      </p>

      <p className="text-xs leading-relaxed text-ink-faint">
        Nothing you type here is saved. It is scored against your measurements and
        discarded with the request &mdash; it does not join the catalogue, and nobody
        else will see it.
      </p>
    </div>
  )
}
