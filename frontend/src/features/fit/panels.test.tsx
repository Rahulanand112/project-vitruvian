import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { ReactNode } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { FitPanel } from '@/features/fit/FitPanel'
import { IdealGarmentPanel } from '@/features/fit/IdealGarmentPanel'
import { SizeComparisonPanel } from '@/features/fit/SizeComparisonPanel'
import { idealGarment, recommendation } from '@/test/fixtures'
import { useProfile } from '@/store/profile'

/**
 * The panels that show the answer.
 *
 * These render against responses captured from the real engine, so what the
 * tests assert is what the server actually sends. The question each one asks
 * is the same: does the figure on screen say what the engine decided, and
 * does the panel say so in words as well as colour?
 *
 * That last part is not presentation. A verdict carried only by a colour is
 * unreadable to about one man in twelve, and this project's whole claim is
 * that it explains itself.
 */

vi.mock('@/lib/api', async () => {
  const fixtures = await import('@/test/fixtures')
  return {
    getGarmentTypes: vi.fn(async () => [
      { garment_type: 'tshirt', label: 'T-Shirt', garment_class: 'knit_top' },
      { garment_type: 'casual_shirt', label: 'Casual Shirt', garment_class: 'woven_shirt' },
    ]),
    getIdealGarment: vi.fn(async () => fixtures.idealGarment),
    getMeasurementRanges: vi.fn(async () => fixtures.measurementRanges),
    reviewProfile: vi.fn(async () => ({
      body_type: 'male',
      warnings: [],
      checked_sites: [],
    })),
  }
})

function wrap(ui: ReactNode) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false, staleTime: Infinity } },
  })
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>)
}

const initial = useProfile.getState()

beforeEach(() => {
  useProfile.setState(initial, true)
})

// ---------------------------------------------------------------------------
// FitPanel
// ---------------------------------------------------------------------------

describe('FitPanel', () => {
  const props = {
    recommendation,
    selectedSize: null,
    onSelectSize: vi.fn(),
  }

  it('leads with the size it recommends', () => {
    wrap(<FitPanel {...props} />)
    const size = recommendation.recommended_size!
    expect(screen.getAllByText(new RegExp(size)).length).toBeGreaterThan(0)
  })

  it('states the verdict in words, not only in colour', () => {
    // About one man in twelve cannot read a red/green distinction. The
    // verdict has to survive the colour being removed.
    wrap(<FitPanel {...props} />)
    const verdict = recommendation.best_result!.verdict
    expect(screen.getAllByText(new RegExp(verdict, 'i')).length).toBeGreaterThan(0)
  })

  it('shows every dimension the engine actually scored', () => {
    wrap(<FitPanel {...props} />)
    for (const dimension of recommendation.best_result!.dimensions) {
      expect(
        screen.getAllByText(new RegExp(dimension.label, 'i')).length,
        `${dimension.label} is scored but not shown`,
      ).toBeGreaterThan(0)
    }
  })

  it('says why a dimension was skipped rather than hiding it', () => {
    // "We did not compare this" and "this fits" are different answers, and
    // dropping the row silently turns the first into the second.
    const skipped = recommendation.best_result!.skipped
    if (skipped.length === 0) return
    wrap(<FitPanel {...props} />)
    expect(
      screen.getAllByText(new RegExp(skipped[0]!.reason.slice(0, 25), 'i')).length,
    ).toBeGreaterThan(0)
  })

  it('offers every analysed size, not just the winner', () => {
    wrap(<FitPanel {...props} />)
    for (const result of recommendation.all_results) {
      expect(
        screen.getAllByRole('button', { name: new RegExp(result.size_label) }).length,
      ).toBeGreaterThan(0)
    }
  })

  it('reports the size the user asked for when they pick one', async () => {
    const other = recommendation.all_results.find(
      (r) => r.size_label !== recommendation.recommended_size,
    )!
    const onSelectSize = vi.fn()
    const user = userEvent.setup()

    wrap(<FitPanel {...props} onSelectSize={onSelectSize} />)
    await user.click(
      screen.getAllByRole('button', { name: new RegExp(other.size_label) })[0]!,
    )
    expect(onSelectSize).toHaveBeenCalledWith(other.size_label)
  })

  it('never claims an accuracy', () => {
    const { container } = wrap(<FitPanel {...props} />)
    expect(container.textContent?.toLowerCase()).not.toMatch(/\baccurac/)
  })
})

// ---------------------------------------------------------------------------
// SizeComparisonPanel
// ---------------------------------------------------------------------------

describe('SizeComparisonPanel', () => {
  it('lays every size against every dimension', () => {
    wrap(
      <SizeComparisonPanel
        recommendation={recommendation}
        selectedSize={null}
        onSelectSize={vi.fn()}
      />,
    )
    const table = screen.getByRole('table')
    for (const result of recommendation.all_results) {
      expect(within(table).getAllByText(new RegExp(result.size_label)).length)
        .toBeGreaterThan(0)
    }
  })

  it('marks which size is the recommendation', () => {
    wrap(
      <SizeComparisonPanel
        recommendation={recommendation}
        selectedSize={null}
        onSelectSize={vi.fn()}
      />,
    )
    expect(screen.getAllByText(/best/i).length).toBeGreaterThan(0)
  })
})

// ---------------------------------------------------------------------------
// IdealGarmentPanel
// ---------------------------------------------------------------------------

describe('IdealGarmentPanel', () => {
  const profile = () => useProfile.getState().toInput()

  it('names the fit the targets were computed for', async () => {
    useProfile.setState({ fitIntent: 'relaxed', garmentType: 'tshirt' })
    wrap(<IdealGarmentPanel profile={profile()} />)
    expect(await screen.findByText(/relaxed fit/i)).toBeInTheDocument()
  })

  it('shows the flat measurement a size chart prints, with its derivation', async () => {
    useProfile.setState({ garmentType: 'tshirt' })
    wrap(<IdealGarmentPanel profile={profile()} />)

    const chest = idealGarment.targets.targets.find(
      (t) => t.dimension === 'chest_width',
    )!
    // The range itself.
    expect(
      await screen.findByText(
        new RegExp(`${chest.flat_min_cm.toFixed(1)}.{1,3}${chest.flat_max_cm.toFixed(1)}`),
      ),
    ).toBeInTheDocument()
    // And the body measurement it came from, so the user can check it.
    expect(
      screen.getByText(new RegExp(chest.body_value_cm.toFixed(1))),
    ).toBeInTheDocument()
  })

  it('says a girth was halved, since that is the step people get wrong', async () => {
    useProfile.setState({ garmentType: 'tshirt' })
    wrap(<IdealGarmentPanel profile={profile()} />)
    expect(
      (await screen.findAllByText(/halved for a flat measurement/i)).length,
    ).toBeGreaterThan(0)
  })

  it('carries the note about stretch not being added', async () => {
    useProfile.setState({ garmentType: 'tshirt' })
    wrap(<IdealGarmentPanel profile={profile()} />)
    expect(await screen.findByText(/stretch is not added/i)).toBeInTheDocument()
  })
})
