import { create } from 'zustand'

import type { DemoProfile } from '@/store/demoProfiles'
import type {
  BodyProfileInput,
  BodyType,
  GarmentRegion,
  GarmentType,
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

/**
 * Sites the interface asks for, grouped by the half of the body they describe.
 *
 * Grouped rather than listed flat because the question "what are you shopping
 * for" already answers which half matters: somebody buying jeans does not
 * need to be walked through their sleeve length to get there, and somebody
 * buying a shirt should not be asked for an inseam before seeing a verdict.
 * Both groups stay available - a body has both halves whatever is in the
 * basket - but the relevant one leads.
 */
export const UPPER_BODY_SITES: readonly BodySite[] = [
  'chest_girth',
  'waist_girth',
  'hip_girth',
  'shoulder_width',
  'sleeve_length',
  'outseam_to_hip',
  'neck_girth',
  'upper_arm_girth',
] as const

export const LOWER_BODY_SITES: readonly BodySite[] = [
  'waist_girth',
  'hip_girth',
  'thigh_girth',
  'knee_girth',
  'ankle_girth',
  'inseam',
  'rise',
] as const

/** Every site the user may enter, each appearing once. */
export const EDITABLE_SITES: readonly BodySite[] = [
  ...UPPER_BODY_SITES,
  ...LOWER_BODY_SITES.filter((site) => !UPPER_BODY_SITES.includes(site)),
] as const

/** The sites that matter most for what the user said they are shopping for. */
export function sitesForRegion(region: 'upper' | 'lower'): readonly BodySite[] {
  return region === 'lower' ? LOWER_BODY_SITES : UPPER_BODY_SITES
}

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
  // Derived from the same reference body the fit tests use: an 88 cm waist
  // over a 98 cm seat gives a 57 cm thigh, and so on down the leg.
  thigh_girth: 57,
  knee_girth: 39,
  ankle_girth: 24,
  inseam: 78,
  rise: 27,
}

/**
 * The same starting point for a female body, proportioned for 165 cm.
 *
 * Note the hip exceeds the bust, which the male figures never do - that
 * relationship is the structural difference between the two, and starting a
 * female profile from male proportions would put the widest trunk level in
 * the wrong place before the user had typed anything.
 */
const FEMALE_STARTING_POINT: Record<BodySite, number> = {
  height: 165,
  chest_girth: 90,
  waist_girth: 72,
  hip_girth: 98,
  shoulder_width: 39,
  sleeve_length: 57,
  outseam_to_hip: 52,
  neck_girth: 33,
  upper_arm_girth: 27,
  back_width: 35,
  torso_length: 40,
  // A 72 cm waist over a 98 cm seat - the far larger waist-to-seat
  // difference that a women's trouser is drafted around.
  thigh_girth: 58,
  knee_girth: 39,
  ankle_girth: 23,
  inseam: 74,
  rise: 26,
}

const STARTING_POINTS: Record<BodyType, Record<BodySite, number>> = {
  male: STARTING_POINT,
  female: FEMALE_STARTING_POINT,
}

/**
 * Starting-point measurements scaled to a stated height.
 *
 * The reference figures describe one height, so every length and girth is
 * scaled linearly from it. That is a crude model of how bodies vary - real
 * people are not uniformly scaled copies of each other - which is exactly why
 * these are marked `estimated` at low confidence and the method says plainly
 * that they were not measured.
 */
export function startingPointFor(bodyType: BodyType, heightCm: number): Record<BodySite, number> {
  const base = STARTING_POINTS[bodyType]
  const factor = heightCm / base.height
  const scaled = {} as Record<BodySite, number>
  for (const [site, value] of Object.entries(base) as [BodySite, number][]) {
    scaled[site] = site === 'height' ? heightCm : Math.round(value * factor * 10) / 10
  }
  return scaled
}

const LOWER_BODY_GARMENTS: ReadonlySet<string> = new Set([
  'trousers',
  'jeans',
  'shorts',
  'joggers',
])

/**
 * Which half of the body a garment type covers.
 *
 * A short list of constants rather than a fetch: the alternative is a request
 * before the form can decide which fields to show, and the answer cannot
 * change without a code change on both sides anyway. The server remains the
 * authority - it refuses a dimension the class does not score - so the worst
 * a stale copy here could do is show a field that is then reported as not
 * compared.
 */
