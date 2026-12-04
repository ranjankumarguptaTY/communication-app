import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../lib/api/client';
import { skipParams } from '../practice/bankApi';
import type { CorrectAnswer } from '../questions/components/EvaluationPanel';
import type { Answer, Evaluation, QuestionView } from '../questions/types';

export type IeltsSection = 'listening' | 'reading' | 'writing' | 'speaking';

export interface IeltsSectionInfo {
  key: IeltsSection;
  title: string;
  description: string;
  /** the student's course includes this section */
  open: boolean;
  question_count: number;
  answers: number;
  /** different questions answered in the current round (no repeats until all are answered) */
  questions_answered: number;
  /** estimated band (0-9 in halves), once there are enough answers */
  band: number | null;
  answers_for_band: number;
}

export interface IeltsOverview {
  sections: IeltsSectionInfo[];
  overall_band: number | null;
}

export interface IeltsAnswerResult {
  result: Evaluation;
  correct_answer: CorrectAnswer;
  band: number;
  section_band: number | null;
  answers: number;
  /** different questions answered in the current round */
  questions_answered: number;
  /** every question is answered: the next one starts a new round */
  round_complete: boolean;
}

const KEY = ['ielts'] as const;

export const formatBand = (band: number | null | undefined): string => (band == null ? ' - ' : band.toFixed(1));

export function useIeltsOverview() {
  return useQuery({ queryKey: KEY, queryFn: async () => (await api.get<IeltsOverview>('/ielts')).data });
}

/** `skipped` is read on every fetch, so "Skip" then refetch never shows the same question again. */
export function useIeltsQuestion(section: string, skipped: () => string[] = () => []) {
  return useQuery({
    queryKey: [...KEY, 'next', section],
    queryFn: async () => (await api.get<QuestionView>(`/ielts/${section}/next`, { params: skipParams(skipped()) })).data,
    staleTime: Infinity,
    gcTime: 0,
    retry: false,
    refetchOnWindowFocus: false,
  });
}

export function useAnswerIelts(section: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ questionId, answer }: { questionId: string; answer: Answer }) =>
      (await api.post<IeltsAnswerResult>(`/ielts/${section}/answer`, { question_id: questionId, answer })).data,
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: KEY, exact: true }),
  });
}
