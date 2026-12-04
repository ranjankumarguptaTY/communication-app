import { FileUp, Library, Pencil, Plus, Trash2 } from 'lucide-react';
import { useState } from 'react';

import { Badge } from '../../../../components/ui/Badge';
import { Button } from '../../../../components/ui/Button';
import { Card } from '../../../../components/ui/Card';
import { IconButton } from '../../../../components/ui/IconButton';
import { Select } from '../../../../components/ui/Field';
import { Pagination } from '../../../../components/ui/Pagination';
import { EmptyState, ErrorState, LoadingBlock } from '../../../../components/ui/States';
import { toast } from '../../../../components/ui/Toast';
import { FilterMenu, SearchBox, Toolbar, ToolbarButton, countActive } from '../../../../components/ui/Toolbar';
import { usePermission } from '../../../../features/auth/permissions';
import { courseTitle, useCourseOptions } from '../../../../features/courses/api';
import {
  deleteQuestion,
  setQuestionStatus,
  useBankMutation,
  useQuestions,
  useQuestionTree,
  useQuestionTypes,
} from '../../../../features/questions/api';
import {
  DIFFICULTIES,
  STATUSES,
  type QuestionFilters,
  type QuestionRow,
  type QuestionStatus,
} from '../../../../features/questions/types';
import { errorMessage } from '../../../../lib/api/errors';
import { formatDate } from '../../../../lib/format';
import { useDebounced } from '../../../../lib/useDebounced';
import { BulkUploadModal } from './BulkUploadModal';
import { QuestionEditorModal } from './QuestionEditorModal';

const STATUS_TONE: Record<QuestionStatus, 'success' | 'neutral' | 'warning'> = {
  approved: 'success',
  draft: 'warning',
  archived: 'neutral',
};
const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

type Dialog = { kind: 'edit'; id: string | null } | { kind: 'bulk' } | null;

