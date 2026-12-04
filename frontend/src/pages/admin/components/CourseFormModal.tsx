import { useState } from 'react';

import { Button } from '../../../components/ui/Button';
import { Input, MultiSelect, Textarea } from '../../../components/ui/Field';
import { Modal } from '../../../components/ui/Modal';
import { Alert } from '../../../components/ui/States';
import { Segmented } from '../../../components/ui/Tabs';
import { toast } from '../../../components/ui/Toast';
import { slugify } from '../../../features/admin/catalogApi';
import { useSaveCourse, type Course, type FeatureInfo, type CourseInput } from '../../../features/courses/api';
import { errorMessage } from '../../../lib/api/errors';
import { CourseFeaturesEditor } from './CourseFeaturesEditor';

const KEY_PATTERN = /^[a-z][a-z0-9_]{1,29}$/;
type YesNo = 'yes' | 'no';
const YES_NO = [
  { key: 'yes' as const, label: 'Yes' },
  { key: 'no' as const, label: 'No' },
];

/** Create a course, or edit one when `course` is given. Mount it to open it. */
export function CourseFormModal({
  course,
  courses,
  features,
  onClose,
}: {
  course?: Course;
  courses: Course[];
  features: FeatureInfo[];
  onClose: () => void;
}) {
  const editing = Boolean(course);
  const [key, setKey] = useState(course?.key ?? '');
  const [keyTouched, setKeyTouched] = useState(editing);
  const [form, setForm] = useState<CourseInput>({
    title: course?.title ?? '',
    description: course?.description ?? '',
    features: course?.features ?? [],
    question_pools: course?.question_pools ?? [],
    open_for_registration: course?.open_for_registration ?? true,
    active: course?.active ?? true,
    order: course?.order ?? courses.length + 1,
  });
  const [error, setError] = useState<string | null>(null);
  const save = useSaveCourse();

  // A course can draw from its own pool (its key) and from any other course's.
  const pools = [...new Set([...courses.map((c) => c.key), ...(key && !editing ? [key] : [])])];

  const submit = () => {
    setError(null);
    if (!KEY_PATTERN.test(key)) return setError('The key starts with a letter: lower-case letters, digits and _ (2-30).');
    if (form.title.trim().length < 2) return setError('Give the course a title.');
    if (form.features.length === 0) return setError('Turn on at least one feature for the course.');
    if (form.question_pools.length === 0) return setError('Choose at least one question pool.');
    save.mutate(
      { key, input: form, isNew: !editing },
      {
        onSuccess: () => {
          toast.success(editing ? 'Course saved.' : 'Course created.');
          onClose();
        },
        onError: (e) => setError(errorMessage(e)),
      },
    );
  };

  return (
    <Modal
      open
      onClose={onClose}
      title={editing ? `Edit ${course?.title}` : 'New course'}
      description="What a student can open once their request for this course is approved."
      size="lg"
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button loading={save.isPending} onClick={submit}>
            {editing ? 'Save' : 'Create'}
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        {error && <Alert tone="danger">{error}</Alert>}
        <div className="grid grid-cols-[minmax(0,1fr)] gap-4 sm:grid-cols-2">
          <Input
            label="Title"
            value={form.title}
            maxLength={60}
            onChange={(e) => {
              setForm({ ...form, title: e.target.value });
              if (!keyTouched) setKey(slugify(e.target.value).slice(0, 30));
            }}
          />
          <Input
            label="Key"
            value={key}
            maxLength={30}
            disabled={editing}
            hint={editing ? 'The key cannot change: questions and enrollments use it.' : 'Used by questions ("Used for") and bulk upload.'}
            onChange={(e) => {
              setKeyTouched(true);
              setKey(e.target.value.toLowerCase());
            }}
          />
        </div>
        <Textarea
          label="Description"
          rows={2}
          maxLength={300}
          value={form.description}
          hint="Shown to students on the registration form."
          onChange={(e) => setForm({ ...form, description: e.target.value })}
        />
        <CourseFeaturesEditor features={features} value={form.features} onChange={(grants) => setForm({ ...form, features: grants })} />
        <MultiSelect
          label="Question pools"
          values={form.question_pools}
          onChange={(values) => setForm({ ...form, question_pools: values })}
          options={pools.map((p) => ({ value: p, label: courses.find((c) => c.key === p)?.title ?? p }))}
          hint="Practice and tests draw questions marked for these courses."
        />
        <div className="grid grid-cols-[minmax(0,1fr)] gap-4 sm:grid-cols-3">
          <div className="space-y-1.5">
            <p className="text-sm font-medium text-fg">Open for registration</p>
            <Segmented
              label="Open for registration"
              options={YES_NO}
              value={(form.open_for_registration ? 'yes' : 'no') as YesNo}
              onChange={(v) => setForm({ ...form, open_for_registration: v === 'yes' })}
            />
          </div>
          <div className="space-y-1.5">
            <p className="text-sm font-medium text-fg">Active</p>
            <Segmented
              label="Active"
              options={YES_NO}
              value={(form.active ? 'yes' : 'no') as YesNo}
              onChange={(v) => setForm({ ...form, active: v === 'yes' })}
            />
          </div>
          <Input
            label="Order"
            type="number"
            min={0}
            max={999}
            value={String(form.order)}
            onChange={(e) => setForm({ ...form, order: Math.max(0, Math.min(999, Number(e.target.value) || 0)) })}
          />
        </div>
      </div>
    </Modal>
  );
}
