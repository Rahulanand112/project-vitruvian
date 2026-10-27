import { describe, expect, it } from 'vitest'

import {
  emptyManualGarment,
  FIELDS,
  toInlineGarment,
  type ManualGarmentState,
} from '@/features/fit/manualGarment'

/**
 * Turning what someone typed off a label into a request.
 *
 * The conversion is where the decisions are: what counts as enough to score,
 * what a blank field means, and whether a sleeve is compared at all. Tested
 * apart from the form so those can be checked without rendering anything.
 */

function filled(values: Record<string, string>): ManualGarmentState {
  return { ...emptyManualGarment(), values }
}

describe('toInlineGarment', () => {
  it('refuses to build anything without a garment type', () => {
    // The ease targets depend on it, so there is nothing to score against.
    expect(toInlineGarment(filled({ chest_width: '55' }), null)).toBeNull()
  })

  it('refuses to build anything with no measurements', () => {
    // Better than sending an empty garment and collecting a 422 to say the
    // same thing more slowly.
    expect(toInlineGarment(emptyManualGarment(), 'casual_shirt')).toBeNull()
  })

  it('builds a garment from a single measurement', () => {
    // The chest alone is a real answer: the engine reports what it could not
    // compare rather than refusing to start.
    const garment = toInlineGarment(filled({ chest_width: '55' }), 'casual_shirt')
    expect(garment?.sizes).toHaveLength(1)
    expect(garment?.sizes[0]?.measurements).toEqual([
      { dimension: 'chest_width', value_cm: 55 },
    ])
  })

  it('leaves blank fields out rather than sending a zero', () => {
    // A zero would be scored as a garment with no chest. Absent means
    // "not compared", which is what the engine then reports.
    const garment = toInlineGarment(
      filled({ chest_width: '55', waist_width: '', hem_width: '   ' }),
      'tshirt',
    )
    expect(garment?.sizes[0]?.measurements.map((m) => m.dimension)).toEqual([
      'chest_width',
    ])
  })

  it('drops a value that is not a usable number', () => {
    const garment = toInlineGarment(
      filled({ chest_width: '55', waist_width: 'abc', hem_width: '-3' }),
      'tshirt',
    )
    expect(garment?.sizes[0]?.measurements).toHaveLength(1)
  })

  it('declares a short sleeve when no sleeve length was given', () => {
    // The engine skips the sleeve comparison on a short-sleeve garment. A
    // t-shirt with no sleeve figure must not be scored as a long sleeve of
    // length zero, which would read as catastrophically short.
    const withSleeve = toInlineGarment(
      filled({ chest_width: '55', sleeve_length: '62' }),
      'casual_shirt',
    )
    const without = toInlineGarment(filled({ chest_width: '55' }), 'tshirt')

    expect(withSleeve?.sleeve_style).toBe('long')
    expect(without?.sleeve_style).toBe('short')
  })

  it('falls back to readable defaults for the name and size', () => {
    const garment = toInlineGarment(
      { ...emptyManualGarment(), name: '  ', sizeLabel: '  ', values: { chest_width: '55' } },
      'tshirt',
    )
    expect(garment?.name).toBe('Your garment')
    expect(garment?.sizes[0]?.size_label).toBe('one size')
  })

  it('never claims the garment came from the catalogue', () => {
    const garment = toInlineGarment(filled({ chest_width: '55' }), 'tshirt')
    expect(garment?.brand).toBe('Not in the catalogue')
  })

  it('carries the stretch answer through', () => {
    const state = { ...filled({ chest_width: '55' }), fabric: 'very_stretchy' as const }
    expect(toInlineGarment(state, 'tshirt')?.fabric).toBe('very_stretchy')
  })

  it('only offers fields a size chart actually prints', () => {
    // No girths. Doubling a flat width is the engine's job, and asking the
    // user to do it is how half of them would get it wrong.
    const dimensions = FIELDS.map((f) => f.dimension)
    expect(dimensions).toContain('chest_width')
    expect(dimensions).not.toContain('neck_width')
    expect(new Set(dimensions).size).toBe(dimensions.length)
    for (const field of FIELDS) expect(field.hint).toBeTruthy()
  })
})
