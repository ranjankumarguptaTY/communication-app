import { Building2, ChevronDown, LogOut, Settings, ShieldCheck } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router';

import { ROUTES } from '../app/routes';
import { useAuthStore } from '../features/auth/store';
import { cn } from '../lib/cn';

function initials(name: string): string {
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '')
    .join('');
}

export function AccountMenu() {
  const { user, logout } = useAuthStore();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (event: PointerEvent) => {
      if (ref.current && !ref.current.contains(event.target as Node)) setOpen(false);
    };
    const onKey = (event: KeyboardEvent) => event.key === 'Escape' && setOpen(false);
    document.addEventListener('pointerdown', onPointerDown);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('pointerdown', onPointerDown);
      document.removeEventListener('keydown', onKey);
    };
  }, [open]);

  if (!user) return null;

  const links = [
    { to: ROUTES.settings, label: 'Settings', icon: Settings, show: true },
    {
      to: ROUTES.institution,
      label: 'Institution',
      icon: Building2,
      show: user.role === 'institution_admin' || user.role === 'super_admin',
    },
    { to: ROUTES.admin, label: 'Admin console', icon: ShieldCheck, show: user.role === 'super_admin' },
  ].filter((link) => link.show);

  return (
    <div ref={ref} className="relative">
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        aria-expanded={open}
        aria-haspopup="menu"
        className="flex items-center gap-2 rounded-full border border-border bg-surface py-1 pr-2 pl-1 transition hover:bg-surface-2"
      >
        <span className="grid size-8 place-items-center rounded-full bg-primary text-xs font-semibold text-fg-on-primary">
          {initials(user.full_name)}
        </span>
        <span className="hidden max-w-32 truncate text-sm font-medium text-fg sm:block">
          {user.full_name}
        </span>
        <ChevronDown className={cn('size-4 text-fg-subtle transition', open && 'rotate-180')} aria-hidden />
      </button>

      {open && (
        <div
          role="menu"
          className="absolute right-0 z-40 mt-2 w-60 overflow-hidden rounded-2xl border border-border bg-surface shadow-lg"
        >
          <div className="border-b border-border px-4 py-3">
            <p className="truncate text-sm font-medium text-fg">{user.full_name}</p>
            <p className="truncate text-xs text-fg-subtle">{user.email}</p>
          </div>
          <div className="p-1.5">
            {links.map((link) => (
              <Link
                key={link.to}
                to={link.to}
                role="menuitem"
                onClick={() => setOpen(false)}
                className="flex items-center gap-2.5 rounded-xl px-3 py-2.5 text-sm text-fg-muted hover:bg-surface-2 hover:text-fg"
              >
                <link.icon className="size-4" aria-hidden />
                {link.label}
              </Link>
            ))}
            <button
              type="button"
              role="menuitem"
              onClick={async () => {
                setOpen(false);
                await logout();
                navigate(ROUTES.home);
              }}
              className="flex w-full items-center gap-2.5 rounded-xl px-3 py-2.5 text-left text-sm text-danger hover:bg-danger-soft"
            >
              <LogOut className="size-4" aria-hidden />
              Sign out
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
