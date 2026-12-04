
import { ROUTES } from '../../../app/routes';
import { ButtonLink } from '../../../components/ui/Button';
import { Card } from '../../../components/ui/Card';
import { ProgressBar } from '../../../components/ui/ProgressBar';
import { ScoreRing } from '../../../components/ui/ScoreRing';
import { MAX_SCORE, SCORE_ABBR, SCORE_NAME } from '../../../lib/config';

/** Decorative levels for the voice meter, in percent. */
const WAVE = [28, 52, 86, 64, 100, 72, 44, 90, 58, 34, 76, 48, 92, 40, 66, 30];

const SAMPLE = [
  { label: 'Clarity', value: 92 },
  { label: 'Structure', value: 84 },
  { label: 'Confidence', value: 88 },
];

export function Hero() {
  return (
    <section className="border-b border-border">
      <div className="container-page py-14 sm:py-20 lg:py-24">
        <div className="mx-auto max-w-3xl text-center">
          <p className="text-[0.6875rem] font-semibold tracking-[0.14em] text-primary uppercase">
            Communication practice and mock interviews
          </p>

          <h1 className="mt-5 font-display text-[clamp(2.25rem,7.5vw,4rem)] leading-[1.03] font-semibold text-fg">
            Say it well.
            <br />
            Then <em className="text-primary not-italic">prove</em> you can.
          </h1>

          <p className="mx-auto mt-5 max-w-xl text-base text-fg-muted sm:text-lg">
            Rhetora scores how you actually speak and write - then sits you in a mock interview
            and tells you, answer by answer, what landed and what did not.
          </p>

          <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
            <ButtonLink to={ROUTES.signUp} size="lg" block className="w-full sm:w-auto sm:w-auto">
                Start practising
              </ButtonLink>
            <ButtonLink to={ROUTES.score} size="lg" variant="secondary" block className="w-full sm:w-auto sm:w-auto">
                How the {SCORE_ABBR} works
              </ButtonLink>
          </div>
        </div>

        {/* A sample of the mock-interview screen. */}
        <Card padded={false} className="mx-auto mt-12 max-w-5xl overflow-hidden sm:mt-16 short:mt-8">
          <div className="grid grid-cols-1 gap-px bg-border lg:grid-cols-[1.4fr_1fr]">
            <div className="bg-surface p-5 sm:p-7">
              <p className="text-xs font-medium text-fg-subtle">Mock interview | question 3 of 7</p>

              <p className="mt-4 font-display text-lg leading-snug text-fg sm:text-xl">
                "Tell me about a time you had to explain something technical to someone
                non-technical."
              </p>

              <div aria-hidden className="mt-6 flex h-16 items-end gap-1 sm:h-20">
                {WAVE.map((level, index) => (
                  <span
                    key={index}
                    style={{ height: `${level}%` }}
                    className="flex-1 rounded-full bg-primary/50"
                  />
                ))}
              </div>

              <p className="mt-5 rounded-xl bg-surface-2 p-4 text-sm leading-relaxed text-fg-muted">
                "Last term I walked our client through a billing change. I started from what they
                would see on the invoice, kept the jargon out, and checked back twice that it made
                sense..."
              </p>
            </div>

            <div className="bg-surface p-5 sm:p-7">
              <div className="flex items-center justify-between gap-3">
                <p className="text-[0.6875rem] font-semibold tracking-[0.12em] text-fg-subtle uppercase">
                  {SCORE_NAME}
                </p>
                <span className="rounded-full bg-success-soft px-2 py-1 text-[0.6875rem] font-medium text-success">
                  Verified
                </span>
              </div>

              <div className="my-5">
                <ScoreRing
                  value={945}
                  max={MAX_SCORE}
                  caption="Expert | C1"
                  label="Sample score"
                  size={160}
                />
              </div>

              <div className="space-y-3">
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
          </div>
        </Card>
      </div>
    </section>
  );
}
