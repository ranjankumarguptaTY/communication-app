import type { ReactNode } from 'react';
import { Link } from 'react-router';

import { ROUTES } from '../../app/routes';
import { Logo } from '../../components/brand/Logo';
import { ThemeSwitcher } from '../../components/ui/ThemeSwitcher';
import { MAX_SCORE, SCORE_ABBR } from '../../lib/config';

const POINTS = [
  'Scored practice across speaking, writing and more',
  'An AI interview simulator with per-question feedback',
  `A verifiable ${SCORE_ABBR} score out of ${MAX_SCORE}`,
];

export function AuthShell({
  title,
  subtitle,
  children,
  footer,
}: {
  title: string;
  subtitle: string;
  children: ReactNode;
  footer: ReactNode;
}) {
  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-2">
      {/* Form side */}
      <div className="flex min-h-dvh flex-col px-4 py-6 sm:px-8 lg:min-h-0">
        <div className="flex items-center justify-between">
          <Link to={ROUTES.home} aria-label="Rhetora home">
            <Logo />
          </Link>
          <ThemeSwitcher />
        </div>

        <div className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center py-10">
          <div className="glass rounded-3xl p-6 sm:p-8">
            <h1 className="font-display text-3xl font-semibold text-fg">{title}</h1>
            <p className="mt-2 text-sm text-fg-muted">{subtitle}</p>
            <div className="mt-8">{children}</div>
            <div className="mt-6 text-center text-sm text-fg-muted">{footer}</div>
          </div>
        </div>
      </div>

      {/* Marketing side - desktop only */}
      <aside className="hidden lg:flex lg:flex-col lg:justify-center lg:px-14">
        <blockquote className="max-w-md">
          <p className="font-display text-3xl leading-snug font-semibold text-fg">
            Practise, rehearse, then prove it - with a score a recruiter can actually check.
          </p>
        </blockquote>
        <ul className="mt-10 max-w-md space-y-3.5">
          {POINTS.map((point) => (
            <li key={point} className="flex gap-3 text-sm text-fg-muted">
              <span className="mt-1.5 size-2 shrink-0 rounded-full bg-accent" aria-hidden />
              {point}
            </li>
          ))}
        </ul>
      </aside>
    </div>
  );
}
