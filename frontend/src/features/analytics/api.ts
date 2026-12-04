import { keepPreviousData, useQuery } from '@tanstack/react-query';

import { api } from '../../lib/api/client';
import { pageParams, type Page } from '../../lib/pagination';
import type { Verdict } from '../questions/types';

/** Test tree: Test -> Question -> Component -> Module -> Area -> Topic. */
export type TreeLevel = 'test' | 'question' | 'component' | 'module' | 'area' | 'topic';
export const TREE_LEVELS: TreeLevel[] = ['test', 'question', 'component', 'module', 'area', 'topic'];
export const LEVEL_NAMES: Record<TreeLevel, string> = {
  test: 'Test',
  question: 'Question',
  component: 'Component',
  module: 'Module',
  area: 'Area',
  topic: 'Topic',
};

/** Where results come from. */
export type Pillar = 'tests' | 'practice' | 'ielts' | 'interview';
export const PILLARS: { key: Pillar; label: string }[] = [
  { key: 'tests', label: 'Tests' },
  { key: 'practice', label: 'Practice' },
  { key: 'ielts', label: 'IELTS prep' },
  { key: 'interview', label: 'Interview prep' },
];

export interface LevelCounts {
  beginner: number;
  intermediate: number;
  advanced: number;
}

/** `none` stands for "not set" (no area, no batch...). */
export const NONE_KEY = 'none';

export interface TreeNode {
  key: string;
  label: string;
  percent: number;
  answers: number;
  students: number;
  correct: number;
  partly: number;
  wrong: number;
  unanswered: number;
  submitted_at: string | null;
  type: string | null;
  verdict: Verdict | null;
  reason: string | null;
  component: string | null;
  module: string | null;
  area: string | null;
  topic: string | null;
  /** staff views: the students below this node by level group */
  levels?: LevelCounts | null;
  /** staff views, assigned tests: % of the students it was assigned to who submitted it */
  completion?: number | null;
}

/** Choices made above the level being shown. */
export interface TreePath {
  test_id?: string;
  component?: string;
  module?: string;
  area?: string;
}

/** Which students a staff tree covers; empty means the whole organisation. */
export interface Cohort {
  passout_year?: string;
  branch?: string;
  group_id?: string;
  user_id?: string;
  /** one course's results only; empty means every course */
  course?: string;
}

export type PerformanceLevel = 'year' | 'branch' | 'batch' | 'student';

export interface PerformanceNode {
  key: string;
  label: string;
  students: number;
  attempted: number;
  average: number | null;
  completion: number | null;
  tests_taken: number;
  levels: LevelCounts;
  /** other pillars: practice and interview-prep averages (%), estimated IELTS band */
  practice: number | null;
  interview: number | null;
  ielts_band: number | null;
  email: string | null;
  level: string | null;
  passout_year: number | null;
  branch: string | null;
}

export interface Performance extends Omit<Page<PerformanceNode>, 'items'> {
  level: PerformanceLevel;
  scope: PerformanceNode;
  nodes: PerformanceNode[];
}

const clean = (params: object) =>
  Object.fromEntries(Object.entries(params).filter(([, v]) => v !== undefined && v !== ''));

export async function fetchTree(
  who: 'me' | Cohort,
  level: TreeLevel,
  path: TreePath,
  page: number,
  pillar: Pillar = 'tests',
): Promise<Page<TreeNode>> {
  const url = who === 'me' ? '/analytics/me/tree' : '/analytics/tree';
  const { data } = await api.get<Page<TreeNode>>(url, {
    params: { ...pageParams({ page }), level, pillar, ...clean(path), ...(who === 'me' ? {} : clean(who)) },
  });
  return data;
}

export async function fetchPerformance(
  filters: Omit<Cohort, 'user_id'>,
  groupBy: PerformanceLevel,
  page: number,
): Promise<Performance> {
  const { data } = await api.get<Performance>('/analytics/performance', {
    params: { ...pageParams({ page }), ...clean(filters), group_by: groupBy },
  });
  return data;
}

/** One student's results over all courses, then one node per course they are enrolled in. */
export interface StudentCourses {
  user_id: string;
  full_name: string;
  email: string | null;
  level: string | null;
  passout_year: number | null;
  branch: string | null;
  overall: PerformanceNode;
  /** key = course key, label = course title */
  courses: PerformanceNode[];
}

export async function fetchStudentCourses(userId: string): Promise<StudentCourses> {
  const { data } = await api.get<StudentCourses>(`/analytics/performance/students/${userId}`);
  return data;
}

export function useTree(who: 'me' | Cohort, level: TreeLevel, path: TreePath, page: number, pillar: Pillar = 'tests') {
  return useQuery({
    queryKey: ['analytics', 'tree', who, pillar, level, path, page],
    queryFn: () => fetchTree(who, level, path, page, pillar),
    placeholderData: keepPreviousData,
  });
}

export function usePerformance(filters: Omit<Cohort, 'user_id'>, groupBy: PerformanceLevel, page: number) {
  return useQuery({
    queryKey: ['analytics', 'performance', filters, groupBy, page],
    queryFn: () => fetchPerformance(filters, groupBy, page),
    placeholderData: keepPreviousData,
  });
}

export function useStudentCourses(userId: string | null) {
  return useQuery({
    queryKey: ['analytics', 'student-courses', userId],
    queryFn: () => fetchStudentCourses(userId ?? ''),
    enabled: Boolean(userId),
  });
}
