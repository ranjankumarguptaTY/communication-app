import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../lib/api/client';
import type { CorrectAnswer } from '../questions/components/EvaluationPanel';
import type { Answer, Evaluation, QuestionView } from '../questions/types';

/**
 * Communication practice on the question bank (tenses.ai style): one question
 * at a time, scored at once with a reason; rolling accuracy unlocks the
 * module test at the threshold.
 */
export type ModuleStatus = 'learning' | 'assessment_unlocked' | 'completed';
export type Level = 'beginner' | 'intermediate' | 'advanced';

export interface ModuleProgress {
  key: string;
  title: string;
  description: string;
  question_count: number;
  /** different questions answered in the current round (no repeats until all are answered) */
  questions_answered: number;
  /** set on an answer's progress: every question is answered, the next one starts a new round */
  round_complete?: boolean;
  accuracy: number;
  attempts_count: number;
  status: ModuleStatus;
  best_test_score: number | null;
}

export interface PracticeComponent {
  key: string;
  title: string;
  description: string;
  modules: ModuleProgress[];
}

export interface PracticeOverview {
  /** the course the overview was drawn for */
  course: string;
  level: Level;
  unlock_threshold: number;
  components: PracticeComponent[];
}

export interface PracticeAnswerResult {
  result: Evaluation;
  correct_answer: CorrectAnswer;
  progress: ModuleProgress;
}

const KEY = ['practice', 'bank'] as const;

export async function fetchOverview(): Promise<PracticeOverview> {
  const { data } = await api.get<PracticeOverview>('/practice/bank');
  return data;
}

/** `?skip=a&skip=b`: questions skipped in this visit stay out while others remain in the round. */
export function skipParams(skipped: string[]): URLSearchParams {
  return new URLSearchParams(skipped.slice(-50).map((id) => ['skip', id]));
}

export async function fetchNextQuestion(moduleKey: string, skipped: string[] = []): Promise<QuestionView> {
  const { data } = await api.get<QuestionView>(`/practice/bank/${moduleKey}/next`, { params: skipParams(skipped) });
  return data;
}

export async function answerQuestion(moduleKey: string, questionId: string, answer: Answer): Promise<PracticeAnswerResult> {
  const { data } = await api.post<PracticeAnswerResult>(`/practice/bank/${moduleKey}/answer`, {
    question_id: questionId,
    answer,
  });
  return data;
}

export function usePracticeOverview(enabled = true) {
  return useQuery({ queryKey: KEY, queryFn: fetchOverview, enabled });
}

/** The question to answer now. `refetch()` draws the next one. */
/** `skipped` is read on every fetch, so "Skip" then refetch never shows the same question again. */
export function useNextQuestion(moduleKey: string, skipped: () => string[] = () => []) {
  return useQuery({
    queryKey: [...KEY, 'next', moduleKey],
    queryFn: () => fetchNextQuestion(moduleKey, skipped()),
    staleTime: Infinity,
    gcTime: 0,
    retry: false,
    refetchOnWindowFocus: false,
  });
}

export function useAnswerQuestion(moduleKey: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ questionId, answer }: { questionId: string; answer: Answer }) =>
      answerQuestion(moduleKey, questionId, answer),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: KEY, exact: true }),
  });
}

export const LEVEL_LABELS: Record<Level, string> = {
  beginner: 'Beginner',
  intermediate: 'Intermediate',
  advanced: 'Advanced',
};
