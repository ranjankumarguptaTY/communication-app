import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../lib/api/client';
import type { Attempt, Exercise, ModuleProgress, PracticeResult, SubmissionPayload } from './types';

export async function fetchProgress(): Promise<ModuleProgress[]> {
  const { data } = await api.get<ModuleProgress[]>('/practice/progress');
  return data;
}

export async function fetchNextExercise(moduleKey: string): Promise<Exercise> {
  const { data } = await api.get<Exercise>(`/practice/${moduleKey}/next`);
  return data;
}

export async function submitPractice(
  moduleKey: string,
  payload: SubmissionPayload,
): Promise<PracticeResult> {
  const { data } = await api.post<PracticeResult>(`/practice/${moduleKey}/submit`, payload);
  return data;
}

export async function fetchHistory(moduleKey?: string, limit = 20): Promise<Attempt[]> {
  const { data } = await api.get<{ items: Attempt[] }>('/practice/history', {
    params: { module: moduleKey, limit },
  });
  return data.items;
}

export function useProgress() {
  return useQuery({ queryKey: ['practice', 'progress'], queryFn: fetchProgress });
}

export function useHistory(moduleKey?: string, limit = 20) {
  return useQuery({
    queryKey: ['practice', 'history', moduleKey ?? 'all', limit],
    queryFn: () => fetchHistory(moduleKey, limit),
  });
}

export function useSubmitPractice(moduleKey: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: SubmissionPayload) => submitPractice(moduleKey, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['practice', 'progress'] });
      void queryClient.invalidateQueries({ queryKey: ['aps', 'eligibility'] });
    },
  });
}
