import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Flag, Volume2 } from 'lucide-react';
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

  const interviewQuery = useQuery({
    queryKey: ['interview', interviewId],
    queryFn: () => fetchInterview(interviewId),
    enabled: Boolean(interviewId),
    retry: false,
  });

  const interview = interviewQuery.data;

  // One question at a time: the interviewer asks the next one after each answer.
  const firstUnanswered = interview ? interview.questions.findIndex((question) => !question.answered) : -1;
  const index = firstUnanswered >= 0 ? firstUnanswered : Math.max(0, (interview?.questions.length ?? 1) - 1);

  const onUpdated = (updated: Interview) => {
    queryClient.setQueryData(['interview', interviewId], updated);
    void queryClient.invalidateQueries({ queryKey: ['interviews'] });
  };

  const answer = useMutation({
    mutationFn: () => answerQuestion(interviewId, index, recorder.transcript.trim(), recorder.elapsed),
    onSuccess: (updated) => {
      onUpdated(updated);
      recorder.reset();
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
  const mainNumber = interview.questions.slice(0, index + 1).filter((item) => item.kind === 'main').length;
  const mainsDone = interview.questions.filter((item) => item.kind === 'main' && item.answered).length;
  const canSubmit = recorder.transcript.trim().length > 10 && !recorder.busy;

  return (
    <div className="mx-auto max-w-3xl">
      <BackLink to={`${ROUTES.interviews}?tab=hr`} label="Interview prep" />

      <Card className="mb-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="font-display text-lg font-semibold text-fg">{interview.role}</h1>
            <p className="mt-0.5 text-xs text-fg-muted">
              Question {mainNumber} of {interview.main_questions}
              {question?.kind === 'cross' ? ' | follow-up' : ''}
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
        <ol className="mt-4 flex gap-1.5" aria-label={`${mainsDone} of ${interview.main_questions} questions answered`}>
          {Array.from({ length: interview.main_questions }, (_, position) => (
            <li
              key={position}
              className={cn(
                'h-1.5 flex-1 rounded-full transition',
                position < mainsDone ? 'bg-success' : position === mainsDone ? 'bg-primary' : 'bg-track',
              )}
            />
          ))}
        </ol>
      </Card>

      {question && (
        <Card>
          <div className="rounded-2xl border border-border bg-surface-2 p-5 sm:p-6">
            {question.kind === 'cross' && (
              <Badge tone="info" className="mb-3">
                Follow-up on your last answer
              </Badge>
            )}
            <div className="flex items-start justify-between gap-3">
              <p className="font-display text-lg leading-relaxed text-fg">"{question.text}"</p>
              <IconButton icon={Volume2} label="Hear the question" onClick={() => speak(question.text)} />
            </div>
          </div>

          {question.answered ? (
            <p className="mt-4 text-sm text-fg-muted">Answer saved. Your scores come together at the end.</p>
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
                  Answer as you would in a real interview - about one to two minutes. Scores are shown at the end.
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
          <Flag className="size-4" aria-hidden /> Submit and see the result
        </Button>
      </div>
    </div>
  );
}
