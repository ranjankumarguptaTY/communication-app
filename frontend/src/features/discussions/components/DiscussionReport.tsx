import { Badge } from '../../../components/ui/Badge';
import { Card } from '../../../components/ui/Card';
import { ProgressBar } from '../../../components/ui/ProgressBar';
import { formatDateTime } from '../../../lib/format';
import type { Discussion } from '../api';
import { Transcript } from './Transcript';

const tone = (score: number) => (score >= 70 ? 'success' : 'warning');

/** Feedback after a group discussion: overall, per criterion, and the transcript. */
export function DiscussionReport({ discussion }: { discussion: Discussion }) {
  const score = discussion.overall_score ?? 0;
  return (
    <>
      <Card className="text-center">
        <p className="text-xs font-semibold tracking-wide text-fg-muted uppercase">Group discussion</p>
        <h1 className="mt-1 font-display text-xl font-semibold break-words text-fg sm:text-2xl">{discussion.topic}</h1>
        <p className="mt-1 text-sm text-fg-subtle">{formatDateTime(discussion.created_at)}</p>
        <p className="mt-4 font-display text-6xl font-semibold text-fg tabular-nums">{score}</p>
        <p className="mt-1 text-sm text-fg-subtle">out of 100</p>
        {discussion.summary && <p className="mx-auto mt-5 max-w-lg text-sm text-fg-muted">{discussion.summary}</p>}
      </Card>

      <Card className="mt-4">
        <h2 className="text-base font-semibold text-fg">How you did</h2>
        <ul className="mt-4 grid gap-4 md:grid-cols-2">
          {discussion.criteria.map((c) => (
            <li key={c.name}>
              <div className="flex items-start justify-between gap-3">
                <p className="text-sm font-medium text-fg">{c.name}</p>
                <Badge tone={tone(c.score)}>{c.score}/100</Badge>
              </div>
              <ProgressBar className="mt-2" value={c.score} tone={tone(c.score)} />
              <p className="mt-2 text-sm text-fg-muted">{c.comment}</p>
            </li>
          ))}
        </ul>
      </Card>

      {(discussion.strengths.length > 0 || discussion.improvements.length > 0) && (
        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          {discussion.strengths.length > 0 && (
            <Card className="border-success/25 bg-success-soft">
              <h2 className="text-sm font-semibold text-success">Strengths</h2>
              <ul className="mt-2 space-y-1.5 text-sm text-fg-muted">
                {discussion.strengths.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
            </Card>
          )}
          {discussion.improvements.length > 0 && (
            <Card className="border-warning/25 bg-warning-soft">
              <h2 className="text-sm font-semibold text-warning">Work on</h2>
              <ul className="mt-2 space-y-1.5 text-sm text-fg-muted">
                {discussion.improvements.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
            </Card>
          )}
        </div>
      )}

      <Card className="mt-4">
        <details>
          <summary className="min-h-11 cursor-pointer py-2 text-base font-semibold text-fg">The discussion</summary>
          <Transcript className="mt-4" lines={discussion.lines} participants={discussion.participants} follow={false} />
        </details>
      </Card>
    </>
  );
}
