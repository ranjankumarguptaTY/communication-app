import { Volume2 } from 'lucide-react';
import { useEffect, useState } from 'react';

import { Button } from '../../../components/ui/Button';
import { Textarea } from '../../../components/ui/Field';
import { speak } from '../../speech/speak';
import { SpeechRecorderPanel } from '../../speech/SpeechRecorderPanel';
import { useSpeechRecorder } from '../../speech/useSpeechRecorder';
import type { ExercisePartProps } from './ExerciseRunner';
import { SubmitBar } from './ExerciseRunner';

const WRITTEN_MODULES = new Set(['essay_writing', 'email_writing']);

function countWords(text: string): number {
  return text.trim() ? text.trim().split(/\s+/).length : 0;
}

export function OpenResponseExercise({ exercise, submitting, onSubmit }: ExercisePartProps) {
  const written = WRITTEN_MODULES.has(exercise.module);
  const seconds = exercise.data.seconds ?? 90;
  const recorder = useSpeechRecorder(seconds);
  const [text, setText] = useState('');
  const [storyPlayed, setStoryPlayed] = useState(false);

  const isRetelling = exercise.module === 'story_retelling';
  const story = exercise.data.story ?? '';
  const minWords = exercise.data.min_words ?? 0;

  useEffect(() => {
    setText('');
    setStoryPlayed(false);
    recorder.reset();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [exercise.id]);

  const answer = written ? text : recorder.transcript;
  const words = countWords(answer);
  const canSubmit = words >= Math.max(5, minWords) && !recorder.recording;

  return (
    <div>
      <div className="rounded-2xl border border-border bg-surface-2 p-5 sm:p-6">
        {exercise.data.scenario && (
          <p className="mb-3 text-sm text-fg-subtle">
            <span className="font-medium text-fg-muted">Scenario:</span> {exercise.data.scenario}
          </p>
        )}
        {isRetelling ? (
          <>
            <h3 className="font-display text-lg font-semibold text-fg">{exercise.data.title}</h3>
            <p className="mt-2 text-sm text-fg-muted">
              Listen to the story, then retell it in your own words. The text stays hidden until you
              have played it.
            </p>
            <Button
              variant="secondary"
              className="mt-4"
              onClick={() => {
                speak(story);
                setStoryPlayed(true);
              }}
              disabled={recorder.recording}
            >
              <Volume2 className="size-4" aria-hidden />
              {storyPlayed ? 'Play again' : 'Play the story'}
            </Button>
          </>
        ) : (
          <p className="font-display text-lg leading-relaxed text-fg">{exercise.data.prompt}</p>
        )}
      </div>

      <div className="mt-6">
        {written ? (
          <Textarea
            label="Your response"
            value={text}
            onChange={(event) => setText(event.target.value)}
            disabled={submitting}
            maxLength={12000}
            className="min-h-64"
            placeholder={
              exercise.module === 'email_writing'
                ? 'Subject: …\n\nDear …,'
                : 'Write your response here…'
            }
            hint={`${words} word${words === 1 ? '' : 's'}${minWords ? ` · aim for at least ${minWords}` : ''}`}
          />
        ) : (
          <SpeechRecorderPanel
            recorder={recorder}
            maxSeconds={seconds}
            label="What you said"
            disabled={submitting}
          />
        )}
      </div>

      <SubmitBar
        disabled={!canSubmit || submitting}
        submitting={submitting}
        hint={
          canSubmit
            ? 'AI will score this against the rubric — it can take a few seconds.'
            : `Write or speak at least ${Math.max(5, minWords)} words.`
        }
        onSubmit={() =>
          onSubmit({
            exercise_id: exercise.id,
            ...(written
              ? { text: answer.trim() }
              : { transcript: answer.trim(), duration_seconds: Math.max(0.5, recorder.elapsed) }),
          })
        }
      />
    </div>
  );
}
