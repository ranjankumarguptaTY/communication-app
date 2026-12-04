import { Input } from '../../../../components/ui/Field';
import { Select } from '../../../../components/ui/Select';
import { LEFT_KEYS } from '../../../../features/questions/types';
import type { FamilyEditorProps } from './editorTypes';
import {  OptionList } from './OptionList';

const RIGHT_KEYS = Array.from({ length: 20 }, (_, i) => String(i + 1));

/**
 * Matching (TF shape): `matching` holds left items under A, B, C... and right
 * items under 1, 2, 3...; `correct_matching` maps each left key to a right key.
 */
export function MatchingEditor({ form, patchSolution }: FamilyEditorProps) {
  const s = form.solution;
  const all = s.matching ?? {};
  const left = Object.fromEntries(Object.entries(all).filter(([k]) => /^[A-Z]$/.test(k)));
  const right = Object.fromEntries(Object.entries(all).filter(([k]) => /^\d+$/.test(k)));
  const labelling = form.type === 'PLAN_MAP_DIAGRAM_LABELLING';

  const setSide = (side: 'left' | 'right', items: Record<string, string>) => {
    const matching = side === 'left' ? { ...items, ...right } : { ...left, ...items };
    const correct = Object.fromEntries(
      Object.entries(s.correct_matching).filter(([l, r]) => l in matching && r in matching),
    );
    patchSolution({ matching, correct_matching: correct });
  };

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <Input
          label="Left column heading"
          value={s.left_column_label}
          maxLength={300}
          placeholder={labelling ? 'Spot on the image' : 'e.g. Word'}
          onChange={(event) => patchSolution({ left_column_label: event.target.value })}
        />
        <Input
          label="Right column heading"
          value={s.right_column_label}
          maxLength={300}
          placeholder={labelling ? 'Label' : 'e.g. Meaning'}
          onChange={(event) => patchSolution({ right_column_label: event.target.value })}
        />
      </div>
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <OptionList
          legend={labelling ? 'Spots (as marked on the image)' : 'Left items'}
          keys={LEFT_KEYS}
          markCorrect={false}
          noun="item"
          options={left}
          correct={[]}
          onChange={(items) => setSide('left', items)}
        />
        <OptionList
          legend={labelling ? 'Labels to choose from' : 'Right items'}
          keys={RIGHT_KEYS}
          markCorrect={false}
          noun="answer"
          options={right}
          correct={[]}
          onChange={(items) => setSide('right', items)}
        />
      </div>
      {Object.keys(left).length > 0 && (
        <fieldset>
          <legend className="mb-1.5 text-sm font-medium text-fg">Correct matches</legend>
          <p className="mb-2 text-xs text-fg-subtle">
            {form.type === 'MATCH_THE_FOLLOWING'
              ? 'One-to-one: each answer is used once.'
              : 'An answer may be used for more than one item.'}
          </p>
          <ul className="space-y-2">
            {Object.entries(left).map(([key, text]) => (
              <li key={key} className="grid grid-cols-1 items-center gap-2 sm:grid-cols-[minmax(0,1fr)_1fr]">
                <span className="text-sm text-fg">
                  <strong className="mr-1.5">{key}.</strong>
                  {text || <em className="text-fg-subtle">empty</em>}
                </span>
                <Select
                  label={`Match for item ${key}`}
                  hideLabel
                  value={s.correct_matching[key] ?? ''}
                  onChange={(value) => patchSolution({ correct_matching: { ...s.correct_matching, [key]: value } })}
                  options={Object.entries(right).map(([rk, rt]) => ({ value: rk, label: `${rk}. ${rt}` }))}
                />
              </li>
            ))}
          </ul>
        </fieldset>
      )}
    </div>
  );
}
