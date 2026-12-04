import type { Enrollment } from '../enrollments/api';

export type Role = 'super_admin' | 'admin' | 'manager' | 'trainer' | 'learner';
export type ManagementRole = 'admin' | 'manager' | 'trainer';
export const MANAGEMENT_ROLES: ManagementRole[] = ['admin', 'manager', 'trainer'];

/** Ordered: none < read < write < full. */
export type Level = 'none' | 'read' | 'write' | 'full';

export interface OrganizationRef {
  id: string;
  name: string;
  is_platform: boolean;
}

export interface SubscriptionStatus {
  active: boolean;
  plan_id: string | null;
  ends_at: string | null;
  source: string | null;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: Role;
  institution_id: string | null;
  group_ids: string[];
  is_active: boolean;
  must_change_password: boolean;
  created_at: string;
  subscription: SubscriptionStatus;
  organization: OrganizationRef | null;
  /** Effective level per feature key, already scoped by the server. */
  permissions: Record<string, Level>;
  /** Students: every course they asked for, with its status. Empty for staff. */
  enrollments: Enrollment[];
  passout_year?: number | null;
  branch?: string | null;
  level?: 'beginner' | 'intermediate' | 'advanced' | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface Credentials {
  email: string;
  password: string;
}

export interface RegisterPayload extends Credentials {
  full_name: string;
  courses: string[];
  passout_year: number;
  /** A listed branch, or with `branch_other` the name the student typed. */
  branch: string;
  branch_other: boolean;
}
