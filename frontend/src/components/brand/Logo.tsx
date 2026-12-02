import { cn } from '../../lib/cn';
import { APP_NAME } from '../../lib/config';

export function Logo({ className, compact = false }: { className?: string; compact?: boolean }) {
  return (
    <span className={cn('inline-flex items-center gap-2', className)}>
      <svg viewBox="0 0 32 32" className="size-7 shrink-0" aria-hidden>
        <rect width="32" height="32" rx="9" fill="var(--color-primary)" />
        <path
          d="M9 22.5 15.1 9.5h2L23 22.5h-2.8l-1.3-3h-5.9l-1.3 3H9Zm4.9-5.4h4.2L16 12.3l-2.1 4.8Z"
          fill="var(--color-fg-on-primary)"
        />
      </svg>
      {!compact && (
        <span className="font-display text-xl font-semibold tracking-tight text-fg">{APP_NAME}</span>
      )}
    </span>
  );
}
