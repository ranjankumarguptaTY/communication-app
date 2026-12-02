import { useMemo, useState } from 'react';

import { ErrorState, LoadingBlock } from '../../components/ui/States';
import { useModules } from '../../features/catalog/api';
import { useProgress } from '../../features/practice/api';
import { ModuleCard } from '../../features/practice/components/ModuleCard';
import { cn } from '../../lib/cn';
import { PageHeader } from './components/PageHeader';

const FILTERS = [
  { key: 'all', label: 'All' },
  { key: 'learning', label: 'In progress' },
  { key: 'assessment_unlocked', label: 'Assessment ready' },
  { key: 'completed', label: 'Completed' },
] as const;

export default function PracticeHubPage() {
  const modulesQuery = useModules();
  const progressQuery = useProgress();
  const [filter, setFilter] = useState<string>('all');

  const progressByKey = useMemo(
    () => new Map((progressQuery.data ?? []).map((item) => [item.module, item])),
    [progressQuery.data],
  );

  const modules = useMemo(() => {
    const all = modulesQuery.data ?? [];
    if (filter === 'all') return all;
    return all.filter((module) => (progressByKey.get(module.key)?.status ?? 'learning') === filter);
  }, [modulesQuery.data, filter, progressByKey]);

  const completed = (progressQuery.data ?? []).filter((item) => item.status === 'completed').length;
  const total = modulesQuery.data?.length ?? 0;

  if (modulesQuery.isPending || progressQuery.isPending) return <LoadingBlock />;
  if (modulesQuery.isError) {
    return <ErrorState message="We could not load the modules." onRetry={() => void modulesQuery.refetch()} />;
  }

  return (
    <div>
      <PageHeader
        title="Practice"
        description={`${completed} of ${total} modules completed. Reach 80% accuracy in a module to unlock its assessment.`}
      />

      <div className="scroll-x -mx-4 mb-6 px-4 sm:mx-0 sm:px-0">
        <div role="tablist" aria-label="Filter modules" className="inline-flex gap-1.5">
          {FILTERS.map((item) => (
            <button
              key={item.key}
              type="button"
              role="tab"
              aria-selected={filter === item.key}
              onClick={() => setFilter(item.key)}
              className={cn(
                'rounded-full border px-4 py-2 text-sm font-medium whitespace-nowrap transition',
                filter === item.key
                  ? 'border-primary bg-primary text-fg-on-primary'
                  : 'border-border bg-surface text-fg-muted hover:text-fg',
              )}
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>

      {modules.length === 0 ? (
        <p className="rounded-2xl border border-dashed border-border px-6 py-12 text-center text-sm text-fg-muted">
          No modules in this state yet.
        </p>
      ) : (
        <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {modules.map((module) => (
            <li key={module.key}>
              <ModuleCard module={module} progress={progressByKey.get(module.key)} />
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
