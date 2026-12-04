import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';

import { Badge } from '../../../components/ui/Badge';
import { Button } from '../../../components/ui/Button';
import { MultiSelect, Select, Textarea } from '../../../components/ui/Field';
import { Modal } from '../../../components/ui/Modal';
import { Alert } from '../../../components/ui/States';
import { toast } from '../../../components/ui/Toast';
import {
  bulkOnboard,
  type BulkOnboardResult,
  type Group,
} from '../../../features/institution/api';
import { useCourseOptions } from '../../../features/courses/api';
import { errorMessage } from '../../../lib/api/errors';
import { BILLING_ENABLED } from '../../../lib/config';

const PLANS = [
  { value: 'm3', label: '3 months' },
  { value: 'm6', label: '6 months' },
  { value: 'm12', label: '12 months' },
];

interface ParsedLine {
  email: string;
  full_name: string;
  passout_year?: number;
  branch?: string;
}

/**
 * One student per line: `email, Full Name` in either order, optionally
 * followed by a pass-out year and a branch (`..., 2026, CSE`).
 */
export function parseRoster(raw: string): { learners: ParsedLine[]; invalid: string[] } {
  const learners: ParsedLine[] = [];
  const invalid: string[] = [];

  for (const line of raw.split(/\r?\n/)) {
    const trimmed = line.trim();
    if (!trimmed) continue;
    const parts = trimmed.split(/[,;\t]/).map((part) => part.trim()).filter(Boolean);
    const email = parts.find((part) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(part));
    const year = parts.find((part) => /^20\d{2}$/.test(part));
    const rest = parts.filter((part) => part !== email && part !== year);
    const name = rest[0];
    if (!email || !name || name.length < 2) {
      invalid.push(trimmed);
      continue;
    }
    learners.push({
      email: email.toLowerCase(),
      full_name: name.slice(0, 80),
      ...(year ? { passout_year: Number(year) } : {}),
      ...(rest[1] ? { branch: rest[1].slice(0, 60) } : {}),
    });
  }

  return { learners, invalid };
}

export function BulkOnboardModal({
  open,
  onClose,
  groups,
  onDone,
}: {
  open: boolean;
  onClose: () => void;
  groups: Group[];
  onDone: () => void;
}) {
  const [raw, setRaw] = useState('');
  const [groupId, setGroupId] = useState('');
  const [planId, setPlanId] = useState('m12');
  const [courses, setCourses] = useState<string[]>(['placement']);
  const courseOptions = useCourseOptions();
  const [result, setResult] = useState<BulkOnboardResult | null>(null);

  const { learners, invalid } = parseRoster(raw);

  const onboard = useMutation({
    mutationFn: () =>
      bulkOnboard({ learners, group_id: groupId || undefined, plan_id: planId, courses }),
    onSuccess: (data) => {
      setResult(data);
      onDone();
      toast.success(`${data.created} learner${data.created === 1 ? '' : 's'} onboarded.`);
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  const close = () => {
    setResult(null);
    setRaw('');
    onClose();
  };

  return (
    <Modal
      open={open}
      onClose={close}
      title="Onboard students"
      description="One student per line: email, full name, and optionally pass-out year and branch. Accounts get a temporary password."
    >
      {result ? (
        <div>
          <Alert tone="success">
            {result.created} created, {result.skipped} skipped | {result.seats_remaining} seats left.
          </Alert>
          <p className="mt-4 text-sm text-fg-muted">
            Share each temporary password with its learner over a private channel. They are shown once
            and must be changed at first sign-in.
          </p>
          <div className="scroll-x mt-3 rounded-xl border border-border">
            <table className="w-full min-w-[32rem] text-left text-sm">
              <thead className="bg-surface-2 text-xs text-fg-subtle uppercase">
                <tr>
                  <th scope="col" className="px-3 py-2 font-medium">Email</th>
                  <th scope="col" className="px-3 py-2 font-medium">Status</th>
                  <th scope="col" className="px-3 py-2 font-medium">Temporary password</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {result.learners.map((learner) => (
                  <tr key={learner.email}>
                    <td className="px-3 py-2 text-fg">{learner.email}</td>
                    <td className="px-3 py-2">
                      <Badge tone={learner.status === 'created' ? 'success' : 'warning'}>
                        {learner.status}
                      </Badge>
                    </td>
                    <td className="px-3 py-2 font-mono text-xs text-fg">
                      {learner.temporary_password ?? learner.message ?? ' - '}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="mt-5 flex justify-end">
            <Button onClick={close}>Done</Button>
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          <Textarea
            label="Roster"
            value={raw}
            maxLength={40_000}
            placeholder={'priya@college.edu, Priya Nair\nasha@college.edu, Asha Rao'}
            onChange={(event) => setRaw(event.target.value)}
            hint={`${learners.length} learner${learners.length === 1 ? '' : 's'} ready${
              invalid.length ? ` | ${invalid.length} line(s) could not be read` : ''
            }`}
          />
          <div className={BILLING_ENABLED ? 'grid gap-4 sm:grid-cols-3' : 'grid gap-4 sm:grid-cols-2'}>
            <MultiSelect
              label="Courses"
              values={courses}
              onChange={setCourses}
              options={(courseOptions.data ?? []).map((c) => ({ value: c.key, label: c.title }))}
              hint="Approved straight away."
            />
            <Select
              label="Add to batch"
              value={groupId}
              onChange={(value) => setGroupId(value)}
              options={[
                { value: '', label: 'No batch' },
                ...groups.map((group) => ({ value: group.id, label: group.name })),
              ]}
            />
            {BILLING_ENABLED && (
              <Select
                label="Licence length"
                value={planId}
                onChange={(value) => setPlanId(value)}
                options={PLANS}
              />
            )}
          </div>
          {invalid.length > 0 && (
            <Alert tone="warning">
              These lines were skipped: {invalid.slice(0, 3).join(' | ')}
              {invalid.length > 3 ? ` and ${invalid.length - 3} more` : ''}
            </Alert>
          )}
          <div className="flex flex-col gap-2 sm:flex-row sm:justify-end">
            <Button variant="secondary" onClick={close}>
              Cancel
            </Button>
            <Button
              loading={onboard.isPending}
              disabled={learners.length === 0 || learners.length > 500 || courses.length === 0}
              onClick={() => onboard.mutate()}
            >
              Onboard {learners.length || ''} learner{learners.length === 1 ? '' : 's'}
            </Button>
          </div>
        </div>
      )}
    </Modal>
  );
}
