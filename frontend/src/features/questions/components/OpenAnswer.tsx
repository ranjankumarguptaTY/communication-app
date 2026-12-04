import { Volume2 } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';

import { Textarea } from '../../../components/ui/Field';
import { SpeechRecorderPanel } from '../../speech/SpeechRecorderPanel';
import { useSpeechRecorder } from '../../speech/useSpeechRecorder';
import type { AnswerProps } from './ChoiceAnswers';

const words = (text: string) => text.trim().split(/\s+/).filter(Boolean).length;

/** Essays, emails, descriptive answers and passage recall. */
export function WrittenAnswer({ question, answer, onChange, disabled }: AnswerProps) {
  const text = answer.answer ?? '';
  const count = words(text);
  const over = question.max_words != null && count > question.max_words;
  return (
    <div>
      <Textarea
        label="Your answer"
        rows={10}
        maxLength={20000}
        disabled={disabled}
        value={text}
        onChange={(event) => onChange({ answer: event.target.value })}
      />
      <p className={over ? 'mt-1 text-xs text-warning' : 'mt-1 text-xs text-fg-subtle'} aria-live="polite">
        {count} word{count === 1 ? '' : 's'}
        {question.max_words ? ` of ${question.max_words}` : ''}
      </p>
    </div>
  );
}

/** Audio prompt with an optional replay limit. */
export function AudioPrompt({ src, limit }: { src: string; limit: number | null }) {
  const [plays, setPlays] = useState(0);
  const ref = useRef<HTMLAudioElement>(null);
  const left = limit == null ? null : Math.max(0, limit + 1 - plays);
  return (
    <div className="flex flex-col gap-2 rounded-xl bg-surface-2 p-3 sm:flex-row sm:items-center">
      <Volume2 className="size-5 shrink-0 text-fg-subtle" aria-hidden />
      <audio
        ref={ref}
        controls={left !== 0}
        controlsList="nodownload noplaybackrate"
        src={src}
        className="h-11 w-full"
        onPlay={() => setPlays((p) => p + 1)}
        onSeeking={() => {
          if (limit != null && ref.current)
            ref.current.currentTime = Math.min(ref.current.currentTime, ref.current.duration);
        }}
      />
      {left != null && (
        <p className="shrink-0 text-xs text-fg-muted">
          {left === 0 ? 'No plays left' : `${left} play${left === 1 ? '' : 's'} left`}
        </p>
      )}
    </div>
  );
}

/**
 * Spoken answers: the browser shows the words live, then Whisper on the server
 * replaces them with its own transcript (the saved answer follows). Only the
 * text is scored. Read aloud shows the text to read.
 */
export function SpokenAnswer({ question, answer, onChange, disabled }: AnswerProps) {
  const recorder = useSpeechRecorder(question.speaking_time ?? undefined);
  const onChangeRef = useRef(onChange);
  useEffect(() => {
    onChangeRef.current = onChange;
  }, [onChange]);

  // Seed the recorder with a saved answer once; afterwards the recorder leads.
  const seeded = useRef(false);
  useEffect(() => {
    if (seeded.current) return;
    seeded.current = true;
    if (answer.transcript) recorder.setTranscript(answer.transcript);
  }, [answer.transcript, recorder]);

  // The first run would report the recorder's empty start over the saved answer.
  const firstReport = useRef(true);
  const { transcript, elapsed, recording } = recorder;
  useEffect(() => {
    if (firstReport.current) {
      firstReport.current = false;
      return;
    }
    if (recording) return;
    onChangeRef.current({ transcript, duration_seconds: elapsed || undefined });
  }, [transcript, elapsed, recording]);

  return (
    <div className="space-y-4">
      {question.audio_url && <AudioPrompt src={question.audio_url} limit={question.replay_limit} />}
      {question.type === 'READ_ALOUD' && (
        <blockquote className="rounded-xl border-l-4 border-primary bg-surface-2 px-4 py-3 text-base leading-relaxed text-fg">
          {question.question_description}
        </blockquote>
      )}
      {question.preparation_time ? (
        <p className="text-xs text-fg-muted">Take about {question.preparation_time} seconds to prepare, then record.</p>
      ) : null}
      <SpeechRecorderPanel recorder={recorder} maxSeconds={question.speaking_time ?? undefined} disabled={disabled} />
    </div>
  );
}
