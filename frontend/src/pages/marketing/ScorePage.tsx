import { ArrowRight } from 'lucide-react';
import { Link } from 'react-router';

import { ROUTES } from '../../app/routes';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ProgressBar } from '../../components/ui/ProgressBar';
import { ScoreRing } from '../../components/ui/ScoreRing';
import { DIMENSION_LABELS, DIMENSION_ORDER } from '../../features/catalog/staticModules';
import { DIMENSION_MAX, MAX_SCORE, SCORE_ABBR, SCORE_NAME } from '../../lib/config';
import { SectionHeading } from './sections/SectionHeading';

const BANDS = [
  { range: '0–299', label: 'Beginner', cefr: 'A1' },
  { range: '300–499', label: 'Elementary', cefr: 'A2' },
  { range: '500–699', label: 'Intermediate', cefr: 'B1' },
  { range: '700–849', label: 'Upper Intermediate', cefr: 'B2' },
  { range: '850–999', label: 'Expert', cefr: 'C1' },
  { range: `1000–${MAX_SCORE}`, label: 'Mastery', cefr: 'C2' },
];

const SAMPLE: Record<string, number> = {
  fluency: 132,
  pronunciation: 118,
  grammar: 141,
  vocabulary: 109,
  comprehension: 126,
  writing: 134,
  thoroughness: 115,
  attention: 123,
};

export default function ScorePage() {
  const total = Object.values(SAMPLE).reduce((sum, value) => sum + value, 0);

  return (
    <div className="container-page py-14 lg:py-20">
      <SectionHeading
        eyebrow="Certification"
        title={
          <>
            One number that <em className="text-primary not-italic italic">actually says something</em>
          </>
        }
        description={`The ${SCORE_NAME} scores you from 0 to ${MAX_SCORE} across eight separate dimensions — so a recruiter sees precisely where your English is strong and where it still needs work, not one blunt grade.`}
      />

      <div className="mt-12 grid gap-6 lg:grid-cols-[320px_1fr]">
        <Card className="flex flex-col justify-center">
          <ScoreRing value={total} max={MAX_SCORE} caption="Expert · C1" label="Example score" />
          <p className="mt-5 text-center text-sm text-fg-muted">
            Each of the eight dimensions is worth up to {DIMENSION_MAX} points.
          </p>
        </Card>

        <Card>
          <h2 className="text-base font-semibold text-fg">The eight dimensions</h2>
          <div className="mt-5 grid gap-4 sm:grid-cols-2">
            {DIMENSION_ORDER.map((key) => (
              <ProgressBar
                key={key}
                label={DIMENSION_LABELS[key]}
                value={SAMPLE[key] ?? 0}
                max={DIMENSION_MAX}
                valueLabel={`${SAMPLE[key] ?? 0}/${DIMENSION_MAX}`}
              />
            ))}
          </div>
        </Card>
      </div>

      <section className="mt-14">
        <h2 className="font-display text-2xl font-semibold text-fg">How the bands map to CEFR</h2>
        <div className="scroll-x mt-5 rounded-2xl border border-border bg-surface">
          <table className="w-full min-w-xl text-left text-sm">
            <thead className="border-b border-border bg-surface-2 text-xs tracking-wide text-fg-subtle uppercase">
              <tr>
                <th scope="col" className="px-5 py-3 font-medium">
                  {SCORE_ABBR} range
                </th>
                <th scope="col" className="px-5 py-3 font-medium">
                  Level
                </th>
                <th scope="col" className="px-5 py-3 font-medium">
                  CEFR
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {BANDS.map((band) => (
                <tr key={band.range}>
                  <td className="px-5 py-3 font-medium text-fg tabular-nums">{band.range}</td>
                  <td className="px-5 py-3 text-fg-muted">{band.label}</td>
                  <td className="px-5 py-3 text-fg-muted">{band.cefr}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="mt-14 grid gap-5 sm:grid-cols-3">
        {[
          ['Earned, not bought', 'You can only sit the Grand Assessment once every module is complete.'],
          ['Verifiable', 'Every certificate carries a code anyone can check on this site — no account needed.'],
          ['Specific', 'Eight dimensions show exactly which skill to work on next.'],
        ].map(([title, body]) => (
          <Card key={title}>
            <h3 className="text-sm font-semibold text-fg">{title}</h3>
            <p className="mt-1.5 text-sm text-fg-muted">{body}</p>
          </Card>
        ))}
      </section>

      <div className="mt-14 text-center">
        <Link to={ROUTES.signUp}>
          <Button size="lg">
            Start earning your score <ArrowRight className="size-4" aria-hidden />
          </Button>
        </Link>
      </div>
    </div>
  );
}
