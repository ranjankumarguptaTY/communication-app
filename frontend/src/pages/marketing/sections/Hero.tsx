import { ArrowRight, CheckCircle2, Play, ShieldCheck } from 'lucide-react';
import { Link } from 'react-router';

import { ROUTES } from '../../../app/routes';
import { Badge } from '../../../components/ui/Badge';
import { Button } from '../../../components/ui/Button';
import { ProgressBar } from '../../../components/ui/ProgressBar';
import { ScoreRing } from '../../../components/ui/ScoreRing';
import { MAX_SCORE, MODULE_COUNT, SCORE_ABBR, SCORE_NAME } from '../../../lib/config';

const SAMPLE = [
  { label: 'Fluency', value: 92 },
  { label: 'Pronunciation', value: 86 },
  { label: 'Grammar', value: 95 },
  { label: 'Vocabulary', value: 81 },
];

export function Hero() {
  return (
    <section className="hero-surface border-b border-border">
      <div className="container-page grid items-center gap-10 py-14 lg:grid-cols-2 lg:gap-14 lg:py-24">
        <div className="min-w-0">
          <Badge tone="primary">
            <span className="size-1.5 rounded-full bg-current" aria-hidden />
            Now with an AI interview simulator
          </Badge>

          <h1 className="mt-5 font-display text-[clamp(2.25rem,7vw,3.75rem)] leading-[1.05] font-semibold text-fg">
            English proficiency
            <br />
            you can{' '}
            <em className="text-primary not-italic italic">actually prove</em>
          </h1>

          <p className="mt-5 max-w-xl text-base text-fg-muted sm:text-lg">
            Practise speaking and writing against AI that scores every attempt, rehearse real
            interviews, and finish with a certified {SCORE_ABBR} score employers understand.
          </p>

          <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:items-center">
            <Link to={ROUTES.signUp} className="sm:w-auto">
              <Button size="lg" block className="sm:w-auto">
                Get started <ArrowRight className="size-4" aria-hidden />
              </Button>
            </Link>
            <Link to={ROUTES.score} className="sm:w-auto">
              <Button size="lg" variant="secondary" block className="sm:w-auto">
                <Play className="size-4" aria-hidden /> See how {SCORE_ABBR} works
              </Button>
            </Link>
          </div>

          <ul className="mt-7 flex flex-wrap gap-x-6 gap-y-2 text-sm text-fg-muted">
            {['Plans from ₹1,500', 'Instant access', `All ${MODULE_COUNT} modules included`].map(
              (item) => (
                <li key={item} className="flex items-center gap-1.5">
                  <CheckCircle2 className="size-4 text-accent" aria-hidden />
                  {item}
                </li>
              ),
            )}
          </ul>
        </div>

        {/* Score preview card */}
        <div className="relative mx-auto w-full max-w-md lg:max-w-none">
          <div className="rounded-3xl border border-border bg-surface p-6 shadow-lg sm:p-8">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-[0.6875rem] font-semibold tracking-[0.12em] text-fg-subtle uppercase">
                  {SCORE_NAME}
                </p>
                <p className="mt-1 text-sm text-fg-muted">Certified result</p>
              </div>
              <Badge tone="success">
                <ShieldCheck className="size-3.5" aria-hidden />
                Verified
              </Badge>
            </div>

            <div className="my-6">
              <ScoreRing value={945} max={MAX_SCORE} caption="Expert · C1" label="Sample score" size={190} />
            </div>

            <div className="space-y-3.5">
              {SAMPLE.map((row) => (
                <ProgressBar
                  key={row.label}
                  label={row.label}
                  value={row.value}
                  valueLabel={`${row.value}%`}
                />
              ))}
            </div>
          </div>

          <div className="pointer-events-none absolute -top-3 -left-3 hidden rounded-2xl border border-border bg-surface px-3.5 py-2.5 shadow-md sm:block">
            <p className="text-xs font-medium text-fg">Speech scored</p>
            <p className="text-[0.6875rem] text-fg-subtle">in seconds</p>
          </div>
          <div className="pointer-events-none absolute -right-3 -bottom-3 hidden rounded-2xl border border-border bg-surface px-3.5 py-2.5 shadow-md sm:block">
            <p className="text-xs font-medium text-success">+370 points</p>
            <p className="text-[0.6875rem] text-fg-subtle">in 3 months</p>
          </div>
        </div>
      </div>
    </section>
  );
}
