import { CheckCircle2, CircleDashed, CircleMinus, XCircle } from 'lucide-react';

import { cn } from '../../../lib/cn';
import type { Evaluation, QuestionView, Verdict } from '../types';

export const VERDICT: Record<Verdict, { label: string; tone: string; Icon: typeof CheckCircle2 }> = {
  correct: { label: 'Correct', tone: 'border-success/30 bg-success-soft text-success', Icon: CheckCircle2 },
  partly: { label: 'Partly right', tone: 'border-warning/30 bg-warning-soft text-warning', Icon: CircleMinus },
  wrong: { label: 'Wrong', tone: 'border-danger/30 bg-danger-soft text-danger', Icon: XCircle },
  unanswered: { label: 'Not answered', tone: 'border-border bg-surface-2 text-fg-muted', Icon: CircleDashed },
};

export type CorrectAnswer = {
  explanation?: string;
  options?: string[];
  blanks?: Record<string, string[]>;
  matching?: Record<string, string>;
  text?: string;
};

/** The answer key in words, using the question's own option texts. */
function describe(question: QuestionView, key: CorrectAnswer): string[] {
  const optionText = (k: string, list = question.options) => {
    const hit = list.find((o) => o.key === k);
    return hit ? (question.type === 'SELECT_IN_PASSAGE' ? hit.text : `${k}. ${hit.text}`) : k;
  };
  if (key.options?.length) return key.options.map((k) => optionText(k));
  if (key.blanks) {
    return Object.entries(key.blanks).map(([id, values]) => {
      const own = question.blanks.find((b) => b.blank_id === id)?.options ?? [];
      const shown = own.length || question.options.length ? values.map((v) => optionText(v, own.length ? own : question.options)) : values;
      return `Blank ${id.slice(1)}: ${shown.filter(Boolean).join(' / ')}`;
    });
  }
  if (key.matching) {
    return Object.entries(key.matching).map(([l, r]) => {
      const left = question.left_items.find((i) => i.key === l)?.text ?? l;
      const right = question.right_items.find((i) => i.key === r)?.text ?? r;
      return `${left} -> ${right}`;
    });
  }
  if (key.text) return [key.text];
  return [];
}

/** Score, verdict and the reason behind it - shown after practice answers and in test results. */
export function EvaluationPanel({
  question,
  result,
  correctAnswer,
}: {
  question: QuestionView;
  result: Evaluation;
  correctAnswer?: CorrectAnswer | null;
}) {
  const verdict = VERDICT[result.verdict];
  const lines = correctAnswer ? describe(question, correctAnswer) : [];
  return (
    <section aria-live="polite" className={cn('space-y-3 rounded-2xl border p-4', verdict.tone)}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="flex items-center gap-2 text-base font-semibold">
          <verdict.Icon className="size-5" aria-hidden /> {verdict.label}
        </p>
        <p className="font-display text-lg font-semibold tabular-nums">
          {result.score} / {result.max_score}
        </p>
      </div>
      {result.reason && <p className="text-sm text-fg">{result.reason}</p>}
      {lines.length > 0 && result.verdict !== 'correct' && (
        <div className="rounded-xl bg-surface/70 p-3 text-sm text-fg">
          <p className="mb-1 font-semibold">{question.type === 'READ_ALOUD' || question.type === 'REPEAT_SENTENCE' ? 'Expected' : 'Correct answer'}</p>
          <ul className="space-y-0.5">
            {lines.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </div>
      )}
      {correctAnswer?.explanation && (
        <div className="rounded-xl bg-surface/70 p-3 text-sm text-fg">
          <p className="mb-1 font-semibold">{result.scored_by === 'rules' ? 'Why' : 'Model answer'}</p>
          <p className="whitespace-pre-line">{correctAnswer.explanation}</p>
        </div>
      )}
      {result.scored_by === 'offline' && (
        <p className="text-xs text-fg-muted">Scored with the offline checker because the AI examiner was unavailable.</p>
      )}
    </section>
  );
}
