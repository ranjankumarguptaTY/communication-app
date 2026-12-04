import { ChevronRight } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router';

import { ROUTES } from '../../../app/routes';
import { Badge } from '../../../components/ui/Badge';
import { Pagination } from '../../../components/ui/Pagination';
import { EmptyState, LoadingBlock } from '../../../components/ui/States';
import { formatDateTime } from '../../../lib/format';
import { useDiscussions } from '../api';

export function DiscussionHistory() {
  const [page, setPage] = useState(1);
  const list = useDiscussions(page);

  if (list.isPending) return <LoadingBlock />;
  if (!list.data || list.data.total === 0) {
    return <EmptyState title="No discussions yet" description="Your group discussions and their feedback will be listed here." />;
  }
  return (
    <>
      <ul className="divide-y divide-border">
        {list.data.items.map((d) => (
          <li key={d.id}>
            <Link to={ROUTES.discussion(d.id)} className="flex min-h-14 items-center justify-between gap-3 py-3 hover:opacity-80">
              <div className="min-w-0">
                <p className="truncate text-sm font-medium text-fg">{d.topic}</p>
                <p className="text-xs text-fg-subtle">{formatDateTime(d.created_at)}</p>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                {d.status === 'completed' ? (
                  <Badge tone={(d.overall_score ?? 0) >= 70 ? 'success' : 'warning'}>{d.overall_score}/100</Badge>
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
