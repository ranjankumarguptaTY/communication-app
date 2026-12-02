import { cn } from '../../lib/cn';

type Tone = 'primary' | 'success' | 'warning' | 'danger' | 'accent';

const FILLS: Record<Tone, string> = {
  primary: 'bg-primary',
  success: 'bg-success',
  warning: 'bg-warning',
  danger: 'bg-danger',
  accent: 'bg-accent',
};

interface ProgressBarProps {
  value: number;
  max?: number;
  tone?: Tone;
  label?: string;
  valueLabel?: string;
  /** draws a target marker, e.g. the 80% unlock gate */
  threshold?: number;
  className?: string;
}

export function ProgressBar({
  value,
  max = 100,
  tone = 'primary',
  label,
  valueLabel,
  threshold,
  className,
}: ProgressBarProps) {
  const pct = max > 0 ? Math.min(100, Math.max(0, (value / max) * 100)) : 0;

  return (
    <div className={cn('w-full', className)}>
      {(label || valueLabel) && (
        <div className="mb-1.5 flex items-baseline justify-between gap-3 text-sm">
          {label && <span className="min-w-0 truncate text-fg-muted">{label}</span>}
          {valueLabel && <span className="font-medium text-fg tabular-nums">{valueLabel}</span>}
        </div>
      )}
      <div
        role="progressbar"
        aria-valuenow={Math.round(value)}
        aria-valuemin={0}
        aria-valuemax={max}
        aria-label={label}
        className="relative h-2 w-full overflow-hidden rounded-full bg-track"
      >
        <div
          className={cn('h-full rounded-full transition-[width] duration-500 ease-out', FILLS[tone])}
          style={{ width: `${pct}%` }}
        />
        {threshold !== undefined && (
          <span
            aria-hidden
            className="absolute top-0 h-full w-0.5 bg-fg-subtle/60"
            style={{ left: `${Math.min(100, (threshold / max) * 100)}%` }}
          />
        )}
      </div>
    </div>
  );
}
