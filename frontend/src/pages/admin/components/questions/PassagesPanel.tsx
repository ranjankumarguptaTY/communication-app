import { BookText, Pencil, Plus, Trash2 } from 'lucide-react';
import { useState } from 'react';

import { Button } from '../../../../components/ui/Button';
import { Card } from '../../../../components/ui/Card';
import { Input, Textarea } from '../../../../components/ui/Field';
import { Modal } from '../../../../components/ui/Modal';
import { Pagination } from '../../../../components/ui/Pagination';
import { Alert, EmptyState, ErrorState, LoadingBlock } from '../../../../components/ui/States';
import { toast } from '../../../../components/ui/Toast';
import { SearchBox, Toolbar, ToolbarButton } from '../../../../components/ui/Toolbar';
import { usePermission } from '../../../../features/auth/permissions';
import {
  deletePassage,
  savePassage,
  useBankMutation,
  usePassages,
  type PassageInput,
} from '../../../../features/questions/api';
import type { Passage } from '../../../../features/questions/types';
import { errorMessage } from '../../../../lib/api/errors';
import { useDebounced } from '../../../../lib/useDebounced';
import { MediaField } from './MediaField';

function PassageModal({ passage, onClose }: { passage: Passage | null; onClose: () => void }) {
  const [form, setForm] = useState<PassageInput>({
    title: passage?.title ?? '',
    text: passage?.text ?? '',
    image_ids: passage?.image_ids ?? [],
  });
  const [error, setError] = useState<string | null>(null);
  const save = useBankMutation((input: PassageInput) => savePassage(input, passage?.id), {
    onSuccess: () => {
      toast.success(passage ? 'Passage updated.' : 'Passage saved.');
      onClose();
    },
    onError: (e) => setError(errorMessage(e)),
  });

  return (
    <Modal
      open
      onClose={onClose}
      size="lg"
      title={passage ? 'Edit passage' : 'New passage'}
      description="A reading text that several questions can share."
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button loading={save.isPending} onClick={() => save.mutate(form)}>
            Save passage
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <Input
          label="Title"
          value={form.title}
          maxLength={200}
          hint="Unique. Bulk upload rows link to a passage by this title (paragraphTitle)."
          onChange={(e) => setForm({ ...form, title: e.target.value })}
        />
        <Textarea
          label="Text"
          rows={10}
          maxLength={20000}
          value={form.text}
          onChange={(e) => setForm({ ...form, text: e.target.value })}
        />
        <MediaField
          kind="image"
          label="Images (optional)"
          tokens={form.image_ids}
          max={5}
          onChange={(image_ids) => setForm({ ...form, image_ids })}
        />
        {error && <Alert tone="danger">{error}</Alert>}
      </div>
    </Modal>
  );
}

/** Saved reading passages (TF "paragraphs") that questions link to. */
export function PassagesPanel() {
  const canWrite = usePermission('questions', 'write');
  const canDelete = usePermission('questions', 'full');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState<Passage | null | undefined>(undefined);
  const debounced = useDebounced(search);
  const list = usePassages(debounced, page);
  const remove = useBankMutation((id: string) => deletePassage(id), {
    onSuccess: () => toast.success('Passage deleted.'),
    onError: (error) => toast.error(errorMessage(error)),
  });

  return (
    <div className="space-y-4">
      <Toolbar className="mb-0" actions={canWrite && <ToolbarButton icon={Plus} label="New passage" onClick={() => setEditing(null)} />}>
        <SearchBox
          value={search}
          placeholder="Title or text"
          label="Search passages"
          onChange={(value) => {
            setSearch(value);
            setPage(1);
          }}
        />
      </Toolbar>

      {list.isPending ? (
        <LoadingBlock />
      ) : list.isError ? (
        <ErrorState message={errorMessage(list.error)} onRetry={() => void list.refetch()} />
      ) : list.data.items.length === 0 ? (
        <EmptyState
          icon={<BookText className="size-8" aria-hidden />}
          title="No passages yet"
          description="Save a reading passage once and link several comprehension questions to it."
        />
      ) : (
        <ul className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {list.data.items.map((p) => (
            <li key={p.id}>
              <Card padded={false} className="flex h-full flex-col gap-3 p-4">
                <div className="min-w-0 flex-1">
                  <p className="font-medium break-words text-fg">{p.title}</p>
                  <p className="mt-1 line-clamp-3 text-sm text-fg-muted">{p.text}</p>
                  <p className="mt-2 text-xs text-fg-subtle">
                    Used by {p.question_count} question{p.question_count === 1 ? '' : 's'}
                  </p>
                </div>
                {canWrite && (
                  <div className="flex gap-2">
                    <Button size="sm" variant="secondary" onClick={() => setEditing(p)}>
                      <Pencil className="size-4" aria-hidden /> Edit
                    </Button>
                    {canDelete && (
                      <Button
                        size="sm"
                        variant="ghost"
                        aria-label={`Delete ${p.title}`}
                        disabled={p.question_count > 0}
                        title={p.question_count > 0 ? 'Used by questions' : undefined}
                        onClick={() => {
                          if (window.confirm(`Delete "${p.title}"?`)) remove.mutate(p.id);
                        }}
                      >
                        <Trash2 className="size-4" aria-hidden />
                      </Button>
                    )}
                  </div>
                )}
              </Card>
            </li>
          ))}
        </ul>
      )}
      <Pagination pinned data={list.data} onChange={setPage} noun="passages" />
      {editing !== undefined && <PassageModal passage={editing} onClose={() => setEditing(undefined)} />}
    </div>
  );
}
