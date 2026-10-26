import { useQuery } from '@tanstack/react-query'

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

  // Filtered server-side and keyed on the body type, so switching it refetches
  // rather than showing the previous wardrobe from cache.
  const { data, isPending, error } = useQuery({
    queryKey: ['products', bodyType],
    queryFn: () => getProducts({ bodyType }),
  })

  const byBrand = (data ?? []).reduce<Record<string, ProductSummary[]>>((acc, product) => {
    ;(acc[product.brand] ??= []).push(product)
    return acc
  }, {})

  return (
    <Panel title="Choose a garment" subtitle="Scan a code, or pick from the catalogue">
      {isPending && <p className="text-sm text-ink-muted">Loading catalogue&hellip;</p>}
      {error && (
        <p className="text-sm text-fit-poor">
          The catalogue could not be loaded. Is the backend running?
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
