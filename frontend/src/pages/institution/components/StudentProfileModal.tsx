import { useState } from 'react';

import { Button } from '../../../components/ui/Button';
import { Input, Select } from '../../../components/ui/Field';
import { Modal } from '../../../components/ui/Modal';
import { Alert } from '../../../components/ui/States';
import { toast } from '../../../components/ui/Toast';
import { MultiSelect } from '../../../components/ui/Select';
import {
  LEVELS,
  updateLearnerProfile,
  type Group,
  type LearnerProfileInput,
  type LearnerRow,
  type Level,
} from '../../../features/institution/api';
import { useCourseOptions } from '../../../features/courses/api';
import { useTestMutation } from '../../../features/tests/staffApi';
import { errorMessage } from '../../../lib/api/errors';

const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

/**
 * Staff edit a student's courses, pass-out year, branch, batches and level
 * group. Changing the level here is recorded in the student's level history.
 */
export function StudentProfileModal({
  student,
  groups,
  onClose,
  onSaved,
}: {
  student: LearnerRow;
  groups: Group[];
  onClose: () => void;
  onSaved: () => void;
}) {
  const [form, setForm] = useState({
    courses: student.courses,
    passout_year: student.passout_year ? String(student.passout_year) : '',
    branch: student.branch ?? '',
    level: student.level ?? 'beginner',
    group_ids: student.group_ids,
  });
  const [error, setError] = useState<string | null>(null);
  const courseOptions = useCourseOptions();
  const save = useTestMutation((input: LearnerProfileInput) => updateLearnerProfile(student.id, input), {
    onSuccess: () => {
      toast.success('Profile updated.');
      onSaved();
      onClose();
    },
    onError: (e) => setError(errorMessage(e)),
  });

  const submit = () => {
    setError(null);
    const year = form.passout_year.trim() ? Number(form.passout_year) : null;
    if (form.courses.length === 0) {
      setError('Choose at least one course.');
      return;
    }
    if (year !== null && (!Number.isInteger(year) || year < 2000 || year > 2100)) {
      setError('Enter a pass-out year such as 2026.');
      return;
    }
    save.mutate({
      courses: form.courses,
      passout_year: year,
      branch: form.branch.trim() || null,
      level: form.level,
      group_ids: form.group_ids,
    });
  };

  return (
    <Modal
      open
      onClose={onClose}
      title={student.full_name}
      description={student.email}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button loading={save.isPending} onClick={submit}>
            Save
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <MultiSelect
            label="Courses"
            values={form.courses}
            onChange={(courses) => setForm({ ...form, courses })}
            options={(courseOptions.data ?? []).map((c) => ({ value: c.key, label: c.title }))}
            hint="Approved straight away; courses left out are removed."
          />
          <Select
            label="Level group"
            value={form.level}
            hint="Moves automatically with test scores; change it here to override."
            onChange={(value) => setForm({ ...form, level: value as Level })}
            options={LEVELS.map((l) => ({ value: l, label: capital(l) }))}
          />
          <Input
            label="Pass-out year"
            inputMode="numeric"
            maxLength={4}
            value={form.passout_year}
            onChange={(e) => setForm({ ...form, passout_year: e.target.value.replace(/\D/g, '') })}
          />
          <Input
            label="Branch"
            maxLength={60}
            value={form.branch}
            placeholder="e.g. CSE"
            onChange={(e) => setForm({ ...form, branch: e.target.value })}
          />
        </div>
        {groups.length > 0 && (
          <MultiSelect
            label="Batches"
            placeholder="No batch"
            values={form.group_ids}
            options={groups.map((g) => ({ value: g.id, label: g.name }))}
            onChange={(group_ids) => setForm({ ...form, group_ids })}
          />
        )}
        {error && <Alert tone="danger">{error}</Alert>}
      </div>
    </Modal>
  );
}
