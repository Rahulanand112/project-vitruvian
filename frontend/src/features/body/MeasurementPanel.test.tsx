import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { ReactNode } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { MeasurementPanel } from '@/features/body/MeasurementPanel'
import { measurementRanges } from '@/test/fixtures'
import { useProfile } from '@/store/profile'

/**
 * The panel where a measurement is corrected.
 *
 * Two things matter here and neither is cosmetic. A number the user types
 * must never be silently altered to fit - if it cannot be used, the field
 * says why and keeps what they wrote. And a value that is merely unusual must
 * be accepted, because refusing unusual proportions would be refusing exactly
 * the people a size chart already fails.
 */

const warnings: { sites: string[]; message: string; detail: string }[] = []
/** Swapped per test, so a female table can be served without a second mock. */
let rangeTable: unknown[] | null = null

vi.mock('@/lib/api', async () => {
  const fixtures = await import('@/test/fixtures')
  return {
    getMeasurementRanges: vi.fn(async () => rangeTable ?? fixtures.measurementRanges),
    reviewProfile: vi.fn(async () => ({
      body_type: 'male',
      warnings,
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

function renderPanel() {
  return wrap(<MeasurementPanel profile={useProfile.getState().toInput()} />)
}

beforeEach(() => {
  useProfile.setState(initial, true)
  warnings.length = 0
  rangeTable = null
})

describe('editing a measurement', () => {
  it('records a typed value as something the user measured', async () => {
    const user = userEvent.setup()
    renderPanel()

    const chest = await screen.findByLabelText(/chest in centimetres/i)
    await user.clear(chest)
    await user.type(chest, '104')
    await user.tab()

    const stored = useProfile.getState().measurements.chest_girth
    expect(stored?.valueCm).toBe(104)
    expect(stored?.source).toBe('tape_measured')
  })

  it('refuses an impossible value and keeps what was typed', async () => {
    // Silently clamping would hand the user back a number they did not enter
    // and no reason for it.
    const user = userEvent.setup()
    renderPanel()

    const before = useProfile.getState().measurements.chest_girth?.valueCm
    const chest = await screen.findByLabelText(/chest in centimetres/i)
    await user.clear(chest)
    await user.type(chest, '1000')
    await user.tab()

    expect(await screen.findByRole('alert')).toHaveTextContent(/between/i)
    expect(chest).toHaveValue(1000)
    expect(useProfile.getState().measurements.chest_girth?.valueCm).toBe(before)
  })

  it('accepts an unusual value that the model would merely question', async () => {
    const user = userEvent.setup()
    renderPanel()

    const chest = await screen.findByLabelText(/chest in centimetres/i)
    await user.clear(chest)
    await user.type(chest, '145')
    await user.tab()

    expect(useProfile.getState().measurements.chest_girth?.valueCm).toBe(145)
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('takes the bounds from the server rather than its own copy', async () => {
    renderPanel()
    const chest = await screen.findByLabelText(/chest in centimetres/i)
    const bounds = measurementRanges.find((r) => r.site === 'chest_girth')!

    expect(chest).toHaveAttribute('min', String(bounds.min_cm))
    expect(chest).toHaveAttribute('max', String(bounds.max_cm))
  })

  it('lets an estimate be confirmed without retyping it', async () => {
    const user = userEvent.setup()
    renderPanel()

    const before = useProfile.getState().measurements.waist_girth!.valueCm
    const rows = await screen.findAllByRole('button', { name: 'OK' })
    await user.click(rows[1]!)

    const after = useProfile.getState().measurements.waist_girth!
    expect(after.valueCm).toBe(before)
    expect(['user_confirmed', 'tape_measured']).toContain(after.source)
  })
})

describe('changing height', () => {
  it('says what it rescaled and what it left alone', async () => {
    const user = userEvent.setup()
    renderPanel()

    useProfile.getState().setMeasurement('chest_girth', 104)
    const height = await screen.findByLabelText(/height in centimetres/i)
    await user.clear(height)
    await user.type(height, '185')
    await user.tab()

    expect(await screen.findByText(/175\s*→\s*185 cm/)).toBeInTheDocument()
    // The typed value is named as kept, not quietly left out.
    expect(screen.getByText(/left .*chest/i)).toBeInTheDocument()
  })

  it('does not alter a value the user supplied', async () => {
    const user = userEvent.setup()
    renderPanel()

    useProfile.getState().setMeasurement('chest_girth', 104)
    const height = await screen.findByLabelText(/height in centimetres/i)
    await user.clear(height)
    await user.type(height, '185')
    await user.tab()

    expect(useProfile.getState().measurements.chest_girth?.valueCm).toBe(104)
  })
})

describe('warnings from the server', () => {
  it('marks the row a warning is about', async () => {
    warnings.push({
      sites: ['chest_girth'],
      message: 'Chest of 145 cm is above the range this model was written around.',
      detail: 'Not a statement about bodies.',
    })

    renderPanel()
    expect(await screen.findByText(/above the range/i)).toBeInTheDocument()
  })

  it('shows nothing when the profile reviews clean', async () => {
    renderPanel()
    await screen.findByLabelText(/chest in centimetres/i)
    expect(screen.queryByText(/above the range/i)).not.toBeInTheDocument()
  })
})

describe('labels', () => {
  it('asks a female profile for a bust, not a chest', async () => {
    // The panel must read the label out of the response rather than keep its
    // own naming table. Serving a women's range table is the only way to tell
    // the two apart - a hard-coded map would still say "Chest" here.
    rangeTable = measurementRanges.map((range) =>
      range.site === 'chest_girth' ? { ...range, label: 'Bust' } : range,
    )
    useProfile.setState({ bodyType: 'female' })
    renderPanel()

    expect(await screen.findByLabelText('Bust in centimetres')).toBeInTheDocument()
    expect(screen.queryByLabelText('Chest in centimetres')).not.toBeInTheDocument()
  })

  it('falls back to a readable name before the bounds arrive', async () => {
    // The first render happens before the fetch resolves, and a row with no
    // label at all would be a row the user cannot identify.
    renderPanel()
    expect(await screen.findByLabelText(/chest in centimetres/i)).toBeInTheDocument()
  })
})
