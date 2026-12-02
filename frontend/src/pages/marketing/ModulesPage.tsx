import { ArrowRight } from 'lucide-react';
import { useMemo, useState } from 'react';
import { Link } from 'react-router';

import { ROUTES } from '../../app/routes';
import { Button } from '../../components/ui/Button';
import { PUBLIC_MODULES } from '../../features/catalog/staticModules';
import { cn } from '../../lib/cn';
import { ModuleGrid } from './sections/ModuleGrid';
import { SectionHeading } from './sections/SectionHeading';

const FILTERS = [
  { key: 'all', label: 'All' },
  { key: 'speaking', label: 'Speaking' },
  { key: 'writing', label: 'Writing' },
  { key: 'reading', label: 'Reading' },
  { key: 'grammar', label: 'Grammar' },
  { key: 'listening', label: 'Listening' },
] as const;

export default function ModulesPage() {
  const [filter, setFilter] = useState<string>('all');
  const modules = useMemo(
    () => (filter === 'all' ? PUBLIC_MODULES : PUBLIC_MODULES.filter((m) => m.skill === filter)),
    [filter],
  );

  return (
    <div className="container-page py-14 lg:py-20">
      <SectionHeading
        eyebrow="The modules"
        title="Eleven ways to get better"
        description="Every module is scored by AI the moment you finish, with the reasoning behind the mark — so you always know what to fix next."
      />

      <div className="scroll-x mt-10 -mx-4 px-4 sm:mx-0 sm:px-0">
        <div
          role="tablist"
          aria-label="Filter modules by skill"
          className="inline-flex min-w-full gap-1.5 sm:min-w-0 sm:justify-center"
        >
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

      <div className="mt-8">
        <ModuleGrid modules={modules} />
      </div>

      <div className="mt-14 rounded-3xl border border-border bg-surface p-8 text-center sm:p-12">
        <h2 className="font-display text-2xl font-semibold text-fg">Try a module for yourself</h2>
        <p className="mx-auto mt-2 max-w-md text-sm text-fg-muted">
          Create an account and see your first AI-scored result in a couple of minutes.
        </p>
        <Link to={ROUTES.signUp} className="mt-6 inline-block">
          <Button size="lg">
            Get started <ArrowRight className="size-4" aria-hidden />
          </Button>
        </Link>
      </div>
    </div>
  );
}
