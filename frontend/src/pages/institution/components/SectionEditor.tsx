import { Trash2 } from 'lucide-react';
import { useState } from 'react';

import { Badge } from '../../../components/ui/Badge';
import { Button } from '../../../components/ui/Button';
import { Input, Select } from '../../../components/ui/Field';
import { Segmented } from '../../../components/ui/Tabs';
import { IconButton } from '../../../components/ui/IconButton';
import { useCatalog } from '../../../features/catalog/api';
import { DIFFICULTIES } from '../../../features/questions/types';
import { useAvailable, usePicker, type PickerFilters, type SectionInput } from '../../../features/tests/staffApi';
import { cn } from '../../../lib/cn';
import { useDebounced } from '../../../lib/useDebounced';

const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

/** Hand-pick approved questions from the bank. */
type Props = { section: SectionInput; course: string; onChange: (s: SectionInput) => void };

function ManualPicker({ section, course, onChange }: Props) {
  const catalog = useCatalog();
  const [filters, setFilters] = useState<PickerFilters>({});
  const [page, setPage] = useState(1);
  const search = useDebounced(filters.search ?? '');
  const list = usePicker({ ...filters, search, course }, page);
  const component = catalog.data?.skills.find((s) => s.key === filters.component);
  const chosen = new Set(section.question_ids);

  const toggle = (id: string) =>
    onChange({
      ...section,
      question_ids: chosen.has(id) ? section.question_ids.filter((q) => q !== id) : [...section.question_ids, id],
    });

  return (
    <div className="space-y-3">
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
        <Input
          label="Search"
          value={filters.search ?? ''}
          onChange={(e) => {
            setFilters({ ...filters, search: e.target.value });
            setPage(1);
          }}
        />
        <Select
          label="Skill"
          value={filters.component ?? ''}
          onChange={(value) => {
            setFilters({ ...filters, component: value, module: '' });
            setPage(1);
          }}
          options={[{ value: '', label: 'All' }, ...(catalog.data?.skills ?? []).map((s) => ({ value: s.key, label: s.title }))]}
        />
        <Select
          label="Module"
          value={filters.module ?? ''}
          disabled={!component}
          onChange={(value) => {
            setFilters({ ...filters, module: value });
            setPage(1);
          }}
          options={[{ value: '', label: 'All' }, ...(component?.modules ?? []).map((m) => ({ value: m.key, label: m.title }))]}
        />
      </div>
      <ul className="max-h-72 space-y-1 overflow-y-auto rounded-xl border border-border p-1">
        {(list.data?.items ?? []).map((q) => (
          <li key={q.id}>
            <label
              className={cn(
                'flex min-h-11 cursor-pointer items-start gap-3 rounded-lg px-3 py-2 text-sm',
                chosen.has(q.id) ? 'bg-primary-soft' : 'hover:bg-surface-2',
              )}
            >
              <input type="checkbox" className="mt-0.5 size-4 accent-primary" checked={chosen.has(q.id)} onChange={() => toggle(q.id)} />
              <span className="min-w-0 flex-1 break-words text-fg">{q.question_title}</span>
              <span className="hidden shrink-0 gap-1 sm:flex">
                <Badge tone="info">{q.type_label}</Badge>
                <Badge>{capital(q.difficulty_level)}</Badge>
              </span>
            </label>
          </li>
        ))}
        {list.data?.items.length === 0 && <li className="px-3 py-6 text-center text-sm text-fg-muted">No approved questions match.</li>}
      </ul>
      <div className="flex items-center justify-between gap-2 text-sm text-fg-muted">
        <span>{section.question_ids.length} selected</span>
        {list.data && list.data.pages > 1 && (
          <span className="flex items-center gap-2">
            <Button size="sm" variant="ghost" disabled={page <= 1} onClick={() => setPage(page - 1)}>
              Previous
            </Button>
            {page}/{list.data.pages}
            <Button size="sm" variant="ghost" disabled={page >= list.data.pages} onClick={() => setPage(page + 1)}>
              Next
            </Button>
          </span>
        )}
      </div>
    </div>
  );
}

/** Rules: how many easy, medium and hard questions to draw, from where. */
function AutomaticRules({ section, course, onChange }: Props) {
  const catalog = useCatalog();
  const rules = section.rules ?? { counts: { easy: 0, medium: 0, hard: 0 } };
  const { counts, ...where } = rules;
  const available = useAvailable(where, course);
  const component = catalog.data?.skills.find((s) => s.key === rules.component);
  const setRules = (changes: Partial<typeof rules>) => onChange({ ...section, rules: { ...rules, ...changes } });

  return (
    <div className="space-y-3">
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
        <Select
          label="Skill"
          value={rules.component ?? ''}
          onChange={(value) => setRules({ component: value || null, module: null, area: null, topic: null })}
          options={[{ value: '', label: 'Any skill' }, ...(catalog.data?.skills ?? []).map((s) => ({ value: s.key, label: s.title }))]}
        />
        <Select
          label="Module"
          value={rules.module ?? ''}
          disabled={!component}
          onChange={(value) => setRules({ module: value || null, area: null, topic: null })}
          options={[{ value: '', label: 'Any module' }, ...(component?.modules ?? []).map((m) => ({ value: m.key, label: m.title }))]}
        />
      </div>
      <div className="grid grid-cols-3 gap-2">
        {DIFFICULTIES.map((d) => (
          <Input
            key={d}
            label={capital(d)}
            type="number"
            min={0}
            max={200}
            value={counts[d]}
            hint={available.data ? `${available.data[d]} available` : undefined}
            error={available.data && counts[d] > available.data[d] ? 'Not enough' : undefined}
            onChange={(e) => setRules({ counts: { ...counts, [d]: Math.max(0, Number(e.target.value)) } })}
          />
        ))}
      </div>
      <p className="text-xs text-fg-subtle">Each student gets the same questions, drawn once when the test is saved.</p>
    </div>
  );
}

export function SectionEditor({
  section,
  index,
  course,
  onChange,
  onRemove,
}: {
  section: SectionInput;
  index: number;
  course: string;
  onChange: (s: SectionInput) => void;
  onRemove?: () => void;
}) {
  return (
    <fieldset className="space-y-3 rounded-2xl border border-border p-4">
      <legend className="px-1 text-sm font-semibold text-fg">Section {index + 1}</legend>
      <div className="flex items-end gap-2">
        <div className="flex-1">
          <Input label="Name" value={section.name} maxLength={80} onChange={(e) => onChange({ ...section, name: e.target.value })} />
        </div>
        {onRemove && (
          <IconButton icon={Trash2} label={`Remove section ${index + 1}`} tone="danger" onClick={onRemove} />
        )}
      </div>
      <Segmented
        label="How questions are chosen"
        options={[
          { key: 'manual' as const, label: 'Pick questions' },
          { key: 'automatic' as const, label: 'Draw at random' },
        ]}
        value={section.mode}
        onChange={(mode) =>
          onChange({
            ...section,
            mode,
            rules: mode === 'automatic' ? (section.rules ?? { counts: { easy: 5, medium: 0, hard: 0 } }) : null,
          })
        }
      />
      {section.mode === 'manual' ? (
        <ManualPicker section={section} course={course} onChange={onChange} />
      ) : (
        <AutomaticRules section={section} course={course} onChange={onChange} />
      )}
    </fieldset>
  );
}
