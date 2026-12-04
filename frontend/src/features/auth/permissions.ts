import { useAuthStore } from './store';
import type { Level, User } from './types';

/**
 * Client-side mirror of the server's permission checks. It only decides what
 * to show; the API enforces every rule again.
 */
const RANK: Record<Level, number> = { none: 0, read: 1, write: 2, full: 3 };

export function can(user: User | null, feature: string, level: Level = 'read'): boolean {
  if (!user) return false;
  const held = user.permissions[feature] ?? 'none';
  return RANK[held] >= RANK[level];
}

export const isSuperAdmin = (user: User | null): boolean => user?.role === 'super_admin';

/** Staff of the application's own (hidden) organisation, or the super admin. */
export function isPlatformStaff(user: User | null): boolean {
  return isSuperAdmin(user) || Boolean(user?.organization?.is_platform);
}

/** Staff working inside a customer organisation. */
export function isOrganizationStaff(user: User | null): boolean {
  return Boolean(user && user.role !== 'learner' && user.organization && !user.organization.is_platform);
}

/** Feature keys that make up each console; a console is shown if any is readable. */
export const ADMIN_FEATURES = ['organizations', 'catalog', 'questions', 'accounts', 'platform_staff', 'branches'] as const;
export const ORGANIZATION_FEATURES = ['analytics', 'groups', 'learners', 'tests', 'staff', 'enrollments'] as const;

export function canUseAdmin(user: User | null): boolean {
  return isSuperAdmin(user) || (isPlatformStaff(user) && ADMIN_FEATURES.some((f) => can(user, f)));
}

/**
 * The organisation console: staff of a customer organisation, and staff of the
 * application's own organisation, which holds the students who registered themselves.
 */
export function canUseOrganization(user: User | null): boolean {
  const staff = isOrganizationStaff(user) || isPlatformStaff(user);
  return staff && user?.role !== 'learner' && ORGANIZATION_FEATURES.some((f) => can(user, f));
}

export function usePermission(feature: string, level: Level = 'read'): boolean {
  const user = useAuthStore((state) => state.user);
  return can(user, feature, level);
}
