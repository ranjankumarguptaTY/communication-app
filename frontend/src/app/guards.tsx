import type { ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router';

import { LoadingBlock } from '../components/ui/States';
import type { User } from '../features/auth/types';
import { useAuthStore } from '../features/auth/store';
import { useCourse } from '../features/enrollments/activeCourse';
import { homeFor } from './home';
import { ROUTES } from './routes';

/**
 * Blocks a route until the session is known; then redirects if not signed in,
 * or to the user's own home when `allow` (a permission check) says no.
 */
export function RequireAuth({ children, allow }: { children: ReactNode; allow?: (user: User) => boolean }) {
  const { user, status } = useAuthStore();
  const location = useLocation();

  if (status === 'loading') return <LoadingBlock label="Checking your session..." />;
  if (status === 'anonymous' || !user) {
    return <Navigate to={ROUTES.signIn} replace state={{ from: location.pathname }} />;
  }
  if (user.must_change_password) return <Navigate to={ROUTES.setPassword} replace />;
  if (allow && !allow(user)) {
    const home = homeFor(user);
    return <Navigate to={home === location.pathname ? ROUTES.dashboard : home} replace />;
  }
  return <>{children}</>;
}

/** Only for a signed-in user still on the temporary password an admin gave them. */
export function RequireTemporaryPassword({ children }: { children: ReactNode }) {
  const { user, status } = useAuthStore();
  if (status === 'loading') return <LoadingBlock label="Checking your session..." />;
  if (status === 'anonymous' || !user) return <Navigate to={ROUTES.signIn} replace />;
  if (!user.must_change_password) return <Navigate to={homeFor(user)} replace />;
  return <>{children}</>;
}

/** Keeps signed-in users away from sign-in / sign-up. */
export function RequireAnonymous({ children }: { children: ReactNode }) {
  const { user, status } = useAuthStore();
  if (status === 'loading') return <LoadingBlock />;
  if (user) return <Navigate to={homeFor(user)} replace />;
  return <>{children}</>;
}

/** A student with more than one course picks one before the home screen. */
export function ChoiceFirst({ page }: { page: ReactNode }) {
  const { needsChoice } = useCourse();
  if (needsChoice) return <Navigate to={ROUTES.chooseCourse} replace />;
  return <>{page}</>;
}
