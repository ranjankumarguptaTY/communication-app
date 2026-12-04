import { Check, X } from 'lucide-react';
import { useState } from 'react';

import { Badge } from '../../components/ui/Badge';
import { Card } from '../../components/ui/Card';
import { Select } from '../../components/ui/Field';
import { IconButton } from '../../components/ui/IconButton';
import { FixedPage } from '../../components/ui/PageFrame';
import { Pagination } from '../../components/ui/Pagination';
import { EmptyState, ErrorState, LoadingBlock } from '../../components/ui/States';
import { toast } from '../../components/ui/Toast';
import { FilterMenu, SearchBox, Toolbar, ToolbarButton, countActive } from '../../components/ui/Toolbar';
import { usePermission } from '../../features/auth/permissions';
import { useOpenCourses } from '../../features/courses/api';
import {
  useCourseRequests,
  useDecideRequests,
  type CourseRequest,
  type EnrollmentStatus,
} from '../../features/enrollments/api';
import { errorMessage } from '../../lib/api/errors';
import { formatDate } from '../../lib/format';
import { useDebounced } from '../../lib/useDebounced';
import { PageHeader } from '../app/components/PageHeader';

const STATUS: Record<EnrollmentStatus, { label: string; tone: 'success' | 'warning' | 'danger' }> = {
  pending: { label: 'Pending', tone: 'warning' },
  approved: { label: 'Approved', tone: 'success' },
  rejected: { label: 'Rejected', tone: 'danger' },
};

const STATUS_OPTIONS = [
  { value: 'pending', label: 'Pending' },
  { value: 'approved', label: 'Approved' },
  { value: 'rejected', label: 'Rejected' },
  { value: '', label: 'All' },
];

