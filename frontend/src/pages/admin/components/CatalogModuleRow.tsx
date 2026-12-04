import { Badge } from '../../../components/ui/Badge';
import { Button } from '../../../components/ui/Button';
import { toast } from '../../../components/ui/Toast';
import {
  updateModule,
  useCatalogMutation,
  type AdminModule,
} from '../../../features/admin/catalogApi';
import { usePermission } from '../../../features/auth/permissions';
import { errorMessage } from '../../../lib/api/errors';

/** One module inside a skill card: status, question count and its actions. */
export function ModuleRow({
  module,
  minQuestions,
  onEdit,
  onDelete,
}: {
  module: AdminModule;
  minQuestions: number;
  onEdit: () => void;
  onDelete: () => void;
}) {
  const publish = useCatalogMutation(() => updateModule(module.key, { active: !module.active }), {
    onSuccess: () => toast.success(module.active ? `${module.title} unpublished.` : `${module.title} published.`),
    onError: (error) => toast.error(errorMessage(error)),
  });

  const canWrite = usePermission('catalog', 'write');
  const canDelete = usePermission('catalog', 'full');
  const tooFew = module.question_count < minQuestions;
  const deletable = module.question_count === 0 && !module.in_use;

  return (
    <li className="flex flex-col gap-3 p-4 sm:p-5 md:flex-row md:items-center md:justify-between">
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2">
          <p className="font-medium text-fg">{module.title}</p>
          <Badge tone={module.active ? 'success' : 'neutral'}>{module.active ? 'Published' : 'Draft'}</Badge>
        </div>
        <p className="mt-1 text-xs text-fg-subtle">
          <code>{module.key}</code> |{' '}
          <span className={tooFew ? 'text-warning' : undefined}>
            {module.question_count} approved question{module.question_count === 1 ? '' : 's'}
          </span>
        </p>
      </div>
      <div className="flex flex-wrap gap-2 md:shrink-0 md:justify-end">
        {canWrite && (
          <>
            <Button size="sm" variant="ghost" onClick={onEdit}>
              Edit
            </Button>
            <Button
              size="sm"
              variant={module.active ? 'ghost' : 'secondary'}
              loading={publish.isPending}
              disabled={!module.active && tooFew}
              title={!module.active && tooFew ? `Needs at least ${minQuestions} approved questions` : undefined}
              onClick={() => publish.mutate(undefined)}
            >
              {module.active ? 'Unpublish' : 'Publish'}
            </Button>
          </>
        )}
        {canDelete && (
          <Button
            size="sm"
            variant="ghost"
            className="text-danger"
            disabled={!deletable}
            title={deletable ? undefined : 'Has questions or learner history - unpublish it instead'}
            onClick={onDelete}
          >
            Delete
          </Button>
        )}
      </div>
    </li>
  );
}
