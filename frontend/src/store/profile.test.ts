import { beforeEach, describe, expect, it } from 'vitest'

import { DEMO_PROFILES } from '@/store/demoProfiles'
import { useProfile } from '@/store/profile'
import type { CrossSection, MeasurementResult } from '@/lib/types'

/**
 * The profile store.
 *
 * This holds body measurements, which are personal data, and it decides what
 * the rest of the application believes about the wearer. The properties worth
 * holding are about honesty rather than mechanics: a value must carry where it
 * came from, and switching context must not leave measured geometry behind
 * describing a body nobody is looking at.
 */

const initial = useProfile.getState()

beforeEach(() => {
  useProfile.setState(initial, true)
})

function section(site: string, girth: number): CrossSection {
  return {
    site: site as CrossSection['site'],
    label: site,
    height_fraction: 0.24,
    width_cm: girth / 3,
    depth_cm: girth / 4,
    girth_cm: girth,
    source: 'measured',
    shape_coefficient: 1.0,
  }
}

function captureResult(): MeasurementResult {
  return {
    height_cm: 178,
    centimetres_per_pixel: 0.19,
    side_view_used: true,
    estimates: [
      {
        site: 'chest_girth',
        value_cm: 101.5,
        confidence: 0.82,
        method: 'silhouette width and depth',
        note: null,
      },
      {
        site: 'waist_girth',
        value_cm: 87,
        confidence: 0.8,
        method: 'silhouette width and depth',
        note: null,
      },
    ],
    cross_sections: [section('chest_girth', 101.5), section('waist_girth', 87)],
    quality: { overall: 0.9, components: [], warnings: [] },
  } as unknown as MeasurementResult
}

describe('profile store', () => {
  it('starts from stated proportions, marked as estimated rather than measured', () => {
    const state = useProfile.getState()
    expect(state.measuredSections).toEqual([])

    const chest = state.measurements.chest_girth
    expect(chest?.source).toBe('estimated')
    expect(chest?.confidence).toBeLessThan(0.5)
    expect(chest?.method).toMatch(/not measured/)
  })

  it('a typed value is recorded as tape-measured', () => {
    // The store reads a typed number as "I put a tape around this", which is
    // what the capture panel asks for. It is the highest-provenance source a
    // body measurement can have here, and it outranks any estimate.
    useProfile.getState().setMeasurement('chest_girth', 104)

    const chest = useProfile.getState().measurements.chest_girth
    expect(chest?.valueCm).toBe(104)
    expect(chest?.source).toBe('tape_measured')
    expect(chest?.confidence).toBeGreaterThan(0.5)
  })

  it('a capture keeps the cross-sections it measured', () => {
    useProfile.getState().applyCapture(captureResult())

    const state = useProfile.getState()
    expect(state.heightCm).toBe(178)
    expect(state.measuredSections).toHaveLength(2)
    expect(state.measurements.chest_girth?.valueCm).toBeCloseTo(101.5)
    expect(state.measurements.chest_girth?.source).toBe('estimated')
  })

  it('a capture clears whichever demo profile was showing', () => {
    useProfile.getState().applyDemoProfile(DEMO_PROFILES[0]!)
    expect(useProfile.getState().demoProfileId).toBe(DEMO_PROFILES[0]!.id)

    useProfile.getState().applyCapture(captureResult())
    expect(useProfile.getState().demoProfileId).toBeNull()
  })

  it('switching to a demo profile drops the measured sections', () => {
    // Otherwise the 3D body keeps the depth of a capture that no longer
    // describes the profile on screen - a body nobody is looking at.
    useProfile.getState().applyCapture(captureResult())
    expect(useProfile.getState().measuredSections).toHaveLength(2)

    useProfile.getState().applyDemoProfile(DEMO_PROFILES[0]!)
    expect(useProfile.getState().measuredSections).toEqual([])
    expect(useProfile.getState().captureResult).toBeNull()
  })

  it('a demo profile never claims to be a measurement', () => {
    useProfile.getState().applyDemoProfile(DEMO_PROFILES[0]!)

    for (const measurement of Object.values(useProfile.getState().measurements)) {
      expect(measurement.source).toBe('estimated')
      expect(measurement.method).toMatch(/demonstration/)
    }
  })

  it('calibration raises confidence without claiming the value was taped', () => {
    const before = useProfile.getState().measurements.chest_girth!
    useProfile.getState().applyCalibration(
      [section('chest_girth', 104)],
      [{ site: 'chest_girth', before_cm: 100, after_cm: 104 } as never],
    )

    const after = useProfile.getState().measurements.chest_girth!
    expect(after.valueCm).toBe(104)
    expect(after.confidence).toBeGreaterThan(before.confidence)
    expect(after.source).toBe('estimated')
    expect(after.method).toMatch(/calibrated/)
  })

  it('changing fit intent leaves every measurement alone', () => {
    useProfile.getState().setMeasurement('chest_girth', 104)
    useProfile.getState().setFitIntent('slim')

    expect(useProfile.getState().fitIntent).toBe('slim')
    expect(useProfile.getState().measurements.chest_girth?.valueCm).toBe(104)
  })

  it('corrections to different sites do not disturb each other', () => {
    useProfile.getState().setMeasurement('chest_girth', 104)
    useProfile.getState().setMeasurement('waist_girth', 90)

    const { measurements } = useProfile.getState()
    expect(measurements.chest_girth?.valueCm).toBe(104)
    expect(measurements.waist_girth?.valueCm).toBe(90)
  })

  it('the request it builds carries every measurement with its provenance', () => {
    useProfile.getState().setMeasurement('chest_girth', 104)
    const input = useProfile.getState().toInput()

    expect(input.height_cm).toBe(useProfile.getState().heightCm)
    const chest = input.measurements.find((m) => m.site === 'chest_girth')
    expect(chest?.value_cm).toBe(104)
    expect(chest?.source).toBe('tape_measured')
    expect(chest?.method).toBeTruthy()
  })

  it('reset returns the store to its starting point', () => {
    useProfile.getState().applyCapture(captureResult())
    useProfile.getState().reset()

    const state = useProfile.getState()
    expect(state.measuredSections).toEqual([])
    expect(state.captureResult).toBeNull()
    expect(state.demoProfileId).toBeNull()
    expect(state.measurements.chest_girth?.source).toBe('estimated')
  })
})