export function regionOfGarmentType(garmentType: GarmentType | null): GarmentRegion {
  return garmentType && LOWER_BODY_GARMENTS.has(garmentType) ? 'lower' : 'upper'
}

const STARTING_CONFIDENCE = 0.2
const STARTING_METHOD = 'typical proportion for the stated height, not measured'

/**
 * Appended once to the method of any estimate a height change has rescaled.
 *
 * Deliberately carries no figure. Embedding the old height would be accurate
 * for exactly one change and misleading after the second, and the marker has
 * to be idempotent or a method string grows a tail of every height the user
 * ever tried.
 */
const RESCALE_NOTE = ', rescaled for your height'

function round1(value: number): number {
  return Math.round(value * 10) / 10
}

function withRescaleNote(method: string): string {
  return method.includes(RESCALE_NOTE) ? method : method + RESCALE_NOTE
}

/** What a height change did to each measurement, for the inline note. */
export interface HeightChange {
  fromCm: number
  toCm: number
  /** Estimates from a capture or a demo body, scaled by the height ratio. */
  scaled: BodySite[]
  /** Untouched starting points, rebuilt from this body type's proportions. */
  recomputed: BodySite[]
  /** Values the user typed or confirmed. Never altered. */
  kept: BodySite[]
}

function startingMeasurements(
  bodyType: BodyType = 'male',
  heightCm?: number,
): Record<string, ProfileMeasurement> {
  const values = startingPointFor(bodyType, heightCm ?? STARTING_POINTS[bodyType].height)
  const entries: Record<string, ProfileMeasurement> = {}
  for (const site of EDITABLE_SITES) {
    entries[site] = {
      site,
      valueCm: values[site],
      source: 'estimated',
      confidence: STARTING_CONFIDENCE,
      method: STARTING_METHOD,
    }
  }
  return entries
}

interface ProfileState {
  label: string
  /** The user's name. Client-only: never sent to the backend or persisted. */
  name: string
  heightCm: number
  bodyType: BodyType
  fitIntent: FitIntent
  measurements: Record<string, ProfileMeasurement>
  /** Present when the profile came from photographs rather than typing. */
  captureResult: MeasurementResult | null
  /** Sections a capture measured, so the 3D body keeps the real depth. */
  measuredSections: CrossSection[]
  /** What the last height change did, or null if none has happened. */
  heightChange: HeightChange | null

  /**
   * What the user said they are shopping for.
   *
   * Chosen during onboarding and kept, because it decides which ease targets
   * every figure on the page is measured against - a shirt and a t-shirt on
   * the same body want measurements four centimetres apart. Null until asked.
   */
  garmentType: GarmentType | null

  /**
   * Which half of the body the chosen garment covers.
   *
   * Derived rather than stored, so it cannot drift from the garment type it
   * describes. Defaults to the upper body before anything is chosen, which
   * is what the measurement panel showed before trousers existed.
   */
  garmentRegion: GarmentRegion

  /**
   * Whether the user has been through onboarding in this session.
   *
   * In memory only, like everything else here. A reload starts again, which
   * is the honest consequence of keeping a name and a set of body
   * measurements off the disk: there is nowhere to remember it that would not
   * also be somewhere to leak it.
   */
  onboarded: boolean

  setName: (name: string) => void
  /** Change the height, rescaling everything that was derived from it. */
  setHeight: (cm: number) => void
  /** Dismiss the note describing the last height change. */
  clearHeightChange: () => void
  /** Switch body type, resetting any measurement the user has not supplied. */
  setBodyType: (bodyType: BodyType) => void
  setFitIntent: (intent: FitIntent) => void
  setGarmentType: (garmentType: GarmentType | null) => void
  /** Mark onboarding finished, so the workspace will open. */
  completeOnboarding: () => void
  /** Return to onboarding without discarding anything already entered. */
  reopenOnboarding: () => void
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
  name: '',
  heightCm: STARTING_POINT.height,
  bodyType: 'male',
  fitIntent: 'regular',
  measurements: startingMeasurements(),
  captureResult: null,
  measuredSections: [],
  heightChange: null,
  garmentType: null,
  garmentRegion: 'upper',
  onboarded: false,
  demoProfileId: null,

  setName: (name) => set({ name }),

