import { keepPreviousData, useQuery } from '@tanstack/react-query';

import { api } from '../../lib/api/client';
import { MAX_PAGE_SIZE, pageParams, type Page, type PageQuery } from '../../lib/pagination';
import { usePermission } from '../auth/permissions';

export interface Institution {
  id: string;
  name: string;
  contact_email: string;
  seats: number;
  created_at: string;
}

/** New students of this branch and/or pass-out year join the batch by themselves. */
export interface GroupRule {
  branch: string | null;
  passout_year: number | null;
}

export interface Group {
  id: string;
  name: string;
  institution_id: string;
  member_count: number;
  rule: GroupRule | null;
  created_at: string;
}

/** A new student whose branch and year match more than one batch. */
export interface WaitingStudent {
  id: string;
  full_name: string;
  email: string;
  branch: string | null;
  passout_year: number | null;
  choices: { id: string; name: string }[];
}

export interface ModuleStat {
  module: string;
  title: string;
  average_accuracy: number;
  completed: number;
}

export interface CohortAnalytics {
  learners: number;
  active_learners: number;
  average_accuracy: number;
  modules_completed: number;
  certificates_issued: number;
  average_rci: number | null;
  by_module: ModuleStat[];
}

export interface LearnerRow {
  id: string;
  full_name: string;
  email: string;
  group_ids: string[];
  modules_completed: number;
  average_accuracy: number;
  rci_score: number | null;
  /** approved course keys */
  courses: string[];
  passout_year: number | null;
  branch: string | null;
  level: Level | null;
}

export type Level = 'beginner' | 'intermediate' | 'advanced';
export const LEVELS: Level[] = ['beginner', 'intermediate', 'advanced'];

export interface LearnerProfileInput {
  courses?: string[];
  passout_year?: number | null;
  branch?: string | null;
  level?: Level;
  group_ids?: string[];
}

export interface Facets {
  passout_years: number[];
  branches: string[];
}

export interface OnboardedLearner {
  email: string;
  status: 'created' | 'existing' | 'error';
  temporary_password: string | null;
  message: string | null;
}

export interface BulkOnboardResult {
  created: number;
  skipped: number;
  seats_remaining: number;
  learners: OnboardedLearner[];
}

const base = '/institutions';

export async function fetchInstitution(): Promise<Institution> {
  const { data } = await api.get<Institution>(`${base}/me`);
  return data;
}

export async function fetchGroups(query: PageQuery = {}): Promise<Page<Group>> {
  const { data } = await api.get<Page<Group>>(`${base}/me/groups`, { params: pageParams(query) });
  return data;
}

export async function createGroup({ name, rule }: { name: string; rule: GroupRule | null }): Promise<Group> {
  const { data } = await api.post<Group>(`${base}/me/groups`, { name, rule });
  return data;
}

export async function setGroupRule(groupId: string, rule: GroupRule | null): Promise<Group> {
  const { data } = await api.put<Group>(`${base}/me/groups/${groupId}/rule`, { rule });
  return data;
}

/** Adds students in no batch who fit the rule; returns how many joined. */
export async function applyGroupRule(groupId: string): Promise<number> {
  const { data } = await api.post<{ added: number }>(`${base}/me/groups/${groupId}/apply-rule`);
  return data.added;
}

export async function deleteGroup(groupId: string): Promise<void> {
  await api.delete(`${base}/me/groups/${groupId}`);
}

export async function addMembers(groupId: string, userIds: string[]): Promise<void> {
  await api.post(`${base}/me/groups/${groupId}/members`, { user_ids: userIds });
}

export async function removeMembers(groupId: string, userIds: string[]): Promise<void> {
  await api.post(`${base}/me/groups/${groupId}/members/remove`, { user_ids: userIds });
}

export async function bulkOnboard(payload: {
  learners: { email: string; full_name: string; passout_year?: number; branch?: string }[];
  group_id?: string;
  plan_id: string;
  courses: string[];
}): Promise<BulkOnboardResult> {
  const { data } = await api.post<BulkOnboardResult>(`${base}/me/learners/bulk`, payload);
  return data;
}

export async function fetchAnalytics(groupId?: string): Promise<CohortAnalytics> {
  const { data } = await api.get<CohortAnalytics>(`${base}/me/analytics`, {
    params: { group_id: groupId },
  });
  return data;
}

export interface LearnerQuery extends PageQuery {
  groupId?: string;
  passoutYear?: number;
  branch?: string;
  level?: Level | '';
}

export async function fetchLearners(query: LearnerQuery): Promise<Page<LearnerRow>> {
  const { data } = await api.get<Page<LearnerRow>>(`${base}/me/learners`, {
    params: {
      ...pageParams(query),
      group_id: query.groupId || undefined,
      passout_year: query.passoutYear || undefined,
      branch: query.branch || undefined,
      level: query.level || undefined,
    },
  });
  return data;
}

export async function fetchFacets(): Promise<Facets> {
  const { data } = await api.get<Facets>(`${base}/me/learners/facets`);
  return data;
}

export async function updateLearnerProfile(userId: string, input: LearnerProfileInput): Promise<void> {
  await api.patch(`${base}/me/learners/${userId}`, input);
}

export async function exportLearners(groupId?: string): Promise<Blob> {
  const { data } = await api.get<Blob>(`${base}/me/learners/export`, {
    params: { group_id: groupId },
    responseType: 'blob',
  });
  return data;
}

export function useInstitution() {
  return useQuery({ queryKey: ['institution'], queryFn: fetchInstitution });
}

export function useWaitingForBatch(page: number) {
  return useQuery({
    queryKey: ['institution', 'groups', 'waiting', page],
    queryFn: async () =>
      (await api.get<Page<WaitingStudent>>(`${base}/me/groups/waiting`, { params: { page, size: 20 } })).data,
    placeholderData: keepPreviousData,
  });
}

export function useGroups(query: PageQuery) {
  return useQuery({
    queryKey: ['institution', 'groups', query],
    queryFn: () => fetchGroups(query),
    placeholderData: keepPreviousData,
  });
}

/**
 * Groups for pickers and filters (first 100 by name). Empty, without a request,
 * for staff who cannot read groups.
 */
export function useGroupOptions() {
  const allowed = usePermission('groups');
  return useQuery({
    queryKey: ['institution', 'groups', 'options'],
    queryFn: () => fetchGroups({ size: MAX_PAGE_SIZE }),
    select: (page) => page.items,
    enabled: allowed,
  });
}

export function useAnalytics(groupId?: string) {
  return useQuery({
    queryKey: ['institution', 'analytics', groupId ?? 'all'],
    queryFn: () => fetchAnalytics(groupId),
  });
}

export function useLearners(query: LearnerQuery) {
  return useQuery({
    queryKey: ['institution', 'learners', query],
    queryFn: () => fetchLearners(query),
    placeholderData: keepPreviousData,
  });
}

/** Pass-out years and branches present in the organisation (filters, test assignment). */
export function useFacets() {
  return useQuery({ queryKey: ['institution', 'facets'], queryFn: fetchFacets, staleTime: 60_000 });
}
