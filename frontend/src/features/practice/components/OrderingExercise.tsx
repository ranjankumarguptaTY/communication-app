import { RotateCcw } from 'lucide-react';
import { useEffect, useState } from 'react';

import { Button } from '../../../components/ui/Button';
import { cn } from '../../../lib/cn';
import type { ExercisePartProps } from './ExerciseRunner';
import { SubmitBar } from './ExerciseRunner';

/**
 * Tap-to-build sentence. Tapping is used rather than drag-and-drop because it
 * works identically with a mouse, a touchscreen and a keyboard.
 */
export function OrderingExercise({ exercise, submitting, onSubmit }: ExercisePartProps) {
  const tokens = exercise.data.tokens ?? [];
  const [picked, setPicked] = useState<number[]>([]);

  useEffect(() => setPicked([]), [exercise.id]);

  const remaining = tokens.map((_, index) => index).filter((index) => !picked.includes(index));
  const sentence = picked.map((index) => tokens[index] ?? '').join(' ');

  return (
    <div>
      <p className="text-sm text-fg-muted">
        Tap the words in order to build a correct sentence.
      </p>

      <div
        aria-live="polite"
        className="mt-4 min-h-24 rounded-2xl border border-border bg-surface-2 p-4"
      >
        {picked.length === 0 ? (
          <p className="text-sm text-fg-subtle">Your sentence will appear here.</p>
        ) : (
          <div className="flex flex-wrap gap-2">
            {picked.map((tokenIndex, position) => (
              <button
                key={`${tokenIndex}-${position}`}
                type="button"
                disabled={submitting}
                onClick={() => setPicked((current) => current.filter((_, i) => i !== position))}
                className="rounded-lg bg-primary px-3 py-2 text-sm font-medium text-fg-on-primary"
              >
                {tokens[tokenIndex]}
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="mt-4 flex flex-wrap gap-2">
        {remaining.map((tokenIndex) => (
          <button
            key={tokenIndex}
            type="button"
            disabled={submitting}
            onClick={() => setPicked((current) => [...current, tokenIndex])}
            className={cn(
              'rounded-lg border border-border bg-surface px-3 py-2 text-sm text-fg transition',
              'hover:border-primary hover:text-primary disabled:opacity-50',
            )}
          >
            {tokens[tokenIndex]}
          </button>
        ))}
        {remaining.length === 0 && <p className="text-sm text-fg-subtle">All words used.</p>}
      </div>

      {picked.length > 0 && (
        <Button variant="ghost" size="sm" className="mt-4" onClick={() => setPicked([])} disabled={submitting}>
          <RotateCcw className="size-3.5" aria-hidden /> Clear
        </Button>
      )}

      <SubmitBar
        disabled={remaining.length > 0 || submitting}
        submitting={submitting}
        hint={remaining.length > 0 ? `${remaining.length} word(s) left` : sentence}
        onSubmit={() =>
          onSubmit({ exercise_id: exercise.id, arrangement: picked.map((index) => tokens[index] ?? '') })
        }
      />
    </div>
  );
}
