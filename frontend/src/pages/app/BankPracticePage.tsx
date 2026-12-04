import { ArrowRight } from 'lucide-react';
import { useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router';

import { ROUTES } from '../../app/routes';
import { Button } from '../../components/ui/Button';
import { ProgressBar } from '../../components/ui/ProgressBar';
import { Alert, EmptyState, ErrorState } from '../../components/ui/States';
import { toast } from '../../components/ui/Toast';
import { BackLink } from '../../components/ui/Nav';
import { useAnswerQuestion, useNextQuestion, usePracticeOverview, type PracticeAnswerResult } from '../../features/practice/bankApi';
import { AnswerInput } from '../../features/questions/components/AnswerInput';
import { EvaluationPanel } from '../../features/questions/components/EvaluationPanel';
import { QuestionPrompt } from '../../features/questions/components/QuestionPrompt';
import { isAnswered, type Answer } from '../../features/questions/types';
import { startModuleTest, useStartAttempt } from '../../features/tests/api';
import { errorMessage, isSubscriptionError, toApiError } from '../../lib/api/errors';
import { AttendedCount, PracticeLayout, RoundComplete } from './components/PracticeLayout';
import { SubscriptionNotice } from './components/SubscriptionNotice';

/** Practise one module: answer, see the score and the reason, next question. */
export default function BankPracticePage() {
  const { moduleKey = '' } = useParams();
  const navigate = useNavigate();
  const overview = usePracticeOverview();
  // Questions skipped in this visit stay out of the round until nothing else is left.
  const skipped = useRef<string[]>([]);
  const next = useNextQuestion(moduleKey, () => skipped.current);
  const submit = useAnswerQuestion(moduleKey);
  const startTest = useStartAttempt(startModuleTest);
  const [answer, setAnswer] = useState<Answer>({});
  const [feedback, setFeedback] = useState<PracticeAnswerResult | null>(null);

  const module = overview.data?.components.flatMap((c) => c.modules).find((m) => m.key === moduleKey);
  const progress = feedback?.progress ?? module;
  const threshold = overview.data?.unlock_threshold ?? 80;

  const goNext = () => {
    if (feedback && feedback.progress.round_complete) skipped.current = [];
    setFeedback(null);
    setAnswer({});
    void next.refetch();
  };

  const back = <BackLink to={ROUTES.practice} label="All practice" />;

  if (next.isError) {
    const error = toApiError(next.error);
    return (
      <div>
        {back}
        {isSubscriptionError(next.error) ? (
          <SubscriptionNotice />
        ) : error.status === 404 ? (
          <EmptyState title="No questions here yet" description={error.message} />
        ) : (
          <ErrorState message={error.message} onRetry={() => void next.refetch()} />
        )}
      </div>
    );
  }

  const unlocked = progress?.status === 'assessment_unlocked' && (
    <Alert tone="success">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <span>You reached {threshold}% - the module test is unlocked.</span>
        <Button
          size="sm"
          loading={startTest.isPending}
          onClick={() =>
            startTest.mutate(moduleKey, {
              onSuccess: (attempt) => void navigate(ROUTES.attempt(attempt.id)),
              onError: (error) => toast.error(errorMessage(error)),
            })
          }
        >
          Take the module test
        </Button>
      </div>
    </Alert>
  );

  const loading = next.isPending || next.isFetching;
  return (
    <PracticeLayout
      back={back}
      title={module?.title ?? 'Practice'}
      stats={progress && <AttendedCount answered={progress.questions_answered} total={progress.question_count} />}
      meter={
        progress && (
          <ProgressBar
            value={progress.accuracy}
            threshold={threshold}
            label="Accuracy (last 10)"
            valueLabel={`${progress.accuracy.toFixed(0)}%`}
            tone={progress.accuracy >= threshold ? 'success' : 'primary'}
          />
        )
      }
      notice={unlocked || undefined}
      loading={loading}
      question={
        !loading && (
          <>
            <QuestionPrompt question={next.data} />
            <AnswerInput
              key={next.data.id}
              question={next.data}
              answer={answer}
              onChange={setAnswer}
              disabled={Boolean(feedback) || submit.isPending}
            />
          </>
        )
      }
      actions={
        !loading &&
        !feedback && (
          <>
            <Button
              variant="ghost"
              disabled={submit.isPending}
              onClick={() => {
                const id = next.data.id; // oldest skip first, so skipped questions come back in turn
                skipped.current = [...skipped.current.filter((s) => s !== id), id];
                goNext();
              }}
            >
              Skip
            </Button>
            <Button
              loading={submit.isPending}
              disabled={!isAnswered(answer)}
              onClick={() =>
                submit.mutate(
                  { questionId: next.data.id, answer },
                  { onSuccess: setFeedback, onError: (error) => toast.error(errorMessage(error)) },
                )
              }
            >
              Submit answer
            </Button>
          </>
        )
      }
      result={
        !loading && feedback ? (
          <div className="space-y-3">
            <EvaluationPanel question={next.data} result={feedback.result} correctAnswer={feedback.correct_answer} />
            {feedback.progress.round_complete && <RoundComplete total={feedback.progress.question_count} what="module" />}
            <Button className="w-full" onClick={goNext}>
              Next question <ArrowRight className="size-4" aria-hidden />
            </Button>
          </div>
        ) : null
      }
    />
  );
}
