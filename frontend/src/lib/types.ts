/**
 * Types mirroring the backend's API schema.
 *
 * Hand-written rather than generated: the surface is small, and keeping them
 * here makes the contract visible to anyone reading the frontend. The backend
 * publishes OpenAPI at /openapi.json if these ever need checking.
 */

// ---- Vocabulary (mirrors app/domain/enums.py) ----

export type BodySite =
  | 'height'
  | 'neck_girth'
  | 'shoulder_width'
  | 'chest_girth'
  | 'waist_girth'
  | 'hip_girth'
  | 'upper_arm_girth'
  | 'back_width'
  | 'sleeve_length'
  | 'torso_length'
  | 'outseam_to_hip'
  | 'thigh_girth'
  | 'knee_girth'
  | 'ankle_girth'
  | 'inseam'
  | 'rise'

export type GarmentDimension =
  | 'chest_width'
  | 'waist_width'
  | 'hem_width'
  | 'shoulder_width'
  | 'sleeve_length'
  | 'body_length'
  | 'neck_width'
  | 'armhole_depth'
  | 'cuff_width'
  | 'waistband_width'
  | 'seat_width'
  | 'thigh_width'
  | 'knee_width'
  | 'leg_opening_width'
  | 'inseam_length'
  | 'outseam_length'
  | 'front_rise'

export type MeasurementSource = 'estimated' | 'user_confirmed' | 'tape_measured'

export type GarmentProvenance =
  | 'official_size_chart'
  | 'physically_measured'
  | 'user_entered'
  | 'synthetic_demo'

export type FitClassification = 'too_tight' | 'tight' | 'good' | 'loose' | 'too_loose'

export type FitVerdict = 'excellent' | 'good' | 'acceptable' | 'poor' | 'unsuitable'

/**
 * Which set of proportional assumptions the body model is built from.
 *
 * Not a claim about any individual: two people of the same body type still
 * get entirely different bodies, because every outline is scaled to their own
 * measured girths. It selects level positions, section shapes and ease bands.
 */
export type BodyType = 'male' | 'female'

/** What a shopper calls a garment. `GarmentClass` is how it is constructed. */
export type GarmentType =
  | 'formal_shirt'
  | 'casual_shirt'
  | 'tshirt'
  | 'shirt_top'
  | 'trousers'
  | 'jeans'
  | 'shorts'
  | 'joggers'

/** Which half of the body a garment covers. Decides which fields are asked for. */
export type GarmentRegion = 'upper' | 'lower'

export type LegStyle = 'long' | 'cropped' | 'short'

export type FitIntent = 'slim' | 'regular' | 'relaxed'

export type GarmentClass =
  | 'woven_shirt'
  | 'knit_top'
  | 'woven_bottoms'
  | 'knit_bottoms'

/**
 * Which half of the body a garment class covers.
 *
 * Mirrors `region_of()` in the backend. Kept small and derived from the class
 * rather than fetched, because it is a fact about four constants rather than
 * about the catalogue - but it is checked against the server's own answer in
 * the garment-type listing, which carries the class.
 */
export const regionOfClass = (garmentClass: GarmentClass): GarmentRegion =>
  garmentClass === 'woven_bottoms' || garmentClass === 'knit_bottoms' ? 'lower' : 'upper'

export type SleeveStyle = 'long' | 'short' | 'sleeveless'

// ---- Body ----

export interface MeasurementInput {
  site: BodySite
  value_cm: number
  source: MeasurementSource
  confidence: number
  method: string
  note?: string | null
}

export interface BodyProfileInput {
  label: string
  height_cm: number
  /** Which set of proportions the body is built from. */
  body_type: BodyType
  fit_intent: FitIntent
  measurements: MeasurementInput[]
}

// ---- Cross-section model ----

export interface CrossSection {
  site: BodySite
  label: string
  height_fraction: number
  width_cm: number
  depth_cm: number
  girth_cm: number
  source: 'measured' | 'derived'
  shape_coefficient: number
}

export interface Correction {
  site: BodySite
  label: string
  before_cm: number
  after_cm: number
}

