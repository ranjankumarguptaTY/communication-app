import type { LucideIcon } from 'lucide-react';
import { useEffect, useId, useRef, type KeyboardEvent, type ReactNode } from 'react';

import { cn } from '../../lib/cn';
import { BottomSlot, FrameProvider, GUTTER, useSlots } from './PageFrame';

/** One option of a tab row or a segmented switch; the selected one is filled. */
export function pillClass(selected: boolean, className?: string): string {
  return cn(
    'inline-flex h-7 shrink-0 items-center justify-center gap-1.5 rounded-lg px-3 text-[0.8125rem] font-medium whitespace-nowrap transition pointer-coarse:h-11',
    selected ? 'bg-primary text-fg-on-primary shadow-sm' : 'text-fg-muted hover:bg-surface-2 hover:text-fg',
    className,
  );
}

/** The glass strip that holds tabs or segments. */
export const STRIP = 'glass inline-flex gap-0.5 rounded-xl p-0.5';

export interface TabItem<K extends string> {
  key: K;
  label: string;
  icon?: LucideIcon;
  /** e.g. a count shown after the label */
  badge?: ReactNode;
}

interface TabBarProps<K extends string> {
  tabs: TabItem<K>[];
  value: K;
  onChange: (key: K) => void;
  /** what the tabs choose between, for screen readers */
  label: string;
  /** prefix for tab / panel ids, so a TabbedPage can link them */
  idBase?: string;
  className?: string;
}

/**
 * One row of tabs in a glass strip. It never wraps: on a narrow screen it
 * scrolls sideways inside itself. Arrow keys, Home and End move between tabs.
 */
export function TabBar<K extends string>({ tabs, value, onChange, label, idBase, className }: TabBarProps<K>) {
  const ownId = useId();
  const base = idBase ?? ownId;
  const refs = useRef<(HTMLButtonElement | null)[]>([]);
  const selectedIndex = tabs.findIndex((t) => t.key === value);

  // Keep the selected tab visible when the row scrolls sideways on a phone.
  useEffect(() => {
    refs.current[selectedIndex]?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  }, [selectedIndex]);

  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    const current = selectedIndex;
    const last = tabs.length - 1;
    const next =
      event.key === 'ArrowRight' ? (current >= last ? 0 : current + 1)
      : event.key === 'ArrowLeft' ? (current <= 0 ? last : current - 1)
      : event.key === 'Home' ? 0
      : event.key === 'End' ? last
      : null;
    if (next === null) return;
    event.preventDefault();
    const tab = tabs[next];
    if (!tab) return;
    onChange(tab.key);
    refs.current[next]?.focus();
  };

  return (
    <div className={cn('no-scrollbar overflow-x-auto', className)}>
      <div
        role="tablist"
        aria-label={label}
        onKeyDown={onKeyDown}
        className={cn(STRIP, 'min-w-full sm:min-w-0')}
      >
        {tabs.map((tab, i) => {
          const selected = tab.key === value;
          return (
            <button
              key={tab.key}
              ref={(el) => {
                refs.current[i] = el;
              }}
              id={`${base}-tab-${tab.key}`}
              type="button"
              role="tab"
              aria-selected={selected}
              aria-controls={`${base}-panel`}
              tabIndex={selected ? 0 : -1}
              onClick={() => onChange(tab.key)}
              className={pillClass(selected, 'grow sm:grow-0')}
            >
              {tab.icon && <tab.icon className="size-4 shrink-0" aria-hidden />}
              {tab.label}
              {tab.badge}
            </button>
          );
        })}
      </div>
    </div>
  );
}

/**
 * A small either/or switch (e.g. "By test | By component") that looks like a
 * tab row but is a radio group: it changes a setting, not the page section.
 */
export function Segmented<K extends string>({
  options,
  value,
  onChange,
  label,
  className,
}: {
  options: TabItem<K>[];
  value: K;
  onChange: (key: K) => void;
  label: string;
  className?: string;
}) {
  return (
    <div role="radiogroup" aria-label={label} className={cn(STRIP, className)}>
      {options.map((option) => (
        <button
          key={option.key}
          type="button"
          role="radio"
          aria-checked={option.key === value}
          onClick={() => onChange(option.key)}
          className={pillClass(option.key === value)}
        >
          {option.icon && <option.icon className="size-4 shrink-0" aria-hidden />}
          {option.label}
        </button>
      ))}
    </div>
  );
}

interface TabbedPageProps<K extends string> extends Omit<TabBarProps<K>, 'idBase' | 'className'> {
  /** the page title block (usually <PageHeader />) */
  header: ReactNode;
  /** content of the selected tab */
  children: ReactNode;
  /** max width of the page, e.g. 'max-w-5xl' (default full width of the shell) */
  width?: string;
}

/**
 * A page whose title and tab row stay pinned while only the tab's content
 * scrolls beneath them. It fills the app shell's main area, so the page
 * itself never scrolls.
 */
export function TabbedPage<K extends string>({ header, children, width = 'max-w-7xl', ...bar }: TabbedPageProps<K>) {
  const idBase = useId();
  const { slots, setTop, setBottom } = useSlots();
  return (
    // Tall screens: title + tab row fixed, the panel scrolls. Short (landscape
    // phone) screens: everything scrolls together and only the tab row sticks.
    // A panel's toolbar (<Toolbar>) lands on the tab row, its pagination below.
    <FrameProvider value={slots}>
      <div className="absolute inset-0 flex flex-col short:block short:overflow-y-auto short:overscroll-contain">
        {/* Row 1: heading and subheading on one line. */}
        <div className={cn('shrink-0 pt-3 sm:pt-4 short:pt-2', GUTTER)}>
          <div className={cn('mx-auto w-full *:mb-2', width)}>{header}</div>
        </div>
        {/* Row 2: tabs on the left, the panel's toolbar (search, filters,
            buttons) on the right. Only this row sticks on short screens. */}
        <div className={cn('z-10 shrink-0 pb-2 short:sticky short:top-0 short:pt-1', GUTTER)}>
          <div className={cn('mx-auto flex w-full flex-wrap items-center gap-x-3 gap-y-2', width)}>
            <TabBar {...bar} idBase={idBase} className="max-w-full min-w-0" />
            <div ref={setTop} className="flex min-w-0 flex-[1_1_14rem] empty:hidden" />
          </div>
        </div>
        <div
          id={`${idBase}-panel`}
          role="tabpanel"
          aria-labelledby={`${idBase}-tab-${bar.value}`}
          tabIndex={0}
          className="min-h-0 flex-1 overflow-y-auto overscroll-contain focus-visible:outline-none short:overflow-visible"
        >
          <div className={cn('pt-1 pb-3', GUTTER)}>
            <div className={cn('mx-auto w-full', width)}>{children}</div>
          </div>
        </div>
        <BottomSlot setRef={setBottom} width={width} />
      </div>
    </FrameProvider>
  );
}
