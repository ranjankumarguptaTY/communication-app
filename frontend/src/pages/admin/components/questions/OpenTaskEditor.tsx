import { Input, Textarea } from '../../../../components/ui/Field';
import { AUDIO_PROMPT_TYPES } from '../../../../features/questions/types';
import type { FamilyEditorProps } from './editorTypes';
import { numberOrNull } from './editorTypes';
import { PassageSource } from './OptionsEditor';

const splitLines = (raw: string): string[] =>
  raw
    .split('\n')
    .map((line) => line.trim())
    .filter((line) => line.length >= 2);

/**
 * Written and spoken tasks, scored by the AI examiner against the rubric.
 * Read aloud and repeat sentence are scored by matching the words said.
 */
export function OpenTaskEditor(props: FamilyEditorProps) {
  const { form, patch, patchSolution } = props;
  const written = ['DESCRIPTIVE', 'ESSAY', 'EMAIL', 'PASSAGE_RECALL'].includes(form.type);
  const audio = AUDIO_PROMPT_TYPES.includes(form.type);
  const speechMatch = form.type === 'READ_ALOUD' || form.type === 'REPEAT_SENTENCE';

  return (
    <div className="space-y-4">
      {form.type === 'PASSAGE_RECALL' && (
        <>
          <PassageSource {...props} required="Required: the text the student reads, then writes from memory." />
          <Input
            label="Reading time (seconds)"
            type="number"
            min={5}
            max={1800}
            value={form.passage_view_time ?? ''}
            hint="The passage hides after this; must be shorter than the question's duration."
            onChange={(event) => patch({ passage_view_time: numberOrNull(event.target.value) })}
          />
        </>
      )}

      {form.type === 'READ_ALOUD' && (
        <p className="rounded-xl bg-surface-2 px-4 py-3 text-sm text-fg-muted">
          The question text is what the student reads aloud; their words are matched against it.
        </p>
      )}

      {(audio || form.type === 'REPEAT_SENTENCE') && (
        <Textarea
          label={form.type === 'REPEAT_SENTENCE' ? 'Sentence spoken in the audio' : 'Audio transcript (optional)'}
          rows={3}
          maxLength={5000}
          value={form.solution.reference_text}
          hint={
            form.type === 'REPEAT_SENTENCE'
              ? 'Required. Used for scoring; never shown to the student.'
              : 'Helps the AI judge the answer; never shown to the student.'
          }
          onChange={(event) => patchSolution({ reference_text: event.target.value })}
        />
      )}

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        {written ? (
          <Input
            label="Word limit"
            type="number"
            min={10}
            max={5000}
            value={form.max_words ?? ''}
            hint="Empty: no limit."
            onChange={(event) => patch({ max_words: numberOrNull(event.target.value) })}
          />
        ) : (
          <>
            <Input
              label="Preparation (seconds)"
              type="number"
              min={0}
              max={600}
              value={form.preparation_time ?? ''}
              onChange={(event) => patch({ preparation_time: numberOrNull(event.target.value) })}
            />
            <Input
              label="Speaking time (seconds)"
              type="number"
              min={5}
              max={600}
              value={form.speaking_time ?? ''}
              onChange={(event) => patch({ speaking_time: numberOrNull(event.target.value) })}
            />
          </>
        )}
        {audio && (
          <Input
            label="Audio replays allowed"
            type="number"
            min={0}
            max={5}
            value={form.replay_limit ?? ''}
            hint="Empty: unlimited."
            onChange={(event) => patch({ replay_limit: numberOrNull(event.target.value) })}
          />
        )}
      </div>

      {!speechMatch && (
        <>
          <Textarea
            label="What to reward (rubric criteria)"
            rows={4}
            maxLength={3000}
            defaultValue={form.rubric.criteria.join('\n')}
            hint="One per line, up to 10. Empty: the standard communication rubric."
            onBlur={(event) =>
              patch({ rubric: { ...form.rubric, criteria: splitLines(event.target.value).slice(0, 10) } })
            }
          />
          <Textarea
            label="Notes for the examiner"
            rows={2}
            maxLength={2000}
            value={form.rubric.instructions}
            onChange={(event) => patch({ rubric: { ...form.rubric, instructions: event.target.value } })}
          />
        </>
      )}
    </div>
  );
}