export interface CalibrationResponse {
  site: BodySite
  shape_coefficient: number
  uncalibrated_girth_cm: number
  measured_girth_cm: number
  corrected_sections: CrossSection[]
  corrections: Correction[]
  explanation: string
}

// ---- Surfaces (advanced 3D geometry) ----

export interface SurfaceRing {
  label: string
  site: BodySite | null
  height_fraction: number
  girth_cm: number
  width_cm: number
  depth_cm: number
  origin: 'measured' | 'derived' | 'interpolated'
  /** Outline samples as [x, z] in centimetres, centred on the body axis. */
  points: [number, number][]
}

export interface Surface {
  height_cm: number
  rings: SurfaceRing[]
  angles: number
}

export interface ClearanceRing {
  label: string
  origin?: 'measured' | 'derived' | 'interpolated'
  states?: ContactState[]
  site: BodySite | null
  height_fraction: number
  /** Radial garment-minus-body distance at each angle, in centimetres. */
  clearances_cm: number[]
}

export interface ClearanceField {
  rings: ClearanceRing[]
  angles: number
}

export interface SleeveGeometry {
  side: 1 | -1
  length_cm: number
  upper_girth_cm: number
  cuff_girth_cm: number
  origin_x_cm: number
  origin_height_fraction: number
  rings: SurfaceRing[]
  cuff_is_measured: boolean
}

export interface RingDeformation {
  label: string
  origin: 'measured' | 'derived' | 'interpolated'
  max_displacement_cm: number
  tension: number
  residual_cm: number
  height_fraction: number
  intersected_before: boolean
  intersecting_after: boolean
  stretch_budget_cm: number
  stretch_used_cm: number
  girth_before_cm: number
  girth_after_cm: number
  angles_moved: number
}

/**
 * Where the garment shell was pushed out of the body, and how much of the
 * fabric's give that took. Geometry only — no score depends on it.
 */
export interface DeformationReport {
  rings: RingDeformation[]
  fabric_name: string
  effective_stretch: number
  recovery: number
  stiffness: number
  warp_stretch_ratio: number
  /** How far the hem lifts because the garment is stretched around the body. */
  ride_up_cm: number
}

export type SeamKind = 'shoulder' | 'side' | 'armhole' | 'hem' | 'collar'

export interface Seam {
  kind: SeamKind
  label: string
  /** (x, z, height_fraction) in centimetres about the body axis. */
  points: [number, number, number][]
  derived_from: string
}

export interface Panel {
  name: string
  start_angle: number
  end_angle: number
  ring_labels: string[]
}

export interface SleeveContact {
  side: 1 | -1
  arm_clearance_cm: number
  grips_arm: boolean
  /** The armhole join, expected on any set-in sleeve — not a defect. */
  armhole_overlap_cm: number
  crosses_axis: boolean
}

/**
 * One body level, coloured by how the garment fits it.
 *
 * Every judgement here was made in the backend, against the same ease bands
 * the fit engine scores with. The interface maps states to colours and
 * decides nothing itself.
 */
export interface HeatmapRing {
  label: string
  height_fraction: number
  site: BodySite | null
  dimension: GarmentDimension
  dimension_label: string
  /** The level whose band governed this one, for derived rings. */
  governed_by: string
  states: FitStateName[]
  /** Signed distance from the band: 0 ideal, -1 too tight, +1 too loose. */
  fit_position: number[]
  local_ease_cm: number[]
  raw_local_ease_cm: number[]
  ideal_min_cm: number
  ideal_max_cm: number
  mean_ease_cm: number
  mean_raw_ease_cm: number
  /** The level's own ease, and the quantity its verdict classifies. */
  ring_ease_cm: number
  /** What this level mostly is; agrees with the dimension's score. */
  dominant_state: FitStateName
  /** The most severe state anywhere on the ring. */
  worst_state: FitStateName
}

export type FitStateName =
  | 'cannot_close'
  | 'too_tight'
  | 'tight'
  | 'good'
  | 'loose'
  | 'too_loose'

export interface FitHeatmap {
  rings: HeatmapRing[]
  angles: number
}

