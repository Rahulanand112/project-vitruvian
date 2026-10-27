import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'

import { Badge } from '@/components/ui/Badge'
import { Panel } from '@/components/ui/Panel'
import { getProducts } from '@/lib/api'
import { cn } from '@/lib/cn'
import type { ProductSummary } from '@/lib/types'
import { useProfile } from '@/store/profile'

export function GarmentPicker({
  selectedId,
  onSelect,
}: {
  selectedId: number | null
  onSelect: (product: ProductSummary) => void
}) {
  const bodyType = useProfile((s) => s.bodyType)
  const garmentType = useProfile((s) => s.garmentType)
  const [showAll, setShowAll] = useState(false)

  // Filtered server-side and keyed on both, so changing either refetches
  // rather than showing the previous wardrobe from cache.
  //
  // The chosen garment type narrows the list by default. It is a filter and
  // not a restriction: the catalogue holds both wovens and knits for a body,
  // and someone who said "t-shirt" during onboarding may still want to look
  // at a shirt without being sent back through the questions to do it.
  const filter = showAll || !garmentType ? { bodyType } : { bodyType, garmentType }
  const { data, isPending, error } = useQuery({
    queryKey: ['products', bodyType, showAll ? null : garmentType],
    queryFn: () => getProducts(filter),
  })

  const byBrand = (data ?? []).reduce<Record<string, ProductSummary[]>>((acc, product) => {
    ;(acc[product.brand] ??= []).push(product)
    return acc
  }, {})

  return (
    <Panel
      title="Choose a garment"
      subtitle="Scan a code, or pick from the catalogue"
      actions={
        garmentType ? (
          <button
            type="button"
            onClick={() => setShowAll((v) => !v)}
            className={cn(
              'rounded-md border px-2 py-1 text-xs transition-colors',
              showAll
                ? 'border-accent bg-accent/10 text-accent'
                : 'border-border text-ink-muted hover:border-border-strong',
            )}
          >
            {showAll ? 'All kinds' : 'Your kind only'}
          </button>
        ) : undefined
      }
    >
      {isPending && <p className="text-sm text-ink-muted">Loading catalogue&hellip;</p>}
      {error && (
        <p className="text-sm text-fit-poor">
          The catalogue could not be loaded. Is the backend running?
        </p>
      )}

      {!isPending && !error && (data ?? []).length === 0 && (
        <p className="text-sm text-ink-muted">
          Nothing in the catalogue matches that. Try &ldquo;All kinds&rdquo;.
        </p>
      )}

      <div className="space-y-4">
        {Object.entries(byBrand).map(([brand, products]) => (
          <div key={brand}>
            <h3 className="mb-1.5 text-xs uppercase tracking-wider text-ink-faint">{brand}</h3>
            <div className="space-y-1">
              {products.map((product) => (
                <button
                  key={product.id}
                  type="button"
                  onClick={() => onSelect(product)}
                  className={cn(
                    'flex w-full items-center gap-3 rounded-md border px-3 py-2 text-left transition-colors',
                    selectedId === product.id
                      ? 'border-accent bg-accent/10'
                      : 'border-border hover:border-border-strong hover:bg-surface-raised',
                  )}
                >
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm text-ink">{product.name}</p>
                    <p className="truncate text-xs text-ink-faint">
                      {product.fabric_name} &middot; {product.size_labels.join(' ')}
                    </p>
                  </div>
                  <Badge tone={product.garment_class === 'knit_top' ? 'info' : 'neutral'}>
                    {product.garment_class === 'knit_top' ? 'knit' : 'woven'}
                  </Badge>
                </button>
              ))}
            </div>
          </div>
        ))}
      </div>

      <p className="mt-4 text-xs leading-relaxed text-ink-faint">
        These brands are fictional and their measurements are demonstration data. Real
        brand names are not used with invented numbers, because that would misrepresent
        an actual company&rsquo;s sizing.
      </p>
    </Panel>
  )
}
