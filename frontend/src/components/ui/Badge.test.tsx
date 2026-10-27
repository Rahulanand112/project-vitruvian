import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { Badge, ProvenanceBadge, SourceBadge } from '@/components/ui/Badge'
import type { GarmentProvenance, MeasurementSource } from '@/lib/types'

/**
 * How provenance reaches the screen.
 *
 * These are small components doing the load-bearing work of this project's
 * honesty claim: every number carries where it came from, and the badge is
 * where the user sees it. A measurement shown without its source is a
 * measurement claiming more than it has.
 */

const SOURCES: MeasurementSource[] = ['estimated', 'user_confirmed', 'tape_measured']
const PROVENANCES: GarmentProvenance[] = [
  'physically_measured',
  'official_size_chart',
  'user_entered',
  'synthetic_demo',
]

describe('SourceBadge', () => {
  it.each(SOURCES)('labels a %s measurement in words', (source) => {
    render(<SourceBadge source={source} />)
    const badge = screen.getByText(/.+/)
    expect(badge.textContent?.trim()).not.toBe('')
  })

  it('distinguishes a guess from a tape measurement', () => {
    // These two must never read the same. One is the engine's estimate; the
    // other is something the user put a tape around.
    const { unmount } = render(<SourceBadge source="estimated" />)
    const estimated = screen.getByText(/.+/).textContent
    unmount()

    render(<SourceBadge source="tape_measured" />)
    expect(screen.getByText(/.+/).textContent).not.toBe(estimated)
  })

  it('explains itself on hover rather than relying on one word', () => {
    render(<SourceBadge source="estimated" />)
    expect(screen.getByTitle(/.+/)).toBeInTheDocument()
  })
})

describe('ProvenanceBadge', () => {
  it.each(PROVENANCES)('labels %s garment data in words', (provenance) => {
    render(<ProvenanceBadge provenance={provenance} />)
    expect(screen.getByText(/.+/).textContent?.trim()).not.toBe('')
  })

  it('never lets demonstration data read as a real measurement', () => {
    // The whole catalogue is synthetic, so this badge is what stops the demo
    // looking like evidence.
    const { unmount } = render(<ProvenanceBadge provenance="synthetic_demo" />)
    const demo = screen.getByText(/.+/).textContent
    const demoTitle = screen.getByTitle(/.+/).getAttribute('title')
    unmount()

    render(<ProvenanceBadge provenance="physically_measured" />)
    expect(screen.getByText(/.+/).textContent).not.toBe(demo)
    expect(screen.getByTitle(/.+/).getAttribute('title')).not.toBe(demoTitle)
  })
})

describe('Badge', () => {
  it('renders what it is given', () => {
    render(<Badge>anything</Badge>)
    expect(screen.getByText('anything')).toBeInTheDocument()
  })

  it('carries a title through when one is supplied', () => {
    render(<Badge title="why this says what it says">label</Badge>)
    expect(screen.getByTitle('why this says what it says')).toBeInTheDocument()
  })
})
