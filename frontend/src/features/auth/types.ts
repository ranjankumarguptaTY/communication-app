export type Role = 'learner' | 'institution_admin' | 'super_admin';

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
}
