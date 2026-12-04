import { Plus, Trash2 } from 'lucide-react';

import { Button } from '../../../components/ui/Button';
import { IconButton } from '../../../components/ui/IconButton';
import { slugify, type Area } from '../../../features/admin/catalogApi';

const INPUT =
  'min-h-11 w-full rounded-xl border border-border bg-surface px-3 text-sm text-fg outline-none ' +
  'focus:border-ring focus:ring-2 focus:ring-ring/25';

/** Unique key for a new title among `taken`: "Tenses" -> "tenses", "tenses_2"... */
function keyFor(title: string, taken: string[]): string {
  const base = slugify(title) || 'item';
  let key = base;
  for (let n = 2; taken.includes(key); n += 1) key = `${base}_${n}`.slice(0, 40);
  return key;
}

/**
 * The analytics tree under a module (Module -> Area -> Topic). Questions are
 * tagged with an area and topic, and results roll up along this tree. Keys
 * are derived from titles and kept once saved, so renaming is safe.
 */
export function AreasEditor({
  areas,
  onChange,
  error,
}: {
  areas: Area[];
  onChange: (areas: Area[]) => void;
  error?: string;
}) {
  const setArea = (index: number, area: Area) => onChange(areas.map((a, i) => (i === index ? area : a)));

  return (
    <fieldset>
      <legend className="mb-1.5 text-sm font-medium text-fg">Areas and topics</legend>
      <p className="mb-3 text-xs text-fg-subtle">
        {'For analytics: results roll up Question -> Topic -> Area -> Module. Optional.'}
      </p>
      <div className="space-y-3">
        {areas.map((area, index) => (
          <div key={area.key} className="rounded-xl border border-border p-3">
            <div className="flex items-center gap-2">
              <input
                className={INPUT}
                aria-label={`Area ${index + 1} title`}
                value={area.title}
                maxLength={60}
                placeholder="Area, e.g. Tenses"
                onChange={(event) => setArea(index, { ...area, title: event.target.value })}
              />
              <IconButton icon={Trash2} label={`Remove area ${area.title || index + 1}`} tone="danger" onClick={() => onChange(areas.filter((_, i) => i !== index))} />
            </div>
            <ul className="mt-2 space-y-2 border-l border-border pl-3">
              {area.topics.map((topic, t) => (
                <li key={topic.key} className="flex items-center gap-2">
                  <input
                    className={INPUT}
                    aria-label={`Topic ${t + 1} of ${area.title || 'area'}`}
                    value={topic.title}
                    maxLength={60}
                    placeholder="Topic, e.g. Present perfect"
                    onChange={(event) =>
                      setArea(index, {
                        ...area,
                        topics: area.topics.map((x, i) => (i === t ? { ...x, title: event.target.value } : x)),
                      })
                    }
                  />
                  <IconButton icon={Trash2} label={`Remove topic ${topic.title || t + 1}`} tone="danger" onClick={() => setArea(index, { ...area, topics: area.topics.filter((_, i) => i !== t) })} />
                </li>
              ))}
            </ul>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="mt-2"
              onClick={() =>
                setArea(index, {
                  ...area,
                  topics: [...area.topics, { key: keyFor(`topic ${area.topics.length + 1}`, area.topics.map((x) => x.key)), title: '' }],
                })
              }
            >
              <Plus className="size-4" aria-hidden /> Topic
            </Button>
          </div>
        ))}
      </div>
      <Button
        type="button"
        variant="secondary"
        size="sm"
        className="mt-3"
        onClick={() =>
          onChange([...areas, { key: keyFor(`area ${areas.length + 1}`, areas.map((a) => a.key)), title: '', topics: [] }])
        }
      >
        <Plus className="size-4" aria-hidden /> Add area
      </Button>
      {error && <p className="mt-1.5 text-xs text-danger">{error}</p>}
    </fieldset>
  );
}
