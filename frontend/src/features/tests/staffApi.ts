import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../lib/api/client';
import { pageParams, type Page } from '../../lib/pagination';
import type { Difficulty, QuestionRow, QuestionType } from '../questions/types';

/** Tests built by organisation staff (feature `tests`) and assigned to students. */
export interface DifficultyCounts {
  easy: number;
  medium: number;
  hard: number;
}

export interface SectionRules {
  component?: string | null;
  module?: string | null;
  area?: string | null;
  topic?: string | null;
  type?: QuestionType | null;
  counts: DifficultyCounts;
}

export interface SectionInput {
  name: string;
  mode: 'manual' | 'automatic';
  question_ids: string[];
  rules: SectionRules | null;
}

export interface Assignment {
  all_students: boolean;
  group_ids: string[];
  passout_years: number[];
  branches: string[];
}

export interface TestSettings {
  show_result: boolean;
  show_answers: boolean;
  shuffle_questions: boolean;
  starts_at: string | null;
  ends_at: string | null;
}

export interface TestInput extends TestSettings {
  /** the course the test belongs to: its questions come from that course's pools */
  course: string;
  title: string;
  description: string;
  duration_minutes: number;
  sections: SectionInput[];
  assign: Assignment;
  status: 'draft' | 'published';
}

export type TestStatus = 'draft' | 'published' | 'closed';

/** `all`: made by the platform team, reaches every organisation's students. */
export type TestAudience = 'organization' | 'all';

export interface StaffTest extends TestSettings {
  id: string;
  course: string | null;
  audience: TestAudience;
  title: string;
  description: string;
  kind: 'assigned' | 'self' | 'module';
  status: TestStatus;
  duration_minutes: number;
  question_count: number;
  total_marks: number;
  sections: { name: string; question_ids: string[] }[];
  assign: Assignment;
  created_by_name: string;
  created_at: string;
  attempt_count: number;
}

export interface AttemptRow {
  id: string;
  user_id: string;
  full_name: string;
  email: string;
  status: string;
  score: number | null;
  max_score: number;
  percent: number | null;
  started_at: string;
  submitted_at: string | null;
}

/** What a test can be assigned to: batches, branches and pass-out years (never named students). */
export interface AssignOptions {
  audience: TestAudience;
  batches: { id: string; label: string }[];
  passout_years: number[];
  branches: string[];
}

export interface PickerFilters {
  course?: string;
  search?: string;
  type?: QuestionType | '';
  component?: string;
  module?: string;
  difficulty?: Difficulty | '';
}

const KEY = ['staff-tests'] as const;

const clean = (params: Record<string, unknown>) =>
  Object.fromEntries(Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined));

export async function fetchTests(search: string, page: number): Promise<Page<StaffTest>> {
  const { data } = await api.get<Page<StaffTest>>('/tests', { params: pageParams({ page, search }) });
  return data;
}

export async function fetchTest(id: string): Promise<StaffTest> {
  const { data } = await api.get<StaffTest>(`/tests/${id}`);
  return data;
}

export async function saveTest(input: TestInput, id?: string): Promise<StaffTest> {
  const { data } = id ? await api.put<StaffTest>(`/tests/${id}`, input) : await api.post<StaffTest>('/tests', input);
  return data;
}

export async function updateTestSettings(
  id: string,
  input: Partial<TestSettings> & { status?: TestStatus; assign?: Assignment },
): Promise<StaffTest> {
  const { data } = await api.patch<StaffTest>(`/tests/${id}/settings`, input);
  return data;
}

export async function deleteTest(id: string): Promise<void> {
  await api.delete(`/tests/${id}`);
}

export async function fetchTestAttempts(id: string, page: number): Promise<Page<AttemptRow>> {
  const { data } = await api.get<Page<AttemptRow>>(`/tests/${id}/attempts`, { params: pageParams({ page }) });
  return data;
}

export async function fetchAvailable(rules: Omit<SectionRules, 'counts'>, course: string): Promise<DifficultyCounts> {
  const { data } = await api.get<DifficultyCounts>('/tests/available', { params: clean({ ...rules, course }) });
  return data;
}

export async function fetchPicker(filters: PickerFilters, page: number): Promise<Page<QuestionRow>> {
  const { data } = await api.get<Page<QuestionRow>>('/tests/question-picker', {
    params: { ...pageParams({ page, search: filters.search }), ...clean({ ...filters, search: undefined }) },
  });
  return data;
}

export async function fetchAssignOptions(): Promise<AssignOptions> {
  const { data } = await api.get<AssignOptions>('/tests/assign-options');
  return data;
}

export function useAssignOptions() {
  return useQuery({ queryKey: [...KEY, 'assign-options'], queryFn: fetchAssignOptions, staleTime: 60_000 });
}

export function useStaffTests(search: string, page: number) {
  return useQuery({
    queryKey: [...KEY, 'list', search, page],
    queryFn: () => fetchTests(search, page),
    placeholderData: keepPreviousData,
  });
}

export function useStaffTest(id: string | null) {
  return useQuery({ queryKey: [...KEY, 'one', id], queryFn: () => fetchTest(id ?? ''), enabled: Boolean(id) });
}

export function useTestAttempts(id: string, page: number) {
  return useQuery({
    queryKey: [...KEY, 'attempts', id, page],
    queryFn: () => fetchTestAttempts(id, page),
    placeholderData: keepPreviousData,
  });
}

export function useAvailable(rules: Omit<SectionRules, 'counts'>, course: string) {
  return useQuery({
    queryKey: [...KEY, 'available', course, rules],
    queryFn: () => fetchAvailable(rules, course),
    enabled: Boolean(course),
  });
}

export function usePicker(filters: PickerFilters, page: number) {
  return useQuery({
    queryKey: [...KEY, 'picker', filters, page],
    queryFn: () => fetchPicker(filters, page),
    enabled: Boolean(filters.course),
    placeholderData: keepPreviousData,
  });
}

export function useTestMutation<TArgs, TResult>(
  mutationFn: (args: TArgs) => Promise<TResult>,
  options: { onSuccess?: (result: TResult) => void; onError?: (error: unknown) => void } = {},
) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: (result) => {
      void queryClient.invalidateQueries({ queryKey: KEY });
      options.onSuccess?.(result);
    },
    onError: options.onError,
  });
}
