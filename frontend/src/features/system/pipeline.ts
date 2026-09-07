/**
 * The Vitruvian processing pipeline.
 *
 * This is the single source of truth for what the system does and which
 * stages are actually implemented. The status screen renders it, and it is
 * updated as each phase lands - so the UI can never claim a capability the
 * codebase does not have.
 */

export type StageStatus = 'implemented' | 'in-progress' | 'planned'

export interface PipelineStage {
  id: string
  label: string
  detail: string
  status: StageStatus
  /** Where the work happens. Client-side stages never send images anywhere. */
  locus: 'browser' | 'backend'
}

export const PIPELINE: readonly PipelineStage[] = [
  {
    id: 'capture',
    label: 'Body capture',
    detail: 'Front + side image, height entry',
    status: 'implemented',
    locus: 'browser',
  },
  {
    id: 'landmarks',
    label: 'Landmarks & silhouette',
    detail: 'MediaPipe pose + segmentation (WASM)',
    status: 'implemented',
    locus: 'browser',
  },
  {
    id: 'measurement',
    label: 'Measurement engine',
    detail: 'Scale calibration, elliptical girth model',
    status: 'implemented',
    locus: 'backend',
  },
  {
    id: 'confidence',
    label: 'Confidence & review',
    detail: 'Per-measurement confidence, manual correction',
    status: 'implemented',
    locus: 'backend',
  },
  {
    id: 'bodymodel',
    label: '3D cross-section body',
    detail: 'Measurement-driven parametric geometry',
    status: 'implemented',
    locus: 'browser',
  },
  {
    id: 'garment',
    label: 'Garment catalogue',
    detail: 'Brands, sizes, dimensions, fabric, provenance',
    status: 'implemented',
    locus: 'backend',
  },
  {
    id: 'fit',
    label: 'Fit engine',
    detail: 'Per-dimension ease, material adjustment, scoring',
    status: 'implemented',
    locus: 'backend',
  },
  {
    id: 'recommendation',
    label: 'Size & cross-brand recommendation',
    detail: 'Best size per brand, equivalence mapping',
    status: 'implemented',
    locus: 'backend',
  },
  {
    id: 'explanation',
    label: 'Fit trace & explanation',
    detail: 'Rendered directly from the computation',
    status: 'implemented',
    locus: 'browser',
  },
] as const
