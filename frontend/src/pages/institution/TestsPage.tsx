import { CalendarClock, ClipboardList, Clock, Pencil, Plus, Trash2, Users } from 'lucide-react';
import { useState } from 'react';

import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { Modal } from '../../components/ui/Modal';
import { Pagination } from '../../components/ui/Pagination';
import { EmptyState, ErrorState, LoadingBlock } from '../../components/ui/States';
import { toast } from '../../components/ui/Toast';
import { usePermission } from '../../features/auth/permissions';
import { courseTitle, useCourseOptions } from '../../features/courses/api';
import {
  deleteTest,
  updateTestSettings,
  useStaffTests,
  useTestAttempts,
  useTestMutation,
  type StaffTest,
  type TestStatus,
} from '../../features/tests/staffApi';
import { errorMessage } from '../../lib/api/errors';
import { formatDateTime } from '../../lib/format';
import { useDebounced } from '../../lib/useDebounced';
import { SearchBox, Toolbar, ToolbarButton } from '../../components/ui/Toolbar';
import { FixedPage } from '../../components/ui/PageFrame';
import { PageHeader } from '../app/components/PageHeader';
import { TestBuilderModal } from './components/TestBuilderModal';

const STATUS: Record<TestStatus, { label: string; tone: 'warning' | 'success' | 'neutral' }> = {
  draft: { label: 'Draft', tone: 'warning' },
  published: { label: 'Published', tone: 'success' },
  closed: { label: 'Closed', tone: 'neutral' },
};

