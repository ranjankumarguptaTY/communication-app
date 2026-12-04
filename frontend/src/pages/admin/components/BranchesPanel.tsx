import { Eye, EyeOff, Pencil, Plus, Trash2 } from 'lucide-react';
import { useState } from 'react';

import { Badge } from '../../../components/ui/Badge';
import { Button } from '../../../components/ui/Button';
import { Card } from '../../../components/ui/Card';
import { Input } from '../../../components/ui/Field';
import { IconButton } from '../../../components/ui/IconButton';
import { Modal } from '../../../components/ui/Modal';
import { Pagination } from '../../../components/ui/Pagination';
import { EmptyState, ErrorState, LoadingBlock } from '../../../components/ui/States';
import { toast } from '../../../components/ui/Toast';
import { SearchBox, Toolbar, ToolbarButton } from '../../../components/ui/Toolbar';
import { usePermission } from '../../../features/auth/permissions';
import {
  useBranches,
  useCreateBranch,
  useDeleteBranch,
  useUpdateBranch,
  type Branch,
} from '../../../features/branches/api';
import { errorMessage } from '../../../lib/api/errors';
import { useDebounced } from '../../../lib/useDebounced';

const PAGE_SIZE = 20;
const NAME_RULE = /^[A-Za-z0-9][A-Za-z0-9 &().,'/+-]*$/;

function nameError(name: string): string | null {
  const clean = name.trim().replace(/\s+/g, ' ');
  if (!clean) return 'Enter a branch name.';
  if (clean.length > 60) return 'Use at most 60 characters.';
  if (clean.toLowerCase() === 'other') return '"Other" is always offered on the form.';
  if (!NAME_RULE.test(clean)) return "Use letters, numbers, spaces and & ( ) . , ' / + - only.";
  return null;
}

/** Add a branch, or rename one (students in it follow the new name). */
function BranchFormModal({ branch, open, onClose }: { branch: Branch | null; open: boolean; onClose: () => void }) {
  const [name, setName] = useState(branch?.name ?? '');
  const [touched, setTouched] = useState(false);
  const create = useCreateBranch();
  const update = useUpdateBranch();
  const error = nameError(name);
  const saving = create.isPending || update.isPending;

  const save = () => {
    setTouched(true);
    if (error) return;
    const clean = name.trim().replace(/\s+/g, ' ');
    const done = {
      onSuccess: () => {
        toast.success(branch ? 'Branch renamed.' : 'Branch added.');
        onClose();
      },
      onError: (e: unknown) => toast.error(errorMessage(e)),
    };
    if (branch) update.mutate({ id: branch.id, name: clean }, done);
    else create.mutate(clean, done);
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      size="sm"
      title={branch ? 'Rename branch' : 'Add a branch'}
      description={
        branch
          ? 'Students already in this branch move to the new name.'
          : 'Students see it in the branch list when they register.'
      }
    >
      <form
        noValidate
        className="space-y-4"
        onSubmit={(event) => {
          event.preventDefault();
          save();
        }}
      >
        <Input
          label="Branch name"
          placeholder="e.g. Mechanical"
          value={name}
          maxLength={60}
          autoFocus
          autoComplete="off"
          error={touched ? (error ?? undefined) : undefined}
          onChange={(event) => setName(event.target.value)}
        />
        <div className="flex flex-col gap-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving}>
            {branch ? 'Save' : 'Add branch'}
          </Button>
        </div>
      </form>
    </Modal>
  );
}

/** Admin console: the branch list on the student registration form. */
export function BranchesPanel() {
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState<Branch | 'new' | null>(null);
  const branches = useBranches(useDebounced(search), page, PAGE_SIZE);
  const canWrite = usePermission('branches', 'write');
  const canDelete = usePermission('branches', 'full');
  const update = useUpdateBranch();
  const remove = useDeleteBranch();

  const toggle = (branch: Branch) =>
    update.mutate(
      { id: branch.id, active: !branch.active },
      {
        onSuccess: () => toast.success(branch.active ? 'Hidden from the registration form.' : 'Shown on the registration form.'),
        onError: (e) => toast.error(errorMessage(e)),
      },
    );

  const destroy = (branch: Branch) => {
    if (!window.confirm(`Delete "${branch.name}"? Students already in it keep it as their branch.`)) return;
    remove.mutate(branch.id, {
      onSuccess: () => toast.success('Branch deleted.'),
      onError: (e) => toast.error(errorMessage(e)),
    });
  };

  return (
    <div>
      <Toolbar
        actions={
          canWrite && <ToolbarButton icon={Plus} label="Add branch" onClick={() => setEditing('new')} />
        }
      >
        <SearchBox
          value={search}
          placeholder="Branch name"
          label="Search branches"
          onChange={(value) => {
            setSearch(value);
            setPage(1);
          }}
        />
      </Toolbar>

      <p className="mb-3 text-sm text-fg-muted">
        Students pick one of these when they register. &ldquo;Other&rdquo; is always offered last, and lets them type a branch that is not listed.
      </p>

      {branches.isPending ? (
        <LoadingBlock />
      ) : branches.isError ? (
        <ErrorState message="We could not load the branches." onRetry={() => void branches.refetch()} />
      ) : branches.data.items.length === 0 ? (
        <EmptyState
          title={search ? 'No branches match' : 'No branches yet'}
          description={search ? 'Try a different search.' : 'Add the branches students can choose from.'}
        />
      ) : (
        <Card padded={false} className="overflow-hidden">
          <ul className="divide-y divide-border">
            {branches.data.items.map((branch) => (
              <li key={branch.id} className="flex items-center gap-3 px-4 py-2.5">
                <span className="min-w-0 flex-1 break-words font-medium text-fg">{branch.name}</span>
                {!branch.active && <Badge tone="warning">Hidden</Badge>}
                {canWrite && (
                  <div className="flex shrink-0 items-center gap-1">
                    <IconButton icon={Pencil} label={`Rename ${branch.name}`} onClick={() => setEditing(branch)} />
                    <IconButton
                      icon={branch.active ? EyeOff : Eye}
                      label={branch.active ? `Hide ${branch.name} from registration` : `Show ${branch.name} on registration`}
                      onClick={() => toggle(branch)}
                    />
                    {canDelete && (
                      <IconButton icon={Trash2} tone="danger" label={`Delete ${branch.name}`} onClick={() => destroy(branch)} />
                    )}
                  </div>
                )}
              </li>
            ))}
          </ul>
        </Card>
      )}

      {branches.data && <Pagination pinned data={branches.data} onChange={setPage} noun="branches" />}

      {editing && (
        <BranchFormModal
          key={editing === 'new' ? 'new' : editing.id}
          open
          branch={editing === 'new' ? null : editing}
          onClose={() => setEditing(null)}
        />
      )}
    </div>
  );
}
