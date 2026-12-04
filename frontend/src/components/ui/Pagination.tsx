import type { Page } from '../../lib/pagination';
import { Button } from './Button';
import { Pinned } from './PageFrame';

/**
 * Previous / next control for any `Page<T>` response. Hidden when one page fits.
 * `pinned` keeps it under the scrolling list of a fixed page.
 */
export function Pagination<T>({
  data,
  onChange,
  noun = 'items',
  pinned = false,
}: {
  data: Page<T> | undefined;
  onChange: (page: number) => void;
  noun?: string;
  pinned?: boolean;
}) {
  if (!data || data.pages <= 1) return null;
  const nav = (
    <nav aria-label="Pagination" className={pinned ? 'flex items-center justify-between gap-3 py-2' : 'mt-4 flex items-center justify-between gap-3'}>
      <Button variant="secondary" size="sm" disabled={data.page <= 1} onClick={() => onChange(data.page - 1)}>
        Previous
      </Button>
      <p className="text-center text-xs text-fg-muted">
        Page {data.page} of {data.pages}
        <span className="hidden sm:inline">
          {' '}
          | {data.total} {noun}
        </span>
      </p>
      <Button
        variant="secondary"
        size="sm"
        disabled={data.page >= data.pages}
        onClick={() => onChange(data.page + 1)}
      >
        Next
      </Button>
    </nav>
  );
  return pinned ? <Pinned to="bottom">{nav}</Pinned> : nav;
}
