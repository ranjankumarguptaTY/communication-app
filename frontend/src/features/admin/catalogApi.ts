import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { z } from 'zod';

import { api } from '../../lib/api/client';
import { CATALOG_QUERY_KEY, type Area, type Module, type Skill } from '../catalog/api';

export interface AdminModule extends Module {
  active: boolean;
  question_count: number;
  in_use: boolean;
}

export interface AdminSkill extends Skill {
  active: boolean;
  modules: AdminModule[];
}

export interface AdminCatalog {
  skills: AdminSkill[];
  dimensions: string[];
  min_questions_to_publish: number;
  uncovered_dimensions: string[];
}

// ---------- validation (mirrors the API's rules) ----------

const key = z
  .string()
  .regex(/^[a-z][a-z0-9_]{1,39}$/, 'Lower-case letters, digits and _ only, starting with a letter.');
const title = z.string().trim().min(2, 'At least 2 characters.').max(60, 'At most 60 characters.');
const description = z.string().trim().max(300, 'At most 300 characters.');
const order = z.number().int().min(0).max(9999);

export const skillSchema = z.object({ key, title, description, order });
export type SkillInput = z.infer<typeof skillSchema>;

export const moduleSchema = z.object({
  key,
  skill: key,
  title,
  description,
  tags: z.array(z.string().trim().min(1).max(30)).max(6, 'At most 6 tags.'),
  dimensions: z.array(z.string()).min(1, 'Pick at least one dimension.').max(8),
  order,
  areas: z
    .array(
      z.object({
        key,
        title,
        topics: z.array(z.object({ key, title })).max(40, 'At most 40 topics in an area.'),
      }),
    )
    .max(40, 'At most 40 areas.'),
});
export type ModuleInput = z.infer<typeof moduleSchema>;

/** Turns a title into a key suggestion: "Public Speaking!" -> "public_speaking". */
export function slugify(text: string): string {
  const slug = text
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '_')
    .replace(/^_+|_+$/g, '')
    .slice(0, 40);
  return /^[a-z]/.test(slug) ? slug : slug ? `m_${slug}`.slice(0, 40) : '';
}

// ---------- requests ----------

const ADMIN_KEY = ['admin', 'catalog'] as const;

export async function fetchAdminCatalog(): Promise<AdminCatalog> {
  const { data } = await api.get<AdminCatalog>('/catalog/admin');
  return data;
}

export async function createSkill(payload: SkillInput): Promise<AdminCatalog> {
  const { data } = await api.post<AdminCatalog>('/catalog/skills', payload);
  return data;
}

export async function updateSkill(
  skillKey: string,
  payload: Partial<Omit<SkillInput, 'key'>> & { active?: boolean },
): Promise<AdminCatalog> {
  const { data } = await api.patch<AdminCatalog>(`/catalog/skills/${skillKey}`, payload);
  return data;
}

export async function deleteSkill(skillKey: string): Promise<AdminCatalog> {
  const { data } = await api.delete<AdminCatalog>(`/catalog/skills/${skillKey}`);
  return data;
}

export async function createModule(payload: ModuleInput): Promise<AdminCatalog> {
  const { data } = await api.post<AdminCatalog>('/catalog/modules', payload);
  return data;
}

export async function updateModule(
  moduleKey: string,
  payload: Partial<Omit<ModuleInput, 'key'>> & { active?: boolean },
): Promise<AdminCatalog> {
  const { data } = await api.patch<AdminCatalog>(`/catalog/modules/${moduleKey}`, payload);
  return data;
}

export async function deleteModule(moduleKey: string): Promise<AdminCatalog> {
  const { data } = await api.delete<AdminCatalog>(`/catalog/modules/${moduleKey}`);
  return data;
}

// ---------- hooks ----------

export function useAdminCatalog() {
  return useQuery({ queryKey: ADMIN_KEY, queryFn: fetchAdminCatalog });
}

/**
 * Every write returns the fresh admin catalogue, so the cache is replaced in
 * place; the learner-facing catalogue is refetched because it may have changed.
 */
export function useCatalogMutation<TArgs>(
  mutationFn: (args: TArgs) => Promise<AdminCatalog>,
  options: { onSuccess?: () => void; onError?: (error: unknown) => void } = {},
) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: (catalog) => {
      queryClient.setQueryData(ADMIN_KEY, catalog);
      void queryClient.invalidateQueries({ queryKey: CATALOG_QUERY_KEY });
      options.onSuccess?.();
    },
    onError: options.onError,
  });
}

export type { Area };
