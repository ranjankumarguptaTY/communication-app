import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Plus, Trash2, UserPlus, Wand2 } from 'lucide-react';
import { useState, type FormEvent } from 'react';

import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { Input } from '../../components/ui/Field';
import { Modal } from '../../components/ui/Modal';
import { Pagination } from '../../components/ui/Pagination';
import { Alert, EmptyState, ErrorState, LoadingBlock } from '../../components/ui/States';
import { toast } from '../../components/ui/Toast';
import { usePermission } from '../../features/auth/permissions';
import {
  applyGroupRule,
  createGroup,
  deleteGroup,
  useGroups,
  useWaitingForBatch,
  type Group,
  type GroupRule,
} from '../../features/institution/api';
import { errorMessage } from '../../lib/api/errors';
import { formatDate } from '../../lib/format';
import { useDebounced } from '../../lib/useDebounced';
import { SearchBox, Toolbar, ToolbarButton } from '../../components/ui/Toolbar';
import { FixedPage } from '../../components/ui/PageFrame';
import { PageHeader } from '../app/components/PageHeader';
import { NO_RULE, RuleFields, RuleModal, WaitingModal, ruleLabel, ruleOrNull } from './components/BatchRuleParts';

export default function GroupsPage() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const groups = useGroups({ search: useDebounced(search), page });
  const canWrite = usePermission('groups', 'write');
  const canDelete = usePermission('groups', 'full');
  const [creating, setCreating] = useState(false);
  const [name, setName] = useState('');
  const [pendingDelete, setPendingDelete] = useState<Group | null>(null);
  const [rule, setRule] = useState<GroupRule>(NO_RULE);
  const [editingRule, setEditingRule] = useState<Group | null>(null);
  const [showWaiting, setShowWaiting] = useState(false);
  const waiting = useWaitingForBatch(1);

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ['institution'] });

  const create = useMutation({
    mutationFn: createGroup,
    onSuccess: async () => {
      await invalidate();
      setCreating(false);
      setName('');
      setRule(NO_RULE);
      toast.success('Batch created.');
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  const remove = useMutation({
    mutationFn: deleteGroup,
    onSuccess: async () => {
      await invalidate();
      setPendingDelete(null);
      toast.success('Batch deleted. Its students keep their accounts.');
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  const apply = useMutation({
    mutationFn: applyGroupRule,
    onSuccess: async (added) => {
      await invalidate();
      toast.success(added ? `${added} student${added === 1 ? '' : 's'} added.` : 'No students without a batch match this rule.');
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const trimmed = name.trim();
    if (trimmed.length < 2) return;
    create.mutate({ name: trimmed, rule: ruleOrNull(rule) });
  };
  const waitingCount = waiting.data?.total ?? 0;

  if (groups.isPending) return <LoadingBlock />;
  if (groups.isError) {
    return <ErrorState message="We could not load your batches." onRetry={() => void groups.refetch()} />;
  }

  const items = groups.data.items;
  const filtered = search.trim().length > 0;

  return (
    <FixedPage
      header={
        <PageHeader
          title="Batches"
          description="Batches, classes or sections. Give a batch a branch and pass-out year and new students join it by themselves."
        />
      }
    >

      <Toolbar actions={canWrite && <ToolbarButton icon={Plus} label="New batch" onClick={() => setCreating(true)} />}>
        <SearchBox
          value={search}
          placeholder="Batch name"
          label="Search batches"
          onChange={(value) => {
            setSearch(value);
            setPage(1);
          }}
        />
      </Toolbar>

      {waitingCount > 0 && (
        <div className="mb-4">
          <Alert tone="warning">
            <span className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
              <span>
                {waitingCount === 1 ? '1 new student matches' : `${waitingCount} new students match`} more than one batch. Pick one for {waitingCount === 1 ? 'them' : 'each'}.
              </span>
              <Button size="sm" variant="secondary" onClick={() => setShowWaiting(true)}>
                Choose batches
              </Button>
            </span>
          </Alert>
        </div>
      )}

      {items.length === 0 ? (
        <EmptyState
          title={filtered ? 'No batches match' : 'No batches yet'}
          description={
            filtered ? 'Try a different name.' : 'Create a batch to organise your students.'
          }
          action={
            canWrite && !filtered ? (
              <Button className="mt-2" onClick={() => setCreating(true)}>
                Create the first group
              </Button>
            ) : undefined
          }
        />
      ) : (
        <ul className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {items.map((group) => (
            <li key={group.id}>
              <Card className="flex h-full flex-col">
                <div className="flex items-start justify-between gap-3">
                  <h2 className="min-w-0 truncate text-base font-semibold text-fg">{group.name}</h2>
                  <Badge tone="primary">{group.member_count} learners</Badge>
                </div>
                <p className="mt-2 text-sm text-fg-muted">
                  {ruleLabel(group.rule) ? (
                    <>New students join if: <span className="font-medium text-fg">{ruleLabel(group.rule)}</span></>
                  ) : (
                    'Students are added by hand.'
                  )}
                </p>
                <p className="mt-1 flex-1 text-xs text-fg-subtle">Created {formatDate(group.created_at)}</p>
                {(canWrite || canDelete) && (
                  <div className="mt-4 flex flex-wrap gap-2">
                    {canWrite && (
                      <Button variant="secondary" size="sm" onClick={() => setEditingRule(group)}>
                        <Wand2 className="size-4" aria-hidden /> {group.rule ? 'Edit rule' : 'Add rule'}
                      </Button>
                    )}
                    {canWrite && group.rule && (
                      <Button
                        variant="ghost"
                        size="sm"
                        loading={apply.isPending && apply.variables === group.id}
                        title="Adds students who are in no batch and match the rule"
                        onClick={() => apply.mutate(group.id)}
                      >
                        <UserPlus className="size-4" aria-hidden /> Add matching students
                      </Button>
                    )}
                    {canDelete && (
                      <Button variant="ghost" size="sm" className="text-danger" onClick={() => setPendingDelete(group)}>
                        <Trash2 className="size-4" aria-hidden /> Delete
                      </Button>
                    )}
                  </div>
                )}
              </Card>
            </li>
          ))}
        </ul>
      )}
      <Pagination pinned data={groups.data} onChange={setPage} noun="batches" />

      <Modal
        open={creating}
        onClose={() => setCreating(false)}
        title="New batch"
        description="Give the batch a name your team will recognise."
        size="sm"
      >
        <form id="create-group" onSubmit={submit}>
          <Input
            label="Batch name"
            value={name}
            maxLength={80}
            autoFocus
            placeholder="e.g. BTech CSE 2027 - Section A"
            onChange={(event) => setName(event.target.value)}
          />
          <fieldset className="mt-4">
            <legend className="text-sm font-medium text-fg">New students join by themselves if</legend>
            <p className="mb-3 text-xs text-fg-subtle">Optional. Leave both on Any to add students by hand.</p>
            <RuleFields value={rule} onChange={setRule} />
          </fieldset>
          <div className="mt-5 flex flex-col gap-2 sm:flex-row sm:justify-end">
            <Button type="button" variant="secondary" onClick={() => setCreating(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={create.isPending} disabled={name.trim().length < 2}>
              Create group
            </Button>
          </div>
        </form>
      </Modal>

      {editingRule && <RuleModal key={editingRule.id} group={editingRule} onClose={() => setEditingRule(null)} />}
      <WaitingModal open={showWaiting} onClose={() => setShowWaiting(false)} />

      <Modal
        open={pendingDelete !== null}
        onClose={() => setPendingDelete(null)}
        title={`Delete ${pendingDelete?.name ?? 'batch'}?`}
        description="The batch is removed and unassigned from any tests. Student accounts and their results are untouched."
        size="sm"
      >
        <div className="flex flex-col gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" onClick={() => setPendingDelete(null)}>
            Keep it
          </Button>
          <Button
            variant="danger"
            loading={remove.isPending}
            onClick={() => pendingDelete && remove.mutate(pendingDelete.id)}
          >
            Delete group
          </Button>
        </div>
      </Modal>
    </FixedPage>
  );
}
