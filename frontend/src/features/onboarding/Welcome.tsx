import { cn } from '@/lib/cn'

/**
 * The first thing anyone sees.
 *
 * It has one job: say what this does and why it is different, in the time
 * somebody gives a page before deciding whether to continue. Not the
 * technology - anybody can render a 3D avatar - but the claim: two people
 * with the same chest measurement can need different sizes, and a size chart
 * has no way to know that.
 *
 * Visually it is the brand palette rather than the workspace one, and
 * deliberately so. Beyond this screen, colour carries fit verdicts and has to
 * be read carefully; here there are no verdicts to confuse, so the page can
 * be warm. Somebody who sees both should be able to tell they are in a
 * different mode without being told.
 */

const POINTS: { title: string; body: string; tone: 'brand' | 'rose' | 'cyan' }[] = [
  {
    title: 'It compares shapes, not labels',
    body:
      'Your body and the garment are both held as a stack of cross-sections, ' +
      'and the fit is the geometry between them. That is how two people with ' +
      'the same chest can get different answers.',
    tone: 'brand',
  },
  {
    title: 'Your photographs never leave this device',
    body:
      'Pose detection and silhouette extraction run in your browser. What ' +
      'reaches the server is a list of widths - there is no field in the API ' +
      'that could carry an image.',
    tone: 'rose',
  },
  {
    title: 'It tells you what it does not know',
    body:
      'Every measurement carries where it came from and how far it can be ' +
      'trusted. Nothing here claims an accuracy figure, because none has been ' +
      'measured.',
    tone: 'cyan',
  },
]

const TONE_RING: Record<string, string> = {
  brand: 'ring-brand/40 bg-brand/10',
  rose: 'ring-brand-rose/40 bg-brand-rose/10',
  cyan: 'ring-brand-cyan/40 bg-brand-cyan/10',
}

const TONE_TEXT: Record<string, string> = {
  brand: 'text-brand',
  rose: 'text-brand-rose',
  cyan: 'text-brand-cyan',
}

export function Welcome({ onStart }: { onStart: () => void }) {
  return (
    <div className="brand-wash min-h-screen">
      <div className="mx-auto max-w-[1080px] px-6 py-10 sm:py-16">
        <p className="font-mono text-xs uppercase tracking-[0.25em] text-brand">
          Project Vitruvian
        </p>

        <div className="mt-10 sm:mt-16">
          <h1 className="max-w-[18ch] text-4xl font-light leading-[1.1] tracking-tight text-ink sm:text-6xl">
            Will it actually{' '}
            <span className="brand-gradient-text font-normal">fit you</span>?
          </h1>

          <p className="mt-6 max-w-[52ch] text-base leading-relaxed text-ink-muted sm:text-lg">
            A size chart maps your chest to a letter. It cannot tell that two
            people with the same chest need different sizes &mdash; because it
            never looks at anything else. This does.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-4">
            <button
              type="button"
              onClick={onStart}
              className={cn(
                'rounded-full px-7 py-3 text-sm font-medium text-ink',
                'bg-gradient-to-r from-brand-deep via-brand to-brand-rose',
                'shadow-lg shadow-brand-deep/30 transition-transform',
                'hover:scale-[1.02] focus-visible:outline-2 focus-visible:outline-offset-2',
                'focus-visible:outline-brand-cyan active:scale-[0.99]',
              )}
            >
              Measure me
            </button>
            <span className="text-xs text-ink-faint">
              Seven questions. Nothing is stored.
            </span>
          </div>
        </div>

        <div className="mt-14 grid gap-4 sm:mt-20 sm:grid-cols-3">
          {POINTS.map((point) => (
            <div
              key={point.title}
              className={cn(
                'rounded-panel p-5 ring-1 backdrop-blur-sm',
                TONE_RING[point.tone],
              )}
            >
              <h2 className={cn('text-sm font-medium', TONE_TEXT[point.tone])}>
                {point.title}
              </h2>
              <p className="mt-2 text-xs leading-relaxed text-ink-muted">{point.body}</p>
            </div>
          ))}
        </div>

        <footer className="mt-14 border-t border-brand-border pt-6">
          <p className="max-w-[70ch] text-xs leading-relaxed text-ink-faint">
            A final-year engineering project. The garments in its catalogue are
            invented and labelled as such, and no measurement it produces has yet
            been checked against a tape on a real person &mdash; so it reports
            confidence rather than accuracy, everywhere, by design.
          </p>
        </footer>
      </div>
    </div>
  )
}
