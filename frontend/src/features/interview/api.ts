import { keepPreviousData, useQuery } from '@tanstack/react-query';

import { api } from '../../lib/api/client';
import { pageParams, type Page } from '../../lib/pagination';

export interface InterviewOptions {
  questions_per_interview: number;
  role_max: number;
  job_description_max: number;
}

export interface InterviewQuestion {
  index: number;
  text: string;
  answered: boolean;
  transcript: string | null;
  score: number | null;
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
  overall_score: number | null;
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
