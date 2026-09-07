import { cn } from '@/lib/cn'

export type Status = 'online' | 'offline' | 'pending'

const STATUS_STYLES: Record<Status, string> = {
  online: 'bg-fit-excellent',
  offline: 'bg-fit-critical',
  pending: 'bg-ink-faint animate-pulse',
}

export function StatusDot({ status, className }: { status: Status; className?: string }) {
  return (
    <span
      role="status"
      aria-label={status}
      className={cn('inline-block size-2 shrink-0 rounded-full', STATUS_STYLES[status], className)}
    />
  )
}
