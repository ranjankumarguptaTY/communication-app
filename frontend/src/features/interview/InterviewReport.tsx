import { Badge } from '../../components/ui/Badge';
import { Card } from '../../components/ui/Card';
import { ProgressBar } from '../../components/ui/ProgressBar';
import { formatDateTime } from '../../lib/format';
import type { Interview } from './api';

/** The HR agent's five criteria and what each is out of (they add up to the overall score). */
const CRITERIA: { key: string; label: string; max: number }[] = [
  { key: 'relevance', label: 'Relevance', max: 25 },
  { key: 'structure', label: 'Structure', max: 20 },
  { key: 'examples', label: 'Examples', max: 20 },
  { key: 'communication', label: 'Communication', max: 20 },
  { key: 'manner', label: 'Manner', max: 15 },
];

function readinessTone(readiness: string): 'success' | 'warning' | 'danger' {
  const value = readiness.toLowerCase();
  if (value === 'ready') return 'success';
  return value.startsWith('almost') ? 'warning' : 'danger';
}

export function InterviewReport({ interview }: { interview: Interview }) {
  const score = interview.overall_score ?? 0;
  const criteria = CRITERIA.filter((c) => typeof interview.criteria?.[c.key] === 'number');
  // Main questions are numbered; a follow-up belongs to the one before it.
  const numbers = interview.questions.map((_, i) => interview.questions.slice(0, i + 1).filter((q) => q.kind === 'main').length);

  return (
    <>
      <Card className="text-center">
        <h1 className="font-display text-2xl font-semibold text-fg">{interview.role}</h1>
        <p className="mt-1 text-sm text-fg-subtle">{formatDateTime(interview.created_at)}</p>
        <p className="mt-4 font-display text-6xl font-semibold text-fg tabular-nums">{score}</p>
        <p className="mt-1 text-sm text-fg-subtle">out of 100</p>
        {interview.readiness && (
          <Badge tone={readinessTone(interview.readiness)} className="mt-3">
            {interview.readiness}
          </Badge>
        )}
        {interview.summary && <p className="mx-auto mt-5 max-w-lg text-sm text-fg-muted">{interview.summary}</p>}
      </Card>

      {criteria.length > 0 && (
        <Card className="mt-4">
          <h2 className="text-base font-semibold text-fg">How you did on each criterion</h2>
          <ul className="mt-4 space-y-3">
            {criteria.map((c) => {
              const value = interview.criteria?.[c.key] ?? 0;
              const percent = Math.round((value / c.max) * 100);
              return (
                <li key={c.key}>
                  <div className="flex items-center justify-between gap-3 text-sm">
                    <span className="text-fg">{c.label}</span>
                    <span className="text-fg-muted tabular-nums">
                      {value} / {c.max}
                    </span>
                  </div>
                  <div className="mt-1.5">
                    <ProgressBar value={percent} tone={percent >= 70 ? 'success' : 'warning'} />
                  </div>
                </li>
              );
            })}
          </ul>
        </Card>
      )}

      {(interview.top_strengths.length > 0 || interview.focus_areas.length > 0) && (
        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          {interview.top_strengths.length > 0 && (
            <Card className="border-success/25 bg-success-soft">
              <h2 className="text-sm font-semibold text-success">Top strengths</h2>
              <ul className="mt-2 space-y-1.5 text-sm text-fg-muted">
                {interview.top_strengths.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </Card>
          )}
          {interview.focus_areas.length > 0 && (
            <Card className="border-warning/25 bg-warning-soft">
              <h2 className="text-sm font-semibold text-warning">Focus areas</h2>
              <ul className="mt-2 space-y-1.5 text-sm text-fg-muted">
                {interview.focus_areas.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </Card>
          )}
        </div>
      )}

      <Card className="mt-4">
        <h2 className="text-base font-semibold text-fg">Answer by answer</h2>
        <ol className="mt-4 space-y-4">
          {interview.questions
            .filter((question) => question.answered)
            .map((question) => (
              <li key={question.index} className="border-b border-border pb-6 last:border-0 last:pb-0">
                <div className="flex items-start justify-between gap-3">
                  <p className="text-sm font-medium text-fg">
                    {question.kind === 'cross' ? 'Follow-up. ' : `Q${numbers[question.index]}. `}
                    {question.text}
                  </p>
                  <Badge tone={(question.score ?? 0) >= 70 ? 'success' : 'warning'}>{question.score}/100</Badge>
                </div>
                <div className="mt-3">
                  <ProgressBar value={question.score ?? 0} tone={(question.score ?? 0) >= 70 ? 'success' : 'warning'} />
                </div>
                {question.transcript && (
                  <p className="mt-3 text-sm text-fg-subtle italic">&ldquo;{question.transcript}&rdquo;</p>
                )}
                {question.feedback && <p className="mt-3 text-sm text-fg-muted">{question.feedback}</p>}
                {question.strengths.length > 0 && (
                  <ul className="mt-2 space-y-1 text-sm text-fg-subtle">
                    {question.strengths.map((item) => (
                      <li key={item} className="flex gap-2">
                        <span className="mt-1.5 size-1.5 shrink-0 rounded-full bg-success" aria-hidden />
                        {item}
                      </li>
                    ))}
                  </ul>
                )}
                {question.improvements.length > 0 && (
                  <ul className="mt-2 space-y-1 text-sm text-fg-subtle">
                    {question.improvements.map((item) => (
                      <li key={item} className="flex gap-2">
                        <span className="mt-1.5 size-1.5 shrink-0 rounded-full bg-warning" aria-hidden />
                        {item}
                      </li>
                    ))}
                  </ul>
                )}
              </li>
            ))}
        </ol>
      </Card>
    </>
  );
}