/** Course approvals: students ask for courses; staff of their organisation approve or reject. */
export default function ApprovalsPage() {
  const [status, setStatus] = useState<EnrollmentStatus | ''>('pending');
  const [course, setCourse] = useState('');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<string[]>([]);

  const courses = useOpenCourses();
  const requests = useCourseRequests({ status, course, search: useDebounced(search), page });
  const decide = useDecideRequests();
  const canWrite = usePermission('enrollments', 'write');

  const reset = <T,>(set: (v: T) => void) => (v: T) => {
    set(v);
    setPage(1);
    setSelected([]);
  };

  const act = (ids: string[], next: 'approved' | 'rejected') =>
    decide.mutate(
      { ids, status: next },
      {
        onSuccess: ({ updated }) => {
          setSelected([]);
          toast.success(`${updated} request${updated === 1 ? '' : 's'} ${next}.`);
        },
        onError: (error) => toast.error(errorMessage(error)),
      },
    );

  if (requests.isPending) return <LoadingBlock />;
  if (requests.isError) {
    return <ErrorState message="We could not load course requests." onRetry={() => void requests.refetch()} />;
  }

  const rows = requests.data.items;
  const toggle = (id: string) => setSelected((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));
  const allOnPage = rows.length > 0 && rows.every((r) => selected.includes(r.id));
  const rowActions = (row: CourseRequest) =>
    canWrite ? (
      <span className="flex justify-end gap-1">
        {row.status !== 'approved' && (
          <IconButton icon={Check} label={`Approve ${row.full_name} for ${row.course_title}`} size="sm" tone="primary" onClick={() => act([row.id], 'approved')} />
        )}
        {row.status !== 'rejected' && (
          <IconButton icon={X} label={`Reject ${row.full_name} for ${row.course_title}`} size="sm" tone="danger" onClick={() => act([row.id], 'rejected')} />
        )}
      </span>
    ) : null;
  const checkbox = (row: CourseRequest) =>
    canWrite ? (
      <input
        type="checkbox"
        className="size-5 accent-primary"
        checked={selected.includes(row.id)}
        onChange={() => toggle(row.id)}
        aria-label={`Select ${row.full_name}, ${row.course_title}`}
      />
    ) : null;

  return (
    <FixedPage
      header={
        <PageHeader
          title="Course approvals"
          description={`${requests.data.total} ${requests.data.total === 1 ? 'request matches' : 'requests match'} these filters.`}
        />
      }
    >
      <Toolbar
        actions={
          canWrite && selected.length > 0 ? (
            <>
              <ToolbarButton variant="secondary" icon={X} label={`Reject ${selected.length}`} loading={decide.isPending} onClick={() => act(selected, 'rejected')} />
              <ToolbarButton icon={Check} label={`Approve ${selected.length}`} loading={decide.isPending} onClick={() => act(selected, 'approved')} />
            </>
          ) : undefined
        }
      >
        <SearchBox value={search} placeholder="Name or email" label="Search requests" onChange={reset(setSearch)} />
        <FilterMenu
          active={countActive({ course, status: status === 'pending' ? '' : status || 'all' })}
          onClear={() => {
            reset(setStatus)('pending');
            setCourse('');
          }}
        >
          <Select label="Status" value={status} onChange={(v) => reset(setStatus)(v as EnrollmentStatus | '')} options={STATUS_OPTIONS} />
          <Select
            label="Course"
            value={course}
            onChange={reset(setCourse)}
            options={[{ value: '', label: 'All courses' }, ...(courses.data ?? []).map((c) => ({ value: c.key, label: c.title }))]}
          />
        </FilterMenu>
      </Toolbar>

      {rows.length === 0 ? (
        <EmptyState title="Nothing to review" description="New course requests from students show up here." />
      ) : (
        <>
          <ul className="grid gap-3 md:hidden">
            {rows.map((row) => (
              <li key={row.id}>
                <Card className="p-4">
                  <div className="flex items-start gap-3">
                    <label className="grid min-h-11 min-w-11 place-items-center">{checkbox(row)}</label>
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-medium text-fg">{row.full_name}</p>
                      <p className="truncate text-xs text-fg-subtle">{row.email}</p>
                      <p className="mt-2 flex flex-wrap items-center gap-1.5 text-xs text-fg-muted">
                        <Badge tone="accent">{row.course_title}</Badge>
                        <Badge tone={STATUS[row.status].tone}>{STATUS[row.status].label}</Badge>
                        <span>
                          {row.passout_year ?? ' - '} | {row.branch ?? ' - '}
                        </span>
                      </p>
                    </div>
                    {rowActions(row)}
                  </div>
                </Card>
              </li>
            ))}
          </ul>

          <Card padded={false} className="hidden overflow-hidden md:block">
            <div className="scroll-x">
              <table className="w-full min-w-[40rem] text-left text-sm">
                <thead className="bg-surface-2 text-xs text-fg-subtle uppercase">
                  <tr>
                    <th scope="col" className="w-12 px-4 py-3">
                      {canWrite && (
                        <input
                          type="checkbox"
                          className="size-5 accent-primary"
                          checked={allOnPage}
                          onChange={() => setSelected(allOnPage ? [] : rows.map((r) => r.id))}
                          aria-label="Select every request on this page"
                        />
                      )}
                    </th>
                    <th scope="col" className="px-4 py-3 font-medium">Student</th>
                    <th scope="col" className="px-4 py-3 font-medium">Year | branch</th>
                    <th scope="col" className="px-4 py-3 font-medium">Course</th>
                    <th scope="col" className="px-4 py-3 font-medium">Requested</th>
                    <th scope="col" className="px-4 py-3 font-medium">Status</th>
                    <th scope="col" className="px-4 py-3 font-medium">
                      <span className="sr-only">Actions</span>
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {rows.map((row) => (
                    <tr key={row.id} className="hover:bg-surface-2">
                      <td className="px-4 py-3">{checkbox(row)}</td>
                      <td className="px-4 py-3">
                        <p className="font-medium text-fg">{row.full_name}</p>
                        <p className="text-xs text-fg-subtle">{row.email}</p>
                      </td>
                      <td className="px-4 py-3 text-fg">
                        {row.passout_year ?? ' - '} | {row.branch ?? ' - '}
                      </td>
                      <td className="px-4 py-3 text-fg">{row.course_title}</td>
                      <td className="px-4 py-3 text-fg-muted">{row.requested_at ? formatDate(row.requested_at) : ' - '}</td>
                      <td className="px-4 py-3">
                        <Badge tone={STATUS[row.status].tone}>{STATUS[row.status].label}</Badge>
                      </td>
                      <td className="px-2 py-3">{rowActions(row)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}
      <Pagination pinned data={requests.data} onChange={setPage} noun="requests" />
    </FixedPage>
  );
}
