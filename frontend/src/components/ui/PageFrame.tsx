import { createContext, useContext, useState, type ReactNode } from 'react';
import { createPortal } from 'react-dom';

import { cn } from '../../lib/cn';

/**
 * Pinned places of a fixed page: `top` sits on the title (or tab) row,
 * `bottom` under the scrolling content. Children anywhere inside the page put
 * their toolbar or pagination there with <Pinned>.
 */
interface Slots {
  top: HTMLElement | null;
  bottom: HTMLElement | null;
}

const FrameContext = createContext<Slots | null>(null);

export const FrameProvider = FrameContext.Provider;

/** Stops <Pinned> inside (e.g. a modal) from escaping into the page around it. */
export function NoFrame({ children }: { children: ReactNode }) {
  return <FrameContext.Provider value={null}>{children}</FrameContext.Provider>;
}

/** Whether this is rendered inside a fixed page. */
export function useInFrame(): boolean {
  return useContext(FrameContext) !== null;
}

/** Renders into the page's pinned row; inline when there is no fixed page. */
export function Pinned({ to, children }: { to: keyof Slots; children: ReactNode }) {
  const slots = useContext(FrameContext);
  if (!slots) return <>{children}</>;
  const target = slots[to];
  return target ? createPortal(children, target) : null;
}

/** The two slot elements, held in state so portals re-render once they mount. */
export function useSlots() {
  const [top, setTop] = useState<HTMLElement | null>(null);
  const [bottom, setBottom] = useState<HTMLElement | null>(null);
  return { slots: { top, bottom }, setTop, setBottom };
}

export const GUTTER = 'px-2 sm:px-4 lg:px-5';

/** Where pinned pagination lands, below the scrolling area. */
export function BottomSlot({ setRef, width }: { setRef: (el: HTMLElement | null) => void; width: string }) {
  return (
    <div className={cn('shrink-0', GUTTER)}>
      <div ref={setRef} className={cn('mx-auto w-full empty:hidden', width)} />
    </div>
  );
}

/**
 * A page that fills the app shell: the heading row, the toolbar row below it
 * and the pagination stay put, and only the list in
 * between scrolls. On short landscape screens it all scrolls together.
 */
export function FixedPage({ header, children, width = 'max-w-7xl' }: { header: ReactNode; children: ReactNode; width?: string }) {
  const { slots, setTop, setBottom } = useSlots();
  return (
    <FrameProvider value={slots}>
      <div className="absolute inset-0 flex flex-col short:block short:overflow-y-auto short:overscroll-contain">
        {/* Row 1: heading and subheading on one line. Row 2: the toolbar -
            search and filters on the left, buttons on the right. */}
        <div className={cn('shrink-0 pt-3 pb-3 sm:pt-4', GUTTER)}>
          <div className={cn('mx-auto w-full *:mb-0', width)}>
            {header}
            <div ref={setTop} className="mt-2 flex min-w-0 empty:hidden" />
          </div>
        </div>
        <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain short:overflow-visible">
          <div className={cn('pb-3', GUTTER)}>
            <div className={cn('mx-auto w-full', width)}>{children}</div>
          </div>
        </div>
        <BottomSlot setRef={setBottom} width={width} />
      </div>
    </FrameProvider>
  );
}
