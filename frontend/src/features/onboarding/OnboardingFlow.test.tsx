import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { AppRoutes } from '@/routes'
import { useProfile } from '@/store/profile'

/**
 * Onboarding, and the guard on the workspace behind it.
 *
 * Two properties matter enough to pin. The first is the privacy one: the name
 * is asked for, displayed, and must never appear in a request or in storage.
 * The second is that the guard cannot be walked around, because the workspace
 * assumes answers that would otherwise be defaults the user never saw.
 */

// The workspace mounts three.js, MediaPipe and a stack of queries. None of
// that is what these tests are about, and a WebGL context does not exist in
// jsdom, so the route renders a marker instead.
vi.mock('@/App', () => ({
  default: () => <div>workspace</div>,
}))

const initial = useProfile.getState()

function renderAt(path: string) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false, staleTime: Infinity } },
  })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}>
        <AppRoutes />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

beforeEach(() => {
  useProfile.setState(initial, true)
  vi.restoreAllMocks()
})

describe('the guard on the workspace', () => {
  it('sends an unanswered visitor to the questions', () => {
    renderAt('/app')
    expect(screen.getByText('What should I call you?')).toBeInTheDocument()
    expect(screen.queryByText('workspace')).not.toBeInTheDocument()
  })

  it('lets someone who has answered through', () => {
    useProfile.setState({ onboarded: true })
    renderAt('/app')
    expect(screen.getByText('workspace')).toBeInTheDocument()
  })

  it('treats an unknown path as a mistyped URL, not a page', () => {
    renderAt('/does-not-exist')
    expect(screen.getByText('What should I call you?')).toBeInTheDocument()
  })
})

describe('the questions', () => {
  it('will not continue past the name until there is one', async () => {
    const user = userEvent.setup()
    renderAt('/')

    await user.click(screen.getByRole('button', { name: 'Continue' }))
    expect(screen.getByRole('alert')).toHaveTextContent('Enter a name')
    expect(screen.getByText('What should I call you?')).toBeInTheDocument()

    await user.type(screen.getByLabelText('Your name'), 'Rahul')
    await user.click(screen.getByRole('button', { name: 'Continue' }))

    expect(
      screen.getByText('Which set of proportions should I measure you against?'),
    ).toBeInTheDocument()
  })

  it('keeps the answer when you go back to it', async () => {
    const user = userEvent.setup()
    renderAt('/')

    await user.type(screen.getByLabelText('Your name'), 'Rahul')
    await user.click(screen.getByRole('button', { name: 'Continue' }))
    await user.click(screen.getByRole('button', { name: 'Back' }))

    expect(screen.getByLabelText('Your name')).toHaveValue('Rahul')
  })

  it('writes each answer through to the profile as it is given', async () => {
    // Not accumulated and submitted at the end: the store already knows how
    // to rescale estimates when the height changes and what to discard when
    // the body type does, and a parallel path would have to relearn both.
    const user = userEvent.setup()
    renderAt('/')

    await user.type(screen.getByLabelText('Your name'), 'Rahul')
    expect(useProfile.getState().name).toBe('Rahul')

    await user.click(screen.getByRole('button', { name: 'Continue' }))
    await user.click(screen.getByRole('button', { name: /Women's/ }))
    expect(useProfile.getState().bodyType).toBe('female')
  })

  it('changing the body model rebuilds the body it starts you from', async () => {
    const user = userEvent.setup()
    renderAt('/')

    const maleHip = useProfile.getState().measurements.hip_girth?.valueCm
    await user.type(screen.getByLabelText('Your name'), 'Rahul')
    await user.click(screen.getByRole('button', { name: 'Continue' }))
    await user.click(screen.getByRole('button', { name: /Women's/ }))

    expect(useProfile.getState().measurements.hip_girth?.valueCm).not.toBe(maleHip)
  })
})

describe('the name', () => {
  it('never reaches the request the backend is sent', async () => {
    const user = userEvent.setup()
    renderAt('/')

    await user.type(screen.getByLabelText('Your name'), 'Rahul')

    const payload = JSON.stringify(useProfile.getState().toInput())
    expect(payload).not.toContain('Rahul')
  })

  it('is never written to browser storage', async () => {
    // Asserted on the storage APIs themselves rather than on their contents,
    // so this fails if anything starts writing there at all - including code
    // that has not been written yet.
    const local = vi.spyOn(Storage.prototype, 'setItem')
    const user = userEvent.setup()
    renderAt('/')

    await user.type(screen.getByLabelText('Your name'), 'Rahul')
    await user.click(screen.getByRole('button', { name: 'Continue' }))

    expect(local).not.toHaveBeenCalled()
    expect(window.localStorage.length).toBe(0)
    expect(window.sessionStorage.length).toBe(0)
  })
})

describe('finishing', () => {
  it('opens the workspace once every required answer is in', async () => {
    const user = userEvent.setup()
    // Start from a profile that only lacks the name, so the test exercises
    // the finish rather than retyping the whole flow.
    useProfile.setState({ garmentType: 'tshirt' })
    renderAt('/')

    await user.type(screen.getByLabelText('Your name'), 'Rahul')
    // Walk to the end rather than counting clicks, so adding a question later
    // does not silently turn this into a test of the middle of the flow.
    for (let guard = 0; guard < 12; guard++) {
      const done = screen.queryByRole('button', { name: 'Start fitting' })
      if (done) {
        await user.click(done)
        break
      }
      await user.click(screen.getByRole('button', { name: 'Continue' }))
    }

    await waitFor(() => expect(screen.getByText('workspace')).toBeInTheDocument())
    expect(useProfile.getState().onboarded).toBe(true)
  })

  it('will not finish without knowing what you are shopping for', async () => {
    // There is nothing to compute an ease target against without it, so the
    // workspace would be showing figures for a garment nobody chose.
    const user = userEvent.setup()
    renderAt('/')

    await user.type(screen.getByLabelText('Your name'), 'Rahul')
    await user.click(screen.getByRole('button', { name: 'Continue' })) // body type
    await user.click(screen.getByRole('button', { name: 'Continue' })) // height
    await user.click(screen.getByRole('button', { name: 'Continue' })) // garment
    await user.click(screen.getByRole('button', { name: 'Continue' }))

    expect(screen.getByRole('alert')).toHaveTextContent('what you are shopping for')
  })
})