  /**
   * Height drives everything that was derived from it.
   *
   * It is the calibration input: a photographed body is measured in pixels and
   * converted to centimetres through the stated height, and a typed body with
   * no capture starts from proportions for that height. So changing it has to
   * carry the derived values with it, or the profile ends up describing a
   * person of one height with the girths of another.
   *
   * Three cases, and the distinction between them is the point:
   *
   * - **Estimates from a capture or a demo body** are scaled by
   *   `new / old`. They were produced by a linear calibration against the old
   *   height, so this is the same arithmetic run again with a corrected
   *   constant rather than a fresh guess.
   * - **Starting points the user never edited** are recomputed from this body
   *   type's proportions. Scaling them would also work, but recomputing is
   *   exact: it is what the user would have been given had they typed the new
   *   height first.
   * - **Values the user typed or confirmed** are never touched. Someone who
   *   put a tape around their chest has told us something no proportional
   *   model can improve on, and silently moving that number would destroy the
   *   only measurement in the profile that is actually a measurement.
   *
   * The measured cross-sections are scaled too. They feed the 3D body, so
   * leaving them would leave the picture describing the old body while the
   * figures beside it described the new one.
   */
  setHeight: (cm) =>
    set((state) => {
      if (!Number.isFinite(cm) || cm <= 0 || cm === state.heightCm) return {}

      const factor = cm / state.heightCm
      const fresh = startingPointFor(state.bodyType, cm)

      const measurements: Record<string, ProfileMeasurement> = {}
      const scaled: BodySite[] = []
      const recomputed: BodySite[] = []
      const kept: BodySite[] = []

      for (const [key, m] of Object.entries(state.measurements)) {
        if (m.source !== 'estimated') {
          measurements[key] = m
          kept.push(m.site)
        } else if (m.method === STARTING_METHOD) {
          measurements[key] = { ...m, valueCm: fresh[m.site] ?? round1(m.valueCm * factor) }
          recomputed.push(m.site)
        } else {
          measurements[key] = {
            ...m,
            valueCm: round1(m.valueCm * factor),
            method: withRescaleNote(m.method),
          }
          scaled.push(m.site)
        }
      }

      return {
        heightCm: cm,
        measurements,
        measuredSections: state.measuredSections.map((section) => ({
          ...section,
          width_cm: round1(section.width_cm * factor),
          depth_cm: round1(section.depth_cm * factor),
          girth_cm: round1(section.girth_cm * factor),
        })),
        heightChange: {
          fromCm: state.heightCm,
          toCm: cm,
          scaled,
          recomputed,
          kept,
        },
      }
    }),

  clearHeightChange: () => set({ heightChange: null }),

  setBodyType: (bodyType) =>
    set((state) => {
      if (bodyType === state.bodyType) return {}
      // Values the user supplied are theirs and survive the switch; starting
      // points belong to the old body type's proportions and must not.
      const kept: Record<string, ProfileMeasurement> = {}
      for (const [site, m] of Object.entries(state.measurements)) {
        if (m.source === 'tape_measured' || m.source === 'user_confirmed') kept[site] = m
      }
      const fresh = startingMeasurements(bodyType, state.heightCm)
      return {
        bodyType,
        measurements: { ...fresh, ...kept },
        // A capture was taken against the other body type's levels, so its
        // cross-sections no longer describe this body.
        measuredSections: [],
        // The note would be describing measurements that no longer exist.
        heightChange: null,
        // Garment types are offered per body type, and the API refuses a
        // mismatch. Clearing it is better than carrying a choice that is
        // about to be rejected.
        garmentType: null,
        garmentRegion: 'upper' as const,
      }
    }),

  setFitIntent: (intent) => set({ fitIntent: intent }),

  setGarmentType: (garmentType) =>
    set({ garmentType, garmentRegion: regionOfGarmentType(garmentType) }),

  completeOnboarding: () => set({ onboarded: true }),

  reopenOnboarding: () => set({ onboarded: false }),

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
        heightChange: null,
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
        heightChange: null,
        demoProfileId: demo.id,
      }
    }),

  reset: () =>
    set((state) => ({
      // The body type survives a reset: it is an answer about the person, not
      // a measurement, and clearing it would silently rebuild a female
      // profile from male proportions.
      heightCm: STARTING_POINTS[state.bodyType].height,
      fitIntent: 'regular',
      measurements: startingMeasurements(state.bodyType),
      captureResult: null,
      measuredSections: [],
      heightChange: null,
      demoProfileId: null,
    })),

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
      body_type: state.bodyType,
      fit_intent: state.fitIntent,
      measurements,
    }
    // `name` is deliberately absent: it is the user's, it is not a
    // measurement, and the backend has no field that could receive it.
  },
}))