function AttemptsModal({ test, onClose }: { test: StaffTest; onClose: () => void }) {
  const [page, setPage] = useState(1);
  const list = useTestAttempts(test.id, page);
  return (
    <Modal open onClose={onClose} size="lg" title={`Attempts: ${test.title}`}>
      {list.isPending ? (
        <LoadingBlock />
      ) : list.isError ? (
        <ErrorState message={errorMessage(list.error)} />
      ) : list.data.items.length === 0 ? (
        <EmptyState title="No attempts yet" />
      ) : (
        <div className="scroll-x rounded-xl border border-border">
          <table className="w-full min-w-120 text-left text-sm">
            <thead className="bg-surface-2 text-xs text-fg-muted">
              <tr>
                <th className="px-3 py-2 font-medium">Student</th>
                <th className="px-3 py-2 font-medium">Status</th>
                <th className="px-3 py-2 font-medium">Score</th>
                <th className="px-3 py-2 font-medium">Submitted</th>
              </tr>
            </thead>
            <tbody>
              {list.data.items.map((a) => (
                <tr key={a.id} className="border-t border-border">
                  <td className="px-3 py-2">
                    <p className="font-medium text-fg">{a.full_name}</p>
                    <p className="text-xs text-fg-muted">{a.email}</p>
                  </td>
                  <td className="px-3 py-2">{a.status === 'submitted' ? 'Submitted' : 'In progress'}</td>
                  <td className="px-3 py-2 tabular-nums">
                    {a.percent != null ? `${a.percent.toFixed(0)}% (${a.score}/${a.max_score})` : ' - '}
                  </td>
                  <td className="px-3 py-2 text-fg-muted">{a.submitted_at ? formatDateTime(a.submitted_at) : ' - '}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <Pagination data={list.data} onChange={setPage} noun="attempts" />
    </Modal>
  );
}

function audience(t: StaffTest): string {
  const a = t.assign;
  if (a.all_students) return 'Every student';
  const parts = [
    a.group_ids.length ? `${a.group_ids.length} batch${a.group_ids.length === 1 ? '' : 'es'}` : '',
    a.passout_years.length ? `pass-out ${a.passout_years.join(', ')}` : '',
    a.branches.length ? a.branches.join(', ') : '',
  ].filter(Boolean);
  return parts.length ? parts.join(' | ') : 'Nobody yet';
}

/** Staff build tests from the question bank and assign them to batches, years or branches. */
export default function InstitutionTestsPage() {
  const canWrite = usePermission('tests', 'write');
  const canDelete = usePermission('tests', 'full');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState<string | null | undefined>(undefined);
  const [viewing, setViewing] = useState<StaffTest | null>(null);
  const debounced = useDebounced(search);
  const list = useStaffTests(debounced, page);
  const courses = useCourseOptions();

  const setStatus = useTestMutation(({ id, status }: { id: string; status: TestStatus }) => updateTestSettings(id, { status }), {
    onSuccess: (t) => toast.success(`Test ${t.status === 'published' ? 'published' : t.status}.`),
    onError: (e) => toast.error(errorMessage(e)),
  });
  const remove = useTestMutation((id: string) => deleteTest(id), {
    onSuccess: () => toast.success('Test deleted.'),
    onError: (e) => toast.error(errorMessage(e)),
  });

  return (
    <FixedPage
      header={
        <PageHeader
          title="Tests"
          description="Build tests from the question bank and assign them to batches, pass-out years or branches."
        />
      }
    >
      <Toolbar actions={canWrite && <ToolbarButton icon={Plus} label="New test" onClick={() => setEditing(null)} />}>
        <SearchBox
          value={search}
          placeholder="Test title"
          label="Search tests"
          onChange={(value) => {
            setSearch(value);
            setPage(1);
          }}
        />
      </Toolbar>

      {list.isPending ? (
        <LoadingBlock />
      ) : list.isError ? (
        <ErrorState message={errorMessage(list.error)} onRetry={() => void list.refetch()} />
      ) : list.data.items.length === 0 ? (
        <EmptyState
          icon={<ClipboardList className="size-8" aria-hidden />}
          title="No tests yet"
          description="Pick questions by hand or let the bank draw them by difficulty."
        />
      ) : (
        <ul className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {list.data.items.map((t) => (
            <li key={t.id}>
              <Card className="flex h-full flex-col gap-3">
                <div className="flex items-start justify-between gap-3">
                  <h2 className="text-base font-semibold break-words text-fg">{t.title}</h2>
                  <Badge tone={STATUS[t.status].tone}>{STATUS[t.status].label}</Badge>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {t.course && <Badge tone="primary">{courseTitle(courses.data, t.course)}</Badge>}
                  {t.audience === 'all' && <Badge tone="info">All organisations</Badge>}
                  <Badge>
                    <Clock className="size-3.5" aria-hidden /> {t.duration_minutes} min
                  </Badge>
                  <Badge>{t.question_count} questions</Badge>
                  <Badge>{t.total_marks} marks</Badge>
                  <Badge tone="primary">
                    <Users className="size-3.5" aria-hidden /> {t.attempt_count} attempts
                  </Badge>
                </div>
                <p className="text-xs text-fg-muted">{audience(t)}</p>
                {(t.starts_at || t.ends_at) && (
                  <p className="flex items-center gap-1 text-xs text-fg-subtle">
                    <CalendarClock className="size-3.5" aria-hidden />
                    {t.starts_at ? formatDateTime(t.starts_at) : 'Now'} - {t.ends_at ? formatDateTime(t.ends_at) : 'no end'}
                  </p>
                )}
                <div className="mt-auto flex flex-wrap gap-2 border-t border-border pt-3">
                  <Button size="sm" variant="secondary" onClick={() => setViewing(t)}>
                    Attempts
                  </Button>
                  {canWrite && t.attempt_count === 0 && (
                    <Button size="sm" variant="ghost" onClick={() => setEditing(t.id)}>
                      <Pencil className="size-4" aria-hidden /> Edit
                    </Button>
                  )}
                  {canWrite && t.status !== 'published' && (
                    <Button size="sm" variant="ghost" onClick={() => setStatus.mutate({ id: t.id, status: 'published' })}>
                      Publish
                    </Button>
                  )}
                  {canWrite && t.status === 'published' && (
                    <Button size="sm" variant="ghost" onClick={() => setStatus.mutate({ id: t.id, status: 'closed' })}>
                      Close
                    </Button>
                  )}
                  {canDelete && t.attempt_count === 0 && (
                    <Button
                      size="sm"
                      variant="ghost"
                      aria-label={`Delete ${t.title}`}
                      onClick={() => {
                        if (window.confirm(`Delete "${t.title}"?`)) remove.mutate(t.id);
                      }}
                    >
                      <Trash2 className="size-4" aria-hidden />
                    </Button>
                  )}
                </div>
              </Card>
            </li>
          ))}
        </ul>
      )}
      <Pagination pinned data={list.data} onChange={setPage} noun="tests" />
      {editing !== undefined && <TestBuilderModal testId={editing} onClose={() => setEditing(undefined)} />}
      {viewing && <AttemptsModal test={viewing} onClose={() => setViewing(null)} />}
    </FixedPage>
  );
}
