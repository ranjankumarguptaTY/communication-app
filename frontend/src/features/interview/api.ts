import { keepPreviousData, useQuery } from '@tanstack/react-query';

import { api } from '../../lib/api/client';
import { pageParams, type Page } from '../../lib/pagination';

export interface InterviewOptions {
  questions_per_interview: number;
  role_max: number;
  job_description_max: number;
}

/** relevance, structure, examples, communication, manner */
export type InterviewCriteria = Record<string, number | null>;

/** Scores, criteria and feedback stay empty until the interview is finished. */
export interface InterviewQuestion {
  index: number;
  text: string;
  /** "cross": a follow-up on the previous answer */
  kind: 'main' | 'cross';
  question_kind: string | null;
  answered: boolean;
  transcript: string | null;
  score: number | null;
  criteria: InterviewCriteria | null;
  feedback: string | null;
  strengths: string[];
  improvements: string[];
}

/** An AI HR round: the role is typed by the student; job description and resume are optional. */
export interface Interview {
  id: string;
  role: string;
  has_job_description: boolean;
  used_resume: boolean;
  status: 'in_progress' | 'completed';
  questions: InterviewQuestion[];
  /** planned main questions; follow-ups come on top */
  main_questions: number;
  main_asked: number;
  overall_score: number | null;
  /** Ready / Almost ready / Not ready yet */
  readiness: string | null;
  criteria: InterviewCriteria | null;
  summary: string | null;
  top_strengths: string[];
  focus_areas: string[];
  created_at: string;
}

export interface InterviewSummary {
  id: string;
  role: string;
  status: 'in_progress' | 'completed';
  overall_score: number | null;
  created_at: string;
}

export interface StartInterviewInput {
  role: string;
  job_description?: string;
  use_resume: boolean;
}

export async function fetchOptions(): Promise<InterviewOptions> {
  const { data } = await api.get<InterviewOptions>('/interviews/options');
  return data;
}

export async function fetchInterviews(page: number): Promise<Page<InterviewSummary>> {
  const { data } = await api.get<Page<InterviewSummary>>('/interviews', { params: pageParams({ page, size: 10 }) });
  return data;
}

export async function fetchInterview(id: string): Promise<Interview> {
  const { data } = await api.get<Interview>(`/interviews/${id}`);
  return data;
}

export async function startInterview(input: StartInterviewInput): Promise<Interview> {
  const { data } = await api.post<Interview>('/interviews', input);
  return data;
}

export async function answerQuestion(
  id: string,
  index: number,
  transcript: string,
  durationSeconds?: number,
): Promise<Interview> {
  const { data } = await api.post<Interview>(`/interviews/${id}/answers/${index}`, {
    transcript,
    duration_seconds: durationSeconds,
  });
  return data;
}

export async function finishInterview(id: string): Promise<Interview> {
  const { data } = await api.post<Interview>(`/interviews/${id}/finish`);
  return data;
}

export function useInterviewOptions() {
  return useQuery({ queryKey: ['interviews', 'options'], queryFn: fetchOptions, staleTime: 600_000 });
}

export function useInterviews(page: number) {
  return useQuery({
    queryKey: ['interviews', 'list', page],
    queryFn: () => fetchInterviews(page),
    placeholderData: keepPreviousData,
  });
}
