import { ArrowRight } from 'lucide-react';
import { useRef, useState } from 'react';
import { useParams } from 'react-router';

import { ROUTES } from '../../app/routes';
import { Button } from '../../components/ui/Button';
import { BackLink } from '../../components/ui/Nav';
import { Alert, EmptyState, ErrorState } from '../../components/ui/States';
import { toast } from '../../components/ui/Toast';
import { formatBand, useAnswerIelts, useIeltsOverview, useIeltsQuestion, type IeltsAnswerResult } from '../../features/ielts/api';
import { AnswerInput } from '../../features/questions/components/AnswerInput';
import { EvaluationPanel } from '../../features/questions/components/EvaluationPanel';
import { QuestionPrompt } from '../../features/questions/components/QuestionPrompt';
import { isAnswered, type Answer } from '../../features/questions/types';
import { errorMessage, isSubscriptionError, toApiError } from '../../lib/api/errors';
import { AttendedCount, PracticeLayout, RoundComplete } from './components/PracticeLayout';
import { SubscriptionNotice } from './components/SubscriptionNotice';

/** Practise one IELTS section: answer, see the mark, the reason and the band. */
export default function IeltsPracticePage() {
  const { section = '' } = useParams();
  const overview = useIeltsOverview();
  // Questions skipped in this visit stay out of the round until nothing else is left.
  const skipped = useRef<string[]>([]);
  const next = useIeltsQuestion(section, () => skipped.current);
  const submit = useAnswerIelts(section);
  const [answer, setAnswer] = useState<Answer>({});
  const [feedback, setFeedback] = useState<IeltsAnswerResult | null>(null);

  const info = overview.data?.sections.find((s) => s.key === section);
  const sectionBand = feedback ? feedback.section_band : info?.band;
  const answered = feedback?.questions_answered ?? info?.questions_answered ?? 0;

  const goNext = () => {
    if (feedback && feedback.round_complete) skipped.current = [];
    setFeedback(null);
    setAnswer({});
    void next.refetch();
  };

  const back = <BackLink to={ROUTES.ielts} label="IELTS test prep" />;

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

  const loading = next.isPending || next.isFetching;
  return (
    <PracticeLayout
      back={back}
      title={`IELTS ${info?.title.toLowerCase() ?? 'practice'}`}
      stats={info && <AttendedCount answered={answered} total={info.question_count} />}
      meter={
        <div className="flex items-baseline justify-between gap-3 sm:justify-end">
          <span className="text-xs text-fg-muted">Section band (estimate)</span>
          <span className="font-display text-2xl font-semibold text-fg tabular-nums">{formatBand(sectionBand)}</span>
        </div>
      }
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
            <Alert tone="info">
              Band for this answer: <strong className="tabular-nums">{formatBand(feedback.band)}</strong>
              {feedback.section_band == null && ' | answer a few more to see your section band'}
            </Alert>
            <EvaluationPanel question={next.data} result={feedback.result} correctAnswer={feedback.correct_answer} />
            {feedback.round_complete && <RoundComplete total={info?.question_count ?? feedback.questions_answered} what="section" />}
            <Button className="w-full" onClick={goNext}>
              Next question <ArrowRight className="size-4" aria-hidden />
            </Button>
          </div>
        ) : null
      }
    />
  );
}
