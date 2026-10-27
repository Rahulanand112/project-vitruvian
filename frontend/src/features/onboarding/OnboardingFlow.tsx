import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router'

import { Panel } from '@/components/ui/Panel'
import {
  BodyTypeStep,
  FitIntentStep,
  GarmentTypeStep,
  HeightStep,
  NameStep,
  PhotosStep,
  ReviewStep,
} from '@/features/onboarding/steps'
import { cn } from '@/lib/cn'
import { useProfile } from '@/store/profile'

/**
 * Getting from nothing to a body the fit engine can work with.
 *
 * Seven questions, each on its own screen, in the order the answers depend on
 * each other: the body type decides which garment types exist and which
 * proportions a height is turned into, so it is asked before either.
 *
 * Nothing is submitted at the end. Each step writes to the profile store as
 * it is answered, so going back shows what you said and changing it takes
 * effect immediately - including the parts that cascade, like a height change
 * rescaling the estimates derived from the old one.
 */

interface Step {
  id: string
  title: string
  question: string
  render: () => React.ReactNode
  /** Why the user cannot continue yet, or null when they can. */
  blocked: (state: ReturnType<typeof useProfile.getState>) => string | null
}

const STEPS: Step[] = [
  {
    id: 'name',
    title: 'Your name',
    question: 'What should I call you?',
    render: () => <NameStep />,
    blocked: (state) =>
      state.name.trim().length === 0 ? 'Enter a name to continue.' : null,
  },
  {
    id: 'body-type',
    title: 'Body model',
    question: 'Which set of proportions should I measure you against?',
    render: () => <BodyTypeStep />,
    blocked: () => null,
  },
  {
    id: 'height',
    title: 'Height',
    question: 'How tall are you?',
    render: () => <HeightStep />,
    blocked: () => null,
  },
  {
    id: 'garment',
    title: 'Garment',
    question: 'What are you shopping for?',
    render: () => <GarmentTypeStep />,
    blocked: (state) =>
      state.garmentType === null ? 'Choose what you are shopping for.' : null,
  },
  {
    id: 'fit',
    title: 'Fit',
    question: 'How do you like things to fit?',
    render: () => <FitIntentStep />,
    blocked: () => null,
  },
  {
    id: 'photos',
    title: 'Photographs',
    question: 'Shall I measure you from photographs?',
    render: () => <PhotosStep />,
    blocked: () => null,
  },
  {
    id: 'review',
    title: 'Review',
    question: 'Does this look right?',
    render: () => <ReviewStep />,
    blocked: () => null,
  },
]

function Progress({ index }: { index: number }) {
  return (
    <ol className="flex flex-wrap items-center gap-1.5" aria-label="Progress">
      {STEPS.map((step, i) => (
        <li key={step.id} className="flex items-center gap-1.5">
          <span
            aria-current={i === index ? 'step' : undefined}
            className={cn(
              'rounded-full px-2 py-0.5 text-[10px] uppercase tracking-wider transition-colors',
              i === index
                ? 'bg-accent/15 text-accent'
                : i < index
                  ? 'text-fit-excellent'
                  : 'text-ink-faint',
            )}
          >
            {step.title}
          </span>
          {i < STEPS.length - 1 && (
            <span aria-hidden className="text-ink-faint">
              &rsaquo;
            </span>
          )}
        </li>
      ))}
    </ol>
  )
}

export default function OnboardingFlow() {
  const navigate = useNavigate()
  const completeOnboarding = useProfile((s) => s.completeOnboarding)

  // Subscribing to the whole store: every step reads a different slice of it
  // and the blocking rules span several, so a narrow selector here would
  // just be a list of everything.
  const state = useProfile()

  const [index, setIndex] = useState(0)
  const [attempted, setAttempted] = useState(false)

  const step = STEPS[index]!
  const blocked = useMemo(() => step.blocked(state), [step, state])
  const isLast = index === STEPS.length - 1

  const back = () => {
    setAttempted(false)
    setIndex((i) => Math.max(0, i - 1))
  }

  const next = () => {
    if (blocked !== null) {
      setAttempted(true)
      return
    }
    setAttempted(false)
    if (isLast) {
      completeOnboarding()
      void navigate('/app')
      return
    }
    setIndex((i) => Math.min(STEPS.length - 1, i + 1))
  }

  return (
    <div className="min-h-screen">
      <div className="mx-auto max-w-[640px] px-6 py-10">
        <header className="mb-6">
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-accent">
            Project Vitruvian
          </p>
          <h1 className="mt-2 text-2xl font-light tracking-tight text-ink">
            Garment&ndash;body compatibility
          </h1>
          <p className="mt-2 max-w-prose text-xs leading-relaxed text-ink-faint">
            A few questions, then a body the fit engine can compare garments against.
            Your photographs are processed in this browser and never uploaded.
          </p>
        </header>

        <div className="mb-4">
          <Progress index={index} />
        </div>

        <Panel
          title={step.question}
          subtitle={`Step ${index + 1} of ${STEPS.length}`}
        >
          {step.render()}

          {attempted && blocked !== null && (
            <p role="alert" className="mt-3 text-xs text-fit-poor">
              {blocked}
            </p>
          )}

          <div className="mt-5 flex items-center justify-between gap-3">
            <button
              type="button"
              onClick={back}
              disabled={index === 0}
              className={cn(
                'rounded-md border px-3 py-1.5 text-sm transition-colors',
                index === 0
                  ? 'cursor-not-allowed border-border text-ink-faint'
                  : 'border-border text-ink-muted hover:border-border-strong hover:text-ink',
              )}
            >
              Back
            </button>

            <div className="flex items-center gap-2">
              {step.id === 'photos' && (
                <button
                  type="button"
                  onClick={next}
                  className="rounded-md border border-border px-3 py-1.5 text-sm text-ink-muted transition-colors hover:border-border-strong hover:text-ink"
                >
                  Skip
                </button>
              )}
              <button
                type="button"
                onClick={next}
                aria-disabled={blocked !== null}
                className={cn(
                  'rounded-md border px-4 py-1.5 text-sm transition-colors',
                  blocked !== null
                    ? 'border-border text-ink-faint'
                    : 'border-accent bg-accent/10 text-accent hover:bg-accent/20',
                )}
              >
                {isLast ? 'Start fitting' : 'Continue'}
              </button>
            </div>
          </div>
        </Panel>

        <footer className="mt-6">
          <p className="text-xs leading-relaxed text-ink-faint">
            Nothing you enter is stored. Your name and photographs stay in this browser
            tab; your measurements are sent to be compared against garments and are
            discarded immediately after. Reloading the page starts again, because there
            is nowhere to keep any of this that would not also be somewhere to lose it.
          </p>
        </footer>
      </div>
    </div>
  )
}
