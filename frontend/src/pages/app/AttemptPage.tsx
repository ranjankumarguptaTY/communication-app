import { ArrowLeft, ArrowRight, Bookmark, Clock, LayoutGrid } from 'lucide-react';
import { useState } from 'react';
import { Navigate, useNavigate, useParams } from 'react-router';

import { ROUTES } from '../../app/routes';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { Modal } from '../../components/ui/Modal';
import { Alert, ErrorState, LoadingBlock } from '../../components/ui/States';
import { toast } from '../../components/ui/Toast';
import { useCountdown } from '../../features/tests/useCountdown';
import { AnswerInput } from '../../features/questions/components/AnswerInput';
import { QuestionPrompt } from '../../features/questions/components/QuestionPrompt';
import { useAttempt, useSubmitAttempt, type Attempt } from '../../features/tests/api';
import { useAttemptAnswers } from '../../features/tests/useAttemptAnswers';
import { errorMessage } from '../../lib/api/errors';
import { cn } from '../../lib/cn';
import { formatClock } from '../../lib/format';
import { QuestionPalette } from './components/QuestionPalette';
import { scrollAppToTop } from '../../lib/scroll';

/** Expiry on this device's clock: the server's expiry minus the clock difference at load. */
function localExpiry(attempt: Attempt, loadedAt: number): string {
  const skew = new Date(attempt.server_now).getTime() - loadedAt;
  return new Date(new Date(attempt.expires_at).getTime() - skew).toISOString();
}

export default function AttemptPage() {
  const { attemptId = '' } = useParams();
  const attempt = useAttempt(attemptId);
  const [loadedAt] = useState(() => Date.now());

  if (attempt.isPending) return <LoadingBlock label="Opening your test..." />;
  if (attempt.isError) return <ErrorState message={errorMessage(attempt.error)} onRetry={() => void attempt.refetch()} />;
  if (attempt.data.status === 'submitted') return <Navigate to={ROUTES.attemptResult(attemptId)} replace />;
  return <Runner attempt={attempt.data} expiresAt={localExpiry(attempt.data, loadedAt)} />;
}

function Runner({ attempt, expiresAt }: { attempt: Attempt; expiresAt: string }) {
  const navigate = useNavigate();
  const answers = useAttemptAnswers(attempt);
  const submit = useSubmitAttempt(attempt.id);
  const [current, setCurrent] = useState(0);
  const [confirming, setConfirming] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);

  const finish = async () => {
    await answers.flush();
    submit.mutate(undefined, {
      onSuccess: () => void navigate(ROUTES.attemptResult(attempt.id), { replace: true }),
      onError: (error) => toast.error(errorMessage(error)),
    });
  };

  const remaining = useCountdown(expiresAt, () => {
    toast.info('Time is up - submitting your answers.');
    void finish();
  });

  const go = (index: number) => {
    void answers.flush();
    answers.visit(index);
    setCurrent(index);
    setPaletteOpen(false);
    scrollAppToTop();
  };

  const item = attempt.items[current];
  if (!item) return null;
  const last = current === attempt.items.length - 1;
  const lowTime = remaining <= 60;
  const marked = answers.items[current]?.marked ?? false;

  const palette = (
    <QuestionPalette attempt={attempt} current={current} stateOf={answers.stateOf} onJump={go} />
  );

  return (
    <div className="mx-auto w-full max-w-6xl">
      <header className="glass sticky top-0 z-10 mb-4 flex items-center gap-3 rounded-2xl px-4 py-3">
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-semibold text-fg">{attempt.title}</p>
          <p className="text-xs text-fg-muted">
            Question {current + 1} of {attempt.items.length}
            {attempt.sections.length > 1 ? ` | ${item.section}` : ''}
            {answers.saving ? ' | saving...' : answers.failed ? ' | not saved, retrying on next change' : ''}
          </p>
        </div>
        <span
          role="timer"
          aria-label={`${formatClock(remaining)} left`}
          className={cn(
            'flex items-center gap-1.5 rounded-full px-3 py-1.5 font-display text-sm font-semibold tabular-nums',
            lowTime ? 'bg-danger-soft text-danger' : 'bg-surface-2 text-fg',
          )}
        >
          <Clock className="size-4" aria-hidden /> {formatClock(remaining)}
        </span>
        <Button variant="secondary" size="sm" className="min-h-11 lg:hidden" aria-label="All questions" onClick={() => setPaletteOpen(true)}>
          <LayoutGrid className="size-4" aria-hidden />
        </Button>
        <Button size="sm" className="min-h-11" onClick={() => setConfirming(true)}>
          Submit
        </Button>
      </header>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,1fr)_18rem]">
        <Card className="min-w-0 space-y-4">
          <QuestionPrompt question={item.question} />
          <AnswerInput
            key={item.question.id + item.index}
            question={item.question}
            answer={answers.items[current]?.answer ?? {}}
            onChange={(answer) => answers.setAnswer(current, answer)}
          />
          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border pt-4">
            <Button variant="ghost" onClick={() => answers.toggleMark(current)} aria-pressed={marked}>
              <Bookmark className={cn('size-4', marked && 'fill-current')} aria-hidden />
              {marked ? 'Marked' : 'Mark for review'}
            </Button>
            <div className="flex gap-2">
              <Button variant="secondary" disabled={current === 0} onClick={() => go(current - 1)}>
                <ArrowLeft className="size-4" aria-hidden /> <span className="hidden sm:inline">Previous</span>
              </Button>
              {last ? (
                <Button onClick={() => setConfirming(true)}>Review and submit</Button>
              ) : (
                <Button onClick={() => go(current + 1)}>
                  <span>Next</span> <ArrowRight className="size-4" aria-hidden />
                </Button>
              )}
            </div>
          </div>
        </Card>
        <aside className="hidden lg:block">
          <Card className="sticky top-24">{palette}</Card>
        </aside>
      </div>

      <Modal open={paletteOpen} onClose={() => setPaletteOpen(false)} title="All questions">
        {palette}
      </Modal>

      <Modal
        open={confirming}
        onClose={() => setConfirming(false)}
        size="sm"
        title="Submit your test?"
        description="You cannot change your answers after submitting."
        footer={
          <>
            <Button variant="secondary" onClick={() => setConfirming(false)}>
              Keep working
            </Button>
            <Button loading={submit.isPending} onClick={() => void finish()}>
              Submit now
            </Button>
          </>
        }
      >
        <ul className="grid grid-cols-3 gap-2 text-center">
          <li className="rounded-xl bg-success-soft p-3">
            <p className="font-display text-2xl font-semibold text-success">{answers.counts.answered}</p>
            <p className="text-xs text-fg-muted">Answered</p>
          </li>
          <li className="rounded-xl bg-danger-soft p-3">
            <p className="font-display text-2xl font-semibold text-danger">{answers.counts.unanswered}</p>
            <p className="text-xs text-fg-muted">Not answered</p>
          </li>
          <li className="rounded-xl bg-accent-soft p-3">
            <p className="font-display text-2xl font-semibold text-accent">{answers.counts.marked}</p>
            <p className="text-xs text-fg-muted">Marked</p>
          </li>
        </ul>
        {answers.counts.unanswered > 0 && (
          <div className="mt-4">
            <Alert tone="warning">Unanswered questions score zero.</Alert>
          </div>
        )}
        {remaining > 0 && (
          <p className="mt-3 text-center text-xs text-fg-subtle">
            <Badge>{formatClock(remaining)} left</Badge>
          </p>
        )}
      </Modal>
    </div>
  );
}
