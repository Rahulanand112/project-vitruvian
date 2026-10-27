import { Suspense, type ReactNode } from 'react'

/**
 * A boundary for the parts of this app that are expensive to download.
 *
 * Three libraries dominate the bundle and none of them is needed to answer
 * a question: three.js draws the body, MediaPipe measures a photograph, and
 * zxing reads a barcode. Loading all three before the first screen meant
 * onboarding - seven text questions - pulling down a WebGL renderer and a
 * pose model it never uses.
 *
 * The fallback deliberately reserves the space the component will occupy
 * rather than collapsing to nothing, so the page does not jump when the
 * chunk arrives.
 */
export function Deferred({
  children,
  label,
  minHeight,
}: {
  children: ReactNode
  label: string
  minHeight?: string
}) {
  return (
    <Suspense
      fallback={
        <div
          role="status"
          aria-live="polite"
          style={minHeight ? { minHeight } : undefined}
          className="flex items-center justify-center rounded-md border border-border bg-canvas px-4 py-6"
        >
          <p className="text-sm text-ink-faint">{label}</p>
        </div>
      }
    >
      {children}
    </Suspense>
  )
}
