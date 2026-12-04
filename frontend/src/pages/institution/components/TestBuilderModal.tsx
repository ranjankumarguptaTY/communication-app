import { Plus } from 'lucide-react';
import { useState } from 'react';

import { Button } from '../../../components/ui/Button';
import { Input, Textarea } from '../../../components/ui/Field';
import { Modal } from '../../../components/ui/Modal';
import { Alert, LoadingBlock } from '../../../components/ui/States';
import { toast } from '../../../components/ui/Toast';
import { MultiSelect, Select } from '../../../components/ui/Select';
import { useCourseOptions } from '../../../features/courses/api';
import {
  saveTest,
  useAssignOptions,
  useStaffTest,
  useTestMutation,
  type Assignment,
  type StaffTest,
  type TestInput,
} from '../../../features/tests/staffApi';
import { errorMessage } from '../../../lib/api/errors';
import { SectionEditor } from './SectionEditor';

/** ISO <-> the value of a datetime-local input, in the viewer's time zone. */
const toLocal = (iso: string | null) => {
  if (!iso) return '';
  const d = new Date(iso);
  return new Date(d.getTime() - d.getTimezoneOffset() * 60_000).toISOString().slice(0, 16);
};
const fromLocal = (value: string) => (value ? new Date(value).toISOString() : null);

function blank(): TestInput {
  return {
    course: '',
    title: '',
    description: '',
    duration_minutes: 30,
    sections: [{ name: 'Section 1', mode: 'automatic', question_ids: [], rules: { counts: { easy: 5, medium: 5, hard: 0 } } }],
    assign: { all_students: true, group_ids: [], passout_years: [], branches: [] },
    status: 'draft',
    show_result: true,
    show_answers: false,
    shuffle_questions: false,
    starts_at: null,
    ends_at: null,
  };
}

/** Editing re-opens a saved test with its drawn questions fixed as hand-picked ones. */
function fromTest(t: StaffTest): TestInput {
  return {
    course: t.course ?? '',
    title: t.title,
    description: t.description,
    duration_minutes: t.duration_minutes,
    sections: t.sections.map((s) => ({ name: s.name, mode: 'manual', question_ids: s.question_ids, rules: null })),
    assign: t.assign,
    status: t.status === 'closed' ? 'published' : t.status,
    show_result: t.show_result,
    show_answers: t.show_answers,
    shuffle_questions: t.shuffle_questions,
    starts_at: t.starts_at,
    ends_at: t.ends_at,
  };
}

function AssignmentFields({ assign, onChange }: { assign: Assignment; onChange: (a: Assignment) => void }) {
  const options = useAssignOptions();
  const everywhere = options.data?.audience === 'all';
  return (
    <section className="space-y-3">
      <h3 className="text-sm font-semibold text-fg">Who takes it</h3>
      {everywhere && (
        <p className="text-xs text-fg-muted">
          Tests from the platform team reach students in every organisation.
        </p>
      )}
      <label className="flex min-h-11 items-center gap-2 text-sm text-fg">
        <input
          type="checkbox"
          className="size-4 accent-primary"
          checked={assign.all_students}
          onChange={(e) => onChange({ ...assign, all_students: e.target.checked })}
        />
        {everywhere ? 'Every student, in every organisation' : 'Every student in the organisation'}
      </label>
      {!assign.all_students && (
        <div className="space-y-3 rounded-xl bg-surface-2/60 p-3">
          <p className="text-xs text-fg-subtle">A student is included if they match any choice below.</p>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <MultiSelect
              label="Batches"
              placeholder="Any batch"
              values={assign.group_ids}
              options={(options.data?.batches ?? []).map((b) => ({ value: b.id, label: b.label }))}
              onChange={(group_ids) => onChange({ ...assign, group_ids })}
            />
            <MultiSelect
              label="Pass-out years"
              placeholder="Any year"
              values={assign.passout_years.map(String)}
              options={(options.data?.passout_years ?? []).map((y) => ({ value: String(y), label: String(y) }))}
              onChange={(years) => onChange({ ...assign, passout_years: years.map(Number) })}
            />
            <MultiSelect
              label="Branches"
              placeholder="Any branch"
              values={assign.branches}
              options={(options.data?.branches ?? []).map((b) => ({ value: b, label: b }))}
              onChange={(branches) => onChange({ ...assign, branches })}
            />
          </div>
        </div>
      )}
    </section>
  );
}

