import { X } from 'lucide-react';
import { useSearchParams } from 'react-router';

import { Badge } from '../../components/ui/Badge';
import { Select } from '../../components/ui/Field';
import { FilterMenu, countActive } from '../../components/ui/Toolbar';
import { NONE_KEY, type Cohort } from '../../features/analytics/api';
import { useCourseOptions } from '../../features/courses/api';
import { TestTree } from '../../features/analytics/components/TestTree';
import { useFacets, useGroupOptions } from '../../features/institution/api';
import { FixedPage } from '../../components/ui/PageFrame';
import { PageHeader } from '../app/components/PageHeader';

const FIELDS = ['passout_year', 'branch', 'group_id', 'user_id', 'course'] as const;

/**
 * The same test tree students see for their own results, here for the whole
 * organisation or any pass-out year, branch, batch or one student.
 */
export default function TestAnalyticsPage() {
  const [params, setParams] = useSearchParams();
  const facets = useFacets();
  const groups = useGroupOptions();
  const courses = useCourseOptions();
  const cohort: Cohort = Object.fromEntries(FIELDS.map((f) => [f, params.get(f) ?? undefined]).filter(([, v]) => v));

  const set = (field: (typeof FIELDS)[number], value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set(field, value);
    else next.delete(field);
    if (field !== 'user_id' && field !== 'course') next.delete('user_id'); // a different group of students
    setParams(next, { replace: true });
  };

  const noneOr = (label: string) => [
    { value: '', label: `All` },
    { value: NONE_KEY, label },
  ];

  return (
    <FixedPage
      width="max-w-5xl"
      header={
        <PageHeader
          title="Test analytics"
          description="Every pillar, down to the topic, for any pass-out year, branch, batch or student."
        />
      }
    >
      {/* Remount when the students change, so the tree starts again at the top. */}
      <TestTree
        key={JSON.stringify(cohort)}
        who={cohort}
        emptyHint="No assigned test has been submitted by these students yet."
        filters={
          <>
            <FilterMenu
              title="Students"
              active={countActive({ course: cohort.course, passout_year: cohort.passout_year, branch: cohort.branch, group_id: cohort.group_id })}
              onClear={() => setParams(new URLSearchParams(), { replace: true })}
            >
              <Select
                label="Course"
                value={cohort.course ?? ''}
                onChange={(value) => set('course', value)}
                options={[{ value: '', label: 'All courses' }, ...(courses.data ?? []).map((c) => ({ value: c.key, label: c.title }))]}
              />
              <Select
                label="Pass-out year"
                value={cohort.passout_year ?? ''}
                onChange={(value) => set('passout_year', value)}
                options={[...noneOr('No year'), ...(facets.data?.passout_years ?? []).map((y) => ({ value: String(y), label: String(y) }))]}
              />
              <Select
                label="Branch"
                value={cohort.branch ?? ''}
                onChange={(value) => set('branch', value)}
                options={[...noneOr('No branch'), ...(facets.data?.branches ?? []).map((b) => ({ value: b, label: b }))]}
              />
              <Select
                label="Batch"
                value={cohort.group_id ?? ''}
                onChange={(value) => set('group_id', value)}
                options={[...noneOr('No batch'), ...(groups.data ?? []).map((g) => ({ value: g.id, label: g.name }))]}
              />
            </FilterMenu>
            {cohort.user_id && (
              <Badge tone="primary">
                One student
                <button type="button" aria-label="Show every student" className="-mr-1 grid size-6 place-items-center" onClick={() => set('user_id', '')}>
                  <X className="size-3.5" aria-hidden />
                </button>
              </Badge>
            )}
          </>
        }
      />
    </FixedPage>
  );
}
