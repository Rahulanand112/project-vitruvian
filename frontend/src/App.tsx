import { useQuery } from '@tanstack/react-query'

import { Panel } from '@/components/ui/Panel'
import { StatusDot, type Status } from '@/components/ui/StatusDot'
import { PIPELINE, type StageStatus } from '@/features/system/pipeline'
import { ApiUnreachableError, getHealth } from '@/lib/api'
import { cn } from '@/lib/cn'

const STAGE_BADGE: Record<StageStatus, { label: string; className: string }> = {
  implemented: { label: 'built', className: 'text-fit-excellent border-fit-excellent/30 bg-fit-excellent/10' },
  'in-progress': { label: 'building', className: 'text-fit-borderline border-fit-borderline/30 bg-fit-borderline/10' },
  planned: { label: 'planned', className: 'text-ink-faint border-border-strong bg-surface-raised' },
}

function BackendStatus() {
  const { data, error, isPending } = useQuery({
    queryKey: ['health'],
    queryFn: getHealth,
    refetchInterval: 10_000,
  })

  const status: Status = isPending ? 'pending' : error ? 'offline' : 'online'

  return (
    <Panel
      title="Backend connection"
      subtitle="Live check against the FastAPI service"
      actions={
        <span className="flex items-center gap-2 text-xs text-ink-muted">
          <StatusDot status={status} />
          {isPending ? 'checking' : error ? 'unreachable' : 'connected'}
        </span>
      }
    >
      {error && (
        <div className="space-y-2 text-sm">
          <p className="text-fit-poor">
            {error instanceof ApiUnreachableError
              ? 'The backend is not running.'
              : error.message}
          </p>
          <p className="text-ink-muted">Start it with:</p>
          <code className="block rounded-md border border-border bg-canvas px-3 py-2 font-mono text-xs text-ink-muted">
            npm run dev:backend
          </code>
        </div>
      )}

      {isPending && <p className="text-sm text-ink-muted">Contacting service&hellip;</p>}

      {data && (
        <dl className="grid grid-cols-1 gap-x-8 gap-y-3 sm:grid-cols-2">
          <Field label="Service" value={`${data.service} v${data.version}`} />
          <Field label="Environment" value={data.environment} />
          <Field label="Python" value={data.runtime.python_version} mono />
          <Field label="Architecture" value={data.runtime.machine} mono />
          <div className="sm:col-span-2">
            <Field label="Platform" value={data.runtime.platform} mono />
          </div>
        </dl>
      )}
    </Panel>
  )
}

function Field({ label, value, mono = false }: { label: string; value: string; mono?: boolean }) {
  return (
    <div>
      <dt className="text-xs uppercase tracking-wider text-ink-faint">{label}</dt>
      <dd className={cn('mt-1 text-sm text-ink', mono && 'font-mono text-xs')}>{value}</dd>
    </div>
  )
}

function PipelineOverview() {
  return (
    <Panel
      title="Processing pipeline"
      subtitle="Implementation status of each stage"
    >
      <ol className="space-y-px">
        {PIPELINE.map((stage, index) => {
          const badge = STAGE_BADGE[stage.status]
          return (
            <li
              key={stage.id}
              className="flex items-center gap-4 rounded-md px-2 py-2.5 transition-colors hover:bg-surface-raised"
            >
              <span className="tnum w-5 shrink-0 text-right font-mono text-xs text-ink-faint">
                {String(index + 1).padStart(2, '0')}
              </span>
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm text-ink">{stage.label}</p>
                <p className="truncate text-xs text-ink-muted">{stage.detail}</p>
              </div>
              <span className="hidden shrink-0 font-mono text-[10px] uppercase tracking-wider text-ink-faint sm:block">
                {stage.locus}
              </span>
              <span
                className={cn(
                  'shrink-0 rounded-full border px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider',
                  badge.className,
                )}
              >
                {badge.label}
              </span>
            </li>
          )
        })}
      </ol>
    </Panel>
  )
}

export default function App() {
  return (
    <div className="min-h-screen">
      <div className="mx-auto max-w-4xl px-6 py-16">
        <header className="mb-10">
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-accent">
            Project Vitruvian
          </p>
          <h1 className="mt-3 text-3xl font-light tracking-tight text-ink">
            Garment&ndash;body compatibility
          </h1>
          <p className="mt-3 max-w-xl text-sm leading-relaxed text-ink-muted">
            One measurement model, shared by the body and the garment &mdash; so fit
            analysis, 3D visualisation and size recommendation are three views of the
            same geometry rather than three separate systems.
          </p>
        </header>

        <div className="space-y-4">
          <BackendStatus />
          <PipelineOverview />
        </div>

        <footer className="mt-10 border-t border-border pt-5">
          <p className="text-xs leading-relaxed text-ink-faint">
            Body photographs are processed entirely in the browser. Only derived
            measurements are sent to the backend &mdash; images are never uploaded or stored.
          </p>
        </footer>
      </div>
    </div>
  )
}
