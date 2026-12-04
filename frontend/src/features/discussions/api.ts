import { keepPreviousData, useQuery } from '@tanstack/react-query';

import { api } from '../../lib/api/client';
import { pageParams, type Page } from '../../lib/pagination';

export interface Topic {
  key: string;
  title: string;
  category: string;
}

export interface Participant {
  key: string;
  name: string;
  stance: string;
}

export interface DiscussionOptions {
  topics: Topic[];
  participants: Participant[];
  max_turns: number;
  custom_topic_max: number;
}

/** `you` is the student; `moderator` opens and closes; the rest are participant keys. */
export const STUDENT = 'you';
export const MODERATOR = 'moderator';

export interface Line {
  speaker: string;
  text: string;
}

export interface Criterion {
  name: string;
  score: number;
  comment: string;
}

export interface Discussion {
  id: string;
  topic: string;
  status: 'in_progress' | 'completed';
  participants: Participant[];
  lines: Line[];
  student_turns: number;
  max_turns: number;
  overall_score: number | null;
  criteria: Criterion[];
  summary: string | null;
  strengths: string[];
  improvements: string[];
  created_at: string;
}

export interface DiscussionSummary {
  id: string;
  topic: string;
  status: 'in_progress' | 'completed';
  overall_score: number | null;
  created_at: string;
}

export type StartDiscussion = { topic_key: string } | { custom_topic: string };

export async function startDiscussion(body: StartDiscussion): Promise<Discussion> {
  const { data } = await api.post<Discussion>('/discussions', body);
  return data;
}

export async function fetchDiscussion(id: string): Promise<Discussion> {
  const { data } = await api.get<Discussion>(`/discussions/${id}`);
  return data;
}

/** The student's turn; an empty transcript lets the others speak. */
export async function takeTurn(id: string, transcript: string, durationSeconds?: number): Promise<Discussion> {
  const { data } = await api.post<Discussion>(`/discussions/${id}/turns`, {
    transcript,
    duration_seconds: durationSeconds,
  });
  return data;
}

export async function finishDiscussion(id: string): Promise<Discussion> {
  const { data } = await api.post<Discussion>(`/discussions/${id}/finish`);
  return data;
}

export function useDiscussionOptions() {
  return useQuery({
    queryKey: ['discussions', 'options'],
    queryFn: async () => (await api.get<DiscussionOptions>('/discussions/options')).data,
    staleTime: 600_000,
  });
}

export function useDiscussions(page: number) {
  return useQuery({
    queryKey: ['discussions', 'list', page],
    queryFn: async () =>
      (await api.get<Page<DiscussionSummary>>('/discussions', { params: pageParams({ page, size: 10 }) })).data,
    placeholderData: keepPreviousData,
  });
}

export function useDiscussion(id: string) {
  return useQuery({ queryKey: ['discussion', id], queryFn: () => fetchDiscussion(id), enabled: Boolean(id), retry: false });
}
