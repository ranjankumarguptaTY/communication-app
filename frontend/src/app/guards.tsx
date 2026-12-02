import type { ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router';

import { LoadingBlock } from '../components/ui/States';
import type { Role } from '../features/auth/types';
import { useAuthStore } from '../features/auth/store';
import { ROUTES } from './routes';

/** Blocks a route until the session is known; then redirects if not signed in. */
export function RequireAuth({ children, roles }: { children: ReactNode; roles?: Role[] }) {
  const { user, status } = useAuthStore();
  const location = useLocation();

  if (status === 'loading') return <LoadingBlock label="Checking your session…" />;
  if (status === 'anonymous' || !user) {
    return <Navigate to={ROUTES.signIn} replace state={{ from: location.pathname }} />;
  }
  if (roles && !roles.includes(user.role)) return <Navigate to={ROUTES.dashboard} replace />;
  return <>{children}</>;
}

/** Keeps signed-in users away from sign-in / sign-up. */
export function RequireAnonymous({ children }: { children: ReactNode }) {
  const { user, status } = useAuthStore();
  if (status === 'loading') return <LoadingBlock />;
  if (user) {
    const home =
      user.role === 'super_admin'
        ? ROUTES.admin
        : user.role === 'institution_admin'
          ? ROUTES.institution
          : ROUTES.dashboard;
    return <Navigate to={home} replace />;
  }
  return <>{children}</>;
}
