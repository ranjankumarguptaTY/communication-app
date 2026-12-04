import { PlayCircle } from 'lucide-react';
import { useNavigate } from 'react-router';

import { ROUTES } from '../../../app/routes';
import { Button } from '../../../components/ui/Button';
import { toast } from '../../../components/ui/Toast';
import { errorMessage } from '../../../lib/api/errors';
import { useCourse } from '../../enrollments/activeCourse';
import { startSelfTest, useStartAttempt, type SelfTestInput } from '../../tests/api';
import { NONE_KEY, type TreeLevel, type TreeNode, type TreePath } from '../api';

/** What a new practice test covers when it is started from a row of the tree. */
export function scopeFor(level: TreeLevel, path: TreePath, node: TreeNode): Partial<SelfTestInput> | null {
  // "Not set" rows (answers with no tag at this level) have nothing to test on.
  if (node.key === NONE_KEY || path.module === NONE_KEY || path.area === NONE_KEY) return null;
  switch (level) {
    case 'component':
      return { components: [node.key], modules: [] };
    case 'module':
      return { components: [], modules: [node.key] };
    case 'area':
      return path.module ? { components: [], modules: [path.module], area: node.key } : null;
    case 'topic':
      return path.module && path.area ? { components: [], modules: [path.module], area: path.area, topic: node.key } : null;
    default:
      return null;
  }
}

/**
 * From a weak (or any) spot in the student's own analytics: start a new
 * practice test on just that component, module, area or topic.
 */
export function TakeTestButton({ scope, label }: { scope: Partial<SelfTestInput>; label: string }) {
  const navigate = useNavigate();
  const course = useCourse();
  const start = useStartAttempt(startSelfTest);
  if (!course.opens('tests')) return null;

  return (
    <Button
      size="sm"
      loading={start.isPending}
      aria-label={`Take a test on ${label}`}
      onClick={() =>
        start.mutate(
          { components: [], modules: [], difficulty: 'my_level', count: 10, duration_minutes: 20, ...scope },
          {
            onSuccess: (attempt) => void navigate(ROUTES.attempt(attempt.id)),
            onError: (e) => toast.error(errorMessage(e)),
          },
        )
      }
    >
      <PlayCircle className="size-4" aria-hidden /> Take a test
    </Button>
  );
}
