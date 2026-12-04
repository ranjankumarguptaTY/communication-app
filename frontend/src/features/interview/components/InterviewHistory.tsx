import { ChevronRight } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router';

import { ROUTES } from '../../../app/routes';
import { Badge } from '../../../components/ui/Badge';
import { Pagination } from '../../../components/ui/Pagination';
import { EmptyState, LoadingBlock } from '../../../components/ui/States';
import { formatDateTime } from '../../../lib/format';
import { useInterviews } from '../api';

/** Past HR interviews, newest first. */
export function InterviewHistory() {
  const [page, setPage] = useState(1);
  const list = useInterviews(page);

  if (list.isPending) return <LoadingBlock />;
  if (!list.data || list.data.total === 0) {
    return (
      <EmptyState title="Nothing yet" description="Your HR rounds and their scored reports will be listed here." />
    );
  }
  return (
    <>
      <ul className="divide-y divide-border">
        {list.data.items.map((interview) => (
          <li key={interview.id}>
            <Link
              to={ROUTES.interview(interview.id)}
              className="flex min-h-14 items-center justify-between gap-3 py-3 hover:opacity-80"
            >
              <div className="min-w-0">
                <p className="truncate text-sm font-medium text-fg">{interview.role}</p>
                <p className="text-xs text-fg-subtle">{formatDateTime(interview.created_at)}</p>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                {interview.status === 'completed' ? (
                  <Badge tone={(interview.overall_score ?? 0) >= 70 ? 'success' : 'warning'}>
                    {interview.overall_score}/100
                  </Badge>
                ) : (
                  <Badge tone="info">In progress</Badge>
                )}
                <ChevronRight className="size-4 text-fg-subtle" aria-hidden />
              </div>
            </Link>
          </li>
        ))}
      </ul>
      <Pagination data={list.data} onChange={setPage} />
    </>
  );
}
