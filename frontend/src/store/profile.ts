import { create } from 'zustand'

import type { DemoProfile } from '@/store/demoProfiles'
import type {
  BodyProfileInput,
  Correction,
  CrossSection,
  BodySite,
  FitIntent,
  MeasurementInput,
  MeasurementResult,
  MeasurementSource,
} from '@/lib/types'

/**
 * The user's body profile, and how it got that way.
 *
 * Every measurement keeps its source. A value the user typed is
 * `tape_measured`; one they reviewed without changing becomes
 * `user_confirmed`; anything the engine produced stays `estimated`. The
 * interface reads this to badge each row, so a guess is never displayed as
 * though it were measured.
 *
 * The profile lives only in memory. Nothing is written to disk or sent
 * anywhere except the analysis request, and reloading the page discards it -
 * which is the intended behaviour for body measurements, not an oversight.
 */

export interface ProfileMeasurement {
  site: BodySite
  valueCm: number
  source: MeasurementSource
  confidence: number
  method: string
  note?: string | null
}

/** Sites the interface asks for, in the order they are shown. */
export const EDITABLE_SITES: readonly BodySite[] = [
  'chest_girth',
  'waist_girth',
  'hip_girth',
  'shoulder_width',
  'sleeve_length',
  'outseam_to_hip',
  'neck_girth',
  'upper_arm_girth',
] as const

/**
 * A starting point for someone who wants to type their measurements rather
 * than photograph themselves. Proportioned for a 175 cm adult.
 *
 * These are marked `estimated` with low confidence and the method says
 * plainly where they came from, because a starting point is not a
 * measurement. The interface shows them as unverified until the user edits
 * or confirms each one.
 */
const STARTING_POINT: Record<BodySite, number> = {
  height: 175,
  chest_girth: 100,
  waist_girth: 88,
  hip_girth: 97,
  shoulder_width: 46,
  sleeve_length: 61,
  outseam_to_hip: 55,
  neck_girth: 39,
  upper_arm_girth: 30,
  back_width: 40,
  torso_length: 45,
}

const STARTING_CONFIDENCE = 0.2
const STARTING_METHOD = 'typical proportion for the stated height, not measured'

function startingMeasurements(): Record<string, ProfileMeasurement> {
  const entries: Record<string, ProfileMeasurement> = {}
  for (const site of EDITABLE_SITES) {
    entries[site] = {
      site,
      valueCm: STARTING_POINT[site],
      source: 'estimated',
      confidence: STARTING_CONFIDENCE,
      method: STARTING_METHOD,
    }
  }
  return entries
}

interface ProfileState {
  label: string
  heightCm: number
  fitIntent: FitIntent
  measurements: Record<string, ProfileMeasurement>
  /** Present when the profile came from photographs rather than typing. */
  captureResult: MeasurementResult | null
  /** Sections a capture measured, so the 3D body keeps the real depth. */
  measuredSections: CrossSection[]

  setHeight: (cm: number) => void
  setFitIntent: (intent: FitIntent) => void
  /** Record a value the user typed. */
  setMeasurement: (site: BodySite, valueCm: number) => void
  /** Accept an estimate unchanged. */
  confirmMeasurement: (site: BodySite) => void
  /** Replace the profile with the output of a capture. */
  applyCapture: (result: MeasurementResult) => void
  /** Load a constructed demonstration body. */
  applyDemoProfile: (demo: DemoProfile) => void
  /** Adopt corrected girths from a tape calibration. */
  applyCalibration: (sections: CrossSection[], corrections: Correction[]) => void
  demoProfileId: string | null
  reset: () => void

  toInput: () => BodyProfileInput
}

export const useProfile = create<ProfileState>((set, get) => ({
  label: 'My measurements',
  heightCm: STARTING_POINT.height,
  fitIntent: 'regular',
  measurements: startingMeasurements(),
  captureResult: null,
  measuredSections: [],
  demoProfileId: null,

  setHeight: (cm) => set({ heightCm: cm }),

  setFitIntent: (intent) => set({ fitIntent: intent }),

  setMeasurement: (site, valueCm) =>
    set((state) => ({
      measurements: {
        ...state.measurements,
        [site]: {
          site,
          valueCm,
          source: 'tape_measured',
          confidence: 1,
          method: 'entered by the user',
        },
      },
    })),

  confirmMeasurement: (site) =>
    set((state) => {
      const existing = state.measurements[site]
      if (!existing) return state
      return {
        measurements: {
          ...state.measurements,
          [site]: { ...existing, source: 'user_confirmed', confidence: 1 },
        },
      }
    }),

  applyCapture: (result) =>
    set(() => {
      const measurements: Record<string, ProfileMeasurement> = {}
      for (const estimate of result.estimates) {
        if (estimate.site === 'height') continue
        measurements[estimate.site] = {
          site: estimate.site,
          valueCm: estimate.value_cm,
          source: 'estimated',
          confidence: estimate.confidence,
          method: estimate.method,
          note: estimate.note,
        }
      }
      return {
        heightCm: result.height_cm,
        measurements,
        captureResult: result,
        measuredSections: result.cross_sections,
        demoProfileId: null,
      }
    }),

  applyCalibration: (sections, corrections) =>
    set((state) => {
      const measurements = { ...state.measurements }
      for (const correction of corrections) {
        const existing = measurements[correction.site]
        if (!existing) continue
        measurements[correction.site] = {
          ...existing,
          valueCm: correction.after_cm,
          // Still an estimate - a calibrated one. Only the site the user
          // actually put a tape around is 'tape_measured', and that one is
          // set by the normal edit path.
          source: 'estimated',
          confidence: Math.min(1, existing.confidence + 0.15),
          method: `${existing.method}, calibrated against a tape measurement`,
        }
      }
      return { measurements, measuredSections: sections }
    }),

  applyDemoProfile: (demo) =>
    set(() => {
      const measurements: Record<string, ProfileMeasurement> = {}
      for (const site of EDITABLE_SITES) {
        const value = demo.measurements[site]
        if (value === undefined) continue
        measurements[site] = {
          site,
          valueCm: value,
          // Demonstration data, never dressed up as a measurement: the source
          // stays 'estimated' and the method says what it is.
          source: 'estimated',
          confidence: STARTING_CONFIDENCE,
          method: `constructed demonstration profile "${demo.name}"`,
        }
      }
      return {
        heightCm: demo.heightCm,
        measurements,
        captureResult: null,
        measuredSections: [],
        demoProfileId: demo.id,
      }
    }),

  reset: () =>
    set({
      heightCm: STARTING_POINT.height,
      fitIntent: 'regular',
      measurements: startingMeasurements(),
      captureResult: null,
      measuredSections: [],
      demoProfileId: null,
    }),

  toInput: (): BodyProfileInput => {
    const state = get()
    const measurements: MeasurementInput[] = Object.values(state.measurements).map((m) => ({
      site: m.site,
      value_cm: m.valueCm,
      source: m.source,
      confidence: m.confidence,
      method: m.method,
      note: m.note ?? null,
    }))

    return {
      label: state.label,
      height_cm: state.heightCm,
      fit_intent: state.fitIntent,
      measurements,
    }
  },
}))
