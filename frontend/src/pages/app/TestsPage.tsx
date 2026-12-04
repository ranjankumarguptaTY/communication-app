import { CalendarClock, ClipboardList, Plus } from 'lucide-react';
import { useState } from 'react';
import { useNavigate } from 'react-router';

import { ROUTES } from '../../app/routes';
import { Badge } from '../../components/ui/Badge';
import { Button, ButtonLink } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { Pagination } from '../../components/ui/Pagination';
import { EmptyState, ErrorState, LoadingBlock } from '../../components/ui/States';
import { TabbedPage } from '../../components/ui/Tabs';
import { Toolbar, ToolbarButton } from '../../components/ui/Toolbar';
import { toast } from '../../components/ui/Toast';
import { startTest, useMyTests, useStartAttempt, type MyTest, type MyTestsTab } from '../../features/tests/api';
import { errorMessage } from '../../lib/api/errors';
import { formatDateTime } from '../../lib/format';
import { PageHeader } from './components/PageHeader';
import { SelfTestModal } from './components/SelfTestModal';

const TABS: { id: MyTestsTab; label: string }[] = [
  { id: 'assigned', label: 'Assigned to me' },
  { id: 'practice', label: 'My practice tests' },
  { id: 'history', label: 'Results' },
];

const STATE: Record<MyTest['state'], { label: string; tone: 'info' | 'warning' | 'success' | 'neutral' | 'primary' }> = {
  upcoming: { label: 'Upcoming', tone: 'info' },
  open: { label: 'Open', tone: 'primary' },
  in_progress: { label: 'In progress', tone: 'warning' },
  submitted: { label: 'Submitted', tone: 'success' },
  closed: { label: 'Closed', tone: 'neutral' },
};

const KIND = { assigned: 'Assigned', self: 'Practice', module: 'Module test', rci: 'RCI assessment' } as const;

function TestRow({ test }: { test: MyTest }) {
  const navigate = useNavigate();
  const start = useStartAttempt(startTest);
  const state = STATE[test.state];

  let action = null;
  if (test.state === 'submitted' && test.attempt_id) {
    action = (
      <ButtonLink to={ROUTES.attemptResult(test.attempt_id)} size="sm" variant="secondary">
          View result
        </ButtonLink>
    );
  } else if (test.state === 'in_progress' && test.attempt_id) {
    action = (
      <ButtonLink to={ROUTES.attempt(test.attempt_id)} size="sm">Continue</ButtonLink>
    );
  } else if (test.state === 'open') {
    action = (
      <Button
        size="sm"
        loading={start.isPending}
        onClick={() =>
          start.mutate(test.id, {
            onSuccess: (attempt) => void navigate(ROUTES.attempt(attempt.id)),
            onError: (error) => toast.error(errorMessage(error)),
          })
        }
      >
        Start
      </Button>
    );
  }

  return (
    <Card padded={false} className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center">
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-1.5">
          <p className="mr-1 font-medium break-words text-fg">{test.title}</p>
          <Badge tone={state.tone}>{state.label}</Badge>
          {test.kind !== 'assigned' && <Badge>{KIND[test.kind]}</Badge>}
        </div>
        <p className="mt-1 text-xs text-fg-muted">
          {test.question_count} questions | {test.duration_minutes} min | {test.total_marks} marks
          {test.percent != null && <> | scored {test.percent.toFixed(0)}%</>}
        </p>
        {(test.starts_at || test.ends_at) && (
          <p className="mt-1 flex items-center gap-1 text-xs text-fg-subtle">
            <CalendarClock className="size-3.5" aria-hidden />
            {test.starts_at ? `Opens ${formatDateTime(test.starts_at)}` : ''}
            {test.starts_at && test.ends_at ? ' | ' : ''}
            {test.ends_at ? `Closes ${formatDateTime(test.ends_at)}` : ''}
          </p>
        )}
      </div>
      {action && <div className="sm:shrink-0">{action}</div>}
    </Card>
  );
}

/** Tests: assigned by staff, made by the student, and past results. */
export default function TestsPage() {
  const [tab, setTab] = useState<MyTestsTab>('assigned');
  const [page, setPage] = useState(1);
  const [building, setBuilding] = useState(false);
  const list = useMyTests(tab, page);

  return (
    <TabbedPage
      label="Test lists"
      tabs={TABS.map((t) => ({ key: t.id, label: t.label }))}
      value={tab}
      onChange={(next) => {
        setTab(next);
        setPage(1);
      }}
      header={
        <PageHeader
          title="Tests"
          description="Tests from your trainers, practice tests you make yourself, and every result."
        />
      }
    >
      <Toolbar actions={<ToolbarButton icon={Plus} label="Practice test" onClick={() => setBuilding(true)} />} />
      {list.isPending ? (
        <LoadingBlock />
      ) : list.isError ? (
        <ErrorState message={errorMessage(list.error)} onRetry={() => void list.refetch()} />
      ) : list.data.items.length === 0 ? (
        <EmptyState
          icon={<ClipboardList className="size-8" aria-hidden />}
          title={tab === 'assigned' ? 'No tests assigned yet' : tab === 'practice' ? 'No practice tests yet' : 'No results yet'}
          description={
            tab === 'assigned'
              ? 'Tests your trainers assign to you appear here.'
              : 'Make a practice test from the skills you are working on.'
          }
          action={
            tab !== 'assigned' ? (
              <Button variant="secondary" onClick={() => setBuilding(true)}>
                Make a practice test
              </Button>
            ) : undefined
          }
        />
      ) : (
        <ul className="space-y-2">
          {list.data.items.map((t) => (
            <li key={`${t.id}-${t.attempt_id ?? ''}`}>
              <TestRow test={t} />
            </li>
          ))}
        </ul>
      )}
      <Pagination pinned data={list.data} onChange={setPage} noun="tests" />
      {building && <SelfTestModal onClose={() => setBuilding(false)} />}
    </TabbedPage>
  );
}
