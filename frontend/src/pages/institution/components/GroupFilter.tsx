import { Select } from '../../../components/ui/Field';
import type { Group } from '../../../features/institution/api';

export function GroupFilter({
  groups,
  value,
  onChange,
}: {
  groups: Group[];
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <div className="w-full">
      <Select
        label="Batch"
        value={value}
        onChange={(value) => onChange(value)}
        options={[
          { value: '', label: 'All batches' },
          ...groups.map((group) => ({ value: group.id, label: group.name })),
        ]}
      />
    </div>
  );
}
