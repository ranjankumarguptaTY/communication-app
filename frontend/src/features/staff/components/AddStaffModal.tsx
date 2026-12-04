import { useState } from 'react';

import { Button } from '../../../components/ui/Button';
import { Input, Select } from '../../../components/ui/Field';
import { Modal } from '../../../components/ui/Modal';
import { Alert } from '../../../components/ui/States';
import { toast } from '../../../components/ui/Toast';
import { errorMessage } from '../../../lib/api/errors';
import { useDebounced } from '../../../lib/useDebounced';
import { MANAGEMENT_ROLES, type ManagementRole } from '../../auth/types';
import { ROLE_LABELS, useCreateStaff, useStaffOrganizations, type StaffCreated } from '../api';

const ROLE_OPTIONS = MANAGEMENT_ROLES.map((role) => ({ value: role, label: ROLE_LABELS[role] }));

/**
 * Adds an admin, manager or trainer. Platform staff pick the organisation
 * (including the platform team); an organisation's own staff add to their own team.
 */
export function AddStaffModal({
  open,
  onClose,
  crossOrg,
  defaultOrganization = '',
}: {
  open: boolean;
  onClose: () => void;
  crossOrg: boolean;
  defaultOrganization?: string;
}) {
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [role, setRole] = useState<ManagementRole>('trainer');
  const [orgSearch, setOrgSearch] = useState('');
  const [organization, setOrganization] = useState(defaultOrganization);
  const [created, setCreated] = useState<StaffCreated | null>(null);

  const orgs = useStaffOrganizations(useDebounced(orgSearch), open && crossOrg);
  const create = useCreateStaff();

  const close = () => {
    setCreated(null);
    setFullName('');
    setEmail('');
    setRole('trainer');
    setOrgSearch('');
    setOrganization(defaultOrganization);
    onClose();
  };

  const orgOptions = orgs.data ?? [];
  const chosenOrg = organization || orgOptions[0]?.id || '';
  const valid =
    fullName.trim().length >= 2 && /.+@.+\..+/.test(email) && (!crossOrg || chosenOrg.length > 0);

  const submit = () =>
    create.mutate(
      {
        email: email.trim().toLowerCase(),
        full_name: fullName.trim(),
        role,
        organization_id: crossOrg ? chosenOrg : undefined,
      },
      {
        onSuccess: (data) => {
          setCreated(data);
          toast.success('Team member added.');
        },
        onError: (error) => toast.error(errorMessage(error)),
      },
    );

  return (
    <Modal
      open={open}
      onClose={close}
      title="Add a team member"
      description="What they can do comes from their role's permissions."
      size="sm"
    >
      {created ? (
        <div className="space-y-4">
          <Alert tone="success">
            {created.staff.full_name} joined {created.staff.organization_name} as{' '}
            {ROLE_LABELS[created.staff.role].toLowerCase()}.
          </Alert>
          <div className="rounded-xl border border-border p-4 text-sm">
            <p className="text-fg-muted">Email</p>
            <p className="font-medium break-all text-fg">{created.staff.email}</p>
            <p className="mt-3 text-fg-muted">Temporary password</p>
            <p className="font-mono break-all text-fg">{created.temporary_password}</p>
          </div>
          <p className="text-xs text-fg-subtle">
            Shown once. Share it privately; they must change it at first sign-in.
          </p>
          <div className="flex justify-end">
            <Button onClick={close}>Done</Button>
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          <Input
            label="Full name"
            value={fullName}
            maxLength={80}
            onChange={(event) => setFullName(event.target.value)}
          />
          <Input
            label="Email"
            type="email"
            value={email}
            maxLength={254}
            autoComplete="off"
            onChange={(event) => setEmail(event.target.value)}
          />
          <Select
            label="Role"
            value={role}
            options={ROLE_OPTIONS}
            onChange={(value) => setRole(value as ManagementRole)}
          />
          {crossOrg && (
            <>
              <Input
                label="Find an organisation"
                placeholder="Type to search"
                value={orgSearch}
                maxLength={80}
                autoComplete="off"
                onChange={(event) => {
                  setOrgSearch(event.target.value);
                  setOrganization('');
                }}
              />
              <Select
                label="Organisation"
                value={chosenOrg}
                disabled={orgOptions.length === 0}
                options={
                  orgOptions.length === 0
                    ? [{ value: '', label: 'No matching organisation' }]
                    : orgOptions.map((org) => ({ value: org.id, label: org.name }))
                }
                onChange={(value) => setOrganization(value)}
              />
            </>
          )}
          <div className="flex flex-col gap-2 sm:flex-row sm:justify-end">
            <Button variant="secondary" onClick={close}>
              Cancel
            </Button>
            <Button loading={create.isPending} disabled={!valid} onClick={submit}>
              Add member
            </Button>
          </div>
        </div>
      )}
    </Modal>
  );
}
