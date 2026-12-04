import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../lib/api/client';
import { pageParams, type Page, type PageQuery } from '../../lib/pagination';
import type { ManagementRole } from '../auth/types';

/** The application's own team, as an organisation id. */
export const PLATFORM_ORG = 'platform';

export interface Staff {
  id: string;
  email: string;
  full_name: string;
  role: ManagementRole;
  organization_id: string;
  organization_name: string;
  is_platform: boolean;
  is_active: boolean;
  created_at: string;
}

export interface StaffCreated {
  staff: Staff;
  temporary_password: string;
}

export interface OrgOption {
  id: string;
  name: string;
  is_platform: boolean;
}

export interface StaffQuery extends PageQuery {
  organization?: string;
  role?: ManagementRole | '';
}

export const ROLE_LABELS: Record<ManagementRole, string> = {
  admin: 'Admin',
  manager: 'Manager',
  trainer: 'Trainer',
};

const KEY = ['staff'] as const;

export function useStaff(query: StaffQuery) {
  return useQuery({
    queryKey: [...KEY, 'list', query],
    queryFn: async () =>
      (
        await api.get<Page<Staff>>('/staff', {
          params: {
            ...pageParams(query),
            organization: query.organization || undefined,
            role: query.role || undefined,
          },
        })
      ).data,
    placeholderData: keepPreviousData,
  });
}

/** Organisations staff can be placed in; `enabled` only for cross-org (platform) staff. */
export function useStaffOrganizations(search: string, enabled: boolean) {
  return useQuery({
    queryKey: [...KEY, 'organizations', search],
    queryFn: async () =>
      (await api.get<OrgOption[]>('/staff/organizations', { params: { search: search || undefined } })).data,
    enabled,
    placeholderData: keepPreviousData,
  });
}

export function useCreateStaff() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: {
      email: string;
      full_name: string;
      role: ManagementRole;
      organization_id?: string;
    }) => (await api.post<StaffCreated>('/staff', payload)).data,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: KEY }),
  });
}

export function useUpdateStaff() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ id, ...payload }: { id: string; role?: ManagementRole; is_active?: boolean }) =>
      (await api.patch<Staff>(`/staff/${id}`, payload)).data,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: KEY }),
  });
}
