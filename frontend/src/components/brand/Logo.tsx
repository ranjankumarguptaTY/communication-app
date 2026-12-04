import { cn } from '../../lib/cn';
import { APP_NAME } from '../../lib/config';

/**
 * The mark: a speech bubble holding a rising bar chart - communication that is
 * measured. Both colours come from theme tokens, so it follows every theme.
 */
export function Logo({ className, compact = false }: { className?: string; compact?: boolean }) {
  return (
    <span className={cn('inline-flex items-center gap-2', className)}>
      <svg viewBox="0 0 32 32" className="size-7 shrink-0" aria-hidden>
        <path
          d="M6 3h20a3 3 0 0 1 3 3v15a3 3 0 0 1-3 3H14.8l-6.1 4.7A1 1 0 0 1 7.1 28l.2-4H6a3 3 0 0 1-3-3V6a3 3 0 0 1 3-3Z"
          fill="var(--color-primary)"
        />
        <g fill="var(--color-fg-on-primary)">
          <rect x="9" y="15.5" width="3.4" height="4.5" rx="1.2" />
          <rect x="14.3" y="12" width="3.4" height="8" rx="1.2" />
          <rect x="19.6" y="7.5" width="3.4" height="12.5" rx="1.2" />
        </g>
      </svg>
      {!compact && (
        <span className="font-display text-lg font-semibold tracking-tight text-fg sm:text-xl">
          {APP_NAME}
        </span>
      )}
    </span>
  );
}
