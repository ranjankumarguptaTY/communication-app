import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../lib/api/client';

/** What a course can open. Each feature is a set of screens (and a menu item); the list is fixed in code. */
export type Feature =
  | 'practice'
  | 'tests'
  | 'hr_interview'
  | 'group_discussion'
  | 'certificate'
  | 'ielts_listening'
  | 'ielts_reading'
  | 'ielts_writing'
  | 'ielts_speaking';

export const IELTS_FEATURES: Feature[] = ['ielts_listening', 'ielts_reading', 'ielts_writing', 'ielts_speaking'];

export type Period = 'day' | 'week' | 'month' | 'total';
export const PERIOD_LABELS: Record<Period, string> = { day: 'a day', week: 'a week', month: 'a month', total: 'in all' };
export const PERIOD_NOW: Record<Period, string> = { day: 'today', week: 'this week', month: 'this month', total: 'in all' };

/** A feature a course gives, with an optional usage limit per period. */
export interface FeatureGrant {
  feature: Feature;
  limit: number | null;
  period: Period;
}

export interface OpenCourse {
  key: string;
  title: string;
  description: string;
}

export interface Course extends OpenCourse {
  features: FeatureGrant[];
  question_pools: string[];
  open_for_registration: boolean;
  active: boolean;
  order: number;
}

export interface FeatureInfo {
  key: Feature;
  label: string;
  description: string;
  /** what a limit counts; null = cannot be limited */
  unit: string | null;
}

export interface CoursesResponse {
  courses: Course[];
  features: FeatureInfo[];
}

export type CourseInput = Omit<Course, 'key'> & { key?: string };

const KEY = ['courses'] as const;

/** Public: courses a student can pick when registering. */
export function useOpenCourses() {
  return useQuery({
    queryKey: [...KEY, 'open'],
    queryFn: async () => (await api.get<OpenCourse[]>('/courses/open')).data,
    staleTime: 5 * 60_000,
  });
}

/** Signed in: active courses to pick from (staff see closed-for-registration ones too). */
export function useCourseOptions() {
  return useQuery({
    queryKey: [...KEY, 'options'],
    queryFn: async () => (await api.get<OpenCourse[]>('/courses/options')).data,
    staleTime: 5 * 60_000,
  });
}

/** Course key -> title, falling back to the key. */
export function courseTitle(options: OpenCourse[] | undefined, key: string): string {
  return options?.find((c) => c.key === key)?.title ?? key;
}

/** Admin: every course with what it opens. */
export function useCourses(enabled = true) {
  return useQuery({
    queryKey: KEY,
    queryFn: async () => (await api.get<CoursesResponse>('/courses')).data,
    enabled,
  });
}

export function useSaveCourse() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async ({ key, input, isNew }: { key: string; input: CourseInput; isNew: boolean }) =>
      isNew
        ? (await api.post<Course>('/courses', { ...input, key })).data
        : (await api.patch<Course>(`/courses/${key}`, input)).data,
    onSuccess: () => void client.invalidateQueries({ queryKey: KEY }),
  });
}