export function TestBuilderModal({ testId, onClose }: { testId: string | null; onClose: () => void }) {
  const existing = useStaffTest(testId);
  if (testId && !existing.data) {
    return (
      <Modal open onClose={onClose} size="lg" title="Edit test">
        {existing.isError ? <Alert tone="danger">{errorMessage(existing.error)}</Alert> : <LoadingBlock />}
      </Modal>
    );
  }
  return <BuilderForm initial={existing.data ? fromTest(existing.data) : blank()} testId={testId} onClose={onClose} />;
}

function BuilderForm({ initial, testId, onClose }: { initial: TestInput; testId: string | null; onClose: () => void }) {
  const [form, setForm] = useState<TestInput>(initial);
  const [error, setError] = useState<string | null>(null);
  const [target, setTarget] = useState<TestInput['status']>('draft');
  const save = useTestMutation((input: TestInput) => saveTest(input, testId ?? undefined), {
    onSuccess: (t) => {
      toast.success(t.status === 'published' ? 'Test published to students.' : 'Test saved as a draft.');
      onClose();
    },
    onError: (e) => setError(errorMessage(e)),
  });
  const courses = useCourseOptions();
  const patch = (changes: Partial<TestInput>) => setForm((f) => ({ ...f, ...changes }));
  const submit = (status: TestInput['status']) => {
    if (!form.course) {
      setError('Choose the course this test is for.');
      return;
    }
    setError(null);
    setTarget(status);
    save.mutate({ ...form, status });
  };

  return (
    <Modal
      open
      onClose={onClose}
      size="lg"
      title={testId ? 'Edit test' : 'New test'}
      description="Questions come from the approved question bank."
      footer={
        <>
          <Button variant="secondary" onClick={() => submit('draft')} loading={save.isPending && target === 'draft'} disabled={save.isPending}>
            Save draft
          </Button>
          <Button onClick={() => submit('published')} loading={save.isPending && target === 'published'} disabled={save.isPending}>
            Publish
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-[minmax(0,1fr)_10rem]">
          <Input label="Title" value={form.title} maxLength={120} onChange={(e) => patch({ title: e.target.value })} />
          <Input
            label="Minutes"
            type="number"
            min={5}
            max={300}
            value={form.duration_minutes}
            onChange={(e) => patch({ duration_minutes: Number(e.target.value) })}
          />
        </div>
        <Select
          label="Course"
          placeholder="Choose a course"
          value={form.course}
          hint="Students of this course see the test, and its questions come from this course."
          options={(courses.data ?? []).map((c) => ({ value: c.key, label: c.title }))}
          onChange={(course) => patch({ course })}
        />
        <Textarea
          label="Instructions for students"
          rows={2}
          maxLength={1000}
          value={form.description}
          onChange={(e) => patch({ description: e.target.value })}
        />

        {form.sections.map((section, i) => (
          <SectionEditor
            key={i}
            index={i}
            section={section}
            course={form.course}
            onChange={(s) => patch({ sections: form.sections.map((x, j) => (j === i ? s : x)) })}
            onRemove={form.sections.length > 1 ? () => patch({ sections: form.sections.filter((_, j) => j !== i) }) : undefined}
          />
        ))}
        {form.sections.length < 10 && (
          <Button
            variant="secondary"
            size="sm"
            onClick={() =>
              patch({
                sections: [
                  ...form.sections,
                  { name: `Section ${form.sections.length + 1}`, mode: 'manual', question_ids: [], rules: null },
                ],
              })
            }
          >
            <Plus className="size-4" aria-hidden /> Add section
          </Button>
        )}

        <AssignmentFields assign={form.assign} onChange={(assign) => patch({ assign })} />

        <section className="space-y-3">
          <h3 className="text-sm font-semibold text-fg">When and what students see</h3>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Input
              label="Opens"
              type="datetime-local"
              value={toLocal(form.starts_at)}
              hint="Empty: as soon as it is published."
              onChange={(e) => patch({ starts_at: fromLocal(e.target.value) })}
            />
            <Input
              label="Closes"
              type="datetime-local"
              value={toLocal(form.ends_at)}
              hint="Empty: stays open."
              onChange={(e) => patch({ ends_at: fromLocal(e.target.value) })}
            />
          </div>
          {(
            [
              ['show_result', 'Show students their score when they submit'],
              ['show_answers', 'Show the correct answers in the result'],
              ['shuffle_questions', 'Shuffle question order for each student'],
            ] as const
          ).map(([field, label]) => (
            <label key={field} className="flex min-h-11 items-center gap-2 text-sm text-fg">
              <input
                type="checkbox"
                className="size-4 accent-primary"
                checked={form[field]}
                onChange={(e) => patch({ [field]: e.target.checked })}
              />
              {label}
            </label>
          ))}
        </section>
        {error && <Alert tone="danger">{error}</Alert>}
      </div>
    </Modal>
  );
}
