import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { Badge } from '../../../components/ui/Badge';
import { Button } from '../../../components/ui/Button';
import { Card } from '../../../components/ui/Card';
import { Select } from '../../../components/ui/Field';
import { FilterMenu, SearchBox, Toolbar, countActive } from '../../../components/ui/Toolbar';
import { Pagination } from '../../../components/ui/Pagination';
import { EmptyState, ErrorState, LoadingBlock } from '../../../components/ui/States';
import { toast } from '../../../components/ui/Toast';
import { grantSubscription, setUserActive, useAdminUsers } from '../../../features/admin/api';
import { isSuperAdmin, usePermission } from '../../../features/auth/permissions';
import { useAuthStore } from '../../../features/auth/store';
import type { Role } from '../../../features/auth/types';
import { errorMessage } from '../../../lib/api/errors';
import { BILLING_ENABLED } from '../../../lib/config';
import { formatDate, titleCase } from '../../../lib/format';
import { useDebounced } from '../../../lib/useDebounced';

const PAGE_SIZE = 20;

const ROLE_OPTIONS = [
  { value: '', label: 'All roles' },
  { value: 'learner', label: 'Learner' },
  { value: 'trainer', label: 'Trainer' },
  { value: 'manager', label: 'Manager' },
  { value: 'admin', label: 'Admin' },
  { value: 'super_admin', label: 'Super admin' },
];

export function UsersPanel() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');
  const [role, setRole] = useState<Role | ''>('');
  const [page, setPage] = useState(1);

  const users = useAdminUsers({ search: useDebounced(search), role, page, size: PAGE_SIZE });
  const me = useAuthStore((state) => state.user);
  const canManage = usePermission('accounts', 'full');
  const invalidate = () => queryClient.invalidateQueries({ queryKey: ['admin', 'users'] });

  const setActive = useMutation({
    mutationFn: ({ id, active }: { id: string; active: boolean }) =>
      setUserActive(id, active),
    onSuccess: async () => {
      await invalidate();
      toast.success('Account updated.');
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  const grant = useMutation({
    mutationFn: (id: string) => grantSubscription(id, 'm12'),
    onSuccess: () => toast.success('12-month licence granted.'),
    onError: (error) => toast.error(errorMessage(error)),
  });

  if (users.isPending) return <LoadingBlock />;
  if (users.isError) {
    return <ErrorState message="We could not load the user list." onRetry={() => void users.refetch()} />;
  }

  const items = users.data.items;

  return (
    <div>
      <Toolbar>
        <SearchBox
          value={search}
          placeholder="Name or email"
          label="Search accounts"
          onChange={(value) => {
            setSearch(value);
            setPage(1);
          }}
        />
        <FilterMenu
          active={countActive({ role })}
          onClear={() => {
            setRole('');
            setPage(1);
          }}
        >
          <Select
            label="Role"
            value={role}
            onChange={(value) => {
              setRole(value as Role | '');
              setPage(1);
            }}
            options={ROLE_OPTIONS}
          />
        </FilterMenu>
      </Toolbar>

      {items.length === 0 ? (
        <EmptyState title="No accounts match" description="Try a different search or role." />
      ) : (
        <Card padded={false} className="overflow-hidden">
          <div className="scroll-x">
            <table className="w-full min-w-[46rem] text-left text-sm">
              <thead className="bg-surface-2 text-xs text-fg-subtle uppercase">
                <tr>
                  <th scope="col" className="px-4 py-3 font-medium">Account</th>
                  <th scope="col" className="px-4 py-3 font-medium">Role</th>
                  <th scope="col" className="px-4 py-3 font-medium">Joined</th>
                  <th scope="col" className="px-4 py-3 font-medium">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {items.map((user) => (
                  <tr key={user.id} className="hover:bg-surface-2">
                    <td className="px-4 py-3">
                      <p className="font-medium text-fg">{user.full_name}</p>
                      <p className="text-xs text-fg-subtle">{user.email}</p>
                    </td>
                    <td className="px-4 py-3">
                      <Badge tone={user.role === 'super_admin' ? 'danger' : 'neutral'}>
                        {titleCase(user.role)}
                      </Badge>
                      {!user.is_active && (
                        <Badge tone="warning" className="ml-1.5">
                          Suspended
                        </Badge>
                      )}
                    </td>
                    <td className="px-4 py-3 text-xs text-fg-muted">{formatDate(user.created_at)}</td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-2">
                        {BILLING_ENABLED && (
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={() => grant.mutate(user.id)}
                            loading={grant.isPending && grant.variables === user.id}
                          >
                            Grant 12 months
                          </Button>
                        )}
                        {canManage &&
                          user.id !== me?.id &&
                          (user.role !== 'super_admin' || isSuperAdmin(me)) && (
                            <Button
                              size="sm"
                              variant={user.is_active ? 'ghost' : 'secondary'}
                              className={user.is_active ? 'text-danger' : undefined}
                              onClick={() => setActive.mutate({ id: user.id, active: !user.is_active })}
                            >
                              {user.is_active ? 'Suspend' : 'Restore'}
                            </Button>
                          )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      <Pagination pinned data={users.data} onChange={setPage} noun="accounts" />
    </div>
  );
}
