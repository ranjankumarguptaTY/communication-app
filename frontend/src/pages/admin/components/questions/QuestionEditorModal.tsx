import { useState, type JSX } from 'react';

import { Button } from '../../../../components/ui/Button';
import { Input, Select, Textarea } from '../../../../components/ui/Field';
import { Modal } from '../../../../components/ui/Modal';
import { Alert, LoadingBlock } from '../../../../components/ui/States';
import { toast } from '../../../../components/ui/Toast';
import { MultiSelect } from '../../../../components/ui/Select';
import {
  saveQuestion,
  useBankMutation,
  useQuestion,
  useQuestionTree,
  useQuestionTypes,
} from '../../../../features/questions/api';
import {
  AUDIO_PROMPT_TYPES,
  BLANK_TOKEN,
  DIFFICULTIES,
  emptySolution,
  IMAGE_TYPES,
  STATUSES,
  type Family,
  type Question,
  type QuestionInput,
  type QuestionType,
  type Solution,
} from '../../../../features/questions/types';
import { useCourseOptions } from '../../../../features/courses/api';
import { errorMessage } from '../../../../lib/api/errors';
import { BlanksEditor } from './BlanksEditor';
import type { FamilyEditorProps } from './editorTypes';
import { MatchingEditor } from './MatchingEditor';
import { MediaField } from './MediaField';
import { splitList } from './OptionList';
import { OpenTaskEditor } from './OpenTaskEditor';
import { OptionsEditor } from './OptionsEditor';
import { OrderingEditor } from './OrderingEditor';

const TEXT_ID = 'question-text';
const FAMILY_EDITORS: Record<Family, (props: FamilyEditorProps) => JSX.Element> = {
  options: OptionsEditor,
  typed_blanks: BlanksEditor,
  choice_blanks: BlanksEditor,
  matching: MatchingEditor,
  ordering: OrderingEditor,
  written: OpenTaskEditor,
  spoken: OpenTaskEditor,
};
const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

function blankForm(type: QuestionType): QuestionInput {
  return {
    question_title: '',
    question_description: '',
    instructions: '',
    type,
    applications: ['placement'],
    difficulty_level: 'easy',
    status: 'draft',
    component: '',
    module: '',
    area: null,
    topic: null,
    marks: 1,
    duration: 60,
    is_multi_answer: false,
    is_shuffle_option: false,
    correct_option_limit: null,
    paragraph_id: null,
    resource: { image_ids: [], audio_id: null },
    rubric: { criteria: [], instructions: '' },
    max_words: null,
    speaking_time: null,
    preparation_time: null,
    replay_limit: null,
    passage_view_time: null,
    keywords: [],
    solution: emptySolution(),
  };
}

function toInput(q: Question): QuestionInput {
  const base = blankForm(q.type);
  const picked = Object.fromEntries(Object.keys(base).map((key) => [key, q[key as keyof QuestionInput]]));
  return { ...base, ...picked, solution: { ...emptySolution(), ...q.solution } } as QuestionInput;
}

/** Create a question, or edit `questionId` in place. Mount it to open it. */
export function QuestionEditorModal({ questionId, onClose }: { questionId: string | null; onClose: () => void }) {
  const existing = useQuestion(questionId);
  const title = questionId ? 'Edit question' : 'New question';
  if (questionId && !existing.data) {
    return (
      <Modal open onClose={onClose} size="lg" title={title}>
        {existing.isError ? <Alert tone="danger">{errorMessage(existing.error)}</Alert> : <LoadingBlock />}
      </Modal>
    );
  }
  return (
    <EditorForm
      initial={existing.data ? toInput(existing.data) : blankForm('MCQ')}
      questionId={questionId}
      inUse={existing.data?.in_use ?? false}
      onClose={onClose}
    />
  );
}

