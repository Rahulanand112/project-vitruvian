import { beforeEach, describe, expect, it } from 'vitest'

import { DEMO_PROFILES } from '@/store/demoProfiles'
import { startingPointFor, useProfile } from '@/store/profile'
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

describe('body type', () => {
  beforeEach(() => {
    useProfile.getState().reset()
    useProfile.setState({ bodyType: 'male' })
    useProfile.getState().reset()
  })

  it('defaults to male, so existing behaviour is unchanged', () => {
    expect(useProfile.getState().bodyType).toBe('male')
  })

  it('is carried into the analysis request', () => {
    useProfile.getState().setBodyType('female')
    expect(useProfile.getState().toInput().body_type).toBe('female')
  })

  it('never sends the user name to the backend', () => {
    useProfile.getState().setName('Rahul')
    const payload = useProfile.getState().toInput() as unknown as Record<string, unknown>
    expect(useProfile.getState().name).toBe('Rahul')
    expect(Object.keys(payload)).not.toContain('name')
    expect(JSON.stringify(payload)).not.toContain('Rahul')
  })

  it('replaces starting points when the body type changes', () => {
    const before = useProfile.getState().measurements.hip_girth?.valueCm
    useProfile.getState().setBodyType('female')
    const after = useProfile.getState().measurements.hip_girth?.valueCm
    expect(after).not.toBe(before)
  })

  it('keeps a value the user typed when the body type changes', () => {
    useProfile.getState().setMeasurement('chest_girth', 97)
    useProfile.getState().setBodyType('female')

    const chest = useProfile.getState().measurements.chest_girth
    expect(chest?.valueCm).toBe(97)
    expect(chest?.source).toBe('tape_measured')
  })

  it('drops cross-sections captured against the other body type', () => {
    useProfile.setState({
      measuredSections: [
        {
          site: 'chest_girth',
          label: 'Chest',
          height_fraction: 0.24,
          width_cm: 30,
          depth_cm: 22,
          girth_cm: 100,
          shape_coefficient: 1.0,
          source: 'measured',
        },
      ],
    })
    useProfile.getState().setBodyType('female')
    expect(useProfile.getState().measuredSections).toEqual([])
  })

  it('does nothing when set to the body type already in use', () => {
    useProfile.getState().setMeasurement('chest_girth', 97)
    const before = useProfile.getState().measurements
    useProfile.getState().setBodyType('male')
    expect(useProfile.getState().measurements).toBe(before)
  })

  it('survives a reset, because it is not a measurement', () => {
    useProfile.getState().setBodyType('female')
    useProfile.getState().reset()
    expect(useProfile.getState().bodyType).toBe('female')
    expect(useProfile.getState().heightCm).toBe(165)
  })
})

describe('startingPointFor', () => {
  it('puts the widest trunk level in a different place for each body type', () => {
    const male = startingPointFor('male', 175)
    const female = startingPointFor('female', 165)
    expect(male.chest_girth).toBeGreaterThan(male.hip_girth)
    expect(female.hip_girth).toBeGreaterThan(female.chest_girth)
  })

  it('scales linearly with the stated height', () => {
    const base = startingPointFor('male', 175)
    const tall = startingPointFor('male', 192.5) // exactly 10% taller
    expect(tall.chest_girth).toBeCloseTo(base.chest_girth * 1.1, 1)
    expect(tall.height).toBe(192.5)
  })
})

