import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Flag, Hand, Volume2, VolumeX } from 'lucide-react';
import { useState } from 'react';
import { useParams } from 'react-router';

import { ROUTES } from '../../app/routes';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { BackLink } from '../../components/ui/Nav';
import { ErrorState, LoadingBlock } from '../../components/ui/States';
import { toast } from '../../components/ui/Toast';
import { STUDENT, finishDiscussion, takeTurn, useDiscussion, type Discussion } from '../../features/discussions/api';
import { DiscussionReport } from '../../features/discussions/components/DiscussionReport';
import { Transcript } from '../../features/discussions/components/Transcript';
import { speakAll, stopSpeaking } from '../../features/speech/speak';
import { SpeechRecorderPanel } from '../../features/speech/SpeechRecorderPanel';
import { useSpeechRecorder } from '../../features/speech/useSpeechRecorder';
import { errorMessage } from '../../lib/api/errors';
import { scrollAppToTop } from '../../lib/scroll';

const TURN_SECONDS = 120;
const BACK = `${ROUTES.interviews}?tab=gd`;

/** A live group discussion: the transcript, your turn, and the end. */
export default function DiscussionRoomPage() {
  const { discussionId = '' } = useParams<{ discussionId: string }>();
  const queryClient = useQueryClient();
  const recorder = useSpeechRecorder(TURN_SECONDS);
  const [readAloud, setReadAloud] = useState(true);
  const query = useDiscussion(discussionId);

  const onUpdated = (updated: Discussion, before = 0) => {
    queryClient.setQueryData(['discussion', discussionId], updated);
    void queryClient.invalidateQueries({ queryKey: ['discussions', 'list'] });
    const said = updated.lines.slice(before).filter((l) => l.speaker !== STUDENT);
    if (readAloud && said.length) speakAll(said.map((l) => l.text));
  };

  const turn = useMutation({
    mutationFn: (transcript: string) => takeTurn(discussionId, transcript, transcript ? recorder.elapsed : undefined),
    onMutate: () => stopSpeaking(),
    onSuccess: (updated) => {
      onUpdated(updated, query.data?.lines.length ?? 0);
      recorder.reset();
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  const finish = useMutation({
    mutationFn: () => finishDiscussion(discussionId),
    onMutate: () => stopSpeaking(),
    onSuccess: (updated) => {
      onUpdated(updated, updated.lines.length);
      scrollAppToTop();
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  if (query.isPending) return <LoadingBlock label="Joining the discussion..." />;
  if (query.isError || !query.data)
    return <ErrorState message={errorMessage(query.error) || 'Discussion not found.'} />;
  const discussion = query.data;

  if (discussion.status === 'completed') {
    return (
      <div className="mx-auto w-full max-w-3xl">
        <BackLink to={BACK} label="Interview prep" />
        <DiscussionReport discussion={discussion} />
      </div>
    );
  }

  const turnsLeft = discussion.max_turns - discussion.student_turns;
  const spoken = recorder.transcript.trim();
  const busy = turn.isPending || finish.isPending;
  const hasSpoken = discussion.student_turns > 0;

  return (
    <div className="mx-auto w-full max-w-6xl">
      <BackLink to={BACK} label="Interview prep" />
      <Card className="mb-3">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="text-xs font-semibold tracking-wide text-fg-muted uppercase">Group discussion</p>
            <h1 className="mt-0.5 font-display text-lg font-semibold break-words text-fg">{discussion.topic}</h1>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone={turnsLeft > 0 ? 'info' : 'warning'}>
              {turnsLeft} of {discussion.max_turns} turns left
            </Badge>
            <Button
              variant="ghost"
              size="sm"
              className="min-h-11"
              aria-pressed={readAloud}
              onClick={() => {
                if (readAloud) stopSpeaking();
                setReadAloud(!readAloud);
              }}
            >
              {readAloud ? <Volume2 className="size-4" aria-hidden /> : <VolumeX className="size-4" aria-hidden />}
              {readAloud ? 'Reading aloud' : 'Muted'}
            </Button>
          </div>
        </div>
      </Card>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,1fr)_24rem]">
        <Card className="max-h-[55dvh] overflow-y-auto lg:max-h-[70dvh]">
          <Transcript lines={discussion.lines} participants={discussion.participants} />
          {turn.isPending && <p className="mt-3 text-center text-xs text-fg-subtle">The others are responding...</p>}
        </Card>

        <div className="space-y-4">
          <Card>
            {turnsLeft > 0 ? (
              <SpeechRecorderPanel recorder={recorder} maxSeconds={TURN_SECONDS} label="Your turn" disabled={busy} />
            ) : (
              <p className="text-sm text-fg-muted">
                You have used all your turns. End the discussion to see your feedback.
              </p>
            )}
            <div className="mt-4 flex flex-col gap-2">
              {turnsLeft > 0 && (
                <Button
                  block
                  disabled={spoken.length < 3 || recorder.busy || busy}
                  loading={turn.isPending && Boolean(spoken)}
                  onClick={() => turn.mutate(spoken)}
                >
                  Say this
                </Button>
              )}
              <Button
                block
                variant="secondary"
                disabled={busy || recorder.busy}
                loading={turn.isPending && !spoken}
                onClick={() => turn.mutate('')}
              >
                <Hand className="size-4" aria-hidden /> Let the others speak
              </Button>
            </div>
          </Card>
          <Button
            block
            variant="secondary"
            disabled={!hasSpoken || busy}
            loading={finish.isPending}
            onClick={() => finish.mutate()}
          >
            <Flag className="size-4" aria-hidden /> End and get feedback
          </Button>
          {!hasSpoken && <p className="text-center text-xs text-fg-subtle">Speak at least once to get feedback.</p>}
        </div>
      </div>
    </div>
  );
}
