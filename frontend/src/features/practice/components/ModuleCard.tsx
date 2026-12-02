import { CheckCircle2, ChevronRight, Lock, Unlock } from 'lucide-react';
import { Link } from 'react-router';

import { ROUTES } from '../../../app/routes';
import { Badge } from '../../../components/ui/Badge';
import { Card } from '../../../components/ui/Card';
import { ProgressBar } from '../../../components/ui/ProgressBar';
import type { Module } from '../../catalog/api';
import type { ModuleProgress } from '../types';

const STATUS = {
  learning: { tone: 'neutral', label: 'In progress', Icon: Lock },
  assessment_unlocked: { tone: 'warning', label: 'Assessment ready', Icon: Unlock },
  completed: { tone: 'success', label: 'Completed', Icon: CheckCircle2 },
} as const;

export function ModuleCard({ module, progress }: { module: Module; progress?: ModuleProgress }) {
  const status = STATUS[progress?.status ?? 'learning'];
  const accuracy = progress?.accuracy ?? 0;
  const threshold = progress?.unlock_threshold ?? 80;

  return (
    <Card interactive className="flex h-full flex-col">
      <div className="flex items-start justify-between gap-3">
        <h3 className="text-base font-semibold text-fg">{module.title}</h3>
        <Badge tone={status.tone}>
          <status.Icon className="size-3.5" aria-hidden />
          {status.label}
        </Badge>
      </div>

      <p className="mt-2 flex-1 text-sm text-fg-muted">{module.description}</p>

      <div className="mt-5">
        <ProgressBar
          label="Accuracy"
          value={accuracy}
          valueLabel={`${accuracy.toFixed(0)}%`}
          threshold={threshold}
          tone={progress?.status === 'completed' ? 'success' : accuracy >= threshold ? 'accent' : 'primary'}
        />
        <p className="mt-2 text-xs text-fg-subtle">
          {progress?.status === 'completed'
            ? `Passed with ${progress.best_assessment_score ?? 0}%`
            : `${progress?.attempts_count ?? 0} attempt${progress?.attempts_count === 1 ? '' : 's'} · ${threshold}% unlocks the assessment`}
        </p>
      </div>

      <Link
        to={ROUTES.practiceModule(module.key)}
        className="mt-5 inline-flex items-center gap-1 text-sm font-medium text-primary hover:underline"
      >
        {progress?.status === 'completed' ? 'Practise again' : 'Start practising'}
        <ChevronRight className="size-4" aria-hidden />
      </Link>
    </Card>
  );
}