function EditorForm({
  initial,
  questionId,
  inUse,
  onClose,
}: {
  initial: QuestionInput;
  questionId: string | null;
  inUse: boolean;
  onClose: () => void;
}) {
  const [form, setForm] = useState<QuestionInput>(initial);
  const [error, setError] = useState<string | null>(null);
  const types = useQuestionTypes();
  const tree = useQuestionTree();

  const patch = (changes: Partial<QuestionInput>) => setForm((f) => ({ ...f, ...changes }));
  const patchSolution = (changes: Partial<Solution>) =>
    setForm((f) => ({ ...f, solution: { ...f.solution, ...changes } }));

  const save = useBankMutation((input: QuestionInput) => saveQuestion(input, questionId ?? undefined), {
    onSuccess: () => {
      toast.success(questionId ? 'Question updated.' : 'Question added to the bank.');
      onClose();
    },
    onError: (e) => setError(errorMessage(e)),
  });

  const info = types.data?.find((t) => t.type === form.type);
  const family = info?.family ?? 'options';
  const FamilyEditor = FAMILY_EDITORS[family];
  const blanksInText = family === 'typed_blanks' || (family === 'choice_blanks' && form.type !== 'FLOW_CHART_COMPLETION');
  const component = tree.data?.find((c) => c.key === form.component);
  const module = component?.modules.find((m) => m.key === form.module);
  const area = module?.areas.find((a) => a.key === form.area);

  const insertBlank = () => {
    const box = document.getElementById(TEXT_ID) as HTMLTextAreaElement | null;
    const at = box?.selectionStart ?? form.question_description.length;
    const text = form.question_description;
    patch({ question_description: `${text.slice(0, at)}${BLANK_TOKEN}${text.slice(at)}` });
  };

  const submit = () => {
    setError(null);
    if (!form.component || !form.module) return setError('Choose the component and module this question belongs to.');
    if (form.applications.length === 0) return setError('Choose at least one course.');
    save.mutate(form);
  };

  return (
    <Modal
      open
      onClose={onClose}
      size="lg"
      title={questionId ? 'Edit question' : 'New question'}
      description={
        questionId ? 'Saving updates this question in place.' : 'Placed under Component -> Module -> Area -> Topic.'
      }
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button loading={save.isPending} onClick={submit}>
            {questionId ? 'Save changes' : 'Add question'}
          </Button>
        </>
      }
    >
      <form
        className="space-y-4"
        onSubmit={(event) => {
          event.preventDefault();
          submit();
        }}
      >
        {inUse && <Alert tone="warning">This question is used in a test. Changes apply to attempts from now on.</Alert>}
        <Select
          label="Question type"
          value={form.type}
          disabled={Boolean(questionId)}
          hint={questionId ? 'Fixed once created.' : info ? `Scored ${info.evaluation_type === 'ai' ? 'by the AI examiner' : 'automatically'}.` : undefined}
          onChange={(value) => setForm({ ...blankForm(value as QuestionType), ...pickCommon(form) })}
          options={(types.data ?? [{ type: form.type, label: form.type }]).map((t) => ({ value: t.type, label: t.label }))}
        />

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <Select
            label="Component"
            value={form.component}
            onChange={(value) => patch({ component: value, module: '', area: null, topic: null })}
            options={[{ value: '', label: 'Choose...' }, ...(tree.data ?? []).map((c) => ({ value: c.key, label: c.title }))]}
          />
          <Select
            label="Module"
            value={form.module}
            disabled={!component}
            onChange={(value) => patch({ module: value, area: null, topic: null })}
            options={[
              { value: '', label: 'Choose...' },
              ...(component?.modules ?? []).map((m) => ({ value: m.key, label: m.published ? m.title : `${m.title} (unpublished)` })),
            ]}
          />
          <Select
            label="Area"
            value={form.area ?? ''}
            disabled={!module?.areas.length}
            hint={module && !module.areas.length ? 'Add areas to the module in the Catalogue tab.' : undefined}
            onChange={(value) => patch({ area: value || null, topic: null })}
            options={[{ value: '', label: 'None' }, ...(module?.areas ?? []).map((a) => ({ value: a.key, label: a.title }))]}
          />
          <Select
            label="Topic"
            value={form.topic ?? ''}
            disabled={!area?.topics.length}
            onChange={(value) => patch({ topic: value || null })}
            options={[{ value: '', label: 'None' }, ...(area?.topics ?? []).map((t) => ({ value: t.key, label: t.title }))]}
          />
        </div>

        <Input
          label="Question title"
          value={form.question_title}
          maxLength={500}
          hint="Shown as the question. Titles are unique in the bank."
          onChange={(event) => patch({ question_title: event.target.value })}
        />
        <div>
          <Textarea
            id={TEXT_ID}
            label={form.type === 'READ_ALOUD' ? 'Text to read aloud' : 'Question text'}
            rows={4}
            maxLength={20000}
            value={form.question_description}
            hint={blanksInText ? `Put ${BLANK_TOKEN} where each answer goes.` : 'Optional detail under the title.'}
            onChange={(event) => patch({ question_description: event.target.value })}
          />
          {blanksInText && (
            <Button type="button" variant="secondary" size="sm" className="mt-2" onClick={insertBlank}>
              Insert blank
            </Button>
          )}
        </div>
        <Input
          label="Instructions"
          value={form.instructions}
          maxLength={2000}
          placeholder="e.g. Choose ONE answer."
          onChange={(event) => patch({ instructions: event.target.value })}
        />

        <Textarea
          label={AUDIO_PROMPT_TYPES.includes(form.type) ? 'What the student hears (required)' : 'What the student hears (optional)'}
          rows={3}
          maxLength={5000}
          hint={
            form.type === 'REPEAT_SENTENCE'
              ? 'The sentence to repeat. The app reads it aloud in a natural voice; students never see it.'
              : 'The app reads this aloud in a natural voice; students never see the text. Leave empty when there is no listening part.'
          }
          value={form.resource.audio_script ?? ''}
          onChange={(e) => patch({ resource: { ...form.resource, audio_id: null, audio_script: e.target.value } })}
        />
        <MediaField
          kind="image"
          label={IMAGE_TYPES.includes(form.type) ? 'Image (required)' : 'Images (optional)'}
          hint="PNG, JPEG or WebP, up to 5 MB each, at most 5."
          tokens={form.resource.image_ids}
          max={5}
          onChange={(tokens) => patch({ resource: { ...form.resource, image_ids: tokens } })}
        />

        <section className="space-y-4 rounded-2xl bg-surface-2/60 p-4">
          <h3 className="text-sm font-semibold text-fg">Answer</h3>
          <FamilyEditor form={form} patch={patch} patchSolution={patchSolution} />
          <Textarea
            label={family === 'written' || family === 'spoken' ? 'Model answer (optional)' : 'Why this is the answer (optional)'}
            rows={3}
            maxLength={5000}
            value={form.solution.answer_explanation}
            hint="Shown to students after they answer."
            onChange={(event) => patchSolution({ answer_explanation: event.target.value })}
          />
        </section>

        <SettingsFields form={form} patch={patch} family={family} />
        {error && <Alert tone="danger">{error}</Alert>}
        <button type="submit" hidden />
      </form>
    </Modal>
  );
}

