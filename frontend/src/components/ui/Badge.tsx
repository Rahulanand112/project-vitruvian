import type { ReactNode } from 'react'

import { cn } from '@/lib/cn'
import type { FitClassification, GarmentProvenance, MeasurementSource } from '@/lib/types'

type Tone = 'neutral' | 'info' | 'verified' | 'warn' | 'bad'

const TONE_STYLES: Record<Tone, string> = {
  neutral: 'text-ink-faint border-border-strong bg-surface-raised',
  info: 'text-accent border-accent/30 bg-accent/10',
  verified: 'text-fit-excellent border-fit-excellent/30 bg-fit-excellent/10',
  warn: 'text-fit-borderline border-fit-borderline/30 bg-fit-borderline/10',
  bad: 'text-fit-critical border-fit-critical/30 bg-fit-critical/10',
}

export function Badge({
  tone = 'neutral',
  children,
  title,
  className,
}: {
  tone?: Tone
  children: ReactNode
  title?: string
  className?: string
}) {
  return (
    <span
      title={title}
      className={cn(
        'inline-flex shrink-0 items-center rounded-full border px-2 py-0.5',
        'font-mono text-[10px] uppercase tracking-wider',
        TONE_STYLES[tone],
        className,
      )}
    >
      {children}
    </span>
  )
}

/**
 * Where a body measurement came from.
 *
 * An estimate and a tape measurement are different claims, and the interface
 * has to say which is which everywhere a number appears.
 */
export function SourceBadge({ source }: { source: MeasurementSource }) {
  const config: Record<MeasurementSource, { tone: Tone; label: string; title: string }> = {
    estimated: {
      tone: 'info',
      label: 'estimated',
      title: 'Derived from your photographs or from typical proportions. Not measured.',
    },
    user_confirmed: {
      tone: 'neutral',
      label: 'confirmed',
      title: 'An estimate you reviewed and accepted.',
    },
    tape_measured: {
      tone: 'verified',
      label: 'measured',
      title: 'A value you entered from a tape measurement.',
    },
  }
  const { tone, label, title } = config[source]
  return (
    <Badge tone={tone} title={title}>
      {label}
    </Badge>
  )
}

/** Where a garment measurement came from. */
export function ProvenanceBadge({ provenance }: { provenance: GarmentProvenance }) {
  const config: Record<GarmentProvenance, { tone: Tone; label: string; title: string }> = {
    official_size_chart: {
      tone: 'verified',
      label: 'size chart',
      title: "Transcribed from the brand's published size guide.",
    },
    physically_measured: {
      tone: 'verified',
      label: 'measured',
      title: 'Measured from the actual garment with a tape.',
    },
    user_entered: {
      tone: 'neutral',
      label: 'user entered',
      title: 'Supplied by a user and not independently verified.',
    },
    synthetic_demo: {
      tone: 'warn',
      label: 'demo data',
      title:
        'Constructed for demonstration. The brand is fictional and these numbers describe no real product.',
    },
  }
  const { tone, label, title } = config[provenance]
  return (
    <Badge tone={tone} title={title}>
      {label}
    </Badge>
  )
}

const CLASSIFICATION_TONE: Record<FitClassification, Tone> = {
  good: 'verified',
  tight: 'warn',
  loose: 'warn',
  too_tight: 'bad',
  too_loose: 'bad',
}

export function FitBadge({ classification }: { classification: FitClassification }) {
  return (
    <Badge tone={CLASSIFICATION_TONE[classification]}>
      {classification.replace(/_/g, ' ')}
    </Badge>
  )
}
