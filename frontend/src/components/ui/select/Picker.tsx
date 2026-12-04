import { Check, ChevronDown, Search } from 'lucide-react';
import { useCallback, useEffect, useId, useLayoutEffect, useRef, useState, type KeyboardEvent, type ReactNode } from 'react';

import { cn } from '../../../lib/cn';
import { CONTROL } from '../FieldShell';

export interface PickOption {
  value: string;
  label: string;
  /** a second, smaller line under the label */
  hint?: string;
  disabled?: boolean;
}

/** Long lists get a search box. */
const SEARCH_FROM = 8;
const PANEL_MAX = 288;
const GAP = 4;
const EDGE = 8;

interface PickerProps {
  id: string;
  multi: boolean;
  options: PickOption[];
  selected: string[];
  onPick: (value: string) => void;
  /** multi only */
  onSetAll?: (values: string[]) => void;
  /** what the closed control shows */
  display: ReactNode;
  showingPlaceholder: boolean;
  /** `${id}-label` exists when the field has a label */
  labelled: boolean;
  ariaLabel?: string;
  describedBy?: string;
  invalid?: boolean;
  disabled?: boolean;
  size: 'sm' | 'md';
  searchable?: boolean;
  className?: string;
}

/**
 * The shared engine of <Select> and <MultiSelect>: a button that opens a glass
 * list in the browser's top layer (so it floats over modals and scroll areas),
 * with search for long lists, arrow keys, Home/End, Enter, Esc and type-ahead.
 */
