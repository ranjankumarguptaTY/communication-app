import { useState } from 'react';

import { Button } from '../../../components/ui/Button';
import { Input, Textarea } from '../../../components/ui/Field';
import { Modal } from '../../../components/ui/Modal';
import { toast } from '../../../components/ui/Toast';
import {
  createSkill,
  skillSchema,
  slugify,
  updateSkill,
  useCatalogMutation,
  type AdminSkill,
  type SkillInput,
} from '../../../features/admin/catalogApi';
import { errorMessage } from '../../../lib/api/errors';

type Errors = Partial<Record<keyof SkillInput, string>>;

/** Create a skill, or edit one when `skill` is given. Mount it to open it. */
export function SkillFormModal({
  skill,
  nextOrder,
  onClose,
}: {
  skill?: AdminSkill;
  nextOrder: number;
  onClose: () => void;
}) {
  const editing = Boolean(skill);
  const [form, setForm] = useState<SkillInput>({
    key: skill?.key ?? '',
    title: skill?.title ?? '',
    description: skill?.description ?? '',
    order: skill?.order ?? nextOrder,
  });
  const [keyTouched, setKeyTouched] = useState(editing);
  const [errors, setErrors] = useState<Errors>({});

  const save = useCatalogMutation(
    (values: SkillInput) =>
      skill
        ? updateSkill(skill.key, { title: values.title, description: values.description, order: values.order })
        : createSkill(values),
    {
      onSuccess: () => {
        toast.success(editing ? 'Skill updated.' : 'Skill created.');
        onClose();
      },
      onError: (error) => toast.error(errorMessage(error)),
    },
  );

  const set = <K extends keyof SkillInput>(field: K, value: SkillInput[K]) =>
    setForm((current) => ({ ...current, [field]: value }));

  const submit = () => {
    const parsed = skillSchema.safeParse(form);
    if (!parsed.success) {
      const next: Errors = {};
      for (const issue of parsed.error.issues) {
        const field = issue.path[0] as keyof SkillInput;
        next[field] ??= issue.message;
      }
      setErrors(next);
      return;
    }
    setErrors({});
    save.mutate(parsed.data);
  };

  return (
    <Modal
      open
      onClose={onClose}
      size="sm"
      title={editing ? `Edit ${skill?.title}` : 'New skill'}
      description="A skill groups related modules, such as Speaking or Writing."
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button loading={save.isPending} onClick={submit}>
            {editing ? 'Save changes' : 'Create skill'}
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
        <Input
          label="Title"
          value={form.title}
          maxLength={60}
          error={errors.title}
          onChange={(event) => {
            const title = event.target.value;
            set('title', title);
            if (!keyTouched) set('key', slugify(title));
          }}
        />
        <Input
          label="Key"
          value={form.key}
          maxLength={40}
          disabled={editing}
          error={errors.key}
          hint={editing ? 'Fixed once created.' : 'Used in links and reports. Cannot be changed later.'}
          onChange={(event) => {
            setKeyTouched(true);
            set('key', event.target.value.toLowerCase());
          }}
        />
        <Textarea
          label="Description"
          value={form.description}
          maxLength={300}
          rows={3}
          error={errors.description}
          onChange={(event) => set('description', event.target.value)}
        />
        <Input
          label="Display order"
          type="number"
          min={0}
          max={9999}
          value={form.order}
          error={errors.order}
          hint="Lower numbers are listed first."
          onChange={(event) => set('order', Number(event.target.value))}
        />
        <button type="submit" hidden />
      </form>
    </Modal>
  );
}
