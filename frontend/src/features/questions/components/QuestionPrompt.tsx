import { useEffect, useState } from 'react';

import { Badge } from '../../../components/ui/Badge';
import { formatClock } from '../../../lib/format';
import { isBlankType, isSpokenType, type QuestionView } from '../types';
import { AudioPrompt } from './OpenAnswer';

/** Reading passage; for passage recall it hides after `viewSeconds`. */
function PassagePanel({ passage, viewSeconds }: { passage: NonNullable<QuestionView['passage']>; viewSeconds: number | null }) {
  const [left, setLeft] = useState(viewSeconds ?? 0);
  useEffect(() => {
    if (!viewSeconds) return;
    const id = window.setInterval(() => setLeft((s) => Math.max(0, s - 1)), 1000);
    return () => window.clearInterval(id);
  }, [viewSeconds]);

  if (viewSeconds && left === 0) {
    return (
      <p className="rounded-xl bg-surface-2 px-4 py-3 text-sm text-fg-muted">
        The passage is hidden now. Write what you remember.
      </p>
    );
  }
  return (
    <section className="max-h-[50dvh] overflow-y-auto rounded-xl border border-border bg-surface-2 p-4">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        {passage.title && <h3 className="text-sm font-semibold text-fg">{passage.title}</h3>}
        {viewSeconds ? <Badge tone="warning">Hides in {formatClock(left)}</Badge> : null}
      </div>
      {passage.image_urls.map((url) => (
        <img key={url} src={url} alt="" className="mb-3 max-h-64 w-auto max-w-full rounded-lg" />
      ))}
      <p className="text-sm leading-relaxed whitespace-pre-line text-fg">{passage.text}</p>
    </section>
  );
}

/**
 * The question itself: title, text (blank types render their text inside the
 * answer instead), instructions, images and any reading passage.
 */
export function QuestionPrompt({ question }: { question: QuestionView }) {
  const textInAnswer = isBlankType(question.type) || question.type === 'READ_ALOUD';
  return (
    <div className="space-y-4">
      <div>
        <div className="mb-2 flex flex-wrap items-center gap-1.5">
          <Badge tone="info">{question.type_label}</Badge>
          <Badge>
            {question.marks} mark{question.marks === 1 ? '' : 's'}
          </Badge>
        </div>
        <h2 className="text-lg font-semibold break-words text-fg">{question.question_title}</h2>
        {question.instructions && <p className="mt-1 text-sm text-fg-muted">{question.instructions}</p>}
        {!textInAnswer && question.question_description && (
          <p className="mt-3 text-sm leading-relaxed whitespace-pre-line text-fg">{question.question_description}</p>
        )}
      </div>
      {question.image_urls.map((url) => (
        <img key={url} src={url} alt="" className="max-h-80 w-auto max-w-full rounded-xl border border-border" />
      ))}
      {/* Spoken answers play their own clip next to the recorder. */}
      {question.audio_url && !isSpokenType(question.type) && <AudioPrompt src={question.audio_url} limit={question.replay_limit} />}
      {question.passage && <PassagePanel passage={question.passage} viewSeconds={question.passage_view_time} />}
    </div>
  );
}
