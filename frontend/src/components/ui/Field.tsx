import type { InputHTMLAttributes, TextareaHTMLAttributes } from 'react';
import { useId } from 'react';

import { cn } from '../../lib/cn';
import { CONTROL, Shell } from './FieldShell';

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  hint?: string;
  error?: string;
}

export function Input({ label, hint, error, className, id, ...rest }: InputProps) {
  const generated = useId();
  const fieldId = id ?? generated;
  return (
    <Shell id={fieldId} label={label} hint={hint} error={error}>
      <input
        {...rest}
        id={fieldId}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? `${fieldId}-error` : undefined}
        className={cn(CONTROL, error && 'border-danger focus:border-danger', className)}
      />
    </Shell>
  );
}

interface TextareaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label: string;
  hint?: string;
  error?: string;
}

export function Textarea({ label, hint, error, className, id, ...rest }: TextareaProps) {
  const generated = useId();
  const fieldId = id ?? generated;
  return (
    <Shell id={fieldId} label={label} hint={hint} error={error}>
      <textarea
        {...rest}
        id={fieldId}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? `${fieldId}-error` : undefined}
        className={cn(CONTROL, 'min-h-32 resize-y leading-relaxed', error && 'border-danger', className)}
      />
    </Shell>
  );
}

// Dropdowns are their own components; re-exported so forms import every field from here.
export { MultiSelect, Select } from './Select';
