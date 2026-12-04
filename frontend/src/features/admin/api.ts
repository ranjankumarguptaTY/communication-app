import { keepPreviousData, useQuery } from '@tanstack/react-query';

import { api } from '../../lib/api/client';
import { pageParams, type Page, type PageQuery } from '../../lib/pagination';
import type { Role, User } from '../auth/types';
import type { Institution } from '../institution/api';

export interface AdminUser extends Omit<User, 'subscription' | 'organization' | 'permissions'> {
  subscription?: never;
}

export interface CreatedInstitution {
  institution: Institution;
  admin_email: string;
  temporary_password: string;
}

export async function fetchInstitutions(query: PageQuery): Promise<Page<Institution>> {
  const { data } = await api.get<Page<Institution>>('/institutions', { params: pageParams(query) });
  return data;
}

export async function createInstitution(payload: {
  name: string;
  contact_email: string;
  seats: number;
  admin_full_name: string;
}): Promise<CreatedInstitution> {
  const { data } = await api.post<CreatedInstitution>('/institutions', payload);
  return data;
}

export interface UserFilters extends PageQuery {
  role?: Role | '';
}

export async function fetchUsers(filters: UserFilters): Promise<Page<AdminUser>> {
  const { data } = await api.get<Page<AdminUser>>('/users', {
    params: { ...pageParams(filters), role: filters.role || undefined },
  });
  return data;
}

/** Suspend or restore an account. Roles of staff change through the staff API. */
export async function setUserActive(userId: string, isActive: boolean): Promise<AdminUser> {
  const { data } = await api.patch<AdminUser>(`/users/${userId}`, { is_active: isActive });
  return data;
}

export async function grantSubscription(userId: string, planId: string): Promise<void> {
  await api.post('/subscriptions/grant', { user_id: userId, plan_id: planId });
}

export function useInstitutions(query: PageQuery) {
  return useQuery({
    queryKey: ['admin', 'institutions', query],
    queryFn: () => fetchInstitutions(query),
    placeholderData: keepPreviousData,
  });
}

export function useAdminUsers(filters: UserFilters) {
  return useQuery({
    queryKey: ['admin', 'users', filters],
    queryFn: () => fetchUsers(filters),
    placeholderData: keepPreviousData,
  });
}
