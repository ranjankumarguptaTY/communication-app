import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Flag, Volume2 } from 'lucide-react';
import { useState } from 'react';
import { useParams } from 'react-router';

import { ROUTES } from '../../app/routes';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorState, LoadingBlock } from '../../components/ui/States';
import { toast } from '../../components/ui/Toast';
import { BackLink } from '../../components/ui/Nav';
import { IconButton } from '../../components/ui/IconButton';
import { answerQuestion, fetchInterview, finishInterview, type Interview } from '../../features/interview/api';
import { speak } from '../../features/speech/speak';
import { SpeechRecorderPanel } from '../../features/speech/SpeechRecorderPanel';
import { useSpeechRecorder } from '../../features/speech/useSpeechRecorder';
import { errorMessage } from '../../lib/api/errors';
import { cn } from '../../lib/cn';
import { InterviewReport } from '../../features/interview/InterviewReport';
import { scrollAppToTop } from '../../lib/scroll';

const ANSWER_SECONDS = 180;

export default function InterviewRoomPage() {
  const { interviewId = '' } = useParams<{ interviewId: string }>();
  const queryClient = useQueryClient();
  const recorder = useSpeechRecorder(ANSWER_SECONDS);
  // `null` means "wherever the interview itself says to continue"; moving on
  // sets an explicit index. Derived rather than synced from an effect.
  const [chosenIndex, setChosenIndex] = useState<number | null>(null);

  const interviewQuery = useQuery({
    queryKey: ['interview', interviewId],
    queryFn: () => fetchInterview(interviewId),
    enabled: Boolean(interviewId),
    retry: false,
  });

  const interview = interviewQuery.data;

  // Default to the first unanswered question; an explicit move wins.
  const firstUnanswered = interview ? interview.questions.findIndex((question) => !question.answered) : -1;
  const fallbackIndex = firstUnanswered >= 0 ? firstUnanswered : Math.max(0, (interview?.questions.length ?? 1) - 1);
  const index = chosenIndex ?? fallbackIndex;
  const setIndex = (next: number) => setChosenIndex(next);

  const onUpdated = (updated: Interview) => {
    queryClient.setQueryData(['interview', interviewId], updated);
    void queryClient.invalidateQueries({ queryKey: ['interviews'] });
  };

  const answer = useMutation({
    mutationFn: () => answerQuestion(interviewId, index, recorder.transcript.trim(), recorder.elapsed),
    onSuccess: (updated) => {
      onUpdated(updated);
      recorder.reset();
      const next = updated.questions.findIndex((question) => !question.answered);
      if (next >= 0) setIndex(next);
      scrollAppToTop(true);
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  const finish = useMutation({
    mutationFn: () => finishInterview(interviewId),
    onSuccess: onUpdated,
    onError: (error) => toast.error(errorMessage(error)),
  });

  if (interviewQuery.isPending) return <LoadingBlock label="Preparing your interview..." />;
  if (interviewQuery.isError || !interview) {
    return <ErrorState message={errorMessage(interviewQuery.error) || 'Interview not found.'} />;
  }

  if (interview.status === 'completed') {
    return (
      <div className="mx-auto max-w-3xl">
        <BackLink to={`${ROUTES.interviews}?tab=hr`} label="Interview prep" />
        <InterviewReport interview={interview} />
      </div>
    );
  }

  const question = interview.questions[index];
  const answered = interview.questions.filter((item) => item.answered).length;
  const canSubmit = recorder.transcript.trim().length > 10 && !recorder.busy;

  return (
    <div className="mx-auto max-w-3xl">
      <BackLink to={`${ROUTES.interviews}?tab=hr`} label="Interview prep" />

      <Card className="mb-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="font-display text-lg font-semibold text-fg">{interview.role}</h1>
            <p className="mt-0.5 text-xs text-fg-muted">
              Question {index + 1} of {interview.questions.length} | {answered} answered
            </p>
          </div>
          <Badge tone="info">
            {[
              'HR interview',
              interview.used_resume && 'your resume',
              interview.has_job_description && 'job description',
            ]
              .filter(Boolean)
              .join(' | ')}
          </Badge>
        </div>
        <ol className="mt-4 flex gap-1.5">
          {interview.questions.map((item, position) => (
            <li key={item.index} className="flex-1">
              <button
                type="button"
                onClick={() => setIndex(position)}
                aria-label={`Question ${position + 1}`}
                aria-current={position === index ? 'step' : undefined}
                className={cn(
                  'h-1.5 w-full rounded-full transition',
                  item.answered ? 'bg-success' : position === index ? 'bg-primary' : 'bg-track',
                )}
              />
            </li>
          ))}
        </ol>
      </Card>

      {question && (
        <Card>
          <div className="rounded-2xl border border-border bg-surface-2 p-5 sm:p-6">
            <div className="flex items-start justify-between gap-3">
              <p className="font-display text-lg leading-relaxed text-fg">"{question.text}"</p>
              <IconButton icon={Volume2} label="Hear the question" onClick={() => speak(question.text)} />
            </div>
          </div>

          {question.answered ? (
            <div className="mt-4 space-y-4">
              <div className="flex items-center justify-between gap-3">
                <h2 className="text-sm font-semibold text-fg">Your answer was scored</h2>
                <Badge tone={(question.score ?? 0) >= 70 ? 'success' : 'warning'}>{question.score}/100</Badge>
              </div>
              {question.feedback && <p className="text-sm text-fg-muted">{question.feedback}</p>}
              {index < interview.questions.length - 1 && (
                <Button variant="secondary" onClick={() => setIndex(index + 1)}>
                  Next question
                </Button>
              )}
            </div>
          ) : (
            <>
              <div className="mt-4">
                <SpeechRecorderPanel
                  recorder={recorder}
                  maxSeconds={ANSWER_SECONDS}
                  label="Your answer"
                  disabled={answer.isPending}
                />
              </div>
              <div className="mt-4 flex flex-col gap-3 border-t border-border pt-5 sm:flex-row sm:items-center sm:justify-between">
                <p className="text-xs text-fg-subtle">
                  Answer as you would in a real interview - about one to two minutes.
                </p>
                <Button
                  disabled={!canSubmit}
                  loading={answer.isPending}
                  onClick={() => answer.mutate()}
                  block
                  className="sm:w-auto"
                >
                  Submit answer
                </Button>
              </div>
            </>
          )}
        </Card>
      )}

      <div className="mt-4 flex justify-end">
        <Button
          variant="secondary"
          disabled={answered === 0}
          loading={finish.isPending}
          onClick={() => finish.mutate()}
        >
          <Flag className="size-4" aria-hidden /> Finish and see the report
        </Button>
      </div>
    </div>
  );
}
