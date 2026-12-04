import type { ReactNode } from 'react';

/**
 * The page heading: title and subheading on one line (the subheading is cut
 * with "..." when it does not fit; hover shows it whole). On a phone the
 * subheading drops under the title. Page buttons belong in the row below
 * (<Toolbar> / the tab row), not here.
 */
export function PageHeader({
  title,
  description,
  action,
}: {
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <header className="mb-3 flex items-center justify-between gap-3">
      <div className="flex min-w-0 flex-1 flex-col gap-0.5 sm:flex-row sm:items-baseline sm:gap-3">
        <h1 className="shrink-0 font-display text-xl font-semibold text-fg sm:text-2xl">{title}</h1>
        {description && (
          <p title={description} className="min-w-0 text-xs text-fg-muted sm:truncate sm:text-sm short:hidden">
            {description}
          </p>
        )}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </header>
  );
}
