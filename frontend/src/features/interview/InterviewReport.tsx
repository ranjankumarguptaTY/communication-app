import { Badge } from '../../components/ui/Badge';
import { Card } from '../../components/ui/Card';
import { ProgressBar } from '../../components/ui/ProgressBar';
import { formatDateTime } from '../../lib/format';
import type { Interview } from './api';

export function InterviewReport({ interview }: { interview: Interview }) {
  const score = interview.overall_score ?? 0;

  return (
    <>
      <Card className="text-center">
        <h1 className="font-display text-2xl font-semibold text-fg">{interview.role}</h1>
        <p className="mt-1 text-sm text-fg-subtle">{formatDateTime(interview.created_at)}</p>
        <p className="mt-4 font-display text-6xl font-semibold text-fg tabular-nums">{score}</p>
        <p className="mt-1 text-sm text-fg-subtle">out of 100</p>
        {interview.summary && <p className="mx-auto mt-5 max-w-lg text-sm text-fg-muted">{interview.summary}</p>}
      </Card>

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
                    Q{question.index + 1}. {question.text}
                  </p>
                  <Badge tone={(question.score ?? 0) >= 70 ? 'success' : 'warning'}>{question.score}/100</Badge>
                </div>
                <div className="mt-3">
                  <ProgressBar value={question.score ?? 0} tone={(question.score ?? 0) >= 70 ? 'success' : 'warning'} />
                </div>
                {question.feedback && <p className="mt-3 text-sm text-fg-muted">{question.feedback}</p>}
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
