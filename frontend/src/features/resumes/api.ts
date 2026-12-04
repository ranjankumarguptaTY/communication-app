import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../lib/api/client';

export interface ResumeProfile {
  headline: string;
  skills: string[];
  projects: string[];
  education: string;
  experience: string[];
}

export interface Resume {
  file_name: string | null;
  source: 'pdf' | 'docx' | 'text' | 'pasted';
  chars: number;
  text: string;
  profile: ResumeProfile;
  uploaded_at: string;
}

/** Matches the server's limits (`resumes/extract.py`). */
export const RESUME_MAX_BYTES = 2 * 1024 * 1024;
export const RESUME_MIN_CHARS = 150;
export const RESUME_PASTE_MAX = 20_000;
export const RESUME_ACCEPT = '.pdf,.docx,.txt,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain';

const KEY = ['resume', 'me'];

async function fetchMine(): Promise<Resume | null> {
  const { data } = await api.get<Resume | null>('/resumes/me');
  return data;
}

async function upload(file: File): Promise<Resume> {
  const form = new FormData();
  form.append('file', file);
  const { data } = await api.post<Resume>('/resumes/me', form, { headers: { 'Content-Type': 'multipart/form-data' } });
  return data;
}

async function paste(text: string): Promise<Resume> {
  const { data } = await api.put<Resume>('/resumes/me/text', { text });
  return data;
}

async function remove(): Promise<void> {
  await api.delete('/resumes/me');
}

export function useMyResume() {
  return useQuery({ queryKey: KEY, queryFn: fetchMine });
}

/** Upload a file or paste text; either replaces the resume on file. */
export function useSaveResume() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (input: { file: File } | { text: string }) => ('file' in input ? upload(input.file) : paste(input.text)),
    onSuccess: (resume) => client.setQueryData(KEY, resume),
  });
}

export function useDeleteResume() {
  const client = useQueryClient();
  return useMutation({ mutationFn: remove, onSuccess: () => client.setQueryData(KEY, null) });
}
