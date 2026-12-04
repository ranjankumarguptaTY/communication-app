import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../lib/api/client';
import type { Page } from '../../lib/pagination';

/** The value the registration form uses for "my branch is not listed". */
export const OTHER_BRANCH = '__other__';

export interface Branch {
  id: string;
  name: string;
  active: boolean;
  created_at: string;
}

const KEY = ['branches'] as const;

/** Public: the branches a student can pick when registering. */
export function useBranchOptions() {
  return useQuery({
    queryKey: [...KEY, 'options'],
    queryFn: async () => (await api.get<string[]>('/branches/options')).data,
    staleTime: 5 * 60_000,
  });
}

export function useBranches(search: string, page: number, size = 20) {
  return useQuery({
    queryKey: [...KEY, 'list', search, page, size],
    queryFn: async () =>
      (await api.get<Page<Branch>>('/branches', { params: { search: search || undefined, page, size } })).data,
    placeholderData: keepPreviousData,
  });
}

function useInvalidate() {
  const queryClient = useQueryClient();
  return () => queryClient.invalidateQueries({ queryKey: KEY });
}

export function useCreateBranch() {
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: async (name: string) => (await api.post<Branch>('/branches', { name })).data,
    onSuccess: invalidate,
  });
}

export function useUpdateBranch() {
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: async ({ id, ...body }: { id: string; name?: string; active?: boolean }) =>
      (await api.patch<Branch>(`/branches/${id}`, body)).data,
    onSuccess: invalidate,
  });
}

export function useDeleteBranch() {
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: async (id: string) => {
      await api.delete(`/branches/${id}`);
    },
    onSuccess: invalidate,
  });
}
