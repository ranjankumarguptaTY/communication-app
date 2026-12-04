import { Fragment } from 'react';

import { cn } from '../../../lib/cn';
import { BANK_TYPES, BLANK_TOKEN, type Choice } from '../types';
import { ANSWER_INPUT, type AnswerProps } from './ChoiceAnswers';
import { Select } from '../../../components/ui/Select';

/**
 * Renders text with its `${blank}`s replaced by inputs: a text box for typed
 * blanks, a dropdown for choice blanks (own options or the shared bank).
 * Blank ids run b1, b2... in reading order across all the text given.
 */
export function BlanksAnswer({ question, answer, onChange, disabled }: AnswerProps) {
  const bank = BANK_TYPES.includes(question.type);
  const choice = bank || question.type === 'FILL_IN_THE_BLANKS';
  const isFlow = question.type === 'FLOW_CHART_COMPLETION';
  const typed = answer.blank_options ?? {};
  const picked = answer.blanks_options_set ?? {};
  const lines = isFlow ? question.steps : [question.question_description];
  // Blanks before each line, so numbering continues across flow-chart steps.
  const offsets = lines.map((_, i) => lines.slice(0, i).reduce((n, l) => n + l.split(BLANK_TOKEN).length - 1, 0));

  const optionsFor = (blankId: string): Choice[] =>
    bank ? question.options : (question.blanks.find((b) => b.blank_id === blankId)?.options ?? []);

  const control = (blankId: string, n: number) =>
    choice ? (
      <span key={blankId} className="mx-1 inline-block w-44 max-w-full align-middle">
        <Select
          label={`Blank ${n}`}
          hideLabel
          size="sm"
          disabled={disabled}
          placeholder={`(${n})`}
          value={picked[blankId]?.[0] ?? ''}
          onChange={(value) => onChange({ blanks_options_set: { ...picked, [blankId]: value ? [value] : [] } })}
          options={optionsFor(blankId).map((o) => ({ value: o.key, label: bank ? `${o.key}. ${o.text}` : o.text }))}
        />
      </span>
    ) : (
      <input
        key={blankId}
        aria-label={`Blank ${n}`}
        disabled={disabled}
        autoComplete="off"
        spellCheck={false}
        maxLength={200}
        placeholder={`(${n})`}
        className={cn(ANSWER_INPUT, 'mx-1 inline-block w-36 max-w-full align-middle')}
        value={typed[blankId] ?? ''}
        onChange={(event) => onChange({ blank_options: { ...typed, [blankId]: event.target.value } })}
      />
    );

  const renderLine = (text: string, offset: number) =>
    text.split(BLANK_TOKEN).map((part, i, parts) => {
      if (i === parts.length - 1) return <Fragment key={i}>{part}</Fragment>;
      const n = offset + i + 1;
      return (
        <Fragment key={i}>
          {part}
          {control(`b${n}`, n)}
        </Fragment>
      );
    });

  return (
    <div className="space-y-4">
      {bank && question.options.length > 0 && (
        <div className="rounded-xl bg-surface-2 p-3">
          <p className="mb-1.5 text-xs font-semibold tracking-wide text-fg-muted uppercase">
            {question.type === 'MULTIPLE_SENTENCE_ENDINGS' ? 'Endings' : 'Word bank'}
          </p>
          <ul className="flex flex-wrap gap-x-4 gap-y-1 text-sm text-fg">
            {question.options.map((o) => (
              <li key={o.key}>
                <strong>{o.key}.</strong> {o.text}
              </li>
            ))}
          </ul>
        </div>
      )}
      {isFlow ? (
        <ol className="space-y-2">
          {lines.map((step, i) => (
            <li key={i} className="rounded-xl border border-border px-4 py-3 text-sm leading-loose text-fg">
              {renderLine(step, offsets[i] ?? 0)}
            </li>
          ))}
        </ol>
      ) : (
        <p className="text-sm leading-[2.6] whitespace-pre-line text-fg">{renderLine(lines[0] ?? '', 0)}</p>
      )}
    </div>
  );
}
