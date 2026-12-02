import type { ReactNode } from 'react';

import { cn } from '../../../lib/cn';

export function SectionHeading({
  eyebrow,
  title,
  description,
  align = 'center',
  className,
}: {
  eyebrow?: string;
  title: ReactNode;
  description?: ReactNode;
  align?: 'center' | 'left';
  className?: string;
}) {
  return (
    <header
      className={cn(
        'max-w-2xl',
        align === 'center' ? 'mx-auto text-center' : 'text-left',
        className,
      )}
    >
      {eyebrow && (
        <p className="text-[0.6875rem] font-semibold tracking-[0.14em] text-primary uppercase">
          {eyebrow}
        </p>
      )}
      <h2 className="mt-3 font-display text-[clamp(1.75rem,4.5vw,2.5rem)] leading-tight font-semibold text-fg">
        {title}
      </h2>
      {description && <p className="mt-3 text-base text-fg-muted">{description}</p>}
    </header>
  );
}
