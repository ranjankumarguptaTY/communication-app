import { ArrowLeft, ChevronRight } from 'lucide-react';
import { Link } from 'react-router';

import { cn } from '../../lib/cn';

/** "<- Somewhere" above a detail page. */
export function BackLink({ to, label, className }: { to: string; label: string; className?: string }) {
  return (
    <Link
      to={to}
      className={cn(
        'mb-3 inline-flex h-8 items-center gap-1.5 text-sm text-fg-muted hover:text-fg pointer-coarse:h-11',
        className,
      )}
    >
      <ArrowLeft className="size-4" aria-hidden /> {label}
    </Link>
  );
}

export interface Crumb {
  label: string;
}

/**
 * A path back up a drill-down (Pass-out year > Branch > Batch). Every step but
 * the last is a button that returns to it.
 */
export function Breadcrumb({
  items,
  onSelect,
  label,
  className,
}: {
  items: Crumb[];
  onSelect: (index: number) => void;
  label: string;
  className?: string;
}) {
  return (
    <nav aria-label={label} className={cn('no-scrollbar -mx-1 min-w-0 overflow-x-auto px-1', className)}>
      <ol className="flex items-center gap-1 text-sm whitespace-nowrap">
        {items.map((item, i) => (
          <li key={i} className="flex items-center gap-1">
            {i > 0 && <ChevronRight className="size-4 shrink-0 text-fg-subtle" aria-hidden />}
            {i === items.length - 1 ? (
              <span aria-current="page" className="max-w-64 truncate font-semibold text-fg">
                {item.label}
              </span>
            ) : (
              <button
                type="button"
                className="h-8 max-w-48 truncate rounded-lg px-1.5 text-primary hover:underline pointer-coarse:h-11"
                onClick={() => onSelect(i)}
              >
                {item.label}
              </button>
            )}
          </li>
        ))}
      </ol>
    </nav>
  );
}
