import { Volume2 } from 'lucide-react';
import { useEffect, useState } from 'react';

import { Button } from '../../../components/ui/Button';
import { useSpeechRecorder } from '../../speech/useSpeechRecorder';
import { SpeechRecorderPanel } from '../../speech/SpeechRecorderPanel';
import { speak } from '../../speech/speak';
import type { ExercisePartProps } from './ExerciseRunner';
import { SubmitBar } from './ExerciseRunner';

/** Sentence Repeating hides the text until it has been played once. */
export function SpeechExercise({ exercise, submitting, onSubmit }: ExercisePartProps) {
  const hideText = exercise.module === 'sentence_repeating';
  const [played, setPlayed] = useState(false);
  const recorder = useSpeechRecorder(90);
  const target = exercise.data.text ?? '';

  useEffect(() => {
    setPlayed(false);
    recorder.reset();
    // Re-arm for each new exercise; recorder identity is stable per mount.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [exercise.id]);

  const canSubmit = recorder.transcript.trim().length > 0 && !recorder.recording;

  return (
    <div>
      <div className="rounded-2xl border border-border bg-surface-2 p-5 text-center sm:p-8">
        {hideText && !played ? (
          <p className="text-sm text-fg-muted">
            Listen to the sentence once, then repeat it from memory.
          </p>
        ) : (
          <p className="font-display text-xl leading-relaxed text-fg sm:text-2xl">{target}</p>
        )}
        <Button
          variant="secondary"
          className="mt-5"
          onClick={() => {
            speak(target);
            setPlayed(true);
          }}
          disabled={recorder.recording}
        >
          <Volume2 className="size-4" aria-hidden />
          {played ? 'Play again' : 'Play the sentence'}
        </Button>
      </div>

      <div className="mt-6">
        <SpeechRecorderPanel recorder={recorder} maxSeconds={90} label="What you said" disabled={submitting} />
      </div>

      <SubmitBar
        disabled={!canSubmit || submitting}
        submitting={submitting}
        hint={recorder.recording ? 'Stop recording to submit.' : 'Your audio stays in your browser; only the text is scored.'}
        onSubmit={() =>
          onSubmit({
            exercise_id: exercise.id,
            transcript: recorder.transcript.trim(),
            duration_seconds: Math.max(0.5, recorder.elapsed),
          })
        }
      />
    </div>
  );
}
