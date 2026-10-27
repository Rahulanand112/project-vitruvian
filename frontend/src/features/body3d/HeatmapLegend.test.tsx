import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { HeatmapLegend } from '@/features/body3d/HeatmapLegend'
import { fitStateLabel, FIT_LEGEND } from '@/features/body3d/surfaceGeometry'
import { heatmap } from '@/test/fixtures'

/**
 * The key to the colours on the 3D body.
 *
 * Release 2 fixed the heatmap by colouring each level against the band the
 * engine scored it with. That fix is only worth having if the reader can tell
 * which colour means what - and can tell without relying on the colour, since
 * a verdict carried only by hue is unreadable to a sizeable minority of
 * people and invisible in a printed report.
 */

describe('HeatmapLegend', () => {
  it('renders nothing when there is no garment on the body', () => {
    const { container } = render(<HeatmapLegend heatmap={null} />)
    expect(container).toBeEmptyDOMElement()
  })

  it('captions every colour it uses', () => {
    render(<HeatmapLegend heatmap={heatmap} />)
    for (const entry of FIT_LEGEND) {
      expect(
        screen.getAllByText(entry.label).length,
        `${entry.state} has a colour but no caption`,
      ).toBeGreaterThan(0)
    }
  })

  it('names each measured level and its verdict in words', () => {
    render(<HeatmapLegend heatmap={heatmap} />)
    const scored = heatmap.rings.filter((ring) => ring.site !== null)
    expect(scored.length).toBeGreaterThan(0)

    for (const ring of scored) {
      expect(screen.getAllByText(ring.label).length).toBeGreaterThan(0)
      expect(
        screen.getAllByText(fitStateLabel(ring.dominant_state)).length,
      ).toBeGreaterThan(0)
    }
  })

  it('prints the room each level has against its target', () => {
    render(<HeatmapLegend heatmap={heatmap} />)
    const chest = heatmap.rings.find((ring) => ring.label === 'Chest')!

    // Two levels can legitimately have the same ease, so this asserts the
    // figure is shown rather than that it is unique.
    const ease = `${chest.ring_ease_cm >= 0 ? '+' : ''}${chest.ring_ease_cm.toFixed(1)} cm`
    expect(screen.getAllByText(ease).length).toBeGreaterThan(0)
    expect(
      screen.getAllByText(
        new RegExp(`${chest.ideal_min_cm}.{1,3}${chest.ideal_max_cm}`),
      ).length,
    ).toBeGreaterThan(0)
  })

  it('lists only the levels the engine actually scored', () => {
    // The derived rings between them are coloured and carry their governing
    // level's band, but listing them would imply something was measured there.
    render(<HeatmapLegend heatmap={heatmap} />)
    const derived = heatmap.rings.filter((ring) => ring.site === null)
    expect(derived.length).toBeGreaterThan(0)

    for (const ring of derived) {
      if (heatmap.rings.some((r) => r.site !== null && r.label === ring.label)) continue
      expect(screen.queryByText(ring.label)).not.toBeInTheDocument()
    }
  })

  it('says the colours come from the same bands as the recommendation', () => {
    render(<HeatmapLegend heatmap={heatmap} />)
    expect(screen.getByText(/cannot disagree/i)).toBeInTheDocument()
  })
})
