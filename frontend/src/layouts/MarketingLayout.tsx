import { Menu, X } from 'lucide-react';
import { useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router';

import { ROUTES } from '../app/routes';
import { Logo } from '../components/brand/Logo';
import { ButtonLink } from '../components/ui/Button';
import { ThemeSwitcher } from '../components/ui/ThemeSwitcher';
import { useAuthStore } from '../features/auth/store';
import { APP_NAME, BILLING_ENABLED, SCORE_ABBR } from '../lib/config';
import { cn } from '../lib/cn';

const LINKS = [
  { to: ROUTES.modules, label: 'Modules' },
  { to: ROUTES.score, label: SCORE_ABBR },
  ...(BILLING_ENABLED ? [{ to: ROUTES.pricing, label: 'Pricing' }] : []),
];

export function MarketingLayout() {
  const { pathname } = useLocation();
  // Opening is remembered per route, so any navigation closes the menu
  // without an effect writing state back.
  const [openedOn, setOpenedOn] = useState<string | null>(null);
  const open = openedOn === pathname;
  const setOpen = (next: boolean) => setOpenedOn(next ? pathname : null);
  const user = useAuthStore((state) => state.user);

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="sticky top-0 z-30 px-2 pt-2 sm:px-3 sm:pt-3">
        <div className="glass container-page flex h-16 items-center justify-between gap-2 rounded-2xl sm:gap-4">
          <Link to={ROUTES.home} aria-label={`${APP_NAME} home`} className="min-w-0 shrink">
            <Logo />
          </Link>

          <nav className="hidden items-center gap-1 md:flex" aria-label="Main">
            {LINKS.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                className={({ isActive }) =>
                  cn(
                    'rounded-full px-3.5 py-2 text-sm font-medium transition',
                    isActive ? 'text-fg' : 'text-fg-muted hover:text-fg',
                  )
                }
              >
                {link.label}
              </NavLink>
            ))}
          </nav>

          <div className="flex shrink-0 items-center gap-1.5 sm:gap-2">
            {/* A wrapper does the hiding: cn() joins classes without merging,
                so `hidden` on the component itself would fight its own base. */}
            <span className="hidden sm:block">
              <ThemeSwitcher />
            </span>
            {user ? (
              <ButtonLink to={ROUTES.dashboard} size="sm">Go to app</ButtonLink>
            ) : (
              <>
                <ButtonLink to={ROUTES.signIn} variant="ghost" size="sm" className="hidden sm:inline-flex">
                  Sign in
                </ButtonLink>
                <ButtonLink to={ROUTES.signUp} size="sm">Start now</ButtonLink>
              </>
            )}
            <button
              type="button"
              onClick={() => setOpen(!open)}
              aria-label="Toggle menu"
              aria-expanded={open}
              className="grid size-10 place-items-center rounded-xl text-fg-muted hover:bg-surface-2 md:hidden"
            >
              {open ? <X className="size-5" aria-hidden /> : <Menu className="size-5" aria-hidden />}
            </button>
          </div>
        </div>

        {open && (
          <div className="glass-strong mx-2 mb-2 rounded-2xl md:hidden">
            <nav className="container-page flex flex-col py-2" aria-label="Mobile">
              {LINKS.map((link) => (
                <NavLink
                  key={link.to}
                  to={link.to}
                  className="rounded-xl px-3 py-3 text-sm font-medium text-fg-muted hover:bg-surface-2 hover:text-fg"
                >
                  {link.label}
                </NavLink>
              ))}
              {!user && (
                <NavLink
                  to={ROUTES.signIn}
                  className="rounded-xl px-3 py-3 text-sm font-medium text-fg-muted hover:bg-surface-2 hover:text-fg sm:hidden"
                >
                  Sign in
                </NavLink>
              )}
              <div className="px-3 py-3">
                <ThemeSwitcher />
              </div>
            </nav>
          </div>
        )}
      </header>

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="border-t border-border bg-surface">
        <div className="container-page flex flex-col gap-6 py-10 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <Logo />
            <p className="mt-2 max-w-sm text-sm text-fg-muted">
              Practise, rehearse and prove your English with a score employers can verify.
            </p>
          </div>
          <nav className="flex flex-wrap gap-x-6 gap-y-2 text-sm" aria-label="Footer">
            {LINKS.map((link) => (
              <Link key={link.to} to={link.to} className="text-fg-muted hover:text-fg">
                {link.label}
              </Link>
            ))}
            <Link to={ROUTES.verify('')} className="text-fg-muted hover:text-fg">
              Verify a certificate
            </Link>
          </nav>
        </div>
        <div className="container-page border-t border-border py-5 text-xs text-fg-subtle">
          Copyright {new Date().getFullYear()} {APP_NAME}. All prices in INR, exclusive of 18% GST.
        </div>
      </footer>
    </div>
  );
}
