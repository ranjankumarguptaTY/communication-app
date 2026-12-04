import { useId } from 'react';

import { Shell } from './FieldShell';
import { Picker, type PickOption } from './select/Picker';

export type { PickOption as SelectOption } from './select/Picker';

interface CommonProps {
  label: string;
  options: PickOption[];
  hint?: string;
  error?: string;
  /** keep the label for screen readers only (table cells, inline answers) */
  hideLabel?: boolean;
  /** extra label classes, e.g. 'md:sr-only' */
  labelClassName?: string;
  placeholder?: string;
  disabled?: boolean;
  size?: 'sm' | 'md';
  /** force the search box on or off (on by default for long lists) */
  searchable?: boolean;
  id?: string;
  className?: string;
}

/** Pick one value from a list, in the app's own glass dropdown. */
export function Select({
  value,
  onChange,
  placeholder = 'Choose...',
  ...props
}: CommonProps & { value: string; onChange: (value: string) => void }) {
  const generated = useId();
  const id = props.id ?? generated;
  const current = props.options.find((o) => o.value === value);
  return (
    <Shell id={id} label={props.label} hint={props.hint} error={props.error} hideLabel={props.hideLabel} labelClassName={props.labelClassName}>
      <Picker
        id={id}
        multi={false}
        options={props.options}
        selected={[value]}
        onPick={onChange}
        display={current?.label ?? placeholder}
        showingPlaceholder={!current}
        labelled
        describedBy={props.error ? `${id}-error` : undefined}
        invalid={Boolean(props.error)}
        disabled={props.disabled}
        size={props.size ?? 'md'}
        searchable={props.searchable}
        className={props.className}
      />
    </Shell>
  );
}

/**
 * Pick any number of values. The closed control lists the first few and a
 * count; the open list has check boxes, Select all and Clear.
 */
export function MultiSelect({
  values,
  onChange,
  placeholder = 'None selected',
  max,
  ...props
}: CommonProps & {
  values: string[];
  onChange: (values: string[]) => void;
  /** at most this many may be picked */
  max?: number;
}) {
  const generated = useId();
  const id = props.id ?? generated;
  const chosen = props.options.filter((o) => values.includes(o.value));
  const full = max !== undefined && values.length >= max;
  const options = full ? props.options.map((o) => (values.includes(o.value) ? o : { ...o, disabled: true })) : props.options;
  const display =
    chosen.length === 0
      ? placeholder
      : chosen.length <= 2
        ? chosen.map((o) => o.label).join(', ')
        : `${chosen
            .slice(0, 2)
            .map((o) => o.label)
            .join(', ')} +${chosen.length - 2}`;

  return (
    <Shell id={id} label={props.label} hint={props.hint} error={props.error} hideLabel={props.hideLabel} labelClassName={props.labelClassName}>
      <Picker
        id={id}
        multi
        options={options}
        selected={values}
        onPick={(value) => onChange(values.includes(value) ? values.filter((v) => v !== value) : [...values, value])}
        onSetAll={(all) => onChange(max === undefined ? all : all.slice(0, max))}
        display={display}
        showingPlaceholder={chosen.length === 0}
        labelled
        describedBy={props.error ? `${id}-error` : undefined}
        invalid={Boolean(props.error)}
        disabled={props.disabled}
        size={props.size ?? 'md'}
        searchable={props.searchable}
        className={props.className}
      />
    </Shell>
  );
}
