import { useState } from 'react';
import { useNavigate } from 'react-router';

import { ROUTES } from '../../app/routes';
import { Badge } from '../../components/ui/Badge';
import { Button, ButtonLink } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ProgressBar } from '../../components/ui/ProgressBar';
import { EmptyState, ErrorState, LoadingBlock } from '../../components/ui/States';
import { TabbedPage } from '../../components/ui/Tabs';
import { toast } from '../../components/ui/Toast';
import { LEVEL_LABELS, usePracticeOverview, type ModuleProgress } from '../../features/practice/bankApi';
import { startModuleTest, useStartAttempt } from '../../features/tests/api';
import { errorMessage } from '../../lib/api/errors';
import { PageHeader } from './components/PageHeader';

const STATUS: Record<ModuleProgress['status'], { label: string; tone: 'neutral' | 'warning' | 'success' }> = {
  learning: { label: 'Practising', tone: 'neutral' },
  assessment_unlocked: { label: 'Module test ready', tone: 'warning' },
  completed: { label: 'Completed', tone: 'success' },
};

function ModuleTile({ module, threshold }: { module: ModuleProgress; threshold: number }) {
  const navigate = useNavigate();
  const start = useStartAttempt(startModuleTest);
  const status = STATUS[module.status];
  const empty = module.question_count === 0;
  return (
    <Card className="flex h-full flex-col gap-4">
      <div className="flex items-start justify-between gap-3">
        <h3 className="text-base font-semibold text-fg">{module.title}</h3>
        <Badge tone={status.tone}>{status.label}</Badge>
      </div>
      {module.description && <p className="-mt-2 text-sm text-fg-muted">{module.description}</p>}
      <ProgressBar
        value={module.accuracy}
        threshold={threshold}
        label="Accuracy (last 10)"
        valueLabel={`${module.accuracy.toFixed(0)}%`}
        tone={module.accuracy >= threshold ? 'success' : 'primary'}
      />
      <p className="text-xs text-fg-subtle">
        {module.attempts_count} answered
        {module.best_test_score != null ? ` | best module test ${module.best_test_score}%` : ''}
      </p>
      <div className="mt-auto flex flex-wrap gap-2">
        {empty ? (
          <p className="text-sm text-fg-muted">No questions yet.</p>
        ) : (
          <ButtonLink to={ROUTES.practiceModule(module.key)} size="sm" variant={module.status === 'learning' ? 'primary' : 'secondary'}>
              Practise
            </ButtonLink>
        )}
        {module.status !== 'learning' && !empty && (
          <Button
            size="sm"
            variant={module.status === 'assessment_unlocked' ? 'primary' : 'ghost'}
            loading={start.isPending}
            onClick={() =>
              start.mutate(module.key, {
                onSuccess: (attempt) => void navigate(ROUTES.attempt(attempt.id)),
                onError: (error) => toast.error(errorMessage(error)),
              })
            }
          >
            {module.status === 'completed' ? 'Retake module test' : 'Take module test'}
          </Button>
        )}
      </div>
    </Card>
  );
}

/** Communication practice: pick a skill, then a module. */
export default function PracticeHomePage() {
  const overview = usePracticeOverview();
  const [chosen, setChosen] = useState<string | null>(null);

  if (overview.isPending) return <LoadingBlock />;
  if (overview.isError) return <ErrorState message={errorMessage(overview.error)} onRetry={() => void overview.refetch()} />;

  const { components, unlock_threshold: threshold, level } = overview.data;
  const active = components.find((c) => c.key === chosen) ?? components[0];

  const header = (
    <PageHeader
      title="Modules"
      description={`One question at a time, scored with the reason. Reach ${threshold}% accuracy over your last 10 answers to unlock a module's test. Level group: ${LEVEL_LABELS[level]}.`}
    />
  );

  if (!active) {
    return (
      <div>
        {header}
        <EmptyState title="Nothing to practise yet" description="Your trainers have not published any practice yet." />
      </div>
    );
  }

  return (
    <TabbedPage
      label="Skills"
      tabs={components.map((c) => ({ key: c.key, label: c.title }))}
      value={active.key}
      onChange={setChosen}
      header={header}
    >
      {active.description && <p className="mb-4 max-w-2xl text-sm text-fg-muted">{active.description}</p>}
      <ul className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {active.modules.map((m) => (
          <li key={m.key}>
            <ModuleTile module={m} threshold={threshold} />
          </li>
        ))}
      </ul>
    </TabbedPage>
  );
}
