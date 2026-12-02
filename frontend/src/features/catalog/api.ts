import { useQuery } from '@tanstack/react-query';

import { api } from '../../lib/api/client';

export interface Module {
  key: string;
  title: string;
  description: string;
  skill: string;
  kind: 'speech_match' | 'mcq' | 'ordering' | 'ai_open';
  tags: string[];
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

export async function fetchModules(): Promise<Module[]> {
  const { data } = await api.get<Module[]>('/practice/modules');
  return data;
}

export async function fetchPlans(): Promise<PlanCatalog> {
  const { data } = await api.get<PlanCatalog>('/subscriptions/plans');
  return data;
}

export function useModules() {
  return useQuery({ queryKey: ['modules'], queryFn: fetchModules, staleTime: 10 * 60_000 });
}

export function usePlans() {
  return useQuery({ queryKey: ['plans'], queryFn: fetchPlans, staleTime: 10 * 60_000 });
}
