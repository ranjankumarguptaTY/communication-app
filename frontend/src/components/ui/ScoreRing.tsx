import { cn } from '../../lib/cn';

interface ScoreRingProps {
  value: number;
  max: number;
  /** rendered inside the ring, under the number */
  caption?: string;
  label?: string;
  size?: number;
  className?: string;
}

/**
 * Circular score gauge. Scales with its container on small screens by using a
 * viewBox rather than a fixed pixel size.
 */
export function ScoreRing({ value, max, caption, label, size = 180, className }: ScoreRingProps) {
  const radius = 42;
  const circumference = 2 * Math.PI * radius;
  const ratio = max > 0 ? Math.min(1, Math.max(0, value / max)) : 0;

  return (
    <div
      className={cn('relative mx-auto aspect-square w-full', className)}
      style={{ maxWidth: size }}
      role="img"
      aria-label={`${label ?? 'Score'}: ${value} of ${max}`}
    >
      <svg viewBox="0 0 100 100" className="size-full -rotate-90">
        <circle cx="50" cy="50" r={radius} fill="none" stroke="var(--color-track)" strokeWidth="8" />
        <circle
          cx="50"
          cy="50"
          r={radius}
          fill="none"
          stroke="var(--color-primary)"
          strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={circumference * (1 - ratio)}
          className="transition-[stroke-dashoffset] duration-700 ease-out motion-reduce:transition-none"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
        <span className="font-display text-[clamp(1.75rem,8cqw,2.75rem)] leading-none font-semibold text-fg tabular-nums">
          {value}
        </span>
        <span className="mt-1 text-xs text-fg-subtle">of {max}</span>
        {caption && (
          <span className="mt-2 rounded-full bg-primary-soft px-2.5 py-0.5 text-xs font-medium text-primary-soft-fg">
            {caption}
          </span>
        )}
      </div>
    </div>
  );
}
