import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../lib/api/client';
import { pageParams, type Page, type PageQuery } from '../../lib/pagination';
import type { FeatureGrant, Period } from '../courses/api';

export type EnrollmentStatus = 'pending' | 'approved' | 'rejected';

/** One of the signed-in student's courses (comes with the user from /auth/me). */
export interface Enrollment {
  course: string;
  course_title: string;
  status: EnrollmentStatus;
  /** what the course opens once approved, with any limits */
  features: FeatureGrant[];
  requested_at: string | null;
  decided_at: string | null;
  note: string;
}

/** A course request on the approval screen. */
export interface CourseRequest {
  id: string;
  user_id: string;
  full_name: string;
  email: string;
  passout_year: number | null;
  branch: string | null;
  course: string;
  course_title: string;
  status: EnrollmentStatus;
  requested_at: string | null;
  decided_at: string | null;
  note: string;
}

export interface RequestFilters extends PageQuery {
  status?: EnrollmentStatus | '';
  course?: string;
}

const KEY = ['enrollments'] as const;

export function useCourseRequests(filters: RequestFilters) {
  return useQuery({
    queryKey: [...KEY, filters],
    queryFn: async () => {
      const params = { ...pageParams(filters), status: filters.status || undefined, course: filters.course || undefined };
      return (await api.get<Page<CourseRequest>>('/enrollments', { params })).data;
    },
    placeholderData: keepPreviousData,
  });
}

export function useDecideRequests() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (input: { ids: string[]; status: 'approved' | 'rejected'; note?: string }) =>
      (await api.post<{ updated: number }>('/enrollments/decide', input)).data,
    onSuccess: () => void client.invalidateQueries({ queryKey: KEY }),
  });
}

/** A feature of the course the student is working in, and what is left of its limit. */
export interface FeatureUsage {
  feature: string;
  limit: number | null;
  period: Period;
  used: number;
  /** null = unlimited */
  remaining: number | null;
}

/** Usage of the active course's limited features (refreshes after each answer). */
export function useMyUsage(enabled = true) {
  return useQuery({
    queryKey: [...KEY, 'usage'],
    queryFn: async () => (await api.get<FeatureUsage[]>('/enrollments/me/usage')).data,
    enabled,
    // Cheap, and it changes with every answer: always refetch when a screen opens.
    staleTime: 0,
  });
}

/** A student asks for more courses; each waits for approval. */
export async function requestCourses(courses: string[]): Promise<Enrollment[]> {
  return (await api.post<Enrollment[]>('/enrollments/me', { courses })).data;
}
