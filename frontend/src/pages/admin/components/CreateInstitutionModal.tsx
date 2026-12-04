import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';

import { Button } from '../../../components/ui/Button';
import { Input } from '../../../components/ui/Field';
import { Modal } from '../../../components/ui/Modal';
import { Alert } from '../../../components/ui/States';
import { toast } from '../../../components/ui/Toast';
import { createInstitution, type CreatedInstitution } from '../../../features/admin/api';
import { errorMessage } from '../../../lib/api/errors';

export function CreateInstitutionModal({
  open,
  onClose,
  onCreated,
}: {
  open: boolean;
  onClose: () => void;
  onCreated: () => void;
}) {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [adminName, setAdminName] = useState('');
  const [seats, setSeats] = useState(100);
  const [created, setCreated] = useState<CreatedInstitution | null>(null);

  const create = useMutation({
    mutationFn: () =>
      createInstitution({
        name: name.trim(),
        contact_email: email.trim().toLowerCase(),
        seats,
        admin_full_name: adminName.trim(),
      }),
    onSuccess: (data) => {
      setCreated(data);
      onCreated();
      toast.success('Institution created.');
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  const close = () => {
    setCreated(null);
    setName('');
    setEmail('');
    setAdminName('');
    setSeats(100);
    onClose();
  };

  const valid =
    name.trim().length >= 2 && adminName.trim().length >= 2 && /.+@.+\..+/.test(email) && seats >= 1;

  return (
    <Modal
      open={open}
      onClose={close}
      title="New institution"
      description="Creates the institution and its first administrator account."
      size="sm"
    >
      {created ? (
        <div className="space-y-4">
          <Alert tone="success">{created.institution.name} is ready.</Alert>
          <div className="rounded-xl border border-border p-4 text-sm">
            <p className="text-fg-muted">Administrator</p>
            <p className="font-medium text-fg">{created.admin_email}</p>
            <p className="mt-3 text-fg-muted">Temporary password</p>
            <p className="font-mono text-fg">{created.temporary_password}</p>
          </div>
          <p className="text-xs text-fg-subtle">
            Shown once. Send it over a private channel - the admin must change it at first sign-in.
          </p>
          <div className="flex justify-end">
            <Button onClick={close}>Done</Button>
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          <Input
            label="Institution name"
            value={name}
            maxLength={120}
            onChange={(event) => setName(event.target.value)}
          />
          <Input
            label="Administrator name"
            value={adminName}
            maxLength={80}
            onChange={(event) => setAdminName(event.target.value)}
          />
          <Input
            label="Administrator email"
            type="email"
            value={email}
            autoComplete="off"
            onChange={(event) => setEmail(event.target.value)}
          />
          <Input
            label="Seats"
            type="number"
            min={1}
            max={100000}
            value={seats}
            onChange={(event) => setSeats(Number(event.target.value))}
          />
          <div className="flex flex-col gap-2 sm:flex-row sm:justify-end">
            <Button variant="secondary" onClick={close}>
              Cancel
            </Button>
            <Button loading={create.isPending} disabled={!valid} onClick={() => create.mutate()}>
              Create institution
            </Button>
          </div>
        </div>
      )}
    </Modal>
  );
}
