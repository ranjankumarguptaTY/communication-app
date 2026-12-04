import { useQuery } from '@tanstack/react-query';

import { api } from '../../lib/api/client';

/** A published module, as learners and the public site see it. */
export interface Module {
  key: string;
  skill: string;
  title: string;
  description: string;
  tags: string[];
  dimensions: string[];
  order: number;
  areas: Area[];
}

/** Analytics tree under a module: Module -> Area -> Topic. */
export interface Topic {
  key: string;
  title: string;
}

export interface Area {
  key: string;
  title: string;
  topics: Topic[];
}

export interface Skill {
  key: string;
  title: string;
  description: string;
  order: number;
}

export interface CatalogSkill extends Skill {
  modules: Module[];
}

export interface Catalog {
  skills: CatalogSkill[];
  module_count: number;
  dimensions: string[];
}

export interface Plan {
  id: string;
  name: string;
  months: number;
  price_inr: number;
  popular: boolean;
  monthly_inr: number;
}

export interface PlanCatalog {
  plans: Plan[];
  gst_rate: number;
  features: string[];
}

export const CATALOG_QUERY_KEY = ['catalog'] as const;

/** Public: published skills and modules, managed by admins. */
export async function fetchCatalog(): Promise<Catalog> {
  const { data } = await api.get<Catalog>('/catalog');
  return data;
}

export async function fetchPlans(): Promise<PlanCatalog> {
  const { data } = await api.get<PlanCatalog>('/subscriptions/plans');
  return data;
}

export function useCatalog() {
  return useQuery({ queryKey: CATALOG_QUERY_KEY, queryFn: fetchCatalog, staleTime: 5 * 60_000 });
}

function flatten(catalog: Catalog): Module[] {
  return catalog.skills.flatMap((skill) => skill.modules);
}

/** Every published module, in skill order then module order. */
export function useModules() {
  return useQuery({
    queryKey: CATALOG_QUERY_KEY,
    queryFn: fetchCatalog,
    staleTime: 5 * 60_000,
    select: flatten,
  });
}

/** Module key -> title, with a readable fallback for unpublished or removed modules. */
export function useModuleTitles(): (key: string) => string {
  const { data } = useModules();
  const titles = new Map((data ?? []).map((module) => [module.key, module.title]));
  return (key) =>
    titles.get(key) ?? key.replace(/_/g, ' ').replace(/^\w/, (char) => char.toUpperCase());
}

export function usePlans() {
  return useQuery({ queryKey: ['plans'], queryFn: fetchPlans, staleTime: 10 * 60_000 });
}
