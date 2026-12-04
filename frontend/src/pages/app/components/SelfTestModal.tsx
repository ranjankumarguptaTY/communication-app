import { useState } from 'react';
import { useNavigate } from 'react-router';

import { ROUTES } from '../../../app/routes';
import { Button } from '../../../components/ui/Button';
import { Input, Select } from '../../../components/ui/Field';
import { Modal } from '../../../components/ui/Modal';
import { Alert } from '../../../components/ui/States';
import { MultiSelect } from '../../../components/ui/Select';
import { usePracticeOverview } from '../../../features/practice/bankApi';
import { startSelfTest, useStartAttempt, type SelfTestInput } from '../../../features/tests/api';
import { errorMessage } from '../../../lib/api/errors';

const DIFFICULTY_OPTIONS: { value: SelfTestInput['difficulty']; label: string }[] = [
  { value: 'my_level', label: 'My level group' },
  { value: 'mixed', label: 'Mixed' },
  { value: 'easy', label: 'Easy' },
  { value: 'medium', label: 'Medium' },
  { value: 'hard', label: 'Hard' },
];

/** A practice test the student builds: skills, difficulty, length and time; questions are drawn at random. */
export function SelfTestModal({ onClose }: { onClose: () => void }) {
  const navigate = useNavigate();
  const overview = usePracticeOverview();
  const [form, setForm] = useState<SelfTestInput>({
    components: [],
    modules: [],
    difficulty: 'my_level',
    count: 10,
    duration_minutes: 20,
  });
  const [error, setError] = useState<string | null>(null);
  const start = useStartAttempt(startSelfTest);
  const components = overview.data?.components ?? [];

  return (
    <Modal
      open
      onClose={onClose}
      title="Make a practice test"
      description="Questions are picked at random from what you have unlocked for practice."
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button
            loading={start.isPending}
            onClick={() => {
              setError(null);
              start.mutate(form, {
                onSuccess: (attempt) => void navigate(ROUTES.attempt(attempt.id)),
                onError: (e) => setError(errorMessage(e)),
              });
            }}
          >
            Start test
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <MultiSelect
          label="Skills"
          placeholder="All skills"
          hint="None selected means all of them."
          values={form.components}
          options={components.map((c) => ({ value: c.key, label: c.title }))}
          onChange={(keys) => setForm({ ...form, components: keys })}
        />
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <Select
            label="Difficulty"
            value={form.difficulty}
            onChange={(value) => setForm({ ...form, difficulty: value as SelfTestInput['difficulty'] })}
            options={DIFFICULTY_OPTIONS}
          />
          <Input
            label="Questions"
            type="number"
            min={3}
            max={50}
            value={form.count}
            onChange={(e) => setForm({ ...form, count: Number(e.target.value) })}
          />
          <Input
            label="Minutes"
            type="number"
            min={5}
            max={120}
            value={form.duration_minutes}
            onChange={(e) => setForm({ ...form, duration_minutes: Number(e.target.value) })}
          />
        </div>
        {error && <Alert tone="danger">{error}</Alert>}
      </div>
    </Modal>
  );
}
