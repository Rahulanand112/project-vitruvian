import { useQuery } from '@tanstack/react-query'
import { lazy, useCallback, useMemo, useRef, useState } from 'react'

import { Deferred } from '@/components/Deferred'
import { TopBar } from '@/components/TopBar'
import { Panel } from '@/components/ui/Panel'
import { StatusDot, type Status } from '@/components/ui/StatusDot'
import { HeatmapLegend } from '@/features/body3d/HeatmapLegend'
import { MeasurementPanel } from '@/features/body/MeasurementPanel'
import { CalibrationPanel } from '@/features/capture/CalibrationPanel'
import { CrossBrandPanel } from '@/features/fit/CrossBrandPanel'
import { FitPanel } from '@/features/fit/FitPanel'
import { GarmentComparisonPanel } from '@/features/fit/GarmentComparisonPanel'
import { IdealGarmentPanel } from '@/features/fit/IdealGarmentPanel'
import { SizeComparisonPanel } from '@/features/fit/SizeComparisonPanel'
import {
  GarmentSource,
  type GarmentSelection,
} from '@/features/garment/GarmentSource'
import { ValidationPanel } from '@/features/validation/ValidationPanel'
import {
  analyseFit,
  analyseInlineGarment,
  ApiUnreachableError,
  getBodyModel,
  getHealth,
  getSurface,
} from '@/lib/api'
import { cn } from '@/lib/cn'
import { useProfile } from '@/store/profile'

// Deferred: three.js, MediaPipe and zxing between them are most of the
// bundle, and none is needed to show a verdict. See components/Deferred.
const BodyView = lazy(() =>
  import('@/features/body3d/BodyView').then((m) => ({ default: m.BodyView })),
)
const CapturePanel = lazy(() =>
  import('@/features/capture/CapturePanel').then((m) => ({ default: m.CapturePanel })),
)
const BarcodeScanner = lazy(() =>
  import('@/features/garment/BarcodeScanner').then((m) => ({
    default: m.BarcodeScanner,
  })),
)

function BackendBanner() {
  const { error } = useQuery({ queryKey: ['health'], queryFn: getHealth, retry: 1 })
  if (!error) return null

  return (
    <div className="mb-4 rounded-panel border border-fit-critical/30 bg-fit-critical/5 px-4 py-3">
      <p className="text-sm text-fit-poor">
        {error instanceof ApiUnreachableError
          ? 'The backend is not running.'
          : 'The backend returned an error.'}
      </p>
      <code className="mt-1.5 block font-mono text-xs text-ink-muted">npm run dev</code>
    </div>
  )
}

function ViewToggle({
  active,
  onClick,
  children,
}: {
  active: boolean
  onClick: () => void
  children: React.ReactNode
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={cn(
        'rounded-md border px-2.5 py-1 text-xs transition-colors',
        active
          ? 'border-accent bg-accent/10 text-accent'
          : 'border-border text-ink-muted hover:border-border-strong',
      )}
    >
      {children}
    </button>
  )
}

/**
 * A titled group of panels.
 *
 * The workspace was eleven panels in one column, which left the answer the
 * user came for - which size fits - no more prominent than the validation
 * tooling underneath it. Grouping puts the garment and its verdict at the
 * top, and lets the rest fold away until wanted.
 */
function Section({
  title,
  subtitle,
  children,
  defaultOpen = true,
}: {
  title: string
  subtitle?: string | undefined
  children: React.ReactNode
  defaultOpen?: boolean
}) {
  const [open, setOpen] = useState(defaultOpen)

  return (
    <section className="space-y-3">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="flex w-full items-baseline justify-between gap-3 text-left"
      >
        <span className="min-w-0">
          <span className="text-xs uppercase tracking-wider text-ink-muted">{title}</span>
          {subtitle && <span className="ml-2 text-xs text-ink-faint">{subtitle}</span>}
        </span>
        <span aria-hidden className="shrink-0 text-xs text-ink-faint">
          {open ? '−' : '+'}
        </span>
      </button>
      {open && <div className="space-y-4">{children}</div>}
    </section>
  )
}

