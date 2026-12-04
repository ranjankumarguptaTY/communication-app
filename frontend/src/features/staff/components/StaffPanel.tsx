import { UserPlus } from 'lucide-react';
import { useState } from 'react';

import { Badge } from '../../../components/ui/Badge';
import { Button } from '../../../components/ui/Button';
import { Card } from '../../../components/ui/Card';
import { Select } from '../../../components/ui/Field';
import { FilterMenu, SearchBox, Toolbar, ToolbarButton, countActive } from '../../../components/ui/Toolbar';
import { Pagination } from '../../../components/ui/Pagination';
import { EmptyState, ErrorState, LoadingBlock } from '../../../components/ui/States';
import { toast } from '../../../components/ui/Toast';
import { errorMessage } from '../../../lib/api/errors';
import { formatDate } from '../../../lib/format';
import { useDebounced } from '../../../lib/useDebounced';
import { usePermission } from '../../auth/permissions';
import { useAuthStore } from '../../auth/store';
import { MANAGEMENT_ROLES, type ManagementRole } from '../../auth/types';
import { ROLE_LABELS, useStaff, useStaffOrganizations, useUpdateStaff, type Staff } from '../api';
import { AddStaffModal } from './AddStaffModal';

const ROLE_OPTIONS = MANAGEMENT_ROLES.map((role) => ({ value: role, label: ROLE_LABELS[role] }));

/**
 * Admins, managers and trainers. `crossOrg` (platform staff) lists every
 * organisation's team with an organisation filter; otherwise the caller's own team.
 */
export function StaffPanel({ crossOrg }: { crossOrg: boolean }) {
  const feature = crossOrg ? 'platform_staff' : 'staff';
  const canWrite = usePermission(feature, 'write');
  const canFull = usePermission(feature, 'full');
  const me = useAuthStore((state) => state.user);

  const [search, setSearch] = useState('');
  const [role, setRole] = useState<ManagementRole | ''>('');
  const [organization, setOrganization] = useState('');
  const [page, setPage] = useState(1);
  const [adding, setAdding] = useState(false);

  const staff = useStaff({ search: useDebounced(search), role, organization, page });
  const orgs = useStaffOrganizations('', crossOrg);
  const update = useUpdateStaff();

  const change = (member: Staff, payload: { role?: ManagementRole; is_active?: boolean }) =>
    update.mutate(
      { id: member.id, ...payload },
      {
        onSuccess: () => toast.success(`${member.full_name} updated.`),
        onError: (error) => toast.error(errorMessage(error)),
      },
    );

  return (
    <div>
      <Toolbar actions={canWrite && <ToolbarButton icon={UserPlus} label="Add member" onClick={() => setAdding(true)} />}>
        <SearchBox
          value={search}
          placeholder="Name or email"
          label="Search the team"
          onChange={(value) => {
            setSearch(value);
            setPage(1);
          }}
        />
        <FilterMenu
          active={countActive({ role, organization: crossOrg ? organization : '' })}
          onClear={() => {
            setRole('');
            setOrganization('');
            setPage(1);
          }}
        >
          <Select
            label="Role"
            value={role}
            options={[{ value: '', label: 'All roles' }, ...ROLE_OPTIONS]}
            onChange={(value) => {
              setRole(value as ManagementRole | '');
              setPage(1);
            }}
          />
          {crossOrg && (
            <Select
              label="Organisation"
              value={organization}
              options={[
                { value: '', label: 'All organisations' },
                ...(orgs.data ?? []).map((org) => ({ value: org.id, label: org.name })),
              ]}
              onChange={(value) => {
                setOrganization(value);
                setPage(1);
              }}
            />
          )}
        </FilterMenu>
      </Toolbar>

      {staff.isPending ? (
        <LoadingBlock />
      ) : staff.isError ? (
        <ErrorState message="We could not load the team." onRetry={() => void staff.refetch()} />
      ) : staff.data.items.length === 0 ? (
        <EmptyState title="No team members match" description="Add someone, or clear the filters." />
      ) : (
        <Card padded={false} className="overflow-hidden">
          <ul className="divide-y divide-border">
            {staff.data.items.map((member) => {
              const self = member.id === me?.id;
              return (
                <li
                  key={member.id}
                  className="flex flex-col gap-3 p-4 md:flex-row md:items-center md:justify-between"
                >
                  <div className="min-w-0">
                    <p className="flex flex-wrap items-center gap-2 font-medium text-fg">
                      <span className="truncate">{member.full_name}</span>
                      {!member.is_active && <Badge tone="warning">Suspended</Badge>}
                      {self && <Badge>You</Badge>}
                    </p>
                    <p className="truncate text-xs text-fg-subtle">{member.email}</p>
                    <p className="mt-1 text-xs text-fg-subtle">
                      {crossOrg && `${member.organization_name} | `}
                      Added {formatDate(member.created_at)}
                    </p>
                  </div>
                  <div className="flex flex-col gap-2 sm:flex-row sm:items-center md:shrink-0">
                    {canWrite && !self ? (
                      <div className="w-full sm:w-36">
                        <Select
                          label={`Role of ${member.full_name}`}
                          hideLabel
                          size="sm"
                          value={member.role}
                          disabled={update.isPending}
                          onChange={(value) => change(member, { role: value as ManagementRole })}
                          options={ROLE_OPTIONS}
                        />
                      </div>
                    ) : (
                      <Badge tone="primary">{ROLE_LABELS[member.role]}</Badge>
                    )}
                    {canFull && !self && (
                      <Button
                        size="sm"
                        variant={member.is_active ? 'ghost' : 'secondary'}
                        className={member.is_active ? 'min-h-11 text-danger' : 'min-h-11'}
                        onClick={() => change(member, { is_active: !member.is_active })}
                      >
                        {member.is_active ? 'Suspend' : 'Restore'}
                      </Button>
                    )}
                  </div>
                </li>
              );
            })}
          </ul>
        </Card>
      )}
      <Pagination pinned data={staff.data} onChange={setPage} noun="members" />

      <AddStaffModal
        open={adding}
        onClose={() => setAdding(false)}
        crossOrg={crossOrg}
        defaultOrganization={organization}
      />
    </div>
  );
}
