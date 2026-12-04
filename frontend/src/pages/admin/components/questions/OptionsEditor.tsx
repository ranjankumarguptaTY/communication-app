import { Input, Select, Textarea } from '../../../../components/ui/Field';
import { usePassageOptions } from '../../../../features/questions/api';
import { OPTION_KEYS } from '../../../../features/questions/types';
import { cn } from '../../../../lib/cn';
import type { FamilyEditorProps } from './editorTypes';
import { numberOrNull } from './editorTypes';
import { OptionList } from './OptionList';

const TFNG = { A: 'TRUE', B: 'FALSE', C: 'NOT GIVEN' } as const;
const SENTENCE_KEYS = Array.from({ length: 50 }, (_, i) => String(i));

/** Reading text: typed here, or a saved passage shared by several questions. */
export function PassageSource({ form, patch, patchSolution, required }: FamilyEditorProps & { required: string }) {
  const passages = usePassageOptions();
  return (
    <div className="space-y-3 rounded-xl border border-border p-3">
      <Select
        label="Saved passage"
        value={form.paragraph_id ?? ''}
        hint={`${required} Pick a saved passage, or type the passage below.`}
        onChange={(value) => patch({ paragraph_id: value || null })}
        options={[
          { value: '', label: 'None - type it below' },
          ...(passages.data ?? []).map((p) => ({ value: p.id, label: p.title })),
        ]}
      />
      {!form.paragraph_id && (
        <Textarea
          label="Passage"
          rows={6}
          maxLength={20000}
          value={form.solution.passage}
          onChange={(event) => patchSolution({ passage: event.target.value })}
        />
      )}
    </div>
  );
}

/** MCQ, True/False/Not given, reading comprehension and select-in-passage. */
export function OptionsEditor(props: FamilyEditorProps) {
  const { form, patch, patchSolution } = props;
  const s = form.solution;

  if (form.type === 'IDENTIFYING_INFORMATION') {
    return (
      <fieldset>
        <legend className="mb-2 text-sm font-medium text-fg">Correct answer</legend>
        <div className="flex flex-wrap gap-2">
          {Object.entries(TFNG).map(([key, label]) => {
            const on = s.correct_options[0] === key;
            return (
              <label
                key={key}
                className={cn(
                  'inline-flex min-h-11 cursor-pointer items-center gap-2 rounded-full border px-4 text-sm transition',
                  on ? 'border-success bg-success-soft text-success' : 'border-border text-fg-muted',
                )}
              >
                <input
                  type="radio"
                  className="size-4 accent-primary"
                  checked={on}
                  onChange={() => patchSolution({ options: { ...TFNG }, correct_options: [key] })}
                />
                {label}
              </label>
            );
          })}
        </div>
      </fieldset>
    );
  }

  if (form.type === 'SELECT_IN_PASSAGE') {
    return (
      <OptionList
        legend="Sentences of the passage, in order"
        keys={SENTENCE_KEYS}
        noun="sentence"
        multiline
        options={s.options}
        correct={s.correct_options}
        onChange={(options, correct) => patchSolution({ options, correct_options: correct })}
      />
    );
  }

  return (
    <div className="space-y-4">
      {form.type === 'READING_COMPREHENSION' && <PassageSource {...props} required="Required." />}
      <OptionList
        legend="Options"
        keys={OPTION_KEYS}
        multi={form.is_multi_answer}
        options={s.options}
        correct={s.correct_options}
        onChange={(options, correct) => patchSolution({ options, correct_options: correct })}
      />
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <label className="flex min-h-11 items-center gap-2 text-sm text-fg">
          <input
            type="checkbox"
            className="size-4 accent-primary"
            checked={form.is_multi_answer}
            onChange={(event) =>
              patch({
                is_multi_answer: event.target.checked,
                correct_option_limit: null,
                solution: { ...s, correct_options: event.target.checked ? s.correct_options : s.correct_options.slice(0, 1) },
              })
            }
          />
          More than one correct answer
        </label>
        {form.is_multi_answer && (
          <Input
            label="Answers a student may pick"
            type="number"
            min={1}
            max={10}
            value={form.correct_option_limit ?? ''}
            hint="Empty: no limit."
            onChange={(event) => patch({ correct_option_limit: numberOrNull(event.target.value) })}
          />
        )}
      </div>
    </div>
  );
}
