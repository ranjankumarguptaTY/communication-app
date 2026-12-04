import { useMutation } from '@tanstack/react-query';
import { Download, Pencil, UserPlus } from 'lucide-react';
import { useState } from 'react';

import { Badge } from '../../components/ui/Badge';
import { Card } from '../../components/ui/Card';
import { IconButton } from '../../components/ui/IconButton';
import { Select } from '../../components/ui/Field';
import { Pagination } from '../../components/ui/Pagination';
import { EmptyState, ErrorState, LoadingBlock } from '../../components/ui/States';
import { toast } from '../../components/ui/Toast';
import { FilterMenu, SearchBox, Toolbar, ToolbarButton, countActive } from '../../components/ui/Toolbar';
import { usePermission } from '../../features/auth/permissions';
import { courseTitle, useCourseOptions, type OpenCourse } from '../../features/courses/api';
import {
  exportLearners,
  LEVELS,
  useFacets,
  useGroupOptions,
  useLearners,
  type LearnerRow,
  type Level,
} from '../../features/institution/api';
import { errorMessage } from '../../lib/api/errors';
import { formatPercent } from '../../lib/format';
import { useDebounced } from '../../lib/useDebounced';
import { FixedPage } from '../../components/ui/PageFrame';
import { PageHeader } from '../app/components/PageHeader';
import { BulkOnboardModal } from './components/BulkOnboardModal';
import { GroupFilter } from './components/GroupFilter';
import { StudentProfileModal } from './components/StudentProfileModal';

const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);
const LEVEL_TONE: Record<Level, 'neutral' | 'info' | 'success'> = {
  beginner: 'neutral',
  intermediate: 'info',
  advanced: 'success',
};

function Profile({ row, courses }: { row: LearnerRow; courses: OpenCourse[] | undefined }) {
  return (
    <span className="flex flex-wrap items-center gap-1.5">
      {row.level && <Badge tone={LEVEL_TONE[row.level]}>{capital(row.level)}</Badge>}
      {row.courses.map((key) => (
        <Badge key={key} tone="accent">
          {courseTitle(courses, key)}
        </Badge>
      ))}
    </span>
  );
}

