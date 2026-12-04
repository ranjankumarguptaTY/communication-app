import type { LucideIcon } from 'lucide-react';
import { Search, SlidersHorizontal, X } from 'lucide-react';
import { useId, useState, type ComponentProps, type ReactNode } from 'react';

import { cn } from '../../lib/cn';
import { Button } from './Button';
import { Modal } from './Modal';
import { Pinned, useInFrame } from './PageFrame';

/**
 * One row above a list: search on the left, a Filters button, then the
 * page's actions on the right. On a phone the action labels fold into icons
 * so everything still fits on one line. Inside a fixed page (FixedPage,
 * TabbedPage) it moves up onto the title or tab row and stays there.
 */
export function Toolbar({ children, actions, className }: { children?: ReactNode; actions?: ReactNode; className?: string }) {
  const pinned = useInFrame();
  return (
    <Pinned to="top">
      <div className={cn('flex min-w-0 items-center gap-2', pinned ? 'w-full' : 'mb-3', className)}>
        {children}
        {actions && <div className="ml-auto flex shrink-0 items-center gap-2">{actions}</div>}
      </div>
    </Pinned>
  );
}

/** A compact search input with an icon and a clear button. */
export function SearchBox({
  value,
  onChange,
  placeholder = 'Search',
  label = 'Search',
  maxLength = 80,
  className,
}: {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  label?: string;
  maxLength?: number;
  className?: string;
}) {
  const id = useId();
  return (
    <div className={cn('relative min-w-0 flex-1 sm:max-w-xs', className)}>
      <label htmlFor={id} className="sr-only">
        {label}
      </label>
      <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-fg-subtle" aria-hidden />
      <input
        id={id}
        type="search"
        value={value}
        maxLength={maxLength}
        autoComplete="off"
        placeholder={placeholder}
        onChange={(e) => onChange(e.target.value)}
        className="h-9 w-full rounded-full border border-border bg-surface pr-9 pl-9 text-sm text-fg transition outline-none placeholder:text-fg-subtle focus:border-ring focus:ring-2 focus:ring-ring/25 pointer-coarse:h-11 [&::-webkit-search-cancel-button]:hidden"
      />
      {value && (
        <button
          type="button"
          aria-label="Clear search"
          onClick={() => onChange('')}
          className="absolute top-1/2 right-1 grid size-7 -translate-y-1/2 place-items-center rounded-full text-fg-subtle hover:bg-surface-2 hover:text-fg pointer-coarse:size-9"
        >
          <X className="size-3.5" aria-hidden />
        </button>
      )}
    </div>
  );
}

/**
 * A Filters button showing how many filters are on; the filters themselves
 * (usually <Select>s) sit in a modal so the toolbar stays one line.
 */
export function FilterMenu({
  active,
  onClear,
  children,
  title = 'Filters',
}: {
  /** number of filters currently set */
  active: number;
  onClear: () => void;
  children: ReactNode;
  title?: string;
}) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <Button
        variant="secondary"
        size="sm"
        aria-label={active ? `${title} (${active} on)` : title}
        onClick={() => setOpen(true)}
        className={cn('shrink-0', active > 0 && 'border-primary text-primary')}
      >
        <SlidersHorizontal className="size-4" aria-hidden />
        <span className="hidden sm:inline">{title}</span>
        {active > 0 && (
          <span className="grid size-4.5 place-items-center rounded-full bg-primary text-[0.625rem] font-semibold text-fg-on-primary">
            {active}
          </span>
        )}
      </Button>
      <Modal
        open={open}
        onClose={() => setOpen(false)}
        title={title}
        footer={
          <>
            <Button variant="ghost" size="sm" disabled={active === 0} onClick={onClear}>
              Clear all
            </Button>
            <Button size="sm" onClick={() => setOpen(false)}>
              Done
            </Button>
          </>
        }
      >
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">{children}</div>
      </Modal>
    </>
  );
}

/** A toolbar button: icon always, label from `sm` up (the label stays the accessible name). */
export function ToolbarButton({
  icon: Icon,
  label,
  size = 'sm',
  ...rest
}: { icon: LucideIcon; label: string } & Omit<ComponentProps<typeof Button>, 'children'>) {
  return (
    <Button size={size} aria-label={label} title={label} {...rest}>
      <Icon className="size-4" aria-hidden />
      <span className="hidden sm:inline">{label}</span>
    </Button>
  );
}

/** How many of these filter values are set (ignores empty strings). */
export function countActive(values: Record<string, unknown>): number {
  return Object.values(values).filter((v) => v !== undefined && v !== null && v !== '').length;
}
