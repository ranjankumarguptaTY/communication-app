import { useState } from 'react';

import { Button } from '../../../components/ui/Button';
import { Input, Select, Textarea } from '../../../components/ui/Field';
import { Modal } from '../../../components/ui/Modal';
import { toast } from '../../../components/ui/Toast';
import { MultiSelect } from '../../../components/ui/Select';
import {
  createModule,
  moduleSchema,
  slugify,
  updateModule,
  useCatalogMutation,
  type AdminCatalog,
  type AdminModule,
  type ModuleInput,
} from '../../../features/admin/catalogApi';
import { DIMENSION_LABELS } from '../../../features/catalog/dimensions';
import { errorMessage } from '../../../lib/api/errors';
import { AreasEditor } from './AreasEditor';

type Errors = Partial<Record<keyof ModuleInput, string>>;

function parseTags(raw: string): string[] {
  return raw
    .split(',')
    .map((tag) => tag.trim())
    .filter(Boolean);
}

/** Create a module in `skillKey`, or edit `module`. Mount it to open it. */
export function ModuleFormModal({
  catalog,
  skillKey,
  module,
  onClose,
}: {
  catalog: AdminCatalog;
  skillKey: string;
  module?: AdminModule;
  onClose: () => void;
}) {
  const editing = Boolean(module);
  const siblings = catalog.skills.find((s) => s.key === skillKey)?.modules ?? [];
  const [form, setForm] = useState<ModuleInput>({
    key: module?.key ?? '',
    skill: module?.skill ?? skillKey,
    title: module?.title ?? '',
    description: module?.description ?? '',
    tags: module?.tags ?? [],
    dimensions: module?.dimensions ?? [],
    order: module?.order ?? (Math.max(0, ...siblings.map((m) => m.order)) + 10),
    areas: module?.areas ?? [],
  });
  const [tagText, setTagText] = useState((module?.tags ?? []).join(', '));
  const [keyTouched, setKeyTouched] = useState(editing);
  const [errors, setErrors] = useState<Errors>({});

  const save = useCatalogMutation(
    (values: ModuleInput) => {
      if (!module) return createModule(values);
      // The key is fixed once created, so it is not sent on edit.
      return updateModule(module.key, {
        skill: values.skill,
        title: values.title,
        description: values.description,
        tags: values.tags,
        dimensions: values.dimensions,
        order: values.order,
        areas: values.areas,
      });
    },
    {
      onSuccess: () => {
        toast.success(editing ? 'Module updated.' : 'Module created. Add bank questions, then publish it.');
        onClose();
      },
      onError: (error) => toast.error(errorMessage(error)),
    },
  );

  const set = <K extends keyof ModuleInput>(field: K, value: ModuleInput[K]) =>
    setForm((current) => ({ ...current, [field]: value }));

  const submit = () => {
    const parsed = moduleSchema.safeParse({ ...form, tags: parseTags(tagText) });
    if (!parsed.success) {
      const next: Errors = {};
      for (const issue of parsed.error.issues) {
        const field = issue.path[0] as keyof ModuleInput;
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
      size="lg"
      title={editing ? `Edit ${module?.title}` : 'New module'}
      description="A module is one kind of practice inside a skill."
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button loading={save.isPending} onClick={submit}>
            {editing ? 'Save changes' : 'Create module'}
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
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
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
            hint={editing ? 'Fixed once created.' : 'Cannot be changed later.'}
            onChange={(event) => {
              setKeyTouched(true);
              set('key', event.target.value.toLowerCase());
            }}
          />
          <Select
            label="Skill"
            value={form.skill}
            error={errors.skill}
            onChange={(value) => set('skill', value)}
            options={catalog.skills.map((s) => ({ value: s.key, label: s.title }))}
          />
        </div>

        <Textarea
          label="Description"
          value={form.description}
          maxLength={300}
          rows={2}
          error={errors.description}
          onChange={(event) => set('description', event.target.value)}
        />

        <MultiSelect
          label="Scored dimensions"
          placeholder="Choose the dimensions"
          hint="What practice and tests in this module count towards in the RCI."
          error={errors.dimensions}
          values={form.dimensions}
          options={catalog.dimensions.map((d) => ({ value: d, label: DIMENSION_LABELS[d] ?? d }))}
          onChange={(dimensions) => set('dimensions', dimensions)}
        />

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-[minmax(0,1fr)_10rem]">
          <Input
            label="Tags"
            value={tagText}
            maxLength={200}
            error={errors.tags}
            hint="Comma-separated, up to 6."
            onChange={(event) => setTagText(event.target.value)}
          />
          <Input
            label="Display order"
            type="number"
            min={0}
            max={9999}
            value={form.order}
            error={errors.order}
            onChange={(event) => set('order', Number(event.target.value))}
          />
        </div>

        <AreasEditor areas={form.areas} error={errors.areas} onChange={(areas) => set('areas', areas)} />
        <button type="submit" hidden />
      </form>
    </Modal>
  );
}
