import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'

import { Panel } from '@/components/ui/Panel'
import { summariseValidation } from '@/lib/api'
import type { BodySite, MeasurementObservation, ValidationResponse } from '@/lib/types'
import { SITE_LABELS } from '@/lib/types'

/**
 * Recording what a tape measure said, against what the system estimated.
 *
 * This panel exists because the honest answer to "how accurate is it?" is
 * currently "nobody has checked", and the only way to change that is to make
 * checking easy. Nothing here is stored on the server: the observations live
 * in this page until they are summarised, and the study of record is a file
 * the researcher keeps.
 */

const SITES: BodySite[] = [
  'chest_girth',
  'waist_girth',
  'hip_girth',
  'shoulder_width',
  'neck_girth',
  'upper_arm_girth',
]

interface Row {
  id: number
  site: BodySite
  estimated: string
  reference: string
  subject: string
}

let nextId = 1
const blankRow = (subject: string): Row => ({
  id: nextId++,
  site: 'chest_girth',
  estimated: '',
  reference: '',
  subject,
})

export function ValidationPanel() {
  const [rows, setRows] = useState<Row[]>([blankRow('subject-1')])
  const [report, setReport] = useState<ValidationResponse | null>(null)

  const summarise = useMutation({
    mutationFn: (observations: MeasurementObservation[]) =>
      summariseValidation(observations),
    onSuccess: setReport,
  })

  const complete = rows.filter(
    (r) => Number(r.estimated) > 0 && Number(r.reference) > 0 && r.subject.trim(),
  )

  const submit = () => {
    summarise.mutate(
      complete.map((r) => ({
        site: r.site,
        estimated_cm: Number(r.estimated),
        reference_cm: Number(r.reference),
        subject_id: r.subject.trim(),
      })),
    )
  }

  const update = (id: number, patch: Partial<Row>) =>
    setRows((current) => current.map((r) => (r.id === id ? { ...r, ...patch } : r)))

  return (
    <Panel
      title="Check the measurements"
      subtitle="Tape measurement against what the system estimated"
    >
      <p className="mb-3 text-xs leading-relaxed text-ink-faint">
        Nothing here is saved. Enter what the system estimated and what a tape
        measured for the same person, and this reports the error. Five observations
        of a site are needed before a figure means anything.
      </p>

      <div className="space-y-1.5">
        <div className="flex gap-2 text-[10px] uppercase tracking-wider text-ink-faint">
          <span className="w-28">Subject</span>
          <span className="flex-1">Site</span>
          <span className="w-20">Estimated</span>
          <span className="w-20">Tape</span>
          <span className="w-14">Error</span>
        </div>

        {rows.map((row) => {
          const error =
            Number(row.estimated) > 0 && Number(row.reference) > 0
              ? Number(row.estimated) - Number(row.reference)
              : null
          return (
            <div key={row.id} className="flex items-center gap-2 flex-wrap">
              <input
                aria-label="Subject identifier"
                className="w-28 rounded border border-border bg-canvas px-1.5 py-1 text-xs text-ink"
                value={row.subject}
                onChange={(e) => update(row.id, { subject: e.target.value })}
              />
              <select
                aria-label="Measurement site"
                className="flex-1 rounded border border-border bg-canvas px-1.5 py-1 text-xs text-ink"
                value={row.site}
                onChange={(e) => update(row.id, { site: e.target.value as BodySite })}
              >
                {SITES.map((site) => (
                  <option key={site} value={site}>
                    {SITE_LABELS[site] ?? site}
                  </option>
                ))}
              </select>
              <input
                aria-label="Estimated centimetres"
                type="number"
                step="0.1"
                className="tnum w-20 rounded border border-border bg-canvas px-1.5 py-1 font-mono text-xs text-ink"
                value={row.estimated}
                onChange={(e) => update(row.id, { estimated: e.target.value })}
              />
              <input
                aria-label="Tape-measured centimetres"
                type="number"
                step="0.1"
                className="tnum w-20 rounded border border-border bg-canvas px-1.5 py-1 font-mono text-xs text-ink"
                value={row.reference}
                onChange={(e) => update(row.id, { reference: e.target.value })}
              />
              <span className="tnum w-14 font-mono text-xs text-ink-muted">
                {error === null ? '—' : `${error > 0 ? '+' : ''}${error.toFixed(1)}`}
              </span>
            </div>
          )
        })}
      </div>

      <div className="mt-3 flex items-center gap-2">
        <button
          type="button"
          className="rounded-md border border-border px-2.5 py-1 text-xs text-ink-muted hover:text-ink"
          onClick={() =>
            setRows((current) => [
              ...current,
              blankRow(current[current.length - 1]?.subject ?? 'subject-1'),
            ])
          }
        >
          Add a row
        </button>
        <button
          type="button"
          className="rounded-md border border-accent/40 bg-accent/10 px-2.5 py-1 text-xs text-accent disabled:opacity-40"
          disabled={complete.length === 0 || summarise.isPending}
          onClick={submit}
        >
          {summarise.isPending ? 'Summarising…' : `Summarise ${complete.length}`}
        </button>
      </div>

      {report && (
        <div className="mt-4 rounded-md border border-border bg-canvas px-3 py-2.5">
          <p className="text-[11px] leading-relaxed text-ink-muted">{report.status}</p>

          {report.measurement_sites.length > 0 && (
            <div className="mt-2.5 overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-[10px] uppercase tracking-wider text-ink-faint">
                  <th className="pb-1 text-left font-normal">Site</th>
                  <th className="pb-1 text-right font-normal">n</th>
                  <th className="pb-1 text-right font-normal">Mean abs</th>
                  <th className="pb-1 text-right font-normal">Bias</th>
                  <th className="pb-1 text-right font-normal">Spread</th>
                </tr>
              </thead>
              <tbody>
                {report.measurement_sites.map((site) => (
                  <tr key={site.site} className="text-ink-muted">
                    <td className="py-0.5 text-ink">{SITE_LABELS[site.site] ?? site.site}</td>
                    <td className="tnum py-0.5 text-right font-mono">{site.count}</td>
                    <td className="tnum py-0.5 text-right font-mono">
                      {site.mean_absolute_error_cm?.toFixed(2) ?? '—'}
                    </td>
                    <td className="tnum py-0.5 text-right font-mono">
                      {site.bias_cm === null ? '—' : `${site.bias_cm > 0 ? '+' : ''}${site.bias_cm.toFixed(2)}`}
                    </td>
                    <td className="tnum py-0.5 text-right font-mono">
                      {site.spread_cm?.toFixed(2) ?? '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            </div>
          )}

          {!report.reportable && report.has_data && (
            <p className="mt-2 text-[11px] leading-relaxed text-ink-faint">
              Bias and mean absolute error answer different questions. A method
              reading high on half its subjects and low on the other half has near-zero
              bias and a large mean absolute error — unbiased and unreliable. Neither
              figure is worth quoting from this few observations.
            </p>
          )}
        </div>
      )}

      {summarise.isError && (
        <p className="mt-2 text-xs text-fit-poor">
          Could not reach the validation endpoint.
        </p>
      )}
    </Panel>
  )
}