export interface SurfaceResponse {
  body: Surface
  garment: Surface | null
  collar: SurfaceRing | null
  sleeves: SleeveGeometry[]
  hem_height_fraction: number | null
  panels: Panel[]
  seams: Seam[]
  sleeve_contacts: SleeveContact[]
  clearance: ClearanceField | null
  heatmap: FitHeatmap | null
  deformation: DeformationReport | null
  notes: string[]
  note: string | null
}

export interface BodyModel {
  height_cm: number
  sections: CrossSection[]
  shoulder_width_cm: number | null
  sleeve_length_cm: number | null
  upper_arm_girth_cm: number | null
}

// ---- Catalogue ----

export interface Brand {
  id: number
  name: string
  size_system: string
  notes: string
}

export interface Fabric {
  name: string
  composition: string
  stretch_pct: number
  usable_stretch_fraction: number
  /** Lengthwise stretch as a fraction of the crosswise figure. */
  warp_stretch_ratio: number
  /** How completely the fabric returns to shape after stretching. */
  recovery: number
  /** Resistance to being pulled into a shape: 0 drapes, 1 holds form. */
  stiffness: number
  gsm: number | null
  is_knit: boolean
  source_note: string
}

export interface GarmentMeasurement {
  dimension: GarmentDimension
  value_cm: number
  provenance: GarmentProvenance
  source_url: string | null
  verified_at: string | null
  note: string | null
}

export interface ProductSize {
  id: number
  size_label: string
  barcode: string | null
  measurements: GarmentMeasurement[]
}

export interface Product {
  id: number
  brand: string
  name: string
  garment_class: GarmentClass
  sleeve_style: SleeveStyle
  description: string
  fabric: Fabric
  sizes: ProductSize[]
}

export interface ProductSummary {
  id: number
  brand: string
  name: string
  garment_class: GarmentClass
  /** What a shopper calls it, as distinct from how it is constructed. */
  garment_type: GarmentType
  garment_type_label: string
  /** The body this garment is cut for. */
  body_type: BodyType
  sleeve_style: SleeveStyle
  description: string
  fabric_name: string
  size_labels: string[]
}

/** One kind of garment offered for a body type. */
export interface GarmentTypeOption {
  garment_type: GarmentType
  label: string
  garment_class: GarmentClass
}

export interface BarcodeResolution {
  product: Product
  size_label: string
}

// ---- Fit ----

export interface FitDimensionResult {
  dimension: GarmentDimension
  label: string
  comparison: 'circumference' | 'linear' | 'length'
  body_site: BodySite
  body_value_cm: number
  body_source: MeasurementSource
  body_confidence: number
  garment_value_cm: number
  garment_equivalent_cm: number
  garment_provenance: GarmentProvenance
  raw_ease_cm: number
  stretch_capability_cm: number
  stretch_allowance_cm: number
  effective_ease_cm: number
  ideal_min_cm: number
  ideal_max_cm: number
  score: number
  weight: number
  classification: FitClassification
  is_critical: boolean
  rationale: string
  material_note: string
}

export interface SkippedDimension {
  dimension: GarmentDimension
  reason: string
}

export interface ConfidenceBreakdown {
  body_measurement_confidence: number
  garment_data_confidence: number
  coverage: number
  overall: number
}

export type ContactState = 'intersecting' | 'contact' | 'close' | 'normal' | 'loose'

export interface RegionClearance {
  label: string
  minimum_cm: number
  mean_cm: number
  maximum_cm: number
  tightest_direction: string
  intersects: boolean
  state: ContactState
  tight_fraction: number
  loose_fraction: number
  deformed: boolean
  tension: number
}

/**
 * Spatial detail behind the eases — where around the body a garment runs
 * closest. Derived from the same girths the eases come from, so it adds
 * direction, not magnitude, and never affects the score.
 */
export interface ClearanceSummary {
  regions: RegionClearance[]
  angles: number
  tightest_region: string | null
  any_intersection: boolean
}

