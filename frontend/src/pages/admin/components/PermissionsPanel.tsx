import { useState } from 'react';

import { Button } from '../../../components/ui/Button';
import { Card, CardHeader } from '../../../components/ui/Card';
import { ErrorState, LoadingBlock } from '../../../components/ui/States';
import { toast } from '../../../components/ui/Toast';
import { Select } from '../../../components/ui/Select';
import {
  useAccessMatrix,
  useSaveRoleGrants,
  type AccessMatrix,
  type FeatureDef,
} from '../../../features/admin/accessApi';
import { MANAGEMENT_ROLES, type Level, type ManagementRole } from '../../../features/auth/types';
import { ROLE_LABELS } from '../../../features/staff/api';
import { errorMessage } from '../../../lib/api/errors';

const LEVEL_LABELS: Record<Level, string> = {
  none: 'No access',
  read: 'View',
  write: 'Edit',
  full: 'Full control',
};

const SCOPES: { scope: FeatureDef['scope']; title: string; description: string }[] = [
  {
    scope: 'platform',
    title: 'Platform',
    description: 'Applies to staff of the platform team: organisations, catalogue and accounts.',
  },
  {
    scope: 'organization',
    title: 'Organisation',
    description: "Applies to each organisation's own students: customer organisations, and the platform team for students who registered themselves.",
  },
  {
    scope: 'any',
    title: 'Every organisation',
    description: 'Applies to staff of any organisation, for their own students.',
  },
];

type Grants = Record<ManagementRole, Record<string, Level>>;

function toGrants(matrix: AccessMatrix): Grants {
  const grants = { admin: {}, manager: {}, trainer: {} } as Grants;
  for (const row of matrix.roles) grants[row.role] = { ...row.grants };
  return grants;
}

/**
 * What admins, managers and trainers may do, feature by feature. Every feature
 * declared on the server appears here automatically. Super admin only.
 */
export function PermissionsPanel() {
  const matrix = useAccessMatrix();
  if (matrix.isPending) return <LoadingBlock />;
  if (matrix.isError) {
    return <ErrorState message="We could not load the permissions." onRetry={() => void matrix.refetch()} />;
  }
  // Remount the editor whenever the server copy changes, so the draft starts fresh.
  return <MatrixEditor key={JSON.stringify(matrix.data.roles)} matrix={matrix.data} />;
}

function MatrixEditor({ matrix }: { matrix: AccessMatrix }) {
  const saved = toGrants(matrix);
  const [draft, setDraft] = useState<Grants>(saved);
  const save = useSaveRoleGrants();

  const changedRoles = MANAGEMENT_ROLES.filter((role) =>
    matrix.features.some((f) => draft[role][f.key] !== saved[role][f.key]),
  );

  const set = (role: ManagementRole, feature: string, level: Level) =>
    setDraft((current) => ({ ...current, [role]: { ...current[role], [feature]: level } }));

  const saveAll = async () => {
    try {
      for (const role of changedRoles) await save.mutateAsync({ role, grants: draft[role] });
      toast.success("Permissions saved. They apply on each user's next request.");
    } catch (error) {
      toast.error(errorMessage(error));
    }
  };

  return (
    <div className="space-y-4">
      <p className="max-w-3xl text-sm text-fg-muted">
        The super admin always has full access and learners have none. Staff can only give a role
        the access they already hold themselves.
      </p>

      {SCOPES.map(({ scope, title, description }) => {
        const features = matrix.features.filter((f) => f.scope === scope);
        if (features.length === 0) return null;
        return (
          <Card key={scope} padded={false}>
            <div className="p-4 sm:p-5">
              <CardHeader title={title} description={description} />
            </div>
            <div
              aria-hidden
              className="hidden border-y border-border bg-surface-2 px-5 py-2 text-xs font-medium text-fg-subtle uppercase md:grid md:grid-cols-[minmax(0,1fr)_repeat(3,9.5rem)] md:gap-3"
            >
              <span>Feature</span>
              {MANAGEMENT_ROLES.map((role) => (
                <span key={role}>{ROLE_LABELS[role]}</span>
              ))}
            </div>
            <ul className="divide-y divide-border border-t border-border md:border-t-0">
              {features.map((feature) => (
                <li
                  key={feature.key}
                  className="grid grid-cols-1 gap-3 p-4 md:grid-cols-[minmax(0,1fr)_repeat(3,9.5rem)] md:items-center md:px-5"
                >
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-fg">{feature.label}</p>
                    <p className="text-xs text-fg-subtle">{feature.description}</p>
                  </div>
                  <div className="grid grid-cols-1 gap-3 min-[400px]:grid-cols-3 md:contents">
                    {MANAGEMENT_ROLES.map((role) => {
                      const id = `perm-${role}-${feature.key}`;
                      const changed = draft[role][feature.key] !== saved[role][feature.key];
                      return (
                        <div key={role}>
                          <Select
                            id={id}
                            label={ROLE_LABELS[role]}
                            labelClassName="md:sr-only"
                            size="sm"
                            value={draft[role][feature.key] ?? 'none'}
                            onChange={(value) => set(role, feature.key, value as Level)}
                            options={feature.levels.map((level) => ({ value: level, label: LEVEL_LABELS[level] }))}
                            className={changed ? 'border-primary' : undefined}
                          />
                        </div>
                      );
                    })}
                  </div>
                </li>
              ))}
            </ul>
          </Card>
        );
      })}

      {changedRoles.length > 0 && (
        <div
          role="status"
          className="glass-strong sticky bottom-3 z-10 flex flex-wrap items-center justify-between gap-2 rounded-2xl p-3"
        >
          <p className="text-sm text-fg-muted">
            Unsaved: {changedRoles.map((r) => ROLE_LABELS[r]).join(', ')}
          </p>
          <div className="flex gap-2">
            <Button variant="secondary" disabled={save.isPending} onClick={() => setDraft(saved)}>
              Discard
            </Button>
            <Button loading={save.isPending} onClick={() => void saveAll()}>
              Save changes
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
