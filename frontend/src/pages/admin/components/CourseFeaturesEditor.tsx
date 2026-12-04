import { Input } from '../../../components/ui/Field';
import { Select } from '../../../components/ui/Select';
import { Segmented } from '../../../components/ui/Tabs';
import { PERIOD_LABELS, type FeatureGrant, type FeatureInfo, type Period } from '../../../features/courses/api';

const ON_OFF = [
  { key: 'on' as const, label: 'On' },
  { key: 'off' as const, label: 'Off' },
];
const PERIODS = (Object.keys(PERIOD_LABELS) as Period[]).map((p) => ({ value: p, label: PERIOD_LABELS[p] }));

/**
 * One row per feature: on or off for the course and, for features that can be
 * counted, an optional limit per day, week, month or in all. The student menu
 * shows only the features that are on.
 */
export function CourseFeaturesEditor({
  features,
  value,
  onChange,
}: {
  features: FeatureInfo[];
  value: FeatureGrant[];
  onChange: (grants: FeatureGrant[]) => void;
}) {
  const grantOf = (key: string) => value.find((g) => g.feature === key);
  const put = (grant: FeatureGrant) =>
    onChange(features.flatMap((f) => (f.key === grant.feature ? [grant] : value.filter((g) => g.feature === f.key))));
  const remove = (key: string) => onChange(value.filter((g) => g.feature !== key));

  return (
    <fieldset>
      <legend className="text-sm font-medium text-fg">What the course opens</legend>
      <p className="mt-0.5 text-xs text-fg-muted">Students see a menu item only for the features that are on. Leave the limit empty for no limit.</p>
      <ul className="mt-2 divide-y divide-border rounded-xl border border-border">
        {features.map((f) => {
          const grant = grantOf(f.key);
          return (
            <li key={f.key} className="flex flex-col gap-3 p-3 md:flex-row md:items-center">
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium text-fg">{f.label}</p>
                <p className="text-xs text-fg-muted">{f.description}</p>
              </div>
              <div className="flex flex-wrap items-end gap-2">
                <Segmented
                  label={`${f.label} in this course`}
                  options={ON_OFF}
                  value={grant ? 'on' : 'off'}
                  onChange={(v) => (v === 'on' ? put({ feature: f.key, limit: null, period: 'week' }) : remove(f.key))}
                />
                {grant && f.unit && (
                  <>
                    <Input
                      label={`Limit (${f.unit})`}
                      type="number"
                      min={1}
                      max={100000}
                      placeholder="No limit"
                      className="w-28"
                      value={grant.limit == null ? '' : String(grant.limit)}
                      onChange={(e) => {
                        const n = Math.floor(Number(e.target.value));
                        put({ ...grant, limit: e.target.value === '' || !n ? null : Math.min(100000, Math.max(1, n)) });
                      }}
                    />
                    {grant.limit != null && (
                      <div className="w-32">
                        <Select label="Per" value={grant.period} options={PERIODS} onChange={(p) => put({ ...grant, period: p as Period })} />
                      </div>
                    )}
                  </>
                )}
              </div>
            </li>
          );
        })}
      </ul>
    </fieldset>
  );
}
