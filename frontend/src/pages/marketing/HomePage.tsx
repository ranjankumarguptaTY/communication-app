
import { ROUTES } from '../../app/routes';
import { ButtonLink } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { useCatalog } from '../../features/catalog/api';
import { BILLING_ENABLED, MAX_SCORE, SCORE_ABBR } from '../../lib/config';
import { Hero } from './sections/Hero';
import { InstitutionBand } from './sections/InstitutionBand';
import { ModuleGrid } from './sections/ModuleGrid';
import { ScorePath } from './sections/ScorePath';
import { SectionHeading } from './sections/SectionHeading';
import { TwinTracks } from './sections/TwinTracks';

export default function HomePage() {
  const catalog = useCatalog().data;
  const modules = catalog?.skills.flatMap((skill) => skill.modules) ?? [];
  const stats = [
    { value: catalog ? `${catalog.module_count}` : ' - ', label: 'Practice modules' },
    { value: '7', label: 'Questions per mock interview' },
    { value: '8', label: 'Scored dimensions' },
    { value: `${MAX_SCORE}`, label: `Maximum ${SCORE_ABBR}` },
  ];
  const skillNames = catalog?.skills.map((skill) => skill.title).join(', ');

  return (
    <>
      <Hero />

      <section className="border-b border-border bg-surface">
        <ul className="container-page grid grid-cols-2 sm:grid-cols-4">
          {stats.map((stat) => (
            <li key={stat.label} className="px-4 py-6 text-center sm:py-8">
              <p className="font-display text-2xl font-semibold text-fg sm:text-3xl">{stat.value}</p>
              <p className="mt-1 text-xs text-fg-muted">{stat.label}</p>
            </li>
          ))}
        </ul>
      </section>

      <section className="py-16 lg:py-24">
        <div className="container-page">
          <SectionHeading
            eyebrow="Two tracks, one score"
            title="Practise how you speak. Rehearse where it counts."
            description="Most tools stop at drills. Rhetora takes you from daily practice into an interview room, then hands you a result you can show someone."
          />
          <div className="mt-12">
            <TwinTracks />
          </div>
        </div>
      </section>

      <section className="border-y border-border bg-surface-2 py-16 lg:py-24">
        <div className="container-page">
          <SectionHeading
            eyebrow="The modules"
            title="Ways to get better"
            description={`${skillNames ? `${skillNames}. ` : ''}Every attempt is scored the moment you finish, with the reasoning behind the mark.`}
          />
          <div className="mt-12">
            <ModuleGrid modules={modules} />
          </div>
          <div className="mt-10 text-center">
            <ButtonLink to={ROUTES.modules} variant="secondary">Explore every module</ButtonLink>
          </div>
        </div>
      </section>

      <section className="py-16 lg:py-24">
        <div className="container-page">
          <SectionHeading
            eyebrow="How it works"
            title="A score you have to earn"
            description="Each stage opens only when the last one is genuinely done - which is exactly why the result means something."
          />
          <div className="mt-12">
            <ScorePath />
          </div>
        </div>
      </section>

      <section className="pb-16 lg:pb-24">
        <div className="container-page">
          <InstitutionBand />
        </div>
      </section>

      <section className="border-t border-border py-16 lg:py-24">
        <div className="container-page">
          <Card className="mx-auto max-w-3xl text-center sm:p-12">
            <h2 className="font-display text-[clamp(1.75rem,5vw,2.75rem)] leading-tight font-semibold text-fg">
              Find out how you actually come across
            </h2>
            <p className="mx-auto mt-3 max-w-xl text-base text-fg-muted">
              Take one module, sit one mock interview, and read your first scored report today.
            </p>
            <div className="mt-8 flex flex-col justify-center gap-3 sm:flex-row">
              <ButtonLink to={ROUTES.signUp} size="lg" block className="w-full sm:w-auto sm:w-auto">
                  Get started
                </ButtonLink>
              <ButtonLink
                to={BILLING_ENABLED ? ROUTES.pricing : ROUTES.modules} size="lg" variant="secondary" block className="w-full sm:w-auto sm:w-auto">
                  {BILLING_ENABLED ? 'See pricing' : 'Explore modules'}
                </ButtonLink>
            </div>
          </Card>
        </div>
      </section>
    </>
  );
}
