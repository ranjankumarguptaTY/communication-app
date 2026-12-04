import { Lock, Menu, X } from 'lucide-react';
import { useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router';

import { ROUTES } from '../app/routes';
import { Logo } from '../components/brand/Logo';
import { IconButton } from '../components/ui/IconButton';
import { ThemeSwitcher } from '../components/ui/ThemeSwitcher';
import { useAuthStore } from '../features/auth/store';
import { useCourse } from '../features/enrollments/activeCourse';
import { cn } from '../lib/cn';
import { APP_SCROLL_ID } from '../lib/scroll';
import { AccountMenu } from './AccountMenu';
import { mobileNavFor, navFor, type LayoutVariant, type NavItem } from './navigation';

/** Static class names so Tailwind sees them; one column per bottom-bar item. */
const MOBILE_COLS: Record<number, string> = {
  1: 'grid-cols-1',
  2: 'grid-cols-2',
  3: 'grid-cols-3',
  4: 'grid-cols-4',
  5: 'grid-cols-5',
};

function isActive(pathname: string, item: NavItem): boolean {
  return item.match ? pathname.startsWith(item.match) : pathname === item.to;
}

function SideNav({ items, pathname, onNavigate }: { items: NavItem[]; pathname: string; onNavigate?: () => void }) {
  return (
    <nav className="flex flex-col gap-1" aria-label="Main">
      {items.map((item) => {
        if (item.locked) {
          return (
            <span
              key={item.to}
              aria-disabled="true"
              title="Not part of your current course"
              className="flex h-9 cursor-not-allowed items-center gap-2.5 rounded-xl px-3 text-sm font-medium text-fg-subtle opacity-60 select-none pointer-coarse:h-11"
            >
              <item.icon className="size-4.5 shrink-0" aria-hidden />
              <span className="truncate">{item.label}</span>
              <Lock className="ml-auto size-3.5 shrink-0" aria-hidden />
              <span className="sr-only">(not in your current course)</span>
            </span>
          );
        }
        const active = isActive(pathname, item);
        return (
          <NavLink
            key={item.to}
            to={item.to}
            onClick={onNavigate}
            aria-current={active ? 'page' : undefined}
            className={cn(
              'flex h-9 items-center gap-2.5 rounded-xl px-3 text-sm font-medium transition pointer-coarse:h-11',
              active ? 'bg-primary text-fg-on-primary shadow-sm' : 'text-fg-muted hover:bg-surface-2 hover:text-fg',
            )}
          >
            <item.icon className="size-4.5 shrink-0" aria-hidden />
            <span className="truncate">{item.label}</span>
          </NavLink>
        );
      })}
    </nav>
  );
}

/**
 * The signed-in frame. It fills the screen and never scrolls itself: the top
 * bar, the sidebar (tablet and up) and the tab bar (phones) stay put, and only
 * `<main>` scrolls. Tabbed pages go one step further and pin their own tab row
 * (see `TabbedPage`).
 */
export function AppLayout({ variant = 'learner' }: { variant?: LayoutVariant }) {
  const { pathname } = useLocation();
  // The drawer remembers the route it was opened on, so navigating anywhere
  // closes it without an effect writing state back.
  const [openedOn, setOpenedOn] = useState<string | null>(null);
  const drawerOpen = openedOn === pathname;
  const setDrawerOpen = (open: boolean) => setOpenedOn(open ? pathname : null);
  const user = useAuthStore((state) => state.user);
  const course = useCourse();
  const items = navFor(variant, user, course.has);
  const mobileItems = mobileNavFor(variant, user, course.has);

  return (
    <div className="flex h-dvh flex-col overflow-hidden">
      <header className="relative z-30 shrink-0 px-2 pt-2 sm:px-3 sm:pt-3 short:pt-2">
        <div className="glass flex h-12 items-center justify-between gap-3 rounded-2xl px-2 sm:px-3">
          <div className="flex min-w-0 items-center gap-1.5">
            <IconButton
              icon={Menu}
              label="Open navigation"
              aria-expanded={drawerOpen}
              onClick={() => setDrawerOpen(!drawerOpen)}
              className="md:hidden"
            />
            <NavLink to={ROUTES.dashboard} className="shrink-0">
              <Logo />
            </NavLink>
          </div>
          <div className="flex items-center gap-2">
            <span className="hidden xs:block">
              <ThemeSwitcher />
            </span>
            <AccountMenu />
          </div>
        </div>
      </header>

      <div className="flex min-h-0 flex-1 gap-3 px-2 pt-2 pb-2 sm:px-3 sm:pt-3 sm:pb-3 short:pt-2 short:pb-2">
        {/* Sidebar - tablet and up; scrolls on its own if the list is long */}
        <aside className="glass hidden w-56 shrink-0 overflow-y-auto rounded-2xl p-2 md:block">
          <SideNav items={items} pathname={pathname} />
        </aside>

        {/* The only scrolling area of the page. `relative` lets a TabbedPage fill it. */}
        <main id={APP_SCROLL_ID} className="relative min-w-0 flex-1 overflow-y-auto overscroll-contain rounded-2xl">
          <div className="mx-auto w-full max-w-7xl px-2 py-3 sm:px-4 sm:py-4 lg:px-5">
            <Outlet />
          </div>
        </main>
      </div>

      {/* Bottom tab bar - phones in portrait; part of the frame, so it never covers content */}
      {mobileItems.length > 1 && (
        <nav
          aria-label="Quick navigation"
          className="shrink-0 px-2 pb-[max(0.5rem,env(safe-area-inset-bottom))] md:hidden short:hidden"
        >
          <ul className={cn('glass grid rounded-2xl p-1', MOBILE_COLS[mobileItems.length] ?? 'grid-cols-5')}>
            {mobileItems.map((item) => {
              const active = isActive(pathname, item);
              return (
                <li key={item.to}>
                  <NavLink
                    to={item.to}
                    aria-current={active ? 'page' : undefined}
                    className={cn(
                      'flex h-12 flex-col items-center justify-center gap-0.5 rounded-xl px-1 text-[0.6875rem] font-medium transition',
                      active ? 'bg-primary-soft text-primary-soft-fg' : 'text-fg-subtle hover:text-fg',
                    )}
                  >
                    <item.icon className="size-5" aria-hidden />
                    <span className="max-w-full truncate">{item.label}</span>
                  </NavLink>
                </li>
              );
            })}
          </ul>
        </nav>
      )}

      {/* Drawer - phones */}
      {drawerOpen && (
        <div className="fixed inset-0 z-40 md:hidden">
          <button
            type="button"
            aria-label="Close navigation"
            onClick={() => setDrawerOpen(false)}
            className="absolute inset-0 bg-overlay backdrop-blur-sm"
          />
          <div className="glass-strong absolute inset-y-2 left-2 flex w-72 max-w-[85vw] flex-col rounded-2xl p-3">
            <div className="mb-4 flex items-center justify-between gap-2">
              <Logo />
              <IconButton icon={X} label="Close navigation" onClick={() => setDrawerOpen(false)} />
            </div>
            <div className="min-h-0 flex-1 overflow-y-auto">
              <SideNav items={items} pathname={pathname} onNavigate={() => setDrawerOpen(false)} />
            </div>
            <div className="mt-3 border-t border-border pt-3 xs:hidden">
              <ThemeSwitcher />
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
