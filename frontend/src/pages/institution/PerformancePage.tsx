import { BarChart3, ChevronRight, LineChart } from 'lucide-react';
import { useState } from 'react';

import { ROUTES } from '../../app/routes';
import { Badge } from '../../components/ui/Badge';
import { Button, ButtonLink } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { Breadcrumb } from '../../components/ui/Nav';
import { Pagination } from '../../components/ui/Pagination';
import { Select } from '../../components/ui/Select';
import { Toolbar } from '../../components/ui/Toolbar';
import { EmptyState, ErrorState, LoadingBlock } from '../../components/ui/States';
import { usePerformance, type Cohort, type PerformanceLevel } from '../../features/analytics/api';
import { useCourseOptions } from '../../features/courses/api';
import { errorMessage } from '../../lib/api/errors';
import { cn } from '../../lib/cn';
import { FixedPage } from '../../components/ui/PageFrame';
import { PageHeader } from '../app/components/PageHeader';
import { Figures, Levels, StudentCoursesModal, capital } from './components/PerformanceParts';

type Filters = Omit<Cohort, 'user_id' | 'course'>;
interface Step {
  filters: Filters;
  level: PerformanceLevel;
  label: string;
}

const FIELD: Record<Exclude<PerformanceLevel, 'student'>, keyof Filters> = {
  year: 'passout_year',
  branch: 'branch',
  batch: 'group_id',
};
const NEXT: Record<Exclude<PerformanceLevel, 'student'>, PerformanceLevel> = { year: 'branch', branch: 'batch', batch: 'student' };
const LEVEL_NAME: Record<PerformanceLevel, string> = {
  year: 'Pass-out years',
  branch: 'Branches',
  batch: 'Batches',
  student: 'Students',
};
const GROUP_OPTIONS: { value: PerformanceLevel; label: string }[] = [
  { value: 'year', label: 'By year' },
  { value: 'branch', label: 'By branch' },
  { value: 'batch', label: 'By batch' },
  { value: 'student', label: 'By student' },
];

const root = (level: PerformanceLevel): Step => ({ filters: {}, level, label: `All ${LEVEL_NAME[level].toLowerCase()}` });

/** A link to the test tree for the students in `cohort`. */
function testsLink(cohort: Cohort): string {
  const params = new URLSearchParams(Object.entries(cohort).filter(([, v]) => v) as [string, string][]);
  return `${ROUTES.institutionTestAnalytics}?${params.toString()}`;
}

/**
 * Admin performance: everyone at the top, grouped by pass-out year, branch, batch
 * or student, drilling Year -> Branch -> Batch -> Student. The course filter shows
 * one course's scores (tests, practice, interview prep, IELTS) or all of them;
 * a student opens their scores course by course.
 */
