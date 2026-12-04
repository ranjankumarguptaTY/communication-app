import { BookOpen, Headphones, Lock, Mic, PenLine, type LucideIcon } from 'lucide-react';

import { ROUTES } from '../../app/routes';
import { Badge } from '../../components/ui/Badge';
import { ButtonLink } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorState, LoadingBlock } from '../../components/ui/States';
import { PERIOD_NOW } from '../../features/courses/api';
import { useMyUsage } from '../../features/enrollments/api';
import { formatBand, useIeltsOverview, type IeltsSection } from '../../features/ielts/api';
import { PageHeader } from './components/PageHeader';

const ICONS: Record<IeltsSection, LucideIcon> = {
  listening: Headphones,
  reading: BookOpen,
  writing: PenLine,
  speaking: Mic,
};

/**
 * IELTS test prep: the four sections, each practised on IELTS-pool questions
 * with an estimated band. Each section opens with its own course feature
 * (`ielts_listening`...), which may carry a usage limit; sections the course
 * does not give are not shown.
 */
export default function IeltsPage() {
  const overview = useIeltsOverview();
  const usage = useMyUsage();
  if (overview.isPending) return <LoadingBlock />;
  if (overview.isError) return <ErrorState message="We could not load IELTS prep." onRetry={() => void overview.refetch()} />;

  const { overall_band } = overview.data;
  const allOpen = overview.data.sections.every((s) => s.open);
  const sections = overview.data.sections.filter((s) => s.open);
  const limitOf = (key: string) => usage.data?.find((u) => u.feature === `ielts_${key}` && u.remaining != null);

  return (
    <div>
      <PageHeader
        title="IELTS test prep"
        description="Practise each section on IELTS-style questions and see your estimated band."
      />

      <Card className="mb-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs text-fg-muted">Estimated overall band</p>
            <p className="mt-0.5 font-display text-3xl font-semibold text-fg tabular-nums">{formatBand(overall_band)}</p>
          </div>
          <p className="max-w-md text-sm text-fg-muted">
            {overall_band != null
              ? 'The average of your four section bands, rounded the IELTS way. It is an estimate, not an official score.'
              : allOpen
                ? 'Shows once every section has a band. Each section needs a few answers first.'
                : `Your course includes ${sections.map((s) => s.title.toLowerCase()).join(' and ')}. The overall band needs all four sections.`}
          </p>
        </div>
      </Card>

      <ul className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        {sections.map((s) => {
          const Icon = ICONS[s.key];
          const needed = Math.max(0, s.answers_for_band - s.answers);
          const limit = limitOf(s.key);
          return (
            <li key={s.key}>
              <Card className="flex h-full flex-col gap-3">
                <div className="flex items-start justify-between gap-3">
                  <span className="grid size-11 place-items-center rounded-xl bg-primary-soft text-primary-soft-fg">
                    <Icon className="size-5" aria-hidden />
                  </span>
                  {s.open ? (
                    <div className="text-right">
                      <p className="text-xs text-fg-muted">Band</p>
                      <p className="font-display text-2xl font-semibold text-fg tabular-nums">{formatBand(s.band)}</p>
                    </div>
                  ) : (
                    <Badge tone="warning">
                      <Lock className="size-3" aria-hidden /> Not in your course
                    </Badge>
                  )}
                </div>
                <div>
                  <h2 className="text-lg font-semibold text-fg">{s.title}</h2>
                  <p className="mt-1 text-sm text-fg-muted">{s.description}</p>
                </div>
                {s.open && (
                  <p className="text-xs text-fg-subtle">
                    {s.answers} answered
                    {s.band == null && needed > 0 ? ` | ${needed} more for a band` : ''} | {s.question_count} questions
                  </p>
                )}
                {limit && (
                  <p className={limit.remaining === 0 ? 'text-xs font-medium text-warning' : 'text-xs text-fg-muted'}>
                    {limit.remaining} of {limit.limit} answers left {PERIOD_NOW[limit.period]}
                  </p>
                )}
                <div className="mt-auto">
                  {!s.open ? (
                    <p className="text-sm text-fg-muted">Comes with a course that includes IELTS writing and speaking.</p>
                  ) : limit?.remaining === 0 ? (
                    <p className="text-sm text-fg-muted">You have used this section's limit {PERIOD_NOW[limit.period]}.</p>
                  ) : s.question_count === 0 ? (
                    <p className="text-sm text-fg-muted">No questions yet. Your admin adds them to the IELTS pool.</p>
                  ) : (
                    <ButtonLink to={ROUTES.ieltsSection(s.key)} size="sm">
                      Practise {s.title.toLowerCase()}
                    </ButtonLink>
                  )}
                </div>
              </Card>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