describe('changing height', () => {
  /**
   * Height is the calibration input: a photographed body is measured in pixels
   * and converted through the stated height, and a typed body starts from
   * proportions for it. So a change to it has to carry the derived values with
   * it - and must not touch the ones the user supplied, which is the half of
   * the rule that is easy to get wrong and impossible to notice afterwards.
   */

  it('scales a photo-derived estimate by the change in height', () => {
    useProfile.getState().applyCapture(captureResult()) // 178 cm, chest 101.5
    useProfile.getState().setHeight(89) // exactly half

    const chest = useProfile.getState().measurements.chest_girth
    expect(chest?.valueCm).toBeCloseTo(50.8, 1)
    expect(chest?.source).toBe('estimated')
    expect(chest?.method).toMatch(/rescaled/)
  })

  it('never alters a value the user typed', () => {
    useProfile.getState().setMeasurement('chest_girth', 104)
    useProfile.getState().setHeight(200)

    const chest = useProfile.getState().measurements.chest_girth
    expect(chest?.valueCm).toBe(104)
    expect(chest?.source).toBe('tape_measured')
    expect(chest?.method).not.toMatch(/rescaled/)
  })

  it('never alters a value the user confirmed', () => {
    const before = useProfile.getState().measurements.waist_girth!.valueCm
    useProfile.getState().confirmMeasurement('waist_girth')
    useProfile.getState().setHeight(200)

    const waist = useProfile.getState().measurements.waist_girth
    expect(waist?.valueCm).toBe(before)
    expect(waist?.source).toBe('user_confirmed')
  })

  it('recomputes an untouched starting point from the proportions, not by scaling', () => {
    // Recomputing is exact: it gives what the user would have been handed had
    // they typed the new height first. Scaling a rounded value twice would
    // drift away from that.
    useProfile.getState().setHeight(192.5)

    const expected = startingPointFor('male', 192.5)
    const chest = useProfile.getState().measurements.chest_girth
    expect(chest?.valueCm).toBe(expected.chest_girth)
    expect(chest?.method).not.toMatch(/rescaled/)
  })

  it('scales the measured cross-sections too, so the body and the figures agree', () => {
    // These feed the 3D view. Leaving them would leave the picture describing
    // the old body while the numbers beside it described the new one - the one
    // thing this project claims cannot happen.
    useProfile.getState().applyCapture(captureResult())
    const before = useProfile.getState().measuredSections[0]!.girth_cm

    useProfile.getState().setHeight(89) // half of 178

    const after = useProfile.getState().measuredSections[0]!.girth_cm
    expect(after).toBeCloseTo(before / 2, 1)
  })

  it('reports what it changed and what it left alone', () => {
    useProfile.getState().applyCapture(captureResult())
    useProfile.getState().setMeasurement('chest_girth', 104)
    useProfile.getState().setHeight(180)

    const change = useProfile.getState().heightChange
    expect(change?.fromCm).toBe(178)
    expect(change?.toCm).toBe(180)
    expect(change?.kept).toContain('chest_girth')
    expect(change?.scaled).toContain('waist_girth')
    expect(change?.scaled).not.toContain('chest_girth')
  })

  it('does nothing at all when the height has not moved', () => {
    const before = useProfile.getState().measurements
    useProfile.getState().setHeight(useProfile.getState().heightCm)

    expect(useProfile.getState().measurements).toBe(before)
    expect(useProfile.getState().heightChange).toBeNull()
  })

  it('ignores a height that is not a usable number', () => {
    const before = useProfile.getState().heightCm
    useProfile.getState().setHeight(Number.NaN)
    useProfile.getState().setHeight(0)
    useProfile.getState().setHeight(-180)

    expect(useProfile.getState().heightCm).toBe(before)
  })

  it('does not stack a rescale note on every change', () => {
    // Otherwise the method string grows a tail of every height ever tried,
    // and the row's caption becomes unreadable.
    useProfile.getState().applyCapture(captureResult())
    useProfile.getState().setHeight(180)
    useProfile.getState().setHeight(182)
    useProfile.getState().setHeight(184)

    const method = useProfile.getState().measurements.chest_girth!.method
    expect(method.match(/rescaled/g)).toHaveLength(1)
  })

  it('clears a stale note when the profile is replaced', () => {
    useProfile.getState().setHeight(180)
    expect(useProfile.getState().heightChange).not.toBeNull()

    useProfile.getState().applyCapture(captureResult())
    expect(useProfile.getState().heightChange).toBeNull()
  })

  it('rescaling twice lands where one change of the same size would', () => {
    // The composition property. Scaling is multiplicative, so two steps must
    // agree with one - otherwise the value a user ends up with depends on the
    // path they took to get there.
    useProfile.getState().applyCapture(captureResult())
    useProfile.getState().setHeight(89)
    const halved = useProfile.getState().measurements.waist_girth!.valueCm

    useProfile.getState().applyCapture(captureResult())
    useProfile.getState().setHeight(133.5) // three quarters
    useProfile.getState().setHeight(89) // then down to half overall
    const stepped = useProfile.getState().measurements.waist_girth!.valueCm

    expect(stepped).toBeCloseTo(halved, 0)
  })
})
