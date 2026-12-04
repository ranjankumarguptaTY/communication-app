import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../lib/api/client';
import type { Level, ManagementRole } from '../auth/types';

/** One permission toggle: a feature and the levels it supports. */
export interface FeatureDef {
  key: string;
  label: string;
  description: string;
  scope: 'platform' | 'organization' | 'any';
  levels: Level[];
}

export interface RoleGrants {
  role: ManagementRole;
  grants: Record<string, Level>;
}

export interface AccessMatrix {
  features: FeatureDef[];
  roles: RoleGrants[];
}

const MATRIX_KEY = ['admin', 'access-matrix'] as const;

export function useAccessMatrix() {
  return useQuery({
    queryKey: MATRIX_KEY,
    queryFn: async () => (await api.get<AccessMatrix>('/access/matrix')).data,
  });
}

export function useSaveRoleGrants() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ role, grants }: RoleGrants) =>
      (await api.put<AccessMatrix>(`/access/matrix/${role}`, { grants })).data,
    onSuccess: (matrix) => queryClient.setQueryData(MATRIX_KEY, matrix),
  });
}
