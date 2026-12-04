import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../lib/api/client';
import { MAX_PAGE_SIZE, pageParams, type Page } from '../../lib/pagination';
import type {
  BulkResult,
  MediaUpload,
  Passage,
  PassageOption,
  Question,
  QuestionFilters,
  QuestionInput,
  QuestionRow,
  QuestionStatus,
  QuestionType,
  QuestionTypeInfo,
} from './types';

const BANK_KEY = ['questions'] as const;
const PASSAGES_KEY = ['passages'] as const;

function filterParams(filters: QuestionFilters): Record<string, string> {
  const params: Record<string, string> = {};
  for (const [key, value] of Object.entries(filters)) {
    if (key !== 'search' && value) params[key] = String(value);
  }
  return params;
}

// ---------- questions ----------

export async function fetchQuestionTypes(): Promise<QuestionTypeInfo[]> {
  const { data } = await api.get<QuestionTypeInfo[]>('/questions/types');
  return data;
}

export async function fetchQuestions(filters: QuestionFilters, page: number): Promise<Page<QuestionRow>> {
  const { data } = await api.get<Page<QuestionRow>>('/questions', {
    params: { ...pageParams({ page, search: filters.search }), ...filterParams(filters) },
  });
  return data;
}

export async function fetchQuestion(id: string): Promise<Question> {
  const { data } = await api.get<Question>(`/questions/${id}`);
  return data;
}

export async function saveQuestion(input: QuestionInput, id?: string): Promise<Question> {
  const { data } = id
    ? await api.put<Question>(`/questions/${id}`, input)
    : await api.post<Question>('/questions', input);
  return data;
}

export async function setQuestionStatus(id: string, status: QuestionStatus): Promise<Question> {
  const { data } = await api.patch<Question>(`/questions/${id}/status`, { status });
  return data;
}

export async function deleteQuestion(id: string): Promise<void> {
  await api.delete(`/questions/${id}`);
}

// ---------- bulk upload ----------

/** Downloads the xlsx template for one question type through the browser. */
export async function downloadTemplate(type: QuestionType): Promise<void> {
  const { data } = await api.get<Blob>('/questions/bulk/template', { params: { type }, responseType: 'blob' });
  const url = URL.createObjectURL(data);
  const link = document.createElement('a');
  link.href = url;
  link.download = `questions-${type.toLowerCase()}.xlsx`;
  link.click();
  URL.revokeObjectURL(url);
}

export async function bulkUpload(sheet: File, mediaZip: File | null): Promise<BulkResult> {
  const form = new FormData();
  form.append('file', sheet);
  if (mediaZip) form.append('media_zip', mediaZip);
  const { data } = await api.post<BulkResult>('/questions/bulk', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

// ---------- media and passages ----------

export async function uploadMedia(file: File): Promise<MediaUpload> {
  const form = new FormData();
  form.append('file', file);
  const { data } = await api.post<MediaUpload>('/media', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

/** A media token -> the URL the API serves it from. */
export function mediaUrl(token: string): string {
  return `${api.defaults.baseURL ?? ''}/media/${token}`;
}

export async function fetchPassages(search: string, page: number): Promise<Page<Passage>> {
  const { data } = await api.get<Page<Passage>>('/passages', { params: pageParams({ page, search }) });
  return data;
}

export async function fetchPassageOptions(): Promise<PassageOption[]> {
  const { data } = await api.get<PassageOption[]>('/passages/options');
  return data;
}

export interface PassageInput {
  title: string;
  text: string;
  image_ids: string[];
}

export async function savePassage(input: PassageInput, id?: string): Promise<Passage> {
  const { data } = id
    ? await api.put<Passage>(`/passages/${id}`, input)
    : await api.post<Passage>('/passages', input);
  return data;
}

export async function deletePassage(id: string): Promise<void> {
  await api.delete(`/passages/${id}`);
}

export interface TreeNode {
  key: string;
  title: string;
}
export interface TreeArea extends TreeNode {
  topics: TreeNode[];
}
export interface TreeModule extends TreeNode {
  published: boolean;
  areas: TreeArea[];
}
export interface TreeComponent extends TreeNode {
  modules: TreeModule[];
}

/** Component -> Module -> Area -> Topic, unpublished modules included. */
export async function fetchQuestionTree(): Promise<TreeComponent[]> {
  const { data } = await api.get<TreeComponent[]>('/questions/tree');
  return data;
}

// ---------- hooks ----------

export function useQuestionTree() {
  return useQuery({ queryKey: [...BANK_KEY, 'tree'], queryFn: fetchQuestionTree, staleTime: 60_000 });
}

export function useQuestionTypes() {
  return useQuery({ queryKey: [...BANK_KEY, 'types'], queryFn: fetchQuestionTypes, staleTime: Infinity });
}

export function useQuestions(filters: QuestionFilters, page: number) {
  return useQuery({
    queryKey: [...BANK_KEY, 'list', filters, page],
    queryFn: () => fetchQuestions(filters, page),
    placeholderData: keepPreviousData,
  });
}

export function useQuestion(id: string | null) {
  return useQuery({
    queryKey: [...BANK_KEY, 'one', id],
    queryFn: () => fetchQuestion(id ?? ''),
    enabled: Boolean(id),
  });
}

export function usePassages(search: string, page: number) {
  return useQuery({
    queryKey: [...PASSAGES_KEY, 'list', search, page],
    queryFn: () => fetchPassages(search, page),
    placeholderData: keepPreviousData,
  });
}

export function usePassageOptions() {
  return useQuery({ queryKey: [...PASSAGES_KEY, 'options'], queryFn: fetchPassageOptions });
}

/** Any bank write: refresh the lists (and the catalogue's question counts). */
export function useBankMutation<TArgs, TResult>(
  mutationFn: (args: TArgs) => Promise<TResult>,
  options: { onSuccess?: (result: TResult) => void; onError?: (error: unknown) => void } = {},
) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: (result) => {
      void queryClient.invalidateQueries({ queryKey: BANK_KEY });
      void queryClient.invalidateQueries({ queryKey: PASSAGES_KEY });
      void queryClient.invalidateQueries({ queryKey: ['admin', 'catalog'] });
      options.onSuccess?.(result);
    },
    onError: options.onError,
  });
}

export { MAX_PAGE_SIZE };
