/**
 * Typed HTTP client for the Vitruvian backend.
 *
 * In development the Vite dev server proxies `/api` to FastAPI, so the
 * default base URL is empty (same origin). Set VITE_API_BASE_URL to point
 * at a backend on another host.
 */

import type * as T from '@/lib/types'

const BASE_URL: string = import.meta.env['VITE_API_BASE_URL'] ?? ''

/** An error carrying the HTTP status so callers can branch on it. */
export class ApiError extends Error {
  readonly status: number
  readonly detail: string

  constructor(status: number, detail: string) {
    super(`API ${status}: ${detail}`)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

/** Thrown when the backend cannot be reached at all (server down, DNS, offline). */
export class ApiUnreachableError extends Error {
  constructor(cause: unknown) {
    super('Could not reach the Vitruvian backend.')
    this.name = 'ApiUnreachableError'
    this.cause = cause
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${BASE_URL}/api${path}`, {
      headers: { 'Content-Type': 'application/json' },
      ...init,
    })
  } catch (cause) {
    throw new ApiUnreachableError(cause)
  }

  if (!response.ok) {
    // FastAPI returns {"detail": ...}; fall back to the status text.
    let detail = response.statusText
    try {
      const body: unknown = await response.json()
      if (body && typeof body === 'object' && 'detail' in body) {
        detail = String((body as { detail: unknown }).detail)
      }
    } catch {
      // Response had no JSON body; keep the status text.
    }
    throw new ApiError(response.status, detail)
  }

  return (await response.json()) as T
}

export const api = {
  get: <T>(path: string): Promise<T> => request<T>(path),
  post: <T>(path: string, body: unknown): Promise<T> =>
    request<T>(path, { method: 'POST', body: JSON.stringify(body) }),
}

// ---- System ----

export interface RuntimeInfo {
  python_version: string
  platform: string
  machine: string
  processor: string
}

export interface HealthResponse {
  status: string
  service: string
  version: string
  environment: string
  started_at: string
  uptime_seconds: number
  runtime: RuntimeInfo
}

export const getHealth = (): Promise<HealthResponse> => api.get<HealthResponse>('/health')

// ---- Catalogue ----

export const getBrands = (): Promise<T.Brand[]> => api.get<T.Brand[]>('/catalogue/brands')

export const getProducts = (filters: {
  brand?: string
  bodyType?: T.BodyType
  garmentType?: T.GarmentType
} = {}): Promise<T.ProductSummary[]> => {
  const query = new URLSearchParams()
  if (filters.brand) query.set('brand', filters.brand)
  if (filters.bodyType) query.set('body_type', filters.bodyType)
  if (filters.garmentType) query.set('garment_type', filters.garmentType)
  const suffix = query.toString()
  return api.get<T.ProductSummary[]>(
    suffix ? `/catalogue/products?${suffix}` : '/catalogue/products',
  )
}

/**
 * Which garment types are offered for a body type.
 *
 * Fetched rather than hard-coded: which types exist for which body type is a
 * catalogue fact, and a copy of it here would be the first thing to go stale.
 */
export const getGarmentTypes = (bodyType: T.BodyType): Promise<T.GarmentTypeOption[]> =>
  api.get<T.GarmentTypeOption[]>(`/catalogue/garment-types?body_type=${bodyType}`)

export const getProduct = (id: number): Promise<T.Product> =>
  api.get<T.Product>(`/catalogue/products/${id}`)

export const resolveBarcode = (code: string): Promise<T.BarcodeResolution> =>
  api.get<T.BarcodeResolution>(`/catalogue/barcode/${encodeURIComponent(code)}`)

// ---- Body model ----

export const getBodyModel = (
  profile: T.BodyProfileInput,
  measuredSections: T.CrossSection[] = [],
): Promise<T.BodyModel> =>
  api.post<T.BodyModel>('/bodymodel/sections', {
    profile,
    measured_sections: measuredSections,
  })

/**
 * The body surface, and the garment shell over it when a garment is given.
 *
 * The garment may be a catalogue product or one the user typed in. Both
 * produce the same response from the same geometry, so a typed garment gets
 * the 3D body, the clearance field and the fit heatmap exactly as a catalogue
 * one does. Supplying both is refused by the server rather than guessed at.
 */
export const getSurface = (
  profile: T.BodyProfileInput,
  options: {
    measuredSections?: T.CrossSection[]
    productId?: number | null
    garment?: T.InlineGarmentInput | null
    sizeLabel?: string | null
  } = {},
): Promise<T.SurfaceResponse> =>
  api.post<T.SurfaceResponse>('/bodymodel/surface', {
    profile,
    measured_sections: options.measuredSections ?? [],
    product_id: options.garment ? null : (options.productId ?? null),
    garment: options.garment ?? null,
    size_label: options.sizeLabel ?? null,
  })

// ---- Measurement bounds and review ----

/**
 * The bounds each measurement is held to, for one body type.
 *
 * The source of truth is the backend. Fetching them keeps the number the form
 * accepts and the number the API accepts the same number.
 */
export const getMeasurementRanges = (
  bodyType: T.BodyType,
): Promise<T.MeasurementRange[]> =>
  api.get<T.MeasurementRange[]>(`/body/measurement-ranges?body_type=${bodyType}`)

/**
 * What is worth confirming about a profile.
 *
 * Nothing is stored: the profile is read, reviewed and forgotten. An empty
 * warning list is a real answer, not a missing one.
 */
export const reviewProfile = (profile: T.BodyProfileInput): Promise<T.ProfileReview> =>
  api.post<T.ProfileReview>('/body/validate', profile)

/**
 * The measurements a garment of this kind would need to fit this body.
 *
 * Computed server-side from the same ease bands the recommendation is scored
 * against, so the targets shown beside a verdict cannot contradict it.
 */
export const getIdealGarment = (
  profile: T.BodyProfileInput,
  garmentType: T.GarmentType,
): Promise<T.IdealGarmentResponse> =>
  api.post<T.IdealGarmentResponse>('/fit/ideal-garment', {
    profile,
    garment_type: garmentType,
  })

// ---- Measurement ----

export const estimateMeasurements = (
  submission: T.CaptureSubmission,
): Promise<T.MeasurementResult> => api.post<T.MeasurementResult>('/measurement/estimate', submission)

export const calibrate = (
  sections: T.CrossSection[],
  site: T.BodySite,
  measuredGirthCm: number,
): Promise<T.CalibrationResponse> =>
  api.post<T.CalibrationResponse>('/measurement/calibrate', {
    sections,
    site,
    measured_girth_cm: measuredGirthCm,
  })

// ---- Fit ----

export const analyseFit = (
  profile: T.BodyProfileInput,
  productId: number,
  measuredSections: T.CrossSection[] = [],
): Promise<T.AnalyseResponse> =>
  // The sections travel with the request so the clearance reported in the fit
  // panel is measured against the same body the 3D view draws. Without them
  // the server rebuilds the body from population proportions and the two
  // disagree — by 0.45 cm on a deep-chested subject, which is visible.
  api.post<T.AnalyseResponse>('/fit/analyse', {
    profile,
    product_id: productId,
    measured_sections: measuredSections,
  })

export const crossBrand = (
  profile: T.BodyProfileInput,
  productIds?: number[],
): Promise<T.CrossBrandTranslation> =>
  api.post<T.CrossBrandTranslation>('/fit/cross-brand', {
    profile,
    product_ids: productIds ?? null,
  })

/**
 * Score a garment the user typed in.
 *
 * Deliberately a different endpoint from `analyseFit` rather than an optional
 * field on it: the inline route has no database session at all, so a typed
 * garment cannot reach the catalogue even by mistake.
 */
export const analyseInlineGarment = (
  profile: T.BodyProfileInput,
  garment: T.InlineGarmentInput,
  measuredSections: T.CrossSection[] = [],
): Promise<T.AnalyseResponse> =>
  api.post<T.AnalyseResponse>('/fit/analyse-inline', {
    profile,
    garment,
    measured_sections: measuredSections,
  })

/** The stretch options a typed-in garment can declare, and what each assumes. */
export const getFabricChoices = (): Promise<T.FabricChoiceOption[]> =>
  api.get<T.FabricChoiceOption[]>('/fit/fabric-choices')

// ---- Validation ----

/**
 * Aggregate estimate-versus-tape observations.
 *
 * Nothing is persisted server-side; the study of record is a file the
 * researcher keeps. This turns a list of pairs into error figures, and refuses
 * to call them reportable below five observations of a site.
 */
export const summariseValidation = (
  measurements: T.MeasurementObservation[],
): Promise<T.ValidationResponse> =>
  api.post<T.ValidationResponse>('/validation/summarise', {
    measurements,
    recommendations: [],
  })