/** The question bank: filter, add, bulk upload, edit in place, approve, archive, delete. */
export function QuestionBankPanel() {
  const canWrite = usePermission('questions', 'write');
  const canDelete = usePermission('questions', 'full');
  const [search, setSearch] = useState('');
  const [filters, setFilters] = useState<Omit<QuestionFilters, 'search'>>({});
  const [page, setPage] = useState(1);
  const courseOptions = useCourseOptions();
  const [dialog, setDialog] = useState<Dialog>(null);
  const debounced = useDebounced(search);
  const list = useQuestions({ ...filters, search: debounced }, page);
  const types = useQuestionTypes();
  const tree = useQuestionTree();

  const setFilter = (changes: Partial<QuestionFilters>) => {
    setFilters((f) => ({ ...f, ...changes }));
    setPage(1);
  };

  const status = useBankMutation(({ id, to }: { id: string; to: QuestionStatus }) => setQuestionStatus(id, to), {
    onSuccess: (q) => toast.success(`Question ${q.status === 'approved' ? 'approved' : `moved to ${q.status}`}.`),
    onError: (error) => toast.error(errorMessage(error)),
  });
  const remove = useBankMutation((id: string) => deleteQuestion(id), {
    onSuccess: () => toast.success('Question deleted.'),
    onError: (error) => toast.error(errorMessage(error)),
  });

  const component = tree.data?.find((c) => c.key === filters.component);
  const moduleTitle = (row: QuestionRow) =>
    tree.data?.flatMap((c) => c.modules).find((m) => m.key === row.module)?.title ?? row.module;

  return (
    <div>
      <Toolbar
        actions={
          canWrite && (
            <>
              <ToolbarButton variant="secondary" icon={FileUp} label="Bulk upload" onClick={() => setDialog({ kind: 'bulk' })} />
              <ToolbarButton icon={Plus} label="New question" onClick={() => setDialog({ kind: 'edit', id: null })} />
            </>
          )
        }
      >
        <SearchBox
          value={search}
          placeholder="Title or keyword"
          label="Search questions"
          onChange={(value) => {
            setSearch(value);
            setPage(1);
          }}
        />
        <FilterMenu
          active={countActive(filters)}
          onClear={() => {
            setFilters({});
            setPage(1);
          }}
        >
          <Select
            label="Type"
            value={filters.type ?? ''}
            onChange={(value) => setFilter({ type: value as QuestionFilters['type'] })}
            options={[{ value: '', label: 'All types' }, ...(types.data ?? []).map((t) => ({ value: t.type, label: t.label }))]}
          />
          <Select
            label="Component"
            value={filters.component ?? ''}
            onChange={(value) => setFilter({ component: value, module: '' })}
            options={[{ value: '', label: 'All' }, ...(tree.data ?? []).map((c) => ({ value: c.key, label: c.title }))]}
          />
          <Select
            label="Module"
            value={filters.module ?? ''}
            disabled={!component}
            onChange={(value) => setFilter({ module: value })}
            options={[{ value: '', label: 'All' }, ...(component?.modules ?? []).map((m) => ({ value: m.key, label: m.title }))]}
          />
          <Select
            label="Difficulty"
            value={filters.difficulty ?? ''}
            onChange={(value) => setFilter({ difficulty: value as QuestionFilters['difficulty'] })}
            options={[{ value: '', label: 'All' }, ...DIFFICULTIES.map((d) => ({ value: d, label: capital(d) }))]}
          />
          <Select
            label="Status"
            value={filters.status ?? ''}
            onChange={(value) => setFilter({ status: value as QuestionFilters['status'] })}
            options={[{ value: '', label: 'All' }, ...STATUSES.map((s) => ({ value: s, label: capital(s) }))]}
          />
          <Select
            label="Course"
            value={filters.application ?? ''}
            onChange={(value) => setFilter({ application: value })}
            options={[{ value: '', label: 'All' }, ...(courseOptions.data ?? []).map((c) => ({ value: c.key, label: c.title }))]}
          />
        </FilterMenu>
      </Toolbar>

      {list.isPending ? (
        <LoadingBlock label="Loading questions..." />
      ) : list.isError ? (
        <ErrorState message={errorMessage(list.error)} onRetry={() => void list.refetch()} />
      ) : list.data.items.length === 0 ? (
        <EmptyState
          icon={<Library className="size-8" aria-hidden />}
          title={debounced || Object.values(filters).some(Boolean) ? 'No questions match' : 'The bank is empty'}
          description="Add questions one by one, or upload a sheet of them."
        />
      ) : (
        <ul className="space-y-2">
          {list.data.items.map((row) => (
            <li key={row.id}>
              <Card padded={false} className="flex flex-col gap-2 px-4 py-3 md:flex-row md:items-center">
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium break-words text-fg">{row.question_title}</p>
                  <div className="mt-1 flex flex-wrap items-center gap-1.5 text-xs text-fg-muted">
                    <Badge tone={STATUS_TONE[row.status]}>{capital(row.status)}</Badge>
                    <Badge tone="info">{row.type_label}</Badge>
                    <Badge>{capital(row.difficulty_level)}</Badge>
                    <span>{moduleTitle(row)}</span>
                    <span aria-hidden>|</span>
                    <span>{row.applications.map((a) => courseTitle(courseOptions.data, a)).join(', ')}</span>
                    <span aria-hidden>|</span>
                    <span>
                      {row.marks} mark{row.marks === 1 ? '' : 's'}
                    </span>
                    <span className="hidden sm:inline" aria-hidden>
                      |
                    </span>
                    <span className="hidden sm:inline">Updated {formatDate(row.updated_at)}</span>
                  </div>
                </div>
                {canWrite && (
                  <div className="flex flex-wrap gap-1.5 md:shrink-0">
                    {row.status !== 'approved' && (
                      <Button size="sm" variant="secondary" onClick={() => status.mutate({ id: row.id, to: 'approved' })}>
                        Approve
                      </Button>
                    )}
                    {row.status === 'approved' && (
                      <Button size="sm" variant="ghost" onClick={() => status.mutate({ id: row.id, to: 'archived' })}>
                        Archive
                      </Button>
                    )}
                    <Button size="sm" variant="secondary" aria-label={`Edit ${row.question_title}`} onClick={() => setDialog({ kind: 'edit', id: row.id })}>
                      <Pencil className="size-4" aria-hidden /> Edit
                    </Button>
                    {canDelete && (
                      <IconButton
                        icon={Trash2}
                        label={`Delete ${row.question_title}`}
                        tone="danger"
                        size="sm"
                        onClick={() => {
                          if (window.confirm(`Delete "${row.question_title}"? This cannot be undone.`)) remove.mutate(row.id);
                        }}
                      />
                    )}
                  </div>
                )}
              </Card>
            </li>
          ))}
        </ul>
      )}
      <Pagination pinned data={list.data} onChange={setPage} noun="questions" />

      {dialog?.kind === 'edit' && <QuestionEditorModal questionId={dialog.id} onClose={() => setDialog(null)} />}
      {dialog?.kind === 'bulk' && <BulkUploadModal onClose={() => setDialog(null)} />}
    </div>
  );
}