export default function PerformancePage() {
  const [trail, setTrail] = useState<Step[]>([root('year')]);
  const [course, setCourse] = useState('');
  const [page, setPage] = useState(1);
  const [student, setStudent] = useState<{ id: string; name: string } | null>(null);
  const courses = useCourseOptions();
  const step = trail[trail.length - 1] ?? root('year');
  const data = usePerformance({ ...step.filters, course }, step.level, page);
  const scoped = (cohort: Cohort): Cohort => ({ ...cohort, course: course || undefined });

  const go = (steps: Step[]) => {
    setTrail(steps);
    setPage(1);
  };

  return (
    <FixedPage
      header={
        <PageHeader
          title="Performance"
          description="Scores of every course, overall and by pass-out year, branch, batch or student."
        />
      }
    >
      <Toolbar
        actions={
          <ButtonLink to={testsLink(scoped(step.filters))} variant="secondary" size="sm">
            <BarChart3 className="size-4" aria-hidden />
            <span className="hidden xl:inline">Test analytics for this view</span>
            <span className="xl:hidden">Tests</span>
          </ButtonLink>
        }
      >
        <div className="grid min-w-0 flex-1 grid-cols-2 gap-2 sm:flex sm:flex-none">
          <Select
            label="Group by"
            hideLabel
            size="sm"
            className="sm:w-40"
            value={trail[0]?.level ?? 'year'}
            options={GROUP_OPTIONS}
            onChange={(level) => go([root(level as PerformanceLevel)])}
          />
          <Select
            label="Course"
            hideLabel
            size="sm"
            className="sm:w-48"
            value={course}
            options={[{ value: '', label: 'All courses' }, ...(courses.data ?? []).map((c) => ({ value: c.key, label: c.title }))]}
            onChange={(value) => {
              setCourse(value);
              setPage(1);
            }}
          />
        </div>
      </Toolbar>
      {/* The trail shows once you open a group; at the top the list heading says it. */}
      {trail.length > 1 && (
        <Breadcrumb label="Performance path" items={trail} onSelect={(i) => go(trail.slice(0, i + 1))} className="mb-2" />
      )}

      {data.isPending ? (
        <LoadingBlock />
      ) : data.isError ? (
        <ErrorState message={errorMessage(data.error)} onRetry={() => void data.refetch()} />
      ) : (
        <div className={cn('space-y-4', data.isFetching && 'opacity-70')}>
          <Card className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-semibold text-fg">
                Overall: {data.data.scope.students} student{data.data.scope.students === 1 ? '' : 's'}
                {course && ` in ${courses.data?.find((c) => c.key === course)?.title ?? course}`}
              </h2>
              <Levels node={data.data.scope} />
            </div>
            <Figures node={data.data.scope} />
          </Card>

          <h2 className="text-sm font-semibold text-fg-muted">{LEVEL_NAME[data.data.level]}</h2>
          {data.data.nodes.length === 0 ? (
            <EmptyState
              title="No students here"
              description={course ? 'No approved student of this course matches.' : 'Onboard students with a pass-out year and branch to fill this view.'}
            />
          ) : (
            <ul className="grid grid-cols-1 gap-3 lg:grid-cols-2">
              {data.data.nodes.map((node) => {
                const level = data.data.level;
                const cohort: Cohort =
                  level === 'student' ? { ...step.filters, user_id: node.key } : { ...step.filters, [FIELD[level]]: node.key };
                return (
                  <li key={node.key}>
                    <Card className="flex h-full flex-col gap-3">
                      <div className="flex items-start justify-between gap-3">
                        <div className="min-w-0">
                          <p className="font-semibold break-words text-fg">{node.label}</p>
                          {level === 'student' && (
                            <p className="truncate text-xs text-fg-muted">
                              {node.email} | {node.passout_year ?? 'no year'} | {node.branch ?? 'no branch'}
                            </p>
                          )}
                        </div>
                        {level === 'student' && node.level && (
                          <Badge tone={node.level === 'advanced' ? 'success' : node.level === 'intermediate' ? 'info' : 'neutral'}>
                            {capital(node.level)}
                          </Badge>
                        )}
                      </div>
                      <Figures node={node} compact />
                      {level !== 'student' && <Levels node={node} />}
                      <div className="mt-auto flex flex-wrap gap-2">
                        {level === 'student' ? (
                          <Button size="sm" onClick={() => setStudent({ id: node.key, name: node.label })}>
                            <LineChart className="size-4" aria-hidden /> Scores by course
                          </Button>
                        ) : (
                          <Button size="sm" onClick={() => go([...trail, { filters: cohort, level: NEXT[level], label: node.label }])}>
                            Open <ChevronRight className="size-4" aria-hidden />
                          </Button>
                        )}
                        <ButtonLink to={testsLink(scoped(cohort))} size="sm" variant="secondary">
                          Test results
                        </ButtonLink>
                      </div>
                    </Card>
                  </li>
                );
              })}
            </ul>
          )}
          <Pagination
            pinned
            data={{ items: data.data.nodes, total: data.data.total, page: data.data.page, size: data.data.size, pages: data.data.pages }}
            onChange={setPage}
          />
        </div>
      )}
      {student && <StudentCoursesModal userId={student.id} name={student.name} onClose={() => setStudent(null)} />}
    </FixedPage>
  );
}
