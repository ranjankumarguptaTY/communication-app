import { RotateCcw } from 'lucide-react';

import { cn } from '../../../lib/cn';
import type { AnswerProps } from './ChoiceAnswers';

/** Which shuffled piece (by position) each answer text came from; repeats map to separate pieces. */
function placedIndexes(pieces: string[], order: string[]): number[] {
  const used = new Set<number>();
  const out: number[] = [];
  for (const text of order) {
    const i = pieces.findIndex((p, j) => p === text && !used.has(j));
    if (i >= 0) {
      used.add(i);
      out.push(i);
    }
  }
  return out;
}

const PIECE =
  'min-h-11 rounded-xl border px-3.5 py-2 text-left text-sm break-words transition ' +
  'focus-visible:outline-2 focus-visible:outline-ring disabled:opacity-60';

/**
 * Jumbled sentences: tap the pieces in order to build the answer; tap a placed
 * piece to send it back. Only texts are sent, so nothing reveals the right order.
 */
export function OrderAnswer({ question, answer, onChange, disabled }: AnswerProps) {
  const pieces = question.pieces;
  const placed = placedIndexes(pieces, answer.order ?? []);
  const left = pieces.map((_, i) => i).filter((i) => !placed.includes(i));
  const save = (next: number[]) => onChange({ order: next.map((i) => pieces[i] ?? '') });

  return (
    <div className="space-y-4">
      <div>
        <div className="mb-1.5 flex items-center justify-between gap-2">
          <p className="text-sm font-medium text-fg" id={`order-${question.id}`}>
            Your answer
          </p>
          {placed.length > 0 && (
            <button
              type="button"
              disabled={disabled}
              onClick={() => save([])}
              className="inline-flex min-h-11 items-center gap-1.5 px-2 text-sm text-fg-muted hover:text-fg"
            >
              <RotateCcw className="size-4" aria-hidden /> Start again
            </button>
          )}
        </div>
        <ol
          aria-labelledby={`order-${question.id}`}
          className="flex min-h-16 flex-wrap gap-2 rounded-xl border-2 border-dashed border-border bg-surface-2 p-3"
        >
          {placed.length === 0 && <li className="self-center text-sm text-fg-subtle">Tap the pieces below in the right order.</li>}
          {placed.map((i, position) => (
            <li key={i}>
              <button
                type="button"
                disabled={disabled}
                aria-label={`Position ${position + 1}: ${pieces[i]} (tap to remove)`}
                onClick={() => save(placed.filter((p) => p !== i))}
                className={cn(PIECE, 'border-primary bg-primary-soft text-primary-soft-fg')}
              >
                {pieces[i]}
              </button>
            </li>
          ))}
        </ol>
      </div>
      <div>
        <p className="mb-1.5 text-sm font-medium text-fg">Pieces</p>
        {left.length === 0 ? (
          <p className="text-sm text-fg-muted">All pieces are placed. Tap one above to move it back.</p>
        ) : (
          <ul className="flex flex-wrap gap-2">
            {left.map((i) => (
              <li key={i}>
                <button
                  type="button"
                  disabled={disabled}
                  onClick={() => save([...placed, i])}
                  className={cn(PIECE, 'border-border bg-surface text-fg hover:bg-surface-2')}
                >
                  {pieces[i]}
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
