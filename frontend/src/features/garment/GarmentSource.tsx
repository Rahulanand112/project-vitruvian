import { useState } from 'react'

import { Panel } from '@/components/ui/Panel'
import { ManualGarmentForm } from '@/features/fit/ManualGarmentForm'
import {
  emptyManualGarment,
  toInlineGarment,
  type ManualGarmentState,
} from '@/features/fit/manualGarment'
import { GarmentPicker } from '@/features/garment/GarmentPicker'
import { cn } from '@/lib/cn'
import type { InlineGarmentInput, ProductSummary } from '@/lib/types'
import { useProfile } from '@/store/profile'

/**
 * Where a garment comes from: the catalogue, or the one in your hands.
 *
 * These are two answers to one question, so they are two tabs rather than two
 * panels in different parts of the page. Typing a garment in used to live
 * inside *Compare two garments*, four fifths of the way down, which framed
 * "does the shirt I own fit me" as half of a comparison rather than the
 * question most people actually arrive with.
 *
 * Both paths produce the same thing: a full analysis, the 3D body, the
 * clearance field and the heatmap. The only difference travels in the
 * confidence, because a typed measurement is marked `USER_ENTERED` and says
 * so for itself.
 */

export type GarmentSelection =
  | { kind: 'catalogue'; id: number; label: string }
  | { kind: 'manual'; garment: InlineGarmentInput; label: string }

type Tab = 'catalogue' | 'manual'

function TabButton({
  active,
  onClick,
  children,
}: {
  active: boolean
  onClick: () => void
  children: React.ReactNode
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className={cn(
        'flex-1 rounded-md border px-3 py-2 text-sm transition-colors',
        active
          ? 'border-accent bg-accent/10 text-accent'
          : 'border-border text-ink-muted hover:border-border-strong hover:text-ink',
      )}
    >
      {children}
    </button>
  )
}

export function GarmentSource({
  selection,
  onSelect,
}: {
  selection: GarmentSelection | null
  onSelect: (selection: GarmentSelection | null) => void
}) {
  const garmentType = useProfile((s) => s.garmentType)
  const [tab, setTab] = useState<Tab>('catalogue')
  const [manual, setManual] = useState<ManualGarmentState>(emptyManualGarment)

  const built = toInlineGarment(manual, garmentType)
  const isManualSelected = selection?.kind === 'manual'

  const analyse = () => {
    if (!built) return
    onSelect({ kind: 'manual', garment: built, label: built.name })
  }

  return (
    <div className="space-y-3">
      <div className="flex gap-2">
        <TabButton active={tab === 'catalogue'} onClick={() => setTab('catalogue')}>
          Pick from the catalogue
        </TabButton>
        <TabButton active={tab === 'manual'} onClick={() => setTab('manual')}>
          Measure one you own
        </TabButton>
      </div>

      {tab === 'catalogue' ? (
        <GarmentPicker
          selectedId={selection?.kind === 'catalogue' ? selection.id : null}
          onSelect={(product: ProductSummary) =>
            onSelect({
              kind: 'catalogue',
              id: product.id,
              label: `${product.brand} ${product.name}`,
            })
          }
        />
      ) : (
        <Panel
          title="Measure a garment you own"
          subtitle="Lay it flat and measure across. Same analysis as anything in the catalogue."
        >
          <ManualGarmentForm state={manual} onChange={setManual} />

          <div className="mt-4 flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={analyse}
              aria-disabled={built === null}
              className={cn(
                'rounded-md border px-4 py-2 text-sm transition-colors',
                built
                  ? 'border-accent bg-accent/10 text-accent hover:bg-accent/20'
                  : 'cursor-not-allowed border-border text-ink-faint',
              )}
            >
              {isManualSelected ? 'Update the analysis' : 'Check the fit'}
            </button>

            {isManualSelected && (
              <button
                type="button"
                onClick={() => onSelect(null)}
                className="rounded-md border border-border px-3 py-2 text-xs text-ink-muted transition-colors hover:border-border-strong hover:text-ink"
              >
                Clear
              </button>
            )}

            {built === null && (
              <span className="text-xs text-ink-faint">
                {garmentType
                  ? 'Enter at least one measurement.'
                  : 'Choose what you are shopping for first.'}
              </span>
            )}
          </div>
        </Panel>
      )}
    </div>
  )
}