/** Fields that survive a change of type. */
function pickCommon(f: QuestionInput): Partial<QuestionInput> {
  const { question_title, question_description, instructions, applications, difficulty_level, status, component, module, area, topic, marks, duration, keywords } = f;
  return { question_title, question_description, instructions, applications, difficulty_level, status, component, module, area, topic, marks, duration, keywords };
}

function SettingsFields({
  form,
  patch,
  family,
}: {
  form: QuestionInput;
  patch: (changes: Partial<QuestionInput>) => void;
  family: Family;
}) {
  const courseOptions = useCourseOptions();
  return (
    <div className="space-y-4">
      <MultiSelect
        label="Used for (courses)"
        placeholder="Choose at least one"
        values={form.applications}
        options={(courseOptions.data ?? []).map((c) => ({ value: c.key, label: c.title }))}
        onChange={(apps) => patch({ applications: apps as QuestionInput['applications'] })}
      />
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Select
          label="Difficulty"
          value={form.difficulty_level}
          onChange={(value) => patch({ difficulty_level: value as QuestionInput['difficulty_level'] })}
          options={DIFFICULTIES.map((d) => ({ value: d, label: capital(d) }))}
        />
        <Select
          label="Status"
          value={form.status}
          hint="Only approved questions reach students."
          onChange={(value) => patch({ status: value as QuestionInput['status'] })}
          options={STATUSES.map((s) => ({ value: s, label: capital(s) }))}
        />
        <Input
          label="Marks"
          type="number"
          min={0.5}
          max={99}
          step={0.5}
          value={form.marks}
          onChange={(event) => patch({ marks: Number(event.target.value) })}
        />
        <Input
          label="Time (seconds)"
          type="number"
          min={10}
          max={7200}
          value={form.duration}
          onChange={(event) => patch({ duration: Number(event.target.value) })}
        />
      </div>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Input
          label="Keywords"
          defaultValue={form.keywords.join(', ')}
          maxLength={800}
          hint="Comma-separated, for search."
          onBlur={(event) => patch({ keywords: splitList(event.target.value).slice(0, 20) })}
        />
        {(family === 'options' || family === 'choice_blanks') && (
          <label className="flex min-h-11 items-center gap-2 self-end text-sm text-fg">
            <input
              type="checkbox"
              className="size-4 accent-primary"
              checked={form.is_shuffle_option}
              onChange={(event) => patch({ is_shuffle_option: event.target.checked })}
            />
            Shuffle options for each student
          </label>
        )}
      </div>
    </div>
  );
}
