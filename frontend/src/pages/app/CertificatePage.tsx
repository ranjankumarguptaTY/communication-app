import { Award, Check, Copy, Lock } from 'lucide-react';

import { ROUTES } from '../../app/routes';
import { Badge } from '../../components/ui/Badge';
import { Button, ButtonLink } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorState, LoadingBlock } from '../../components/ui/States';
import { toast } from '../../components/ui/Toast';
import { useModuleTitles } from '../../features/catalog/api';
import { useEligibility, useIssueCertificate, type Certificate } from '../../features/certificate/api';
import { RciBreakdown } from '../../features/certificate/components/RciBreakdown';
import { errorMessage } from '../../lib/api/errors';
import { HALF_MAX, MAX_SCORE, SCORE_ABBR, SCORE_NAME } from '../../lib/config';
import { formatDate } from '../../lib/format';
import { cn } from '../../lib/cn';
import { PageHeader } from './components/PageHeader';

function Step({ done, children }: { done: boolean; children: React.ReactNode }) {
  return (
    <li className="flex items-start gap-2 text-sm">
      <span
        className={cn(
          'mt-0.5 grid size-5 shrink-0 place-items-center rounded-full',
          done ? 'bg-success text-fg-on-primary' : 'bg-surface-2 text-fg-subtle',
        )}
      >
        {done ? <Check className="size-3" aria-hidden /> : <Lock className="size-3" aria-hidden />}
      </span>
      <span className={done ? 'text-fg-muted' : 'text-fg'}>{children}</span>
    </li>
  );
}

function CertificateCard({ certificate }: { certificate: Certificate }) {
  const copyLink = async () => {
    const url = `${window.location.origin}${ROUTES.verify(certificate.verify_code)}`;
    try {
      await navigator.clipboard.writeText(url);
      toast.success('Verification link copied.');
    } catch {
      toast.error('Copying is blocked in this browser - select the link manually.');
    }
  };
  return (
    <Card>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <Badge tone="success">Certified</Badge>
          <h2 className="mt-2 font-display text-xl font-semibold text-fg">{certificate.full_name}</h2>
          <p className="mt-0.5 text-xs text-fg-muted">Issued {formatDate(certificate.issued_at)}</p>
        </div>
      </div>
      <div className="mt-5">
        <RciBreakdown
          score={certificate.rci_score}
          level={certificate.level}
          cefr={certificate.cefr}
          dimensions={certificate.dimensions}
          communication={certificate.communication_score}
          placement={certificate.placement_score}
        />
      </div>
      <div className="mt-5 flex flex-col gap-3 border-t border-border pt-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="min-w-0">
          <p className="text-xs text-fg-subtle">Verification code</p>
          <p className="font-mono text-sm font-medium text-fg">{certificate.verify_code}</p>
        </div>
        <Button variant="secondary" size="sm" onClick={() => void copyLink()}>
          <Copy className="size-4" aria-hidden /> Copy verification link
        </Button>
      </div>
    </Card>
  );
}

export default function CertificatePage() {
  const titleOf = useModuleTitles();
  const { data, isPending, isError, refetch } = useEligibility();
  const issue = useIssueCertificate();

  if (isPending) return <LoadingBlock />;
  if (isError || !data) return <ErrorState message="We could not load your progress." onRetry={() => void refetch()} />;

  const p = data.preview;
  const modulesDone = data.total_modules > 0 && data.remaining.length === 0;
  const placementDone = data.placement_done >= data.placement_needed;
  const sources = [
    p.interviews_percent !== null && `interview prep ${p.interviews_percent}%`,
    p.tests_percent !== null && `assigned tests ${p.tests_percent}%`,
  ].filter(Boolean);

  const getCertificate = () =>
    issue.mutate(undefined, {
      onSuccess: () => toast.success('Your certificate is ready.'),
      onError: (error) => toast.error(errorMessage(error)),
    });

  return (
    <div className="mx-auto max-w-4xl space-y-4">
      <PageHeader
        title={SCORE_NAME}
        description={`0 to ${MAX_SCORE}: half communication (your modules), half placement readiness (interviews, discussions, assigned tests).`}
      />

      <Card>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <h2 className="font-display text-lg font-semibold text-fg">Your {SCORE_ABBR} now</h2>
            <p className="mt-0.5 text-xs text-fg-muted">
              Updates as you practise. Placement uses your latest five of each:{' '}
              {sources.length ? sources.join(', ') : 'nothing yet'}.
            </p>
          </div>
        </div>
        <div className="mt-5">
          <RciBreakdown
            score={p.rci_score}
            level={p.level}
            cefr={p.cefr}
            dimensions={p.dimensions}
            communication={p.communication_score}
            placement={p.placement_score}
          />
        </div>

        <div className="mt-5 grid grid-cols-1 gap-4 border-t border-border pt-4 md:grid-cols-[minmax(0,1fr)_auto] md:items-end">
          <div className="min-w-0">
            <h3 className="text-sm font-semibold text-fg">To get a certificate</h3>
            <ul className="mt-2 space-y-1.5">
              <Step done={modulesDone}>
                Pass every module test ({data.completed_modules}/{data.total_modules} done)
                {data.remaining.length > 0 && (
                  <span className="text-fg-muted"> - left: {data.remaining.map(titleOf).join(', ')}</span>
                )}
              </Step>
              <Step done={placementDone}>
                Finish {data.placement_needed} interviews or group discussions ({data.placement_done}/
                {data.placement_needed})
              </Step>
              <Step done={data.next_certificate_at === null}>
                One certificate a week
                {data.next_certificate_at && (
                  <span className="text-fg-muted"> - next from {formatDate(data.next_certificate_at)}</span>
                )}
              </Step>
            </ul>
            <p className="mt-2 text-xs text-fg-subtle">
              Each half is out of {HALF_MAX}. The certificate saves your score as it is on the day you get it.
            </p>
          </div>
          <div className="flex flex-wrap gap-2 md:justify-end">
            {!modulesDone && (
              <ButtonLink to={ROUTES.practice} variant="secondary" size="sm">
                Practise modules
              </ButtonLink>
            )}
            {!placementDone && (
              <ButtonLink to={ROUTES.interviews} variant="secondary" size="sm">
                Interview prep
              </ButtonLink>
            )}
            <Button size="sm" disabled={!data.eligible} loading={issue.isPending} onClick={getCertificate}>
              <Award className="size-4" aria-hidden /> Get my certificate
            </Button>
          </div>
        </div>
      </Card>

      {data.latest_certificate && <CertificateCard certificate={data.latest_certificate} />}
    </div>
  );
}