export interface SizeFitResult {
  brand: string
  product: string
  size_label: string
  fit_intent: FitIntent
  dimensions: FitDimensionResult[]
  skipped: SkippedDimension[]
  weighted_score: number
  final_score: number
  verdict: FitVerdict
  veto_applied: boolean
  veto_reason: string | null
  confidence: ConfidenceBreakdown
  clearance: ClearanceSummary | null
}

export interface RejectedSize {
  size_label: string
  score: number
  verdict: FitVerdict
  reason: string
}

export interface SizeRecommendation {
  brand: string
  product: string
  recommended_size: string | null
  best_result: SizeFitResult | null
  all_results: SizeFitResult[]
  rejected: RejectedSize[]
  headline: string
}

export interface AnalyseResponse {
  recommendation: SizeRecommendation
  results: SizeFitResult[]
}

export interface BrandEquivalent {
  brand: string
  product: string
  size_label: string | null
  score: number
  verdict: FitVerdict
  chest_ease_cm: number | null
  note: string
}

export interface CrossBrandTranslation {
  equivalents: BrandEquivalent[]
  explanation: string
}

// ---- Capture / measurement ----

export interface LandmarkPoint {
  index: number
  x: number
  y: number
  z: number
  visibility: number
  presence: number
}

export interface ViewCapture {
  view: 'front' | 'side'
  image_width_px: number
  image_height_px: number
  subject_top_px: number
  subject_bottom_px: number
  widths_px: number[]
  /**
   * One leg's width down the lower body, where the legs were separable.
   *
   * Zero means "not measured here", not "zero wide" - the server treats it
   * as a gap. Legs that are touching cannot be halved honestly.
   */
  leg_widths_px?: number[]
  landmarks: LandmarkPoint[]
}

export interface CaptureSubmission {
  height_cm: number
  /** Which anatomical levels and depth proportions to measure against. */
  body_type: BodyType
  front: ViewCapture
  side?: ViewCapture | null
}

export interface QualityComponent {
  name: string
  score: number | null
  detail: string
  weight: number
}

export interface CaptureQuality {
  components: QualityComponent[]
  overall: number
  warnings: string[]
}

export interface MeasurementEstimate {
  site: BodySite
  value_cm: number
  method: string
  confidence: number
  note: string | null
}

/**
 * Whether a capture was good enough to measure, and how loudly to hedge.
 *
 * A capture that fails the gate never reaches here - the request is refused
 * with the reasons instead. `provisional` marks the band above the floor but
 * below the point where figures should be shown without a caveat.
 */
export interface QualityGate {
  usable: boolean
  provisional: boolean
  reasons: string[]
}

export interface MeasurementResult {
  height_cm: number
  estimates: MeasurementEstimate[]
  cross_sections: CrossSection[]
  quality: CaptureQuality
  gate: QualityGate
  centimetres_per_pixel: number
  side_view_used: boolean
  body_type: BodyType
}

// ---- Presentation helpers ----

export interface MeasurementObservation {
  site: BodySite
  estimated_cm: number
  reference_cm: number
  subject_id: string
}

export interface MetricSummary {
  site: BodySite
  count: number
  mean_absolute_error_cm: number | null
  bias_cm: number | null
  spread_cm: number | null
  largest_absolute_error_cm: number | null
  mean_absolute_percentage_error: number | null
}

export interface SizeAgreement {
  count: number
  exact_matches: number
  within_one_size: number
}

export interface ValidationResponse {
  status: string
  has_data: boolean
  subject_count: number
  measurement_sites: MetricSummary[]
  size_agreement: SizeAgreement | null
  reportable: boolean
}

// ---- Measurement bounds and review (mirrors app/domain/measurement/plausibility.py) ----

/**
 * What a measurement is allowed to be, for one site and one body type.
 *
 * Two tiers, and the difference matters. `min_cm`/`max_cm` are what the API
 * refuses: values that can only be a typing mistake. `typical_min_cm`/
 * `typical_max_cm` are the range this project's proportional model was written
 * around - outside them a value is flagged for confirmation and used exactly
 * as given, never altered and never rejected.
 *
 * Fetched rather than declared here. A second copy of these limits in the
 * frontend would drift, and it would drift silently: the form would accept a
 * value the API then refused, or warn about one the engine was happy with.
 */