/** Students: profile (year, branch, batch, level), progress, onboarding and export. */
export default function LearnersPage() {
  const [groupId, setGroupId] = useState('');
  const [year, setYear] = useState('');
  const [branch, setBranch] = useState('');
  const [level, setLevel] = useState<Level | ''>('');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [onboarding, setOnboarding] = useState(false);
  const [editing, setEditing] = useState<LearnerRow | null>(null);

  const groups = useGroupOptions();
  const courseOptions = useCourseOptions();
  const facets = useFacets();
  const learners = useLearners({
    groupId,
    passoutYear: year ? Number(year) : undefined,
    branch,
    level,
    search: useDebounced(search),
    page,
  });
  const canWrite = usePermission('learners', 'write');
  const reset = <T,>(set: (v: T) => void) => (v: T) => {
    set(v);
    setPage(1);
  };

  const download = useMutation({
    mutationFn: () => exportLearners(groupId || undefined),
    onSuccess: (blob) => {
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'rhetora-students.xlsx';
      link.click();
      URL.revokeObjectURL(url);
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  if (learners.isPending) return <LoadingBlock />;
  if (learners.isError) {
    return <ErrorState message="We could not load your students." onRetry={() => void learners.refetch()} />;
  }

  const rows = learners.data.items;
  const groupName = (id: string) => groups.data?.find((g) => g.id === id)?.name;
  const batches = (row: LearnerRow) => row.group_ids.map(groupName).filter(Boolean).join(', ') || ' - ';
  const editButton = (row: LearnerRow) =>
    canWrite ? (
      <IconButton icon={Pencil} label={`Edit ${row.full_name}`} size="sm" onClick={() => setEditing(row)} />
    ) : null;

  return (
    <FixedPage
      header={
        <PageHeader
          title="Students"
          description={`${learners.data.total} ${learners.data.total === 1 ? 'student matches' : 'students match'} these filters.`}
        />
      }
    >

      <Toolbar
        actions={
          <>
            <ToolbarButton
              variant="secondary"
              icon={Download}
              label="Export"
              loading={download.isPending}
              onClick={() => download.mutate()}
            />
            {canWrite && <ToolbarButton icon={UserPlus} label="Onboard" onClick={() => setOnboarding(true)} />}
          </>
        }
      >
        <SearchBox value={search} placeholder="Name or email" label="Search students" onChange={reset(setSearch)} />
        <FilterMenu
          active={countActive({ groupId, year, branch, level })}
          onClear={() => {
            setGroupId('');
            setYear('');
            setBranch('');
            setLevel('');
            setPage(1);
          }}
        >
          <GroupFilter groups={groups.data ?? []} value={groupId} onChange={reset(setGroupId)} />
          <Select
            label="Pass-out year"
            value={year}
            onChange={(value) => reset(setYear)(value)}
            options={[{ value: '', label: 'All years' }, ...(facets.data?.passout_years ?? []).map((y) => ({ value: String(y), label: String(y) }))]}
          />
          <Select
            label="Branch"
            value={branch}
            onChange={(value) => reset(setBranch)(value)}
            options={[{ value: '', label: 'All branches' }, ...(facets.data?.branches ?? []).map((b) => ({ value: b, label: b }))]}
          />
          <Select
            label="Level group"
            value={level}
            onChange={(value) => reset(setLevel)(value as Level | '')}
            options={[{ value: '', label: 'All levels' }, ...LEVELS.map((l) => ({ value: l, label: capital(l) }))]}
          />
        </FilterMenu>
      </Toolbar>

      {rows.length === 0 ? (
        <EmptyState title="No students to show" description="Onboard your roster, or clear the filters to see everyone." />
      ) : (
        <>
          {/* Phones: stacked cards */}
          <ul className="grid gap-3 md:hidden">
            {rows.map((row) => (
              <li key={row.id}>
                <Card className="p-4">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-fg">{row.full_name}</p>
                      <p className="truncate text-xs text-fg-subtle">{row.email}</p>
                    </div>
                    {editButton(row)}
                  </div>
                  <div className="mt-2">
                    <Profile row={row} courses={courseOptions.data} />
                  </div>
                  <dl className="mt-3 grid grid-cols-3 gap-2 text-xs">
                    <div>
                      <dt className="text-fg-subtle">Year | branch</dt>
                      <dd className="font-medium text-fg">
                        {row.passout_year ?? ' - '} | {row.branch ?? ' - '}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-fg-subtle">Batch</dt>
                      <dd className="truncate font-medium text-fg">{batches(row)}</dd>
                    </div>
                    <div>
                      <dt className="text-fg-subtle">Accuracy</dt>
                      <dd className="font-medium text-fg">{formatPercent(row.average_accuracy)}</dd>
                    </div>
                  </dl>
                </Card>
              </li>
            ))}
          </ul>

          {/* Tablet and up: a table that scrolls inside its own container */}
          <Card padded={false} className="hidden overflow-hidden md:block">
            <div className="scroll-x">
              <table className="w-full min-w-[52rem] text-left text-sm">
                <thead className="bg-surface-2 text-xs text-fg-subtle uppercase">
                  <tr>
                    <th scope="col" className="px-4 py-3 font-medium">Student</th>
                    <th scope="col" className="px-4 py-3 font-medium">Year</th>
                    <th scope="col" className="px-4 py-3 font-medium">Branch</th>
                    <th scope="col" className="px-4 py-3 font-medium">Batch</th>
                    <th scope="col" className="px-4 py-3 font-medium">Group</th>
                    <th scope="col" className="px-4 py-3 font-medium">Accuracy</th>
                    <th scope="col" className="px-4 py-3 font-medium">
                      <span className="sr-only">Actions</span>
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {rows.map((row) => (
                    <tr key={row.id} className="hover:bg-surface-2">
                      <td className="px-4 py-3">
                        <p className="font-medium text-fg">{row.full_name}</p>
                        <p className="text-xs text-fg-subtle">{row.email}</p>
                      </td>
                      <td className="px-4 py-3 text-fg tabular-nums">{row.passout_year ?? ' - '}</td>
                      <td className="px-4 py-3 text-fg">{row.branch ?? ' - '}</td>
                      <td className="px-4 py-3 text-fg">{batches(row)}</td>
                      <td className="px-4 py-3">
                        <Profile row={row} courses={courseOptions.data} />
                      </td>
                      <td className="px-4 py-3">
                        <Badge tone={row.average_accuracy >= 80 ? 'success' : 'neutral'}>
                          {formatPercent(row.average_accuracy)}
                        </Badge>
                      </td>
                      <td className="px-2 py-3 text-right">{editButton(row)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}
      <Pagination pinned data={learners.data} onChange={setPage} noun="students" />

      <BulkOnboardModal
        open={onboarding}
        onClose={() => setOnboarding(false)}
        groups={groups.data ?? []}
        onDone={() => void learners.refetch()}
      />
      {editing && (
        <StudentProfileModal
          student={editing}
          groups={groups.data ?? []}
          onClose={() => setEditing(null)}
          onSaved={() => void learners.refetch()}
        />
      )}
    </FixedPage>
  );
}
