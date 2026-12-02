import { Menu, X } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router';

import { ROUTES } from '../app/routes';
import { Logo } from '../components/brand/Logo';
import { Button } from '../components/ui/Button';
import { ThemeSwitcher } from '../components/ui/ThemeSwitcher';
import { useAuthStore } from '../features/auth/store';
import { APP_NAME, SCORE_ABBR } from '../lib/config';
import { cn } from '../lib/cn';

const LINKS = [
  { to: ROUTES.modules, label: 'Modules' },
  { to: ROUTES.score, label: SCORE_ABBR },
  { to: ROUTES.pricing, label: 'Pricing' },
];

export function MarketingLayout() {
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);
  const user = useAuthStore((state) => state.user);

  useEffect(() => setOpen(false), [pathname]);

  return (
    <div className="flex min-h-dvh flex-col bg-canvas">
      <header className="sticky top-0 z-30 border-b border-border bg-surface/85 backdrop-blur-md">
        <div className="container-page flex h-16 items-center justify-between gap-4">
          <Link to={ROUTES.home} aria-label={`${APP_NAME} home`}>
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

          <div className="flex items-center gap-2">
            <ThemeSwitcher className="hidden sm:inline-flex" />
            {user ? (
              <Link to={ROUTES.dashboard}>
                <Button size="sm">Go to app</Button>
              </Link>
            ) : (
              <>
                <Link to={ROUTES.signIn} className="hidden sm:block">
                  <Button variant="ghost" size="sm">
                    Sign in
                  </Button>
                </Link>
                <Link to={ROUTES.signUp}>
                  <Button size="sm">Start now</Button>
                </Link>
              </>
            )}
            <button
              type="button"
              onClick={() => setOpen((value) => !value)}
              aria-label="Toggle menu"
              aria-expanded={open}
              className="grid size-10 place-items-center rounded-xl text-fg-muted hover:bg-surface-2 md:hidden"
            >
              {open ? <X className="size-5" aria-hidden /> : <Menu className="size-5" aria-hidden />}
            </button>
          </div>
        </div>

        {open && (
          <div className="border-t border-border bg-surface md:hidden">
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
          © {new Date().getFullYear()} {APP_NAME}. All prices in INR, exclusive of 18% GST.
        </div>
      </footer>
    </div>
  );
}
