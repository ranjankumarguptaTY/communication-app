import type { ButtonHTMLAttributes, ReactNode } from 'react';
import { Link, type LinkProps } from 'react-router';

import { cn } from '../../lib/cn';

export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger';
export type ButtonSize = 'sm' | 'md' | 'lg';
type Variant = ButtonVariant;
type Size = ButtonSize;

const BASE =
  'inline-flex items-center justify-center gap-2 rounded-full font-medium transition ' +
  'disabled:cursor-not-allowed disabled:opacity-55 focus-visible:outline-2 ' +
  'focus-visible:outline-offset-2 focus-visible:outline-ring select-none';

const VARIANTS: Record<Variant, string> = {
  primary: 'bg-primary text-fg-on-primary hover:bg-primary-hover shadow-sm',
  secondary: 'glass text-fg hover:bg-surface-3',
  ghost: 'text-fg-muted hover:bg-surface-2 hover:text-fg',
  danger: 'bg-danger text-fg-on-primary hover:opacity-90',
};

const SIZES: Record<Size, string> = {
  sm: 'h-8 gap-1.5 px-3 text-xs pointer-coarse:min-h-11',
  md: 'h-9 px-4 text-sm pointer-coarse:min-h-11',
  lg: 'h-11 px-5 text-sm',
};

/** The classes of a button, for anything that should look like one. */
export function buttonClass({
  variant = 'primary',
  size = 'md',
  block = false,
  className,
}: { variant?: Variant; size?: Size; block?: boolean; className?: string } = {}): string {
  return cn(BASE, VARIANTS[variant], SIZES[size], block && 'w-full', className);
}

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  loading?: boolean;
  block?: boolean;
  children?: ReactNode;
}

export function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  block = false,
  className,
  disabled,
  children,
  ...rest
}: ButtonProps) {
  return (
    <button
      {...rest}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      className={buttonClass({ variant, size, block, className })}
    >
      {loading && (
        <span
          aria-hidden
          className="size-4 animate-spin rounded-full border-2 border-current border-t-transparent"
        />
      )}
      {children}
    </button>
  );
}

interface ButtonLinkProps extends Omit<LinkProps, 'className'> {
  className?: string;
  variant?: Variant;
  size?: Size;
  block?: boolean;
}

/** A link that looks like a button (a <Button> inside a <Link> is invalid HTML). */
export function ButtonLink({ variant = 'primary', size = 'md', block = false, className, ...rest }: ButtonLinkProps) {
  // Link's className is a plain string (only NavLink takes a function).
  return <Link {...rest} className={buttonClass({ variant, size, block, className })} />;
}
