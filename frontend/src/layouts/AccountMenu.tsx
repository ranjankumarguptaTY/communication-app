import { Building2, ChevronDown, CircleUser, GraduationCap, LogOut, Settings, ShieldCheck } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router';

import { ROUTES } from '../app/routes';
import { canUseAdmin, canUseOrganization } from '../features/auth/permissions';
import { useAuthStore } from '../features/auth/store';
import { useCourse } from '../features/enrollments/activeCourse';
import { cn } from '../lib/cn';
import { initials } from '../lib/format';

export function AccountMenu() {
  const { user, logout } = useAuthStore();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();
  const course = useCourse();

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
    {
      to: ROUTES.chooseCourse,
      label: course.enrollment ? `${course.enrollment.course_title} - switch course` : 'My courses',
      icon: GraduationCap,
      show: user.role === 'learner',
    },
    { to: ROUTES.profile, label: 'Profile', icon: CircleUser, show: true },
    { to: ROUTES.settings, label: 'Settings', icon: Settings, show: true },
    {
      to: ROUTES.institution,
      label: user.organization?.name ?? 'Organisation',
      icon: Building2,
      show: canUseOrganization(user),
    },
    { to: ROUTES.admin, label: 'Admin console', icon: ShieldCheck, show: canUseAdmin(user) },
  ].filter((link) => link.show);

  return (
    <div ref={ref} className="relative">
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        aria-expanded={open}
        aria-haspopup="menu"
        className="flex h-9 items-center gap-1.5 rounded-full border border-border bg-surface-2 pr-2 pl-0.5 transition hover:bg-surface-3 pointer-coarse:min-h-11"
      >
        <span className="grid size-7 place-items-center rounded-full bg-primary text-[0.6875rem] font-semibold text-fg-on-primary">
          {initials(user.full_name)}
        </span>
        <span className="hidden max-w-28 truncate text-xs font-medium text-fg sm:block">
          {user.full_name}
        </span>
        <ChevronDown className={cn('size-4 text-fg-subtle transition', open && 'rotate-180')} aria-hidden />
      </button>

      {open && (
        <div
          role="menu"
          className="glass-strong absolute right-0 z-40 mt-2 w-60 overflow-hidden rounded-2xl"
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
