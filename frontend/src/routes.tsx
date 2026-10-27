import { Navigate, Route, Routes } from 'react-router'

import App from '@/App'
import OnboardingFlow from '@/features/onboarding/OnboardingFlow'
import { useProfile } from '@/store/profile'

/**
 * Two routes: the questions, and the workspace.
 *
 * The guard exists because the workspace assumes answers. Without a garment
 * type there is nothing to compute ease targets against, and without a body
 * type the catalogue would be filtered to a wardrobe nobody chose - so
 * arriving at `/app` directly, from a bookmark or a reload, sends you back to
 * be asked rather than showing a page built on defaults you never saw.
 *
 * `replace` on the redirect keeps the back button working: without it, going
 * back from onboarding would return to `/app`, be redirected again, and trap
 * the user in a loop they cannot leave.
 */

function RequireOnboarding({ children }: { children: React.ReactNode }) {
  const onboarded = useProfile((s) => s.onboarded)
  if (!onboarded) return <Navigate to="/" replace />
  return <>{children}</>
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<OnboardingFlow />} />
      <Route
        path="/app"
        element={
          <RequireOnboarding>
            <App />
          </RequireOnboarding>
        }
      />
      {/* Anything else is a mistyped URL, not a page. */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
