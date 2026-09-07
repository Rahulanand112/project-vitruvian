import type { BodySite } from '@/lib/types'

/**
 * Deterministic demonstration profiles.
 *
 * **These are not real people.** They are constructed bodies, used to show
 * that recommendations respond to proportion rather than to size alone: each
 * differs from the reference in one respect, so the effect of that one
 * difference on the recommendation is visible.
 *
 * The interesting cases are the ones where two bodies with the same chest
 * measurement get different answers, because that is precisely what a size
 * chart cannot do.
 */

export interface DemoProfile {
  id: string
  name: string
  summary: string
  /** What this profile is meant to demonstrate. */
  demonstrates: string
  heightCm: number
  measurements: Partial<Record<BodySite, number>>
}

export const DEMO_PROFILES: readonly DemoProfile[] = [
  {
    id: 'reference',
    name: 'Reference',
    summary: '175 cm, unremarkable proportions',
    demonstrates: 'The baseline every other profile is a variation on.',
    heightCm: 175,
    measurements: {
      chest_girth: 100,
      waist_girth: 88,
      hip_girth: 97,
      shoulder_width: 46,
      sleeve_length: 61,
      outseam_to_hip: 55,
      neck_girth: 39,
      upper_arm_girth: 30,
    },
  },
  {
    id: 'broad-shoulders',
    name: 'Broad shoulders',
    summary: 'Same chest, 2 cm wider across the shoulders',
    demonstrates:
      'Identical chest to the reference, but the shoulder constraint pushes the recommendation up a size - a size chart keyed on chest alone cannot see this. Chosen to sit just inside the catalogue: any wider and no size fits at all, which the system will say rather than guess.',
    heightCm: 175,
    measurements: {
      chest_girth: 100,
      waist_girth: 86,
      hip_girth: 95,
      shoulder_width: 48,
      sleeve_length: 62,
      outseam_to_hip: 55,
      neck_girth: 41,
      upper_arm_girth: 33,
    },
  },
  {
    id: 'v-taper',
    name: 'Large chest, narrow waist',
    summary: '112 cm chest over an 84 cm waist',
    demonstrates:
      'A pronounced taper. Sizes that fit the chest are loose at the waist, so the trade-off between the two shows up in the per-dimension breakdown.',
    heightCm: 178,
    measurements: {
      chest_girth: 112,
      waist_girth: 84,
      hip_girth: 97,
      shoulder_width: 50,
      sleeve_length: 63,
      outseam_to_hip: 56,
      neck_girth: 41,
      upper_arm_girth: 35,
    },
  },
  {
    id: 'long-torso',
    name: 'Long torso',
    summary: 'Same girths, 8 cm more between shoulder and hip',
    demonstrates:
      'Girths identical to the reference. Only the lengths differ, so body length and sleeve length become the deciding dimensions.',
    heightCm: 188,
    measurements: {
      chest_girth: 100,
      waist_girth: 88,
      hip_girth: 97,
      shoulder_width: 47,
      sleeve_length: 67,
      outseam_to_hip: 63,
      neck_girth: 39,
      upper_arm_girth: 30,
    },
  },
  {
    id: 'compact',
    name: 'Smaller frame',
    summary: '165 cm, 90 cm chest',
    demonstrates:
      'A smaller body throughout, to show the recommendation moving down rather than defaulting to the middle of the size run.',
    heightCm: 165,
    measurements: {
      chest_girth: 90,
      waist_girth: 78,
      hip_girth: 90,
      shoulder_width: 43,
      sleeve_length: 57,
      outseam_to_hip: 51,
      neck_girth: 36,
      upper_arm_girth: 27,
    },
  },
] as const
