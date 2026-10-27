import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { ReactNode } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { GarmentPicker } from '@/features/garment/GarmentPicker'
import { products } from '@/test/fixtures'
import { useProfile } from '@/store/profile'

/**
 * Choosing something to try on.
 *
 * The behaviour worth pinning is the filter, added with onboarding: the
 * garment type the user chose narrows the list, but it is a *filter and not a
 * restriction*. Somebody who answered "t-shirt" may still want to look at a
 * shirt, and sending them back through the questions to do it would be the
 * interface enforcing its own bookkeeping on them.
 */

const getProducts = vi.fn()

vi.mock('@/lib/api', () => ({
  getProducts: (...args: unknown[]) => getProducts(...args),
}))

function wrap(ui: ReactNode) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false, staleTime: 0, gcTime: 0 } },
  })
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>)
}

const initial = useProfile.getState()

beforeEach(() => {
  useProfile.setState(initial, true)
  getProducts.mockReset()
  getProducts.mockResolvedValue(products)
})

describe('GarmentPicker', () => {
  it('groups the catalogue by brand', async () => {
    wrap(<GarmentPicker selectedId={null} onSelect={vi.fn()} />)

    const brands = [...new Set(products.map((p) => p.brand))]
    for (const brand of brands) {
      expect(await screen.findByText(brand)).toBeInTheDocument()
    }
  })

  it('shows what a garment is made of, not just its name', async () => {
    // The fabric decides how much room the garment needs, so it belongs on
    // the row rather than two clicks away.
    wrap(<GarmentPicker selectedId={null} onSelect={vi.fn()} />)
    // Several products share a fabric, so this asserts it is shown rather
    // than that it is unique to one row.
    const first = products[0]!
    expect(
      (await screen.findAllByText(new RegExp(first.fabric_name))).length,
    ).toBeGreaterThan(0)
  })

  it('narrows to the chosen kind by default', async () => {
    useProfile.setState({ garmentType: 'tshirt' })
    wrap(<GarmentPicker selectedId={null} onSelect={vi.fn()} />)

    await screen.findByText(products[0]!.brand)
    expect(getProducts).toHaveBeenCalledWith({ bodyType: 'male', garmentType: 'tshirt' })
  })

  it('will show everything when asked, without reopening the questions', async () => {
    const user = userEvent.setup()
    useProfile.setState({ garmentType: 'tshirt' })
    wrap(<GarmentPicker selectedId={null} onSelect={vi.fn()} />)

    await user.click(await screen.findByRole('button', { name: /your kind only/i }))
    expect(getProducts).toHaveBeenLastCalledWith({ bodyType: 'male' })
    expect(await screen.findByRole('button', { name: /all kinds/i })).toBeInTheDocument()
  })

  it('offers no filter toggle when nothing has been chosen to filter by', async () => {
    wrap(<GarmentPicker selectedId={null} onSelect={vi.fn()} />)
    await screen.findByText(products[0]!.brand)
    expect(screen.queryByRole('button', { name: /your kind only/i })).not.toBeInTheDocument()
  })

  it('reports the whole product when one is picked', async () => {
    const user = userEvent.setup()
    const onSelect = vi.fn()
    wrap(<GarmentPicker selectedId={null} onSelect={onSelect} />)

    // Three brands sell the same product names, so the row is identified by
    // its position rather than by a name that is not unique.
    const first = products[0]!
    const rows = await screen.findAllByRole('button', { name: new RegExp(first.name) })
    await user.click(rows[0]!)
    expect(onSelect).toHaveBeenCalledWith(expect.objectContaining({ id: first.id }))
  })

  it('says so when the filter leaves nothing, rather than showing a blank panel', async () => {
    getProducts.mockResolvedValue([])
    useProfile.setState({ garmentType: 'tshirt' })
    wrap(<GarmentPicker selectedId={null} onSelect={vi.fn()} />)

    expect(await screen.findByText(/nothing in the catalogue matches/i)).toBeInTheDocument()
  })

  it('says the brands are fictional and the numbers invented', async () => {
    // The catalogue is entirely synthetic. Saying so on the panel is what
    // stops a demonstration being read as a claim about real sizing.
    wrap(<GarmentPicker selectedId={null} onSelect={vi.fn()} />)
    expect(await screen.findByText(/fictional/i)).toBeInTheDocument()
    expect(screen.getByText(/demonstration data/i)).toBeInTheDocument()
  })

  it('explains itself when the catalogue cannot be reached', async () => {
    getProducts.mockRejectedValue(new Error('offline'))
    wrap(<GarmentPicker selectedId={null} onSelect={vi.fn()} />)
    expect(await screen.findByText(/could not be loaded/i)).toBeInTheDocument()
  })
})