export default function App() {
  const profileState = useProfile()
  const profile = useMemo(() => profileState.toInput(), [profileState])

  // A garment is either one the catalogue knows or one the user measured.
  // Both drive everything downstream - the verdict, the 3D body, the
  // clearance field and the heatmap - so the whole page works the same way
  // whichever it is.
  const [product, setProduct] = useState<GarmentSelection | null>(null)
  const [selectedSize, setSelectedSize] = useState<string | null>(null)
  const [showGarment, setShowGarment] = useState(true)
  const [showSections, setShowSections] = useState(true)
  const [showScanner, setShowScanner] = useState(false)

  const garmentRef = useRef<HTMLDivElement>(null)

  const changeGarment = useCallback(() => {
    setProduct(null)
    setSelectedSize(null)
    garmentRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, [])

  const measuredSections = profileState.measuredSections

  const bodyModel = useQuery({
    queryKey: ['body-model', profile, measuredSections],
    queryFn: () => getBodyModel(profile, measuredSections),
  })

  const analysis = useQuery({
    // measuredSections is part of the key as well as the request: the fit
    // clearance is computed against them, so a capture must invalidate it.
    queryKey: ['analysis', profile, measuredSections, product],
    queryFn: () =>
      product!.kind === 'catalogue'
        ? analyseFit(profile, product!.id, measuredSections)
        : analyseInlineGarment(
            profile,
            (product as Extract<GarmentSelection, { kind: 'manual' }>).garment,
            measuredSections,
          ),
    enabled: product !== null,
    retry: false,
  })

  const recommendation = analysis.data?.recommendation ?? null
  const shownFit =
    recommendation?.all_results.find((r) => r.size_label === selectedSize) ??
    recommendation?.best_result ??
    null

  // The surface follows whichever size the fit panel is showing, so the
  // clearance field always matches the numbers beside it. Falls back to the
  // recommended size when the user has not picked one.
  const surfaceSize = shownFit?.size_label ?? null

  const surface = useQuery({
    queryKey: ['surface', profile, measuredSections, product, surfaceSize],
    queryFn: () =>
      getSurface(profile, {
        measuredSections,
        productId: product?.kind === 'catalogue' ? product.id : null,
        garment: product?.kind === 'manual' ? product.garment : null,
        sizeLabel: surfaceSize,
      }),
  })

  const modelStatus: Status = bodyModel.isPending
    ? 'pending'
    : bodyModel.error
      ? 'offline'
      : 'online'

  return (
    <div className="min-h-screen">
      <div className="mx-auto max-w-[1500px] px-6 py-8">
        <TopBar onChangeGarment={changeGarment} />

        <BackendBanner />

        {/* minmax(0,1fr) at every width, not just lg. A grid item defaults to
            min-width:auto, so below the breakpoint the single implicit column
            sized to its widest child and pushed the page 240px past a 360px
            viewport. */}
        <div className="grid grid-cols-[minmax(0,1fr)] gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
          {/* Controls */}
          <div className="space-y-6">
            <div ref={garmentRef}>
              <Section title="The garment" subtitle="what you are trying on">
                <GarmentSource
                  selection={product}
                  onSelect={(next) => {
                    setProduct(next)
                    setSelectedSize(null)
                  }}
                />
                {/* The scanner pulls in a whole barcode-decoding library,
                    which is 126 kB gzipped and most people never scan. It
                    arrives when asked for, not before. */}
                {showScanner ? (
                  <Deferred label="Loading the scanner…" minHeight="8rem">
                    <BarcodeScanner
                      onResolved={(resolution) => {
                        setProduct({
                          kind: 'catalogue',
                          id: resolution.product.id,
                          label: `${resolution.product.brand} ${resolution.product.name}`,
                        })
                        // A scan identifies the size the user is physically
                        // holding, so show that size rather than jumping to the
                        // recommendation.
                        setSelectedSize(resolution.size_label)
                      }}
                    />
                  </Deferred>
                ) : (
                  <button
                    type="button"
                    onClick={() => setShowScanner(true)}
                    className="w-full rounded-panel border border-dashed border-border px-4 py-3 text-sm text-ink-muted transition-colors hover:border-accent hover:text-accent"
                  >
                    Scan a barcode instead
                  </button>
                )}
              </Section>
            </div>

            {analysis.error && (
              <div className="rounded-panel border border-fit-critical/30 bg-fit-critical/5 px-4 py-3">
                <p className="text-sm text-fit-poor">
                  {analysis.error instanceof Error
                    ? analysis.error.message
                    : 'That garment could not be analysed.'}
                </p>
              </div>
            )}

            {recommendation && (
              <Section title="The verdict" subtitle={product?.label}>
                <FitPanel
                  recommendation={recommendation}
                  selectedSize={selectedSize}
                  onSelectSize={setSelectedSize}
                  deformation={surface.data?.deformation ?? null}
                />
                <SizeComparisonPanel
                  recommendation={recommendation}
                  selectedSize={selectedSize}
                  onSelectSize={setSelectedSize}
                />
              </Section>
            )}

            <Section title="Your body" subtitle="what everything is measured against">
              <MeasurementPanel profile={profile} />
              <IdealGarmentPanel profile={profile} />
            </Section>

            <Section
              title="Re-measure"
              subtitle="photographs and tape calibration"
              defaultOpen={false}
            >
              <Deferred label="Loading the camera tools…" minHeight="12rem">
                <CapturePanel />
              </Deferred>
              <CalibrationPanel />
            </Section>

            <Section
              title="Go further"
              subtitle="across brands, and against a tape"
              defaultOpen={false}
            >
              <CrossBrandPanel profile={profile} />
              <GarmentComparisonPanel profile={profile} />
              <ValidationPanel />
            </Section>
          </div>

          {/* 3D view */}
          <div className="lg:sticky lg:top-8 lg:self-start">
            <Panel
              title="Your body"
              subtitle={
                shownFit
                  ? `${shownFit.brand} ${shownFit.product}, size ${shownFit.size_label}`
                  : 'Measurement-driven cross-section model'
              }
              actions={
                <div className="flex items-center gap-1.5">
                  <ViewToggle active={showSections} onClick={() => setShowSections((v) => !v)}>
                    sections
                  </ViewToggle>
                  <ViewToggle
                    active={showGarment}
                    onClick={() => setShowGarment((v) => !v)}
                  >
                    garment
                  </ViewToggle>
                  <StatusDot status={modelStatus} className="ml-1" />
                </div>
              }
            >
              <div className="h-[clamp(420px,calc(100vh-15rem),780px)] overflow-hidden rounded-md border border-border bg-canvas">
                {bodyModel.data && surface.data ? (
                  <Deferred label="Loading the 3D view…" minHeight="100%">
                    <BodyView
                      model={bodyModel.data}
                      surface={surface.data.body}
                      garmentSurface={surface.data.garment}
                      collar={surface.data.collar}
                      sleeves={surface.data.sleeves}
                      seams={surface.data.seams}
                      clearance={surface.data.clearance}
                      heatmap={surface.data.heatmap}
                      showGarment={showGarment}
                      showSections={showSections}
                      className="h-full w-full"
                    />
                  </Deferred>
                ) : (
                  <div className="flex h-full items-center justify-center">
                    <p className="text-sm text-ink-faint">
                      {bodyModel.error ? 'Body model unavailable' : 'Building body model…'}
                    </p>
                  </div>
                )}
              </div>

              {showGarment && <HeatmapLegend heatmap={surface.data?.heatmap ?? null} />}

              <div className="mt-3 flex items-center justify-between text-xs text-ink-faint">
                <span>Drag to rotate &middot; scroll to zoom</span>
                {surface.data && (
                  <span className="tnum font-mono">
                    {surface.data.body.rings.length} rings ·{' '}
                    {surface.data.clearance
                      ? `${surface.data.clearance.rings.length} clearance levels`
                      : `${surface.data.body.angles} angles`}
                  </span>
                )}
              </div>
            </Panel>
          </div>
        </div>

        <footer className="mt-8 border-t border-border pt-5">
          <p className="max-w-3xl text-xs leading-relaxed text-ink-faint">
            Measurements shown as <span className="text-accent">estimated</span> are derived
            from a documented geometric model, not physically measured, and are presented with
            the confidence the system can actually justify. The garment shell is a geometric
            approximation: no cloth physics is simulated and none is claimed.
          </p>
        </footer>
      </div>
    </div>
  )
}
