import type { ReactNode } from 'react';

export const CONTROL =
  'w-full rounded-xl border border-border bg-surface px-3 py-2 text-sm text-fg pointer-coarse:py-2.5 ' +
  'placeholder:text-fg-subtle transition outline-none focus:border-ring ' +
  'focus:ring-2 focus:ring-ring/25 disabled:opacity-60';

/** Label, control, then the error or hint. The label's id is `${id}-label`. */
export function Shell({
  id,
  label,
  hint,
  error,
  hideLabel = false,
  labelClassName,
  children,
}: {
  id: string;
  label: string;
  hint?: string;
  error?: string;
  /** keep the label for screen readers only (e.g. a dropdown in a table cell) */
  hideLabel?: boolean;
  /** extra label classes, e.g. 'md:sr-only' to hide it from md up */
  labelClassName?: string;
  children: ReactNode;
}) {
  return (
    <div className="w-full">
      <label
        id={`${id}-label`}
        htmlFor={id}
        className={hideLabel ? 'sr-only' : ['mb-1 block text-xs font-medium text-fg-muted', labelClassName].filter(Boolean).join(' ')}
      >
        {label}
      </label>
      {children}
      {error ? (
        <p id={`${id}-error`} role="alert" className="mt-1 text-xs text-danger">
          {error}
        </p>
      ) : (
        hint && <p className="mt-1 text-xs text-fg-subtle">{hint}</p>
      )}
    </div>
  );
}
