import { useNavigate } from 'react-router'

import { cn } from '@/lib/cn'
import { useProfile } from '@/store/profile'

/**
 * Who the page thinks you are, and the two ways to change its mind.
 *
 * The name is read straight from the store and never leaves this component's
 * tree - it is not in any request payload, and there is nowhere it is
 * written. "Hi Rahul" is rendered from memory that dies with the tab.
 */

function BarButton({
  onClick,
  children,
}: {
  onClick: () => void
  children: React.ReactNode
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={cn(
        'rounded-md border border-border px-2.5 py-1 text-xs text-ink-muted',
        'transition-colors hover:border-border-strong hover:text-ink',
      )}
    >
      {children}
    </button>
  )
}

export function TopBar({ onChangeGarment }: { onChangeGarment: () => void }) {
  const navigate = useNavigate()
  const name = useProfile((s) => s.name)
  const bodyType = useProfile((s) => s.bodyType)
  const fitIntent = useProfile((s) => s.fitIntent)
  const garmentType = useProfile((s) => s.garmentType)
  const reopenOnboarding = useProfile((s) => s.reopenOnboarding)

  const editProfile = () => {
    // Deliberately keeps every answer. "Edit profile" means change one of
    // them, not start again - and a flow that discarded a capture because
    // the user wanted to fix their height would be punishing them for it.
    reopenOnboarding()
    void navigate('/')
  }

  return (
    <header className="mb-5 flex flex-wrap items-center justify-between gap-3 border-b border-border pb-4">
      <div className="min-w-0">
        <p className="font-mono text-xs uppercase tracking-[0.2em] text-accent">
          Project Vitruvian
        </p>
        <h1 className="mt-1 truncate text-xl font-light tracking-tight text-ink">
          {name ? `Hi ${name}` : 'Garment–body compatibility'}
        </h1>
        <p className="mt-0.5 text-xs text-ink-faint">
          {bodyType === 'female' ? "Women's" : "Men's"}
          {garmentType && <> &middot; {garmentType.replace(/_/g, ' ')}</>} &middot;{' '}
          {fitIntent} fit
        </p>
      </div>

      <div className="flex items-center gap-1.5">
        <BarButton onClick={onChangeGarment}>Change garment</BarButton>
        <BarButton onClick={editProfile}>Edit profile</BarButton>
      </div>
    </header>
  )
}
