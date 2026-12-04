import { Plus, Trash2 } from 'lucide-react';

import { Button } from '../../../../components/ui/Button';
import { IconButton } from '../../../../components/ui/IconButton';
import { Select } from '../../../../components/ui/Select';
import {
  BANK_TYPES,
  BLANK_TOKEN,
  countBlanks,
  OPTION_KEYS,
  type BlankSolution,
} from '../../../../features/questions/types';
import type { FamilyEditorProps } from './editorTypes';
import { EDITOR_INPUT, OptionList, splitList } from './OptionList';

const blankId = (i: number) => `b${i + 1}`;

function blankAt(blanks: BlankSolution[], id: string): BlankSolution {
  return blanks.find((b) => b.blank_id === id) ?? { blank_id: id };
}

function setBlank(blanks: BlankSolution[], id: string, changes: Partial<BlankSolution>): BlankSolution[] {
  const others = blanks.filter((b) => b.blank_id !== id);
  return [...others, { ...blankAt(blanks, id), ...changes }].sort(
    (a, b) => Number(a.blank_id.slice(1)) - Number(b.blank_id.slice(1)),
  );
}

/** Steps of a flow chart; each step may hold `${blank}`. */
function StepsEditor({ form, patchSolution }: FamilyEditorProps) {
  const steps = form.solution.steps;
  return (
    <fieldset>
      <legend className="mb-1.5 text-sm font-medium text-fg">Flow chart steps</legend>
      <p className="mb-2 text-xs text-fg-subtle">Top to bottom. Put {BLANK_TOKEN} where a word is missing.</p>
      <ol className="space-y-2">
        {steps.map((step, i) => (
          <li key={i} className="flex items-center gap-2">
            <span className="w-6 shrink-0 text-center text-sm text-fg-muted">{i + 1}</span>
            <input
              className={EDITOR_INPUT}
              aria-label={`Step ${i + 1}`}
              value={step}
              maxLength={500}
              onChange={(event) => patchSolution({ steps: steps.map((s, j) => (j === i ? event.target.value : s)) })}
            />
            <IconButton icon={Trash2} label={`Remove step ${i + 1}`} tone="danger" onClick={() => patchSolution({ steps: steps.filter((_, j) => j !== i) })} />
          </li>
        ))}
      </ol>
      {steps.length < 20 && (
        <Button type="button" variant="secondary" size="sm" className="mt-2" onClick={() => patchSolution({ steps: [...steps, ''] })}>
          <Plus className="size-4" aria-hidden /> Add step
        </Button>
      )}
    </fieldset>
  );
}

/**
 * All blank types. Blanks are the `${blank}` placeholders in the question text
 * (or the flow-chart steps), numbered b1, b2... in reading order.
 *   typed - one typed answer each, plus accepted alternatives
 *   choice - FILL_IN_THE_BLANKS: options per blank
 *   word bank - one shared list; each blank picks its word from it
 */
export function BlanksEditor(props: FamilyEditorProps) {
  const { form, patchSolution } = props;
  const s = form.solution;
  const isFlow = form.type === 'FLOW_CHART_COMPLETION';
  const count = countBlanks(isFlow ? s.steps.join('\n') : form.question_description);
  const ids = Array.from({ length: count }, (_, i) => blankId(i));
  const bank = BANK_TYPES.includes(form.type);
  const typed = !bank && form.type !== 'FILL_IN_THE_BLANKS';
  const bankEntries = Object.entries(s.options ?? {});

  return (
    <div className="space-y-4">
      {isFlow && <StepsEditor {...props} />}
      {bank && (
        <OptionList
          legend={form.type === 'MULTIPLE_SENTENCE_ENDINGS' ? 'Sentence endings' : 'Word bank'}
          keys={OPTION_KEYS}
          markCorrect={false}
          noun={form.type === 'MULTIPLE_SENTENCE_ENDINGS' ? 'ending' : 'word'}
          options={s.options}
          correct={[]}
          onChange={(options) => patchSolution({ options })}
        />
      )}

      {count === 0 ? (
        <p className="rounded-xl bg-surface-2 px-4 py-3 text-sm text-fg-muted">
          Add {BLANK_TOKEN} to the {isFlow ? 'steps' : 'question text'} for each missing word; its answer appears here.
        </p>
      ) : (
        <fieldset className="space-y-3">
          <legend className="mb-1.5 text-sm font-medium text-fg">Answers ({count} blank{count === 1 ? '' : 's'})</legend>
          {ids.map((id, i) => {
            const blank = blankAt(s.blanks, id);
            return (
              <div key={id} className="rounded-xl border border-border p-3">
                <p className="mb-2 text-sm font-semibold text-fg">Blank {i + 1}</p>
                {typed && (
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    <input
                      className={EDITOR_INPUT}
                      aria-label={`Answer for blank ${i + 1}`}
                      placeholder="Answer"
                      maxLength={200}
                      value={blank.blank_answer ?? ''}
                      onChange={(event) => patchSolution({ blanks: setBlank(s.blanks, id, { blank_answer: event.target.value }) })}
                    />
                    <input
                      className={EDITOR_INPUT}
                      aria-label={`Other accepted answers for blank ${i + 1}`}
                      placeholder="Also accept (comma-separated)"
                      maxLength={1000}
                      defaultValue={(blank.alternate_answers ?? []).join(', ')}
                      onBlur={(event) =>
                        patchSolution({ blanks: setBlank(s.blanks, id, { alternate_answers: splitList(event.target.value).slice(0, 10) }) })
                      }
                    />
                  </div>
                )}
                {form.type === 'FILL_IN_THE_BLANKS' && (
                  <OptionList
                    legend="Options"
                    keys={OPTION_KEYS}
                    options={blank.options}
                    correct={blank.correct_options ?? []}
                    onChange={(options, correct) =>
                      patchSolution({ blanks: setBlank(s.blanks, id, { options, correct_options: correct }) })
                    }
                  />
                )}
                {bank && (
                  <Select
                    label={`Correct choice for blank ${i + 1}`}
                    hideLabel
                    placeholder="Choose the correct one..."
                    value={blank.correct_options?.[0] ?? ''}
                    onChange={(value) =>
                      patchSolution({ blanks: setBlank(s.blanks, id, { correct_options: value ? [value] : [] }) })
                    }
                    options={bankEntries.map(([key, text]) => ({ value: key, label: `${key}. ${text}` }))}
                  />
                )}
              </div>
            );
          })}
        </fieldset>
      )}
    </div>
  );
}
