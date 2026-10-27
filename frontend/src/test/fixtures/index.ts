import analysisJson from '@/test/fixtures/analysis.json'
import heatmapJson from '@/test/fixtures/heatmap.json'
import idealGarmentJson from '@/test/fixtures/idealGarment.json'
import measurementRangesJson from '@/test/fixtures/measurementRanges.json'
import productsJson from '@/test/fixtures/products.json'
import type {
  AnalyseResponse,
  FitHeatmap,
  IdealGarmentResponse,
  MeasurementRange,
  ProductSummary,
} from '@/lib/types'

/**
 * Real responses from the real engine, frozen.
 *
 * Captured by calling the backend rather than written by hand. A fixture
 * someone invents is a fixture that slowly stops resembling what the server
 * sends: fields get added, a nested shape changes, and the component tests
 * keep passing against a payload that no longer exists. These came out of
 * `/api/fit/analyse` and friends against the reference body, so if the
 * contract moves, regenerating them is the only way to keep them.
 *
 * Regenerate with `npm run fixtures`.
 */

export const analysis = analysisJson as unknown as AnalyseResponse
export const recommendation = analysis.recommendation
export const idealGarment = idealGarmentJson as unknown as IdealGarmentResponse
export const measurementRanges = measurementRangesJson as unknown as MeasurementRange[]
export const products = productsJson as unknown as ProductSummary[]
export const heatmap = heatmapJson as unknown as FitHeatmap