export function Picker(props: PickerProps) {
  const { id, multi, options, selected, onPick, onSetAll, display, showingPlaceholder, size, disabled } = props;
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [active, setActive] = useState(0);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);
  const listRef = useRef<HTMLUListElement>(null);
  const searchRef = useRef<HTMLInputElement>(null);
  const listId = useId();
  const searchable = props.searchable ?? options.length > SEARCH_FROM;

  const needle = query.trim().toLowerCase();
  const shown = needle ? options.filter((o) => o.label.toLowerCase().includes(needle)) : options;

  const place = useCallback(() => {
    const trigger = triggerRef.current;
    const panel = panelRef.current;
    if (!trigger || !panel) return;
    const r = trigger.getBoundingClientRect();
    const below = window.innerHeight - r.bottom - EDGE;
    const above = r.top - EDGE;
    const up = below < Math.min(PANEL_MAX, panel.scrollHeight) && above > below;
    const width = Math.min(window.innerWidth - 2 * EDGE, Math.max(r.width, 224));
    panel.style.width = `${width}px`;
    panel.style.left = `${Math.max(EDGE, Math.min(r.left, window.innerWidth - width - EDGE))}px`;
    panel.style.maxHeight = `${Math.min(PANEL_MAX, (up ? above : below) - GAP)}px`;
    panel.style.top = up ? 'auto' : `${r.bottom + GAP}px`;
    panel.style.bottom = up ? `${window.innerHeight - r.top + GAP}px` : 'auto';
  }, []);

  const hide = useCallback((refocus: boolean) => {
    const panel = panelRef.current;
    if (panel?.matches(':popover-open')) panel.hidePopover();
    setOpen(false);
    setQuery('');
    if (refocus) triggerRef.current?.focus();
  }, []);

  const show = () => {
    if (disabled) return;
    const first = options.findIndex((o) => selected.includes(o.value));
    setActive(Math.max(0, first));
    setOpen(true);
    panelRef.current?.showPopover();
  };

  // Place it, focus inside, and follow the trigger while anything scrolls.
  useLayoutEffect(() => {
    if (!open) return;
    place();
    (searchable ? searchRef.current : listRef.current)?.focus({ preventScroll: true });
    const onMove = () => place();
    const onDown = (event: PointerEvent) => {
      const target = event.target as Node;
      if (!panelRef.current?.contains(target) && !triggerRef.current?.contains(target)) hide(false);
    };
    window.addEventListener('resize', onMove);
    window.addEventListener('scroll', onMove, true);
    document.addEventListener('pointerdown', onDown, true);
    return () => {
      window.removeEventListener('resize', onMove);
      window.removeEventListener('scroll', onMove, true);
      document.removeEventListener('pointerdown', onDown, true);
    };
  }, [open, place, hide, searchable]);

  useEffect(() => {
    if (open) listRef.current?.querySelector(`[data-index="${active}"]`)?.scrollIntoView({ block: 'nearest' });
  }, [open, active]);

  const pick = (option: PickOption | undefined) => {
    if (!option || option.disabled) return;
    onPick(option.value);
    if (!multi) hide(true);
  };

  const step = (from: number, by: number) => {
    for (let i = 1; i <= shown.length; i += 1) {
      const next = (from + by * i + shown.length * i) % shown.length;
      if (!shown[next]?.disabled) return next;
    }
    return from;
  };

  const onPanelKey = (event: KeyboardEvent) => {
    const inSearch = event.target === searchRef.current;
    const keys: Record<string, () => void> = {
      ArrowDown: () => setActive((a) => step(a, 1)),
      ArrowUp: () => setActive((a) => step(a, -1)),
      Home: () => setActive(step(-1, 1)),
      End: () => setActive(step(shown.length, -1)),
      Enter: () => pick(shown[active]),
      Escape: () => hide(true),
    };
    if (!inSearch) keys[' '] = () => pick(shown[active]);
    const run = keys[event.key];
    if (run) {
      event.preventDefault();
      run();
    } else if (event.key === 'Tab') {
      hide(false);
    } else if (!searchable && event.key.length === 1) {
      // type-ahead: jump to the next option starting with that letter
      const letter = event.key.toLowerCase();
      const order = [...shown.keys()].map((k) => (active + 1 + k) % shown.length);
      const hit = order.find((i) => shown[i]?.label.toLowerCase().startsWith(letter));
      if (hit !== undefined) setActive(hit);
    }
  };

  const optionId = (i: number) => `${listId}-${i}`;
  const enabled = options.filter((o) => !o.disabled).map((o) => o.value);

  return (
    <>
      <button
        ref={triggerRef}
        id={id}
        type="button"
        role="combobox"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={listId}
        aria-labelledby={props.labelled ? `${id}-label ${id}-value` : undefined}
        aria-label={props.labelled ? undefined : props.ariaLabel}
        aria-describedby={props.describedBy}
        aria-invalid={props.invalid || undefined}
        disabled={disabled}
        onClick={() => (open ? hide(false) : show())}
        onKeyDown={(event) => {
          if (!open && (event.key === 'ArrowDown' || event.key === 'ArrowUp')) {
            event.preventDefault();
            show();
          }
        }}
        className={cn(
          CONTROL,
          'flex items-center gap-2 text-left',
          size === 'sm' && 'py-1.5 text-xs pointer-coarse:py-2.5',
          open && 'border-ring ring-2 ring-ring/25',
          props.invalid && 'border-danger',
          disabled && 'cursor-not-allowed',
          props.className,
        )}
      >
        <span id={`${id}-value`} className={cn('min-w-0 flex-1 truncate', showingPlaceholder && 'text-fg-subtle')}>
          {display}
        </span>
        <ChevronDown
          className={cn('size-4 shrink-0 text-fg-subtle transition motion-reduce:transition-none', open && 'rotate-180')}
          aria-hidden
        />
      </button>

      <div
        ref={panelRef}
        popover="manual"
        onKeyDown={onPanelKey}
        className="glass-strong fixed inset-auto m-0 hidden flex-col overflow-hidden rounded-xl border-0 p-0 text-fg open:flex"
      >
        {searchable && (
          <div className="flex items-center gap-2 border-b border-border px-2.5">
            <Search className="size-4 shrink-0 text-fg-subtle" aria-hidden />
            <input
              ref={searchRef}
              type="text"
              value={query}
              maxLength={60}
              placeholder="Search..."
              aria-label="Search the options"
              aria-controls={listId}
              aria-activedescendant={shown.length ? optionId(active) : undefined}
              onChange={(event) => {
                setQuery(event.target.value);
                setActive(0);
              }}
              className="h-9 min-w-0 flex-1 bg-transparent text-sm text-fg outline-none placeholder:text-fg-subtle pointer-coarse:h-11"
            />
          </div>
        )}
        {multi && onSetAll && (
          <div className="flex items-center justify-between gap-2 border-b border-border px-2.5 py-1 text-xs">
            <span className="text-fg-subtle">{selected.length} selected</span>
            <span className="flex gap-1">
              <button type="button" className="rounded-md px-1.5 py-1 text-primary hover:bg-surface-2" onClick={() => onSetAll(enabled)}>
                Select all
              </button>
              <button
                type="button"
                className="rounded-md px-1.5 py-1 text-fg-muted hover:bg-surface-2 disabled:opacity-40"
                disabled={selected.length === 0}
                onClick={() => onSetAll([])}
              >
                Clear
              </button>
            </span>
          </div>
        )}
        <ul
          ref={listRef}
          id={listId}
          role="listbox"
          tabIndex={-1}
          aria-multiselectable={multi || undefined}
          aria-activedescendant={!searchable && shown.length ? optionId(active) : undefined}
          className="min-h-0 flex-1 overflow-y-auto overscroll-contain p-1 outline-none"
        >
          {shown.map((option, i) => {
            const on = selected.includes(option.value);
            return (
              <li
                key={option.value}
                id={optionId(i)}
                data-index={i}
                role="option"
                aria-selected={on}
                aria-disabled={option.disabled || undefined}
                onMouseDown={(event) => event.preventDefault()}
                onMouseMove={() => active !== i && setActive(i)}
                onClick={() => pick(option)}
                className={cn(
                  'flex cursor-pointer items-center gap-2.5 rounded-lg px-2.5 py-1.5 text-sm pointer-coarse:min-h-11 pointer-coarse:py-2.5',
                  i === active && 'bg-surface-2',
                  on && !multi && 'font-medium text-primary',
                  option.disabled && 'cursor-not-allowed opacity-45',
                )}
              >
                {multi && (
                  <span
                    aria-hidden
                    className={cn(
                      'grid size-4 shrink-0 place-items-center rounded border transition',
                      on ? 'border-primary bg-primary text-fg-on-primary' : 'border-border-strong bg-surface',
                    )}
                  >
                    {on && <Check className="size-3" strokeWidth={3} />}
                  </span>
                )}
                <span className="min-w-0 flex-1">
                  <span className="block break-words">{option.label}</span>
                  {option.hint && <span className="block text-xs font-normal text-fg-subtle">{option.hint}</span>}
                </span>
                {!multi && on && <Check className="size-4 shrink-0" aria-hidden />}
              </li>
            );
          })}
          {shown.length === 0 && <li className="px-2.5 py-2 text-sm text-fg-subtle">No matches</li>}
        </ul>
      </div>
    </>
  );
}
