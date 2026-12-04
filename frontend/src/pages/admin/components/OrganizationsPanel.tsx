import { Plus } from 'lucide-react';
import { useState } from 'react';

import { Badge } from '../../../components/ui/Badge';
import { Button } from '../../../components/ui/Button';
import { Card } from '../../../components/ui/Card';
import { Pagination } from '../../../components/ui/Pagination';
import { EmptyState, ErrorState, LoadingBlock } from '../../../components/ui/States';
import { SearchBox, Toolbar, ToolbarButton } from '../../../components/ui/Toolbar';
import { useInstitutions } from '../../../features/admin/api';
import { usePermission } from '../../../features/auth/permissions';
import { formatDate } from '../../../lib/format';
import { useDebounced } from '../../../lib/useDebounced';

/** Customer organisations (colleges, employers), searchable and paginated. */
export function OrganizationsPanel({ onCreate }: { onCreate: () => void }) {
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const orgs = useInstitutions({ search: useDebounced(search), page });
  const canCreate = usePermission('organizations', 'write');
  const filtered = search.trim().length > 0;

  return (
    <div>
      <Toolbar actions={canCreate && <ToolbarButton icon={Plus} label="New organisation" onClick={onCreate} />}>
        <SearchBox
          value={search}
          placeholder="Organisation name"
          label="Search organisations"
          onChange={(value) => {
            setSearch(value);
            setPage(1);
          }}
        />
      </Toolbar>

      {orgs.isPending ? (
        <LoadingBlock />
      ) : orgs.isError ? (
        <ErrorState message="We could not load organisations." onRetry={() => void orgs.refetch()} />
      ) : orgs.data.items.length === 0 ? (
        <EmptyState
          title={filtered ? 'No organisations match' : 'No organisations yet'}
          description={
            filtered
              ? 'Try a different name.'
              : 'Create one to onboard a college or employer and its first admin.'
          }
          action={
            canCreate && !filtered ? (
              <Button className="mt-2" onClick={onCreate}>
                Create an organisation
              </Button>
            ) : undefined
          }
        />
      ) : (
        <ul className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {orgs.data.items.map((org) => (
            <li key={org.id}>
              <Card className="h-full">
                <div className="flex items-start justify-between gap-3">
                  <h3 className="min-w-0 truncate text-base font-semibold text-fg">{org.name}</h3>
                  <Badge tone="primary">{org.seats} seats</Badge>
                </div>
                <p className="mt-2 truncate text-sm text-fg-muted">{org.contact_email}</p>
                <p className="mt-1 text-xs text-fg-subtle">Added {formatDate(org.created_at)}</p>
              </Card>
            </li>
          ))}
        </ul>
      )}
      <Pagination pinned data={orgs.data} onChange={setPage} noun="organisations" />
    </div>
  );
}
