import type { ReactNode } from 'react'

import { cn } from '@/lib/cn'

interface PanelProps {
  title?: string
  subtitle?: string
  actions?: ReactNode
  children: ReactNode
  className?: string
  /** Overrides the content padding, for children that manage their own box. */
  bodyClassName?: string
}

/** A titled content surface. The base container for every screen region. */
export function Panel({
  title,
  subtitle,
  actions,
  children,
  className,
  bodyClassName,
}: PanelProps) {
  return (
    <section
      className={cn(
        // min-w-0: a grid or flex item defaults to min-width:auto, so a wide
        // table inside a panel pushes the whole column past the viewport
        // instead of scrolling within it. This is the one place to stop that.
        'min-w-0 rounded-panel border border-border bg-surface',
        className,
      )}
    >
      {(title ?? actions) && (
        <header className="flex flex-wrap items-start justify-between gap-3 border-b border-border px-5 py-4">
          <div className="min-w-0">
            {title && <h2 className="text-sm font-medium tracking-wide text-ink">{title}</h2>}
            {subtitle && <p className="mt-0.5 text-xs text-ink-muted">{subtitle}</p>}
          </div>
          {actions}
        </header>
      )}
      <div className={cn('min-w-0 px-5 py-4', bodyClassName)}>{children}</div>
    </section>
  )
}
