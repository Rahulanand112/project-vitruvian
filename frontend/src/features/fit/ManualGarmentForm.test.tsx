import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { useState, type ReactNode } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { TopBar } from '@/components/TopBar'
import { ManualGarmentForm } from '@/features/fit/ManualGarmentForm'
import { emptyManualGarment, type ManualGarmentState } from '@/features/fit/manualGarment'
import { useProfile } from '@/store/profile'

/**
 * The form for a garment you are holding, and the bar that says who you are.
 *
 * Both touch something the project promises. The form has to show the user
 * what their stretch answer assumed rather than choosing a number for them
 * silently; the bar renders the name, which must come from memory and go
 * nowhere else.
 */

vi.mock('@/lib/api', () => ({
  getFabricChoices: vi.fn(async () => [
    {
      value: 'no_stretch',
      label: 'No stretch',
      hint: 'Shirting cotton, linen, rigid denim.',
      stretch_pct: 0.02,
      is_knit: false,
    },
    {
      value: 'very_stretchy',
      label: 'Very stretchy',
      hint: 'Ribbed or performance knit.',
      stretch_pct: 0.25,
      is_knit: true,
    },
  ]),
}))

function wrap(ui: ReactNode) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false, staleTime: Infinity } },
  })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  )
}

const initial = useProfile.getState()

beforeEach(() => {
  useProfile.setState(initial, true)
})

/**
 * Render the form with real state, returning the latest state it produced.
 *
 * A harness component holding `useState` rather than a manual rerender: the
 * first attempt re-rendered the form on its own, which replaced the whole
 * tree and took the QueryClientProvider with it.
 */
function renderForm(start: ManualGarmentState = emptyManualGarment()) {
  const seen = { current: start }

  function Harness() {
    const [state, setState] = useState(start)
    seen.current = state
    return <ManualGarmentForm state={state} onChange={setState} />
  }

  wrap(<Harness />)
  return seen
}

describe('ManualGarmentForm', () => {
  it('asks only for measurements a size chart prints', async () => {
    renderForm()
    // Flat widths, in the order a label lists them. No girths: doubling a
    // flat width is the engine's job.
    expect(
      await screen.findByLabelText(/chest measured flat, in centimetres/i),
    ).toBeInTheDocument()
    expect(screen.getByLabelText(/shoulder measured flat/i)).toBeInTheDocument()
    expect(screen.queryByLabelText(/neck/i)).not.toBeInTheDocument()
  })

  it('records what the user types', async () => {
    const user = userEvent.setup()
    const state = renderForm()

    await user.type(await screen.findByLabelText(/chest measured flat/i), '55')
    expect(state.current.values.chest_width).toBe('55')
  })

  it('shows what the stretch answer assumed, on request', async () => {
    // The preset is a modelling assumption about a class of cloth. Choosing
    // one for the user without ever saying what it was would be the kind of
    // hidden constant this project exists to avoid.
    const user = userEvent.setup()
    renderForm()

    await user.click(await screen.findByText(/what does this assume/i))
    expect(await screen.findByText(/2% give across the fabric/i)).toBeInTheDocument()
    expect(screen.getByText(/not a measurement of your garment/i)).toBeInTheDocument()
  })

  it('offers the stretch options the server published', async () => {
    renderForm()
    expect(await screen.findByRole('button', { name: 'No stretch' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Very stretchy' })).toBeInTheDocument()
  })

  it('counts what has been filled in rather than demanding everything', async () => {
    renderForm({ ...emptyManualGarment(), values: { chest_width: '55' } })
    expect(await screen.findByText(/1 of 6 filled/i)).toBeInTheDocument()
    expect(screen.getByText(/never guessed/i)).toBeInTheDocument()
  })

  it('promises nothing is saved', async () => {
    renderForm()
    expect(await screen.findByText(/nothing you type here is saved/i)).toBeInTheDocument()
  })

  it('says to choose a garment kind first when none is set', async () => {
    renderForm()
    expect(
      await screen.findByText(/choose what you are shopping for first/i),
    ).toBeInTheDocument()
  })
})

describe('TopBar', () => {
  it('greets the user by the name held in memory', () => {
    useProfile.setState({ name: 'Priya' })
    wrap(<TopBar onChangeGarment={vi.fn()} />)
    expect(screen.getByRole('heading', { name: 'Hi Priya' })).toBeInTheDocument()
  })

  it('falls back to the product name when nobody has said who they are', () => {
    wrap(<TopBar onChangeGarment={vi.fn()} />)
    expect(screen.getByRole('heading', { name: /compatibility/i })).toBeInTheDocument()
  })

  it('summarises the choices every figure on the page depends on', () => {
    useProfile.setState({ bodyType: 'female', fitIntent: 'relaxed', garmentType: 'tshirt' })
    wrap(<TopBar onChangeGarment={vi.fn()} />)
    expect(screen.getByText(/Women's/)).toBeInTheDocument()
    expect(screen.getByText(/relaxed fit/)).toBeInTheDocument()
  })

  it('asks for a new garment without touching the profile', async () => {
    const user = userEvent.setup()
    const onChangeGarment = vi.fn()
    useProfile.setState({ name: 'Priya' })

    wrap(<TopBar onChangeGarment={onChangeGarment} />)
    await user.click(screen.getByRole('button', { name: 'Change garment' }))

    expect(onChangeGarment).toHaveBeenCalled()
    expect(useProfile.getState().name).toBe('Priya')
  })

  it('reopens the questions without discarding the answers', async () => {
    // "Edit profile" means change one answer, not start again. Discarding a
    // capture because somebody wanted to fix their height would punish them
    // for fixing it.
    const user = userEvent.setup()
    useProfile.setState({ name: 'Priya', onboarded: true, garmentType: 'tshirt' })

    wrap(<TopBar onChangeGarment={vi.fn()} />)
    await user.click(screen.getByRole('button', { name: 'Edit profile' }))

    const state = useProfile.getState()
    expect(state.onboarded).toBe(false)
    expect(state.name).toBe('Priya')
    expect(state.garmentType).toBe('tshirt')
  })
})
