import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { Badge } from '../../../components/ui/Badge';
import { Button } from '../../../components/ui/Button';
import { Select } from '../../../components/ui/Field';
import { Modal } from '../../../components/ui/Modal';
import { Pagination } from '../../../components/ui/Pagination';
import { EmptyState, ErrorState, LoadingBlock } from '../../../components/ui/States';
import { toast } from '../../../components/ui/Toast';
import { useBranchOptions } from '../../../features/branches/api';
import {
  addMembers,
  setGroupRule,
  useWaitingForBatch,
  type Group,
  type GroupRule,
  type WaitingStudent,
} from '../../../features/institution/api';
import { errorMessage } from '../../../lib/api/errors';

const THIS_YEAR = new Date().getFullYear();
const ANY = '';

/** "CSE, 2027" / "CSE, any year" / "Any branch, 2027". */
export function ruleLabel(rule: GroupRule | null): string | null {
  if (!rule || (rule.branch === null && rule.passout_year === null)) return null;
  return `${rule.branch ?? 'Any branch'}, ${rule.passout_year ?? 'any year'}`;
}

/** Branch and pass-out year pickers for a batch rule; both "Any" means no rule. */
export function RuleFields({ value, onChange }: { value: GroupRule; onChange: (rule: GroupRule) => void }) {
  const branches = useBranchOptions();
  const names = branches.data ?? [];
  // A rule may name a branch that was since hidden from the list: keep it choosable.
  const branchOptions = [
    { value: ANY, label: 'Any branch' },
    ...(value.branch && !names.includes(value.branch) ? [value.branch] : []).concat(names).map((n) => ({ value: n, label: n })),
  ];
  const years = Array.from({ length: 13 }, (_, i) => THIS_YEAR - 4 + i);
  if (value.passout_year !== null && !years.includes(value.passout_year)) years.unshift(value.passout_year);
  const yearOptions = [{ value: ANY, label: 'Any year' }, ...years.map((y) => ({ value: String(y), label: String(y) }))];

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-4 sm:grid-cols-2">
      <Select
        label="Branch"
        options={branchOptions}
        value={value.branch ?? ANY}
        disabled={branches.isPending}
        onChange={(branch) => onChange({ ...value, branch: branch || null })}
      />
      <Select
        label="Pass-out year"
        options={yearOptions}
        value={value.passout_year === null ? ANY : String(value.passout_year)}
        onChange={(year) => onChange({ ...value, passout_year: year ? Number(year) : null })}
      />
    </div>
  );
}

export const NO_RULE: GroupRule = { branch: null, passout_year: null };

export function ruleOrNull(rule: GroupRule): GroupRule | null {
  return rule.branch === null && rule.passout_year === null ? null : rule;
}

/** Set, change or remove the rule of one batch. */
export function RuleModal({ group, onClose }: { group: Group; onClose: () => void }) {
  const queryClient = useQueryClient();
  const [rule, setRule] = useState<GroupRule>(group.rule ?? NO_RULE);
  const save = useMutation({
    mutationFn: () => setGroupRule(group.id, ruleOrNull(rule)),
    onSuccess: async (saved) => {
      await queryClient.invalidateQueries({ queryKey: ['institution'] });
      toast.success(saved.rule ? 'Rule saved. New students who match join this batch.' : 'Rule removed.');
      onClose();
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  return (
    <Modal
      open
      onClose={onClose}
      size="sm"
      title={`Who joins ${group.name}`}
      description="New students whose branch and pass-out year match join this batch by themselves. Choose Any for both to switch it off."
    >
      <RuleFields value={rule} onChange={setRule} />
      <p className="mt-3 text-xs text-fg-subtle">
        If two batches have the same rule (Section A and B), new students wait for you to pick one.
      </p>
      <div className="mt-5 flex flex-col gap-2 sm:flex-row sm:justify-end">
        <Button variant="secondary" onClick={onClose}>
          Cancel
        </Button>
        <Button loading={save.isPending} onClick={() => save.mutate()}>
          Save rule
        </Button>
      </div>
    </Modal>
  );
}

function WaitingRow({ student }: { student: WaitingStudent }) {
  const queryClient = useQueryClient();
  const [choice, setChoice] = useState(student.choices[0]?.id ?? '');
  const place = useMutation({
    mutationFn: () => addMembers(choice, [student.id]),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['institution'] });
      toast.success(`${student.full_name} added to ${student.choices.find((c) => c.id === choice)?.name ?? 'the batch'}.`);
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  return (
    <li className="flex flex-col gap-3 py-3 sm:flex-row sm:items-end">
      <div className="min-w-0 flex-1">
        <p className="font-medium break-words text-fg">{student.full_name}</p>
        <p className="text-xs break-all text-fg-subtle">{student.email}</p>
        <div className="mt-1 flex flex-wrap gap-1.5">
          {student.branch && <Badge>{student.branch}</Badge>}
          {student.passout_year && <Badge>{student.passout_year}</Badge>}
        </div>
      </div>
      <div className="flex items-end gap-2 sm:w-72">
        <Select
          label={`Batch for ${student.full_name}`}
          hideLabel
          className="flex-1"
          options={student.choices.map((c) => ({ value: c.id, label: c.name }))}
          value={choice}
          onChange={setChoice}
        />
        <Button loading={place.isPending} disabled={!choice} onClick={() => place.mutate()}>
          Add
        </Button>
      </div>
    </li>
  );
}

/** New students who match more than one batch, each with the batches to pick from. */
export function WaitingModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [page, setPage] = useState(1);
  const waiting = useWaitingForBatch(page);

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Students waiting for a batch"
      description="Their branch and pass-out year match more than one batch. Pick one for each."
    >
      {waiting.isPending ? (
        <LoadingBlock />
      ) : waiting.isError ? (
        <ErrorState message="We could not load the waiting students." onRetry={() => void waiting.refetch()} />
      ) : waiting.data.items.length === 0 ? (
        <EmptyState title="Nobody is waiting" description="Every new student has a batch." />
      ) : (
        <>
          <ul className="divide-y divide-border">
            {waiting.data.items.map((student) => (
              <WaitingRow key={student.id} student={student} />
            ))}
          </ul>
          <Pagination data={waiting.data} onChange={setPage} noun="students" />
        </>
      )}
    </Modal>
  );
}
