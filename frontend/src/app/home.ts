import { canUseAdmin, canUseOrganization } from '../features/auth/permissions';
import type { User } from '../features/auth/types';
import { navFor } from '../layouts/navigation';
import { ROUTES } from './routes';

/** Where a user lands after signing in: their console, or the learner app. */
export function homeFor(user: User): string {
  if (canUseAdmin(user)) return ROUTES.admin;
  // Organisation staff start on the first page their permissions open.
  if (canUseOrganization(user)) return navFor('institution', user)[0]?.to ?? ROUTES.institution;
  return ROUTES.dashboard;
}
