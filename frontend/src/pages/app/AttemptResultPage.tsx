import {  ChevronDown } from 'lucide-react';
import {  useParams } from 'react-router';

import { ROUTES } from '../../app/routes';
import { Badge } from '../../components/ui/Badge';
import { ButtonLink } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ScoreRing } from '../../components/ui/ScoreRing';
import { Alert, ErrorState, LoadingBlock } from '../../components/ui/States';
import { BackLink } from '../../components/ui/Nav';
import { EvaluationPanel, VERDICT } from '../../features/questions/components/EvaluationPanel';
import { useResult, type ItemResult } from '../../features/tests/api';
import { errorMessage } from '../../lib/api/errors';
import { cn } from '../../lib/cn';
import { formatDateTime } from '../../lib/format';

function answerText(item: ItemResult): string {
  const a = item.answer;
  if (!a) return 'No answer';
  if (a.answer) return a.answer;
  if (a.transcript) return a.transcript;
  if (a.options?.length) {
    return a.options.map((k) => item.question.options.find((o) => o.key === k)?.text ?? k).join(', ');
  }
  if (a.blank_options) return Object.values(a.blank_options).filter(Boolean).join(' | ') || 'No answer';
  if (a.blanks_options_set) {
    const all = [...item.question.options, ...item.question.blanks.flatMap((b) => b.options)];
    return Object.values(a.blanks_options_set)
      .map((keys) => keys.map((k) => all.find((o) => o.key === k)?.text ?? k).join('/'))
      .join(' | ');
  }
  if (a.order?.length) return a.order.join(' ');
  if (a.matching) return Object.entries(a.matching).map(([l, r]) => `${l} -> ${r}`).join(', ');
  return 'No answer';
}

/** A submitted test: score, counts, and per question the verdict with its reason. */
export default function AttemptResultPage() {
  const { attemptId = '' } = useParams();
  const result = useResult(attemptId);

  if (result.isPending) return <LoadingBlock label="Loading your result..." />;
  if (result.isError) return <ErrorState message={errorMessage(result.error)} onRetry={() => void result.refetch()} />;
  const r = result.data;

  return (
    <div className="mx-auto w-full max-w-3xl">
      <BackLink to={ROUTES.tests} label="All tests" />
      <Card className="mb-3">
        <div className="flex flex-col items-center gap-4 text-center sm:flex-row sm:text-left">
          {r.show_result && r.percent != null && <ScoreRing value={r.percent} max={100} label="Score" />}
          <div className="min-w-0 flex-1">
            <h1 className="font-display text-2xl font-semibold break-words text-fg">{r.title}</h1>
            <p className="mt-1 text-sm text-fg-muted">Submitted {formatDateTime(r.submitted_at)}</p>
            {r.show_result && r.score != null && (
              <p className="mt-2 text-sm text-fg">
                {r.score} of {r.max_score} marks
              </p>
            )}
            {r.kind === 'rci' && r.rci_score != null && (
              <div className="mt-3">
                <Alert tone="success">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <span>Your RCI score is {r.rci_score}. Your certificate is ready.</span>
                    <ButtonLink to={ROUTES.certificate} size="sm">View certificate</ButtonLink>
                  </div>
                </Alert>
              </div>
            )}
            {r.module_passed != null && (
              <div className="mt-3">
                <Alert tone={r.module_passed ? 'success' : 'warning'}>
                  {r.module_passed
                    ? 'Module test passed - this module is complete.'
                    : 'Not passed this time. Keep practising to unlock the test again.'}
                </Alert>
              </div>
            )}
          </div>
        </div>
        {r.show_result && (
          <ul className="mt-5 grid grid-cols-2 gap-2 sm:grid-cols-4">
            {(['correct', 'partly', 'wrong', 'unanswered'] as const).map((v) => (
              <li key={v} className={cn('rounded-xl border p-3 text-center', VERDICT[v].tone)}>
                <p className="font-display text-xl font-semibold">{r.counts[v] ?? 0}</p>
                <p className="text-xs">{VERDICT[v].label}</p>
              </li>
            ))}
          </ul>
        )}
      </Card>

      {!r.show_result ? (
        <Alert tone="info">Your answers are in. Your trainer will share the result.</Alert>
      ) : (
        <ol className="space-y-2">
          {r.items.map((item) => {
            const verdict = VERDICT[item.result.verdict];
            return (
              <li key={item.index}>
                <details className="glass group rounded-2xl">
                  <summary className="flex min-h-14 cursor-pointer list-none items-center gap-3 px-4 py-3">
                    <verdict.Icon className={cn('size-5 shrink-0', verdict.tone.split(' ').pop())} aria-hidden />
                    <span className="min-w-0 flex-1 text-sm font-medium break-words text-fg">
                      {item.index + 1}. {item.question.question_title}
                    </span>
                    <Badge>
                      {item.result.score}/{item.result.max_score}
                    </Badge>
                    <ChevronDown className="size-4 shrink-0 text-fg-subtle transition group-open:rotate-180 motion-reduce:transition-none" aria-hidden />
                  </summary>
                  <div className="space-y-3 border-t border-border px-4 py-4">
                    <p className="text-sm text-fg-muted">
                      <span className="font-medium text-fg">Your answer: </span>
                      <span className="whitespace-pre-line">{answerText(item)}</span>
                    </p>
                    <EvaluationPanel question={item.question} result={item.result} correctAnswer={item.correct_answer} />
                  </div>
                </details>
              </li>
            );
          })}
        </ol>
      )}
      <div className="mt-4 flex justify-center">
        <ButtonLink to={ROUTES.practice} variant="secondary">Back to modules</ButtonLink>
      </div>
    </div>
  );
}
