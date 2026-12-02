import { Check, Sparkles, X } from 'lucide-react';

import { Badge } from '../../../components/ui/Badge';
import { ProgressBar } from '../../../components/ui/ProgressBar';
import { cn } from '../../../lib/cn';
import { DIMENSION_LABELS } from '../../catalog/staticModules';
import type { Attempt } from '../types';

function toneFor(score: number) {
  if (score >= 80) return 'success' as const;
  if (score >= 55) return 'warning' as const;
  return 'danger' as const;
}

export function FeedbackPanel({ attempt }: { attempt: Attempt }) {
  const { feedback, score, dimensions } = attempt;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-border bg-surface-2 p-5">
        <div>
          <p className="text-xs text-fg-subtle">Your score</p>
          <p className="font-display text-4xl font-semibold text-fg tabular-nums">{score}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Badge tone={toneFor(score)}>{score >= 80 ? 'Strong' : score >= 55 ? 'Getting there' : 'Needs work'}</Badge>
          {feedback.scored_by === 'offline' && <Badge tone="warning">Offline scorer</Badge>}
          {feedback.words_per_minute != null && <Badge>{feedback.words_per_minute} wpm</Badge>}
        </div>
      </div>

      {Object.keys(dimensions).length > 0 && (
        <div className="grid gap-4 sm:grid-cols-2">
          {Object.entries(dimensions).map(([key, value]) => (
            <div key={key}>
              <ProgressBar
                label={DIMENSION_LABELS[key] ?? key}
                value={value}
                valueLabel={`${value}%`}
                tone={toneFor(value)}
              />
              {feedback.dimension_reasons?.[key] && (
                <p className="mt-1.5 text-xs text-fg-subtle">{feedback.dimension_reasons[key]}</p>
              )}
            </div>
          ))}
        </div>
      )}

      {feedback.summary && (
        <div className="rounded-2xl border border-border bg-surface p-5">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-fg">
            <Sparkles className="size-4 text-primary" aria-hidden /> Examiner's note
          </h3>
          <p className="mt-2 text-sm text-fg-muted">{feedback.summary}</p>
        </div>
      )}

      {(feedback.strengths?.length || feedback.improvements?.length) && (
        <div className="grid gap-4 sm:grid-cols-2">
          {feedback.strengths && feedback.strengths.length > 0 && (
            <div className="rounded-2xl border border-success/25 bg-success-soft p-4">
              <h3 className="text-sm font-semibold text-success">What worked</h3>
              <ul className="mt-2 space-y-1.5 text-sm text-fg-muted">
                {feedback.strengths.map((item) => (
                  <li key={item} className="flex gap-2">
                    <Check className="mt-0.5 size-3.5 shrink-0 text-success" aria-hidden />
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {feedback.improvements && feedback.improvements.length > 0 && (
            <div className="rounded-2xl border border-warning/25 bg-warning-soft p-4">
              <h3 className="text-sm font-semibold text-warning">Work on this next</h3>
              <ul className="mt-2 space-y-1.5 text-sm text-fg-muted">
                {feedback.improvements.map((item) => (
                  <li key={item} className="flex gap-2">
                    <span className="mt-1.5 size-1.5 shrink-0 rounded-full bg-warning" aria-hidden />
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {feedback.word_results && feedback.word_results.length > 0 && (
        <div className="rounded-2xl border border-border bg-surface p-5">
          <h3 className="text-sm font-semibold text-fg">Word by word</h3>
          <p className="mt-1 text-xs text-fg-subtle">
            Highlighted words were not detected in your recording.
          </p>
          <p className="mt-3 flex flex-wrap gap-x-1.5 gap-y-1 text-sm leading-relaxed">
            {feedback.word_results.map((word, index) => (
              <span
                key={`${word.word}-${index}`}
                className={cn(
                  'rounded px-1',
                  word.status === 'matched' ? 'text-fg' : 'bg-danger-soft text-danger line-through',
                )}
              >
                {word.word}
              </span>
            ))}
          </p>
        </div>
      )}

      {feedback.results && feedback.results.length > 0 && (
        <ol className="space-y-3">
          {feedback.results.map((row, index) => (
            <li
              key={row.id}
              className={cn(
                'rounded-2xl border p-4',
                row.correct ? 'border-success/25 bg-success-soft' : 'border-danger/25 bg-danger-soft',
              )}
            >
              <div className="flex items-start gap-2.5">
                {row.correct ? (
                  <Check className="mt-0.5 size-4 shrink-0 text-success" aria-hidden />
                ) : (
                  <X className="mt-0.5 size-4 shrink-0 text-danger" aria-hidden />
                )}
                <div className="min-w-0">
                  <p className="text-sm font-medium text-fg">
                    Question {index + 1} — {row.correct ? 'correct' : 'incorrect'}
                  </p>
                  <p className="mt-1 text-sm text-fg-muted">{row.explanation}</p>
                </div>
              </div>
            </li>
          ))}
        </ol>
      )}

      {feedback.correct_sentence && feedback.exact === false && (
        <div className="rounded-2xl border border-border bg-surface p-5">
          <h3 className="text-sm font-semibold text-fg">Correct sentence</h3>
          <p className="mt-2 text-sm text-fg-muted">{feedback.correct_sentence}</p>
        </div>
      )}

      {feedback.corrected_version && (
        <div className="rounded-2xl border border-border bg-surface p-5">
          <h3 className="text-sm font-semibold text-fg">An improved version</h3>
          <p className="mt-2 text-sm whitespace-pre-line text-fg-muted">{feedback.corrected_version}</p>
        </div>
      )}
    </div>
  );
}
