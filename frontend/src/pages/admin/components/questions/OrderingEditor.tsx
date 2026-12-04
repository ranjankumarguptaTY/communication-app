import { ArrowDown, ArrowUp, Plus, Trash2 } from 'lucide-react';
import { useState } from 'react';

import { Button } from '../../../../components/ui/Button';
import { IconButton } from '../../../../components/ui/IconButton';
import { MAX_PIECES, MIN_PIECES } from '../../../../features/questions/types';
import type { FamilyEditorProps } from './editorTypes';
import { EDITOR_INPUT } from './OptionList';

/**
 * Jumbled sentences: the pieces in the correct order. Students get them
 * shuffled. Pieces can be single words or whole sentences.
 */
export function OrderingEditor({ form, patchSolution }: FamilyEditorProps) {
  const pieces = form.solution.pieces;
  const [sentence, setSentence] = useState('');
  const set = (next: string[]) => patchSolution({ pieces: next.slice(0, MAX_PIECES) });
  const move = (i: number, by: number) => {
    const next = [...pieces];
    const [item] = next.splice(i, 1);
    next.splice(i + by, 0, item ?? '');
    set(next);
  };
  const words = sentence.trim().split(/\s+/).filter(Boolean);

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-border bg-surface-2 p-3">
        <label htmlFor="jumble-source" className="text-sm font-medium text-fg">
          Quick start: type the correct sentence
        </label>
        <div className="mt-1.5 flex flex-col gap-2 sm:flex-row">
          <input
            id="jumble-source"
            className={EDITOR_INPUT}
            value={sentence}
            maxLength={1000}
            placeholder="She has been working here since 2020."
            onChange={(e) => setSentence(e.target.value)}
          />
          <Button
            variant="secondary"
            className="shrink-0"
            disabled={words.length < MIN_PIECES || words.length > MAX_PIECES}
            onClick={() => set(words)}
          >
            Split into words
          </Button>
        </div>
        <p className="mt-1.5 text-xs text-fg-subtle">
          Then join words that should move together (e.g. "has been working"), or type each piece below.
        </p>
      </div>

      <fieldset>
        <legend className="mb-1.5 text-sm font-medium text-fg">Pieces in the correct order</legend>
        <p className="mb-2 text-xs text-fg-subtle">
          {MIN_PIECES} to {MAX_PIECES} pieces: words, phrases or whole sentences. Students see them shuffled.
        </p>
        <ol className="space-y-2">
          {pieces.map((piece, i) => (
            <li key={i} className="flex items-center gap-1.5">
              <span className="w-6 shrink-0 text-right text-sm font-semibold text-fg-muted">{i + 1}.</span>
              <input
                className={EDITOR_INPUT}
                value={piece}
                maxLength={300}
                aria-label={`Piece ${i + 1}`}
                onChange={(e) => set(pieces.map((p, j) => (j === i ? e.target.value : p)))}
              />
              <IconButton icon={ArrowUp} label={`Move piece ${i + 1} up`} disabled={i === 0} onClick={() => move(i, -1)} />
              <IconButton icon={ArrowDown} label={`Move piece ${i + 1} down`} disabled={i === pieces.length - 1} onClick={() => move(i, 1)} />
              <IconButton icon={Trash2} label={`Remove piece ${i + 1}`} onClick={() => set(pieces.filter((_, j) => j !== i))} />
            </li>
          ))}
        </ol>
        <Button variant="ghost" size="sm" className="mt-2" disabled={pieces.length >= MAX_PIECES} onClick={() => set([...pieces, ''])}>
          <Plus className="size-4" aria-hidden /> Add piece
        </Button>
      </fieldset>

      {pieces.some((p) => p.trim()) && (
        <p className="rounded-xl bg-surface-2 p-3 text-sm text-fg">
          <span className="text-fg-muted">Correct answer: </span>
          {pieces.filter((p) => p.trim()).join(' ')}
        </p>
      )}
    </div>
  );
}
