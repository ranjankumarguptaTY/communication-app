import { Plus } from 'lucide-react';
import { useState } from 'react';

import { Badge } from '../../../components/ui/Badge';
import { Button } from '../../../components/ui/Button';
import { Card } from '../../../components/ui/Card';
import { Modal } from '../../../components/ui/Modal';
import { Alert, EmptyState, ErrorState, LoadingBlock } from '../../../components/ui/States';
import { toast } from '../../../components/ui/Toast';
import {
  deleteModule,
  deleteSkill,
  updateSkill,
  useAdminCatalog,
  useCatalogMutation,
  type AdminCatalog,
  type AdminModule,
  type AdminSkill,
} from '../../../features/admin/catalogApi';
import { usePermission } from '../../../features/auth/permissions';
import { DIMENSION_LABELS } from '../../../features/catalog/dimensions';
import { errorMessage } from '../../../lib/api/errors';
import { ModuleRow } from './CatalogModuleRow';
import { ModuleFormModal } from './ModuleFormModal';
import { SkillFormModal } from './SkillFormModal';

type Dialog =
  | { type: 'skill'; skill?: AdminSkill }
  | { type: 'module'; skillKey: string; module?: AdminModule }
  | { type: 'delete-skill'; skill: AdminSkill }
  | { type: 'delete-module'; module: AdminModule };

function SkillCard({
  skill,
  catalog,
  onDialog,
}: {
  skill: AdminSkill;
  catalog: AdminCatalog;
  onDialog: (dialog: Dialog) => void;
}) {
  const toggle = useCatalogMutation(() => updateSkill(skill.key, { active: !skill.active }), {
    onSuccess: () => toast.success(skill.active ? `${skill.title} hidden.` : `${skill.title} shown.`),
    onError: (error) => toast.error(errorMessage(error)),
  });
  const live = skill.modules.filter((m) => m.active).length;
  const canWrite = usePermission('catalog', 'write');
  const canDelete = usePermission('catalog', 'full');

  return (
    <Card padded={false}>
      <div className="flex flex-col gap-3 border-b border-border p-4 sm:flex-row sm:items-start sm:justify-between sm:p-5">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-base font-semibold text-fg">{skill.title}</h3>
            <code className="rounded bg-surface-2 px-1.5 py-0.5 text-xs text-fg-subtle">{skill.key}</code>
            <Badge tone={skill.active ? 'success' : 'neutral'}>{skill.active ? 'Visible' : 'Hidden'}</Badge>
          </div>
          {skill.description && <p className="mt-1 text-sm text-fg-muted">{skill.description}</p>}
          <p className="mt-1 text-xs text-fg-subtle">
            {skill.modules.length} module{skill.modules.length === 1 ? '' : 's'} | {live} published
          </p>
        </div>
        <div className="flex flex-wrap gap-2 sm:shrink-0 sm:justify-end">
          {canWrite && (
            <>
              <Button size="sm" variant="secondary" onClick={() => onDialog({ type: 'module', skillKey: skill.key })}>
                <Plus className="size-4" aria-hidden /> Module
              </Button>
              <Button size="sm" variant="ghost" onClick={() => onDialog({ type: 'skill', skill })}>
                Edit
              </Button>
              <Button size="sm" variant="ghost" loading={toggle.isPending} onClick={() => toggle.mutate(undefined)}>
                {skill.active ? 'Hide' : 'Show'}
              </Button>
            </>
          )}
          {canDelete && (
            <Button
              size="sm"
              variant="ghost"
              className="text-danger"
              disabled={skill.modules.length > 0}
              title={skill.modules.length > 0 ? 'Move or delete its modules first' : undefined}
              onClick={() => onDialog({ type: 'delete-skill', skill })}
            >
              Delete
            </Button>
          )}
        </div>
      </div>

      {skill.modules.length === 0 ? (
        <p className="p-5 text-sm text-fg-muted">No modules yet.</p>
      ) : (
        <ul className="divide-y divide-border">
          {skill.modules.map((module) => (
            <ModuleRow
              key={module.key}
              module={module}
              minQuestions={catalog.min_questions_to_publish}
              onEdit={() => onDialog({ type: 'module', skillKey: skill.key, module })}
              onDelete={() => onDialog({ type: 'delete-module', module })}
            />
          ))}
        </ul>
      )}
    </Card>
  );
}

function ConfirmDelete({
  title,
  body,
  run,
  onClose,
}: {
  title: string;
  body: string;
  run: () => Promise<AdminCatalog>;
  onClose: () => void;
}) {
  const remove = useCatalogMutation(run, {
    onSuccess: () => {
      toast.success('Deleted.');
      onClose();
    },
    onError: (error) => toast.error(errorMessage(error)),
  });
  return (
    <Modal
      open
      onClose={onClose}
      size="sm"
      title={title}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button variant="danger" loading={remove.isPending} onClick={() => remove.mutate(undefined)}>
            Delete
          </Button>
        </>
      }
    >
      <p className="text-sm text-fg-muted">{body}</p>
    </Modal>
  );
}

export function CatalogPanel() {
  const catalog = useAdminCatalog();
  const canWrite = usePermission('catalog', 'write');
  const [dialog, setDialog] = useState<Dialog | null>(null);
  const close = () => setDialog(null);

  if (catalog.isPending) return <LoadingBlock />;
  if (catalog.isError || !catalog.data) {
    return <ErrorState message="We could not load the catalogue." onRetry={() => void catalog.refetch()} />;
  }
  const data = catalog.data;
  const nextSkillOrder = Math.max(0, ...data.skills.map((s) => s.order)) + 10;

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <p className="max-w-2xl text-sm text-fg-muted">
          Skills group modules; learners see a module once it and its skill are both published. A module needs{' '}
          {data.min_questions_to_publish} approved bank questions before it can be published.
        </p>
        {canWrite && (
          <Button className="sm:shrink-0" onClick={() => setDialog({ type: 'skill' })}>
            <Plus className="size-4" aria-hidden /> New skill
          </Button>
        )}
      </div>

      {data.uncovered_dimensions.length > 0 && (
        <Alert tone="warning">
          No published module scores {data.uncovered_dimensions.map((d) => DIMENSION_LABELS[d] ?? d).join(', ')}. Those
          dimensions are left out of the RCI until a module scores them.
        </Alert>
      )}

      {data.skills.length === 0 ? (
        <EmptyState title="No skills yet" description="Create a skill, then add modules to it." />
      ) : (
        data.skills.map((skill) => <SkillCard key={skill.key} skill={skill} catalog={data} onDialog={setDialog} />)
      )}

      {dialog?.type === 'skill' && <SkillFormModal skill={dialog.skill} nextOrder={nextSkillOrder} onClose={close} />}
      {dialog?.type === 'module' && (
        <ModuleFormModal catalog={data} skillKey={dialog.skillKey} module={dialog.module} onClose={close} />
      )}
      {dialog?.type === 'delete-skill' && (
        <ConfirmDelete
          title={`Delete ${dialog.skill.title}?`}
          body="The skill is removed permanently. This cannot be undone."
          run={() => deleteSkill(dialog.skill.key)}
          onClose={close}
        />
      )}
      {dialog?.type === 'delete-module' && (
        <ConfirmDelete
          title={`Delete ${dialog.module.title}?`}
          body="The module is removed permanently. This cannot be undone."
          run={() => deleteModule(dialog.module.key)}
          onClose={close}
        />
      )}
    </div>
  );
}
