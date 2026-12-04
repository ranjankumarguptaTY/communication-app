import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../lib/api/client';
import { pageParams, type Page } from '../../lib/pagination';
import type { CorrectAnswer } from '../questions/components/EvaluationPanel';
import type { Answer, Difficulty, Evaluation, QuestionView } from '../questions/types';

export type TestKind = 'assigned' | 'self' | 'module' | 'rci';
export type MyTestState = 'upcoming' | 'open' | 'in_progress' | 'submitted' | 'closed';
export type MyTestsTab = 'assigned' | 'practice' | 'history';

export interface MyTest {
  id: string;
  title: string;
  description: string;
  kind: TestKind;
  duration_minutes: number;
  question_count: number;
  total_marks: number;
  starts_at: string | null;
  ends_at: string | null;
  state: MyTestState;
  attempt_id: string | null;
  percent: number | null;
}

export interface AttemptItem {
  index: number;
  section: string;
  question: QuestionView;
  answer: Answer | null;
  visited: boolean;
  marked: boolean;
}

export interface Attempt {
  id: string;
  test_id: string;
  title: string;
  kind: TestKind;
  status: 'in_progress' | 'submitted';
  started_at: string;
  expires_at: string;
  server_now: string;
  sections: string[];
  items: AttemptItem[];
}

export interface ItemResult {
  index: number;
  section: string;
  question: QuestionView;
  answer: Answer | null;
  result: Evaluation;
  correct_answer: CorrectAnswer | null;
  component: string;
  module: string;
  area: string | null;
  topic: string | null;
}

export interface TestResult {
  attempt_id: string;
  test_id: string;
  title: string;
  kind: TestKind;
  submitted_at: string;
  show_result: boolean;
  score: number | null;
  max_score: number | null;
  percent: number | null;
  counts: Record<string, number>;
  items: ItemResult[];
  module_passed: boolean | null;
  /** Old RCI grand assessments only (the RCI is now a live score). */
  rci_score: number | null;
  certificate_code: string | null;
  difficulty_used: Difficulty | null;
}

export interface SelfTestInput {
  components: string[];
  modules: string[];
  /** narrow the one module to an area, and that area to a topic */
  area?: string;
  topic?: string;
  difficulty: 'my_level' | 'mixed' | Difficulty;
  count: number;
  duration_minutes: number;
}

export interface SaveItemInput {
  answer?: Answer | null;
  marked?: boolean;
  visited?: boolean;
}

const MINE = ['tests', 'mine'] as const;

export async function fetchMyTests(tab: MyTestsTab, page: number): Promise<Page<MyTest>> {
  const { data } = await api.get<Page<MyTest>>('/tests/mine', { params: { tab, ...pageParams({ page }) } });
  return data;
}

export async function startTest(testId: string): Promise<Attempt> {
  const { data } = await api.post<Attempt>(`/tests/${testId}/start`);
  return data;
}

export async function startSelfTest(input: SelfTestInput): Promise<Attempt> {
  const { data } = await api.post<Attempt>('/tests/self', input);
  return data;
}

export async function startModuleTest(moduleKey: string): Promise<Attempt> {
  const { data } = await api.post<Attempt>(`/tests/module/${moduleKey}`);
  return data;
}

export async function fetchAttempt(id: string): Promise<Attempt> {
  const { data } = await api.get<Attempt>(`/attempts/${id}`);
  return data;
}

export async function saveItem(attemptId: string, index: number, body: SaveItemInput): Promise<void> {
  await api.put(`/attempts/${attemptId}/items/${index}`, body);
}

export async function submitAttempt(id: string): Promise<TestResult> {
  const { data } = await api.post<TestResult>(`/attempts/${id}/submit`);
  return data;
}

export async function fetchResult(id: string): Promise<TestResult> {
  const { data } = await api.get<TestResult>(`/attempts/${id}/result`);
  return data;
}

export function useMyTests(tab: MyTestsTab, page: number, enabled = true) {
  return useQuery({
    queryKey: [...MINE, tab, page],
    queryFn: () => fetchMyTests(tab, page),
    enabled,
    placeholderData: keepPreviousData,
  });
}

export function useAttempt(id: string) {
  return useQuery({ queryKey: ['attempt', id], queryFn: () => fetchAttempt(id), refetchOnWindowFocus: false });
}

export function useResult(id: string) {
  return useQuery({ queryKey: ['attempt', id, 'result'], queryFn: () => fetchResult(id) });
}

/** Starting any kind of test returns the attempt; lists are refreshed. */
export function useStartAttempt<TArgs>(start: (args: TArgs) => Promise<Attempt>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: start,
    onSuccess: (attempt) => {
      queryClient.setQueryData(['attempt', attempt.id], attempt);
      void queryClient.invalidateQueries({ queryKey: MINE });
    },
  });
}

export function useSubmitAttempt(id: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => submitAttempt(id),
    onSuccess: (result) => {
      queryClient.setQueryData(['attempt', id, 'result'], result);
      void queryClient.invalidateQueries({ queryKey: MINE });
      void queryClient.invalidateQueries({ queryKey: ['attempt', id], exact: true });
      void queryClient.invalidateQueries({ queryKey: ['practice', 'bank'] });
    },
  });
}
