
import { ROUTES } from '../../../app/routes';
import { ButtonLink } from '../../../components/ui/Button';
import { Card } from '../../../components/ui/Card';
import { BILLING_ENABLED } from '../../../lib/config';

const FEATURES: [string, string][] = [
  ['Bulk onboarding', 'Paste a roster and issue licences to a whole batch in one go.'],
  ['Groups and cohorts', 'Organise learners by batch, branch or department.'],
  ['Custom mock papers', 'Build a timed paper from any combination of modules.'],
  ['Cohort analytics', 'Track accuracy and completion, and export to XLSX any time.'],
];

export function InstitutionBand() {
  return (
    <Card padded={false}>
      <div className="grid grid-cols-1 items-center gap-8 p-6 sm:p-9 lg:grid-cols-[minmax(0,1fr)_1.1fr] lg:gap-12">
        <div>
          <p className="text-[0.6875rem] font-semibold tracking-[0.14em] text-primary uppercase">
            For colleges and employers
          </p>
          <h2 className="mt-3 font-display text-[clamp(1.6rem,4vw,2.25rem)] leading-tight font-semibold text-fg">
            Run communication training across a whole batch
          </h2>
          <p className="mt-3 text-sm text-fg-muted sm:text-base">
            Onboard a cohort in minutes, set your own mock papers, and watch readiness climb
            group by group - from one dashboard.
          </p>
          {BILLING_ENABLED && (
            <ButtonLink to={ROUTES.pricing} className="mt-7">View plans</ButtonLink>
          )}
        </div>

        <ul className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {FEATURES.map(([title, body]) => (
            <li key={title} className="rounded-xl border border-border bg-surface-2 p-4">
              <h3 className="text-sm font-semibold text-fg">{title}</h3>
              <p className="mt-1.5 text-sm text-fg-muted">{body}</p>
            </li>
          ))}
        </ul>
      </div>
    </Card>
  );
}
