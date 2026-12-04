import { Plus, Trash2 } from 'lucide-react';
import { useState } from 'react';

import { Button } from '../../../../components/ui/Button';
import { IconButton } from '../../../../components/ui/IconButton';
import { cn } from '../../../../lib/cn';

export const EDITOR_INPUT =
  'min-h-11 w-full rounded-xl border border-border bg-surface px-3 text-sm text-fg outline-none ' +
  'focus:border-ring focus:ring-2 focus:ring-ring/25';

/** Options are stored as `{A: text, B: text}`; keys are re-lettered in order. */
export function toEntries(options: Record<string, string> | null | undefined): string[] {
  return Object.values(options ?? {});
}

export function fromEntries(texts: string[], keys: string[]): Record<string, string> {
  return Object.fromEntries(texts.map((text, i) => [keys[i] ?? String(i), text]));
}

/**
 * An ordered list of choices, each optionally marked correct (radio when one
 * answer, checkbox when several). Removing a choice re-letters the rest and
 * keeps the right answers pointing at the same text.
 */
export function OptionList({
  legend,
  keys,
  options,
  correct,
  onChange,
  multi = false,
  markCorrect = true,
  noun = 'option',
  multiline = false,
}: {
  legend: string;
  keys: string[];
  options: Record<string, string> | null | undefined;
  correct: string[];
  onChange: (options: Record<string, string>, correct: string[]) => void;
  multi?: boolean;
  markCorrect?: boolean;
  noun?: string;
  multiline?: boolean;
}) {
  const [justAdded, setJustAdded] = useState(false);
  const texts = toEntries(options);
  const currentKeys = Object.keys(options ?? {});
  const correctIndexes = correct.map((key) => currentKeys.indexOf(key)).filter((i) => i >= 0);

  const emit = (nextTexts: string[], nextCorrect: number[]) =>
    onChange(
      fromEntries(nextTexts, keys),
      nextCorrect.filter((i) => i < nextTexts.length).map((i) => keys[i] ?? String(i)),
    );

  const toggle = (index: number) => {
    if (!multi) return emit(texts, [index]);
    emit(texts, correctIndexes.includes(index) ? correctIndexes.filter((i) => i !== index) : [...correctIndexes, index]);
  };

  const remove = (index: number) =>
    emit(
      texts.filter((_, i) => i !== index),
      correctIndexes.filter((i) => i !== index).map((i) => (i > index ? i - 1 : i)),
    );

  return (
    <fieldset>
      <legend className="mb-1.5 text-sm font-medium text-fg">{legend}</legend>
      {markCorrect && (
        <p className="mb-2 text-xs text-fg-subtle">
          Mark the correct {noun}
          {multi ? 's' : ''}.
        </p>
      )}
      <ol className="space-y-2">
        {texts.map((text, index) => {
          const key = keys[index] ?? String(index);
          const on = correctIndexes.includes(index);
          const label = `${noun} ${key}`;
          const focus = justAdded && index === texts.length - 1;
          return (
            <li key={key} className="flex items-start gap-2">
              {markCorrect ? (
                <label
                  className={cn(
                    'grid size-11 shrink-0 cursor-pointer place-items-center rounded-xl border text-sm font-semibold transition',
                    on ? 'border-success bg-success-soft text-success' : 'border-border text-fg-muted',
                  )}
                  title={on ? 'Correct' : 'Mark as correct'}
                >
                  <input
                    type={multi ? 'checkbox' : 'radio'}
                    className="sr-only"
                    checked={on}
                    aria-label={`${label} is correct`}
                    onChange={() => toggle(index)}
                  />
                  {key}
                </label>
              ) : (
                <span className="grid size-11 shrink-0 place-items-center text-sm font-semibold text-fg-muted">
                  {key}
                </span>
              )}
              {multiline ? (
                <textarea
                  className={cn(EDITOR_INPUT, 'min-h-16 py-2.5 leading-relaxed')}
                  aria-label={label}
                  autoFocus={focus}
                  value={text}
                  maxLength={1000}
                  onChange={(event) => emit(texts.map((t, i) => (i === index ? event.target.value : t)), correctIndexes)}
                />
              ) : (
                <input
                  className={EDITOR_INPUT}
                  aria-label={label}
                  autoFocus={focus}
                  value={text}
                  maxLength={1000}
                  onChange={(event) => emit(texts.map((t, i) => (i === index ? event.target.value : t)), correctIndexes)}
                />
              )}
              <IconButton icon={Trash2} label={`Remove ${label}`} tone="danger" onClick={() => remove(index)} />
            </li>
          );
        })}
      </ol>
      {texts.length < keys.length && (
        <Button type="button" variant="secondary" size="sm" className="mt-2" onClick={() => {
            setJustAdded(true);
            emit([...texts, ''], correctIndexes);
          }}>
          <Plus className="size-4" aria-hidden /> Add {noun}
        </Button>
      )}
    </fieldset>
  );
}

/** Comma- or newline-separated text <-> a clean string list. */
export function splitList(raw: string): string[] {
  return raw
    .split(/[\n,]/)
    .map((part) => part.trim())
    .filter(Boolean);
}