export interface MeasurementRange {
  site: BodySite
  label: string
  min_cm: number
  max_cm: number
  typical_min_cm: number
  typical_max_cm: number
  step_cm: number
  hard_note: string
  typical_note: string
}

/** Something worth confirming - never a refusal, never a correction. */
export interface MeasurementWarning {
  sites: BodySite[]
  message: string
  detail: string
}

export interface ProfileReview {
  body_type: BodyType
  warnings: MeasurementWarning[]
  checked_sites: BodySite[]
}

// ---- Ideal garment measurements (mirrors app/domain/fit/targets.py) ----

/** What one dimension of a garment that fits this body would measure. */
export interface GarmentTarget {
  dimension: GarmentDimension
  label: string
  comparison: 'circumference' | 'linear' | 'length'
  body_site: BodySite
  body_label: string
  body_value_cm: number
  ease_min_cm: number
  ease_max_cm: number
  /** The flat measurement a size chart publishes: half a girth. */
  flat_min_cm: number
  flat_max_cm: number
  is_half_measure: boolean
  weight: number
  is_critical: boolean
  rationale: string
}

export interface MissingGarmentTarget {
  dimension: GarmentDimension
  label: string
  body_site: BodySite
  body_label: string
  reason: string
}

export interface GarmentTargets {
  body_type: BodyType
  fit_intent: FitIntent
  garment_class: GarmentClass
  targets: GarmentTarget[]
  missing: MissingGarmentTarget[]
  note: string
}

export interface IdealGarmentResponse {
  garment_type: GarmentType
  garment_type_label: string
  targets: GarmentTargets
}

// ---- A garment the user typed in (mirrors app/schemas/garment.py) ----

/** How stretchy a typed-in garment is, in the terms a shopper can answer. */
export type FabricChoice = 'no_stretch' | 'slight_stretch' | 'stretchy' | 'very_stretchy'

export interface FabricChoiceOption {
  value: FabricChoice
  label: string
  hint: string
  /** What the answer assumes, so the user can see what they committed to. */
  stretch_pct: number
  is_knit: boolean
}

export interface InlineMeasurement {
  dimension: GarmentDimension
  value_cm: number
}

export interface InlineSize {
  size_label: string
  measurements: InlineMeasurement[]
}

/**
 * A garment described by the person holding it.
 *
 * Scored by the same engine as a catalogue garment and then discarded: there
 * is no endpoint that stores one, so typing a garment in cannot change the
 * catalogue anyone else sees.
 */
export interface InlineGarmentInput {
  name: string
  brand: string
  garment_type: GarmentType
  sleeve_style: SleeveStyle
  /** Omit it and the garment type decides, which is right almost always. */
  leg_style?: LegStyle | null
  fabric: FabricChoice
  sizes: InlineSize[]
}

export const SITE_LABELS: Record<BodySite, string> = {
  height: 'Height',
  neck_girth: 'Neck',
  shoulder_width: 'Shoulder width',
  chest_girth: 'Chest',
  waist_girth: 'Waist',
  hip_girth: 'Hip',
  upper_arm_girth: 'Upper arm',
  back_width: 'Back width',
  sleeve_length: 'Sleeve length',
  torso_length: 'Torso length',
  outseam_to_hip: 'Shoulder to hip',
  thigh_girth: 'Thigh',
  knee_girth: 'Knee',
  ankle_girth: 'Ankle',
  inseam: 'Inseam',
  rise: 'Rise',
}

export const SOURCE_LABELS: Record<MeasurementSource, string> = {
  estimated: 'Estimated',
  user_confirmed: 'Confirmed',
  tape_measured: 'Tape measured',
}

export const PROVENANCE_LABELS: Record<GarmentProvenance, string> = {
  official_size_chart: 'Official size chart',
  physically_measured: 'Physically measured',
  user_entered: 'User entered',
  synthetic_demo: 'Demonstration data',
}

export const CLASSIFICATION_LABELS: Record<FitClassification, string> = {
  too_tight: 'Too tight',
  tight: 'Tight',
  good: 'Good',
  loose: 'Loose',
  too_loose: 'Too loose',
}
