import { cn } from '../../../lib/cn';
import type { Answer, QuestionView } from '../types';
import { Select } from '../../../components/ui/Select';

export interface AnswerProps {
  question: QuestionView;
  answer: Answer;
  onChange: (answer: Answer) => void;
  disabled?: boolean;
}

export const ANSWER_INPUT =
  'min-h-11 rounded-xl border border-border bg-surface px-3 text-sm text-fg outline-none ' +
  'focus:border-ring focus:ring-2 focus:ring-ring/25 disabled:opacity-60';

/** MCQ (one or several), True/False/Not given, reading comprehension. */
export function OptionsAnswer({ question, answer, onChange, disabled }: AnswerProps) {
  const chosen = answer.options ?? [];
  const multi = question.is_multi_answer;
  const limit = question.correct_option_limit;

  const toggle = (key: string) => {
    if (!multi) return onChange({ options: [key] });
    if (chosen.includes(key)) return onChange({ options: chosen.filter((k) => k !== key) });
    if (limit && chosen.length >= limit) return;
    onChange({ options: [...chosen, key] });
  };

  return (
    <fieldset disabled={disabled}>
      <legend className="sr-only">Choose your answer</legend>
      {multi && (
        <p className="mb-2 text-xs text-fg-muted">
          Choose all that apply{limit ? ` (up to ${limit})` : ''}.
        </p>
      )}
      <ul className="space-y-2">
        {question.options.map((option) => {
          const on = chosen.includes(option.key);
          return (
            <li key={option.key}>
              <label
                className={cn(
                  'flex min-h-12 cursor-pointer items-start gap-3 rounded-xl border px-4 py-3 text-sm transition',
                  on ? 'border-primary bg-primary-soft text-fg' : 'border-border hover:bg-surface-2',
                )}
              >
                <input
                  type={multi ? 'checkbox' : 'radio'}
                  name={`q-${question.id}`}
                  className="mt-0.5 size-4 shrink-0 accent-primary"
                  checked={on}
                  onChange={() => toggle(option.key)}
                />
                <span className="font-semibold text-fg-muted">{option.key}.</span>
                <span className="break-words">{option.text}</span>
              </label>
            </li>
          );
        })}
      </ul>
    </fieldset>
  );
}

/** Select in passage: the passage is its sentences; tap the right one. */
export function SentencePickAnswer({ question, answer, onChange, disabled }: AnswerProps) {
  const chosen = answer.options?.[0];
  return (
    <div className="rounded-xl border border-border bg-surface-2 p-4 text-sm leading-loose text-fg">
      {question.options.map((sentence) => (
        <button
          key={sentence.key}
          type="button"
          disabled={disabled}
          aria-pressed={chosen === sentence.key}
          onClick={() => onChange({ options: [sentence.key] })}
          className={cn(
            'mr-1 inline rounded-md px-1 py-0.5 text-left transition',
            chosen === sentence.key ? 'bg-primary text-fg-on-primary' : 'hover:bg-primary-soft',
          )}
        >
          {sentence.text}
        </button>
      ))}
    </div>
  );
}

/** Matching: pick the right-hand answer for every left-hand item. */
export function MatchingAnswer({ question, answer, onChange, disabled }: AnswerProps) {
  const matching = answer.matching ?? {};
  return (
    <div className="space-y-3">
      <ul className="space-y-1 rounded-xl bg-surface-2 p-3 text-sm">
        {question.right_column_label && (
          <li className="text-xs font-semibold tracking-wide text-fg-muted uppercase">{question.right_column_label}</li>
        )}
        {question.right_items.map((item) => (
          <li key={item.key} className="text-fg">
            <strong className="mr-1.5">{item.key}.</strong>
            {item.text}
          </li>
        ))}
      </ul>
      {question.left_column_label && (
        <p className="text-xs font-semibold tracking-wide text-fg-muted uppercase">{question.left_column_label}</p>
      )}
      <ul className="space-y-2">
        {question.left_items.map((item) => (
          <li key={item.key} className="grid grid-cols-1 items-center gap-2 sm:grid-cols-[minmax(0,1fr)_14rem]">
            <span className="text-sm text-fg">
              <strong className="mr-1.5">{item.key}.</strong>
              {item.text}
            </span>
            <Select
              label={`Answer for ${item.key}`}
              hideLabel
              disabled={disabled}
              value={matching[item.key] ?? ''}
              onChange={(value) => onChange({ matching: { ...matching, [item.key]: value } })}
              options={question.right_items.map((r) => ({ value: r.key, label: `${r.key}. ${r.text}` }))}
            />
          </li>
        ))}
      </ul>
    </div>
  );
}
