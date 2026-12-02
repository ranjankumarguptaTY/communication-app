import { Menu } from 'lucide-react';
import { useEffect, useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router';

import { Logo } from '../components/brand/Logo';
import { ThemeSwitcher } from '../components/ui/ThemeSwitcher';
import { ROUTES } from '../app/routes';
import { cn } from '../lib/cn';
import { AccountMenu } from './AccountMenu';
import { mobileNavFor, navFor, type LayoutVariant, type NavItem } from './navigation';

function isActive(pathname: string, item: NavItem): boolean {
  return item.match ? pathname.startsWith(item.match) : pathname === item.to;
}

function SideNav({ items, pathname, onNavigate }: { items: NavItem[]; pathname: string; onNavigate?: () => void }) {
  return (
    <nav className="flex flex-col gap-1" aria-label="Main">
      {items.map((item) => {
        const active = isActive(pathname, item);
        return (
          <NavLink
            key={item.to}
            to={item.to}
            onClick={onNavigate}
            aria-current={active ? 'page' : undefined}
            className={cn(
              'flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition',
              active ? 'bg-primary-soft text-primary-soft-fg' : 'text-fg-muted hover:bg-surface-2 hover:text-fg',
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

export function AppLayout({ variant = 'learner' }: { variant?: LayoutVariant }) {
  const { pathname } = useLocation();
  const [drawerOpen, setDrawerOpen] = useState(false);
  const items = navFor(variant);
  const mobileItems = mobileNavFor(variant);

  useEffect(() => setDrawerOpen(false), [pathname]);

  return (
    <div className="min-h-dvh bg-canvas">
      {/* Top bar — all sizes */}
      <header className="sticky top-0 z-30 border-b border-border bg-surface/85 backdrop-blur-md">
        <div className="container-page flex h-16 items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setDrawerOpen((open) => !open)}
              aria-label="Toggle navigation"
              aria-expanded={drawerOpen}
              className="grid size-10 place-items-center rounded-xl text-fg-muted hover:bg-surface-2 md:hidden"
            >
              <Menu className="size-5" aria-hidden />
            </button>
            <NavLink to={ROUTES.dashboard} className="shrink-0">
              <Logo />
            </NavLink>
          </div>
          <div className="flex items-center gap-2">
            <ThemeSwitcher className="hidden xs:inline-flex" />
            <AccountMenu />
          </div>
        </div>
      </header>

      <div className="container-page flex gap-8 py-6 lg:py-8">
        {/* Sidebar — tablet and up */}
        <aside className="hidden w-56 shrink-0 md:block lg:w-60">
          <div className="sticky top-22">
            <SideNav items={items} pathname={pathname} />
          </div>
        </aside>

        {/* Drawer — phone */}
        {drawerOpen && (
          <div className="fixed inset-0 z-40 md:hidden">
            <button
              type="button"
              aria-label="Close navigation"
              onClick={() => setDrawerOpen(false)}
              className="absolute inset-0 bg-overlay"
            />
            <div className="absolute inset-y-0 left-0 w-72 max-w-[85vw] overflow-y-auto border-r border-border bg-surface p-4 shadow-lg">
              <div className="mb-4 flex items-center justify-between">
                <Logo />
                <ThemeSwitcher />
              </div>
              <SideNav items={items} pathname={pathname} onNavigate={() => setDrawerOpen(false)} />
            </div>
          </div>
        )}

        {/* Extra bottom padding on phones so the tab bar never covers content */}
        <main className="min-w-0 flex-1 pb-24 md:pb-0">
          <Outlet />
        </main>
      </div>

      {/* Bottom tab bar — phone only */}
      <nav
        aria-label="Quick navigation"
        className="fixed inset-x-0 bottom-0 z-30 border-t border-border bg-surface/95 pb-[env(safe-area-inset-bottom)] backdrop-blur-md md:hidden short:hidden"
      >
        <ul className="grid grid-cols-5">
          {mobileItems.map((item) => {
            const active = isActive(pathname, item);
            return (
              <li key={item.to}>
                <NavLink
                  to={item.to}
                  aria-current={active ? 'page' : undefined}
                  className={cn(
                    'flex h-16 flex-col items-center justify-center gap-1 px-1 text-[0.6875rem] font-medium',
                    active ? 'text-primary' : 'text-fg-subtle',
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
    </div>
  );
}
