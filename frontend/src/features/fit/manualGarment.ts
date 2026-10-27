import type {
  FabricChoice,
  GarmentDimension,
  InlineGarmentInput,
  InlineSize,
} from '@/lib/types'

/**
 * The shape of the type-it-in form, and how it becomes a request.
 *
 * Kept apart from the component so the conversion can be tested without
 * rendering anything - it is the part with the decisions in it.
 */

/** The dimensions a size chart actually publishes, in a familiar order. */
export const FIELDS: { dimension: GarmentDimension; label: string; hint: string }[] = [
  { dimension: 'chest_width', label: 'Chest', hint: 'pit to pit, lying flat' },
  { dimension: 'waist_width', label: 'Waist', hint: 'narrowest point, flat' },
  { dimension: 'hem_width', label: 'Hem', hint: 'bottom opening, flat' },
  { dimension: 'shoulder_width', label: 'Shoulder', hint: 'seam point to seam point' },
  { dimension: 'sleeve_length', label: 'Sleeve', hint: 'shoulder seam to cuff' },
  { dimension: 'body_length', label: 'Length', hint: 'high shoulder point to hem' },
]

export interface ManualGarmentState {
  name: string
  sizeLabel: string
  fabric: FabricChoice
  values: Partial<Record<GarmentDimension, string>>
}

export const emptyManualGarment = (): ManualGarmentState => ({
  name: '',
  sizeLabel: 'M',
  fabric: 'no_stretch',
  values: {},
})

/**
 * Turn the form into a request, or say why it cannot be turned into one yet.
 *
 * Returns null rather than a partial garment: the engine refuses a garment
 * with nothing comparable on it, and letting one through to collect a 422
 * would be a worse way of saying the same thing.
 */
export function toInlineGarment(
  state: ManualGarmentState,
  garmentType: string | null,
): InlineGarmentInput | null {
  if (!garmentType) return null

  const measurements = FIELDS.flatMap((field) => {
    const raw = state.values[field.dimension]
    if (raw === undefined || raw.trim() === '') return []
    const value = Number.parseFloat(raw)
    if (!Number.isFinite(value) || value <= 0) return []
    return [{ dimension: field.dimension, value_cm: value }]
  })

  if (measurements.length === 0) return null

  const size: InlineSize = {
    size_label: state.sizeLabel.trim() || 'one size',
    measurements,
  }

  return {
    name: state.name.trim() || 'Your garment',
    brand: 'Not in the catalogue',
    garment_type: garmentType as InlineGarmentInput['garment_type'],
    // A short sleeve would make the engine skip the sleeve comparison, and
    // the form offers a sleeve field, so the two have to agree.
    sleeve_style: state.values.sleeve_length ? 'long' : 'short',
    fabric: state.fabric,
    sizes: [size],
  }
}
