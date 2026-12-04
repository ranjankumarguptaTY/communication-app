import { useState } from 'react';

import { ROUTES } from '../../app/routes';
import { ButtonLink } from '../../components/ui/Button';
import { ErrorState, LoadingBlock } from '../../components/ui/States';
import { TabBar } from '../../components/ui/Tabs';
import { useCatalog } from '../../features/catalog/api';
import { ModuleGrid } from './sections/ModuleGrid';
import { SectionHeading } from './sections/SectionHeading';

const ALL = 'all';

export default function ModulesPage() {
  const catalog = useCatalog();
  const [filter, setFilter] = useState<string>(ALL);

  const skills = catalog.data?.skills ?? [];
  const filters = [{ key: ALL, label: 'All' }, ...skills.map((s) => ({ key: s.key, label: s.title }))];
  const modules =
    filter === ALL
      ? skills.flatMap((skill) => skill.modules)
      : (skills.find((skill) => skill.key === filter)?.modules ?? []);

  return (
    <div className="container-page py-14 lg:py-20">
      <SectionHeading
        eyebrow="The modules"
        title="Ways to get better"
        description="Every module is scored the moment you finish, with the reasoning behind the mark - so you always know what to fix next."
      />

      {catalog.isPending ? (
        <LoadingBlock />
      ) : catalog.isError ? (
        <div className="mt-10">
          <ErrorState message="We could not load the modules." onRetry={() => void catalog.refetch()} />
        </div>
      ) : (
        <>
          <div className="sticky top-[4.75rem] z-20 mt-10 flex justify-center sm:top-[5.25rem]">
            <TabBar label="Filter modules by skill" tabs={filters} value={filter} onChange={setFilter} className="max-w-full" />
          </div>

          <div className="mt-8">
            <ModuleGrid modules={modules} />
          </div>
        </>
      )}

      <div className="glass mt-14 rounded-3xl p-8 text-center sm:p-12">
        <h2 className="font-display text-2xl font-semibold text-fg">Try a module for yourself</h2>
        <p className="mx-auto mt-2 max-w-md text-sm text-fg-muted">
          Create an account and see your first scored result in a couple of minutes.
        </p>
        <ButtonLink to={ROUTES.signUp} size="lg" className="mt-6">Get started</ButtonLink>
      </div>
    </div>
  );
}
